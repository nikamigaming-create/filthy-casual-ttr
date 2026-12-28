// Checks the hands of a headset without a headset: plunger, triggers, shoves and leaving at the pinball table, and the
// levers of Scrap Boxers.
#define NOMINMAX
#include <windows.h>
#undef near
#undef far
#include "../pinball/funhouse/game.hpp"
#include "../pinball/headset.hpp"
#include "../pinball/scrap_boxers/hands.hpp"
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

void checkLevers() {
    namespace ring = scrap_boxers;
    const scene::Vec knob{ring::LeverX, ring::LeverY, ring::LeverZ + ring::LeverLong};
    ring::Hands hands;
    std::array<scene::Vec, 2> palms{scene::Vec{-knob.x, knob.y, knob.z}, knob};
    const auto still = [](const ring::Controls& c) { return !c.levers.strike[0] && !c.levers.strike[1] && !c.levers.guard[0] && !c.levers.guard[1]; };
    hands.read(palms);
    palms[Right].y += .07f;
    check(still(hands.read(palms)), "an open hand moves no lever");
    palms[Right].y = knob.y;
    press(Right, "squeeze", 1);
    check(still(hands.read(palms)), "taking a lever does nothing yet");
    palms[Right].y = knob.y + .05f;
    auto controls = hands.read(palms);
    check(controls.levers.strike[1] && !controls.levers.strike[0], "pushing the right lever strikes with the right fist only");
    palms[Right].y = knob.y + .03f;
    check(hands.read(palms).levers.strike[1], "a lever half way back is still the same blow");
    palms[Right].y = knob.y + .01f;
    check(!hands.read(palms).levers.strike[1], "back in the middle it is ready for the next one");
    palms[Right].y = knob.y - .04f;
    check(hands.read(palms).levers.guard[1], "pulled back it guards");
    press(Left, "trigger", 1);
    hands.read(palms);
    palms[Left].y += .06f;
    controls = hands.read(palms);
    check(controls.levers.strike[0] && controls.levers.guard[1], "each hand has its own lever: one hits while the other guards");
    press(Right, "squeeze", 0);
    controls = hands.read(palms);
    check(!controls.levers.guard[1] && hands.levers[1] == 0, "a lever that is let go springs back");
    press(Left, "trigger", 0);
    hands.read(palms);
    palms[Left] = {-knob.x, knob.y + .5f, knob.z};
    press(Left, "trigger", 1);
    hands.read(palms);
    palms[Left].y += .07f;
    check(still(hands.read(palms)), "a hand far from the knob takes no lever");
    press(Left, "trigger", 0);
    press(Left, "primary_click", 1);
    check(hands.read(palms).start && !hands.read(palms).start, "X starts one game, however long it is held");
    press(Left, "primary_click", 0);
}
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

    checkLevers();

    press(Right, "secondary_click", 1);
    check(wantsToLeave(), "B leaves");
    check(input("trigger", Right, 8, 1, 0) == 1, "at the table the game does not see the trigger");
    atTable = false;
    check(input("trigger", Right, 8, 1, 0) == 0, "away from it the game does");
    check(input("thumbstick", Left, 8, 1, 0) == 0, "the sticks always belong to the game");
    printf(wrong ? "FAILED\n" : "good\n");
    return wrong ? 1 : 0;
}
