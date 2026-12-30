// One boxer: two arms on springs and a head on another. It does what it is told, whether a player or a rival tells it.
//
// An arm that strikes draws back, flies, and returns; it hits as hard as its spring was wound. An arm that is held up
// stops what comes from that side until it is tired. One that comes up just in time throws the striker off balance.
// Every clean hit lifts the head a little. When it leaves its spring, the fight is over.
#pragma once
#include "ring_data.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>

namespace pinball::scrap_boxers {

enum Side { Left, Right };
constexpr int across(int side) { return 1 - side; }        // they face each other: my left fist meets the other's right side

// What a boxer is told to do, for as long as it is true.
struct Orders {
    std::array<bool, 2> strike{}, guard{};
};

// How fast a boxer strikes.
struct Pace {
    float draw = .06f, fly = .09f, back = .20f;             // seconds
};

struct Arm {
    enum class Move { Ready, Drawing, Flying, Returning, Dazed };

    Move move = Move::Ready;
    float gone = 0, whole = 1;                              // seconds since this move began, and how many it takes
    float spring = 1;                                       // wound up, 0 to 1
    float power = 0;                                        // of the blow that is on its way
    float strength = 1;                                     // to hold it up, 0 to 1
    float guardFor = -1;                                    // seconds it has been up; below 0 when it is not
    bool heavy = false;                                     // a blow that no guard stops altogether
    bool told = false;                                      // whether the order to strike still stands from before

    bool striking() const { return move == Move::Drawing || move == Move::Flying; }
    bool guarding() const { return guardFor >= 0; }
    float share() const { return std::min(1.f, gone / whole); }
    void begin(Move next, float seconds) { move = next, gone = 0, whole = seconds; }
};

// A head that has left its spring, in metres from the middle of the mat.
struct FlyingHead {
    std::array<float, 3> at{}, speed{};
    float turn = 0, spin = 0;                               // radians, radians a second

    void tick(float seconds) {
        constexpr float Pull = 3.2f;                        // lighter than ours: a small thing would be gone before one saw it
        constexpr float Lies = .036f * Size, Walls = RingHalf - .05f, Quarter = 1.5707963f;
        speed[2] -= Pull * seconds;
        for (int k = 0; k < 3; ++k) at[k] += speed[k] * seconds;
        for (int k = 0; k < 2; ++k)
            if (std::abs(at[k]) > Walls && at[k] * speed[k] > 0) speed[k] *= -.6f;           // the ropes
        if (at[2] < Lies && speed[2] < 0) {
            at[2] = Lies;
            speed[2] *= speed[2] < -.25f ? -.45f : 0;
            speed[0] *= .7f, speed[1] *= .7f, spin *= .6f;
        }
        turn += spin * seconds;
        const bool lies = at[2] <= Lies && speed[2] == 0;
        if (!lies) return;
        // It comes to rest on its face or on its back.
        const float flat = (2 * std::floor(turn / (2 * Quarter)) + 1) * Quarter;
        spin = 0, turn += (flat - turn) * std::min(1.f, 8 * seconds);
    }
};

class Boxer {
public:
    std::array<Arm, 2> arms;
    float neck = 0;                                         // how far the head is up, 1 when it comes off
    float calm = 9;                                         // seconds since it was last hit
    bool headOff = false;
    bool spent = false;                                     // its arms hang down and stop nothing
    bool unshaken = false;                                  // nothing stops its own blows, whether it is hit or thrown back
    Pace pace;

    // For whoever shows it: how it sways and how its head trembles, both on springs of their own.
    std::array<float, 2> sway{}, swaySpeed{};               // to its right, and backwards
    float nod = 0, nodSpeed = 0;

    void rise() { *this = {}; }
    void push(float right, float back) { swaySpeed[0] += right, swaySpeed[1] += back, nodSpeed += 9; }

    // Says which arms arrive at the other boxer in this tick.
    std::array<bool, 2> tick(const Orders& orders, float seconds) {
        std::array<bool, 2> lands{};
        calm += seconds;
        for (int side = 0; side < 2; ++side) lands[std::size_t(side)] = move(arms[std::size_t(side)], orders.strike[std::size_t(side)], orders.guard[std::size_t(side)], seconds);
        swing(seconds);
        return lands;
    }

    // ``weak``: springs that no longer hold a head down.
    void settle(float seconds, bool weak) {
        constexpr float After = 1.1f, Speed = .055f;
        if (calm > After && !weak && !headOff) neck = std::max(0.f, neck - Speed * seconds);
    }

    void daze(int side, float seconds) {
        Arm& arm = arms[std::size_t(side)];
        arm.begin(Arm::Move::Dazed, seconds);
        arm.guardFor = -1;
    }

private:
    bool move(Arm& arm, bool strike, bool guard, float seconds) {
        const bool fresh = strike && !arm.told;
        arm.told = strike;
        arm.gone += seconds;
        const bool over = arm.gone >= arm.whole;
        switch (arm.move) {
        case Arm::Move::Drawing:
            if (over) arm.begin(Arm::Move::Flying, pace.fly);
            return false;
        case Arm::Move::Flying:
            if (!over) return false;
            arm.begin(Arm::Move::Returning, pace.back);
            return true;
        case Arm::Move::Returning: case Arm::Move::Dazed:
            if (over) arm.begin(Arm::Move::Ready, 1);
            return false;
        default: break;
        }
        constexpr float Winding = .60f, Tiring = 2.2f, Resting = 1.1f, Weakest = .22f;       // seconds; the last one is a share
        arm.spring = std::min(1.f, arm.spring + seconds / Winding);
        const bool up = guard && !fresh && !spent && arm.strength > (arm.guarding() ? 0 : .25f);
        arm.guardFor = up ? std::max(0.f, arm.guardFor) + seconds : -1;
        arm.strength = std::clamp(arm.strength + (up ? -seconds / Tiring : seconds / Resting), 0.f, 1.f);
        if (fresh && !headOff && !spent) {
            arm.power = Weakest + (1 - Weakest) * arm.spring, arm.spring = 0;
            arm.begin(Arm::Move::Drawing, pace.draw);
        }
        return false;
    }

    void swing(float seconds) {
        constexpr float Pull = 160, Slowing = 9;
        for (int k = 0; k < 2; ++k) {
            swaySpeed[k] += (-Pull * sway[k] - Slowing * swaySpeed[k]) * seconds;
            sway[k] += swaySpeed[k] * seconds;
        }
        nodSpeed += (-420 * nod - 7 * nodSpeed) * seconds;
        nod += nodSpeed * seconds;
    }
};
}
