// Flat sighting and the test player use exactly the same target plane as a real shot.
#pragma once
#include "game.hpp"

namespace pinball::bottle_row {

inline Sight project(float x, float y, float z, float dx, float dy, float dz) {
    if (dy <= .001f || y >= Range) return {HalfRun + 1, 0};
    const float distance = (Range - y) / dy;
    return {x + dx * distance, z + dz * distance};
}

inline bool onBoard(Sight point) {
    return std::abs(point.x) <= Opening && point.z >= LowRail - .08f && point.z <= LowRail + (Lanes - 1) * Pitch + .48f;
}

// Follow the player's first-person look until the keyboard is used. The next
// movement of the camera takes the sight back from the arrow keys.
class Aim {
    Sight previous;
    bool keyboard = false;

public:
    Sight at;

    void follow(Sight look, int horizontal, int vertical, float elapsed) {
        const bool moving = horizontal != 0 || vertical != 0;
        if (moving) {
            if (!onBoard(at)) at = {};
            const float step = 1.32f * elapsed;
            at.x = std::clamp(at.x + horizontal * step, -Opening, Opening);
            at.z = std::clamp(at.z + vertical * step, LowRail, LowRail + (Lanes - 1) * Pitch + .42f);
            keyboard = true;
        } else if (!keyboard || std::abs(look.x - previous.x) > .005f || std::abs(look.z - previous.z) > .005f) {
            at = look;
            keyboard = false;
        }
        previous = look;
    }
};

// A diagnostic shooter. It has a limited traverse speed, fires single shots
// and can miss as a target crosses the end of a chain.
class SelfPlayer {
    int following = -1;
    float delay = .5f;

    static int next(const Game& game) {
        const int lane = game.fired % Lanes;
        int best = -1;
        for (int slot = 0; slot < PerLane; ++slot) {
            const int k = lane * PerLane + slot;
            const auto& target = game.targets[k];
            if (!target.up() || std::abs(target.hinge.x) > 1.50f) continue;
            if (best < 0 || std::abs(target.hinge.x) < std::abs(game.targets[best].hinge.x)) best = k;
        }
        return best;
    }

public:
    Controls read(const Game& game, Sight at, float elapsed) {
        if (game.phase != Arcade::Phase::Playing) return {at};
        delay -= elapsed;
        if (following < 0 || !game.targets[following].up() || std::abs(game.targets[following].hinge.x) > 1.76f)
            following = next(game);
        if (following < 0) return {at};
        const auto& target = game.targets[following];
        const float dx = target.hinge.x - at.x;
        const float dz = target.hinge.z + .12f - at.z;
        const float distance = std::hypot(dx, dz);
        if (distance > 0) {
            const float step = std::min(1.f, 3.8f * elapsed / distance);
            at.x += dx * step;
            at.z += dz * step;
            if (distance * (1 - step) > .045f) return {at};
        }
        if (delay > 0 || game.sinceShot < Cycle) return {at};
        following = -1;
        delay = .57f;
        return {at, false, true};
    }
};

}
