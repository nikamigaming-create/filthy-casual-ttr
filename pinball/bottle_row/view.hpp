// The gallery's coordinates are measured on the floor under the shooting bench.
#pragma once
#include "aim.hpp"
#include "../model_view.hpp"

namespace pinball::bottle_row {

class View final : public ModelView {
    static constexpr float RightAngle = 1.5707963f;

    static scene::Vec marker(Sight aim, scene::Vec eye) {
        // Put the reticle just in front of the nearest part of the prop. Keep
        // it on the same screen ray, including for a player off centre.
        const scene::Vec target{aim.x, Range, aim.z};
        return target + (eye - target) * (.134f / std::max(.2f, Range - eye.y));
    }

    void rifle(Sight aim, float age) {
        const float x = std::clamp(aim.x, -Opening, Opening);
        const float z = std::clamp(aim.z, LowRail, LowRail + (Lanes - 1) * Pitch + .42f);
        const float depth = Range - AxleY;
        const float yaw = -std::atan2(x, depth);
        const float kick = std::max(0.f, 1 - age / .16f);
        const float elevation = std::atan2(z - AxleZ, std::hypot(depth, x)) + kick * .068f;
        native::move(node("Rifle"), placed({0, AxleY - .036f * kick, AxleZ}, yaw, elevation));
        native::hide(node("Flash"), age >= .079f);
    }

public:
    View() : ModelView({}, Shots, 1) {}

    void show(const Game& game, Sight aim, scene::Vec eye, float elapsed, bool occupied) {
        ModelView::show(game, elapsed);
        for (int lane = 0; lane < Lanes; ++lane) {
            const float step = std::fmod(game.travel[lane], .2f);
            native::move(node("Chain" + std::to_string(lane)), placed({step, 0, 0}));
        }
        for (int k = 0; k < Count; ++k) {
            const auto& target = game.targets[k];
            const auto number = std::to_string(k);
            native::move(node("Carrier" + number), placed({target.hinge.x, Range, target.hinge.z}));
            native::move(node("Target" + number), placed({}, 0, -RightAngle * target.fall()));
        }
        rifle(aim, game.sinceShot);
        const bool aiming = occupied && onBoard(aim) && game.phase == Arcade::Phase::Playing;
        native::hide(node("Sight"), !aiming);
        if (aiming) native::move(node("Sight"), placed(marker(aim, eye)));
        const bool struck = game.sinceShot < .18f && onBoard(game.impact);
        native::hide(node("Hit"), !struck || !game.lastPoints);
        native::hide(node("Miss"), !struck || game.lastPoints);
        if (struck) {
            const auto flash = placed(marker(game.impact, eye), 0, 0, .64f + game.sinceShot * 3);
            native::move(node(game.lastPoints ? "Hit" : "Miss"), flash);
        }
    }
};

}
