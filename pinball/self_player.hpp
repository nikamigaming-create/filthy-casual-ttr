// The table plays itself: for the tests outside the game, and for a test inside it.
#pragma once
#include "game.hpp"
#include <random>

namespace pinball {

// A player who sees where the ball is and has the reactions of a person: sometimes early, sometimes late.
class Player {
    std::mt19937 chance;
    float skill;
    struct Hand {
        float at = .6f;             // how far along the flipper the ball may roll before it is hit
        double until = 0, after = 0;
        bool catching = false;
    } hands[2];
    double pullStarted = -1;

    float even(float low, float high) { return std::uniform_real_distribution<float>(low, high)(chance); }

public:
    Player(unsigned seed, float skill) : chance(seed), skill(skill) {}

    Controls play(const Game& game, double now) {
        Controls c;
        for (int side = 0; side < 2; ++side) {
            const Flipper& flipper = side ? game.table.right : game.table.left;
            Hand& hand = hands[side];
            const Ball* closest = nearest(game, flipper);
            if (hand.catching) {
                // Hold the ball still on the raised flipper, then let it roll to the place that makes the wanted shot.
                const bool lies = closest && length(closest->speed) < .05f && now > hand.until - 2.2;
                if (lies || !closest || now > hand.until) hand = {aim(game, side) + even(-.12f, .12f) * (1 - skill), 0, now + (lies ? .02 : .1), false};
            } else if (now > hand.until && now > hand.after && closest && comes(flipper, *closest, hand.at)) {
                hand.until = now + even(.12f, .22f), hand.after = hand.until + .06;
                hand.at = aim(game, side) + even(-.25f, .25f) * (1 - skill);
            } else if (now > hand.after && closest && closest->speed.y < 0 && length(closest->speed) < .9f && along(flipper, *closest) < .5f && closest->at.y > .28f && even(0, 1) < .3f * skill) {
                hand.catching = true, hand.until = now + 2.5;
            }
            (side ? c.right : c.left) = hand.catching || now < hand.until;
        }
        if (game.phase == Game::Phase::Attract) c.start = true;
        if (game.table.ballWaits()) {
            if (pullStarted < 0) pullStarted = now;
            if (now - pullStarted > .8) c.letGo = true, c.pulled = even(.35f, .85f), pullStarted = -1;
        }
        if (even(0, 1) < .0004f + .004f * std::max(0.f, .6f - skill)) c.nudge = {even(-.25f, .25f), even(0, .2f)};
        return c;
    }

private:
    // Where on the flipper to hit a ball that rolls down from a catch: the table says which shot its lamps ask for.
    float aim(const Game& game, int side) {
        const auto aims = game.aims(side);
        const auto any = [&]() -> const Aim& { return aims[int(chance() % unsigned(aims.count))]; };
        for (int tries = 0; tries < 6; ++tries) {
            const Aim& wanted = any();
            if (game.lamps[std::size_t(wanted.lamp)] > .3f || even(0, 1) < .3f) return wanted.at;
        }
        return any().at;
    }

    static const Ball* nearest(const Game& game, const Flipper& flipper) {
        const Ball* best = nullptr;
        for (const auto& ball : game.table.balls) {
            const float along_ = (ball.at.x - flipper.pivot.x) * flipper.side;
            if (ball.where == Where::Wood && ball.at.y < .36f && ball.speed.y < .3f && along_ > -.09f && along_ < .14f && (!best || ball.at.y < best->at.y)) best = &ball;
        }
        return best;
    }

    static bool comes(const Flipper& flipper, const Ball& ball, float wanted) {
        const Vec way = (flipper.tip() - flipper.pivot) * (1 / data::FlipperLength), from = ball.at - flipper.pivot;
        const float off = std::abs(way.x * from.y - way.y * from.x), soon = off + ball.speed.y * .02f;
        return soon < .044f && along(flipper, ball) > wanted && along(flipper, ball) < 1.25f;
    }

public:
    // How far along the flipper a ball is: 0 at the pivot, 1 at the tip.
    static float along(const Flipper& flipper, const Ball& ball) {
        return dot(ball.at - flipper.pivot, flipper.tip() - flipper.pivot) / (data::FlipperLength * data::FlipperLength);
    }
};
}
