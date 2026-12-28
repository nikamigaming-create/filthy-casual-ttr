// Lets Scrap Boxers fight without New Vegas, over thousands of fights, and says whether it holds together and is fair.
//   scrap-boxers-test.exe [games] [seed]        a line "FAILED ..." and exit code 1 when something is wrong
#include "../pinball/scrap_boxers/self_player.hpp"
#include <cstdio>
#include <cstdlib>
using namespace pinball;
using namespace pinball::scrap_boxers;

namespace {
int wrong = 0;
void check(bool right, const std::string& what) {
    if (!right) ++wrong;
    printf("%s %s\n", right ? "ok    " : "FAILED", what.c_str());
}

constexpr float Frame = 1 / 60.f;

void startFight(Game& game) {
    Controls start;
    start.start = true;
    game.tick(start, Frame);
    while (game.stage != Game::Stage::Fighting) game.tick({}, Frame);
}

// Two boxers without a rival's will: what one blow does.
void blows() {
    const auto strike = [](Boxer& boxer, bool guard, float seconds) {
        Orders orders;
        orders.strike[Left] = !guard, orders.guard[Right] = guard;
        bool landed = false;
        for (float t = 0; t < seconds; t += Frame) landed = boxer.tick(orders, Frame)[Left] || landed;
        return landed;
    };
    Boxer boxer;
    check(strike(boxer, false, .3f), "a blow lands");
    check(!strike(boxer, false, 1), "a lever held forward strikes only once");
    boxer.rise();
    strike(boxer, true, 1);
    check(boxer.arms[Right].guarding(), "an arm stays up");
    strike(boxer, true, 1.6f);
    check(!boxer.arms[Right].guarding() || boxer.arms[Right].strength < .4f, "but not for ever");

    Game game;
    startFight(game);
    check(game.gamesBegun == 1 && game.beaten == 0, "a coin begins a game");
    Controls hold;
    hold.levers.guard = {true, true};
    int stopped = 0;
    for (int k = 0; k < 60 * 6; ++k) game.tick(hold, Frame);
    stopped = game.tally.stopped + game.tally.parried;
    check(stopped > 0 && game.tally.taken <= stopped, "a guard stops blows");
}

struct Outcome { double beaten[RivalCount]{}, minutes = 0; int games = 0; };

Outcome playMany(float skill, int games, unsigned seed) {
    Game game;
    SelfPlayer player(seed, skill);
    double now = 0, began = 0;
    int stage = -1;
    std::string tooLong;
    while (game.tally.games <= games) {
        game.tick(player.play(game, now), Frame), now += Frame;
        game.sounds.clear(), game.events.clear();
        if (int(game.stage) != stage) stage = int(game.stage), began = now;
        if (now - began > 100 && game.phase == Arcade::Phase::Playing) return check(false, "a fight comes to an end"), Outcome{};
        if (game.line.size() > Game::LineLetters && game.line != tooLong) tooLong = game.line, check(false, "too long for the display: " + game.line);
        for (const Boxer* boxer : {&game.kid, &game.other})
            if (!std::isfinite(boxer->neck) || !std::isfinite(boxer->nod) || std::abs(boxer->sway[0]) > .5f || std::abs(boxer->sway[1]) > .5f) return check(false, "nobody leaves its place"), Outcome{};
        for (const auto& head : game.heads)
            if (std::abs(head.at[0]) > RingHalf || std::abs(head.at[1]) > RingHalf || head.at[2] > .7f) return check(false, "a head stays in the ring"), Outcome{};
    }
    Outcome out;
    const auto& t = game.tally;
    printf("skill %.1f: %d games, middle game %.0f s\n", skill, t.games - 1, now / t.games);
    for (int k = 0; k < RivalCount; ++k) {
        const auto rival = std::size_t(k);
        out.beaten[k] = t.met[rival] ? double(t.beaten[rival]) / t.met[rival] : 0;
        printf("  %-14s met %5d  beaten %3.0f%%  a fight takes %.0f s\n", Rivals[k].name, t.met[rival], 100 * out.beaten[k], t.met[rival] ? t.seconds[rival] / t.met[rival] : 0);
    }
    const double fights = t.met[0] + t.met[1] + t.met[2];
    printf("  a fight: hits %.1f, counters %.1f, taken %.1f, stopped %.1f, parried %.1f, rages %.1f, weak springs %.2f; champions %d\n", t.hits / fights, t.counters / fights, t.taken / fights, t.stopped / fights, t.parried / fights, t.rages / fights, t.weak / fights, t.champions);
    return out;
}
}

int main(int count, char** words) {
    const int games = count > 1 ? atoi(words[1]) : 1000;
    const unsigned seed = count > 2 ? unsigned(atoi(words[2])) : 1;
    blows();
    const Outcome wild = playMany(0, games, seed), fair = playMany(.5f, games, seed), good = playMany(.9f, games, seed);
    check(wild.beaten[0] > .15 && wild.beaten[0] < .7, "somebody who only hits beats the butler now and then");
    check(wild.beaten[2] < .25, "but hardly ever the auditor");
    check(fair.beaten[0] > .5, "somebody who plays along beats the butler more often than not");
    check(good.beaten[0] > fair.beaten[0] && good.beaten[1] > fair.beaten[1] && good.beaten[2] > fair.beaten[2], "who guards well does better against all three");
    check(good.beaten[0] > good.beaten[1] && good.beaten[1] > good.beaten[2], "each rival is harder than the one before");
    check(good.beaten[2] > .3, "and all three can be beaten");
    printf(wrong ? "FAILED\n" : "good\n");
    return wrong ? 1 : 0;
}
