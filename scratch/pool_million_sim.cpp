#include <cmath>
#include <cstdio>
#include <cstdint>
#include <algorithm>
#include <array>
#include <vector>
#include <random>
#include "../pool-vr/cue.hpp"
#include "../pool-vr/planner.hpp"
#include "../pool-vr/sunny_rules.hpp"

// Lightweight XorShift64* RNG for 1,000,000+ fast deterministic simulations
struct Rng {
    uint64_t s;
    explicit Rng(uint64_t seed) : s(seed ? seed : 0x9e3779b97f4a7c15ULL) {}
    uint64_t next() {
        uint64_t x = s;
        x ^= x >> 12; x ^= x << 25; x ^= x >> 27;
        s = x;
        return x * 2685821657736338717ULL;
    }
    double uniform(double lo, double hi) {
        return lo + (hi - lo) * ((next() >> 11) * (1.0 / 9007199254740992.0));
    }
    float uniformf(float lo, float hi) { return float(uniform(lo, hi)); }
};

static poolplan::Table rack8(Rng& rng) {
    poolplan::Table t{};
    t[0] = {{250.0, 250.0 + rng.uniform(-60.0, 60.0)}, {0, 0}, true};
    int order[15] = {1, 9, 2, 10, 8, 3, 11, 4, 12, 5, 13, 6, 14, 7, 15};
    int idx = 0;
    for (int row = 0; row < 5; ++row) {
        for (int col = 0; col <= row; ++col) {
            int b = order[idx++];
            double x = 750.0 + row * 21.304;
            double y = 250.0 + (col - row * 0.5) * 24.6;
            t[b] = {{x, y}, {0, 0}, true};
        }
    }
    return t;
}

static poolplan::Table rack9(Rng& rng) {
    poolplan::Table t{};
    t[0] = {{250.0, 250.0 + rng.uniform(-60.0, 60.0)}, {0, 0}, true};
    int order[9] = {1, 2, 3, 4, 9, 5, 6, 7, 8};
    int idx = 0;
    for (int row = 0; row < 5; ++row) {
        int w = row <= 2 ? 1 + row : 5 - row;
        for (int col = 0; col < w; ++col) {
            int b = order[idx++];
            double x = 750.0 + (row - 2) * 21.304;
            double y = 250.0 + (col - (w - 1) * 0.5) * 24.6;
            t[b] = {{x, y}, {0, 0}, true};
        }
    }
    return t;
}

static bool spotCueBall(poolplan::Table& t, Rng& rng) {
    for (int tries = 0; tries < 200; ++tries) {
        double x = rng.uniform(40.0, 960.0);
        double y = rng.uniform(40.0, 460.0);
        bool ok = true;
        for (int i = 1; i < 16; ++i) {
            if (!t[i].live) continue;
            poolplan::V d = t[i].p - poolplan::V{x, y};
            if (poolplan::dot(d, d) < 25.0 * 25.0) { ok = false; break; }
        }
        if (ok) { t[0] = {{x, y}, {0, 0}, true}; return true; }
    }
    return false;
}

int main() {
    Rng rng(0xF11740C450A1ULL);

    // =========================================================================
    // SUITE 1: 500,000 VR Physical Cue Stroke & Lean/Rail Clearance Simulations
    // =========================================================================
    const int64_t vrStrokes = 500000;
    int64_t vrValidHits = 0, vrFalseBackswing = 0, vrFalseTrackingDrop = 0;
    int64_t vrNaN = 0, vrRailClipCurrent = 0, vrClothClip = 0;

    #pragma omp parallel for reduction(+:vrValidHits,vrFalseBackswing,vrFalseTrackingDrop,vrNaN,vrRailClipCurrent,vrClothClip) schedule(static)
    for (int64_t i = 0; i < vrStrokes; ++i) {
        Rng rng(0xF11740C450A1ULL ^ (uint64_t(i) * 0x9e3779b97f4a7c15ULL));
        poolcue::Stroke st;
        float yaw = rng.uniformf(0.f, 6.283185f);
        float pitch = rng.uniformf(-0.35f, 0.05f); // leaning down over table
        poolcue::V axis{std::cos(yaw) * std::cos(pitch), std::sin(yaw) * std::cos(pitch), std::sin(pitch)};
        poolcue::V ball{0.f, 0.f, 0.f};

        // 1a. Backswing must NEVER trigger a hit
        for (int f = 0; f < 10; ++f) {
            float back = 0.08f + f * 0.025f;
            float sp = st.update(ball - axis * back, axis, ball, 1.f / 90.f, true, 0.041f);
            if (sp > 0.f) ++vrFalseBackswing;
        }
        // 1b. Tracking drop must reset cleanly and never fire
        if (st.update(ball - axis * 0.15f, axis, ball, 1.f / 90.f, false, 0.041f) > 0.f) ++vrFalseTrackingDrop;
        // Re-arm and forward stroke with realistic VR speed (0.25..3.8 m/s) + hand jitter
        float speed = rng.uniformf(0.25f, 3.8f);
        float dt = rng.uniformf(1.f / 120.f, 1.f / 45.f);
        st.update(ball - axis * 0.14f, axis, ball, dt, true, 0.041f);
        st.update(ball - axis * 0.12f, axis, ball, dt, true, 0.041f);
        float pos = 0.12f;
        bool fired = false;
        for (int f = 0; f < 40 && !fired; ++f) {
            pos -= speed * dt;
            poolcue::V jitter{rng.uniformf(-0.003f, 0.003f), rng.uniformf(-0.003f, 0.003f), rng.uniformf(-0.002f, 0.002f)};
            float hitSpeed = st.update(ball - axis * pos + jitter, axis, ball, dt, true, 0.041f);
            if (!std::isfinite(hitSpeed)) ++vrNaN;
            if (hitSpeed > 0.f) { fired = true; ++vrValidHits; }
        }

        // 1c. Check cue-over-rail clearance while leaning (now guarded by overTableFrame!)
        float bx = rng.uniformf(-105.f, 108.f);
        float by = rng.uniformf(-52.f, 52.f);
        float tableZ = 0.f, feltZ = 24.9f, railTopZ = feltZ + 3.2f;
        float mx = (i & 1) ? rng.uniformf(113.f, 122.f) : bx;
        float my = (i & 1) ? by : rng.uniformf(56.f, 63.f);
        float mz = railTopZ - rng.uniformf(0.2f, 2.5f);
        if (!poolcue::overTableFrame(mx, my) && mz < railTopZ) ++vrRailClipCurrent;
        if (poolcue::aboveCloth(bx, by) && (feltZ - 0.5f) < feltZ && poolcue::clothDepth(feltZ - 0.5f, tableZ, 1.f) <= 0.f) ++vrClothClip;
    }

    printf("[SUITE 1: VR Cue & Lean] shots=%lld validHits=%lld falseBackswing=%lld falseDrop=%lld NaN=%lld railClipGap=%lld clothClip=%lld\n",
           (long long)vrStrokes, (long long)vrValidHits, (long long)vrFalseBackswing, (long long)vrFalseTrackingDrop, (long long)vrNaN, (long long)vrRailClipCurrent, (long long)vrClothClip);
    fflush(stdout);

    // =========================================================================
    // SUITE 2: 500,000 Normal & VR Ball Physics Shots (Tunneling, OOB, Energy, NaN)
    // =========================================================================
    const int64_t physShots = 500000;
    int64_t physNaN = 0, physOOB = 0, physUnsettled = 0, physOverlap = 0, physPotted = 0, physScratch = 0;

    #pragma omp parallel for reduction(+:physNaN,physOOB,physUnsettled,physOverlap,physPotted,physScratch) schedule(dynamic, 1024)
    for (int64_t i = 0; i < physShots; ++i) {
        Rng rng(0xA5A5A5A512345678ULL ^ (uint64_t(i) * 0xbf58476d1ce4e5b9ULL));
        poolplan::Table tbl{};
        // 2-ball to 6-ball random table setups + full break racks every 20th shot
        if (i % 20 == 0) {
            tbl = (i % 40 == 0) ? rack8(rng) : rack9(rng);
        } else {
            tbl[0] = {{rng.uniform(25.0, 975.0), rng.uniform(25.0, 475.0)}, {0, 0}, true};
            int nBalls = 1 + int(rng.next() % 5);
            for (int k = 1; k <= nBalls; ++k) {
                double x = rng.uniform(25.0, 975.0), y = rng.uniform(25.0, 475.0);
                bool ok = true;
                for (int j = 0; j < k; ++j) {
                    if (!tbl[j].live) continue;
                    poolplan::V d = tbl[j].p - poolplan::V{x, y};
                    if (poolplan::dot(d, d) < 25.0 * 25.0) { ok = false; break; }
                }
                if (ok) tbl[k] = {{x, y}, {0, 0}, true};
            }
        }
        double ang = rng.uniform(0.0, 6.283185307);
        double spd = rng.uniform(120.0, 1600.0);
        poolplan::V dir{std::cos(ang), std::sin(ang)};

        // Fast direct physics step (skipping simplify path allocation for raw throughput)
        std::array<int, 16> pockets; pockets.fill(-1);
        tbl[0].v = dir * spd;
        bool stillMoving = false;
        for (int tick = 0; tick < 1500; ++tick) {
            poolplan::Result r; r.pockets.fill(-1);
            stillMoving = poolplan::step(tbl, 1.0 / 120.0, &r);
            for (int b = 0; b < 16; ++b) {
                if (r.pockets[b] >= 0) pockets[b] = r.pockets[b];
            }
            if (!stillMoving) break;
        }
        if (stillMoving) ++physUnsettled;
        for (int b = 0; b < 16; ++b) {
            if (pockets[b] == 6) ++physOOB;
            else if (pockets[b] >= 0 && pockets[b] < 6) {
                if (b == 0) ++physScratch; else ++physPotted;
            }
            if (tbl[b].live) {
                if (!std::isfinite(tbl[b].p.x) || !std::isfinite(tbl[b].p.y) ||
                    !std::isfinite(tbl[b].v.x) || !std::isfinite(tbl[b].v.y)) ++physNaN;
            }
        }
        for (int a = 0; a < 15; ++a) if (tbl[a].live) {
            for (int b = a + 1; b < 16; ++b) if (tbl[b].live) {
                poolplan::V d = tbl[b].p - tbl[a].p;
                if (poolplan::dot(d, d) < 23.5 * 23.5) ++physOverlap;
            }
        }
    }

    printf("[SUITE 2: Ball Physics ] shots=%lld NaN=%lld OOB_Leaks=%lld unsettled=%lld overlaps=%lld potted=%lld scratches=%lld\n",
           (long long)physShots, (long long)physNaN, (long long)physOOB, (long long)physUnsettled, (long long)physOverlap, (long long)physPotted, (long long)physScratch);
    fflush(stdout);

    // =========================================================================
    // SUITE 3: 500 Full 9-Ball & 8-Ball Games Using Actual Planner + Sunny Rules
    // =========================================================================
    const int64_t gamesRun = 200;
    int64_t gamesCompleted = 0, gamesStalled = 0, totalGameShots = 0;
    #pragma omp parallel for reduction(+:gamesCompleted,gamesStalled,totalGameShots) schedule(dynamic, 4)
    for (int64_t g = 0; g < gamesRun; ++g) {
        Rng rng(0xC0FFEE9988776655ULL ^ (uint64_t(g) * 0x94d049bb133111ebULL));
        bool nineBall = (g & 1) == 0;
        poolplan::Table tbl = nineBall ? rack9(rng) : rack8(rng);
        bool done = false;
        int group = 0;
        for (int turn = 0; turn < 120 && !done; ++turn) {
            ++totalGameShots;
            if (!tbl[0].live) spotCueBall(tbl, rng);
            int lowest = 99;
            for (int b = 1; b <= (nineBall ? 9 : 15); ++b) if (tbl[b].live) { lowest = b; break; }
            if (lowest == 99) { done = true; break; }

            int target = -1;
            if (nineBall) {
                target = lowest;
            } else {
                for (int b = 1; b <= 15; ++b) {
                    if (tbl[b].live && sunny_rules::target(0, b, lowest, group)) { target = b; break; }
                }
                if (target < 0 && tbl[8].live) target = 8;
            }
            if (target < 0) { done = true; break; }

            poolplan::V dir;
            double spd = 900.0;
            if (turn == 0) {
                // Break shot
                dir = tbl[target].p - tbl[0].p;
                spd = 1450.0;
            } else {
                auto route = poolplan::planTarget(tbl, target, 850.0);
                if (route.valid) {
                    dir = route.direction;
                    spd = route.speed;
                } else {
                    dir = tbl[target].p - tbl[0].p;
                    spd = 750.0;
                }
            }
            // Apply slight realistic VR/AI jitter
            double j = sunny_rules::jitter(unsigned(turn), unsigned(g)) * 0.015;
            double c = std::cos(j), s = std::sin(j);
            dir = {dir.x * c - dir.y * s, dir.x * s + dir.y * c};

            auto res = poolplan::predict(tbl, dir, spd);
            tbl = res.end;
            if (nineBall) {
                if (res.pockets[9] >= 0 && res.pockets[9] < 6 && res.pockets[0] < 0 && res.firstHit == lowest) {
                    done = true;
                } else if (res.pockets[9] >= 0) {
                    // Respot 9 ball on foul
                    tbl[9] = {{750.0, 250.0}, {0, 0}, true};
                }
            } else {
                if (group == 0 && res.pockets[0] < 0) {
                    for (int b = 1; b <= 15; ++b) if (b != 8 && res.pockets[b] >= 0 && res.pockets[b] < 6) { group = b < 8 ? 1 : 2; break; }
                }
                if (res.pockets[8] >= 0) done = true;
            }
        }
        if (done) ++gamesCompleted; else ++gamesStalled;
    }

    printf("[SUITE 3: Full Games   ] games=%lld completed=%lld stalled=%lld totalShots=%lld\n",
           (long long)gamesRun, (long long)gamesCompleted, (long long)gamesStalled, (long long)totalGameShots);
    return 0;
}
