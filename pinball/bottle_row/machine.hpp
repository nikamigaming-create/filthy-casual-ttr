// Bottle Row uses the game's own first-person look, with a keyboard fallback.
// The diagnostic player moves the same sight and presses the same trigger.
#pragma once
#include "../machine.hpp"
#include "../headset.hpp"
#include "view.hpp"

namespace pinball::bottle_row {

class Machine final : public pinball::Machine {
    class Quiet final : public Talk {
        void answer(Sound, const Arcade&, double) override {}
    } quiet;

    Game rules;
    View model;
    Aim sight;
    SelfPlayer shooter;
    scene::Vec eyes{0, -.61f, 1.5f};
    bool occupied = false;
    bool bang = false;

    void play(Controls action, float elapsed) {
        const auto previous = rules.phase;
        const int used = rules.fired;
        rules.tick(action, elapsed);
        bang = rules.fired > used;
        if (previous == Arcade::Phase::Bonus && rules.phase == Arcade::Phase::Over)
            ::flat::log("Bottle Row: %d shots, %d hits, best streak %d.", rules.fired, rules.hits, rules.longest);
    }

    Sight look() const {
        static Script* const yaw = ::flat::compile("gallery yaw", "player.GetAngle Z", true);
        static Script* const down = ::flat::compile("gallery pitch", "player.GetAngle X", true);
        const float turn = float(::flat::number(yaw)) * Radians;
        const float pitch = float(::flat::number(down)) * Radians;
        const scene::Vec forward{std::sin(turn) * std::cos(pitch), std::cos(turn) * std::cos(pitch), -std::sin(pitch)};
        const auto ray = scene::inverseRotate(scene::world(model.field()), forward);
        return project(eyes.x, eyes.y, eyes.z, ray.x, ray.y, ray.z);
    }

    // The shared table hands group both mouse buttons with flipper keys. Here
    // the left mouse button and right trigger must be separate from A and D.
    static int read() {
        static Script* const controls = ::flat::compile("gallery keys", R"FC(int pressed
begin function {}
 let pressed := 0
 if (IsKeyPressed 256) || (GetRightTrigger > 60) || (IsKeyPressed 33)
  let pressed += 1
 endif
 if (IsKeyPressed 30) || (IsKeyPressed 203)
  let pressed += 2
 endif
 if (IsKeyPressed 32) || (IsKeyPressed 205)
  let pressed += 4
 endif
 if (IsKeyPressed 17) || (IsKeyPressed 200)
  let pressed += 8
 endif
 if (IsKeyPressed 31) || (IsKeyPressed 208)
  let pressed += 16
 endif
 SetFunctionValue pressed
end)FC");
        return int(::flat::number(controls));
    }

public:
    Game& game() override { return rules; }
    View& view() override { return model; }
    Talk& talk() override { return quiet; }
    Stance stance() const override { return {43, 2, 57}; }
    bool within(scene::Vec eye) const override {
        return std::abs(eye.x) < 1.5f && eye.y > -2.f && eye.y < .65f;
    }
    const char* hint(bool worn) const override {
        return worn ? "A starts. Aim along both hands and squeeze the rear trigger. B leaves."
                    : "Enter, Space or A starts. Look or use arrows to aim. Left click, F or RT fires. E or B leaves.";
    }

    void sit(bool) override {
        sight = {};
        shooter = {};
        if (!headset::atTable) {
            static Script* const allow = ::flat::compile("gallery look", "begin function {}\nEnablePlayerControls 0 0 0 0 1 0 0\nend");
            ::flat::number(allow);
        }
    }
    void idle(float elapsed) override {
        occupied = false;
        play({}, elapsed);
    }
    void flat(const Buttons& buttons, float elapsed, double) override {
        occupied = true;
        const auto keys = trial::keys();
        const int actions = keys ? (*keys & 1) : read();
        const int horizontal = int(bool(actions & 4)) - int(bool(actions & 2));
        const int vertical = int(bool(actions & 8)) - int(bool(actions & 16));
        sight.follow(look(), horizontal, vertical, elapsed);
        play({sight.at, buttons.fresh(Start), bool(actions & 1)}, elapsed);
    }
    void byItself(float elapsed, double) override {
        occupied = true;
        const Controls action = shooter.read(rules, sight.at, elapsed);
        sight.at = action.aim;
        play(action, elapsed);
    }
    void worn(const Palms& palms, float elapsed) override {
        occupied = true;
        const bool right = palms[headset::Right].y < palms[headset::Left].y;
        const auto rear = right ? headset::Right : headset::Left;
        const auto front = right ? headset::Left : headset::Right;
        const auto along = palms[front] - palms[rear];
        const bool steady = along.y > .10f;
        if (steady) sight.at = project(0, AxleY, AxleZ, along.x, along.y, along.z);
        const bool start = headset::pressed(rear, headset::LowButton) || headset::pressed(front, headset::LowButton);
        play({sight.at, start, steady && headset::pressed(rear, headset::Trigger)}, elapsed);
    }
    bool show(Speaker& speaker, Form* here, scene::Vec eye, float elapsed, double) override {
        eyes = eye;
        if (bang) speaker.shot(here, false);
        model.show(rules, occupied ? sight.at : Sight{}, eye, elapsed, occupied);
        return false;
    }
};

}
