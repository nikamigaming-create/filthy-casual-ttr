// Plays the pinball table without New Vegas, over thousands of balls, and says whether it holds together.
//   pinball-table.exe [games] [seed] [skill 0..1]      a line "FAILED ..." and exit code 1 when something is wrong
//   pinball-table.exe story <games> <seed>             the little people act along; says whether all of it is seen
//   pinball-table.exe talk                             the voices take turns
//   pinball-table.exe trace <games> <seed>             writes where the ball was, for a picture
#include "../pinball/self_player.hpp"
#include "../pinball/story.hpp"
#include "../pinball/talk.hpp"
#include <cstdlib>
#include <cstring>
#include <set>
using namespace pinball;

bool sound(const Ball& ball) {
    if (ball.where != Where::Wood) return true;
    const bool inside = ball.at.x > 0 && ball.at.x < data::Width && ball.at.y > 0 && ball.at.y < 1.45f;
    return inside && std::isfinite(ball.speed.x) && std::isfinite(ball.speed.y);
}

// Catches a ball on a raised flipper, lets it roll and hits it at every moment: which shot does each place on the flipper make?
int shots() {
    for (int side = 0; side < 2; ++side) {
        for (int k = 0; k <= 36; ++k) {
            Table table;
            Flipper& flipper = side ? table.right : table.left;
            const float wanted = .20f + .025f * float(k);
            table.serve();
            table.release(0, {side ? .690f - .1025f : .1025f, .40f}, {0, -.2f});
            std::string way;
            bool hit = false;
            for (int step = 0; step < 14000; ++step) {
                if (step >= 6000 && Player::along(flipper, table.balls[0]) > wanted) hit = true;
                flipper.pressed = step < 6000 || hit;
                table.step();
                for (const auto& event : table.events) {
                    if (event.what == Happening::OntoCoaster) way += " COASTER";
                    if (event.what == Happening::OverTheTop) way += " over the top";
                    if (event.what == Happening::Entered && way.size() < 60) way += " zone" + std::to_string(event.which);
                    if (event.what == Happening::Hit && way.size() < 60) way += " part" + std::to_string(event.which);
                }
                table.events.clear();
            }
            printf("%s flipper at %.3f:%s\n", side ? "right" : "left ", wanted, way.c_str());
        }
    }
    return 0;
}

// The insides of the islands, where no ball may ever be.
bool insideAnIsland(const Ball& ball) {
    if (ball.where != Where::Wood) return false;
    const float x = ball.at.x, y = ball.at.y;
    const bool left = x > .090f && x < .260f && y > .920f && y < 1.030f, right = x > .530f && x < .600f && y > .920f && y < 1.030f;
    return left || right || (y > .848f && y < .905f && ((x > .150f && x < .186f) || (x > .510f && x < .543f)));
}

// The little people next to a game that plays itself: nobody may leave the table or come apart, and every play is seen.
int story(int games, unsigned seed) {
    Game game;
    Player player(seed, .9f);
    Story acted;
    std::set<int> lines, seen;
    std::size_t puffs = 0;
    int shots = 0, explosions = 0, nukes = 0, bigNukes = 0, bowled = 0;
    double now = 0;
    while (game.tally.games <= games) {
        game.tick(player.play(game, now), 1.f / 120), now += 1. / 120;
        const auto before = acted.actors;
        acted.tick(game, 1.f / 120);
        for (std::size_t k = 0; k < before.size(); ++k) {
            const Actor& a = acted.actors[k];
            bowled += before[k].alive() && a.doing == Actor::Doing::Flies;
            if (a.doing == Actor::Doing::Away) continue;
            seen.insert(int(a.doing));
            const bool onTheTable = a.at.x > 0 && a.at.x < data::Width && a.at.y > .2f && a.at.y < 1.5f && a.at.z >= 0 && a.at.z < 1;
            bool whole = true;
            for (const auto& bone : figure::pose(Story::stance(a)).bones) whole = whole && figure::size(bone.at) < 400;
            if (onTheTable && whole) continue;
            printf("FAILED person %d is %s at %.3f %.3f %.3f, doing %d\n", int(k), whole ? "off the table" : "in pieces", a.at.x, a.at.y, a.at.z, int(a.doing));
            return 1;
        }
        for (const auto& line : acted.lines) lines.insert(int(line.voice));
        shots += int(acted.shots.size()), explosions += acted.explosions, nukes += acted.nukes, bigNukes += acted.bigNukes;
        puffs = std::max(puffs, acted.effects.all().size());
        acted.lines.clear(), acted.shots.clear(), game.sounds.clear();
        acted.explosions = acted.nukes = acted.bigNukes = 0;
    }
    printf("%d games, %.1f hours: %d shots, %d thrown down, %d explosions, %d small nukes, %d big ones, %d different lines, %d puffs at most, final won %d\n", games, now / 3600, shots, bowled, explosions, nukes, bigNukes,
           int(lines.size()), int(puffs), game.tally.finalWins);
    const bool good = shots && bowled && explosions && nukes && bigNukes && lines.size() >= 18 && seen.size() == 7;
    printf(good ? "good\n" : "FAILED something is never seen\n");
    return good ? 0 : 1;
}

int trace(int games, unsigned seed) {
    Game game;
    Player player(seed, .8f);
    double now = 0;
    while (game.tally.games <= games && now < 600) {
        game.tick(player.play(game, now), 1.f / 120), now += 1. / 120;
        for (const auto& ball : game.table.balls)
            if (ball.where != Where::Gone) printf("%.4f %.4f %.4f %d\n", game.table.place(ball).x, game.table.place(ball).y, game.table.place(ball).z, int(ball.where));
    }
    return 0;
}

// One voice at a time: small remarks wait for silence or are dropped, important ones cut in, the story's lines queue.
int talk() {
    Game game;
    Talk talk;
    const auto hears = [&](std::initializer_list<Sound> sounds, double now) {
        game.sounds.assign(sounds.begin(), sounds.end());
        talk.said.clear();
        talk.listen(game, now);
        return talk.said;
    };
    const std::vector<Voice> none;
    bool good = true;
    const auto expect = [&](const char* what, const std::vector<Voice>& said, const std::vector<Voice>& wanted) {
        if (said != wanted) printf("FAILED talk: %s\n", what), good = false;
    };
    expect("a jackpot is cheered", hears({Sound::Jackpot}, 10), {Voice::Jackpot});
    expect("a bite during the cheer is not heard", hears({Sound::DinkyBite}, 11), none);
    expect("a tilt cuts in", hears({Sound::Tilt}, 11.5), {Voice::Tilt});
    talk.later(Voice::PrimmAsk, 2, 12), talk.later(Voice::PrimmWin, 2, 12);
    expect("the story waits for silence", hears({}, 12.5), none);
    expect("then its first line comes", hears({}, 15), {Voice::PrimmAsk});
    expect("and its second after that", hears({}, 17.5), {Voice::PrimmWin});
    talk.later(Voice::DamStart, 2, 20);
    expect("a line that has waited too long is dropped", hears({}, 40), none);
    talk.on = false;
    expect("voices that are switched off stay silent", hears({Sound::GameOver}, 60), none);
    printf(good ? "good\n" : "FAILED\n");
    return good ? 0 : 1;
}

int main(int count, char** words) {
    if (count > 1 && !strcmp(words[1], "talk")) return talk();
    if (count > 1 && !strcmp(words[1], "trace")) return trace(count > 2 ? atoi(words[2]) : 1, count > 3 ? unsigned(atoi(words[3])) : 1);
    if (count > 1 && !strcmp(words[1], "story")) return story(count > 2 ? atoi(words[2]) : 60, count > 3 ? unsigned(atoi(words[3])) : 1);
    if (count > 1 && !strcmp(words[1], "shots")) return shots();
    const int games = count > 1 ? atoi(words[1]) : 300;
    const unsigned seed = count > 2 ? unsigned(atoi(words[2])) : 1;
    Game game;
    Player player(seed, count > 3 ? float(atof(words[3])) : .75f);
    double now = 0, longest = 0, ballBegan = 0, shortest = 1e9;
    int escaped = 0, balls = 0, searches = 0;
    Vec lay[1];
    auto before = game.table.balls;
    std::vector<double> scores, times;
    auto phase = game.phase;
    float slowestLoop = 9;
    while (game.tally.games <= games) {
        game.tick(player.play(game, now), 1.f / 120), now += 1. / 120;
        for (auto& ball : game.table.balls) {
            if (!sound(ball)) ++escaped, printf("escaped: %.3f %.3f speed %.2f %.2f\n", ball.at.x, ball.at.y, ball.speed.x, ball.speed.y), ball = {};
            if (insideAnIsland(ball) && !insideAnIsland(before[&ball - &game.table.balls[0]])) {
                const auto& was = before[&ball - &game.table.balls[0]];
                if (escaped < 5) printf("inside an island: from %d %.3f %.3f speed %.2f %.2f to %.3f %.3f\n", int(was.where), was.at.x, was.at.y, was.speed.x, was.speed.y, ball.at.x, ball.at.y);
                ++escaped;
            }
            if (ball.where == Where::Rail && game.table.place(ball).z > .13f && std::abs(game.table.place(ball).y - .86f) < .02f) slowestLoop = std::min(slowestLoop, ball.pace);
        }
        if (game.tally.balls != balls) balls = game.tally.balls, ballBegan = now;
        if (now - ballBegan > 1200) {
            printf("FAILED one ball for 20 minutes, phase %d, line '%s'\n", int(game.phase), game.line.c_str());
            for (const auto& ball : game.table.balls) printf("  %d at %.3f %.3f speed %.2f %.2f, hole %d, rail %.2f\n", int(ball.where), ball.at.x, ball.at.y, ball.speed.x, ball.speed.y, int(ball.holder), ball.along);
            return 1;
        }
        if (phase == Game::Phase::Playing && game.phase == Game::Phase::Bonus) times.push_back(now - ballBegan), longest = std::max(longest, times.back()), shortest = std::min(shortest, times.back());
        if (phase != Game::Phase::Over && game.phase == Game::Phase::Over) scores.push_back(game.score);
        before = game.table.balls;
        phase = game.phase;
        game.sounds.clear();
        if (game.tally.searches != searches && getenv("PINBALL_SEARCHES")) printf("search at %.3f %.3f\n", lay[0].x, lay[0].y);
        searches = game.tally.searches;
        for (int k = MostBalls - 1; k >= 0; --k) if (game.table.balls[k].still > 1) lay[0] = game.table.balls[k].at;
    }
    std::sort(scores.begin(), scores.end()), std::sort(times.begin(), times.end());
    const auto& t = game.tally;
    printf("%d games, %d balls, %.0f hours. Ball time: middle %.0f s, tenth %.0f s, ninth tenth %.0f s, longest %.0f s\n", games, t.balls, now / 3600, times[times.size() / 2], times[times.size() / 10], times[times.size() * 9 / 10], longest);
    printf("Scores: middle %.0f, tenth %.0f, ninth tenth %.0f, best %.0f\n", scores[scores.size() / 2], scores[scores.size() / 10], scores[scores.size() * 9 / 10], scores.back());
    struct Row { const char* name; int times; bool needed; } rows[] = {
        {"rides", t.rides, true}, {"rolled back", t.rolledBack, true}, {"prizes", t.prizes, true}, {"locks", t.locks, true}, {"launches", t.launches, true}, {"jackpots", t.jackpots, true}, {"supers", t.supers, true},
        {"modes done", t.modesDone, true}, {"finals", t.finals, true}, {"finals won", t.finalWins, false}, {"skill shots", t.skillShots, true}, {"combos", t.combos, true}, {"loops", t.loops, true}, {"mill", t.mills, true},
        {"kickbacks", t.kickbacks, true}, {"saves", t.saves, true}, {"tilts", t.tilts, false}, {"extra balls", t.extras, true}, {"nuka", t.nuka, true}, {"lanes done", t.lanesDone, true}, {"searches", t.searches, false}};
    bool good = !escaped;
    for (const auto& row : rows) {
        printf("  %-12s %7d  %.3f a ball\n", row.name, row.times, double(row.times) / t.balls);
        if (row.needed && !row.times) printf("FAILED never: %s\n", row.name), good = false;
    }
    printf("  modes ");
    for (const int times_ : t.modes) printf("%d ", times_);
    printf("\n  slowest at the top of the loop %.2f m/s (falls below %.2f)\n", slowestLoop, std::sqrt(9.81f * .066f));
    if (slowestLoop < std::sqrt(9.81f * .066f)) printf("FAILED the ball would fall out of the loop\n"), good = false;
    if (t.searches > t.balls / 10) printf("FAILED the ball lies still too often\n"), good = false;
    printf(good ? "good\n" : "FAILED\n");
    return good ? 0 : 1;
}
