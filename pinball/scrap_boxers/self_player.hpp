// Somebody at the levers who is not there: for the tests outside the game, and for a test inside it.
#pragma once
#include "game.hpp"
#include <random>

namespace pinball::scrap_boxers {

// Sees a blow coming a moment later than it begins, as people do. ``skill`` 0 only hits, 1 guards, waits and picks its moments.
class SelfPlayer {
    std::mt19937 chance;
    float skill;
    std::array<bool, 2> saw{};
    std::array<double, 2> guardFrom{-1, -1};               // for each arm; below 0 when it need not go up
    double nextBlow = 0;
    int side = Left;

    float even(float low, float high) { return std::uniform_real_distribution<float>(low, high)(chance); }

    void watch(const Boxer& other, double now) {
        for (std::size_t from = 0; from < 2; ++from) {
            const bool coming = other.arms[from].striking();
            const auto mine = std::size_t(across(int(from)));
            const float arrives = other.pace.draw + other.pace.fly;
            if (coming && !saw[from] && even(0, 1) < skill) guardFrom[mine] = now + std::max(even(.17f, .30f), arrives - even(.05f, .30f));
            if (!coming) guardFrom[mine] = -1;
            saw[from] = coming;
        }
    }

public:
    SelfPlayer(unsigned seed, float skill) : chance(seed), skill(skill) {}

    Controls play(const Game& game, double now) {
        Controls controls;
        controls.start = game.phase == Arcade::Phase::Attract;
        if (game.phase != Arcade::Phase::Playing || game.stage != Game::Stage::Fighting) return controls;
        watch(game.other, now);
        for (std::size_t k = 0; k < 2; ++k) controls.levers.guard[k] = guardFrom[k] > 0 && now > guardFrom[k];
        const bool open = game.rival.mood == Rival::Mood::Spent || game.other.arms[Left].move == Arm::Move::Dazed;
        const bool danger = controls.levers.guard[Left] || controls.levers.guard[Right] || (game.rival.mood == Rival::Mood::Raging && skill > .5f);
        if (now < nextBlow || (danger && !open)) return controls;
        controls.levers.strike[std::size_t(side)] = true;
        side = even(0, 1) < .75f ? across(side) : side;
        nextBlow = now + (open ? even(.18f, .30f) : even(.22f, .35f) + skill * even(.1f, .6f));
        return controls;
    }
};
}
