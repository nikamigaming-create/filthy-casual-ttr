#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include "xrsim_math.h"
namespace xrsim {
// `human on`: every `to` becomes a reach a person could make. Each command adds
// its own minimum-jerk change on top of whatever is still under way, so a new
// target bends the movement instead of restarting it from a standstill. The
// wrist finishes turning before the hand arrives, the path bows a little, a long
// reach falls just short before a second small movement brings it home, the head
// turns on its neck, and breathing, sway and a trace of tremor never stop. Targets are still reached
// on the millisecond the caller asked for.
struct Reach { uint64_t start; float dur; Vec3 dp, turn, arc, miss; };
// From between the eyes to where the neck turns. Heads turn about this, never about the eyes.
inline Vec3 neck_of(const Pose& eye) { return v3_add(eye.p, quat_rotate(eye.q, v3(0, -.085f, .095f))); }
inline Vec3 eye_of(const Vec3& neck, const Quat& q) { return v3_sub(neck, quat_rotate(q, v3(0, -.085f, .095f))); }
// A number between -1 and 1 for each whole step of each channel. It never comes round again.
inline float dice(int64_t n, uint32_t channel) {
    uint64_t h = static_cast<uint64_t>(n) * 0x9E3779B97F4A7C15ull + channel * 0xD1B54A32D192ED03ull;
    h ^= h >> 32; h *= 0xBF58476D1CE4E5B9ull; h ^= h >> 29; h *= 0x94D049BB133111EBull; h ^= h >> 32;
    return static_cast<float>(static_cast<double>(h & 0xFFFFFFFFull) / 2147483647.5 - 1.);
}
// Smooth movement nobody planned, changing its mind about `hz` times a second.
inline float wander(double t, double hz, uint32_t channel) {
    const double x = t * hz; const double f = std::floor(x); const int64_t n = static_cast<int64_t>(f); const float u = static_cast<float>(x - f);
    const float a = dice(n - 1, channel), b = dice(n, channel), c = dice(n + 1, channel), d = dice(n + 2, channel);
    return .5f * (2.f * b + u * (c - a + u * (2.f * a - 5.f * b + 4.f * c - d + u * (3.f * (b - c) + d - a))));
}
inline float pulse(float u, float lean) {
    u = std::clamp(u, 0.f, 1.f); u += lean * u * (1.f - u) * (1.f - u);
    return u * u * u * (10.f + u * (-15.f + 6.f * u));
}
inline Vec3 turn_between(const Quat& a, const Quat& b) {
    Quat d = quat_mul(quat_conj(a), b);
    if (d.w < 0) d = Quat{-d.x, -d.y, -d.z, -d.w};
    const Vec3 v = v3(d.x, d.y, d.z); const float n = v3_len(v);
    return n < 1e-7f ? v3(0, 0, 0) : v3_scale(v, 2.f * std::atan2(n, d.w) / n);
}
inline Quat turned(const Quat& q, const Vec3& v) {
    const float n = v3_len(v);
    if (n < 1e-7f) return q;
    const float k = std::sin(n * .5f) / n;
    return quat_norm(quat_mul(q, Quat{v.x * k, v.y * k, v.z * k, std::cos(n * .5f)}));
}
struct Limb {
    Pose base = pose_identity(), goal = pose_identity(); std::vector<Reach> under; bool live = false;
    void to(int i, const Pose& now, const Pose& aim, uint64_t nowMs, uint32_t durMs) {
        Limb& l = *this;
        const Vec3 aimAt = i ? aim.p : neck_of(aim);
        if (!l.live) { l.base = l.goal = now; if (!i) l.base.p = l.goal.p = neck_of(now); l.under.clear(); l.live = true; }
        Reach r; r.start = nowMs; r.dur = static_cast<float>(std::max(1u, durMs));
        r.dp = v3_sub(aimAt, l.goal.p); r.turn = turn_between(l.goal.q, aim.q);
        const float span = v3_len(r.dp);
        // Hands swing out and up around the body. The head just goes.
        r.arc = i && span > .06f ? v3((i == 1 ? -.045f : .045f) * span, .05f * span, .02f * span) : v3(0, 0, 0);
        r.miss = v3(0, 0, 0);
        if (i && span > .12f && r.dur > 300.f) {
            const Vec3 along = v3_scale(r.dp, 1.f / span); Vec3 side = v3(dice(static_cast<int64_t>(nowMs), 90 + i), dice(static_cast<int64_t>(nowMs), 93 + i), dice(static_cast<int64_t>(nowMs), 96 + i));
            side = v3_sub(side, v3_scale(along, side.x * along.x + side.y * along.y + side.z * along.z));
            r.miss = v3_add(v3_scale(along, -span * (.035f + .012f * dice(static_cast<int64_t>(nowMs), 99 + i))), v3_scale(side, .016f * span));
        }
        l.goal = aim; l.goal.p = aimAt; l.under.push_back(r);
    }
    bool at(int i, uint64_t nowMs, Pose& out) {
        Limb& l = *this;
        if (!l.live) return false;
        const float lean = i ? .3f : .45f;
        const auto since = [nowMs](const Reach& r) { return static_cast<float>(nowMs - r.start); };      // Whole milliseconds first: a float clock rounds them.
        // Finished reaches at the front settle into the base.
        while (!l.under.empty() && since(l.under.front()) >= l.under.front().dur) {
            l.base.p = v3_add(l.base.p, l.under.front().dp); l.base.q = turned(l.base.q, l.under.front().turn); l.under.erase(l.under.begin());
        }
        out = l.base;
        for (const Reach& r : l.under) {
            const bool twice = v3_len(r.miss) > 0;
            const float u = since(r) / r.dur, k = pulse(twice ? u / .88f : u, lean);
            out.p = v3_add(out.p, v3_add(v3_scale(r.dp, k), v3_scale(r.arc, 4.f * k * (1.f - k))));
            if (twice) out.p = v3_add(out.p, v3_scale(r.miss, k - pulse((u - .6f) / .4f, 0)));
            out.q = turned(out.q, v3_scale(r.turn, pulse(u / .84f, lean)));
        }
        if (!i) out.p = eye_of(out.p, out.q);
        return !l.under.empty();
    }
};
// What a living body adds by itself. Head and hands hang off the same chest.
inline Pose alive(const Pose& p, int i, uint64_t nowMs) {
    const double t = static_cast<double>(nowMs) * .001;
    // Slow parts large, quick parts small, none of it on a loop.
    auto w = [t](double hz, uint32_t ch, float size) { return size * (wander(t, hz, ch) + .45f * wander(t, hz * 2.3, ch + 100) + .18f * wander(t, hz * 5.1, ch + 200)); };
    // Breaths differ in length and depth.
    const double at = 6.283185307179586 * std::fmod(.235 * t + .22 * wander(t, .09, 7), 1.);
    const float breath = .0026f * static_cast<float>(std::sin(at + .35 * std::sin(at))) * (1.f + .25f * wander(t, .11, 8));
    Vec3 body = v3(w(.22, 1, .0030f), breath + w(.25, 2, .0008f), w(.19, 3, .0026f) + .3f * breath);
    const uint32_t c = 10u + 10u * static_cast<uint32_t>(i);
    if (i) body = v3_add(v3_scale(body, .85f), v3(w(.6, c, .0011f) + .0002f * wander(t, 19., c + 3), w(.7, c + 1, .0010f) + .0002f * wander(t, 21., c + 4), w(.65, c + 2, .0010f) + .0002f * wander(t, 20., c + 5)));
    Pose out = p;
    const float d = deg2rad(1.f);
    out.q = turned(p.q, v3(d * w(.35, c + 6, .42f), d * w(.33, c + 7, .45f), d * w(.3, c + 8, .33f)));
    out.p = v3_add(i ? p.p : eye_of(neck_of(p), out.q), body);
    return out;
}
}  // namespace xrsim
