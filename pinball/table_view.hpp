// Shows what every pinball table has besides a machine's lamps and words: balls, flippers, plunger, gate, spinner and targets.
#pragma once
#include "game.hpp"
#include "model_view.hpp"

namespace pinball {
class TableView : public ModelView {
public:
    // A target that goes down into the wood, with the name of its model.
    struct Dropping { int part; const char* name; };

private:
    const data::Row<Dropping> targets;
    std::array<float, MostParts> sunk{};

    void showBalls(const Game& game) {
        for (int k = 0; k < model::ShownBalls; ++k) {
            const auto ballNode = node("Ball" + std::to_string(k));
            const bool known = k < MostBalls;
            const Ball ball = known ? game.table.balls[std::size_t(k)] : Ball{};
            const bool seen = game.table.seen(ball);
            native::hide(ballNode, !seen);
            if (!seen) continue;
            const auto spot = game.table.place(ball);
            native::move(ballNode, placed({spot.x, spot.y, spot.z + data::BallRadius}));
        }
    }

    void showTargets(const Game& game, float seconds) {
        for (const auto& [part, name] : targets) {
            float& down = sunk[std::size_t(part)];
            const float wanted = game.table.there[std::size_t(part)] ? 0.f : 1.f;
            if (down == wanted) continue;
            down += std::clamp(wanted - down, -6 * seconds, 9 * seconds);
            Transform to = scene::local(node(name));
            to.p.z = -.042f * Units * down;
            native::move(node(name), to);
        }
    }

    void showSpinner(const Game& game) {
        const auto at = scene::local(node("Spinner")).p * (1 / Units);
        native::move(node("Spinner"), placed(at, 0, game.spinnerTurn));
    }

    void showKicks(const Game& game) {
        for (int k = 0; k < 3; ++k) native::hide(node("BumperGlow" + std::to_string(k + 1)), game.bumperGlow[std::size_t(k)] < .3f);
        for (int k = 0; k < 2; ++k) native::hide(node("SlingGlow" + std::to_string(k + 1)), game.slingGlow[k] < .3f);
    }

public:
    TableView(const data::Layout& layout, data::Row<model::Miniature> miniatures, data::Row<Dropping> targets, int screens)
        : ModelView(miniatures, layout.lamps, screens), targets(targets) {}

    ~TableView() { leave(); }

    // Every target stands again, as the model was found.
    void leave() override {
        if (ready()) for (const auto& target : targets) {
            Transform up = scene::local(node(target.name));
            up.p.z = 0;
            native::move(node(target.name), up);
        }
        sunk.fill(0);
        ModelView::leave();
    }

    using ModelView::show;
    void show(const Game& game, float pulled, float seconds) {
        ModelView::show(game, seconds);
        showBalls(game);
        native::move(node("FlipperLeft"), placed({data::LeftPivotX, data::PivotY, 0}, game.table.left.lift));
        native::move(node("FlipperRight"), placed({data::RightPivotX, data::PivotY, 0}, -game.table.right.lift));
        native::move(node("Plunger"), placed({data::ShooterX, -.045f * pulled, .0185f}));
        native::hide(node("LoopGate"), !game.table.there[std::size_t(Part::LoopGate)]);
        showSpinner(game);
        showTargets(game, seconds);
        showKicks(game);
    }
};
}
