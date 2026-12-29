// Synthetic rounds use the same sight, trigger and target tests as the running machine.
#include "../pinball/bottle_row/aim.hpp"
#include <cstdio>
#include <cstdlib>

namespace {
using namespace pinball::bottle_row;
using Phase = pinball::Arcade::Phase;

void check(bool good, const char* why) {
    if (!good) {
        std::printf("FAILED %s\n", why);
        std::exit(1);
    }
}

void step(Game& game, float seconds) {
    for (int n = 0; n < 10; ++n) game.tick({}, seconds * .1f);
}

void start(Game& game) {
    game.tick({{}, true}, .01f);
    game.tick({}, .01f);
    check(game.phase == Phase::Playing && game.fired == 0 && game.score == 0, "a fresh round");
}

Sight middle(const Target& target) {
    return {target.hinge.x, target.hinge.z + .12f};
}

void shot(Game& game, bool hit) {
    Sight aim{0, .2f};
    if (hit) {
        for (const auto& target : game.targets) {
            if (target.up() && std::abs(target.hinge.x) < 1.50f) {
                aim = middle(target);
                break;
            }
        }
    }
    const int before = game.fired;
    game.tick({aim, false, true}, .01f);
    check(game.fired == before + 1, "one shot on a trigger edge");
    check((game.lastPoints > 0) == hit, "the selected target registers exactly once");
    step(game, .30f);
}

void mechanics() {
    Game game;
    const auto original = game.targets;
    step(game, .35f);
    check(game.targets[0].hinge.x > original[0].hinge.x && game.targets[5].hinge.x < original[5].hinge.x,
          "chains in opposite directions");
    check(game.fired == 0 && game.gamesBegun == 0, "no free plays in attract");
    const auto& bottle = original[1];
    check(bottle.kind == Kind::Bottle && bottle.hit(middle(bottle)), "bottle body");
    check(!bottle.hit({bottle.hinge.x + .061f, bottle.hinge.z + .31f}), "clear air beside the neck");
    check(bottle.hit({bottle.hinge.x + .021f, bottle.hinge.z + .31f}), "neck");
    const auto& hat = original[2];
    check(hat.hit({hat.hinge.x + .114f, hat.hinge.z + .34f}), "brim");
    check(!hat.hit({hat.hinge.x + .114f, hat.hinge.z + .39f}), "clear air above the brim");
    Target blocked = original[0];
    blocked.hinge.x = 1.96f;
    check(!blocked.hit(middle(blocked)), "the side shields block hidden targets");
    start(game);
    const auto aim = middle(game.targets[0]);
    game.tick({aim, false, true}, .01f);
    check(game.lastPoints == 100 && !game.targets[0].up(), "a can falls after one hit");
    for (int n = 0; n < 45; ++n) game.tick({aim, false, true}, .01f);
    check(game.fired == 1 && !game.targets[0].hit(middle(game.targets[0])), "held trigger and fallen target");
    step(game, 1);
    check(game.targets[0].up(), "spring reset");
    shot(game, true);
    shot(game, true);
    shot(game, true);
    check(game.streak == 4 && game.lastPoints >= 200, "double at four");
    shot(game, false);
    check(game.streak == 0 && game.longest == 4, "a miss breaks the streak");
    game.tick({{}, true}, .01f);
    check(game.gamesBegun == 1 && game.fired == 5, "Start never discards or recharges a live round");
}

void rounds() {
    for (int wanted = 0; wanted <= Shots; ++wanted) {
        Game game;
        start(game);
        for (int n = 0; n < Shots; ++n) shot(game, n < wanted);
        check(game.phase == Phase::Bonus && game.hits == wanted, "twenty shots, then settle");
        const double score = game.score;
        game.tick({{}, false, true}, .01f);
        check(game.fired == Shots && game.score == score && game.capsWon == 0, "no twenty-first shot or early payout");
        step(game, 1.40f);
        const int caps = wanted == 20 ? 8 : wanted >= 18 ? 5 : wanted >= 14 ? 3 : wanted >= 8 ? 1 : 0;
        check(game.phase == Phase::Over && game.capsWon == caps && game.records[0].score == score, "prizes and record");
        start(game);
        check(game.gamesBegun == 2 && game.capsWon == 0 && game.records[0].score == score, "record survives a replay");
    }
}

void sights() {
    const auto centre = project(0, -.61f, 1.48f, 0, 1, 0);
    check(centre.x == 0 && centre.z == 1.48f && onBoard(centre), "level sight");
    const auto rightDown = project(0, -.61f, 1.48f, .20f, 1.f, -.07f);
    check(rightDown.x > .9f && rightDown.x < 1 && rightDown.z < 1.2f, "right and down");
    check(!onBoard(project(0, 0, 1.4f, 0, -1, 0)), "looking away cannot hit");
    Aim aim;
    aim.follow(centre, 0, 0, .01f);
    aim.follow(centre, 1, 0, .1f);
    aim.follow(centre, 0, 0, .1f);
    check(aim.at.x > .1f, "released keys retain aim");
    aim.follow(rightDown, 0, 0, .01f);
    check(aim.at.x == rightDown.x, "look movement retakes aim");
}

void simulated() {
    for (int rate : {20, 30, 60, 90, 144}) {
        const float frame = 1.f / rate;
        for (int seed = 0; seed < 20; ++seed) {
            Game game;
            SelfPlayer player;
            Sight at;
            step(game, float(seed) * .47f);
            start(game);
            for (int n = 0; n < rate * 35 && game.phase != Phase::Over; ++n) {
                const auto controls = player.read(game, at, frame);
                at = controls.aim;
                game.tick(controls, frame);
                check(game.line.size() <= game.LineLetters, "display text fits the panel");
                for (const auto& target : game.targets) check(std::abs(target.hinge.x) <= HalfRun, "chain wraps inside the case");
            }
            if (game.phase != Phase::Over || game.fired != Shots || game.hits < 12)
                std::printf("rate %d, start %d: %d shots, %d hits\n", rate, seed, game.fired, game.hits);
            check(game.phase == Phase::Over && game.fired == Shots && game.hits >= 12, "diagnostic player completes a round");
        }
    }
}
}

int main() {
    mechanics();
    rounds();
    sights();
    simulated();
    std::puts("Bottle Row: good");
}
