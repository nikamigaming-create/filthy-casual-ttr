// A hand on each lever, in a headset: push it away to strike, pull it back to guard.
#pragma once
#include "../headset.hpp"
#include "../machine.hpp"
#include "game.hpp"

namespace pinball::scrap_boxers {

class Hands {
    struct Grip { bool holds = false, struck = false; float from = 0; };
    std::array<Grip, 2> grips;
    bool startHeld = true;

    static constexpr float Reach = .15f;                 // how near a hand must be to a knob, in metres
    static constexpr float Travel = .075f;               // how far it moves for a whole push
    static constexpr float Strikes = .55f, Rearms = .25f, Guards = -.40f;       // of a whole push

public:
    std::array<float, 2> levers{};                       // 1 pushed away, -1 pulled back

    Controls read(const Palms& palms) {
        using namespace headset;
        Controls controls;
        for (std::size_t side = 0; side < 2; ++side) {
            const Hand hand = side ? headset::Right : headset::Left;
            const scene::Vec knob{side ? LeverX : -LeverX, LeverY, LeverZ + LeverLong};
            const bool closed = pressed(hand, Trigger) || pressed(hand, headset::Grip);
            auto& grip = grips[side];
            if (!closed) grip = {};
            else if (!grip.holds && scene::distance(palms[side], knob) < Reach) grip = {true, false, palms[side].y};
            float& lever = levers[side];
            lever = grip.holds ? std::clamp((palms[side].y - grip.from) / Travel, -1.f, 1.f) : 0;
            if (lever > Strikes) grip.struck = true;
            else if (lever < Rearms) grip.struck = false;
            controls.levers.strike[side] = grip.struck, controls.levers.guard[side] = lever < Guards;
        }
        const bool start = pressed(headset::Right, LowButton) || pressed(headset::Left, LowButton);
        controls.start = start && !startHeld;
        startHeld = start;
        return controls;
    }
};
}
