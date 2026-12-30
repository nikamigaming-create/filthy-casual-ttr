// Bottle Row. Three moving chains of hinged targets and a fixed load of twenty shots.
#pragma once
#include "../arcade.hpp"
#include "dimensions.hpp"

namespace pinball::bottle_row {

struct Sight {
    float x = 0;
    float z = LowRail + Pitch + .16f;
};

struct Controls {
    Sight aim;
    bool start = false;
    bool trigger = false;
};

inline constexpr float Opening = 1.85f;
inline constexpr float Cycle = .26f;          // seconds for the spring to settle
inline constexpr float Reset = 1.28f;         // a fallen target rises on its own
inline constexpr float Drop = .20f;
inline constexpr float Rise = .28f;

// The view and the scoring test use the same upright profile. A shot beside a
// bottle's neck, or just above the brim of the tin hat, passes through.
template<std::size_t N> bool within(const Band (&profile)[N], float x, float z) {
    if (z < profile[0].z) return false;
    for (std::size_t k = 1; k < N; ++k) {
        if (z > profile[k].z) continue;
        const auto& from = profile[k - 1];
        const auto& to = profile[k];
        const float t = (z - from.z) / (to.z - from.z);
        return std::abs(x) <= from.half + (to.half - from.half) * t;
    }
    return false;
}

struct Target {
    Kind kind = Kind::Can;
    Sight hinge;
    float age = Reset;

    bool up() const { return age >= Reset; }
    float fall() const {
        if (up()) return 0;
        const float t = std::min({1.f, age / Drop, (Reset - age) / Rise});
        return t * t * (3 - 2 * t);
    }
    bool hit(Sight aim) const {
        if (!up() || std::abs(aim.x) > Opening) return false;
        const float x = aim.x - hinge.x;
        const float z = aim.z - hinge.z;
        switch (kind) {
        case Kind::Can: return within(Can, x, z);
        case Kind::Bottle: return within(Bottle, x, z);
        case Kind::Tin: return within(Tin, x, z);
        }
        return false;
    }
};

inline float wrap(float x) {
    const float length = HalfRun * 2;
    return x - length * std::floor((x + HalfRun) / length);
}

// The reward is based on accuracy. Points keep track of difficult targets and streaks.
inline int prize(int hits) {
    if (hits == Shots) return 8;
    if (hits >= 18) return 5;
    if (hits >= 14) return 3;
    if (hits >= 8) return 1;
    return 0;
}

class Game final : public Arcade {
    bool held = false;
    bool startHeld = false;
    double paidAt = 0;

    std::string status() const override {
        return std::to_string(Shots - fired) + " LEFT " + std::to_string(hits) + " HIT";
    }
    void start() {
        beginGame();
        hits = 0;
        fired = 0;
        streak = 0;
        lastPoints = 0;
        longest = 0;
        sinceShot = Cycle;
        for (auto& target : targets) target.age = Reset;
        say("TWENTY SHOTS", .8);
    }
    void advance(float elapsed) {
        static constexpr float speeds[Lanes] = {.44f, -.59f, .74f};
        const float speed = phase == Phase::Playing ? 1 + float(fired / 5) * .2f : .65f;
        for (int row = 0; row < Lanes; ++row) {
            const float step = speeds[row] * elapsed * speed;
            travel[row] = wrap(travel[row] + step);
            for (int k = 0; k < PerLane; ++k) {
                Target& target = targets[row * PerLane + k];
                target.hinge.x = wrap(target.hinge.x + step);
                target.age = std::min(Reset, target.age + elapsed);
            }
        }
    }
    void shoot(Sight aim) {
        ++fired;
        sinceShot = 0;
        impact = aim;
        lastPoints = 0;
        for (auto& target : targets) {
            if (!target.hit(aim)) continue;
            target.age = 0;
            ++hits;
            ++streak;
            longest = std::max(streak, longest);
            const int multiple = std::min(3, 1 + (streak - 1) / 3);
            const char* name;
            int points;
            if (target.kind == Kind::Can) {
                name = "CAN";
                points = 100;
                play(Sound::Clunk);
            } else if (target.kind == Kind::Bottle) {
                name = "BOTTLE";
                points = 150;
                play(Sound::Target);
            } else {
                name = "TIN";
                points = 250;
                play(Sound::Clank);
            }
            lastPoints = multiple * points;
            score += lastPoints;
            say(std::string(name) + " +" + std::to_string(lastPoints) + " X" + std::to_string(multiple), .54);
            break;
        }
        if (!lastPoints) {
            streak = 0;
            play(Sound::Nudge);
            say("MISS", .42);
        }
        if (fired == Shots) {
            phase = Phase::Bonus;
            paidAt = now + 1.35;
            say(std::to_string(hits) + " OF 20 HIT", 1.35);
        }
    }

public:
    std::array<Target, Count> targets{};
    std::array<float, Lanes> travel{};
    Sight impact;
    int fired = 0;
    int hits = 0;
    int streak = 0;
    int longest = 0;
    int lastPoints = 0;
    float sinceShot = Cycle;

    Game() : Arcade(Shots) {
        for (int k = 0; k < Count; ++k) {
            targets[k].kind = Order[k];
            targets[k].hinge = {(2 * (k % PerLane) + 1) * HalfRun / PerLane - HalfRun, LowRail + (k / PerLane) * Pitch};
        }
    }

    void tick(const Controls& controls, float elapsed) {
        now += elapsed;
        sinceShot += elapsed;
        rest();
        if (idle() && controls.start && !startHeld) {
            start();
        } else if (phase == Phase::Playing && controls.trigger && !held && sinceShot >= Cycle) {
            shoot(controls.aim);             // against the target positions visible before this tick
        } else if (phase == Phase::Bonus && now >= paidAt) {
            finishGame(prize(hits));
        }
        startHeld = controls.start;
        held = controls.trigger;
        advance(elapsed);
        if (phase == Phase::Attract) lampsAtRest();
        else for (int k = 0; k < Shots; ++k) lamps[k] = k < Shots - fired ? 1.f : 0.f;
        speak(1);
    }
};

}
