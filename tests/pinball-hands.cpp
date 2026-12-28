// Checks the hands of a headset at the pinball table without a headset: plunger, triggers, shoves and leaving.
#define NOMINMAX
#include <windows.h>
#undef near
#undef far
#include "../pinball/funhouse/game.hpp"
#include "../pinball/headset.hpp"
#include <cstdio>
using namespace pinball;
using namespace pinball::headset;

namespace {
int wrong = 0;
void check(bool right, const char* what) {
    printf("%s %s\n", right ? "ok    " : "FAILED", what);
    wrong += !right;
}
void press(Hand hand, const char* name, float value) { input(name, hand, 8, value, 0); }

constexpr float Frame = 1 / 90.f;
const scene::Vec Away{.375f, -.5f, .3f};
}

int main() {
    atTable = true;
    funhouse::Game game;
    Hands hands;
    std::array<scene::Vec, 2> palms{Away, Away};
    hands.read(palms, game, Frame);
    hands.read(palms, game, Frame);

    press(Right, "primary_click", 1);
    Controls controls = hands.read(palms, game, Frame);
    check(controls.start, "A starts a game");
    game.tick(controls, 1.f / 120);
    controls = hands.read(palms, game, Frame);
    check(!controls.start, "holding A does not start another one");
    press(Right, "primary_click", 0);
    for (int k = 0; k < 600 && !game.table.ballWaits(); ++k) game.tick({}, 1.f / 120);
    check(game.table.ballWaits(), "a ball waits at the plunger");

    press(Left, "trigger", 1);
    press(Right, "trigger", 1);
    controls = hands.read(palms, game, Frame);
    check(controls.left && controls.right && !hands.pulled, "triggers away from the plunger are the flippers");
    press(Left, "trigger", 0);
    press(Right, "trigger", 0);

    const scene::Vec knob{data::ShooterX, -.105f, .0185f};
    palms[Right] = knob;
    hands.read(palms, game, 10);          // slowly there
    press(Right, "trigger", 1);
    controls = hands.read(palms, game, Frame);
    check(!controls.right && !controls.letGo, "the hand that takes the plunger does not flip");
    bool onlyPulled = true;
    for (int k = 1; k <= 30; ++k) {
        palms[Right].y = knob.y - .0028f * float(k);
        controls = hands.read(palms, game, Frame);
        onlyPulled = onlyPulled && !controls.letGo && !controls.nudge.x && !controls.nudge.y;
    }
    check(onlyPulled, "pulling is only pulling");
    check(hands.pulled > .70f && hands.pulled < .82f, "a pull of 8 cm is about three quarters");
    press(Right, "trigger", 0);
    controls = hands.read(palms, game, Frame);
    check(controls.letGo && controls.pulled > .7f, "opening the hand lets the plunger go");
    controls = hands.read(palms, game, Frame);
    check(!controls.letGo, "only once");
    game.tick({}, 1.f / 120);

    palms = {scene::Vec{-.10f, .3f, .05f}, Away};
    hands.read(palms, game, 10);          // slowly there
    palms[Left].x += 1.f * Frame;
    controls = hands.read(palms, game, Frame);
    check(controls.nudge.x > .1f && controls.nudge.x < .31f, "a push against the left side shoves the ball to the right");
    palms[Left].x += 1.f * Frame;
    controls = hands.read(palms, game, Frame);
    check(!controls.nudge.x, "one push is one shove");
    for (int k = 0; k < 90; ++k) palms[Left].x += .2f * Frame, controls = hands.read(palms, game, Frame);
    check(!controls.nudge.x, "a hand that rests or moves slowly does nothing");
    palms[Left] = {.375f, .5f, .5f};
    hands.read(palms, game, 10);          // slowly there
    palms[Left].x += 2.f * Frame;
    controls = hands.read(palms, game, Frame);
    check(!controls.nudge.x, "waving above the glass does nothing");

    press(Right, "secondary_click", 1);
    check(hands.wantsToLeave(), "B leaves");
    check(input("trigger", Right, 8, 1, 0) == 1, "at the table the game does not see the trigger");
    atTable = false;
    check(input("trigger", Right, 8, 1, 0) == 0, "away from it the game does");
    check(input("thumbstick", Left, 8, 1, 0) == 0, "the sticks always belong to the game");
    printf(wrong ? "FAILED\n" : "good\n");
    return wrong ? 1 : 0;
}
