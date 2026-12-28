// Lets a pinball table play itself for many games without New Vegas, and tells what every table must hold to.
#pragma once
#include "../pinball/self_player.hpp"
#include <cstdio>
#include <cstdlib>
#include <vector>

struct Count {
    const char* name;
    int times;
    bool needed;                 // it has to happen at least once
};

// ``inside`` says where no ball may ever be, ``watch`` sees every ball in every tick. The game keeps its tallies.
template<class Game, class Inside, class Watch> bool playGames(Game& game, int games, unsigned seed, float skill, const Inside& inside, const Watch& watch) {
    using namespace pinball;
    using Phase = typename Game::Phase;
    Player player(seed, skill);
    double now = 0, ballBegan = 0;
    int escaped = 0, balls = 0;
    std::string tooLong;
    auto before = game.table.balls;
    std::vector<double> scores, times;
    auto phase = game.phase;
    while (game.tally.games <= games) {
        game.tick(player.play(game, now), 1.f / 120), now += 1. / 120;
        for (std::size_t k = 0; k < before.size(); ++k) {
            Ball& ball = game.table.balls[k];
            const Ball& was = before[k];
            const bool onTheTable = ball.at.x > 0 && ball.at.x < data::Width && ball.at.y > 0 && ball.at.y < 1.45f && std::isfinite(ball.speed.x) && std::isfinite(ball.speed.y);
            const bool lost = ball.where == Where::Wood && (!onTheTable || (inside(ball) && !(was.where == Where::Wood && inside(was))));
            if (lost && ++escaped < 6) printf("astray: from %d %.3f %.3f speed %.2f %.2f to %.3f %.3f\n", int(was.where), was.at.x, was.at.y, was.speed.x, was.speed.y, ball.at.x, ball.at.y);
            if (ball.where == Where::Wood && !onTheTable) ball = {};
            watch(ball);
        }
        if (game.tally.balls != balls) balls = game.tally.balls, ballBegan = now;
        if (now - ballBegan > 1200) {
            printf("FAILED one ball for 20 minutes, phase %d, line '%s'\n", int(game.phase), game.line.c_str());
            for (const auto& ball : game.table.balls) printf("  %d at %.3f %.3f speed %.2f %.2f, hole %d, rail %.2f\n", int(ball.where), ball.at.x, ball.at.y, ball.speed.x, ball.speed.y, ball.holder, ball.along);
            return false;
        }
        if (phase == Phase::Playing && game.phase == Phase::Bonus) times.push_back(now - ballBegan);
        if (phase != Phase::Over && game.phase == Phase::Over) scores.push_back(game.score);
        before = game.table.balls, phase = game.phase;
        game.sounds.clear();
        if (game.line.size() > Game::LineLetters && game.line != tooLong) tooLong = game.line, ++escaped, printf("FAILED too long for the display: %s\n", game.line.c_str());
    }
    std::sort(scores.begin(), scores.end()), std::sort(times.begin(), times.end());
    const auto share = [](const std::vector<double>& all, int tenths) { return all[all.size() * std::size_t(tenths) / 10]; };
    printf("%d games, %d balls, %.0f hours. Ball time: middle %.0f s, tenth %.0f s, ninth tenth %.0f s, longest %.0f s\n", games, game.tally.balls, now / 3600, share(times, 5), share(times, 1), share(times, 9), times.back());
    printf("Scores: middle %.0f, tenth %.0f, ninth tenth %.0f, best %.0f\n", share(scores, 5), share(scores, 1), share(scores, 9), scores.back());
    if (game.tally.searches > game.tally.balls / 10) printf("FAILED the ball lies still too often\n"), ++escaped;
    return !escaped;
}

// What happens on every table, and then what happens on this one.
inline bool allSeen(const pinball::Game& game, std::vector<Count> own) {
    const auto& t = game.tally;
    std::vector<Count> rows = {{"rides", t.rides, true}, {"rolled back", t.rolledBack, true}, {"jackpots", t.jackpots, true}, {"supers", t.supers, true}, {"skill shots", t.skillShots, true}, {"combos", t.combos, true}, {"loops", t.loops, true},
                               {"spinner", t.spins, true}, {"kickbacks", t.kickbacks, true}, {"saves", t.saves, true}, {"tilts", t.tilts, false}, {"extra balls", t.extras, true}, {"lanes done", t.lanesDone, true}, {"searches", t.searches, false}};
    rows.insert(rows.end(), own.begin(), own.end());
    bool good = true;
    for (const auto& row : rows) {
        printf("  %-16s %7d  %.3f a ball\n", row.name, row.times, double(row.times) / t.balls);
        if (row.needed && !row.times) printf("FAILED never: %s\n", row.name), good = false;
    }
    return good;
}

// Catches a ball on a raised flipper, lets it roll and hits it at every moment: which shot does each place on the flipper make?
inline int printShots(const pinball::data::Layout& layout) {
    using namespace pinball;
    for (int side = 0; side < 2; ++side) {
        for (int k = 0; k <= 36; ++k) {
            Table table(layout);
            Flipper& flipper = side ? table.right : table.left;
            const float wanted = .20f + .025f * float(k);
            table.serve();
            table.release(0, {side ? .690f - .1025f : .1025f, .40f}, {0, -.2f});
            std::string way;
            bool hit = false;
            float across = 0;                    // where the ball first comes to the middle of the table
            for (int step = 0; step < 14000; ++step) {
                if (step >= 6000 && Player::along(flipper, table.balls[0]) > wanted) hit = true;
                flipper.pressed = step < 6000 || hit;
                table.step();
                if (hit && !across && table.balls[0].at.y > .72f) across = table.balls[0].at.x;
                for (const auto& event : table.events) {
                    if (event.what == Happening::OntoRail) way += " RAIL";
                    if (event.what == Happening::OverTheTop) way += " over the top";
                    if (event.what == Happening::Entered && way.size() < 60) way += " zone" + std::to_string(event.which);
                    if (event.what == Happening::Hit && way.size() < 60) way += " part" + std::to_string(event.which);
                }
                table.events.clear();
            }
            printf("%s flipper at %.3f, across at %.3f:%s\n", side ? "right" : "left ", wanted, across, way.c_str());
        }
    }
    return 0;
}

inline int trace(pinball::Game& game, int games, unsigned seed) {
    pinball::Player player(seed, .8f);
    double now = 0;
    while (game.tally.games <= games && now < 600) {
        game.tick(player.play(game, now), 1.f / 120), now += 1. / 120;
        for (const auto& ball : game.table.balls)
            if (ball.where != pinball::Where::Gone) printf("%.4f %.4f %.4f %d\n", game.table.place(ball).x, game.table.place(ball).y, game.table.place(ball).z, int(ball.where));
    }
    return 0;
}

inline int verdict(bool good) {
    printf(good ? "good\n" : "FAILED\n");
    return good ? 0 : 1;
}
