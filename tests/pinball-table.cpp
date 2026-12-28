// Plays Astr0's Funhouse without New Vegas, over thousands of balls, and says whether it holds together.
//   pinball-table.exe [games] [seed] [skill 0..1]      a line "FAILED ..." and exit code 1 when something is wrong
//   pinball-table.exe story <games> <seed>             the little people act along; says whether all of it is seen
//   pinball-table.exe talk                             the voices take turns
//   pinball-table.exe trace <games> <seed>             writes where the ball was, for a picture
#include "../pinball/funhouse/story.hpp"
#include "../pinball/funhouse/talk.hpp"
#include "pinball-play.hpp"
#include <cstring>
#include <set>
using namespace pinball;
using funhouse::Story;
using funhouse::Actor;

// The insides of the islands, where no ball may ever be.
bool insideAnIsland(const Ball& ball) {
    if (ball.where != Where::Wood) return false;
    const float x = ball.at.x, y = ball.at.y;
    const bool left = x > .090f && x < .260f && y > .920f && y < 1.030f, right = x > .530f && x < .600f && y > .920f && y < 1.030f;
    return left || right || (y > .848f && y < .905f && ((x > .150f && x < .186f) || (x > .510f && x < .543f)));
}

// The little people next to a game that plays itself: nobody may leave the table or come apart, and every play is seen.
int story(int games, unsigned seed) {
    funhouse::Game game;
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
           int(lines.size()), int(puffs), game.feats.finalWins);
    const bool good = shots && bowled && explosions && nukes && bigNukes && lines.size() >= 18 && seen.size() == 7;
    printf(good ? "good\n" : "FAILED something is never seen\n");
    return good ? 0 : 1;
}

// One voice at a time: small remarks wait for silence or are dropped, important ones cut in, the story's lines queue.
int talk() {
    funhouse::Game game;
    funhouse::Talk talk;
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
    return verdict(good);
}

int main(int count, char** words) {
    const std::string wanted = count > 1 ? words[1] : "";
    const int first = count > 2 ? atoi(words[2]) : 0, second = count > 3 ? atoi(words[3]) : 1;
    funhouse::Game game;
    if (wanted == "talk") return talk();
    if (wanted == "trace") return trace(game, first, unsigned(second));
    if (wanted == "story") return story(first, unsigned(second));
    if (wanted == "shots") return printShots(funhouse::Layout);

    float slowestLoop = 9;
    const auto atTheTopOfTheLoop = [&](const Ball& ball) {
        if (ball.where == Where::Rail && game.table.place(ball).z > .13f && std::abs(game.table.place(ball).y - .86f) < .02f) slowestLoop = std::min(slowestLoop, ball.pace);
    };
    bool good = playGames(game, count > 1 ? atoi(words[1]) : 300, count > 2 ? unsigned(first) : 1, count > 3 ? float(atof(words[3])) : .75f, insideAnIsland, atTheTopOfTheLoop);
    const auto& f = game.feats;
    good = allSeen(game, {{"prizes", f.prizes, true}, {"locks", f.locks, true}, {"launches", f.launches, true}, {"modes done", f.modesDone, true}, {"finals", f.finals, true}, {"finals won", f.finalWins, false}, {"nuka", f.nuka, true}}) && good;
    const float falls = std::sqrt(9.81f * .066f);
    printf("  slowest at the top of the loop %.2f m/s (falls below %.2f)\n", slowestLoop, falls);
    if (slowestLoop < falls) printf("FAILED the ball would fall out of the loop\n"), good = false;
    return verdict(good);
}
