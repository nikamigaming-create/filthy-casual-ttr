// One game that the table plays by itself, always in the same way, so that a film can show any moment of it.
#pragma once
#include "../self_player.hpp"
#include "story.hpp"

namespace pinball::funhouse {

struct Take {
    static constexpr int Rate = 240;             // steps a second

    Game game;
    Story story;
    double now = 0;

    explicit Take(unsigned seed) : player(seed, .95f) {}

    Controls step() {
        now = double(steps++) / Rate;
        const Controls hands = player.play(game, now);
        game.tick(hands, 1.f / Rate);
        story.tick(game, 1.f / Rate);
        return hands;
    }
    // What was to be heard since the last call.
    void hush() {
        game.sounds.clear(), story.lines.clear(), story.shots.clear();
        story.explosions = story.nukes = story.bigNukes = 0;
    }

private:
    Player player;
    int steps = 0;
};

}
