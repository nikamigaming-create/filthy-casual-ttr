// A pinball table as a machine: flippers, plunger and shoves from keys, from hands in a headset, or from the test player.
#pragma once
#include "headset.hpp"
#include "machine.hpp"
#include "self_player.hpp"
#include "table_view.hpp"

namespace pinball {

class PinballMachine : public Machine {
    headset::Hands hands;
    std::unique_ptr<Player> selfPlayer;
    double shoveAt = 0;

    void play(const Controls& controls, float passed) { game().tick(controls, passed); }

protected:
    float pulled = 0;                              // how far the plunger is drawn, 0 to 1

    void hearBalls(Speaker& speaker, Form* here, double now) {
        float fastest = 0;
        bool onRail = false;
        for (const auto& ball : game().table.balls) {
            if (ball.where == Where::Wood) fastest = std::max(fastest, length(ball.speed));
            if (ball.where == Where::Rail) onRail = true;
        }
        speaker.balls(here, fastest, onRail, now);
    }

public:
    Game& game() override = 0;
    TableView& view() override = 0;

    void sit(bool longer) override {
        hands.begin(), selfPlayer.reset(), pulled = 0;
        game().ballsPerGame = longer ? 5 : 3;
    }
    // The middle between the front rail and the score, and all of the table from the one to the other.
    Stance stance() const override { return {43, 29, 64}; }
    const char* hint(bool worn) const override {
        return worn ? "Triggers flip. Take the plunger with your right hand, pull and let go. Push the cabinet to shove it. A starts, B leaves."
                    : "A and D flip. Hold and let go Space for the plunger. W, Q and R shove. E leaves.";
    }
    bool within(scene::Vec eye) const override { return eye.y > -1.6f && eye.y < 2.8f && std::abs(eye.x - .375f) < 1.7f; }

    void idle(float passed) override {
        pulled = 0;
        play({}, passed);
    }
    void flat(const Buttons& buttons, float passed, double now) override {
        Controls controls;
        controls.left = buttons.down(FlipLeft), controls.right = buttons.down(FlipRight);
        if (game().idle()) controls.start = buttons.fresh(Start);
        else if (buttons.down(Plunge) && game().table.ballWaits()) pulled = std::min(1.f, pulled + passed / 1.1f);
        if (pulled > 0 && (game().idle() || !buttons.down(Plunge) || !game().table.ballWaits())) controls.letGo = true, controls.pulled = pulled, pulled = 0;
        if (now > shoveAt && (buttons.fresh(ShoveUp) || buttons.fresh(ShoveLeft) || buttons.fresh(ShoveRight))) {
            controls.nudge = {buttons.fresh(ShoveLeft) ? -.22f : buttons.fresh(ShoveRight) ? .22f : 0.f, buttons.fresh(ShoveUp) ? .26f : .06f};
            shoveAt = now + .15;
        }
        play(controls, passed);
    }
    void worn(const Palms& palms, float passed) override {
        const auto controls = hands.read(palms, game(), passed);
        pulled = hands.pulled;
        play(controls, passed);
    }
    void byItself(float passed, double now) override {
        if (!selfPlayer) selfPlayer = std::make_unique<Player>(1, .9f);
        play(selfPlayer->play(game(), now), passed);
    }
};
}
