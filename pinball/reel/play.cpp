// Plays a game by itself and writes down what is seen of it, for a film made outside New Vegas.
//   play.exe list <seed> <seconds>                      when each thing happens
//   play.exe film <seed> <from> <to> <file>             everything that moves, as rows of numbers; reel_data.py names the columns
#include "../funhouse/take.hpp"
#include "../funhouse/talk.hpp"
#include <cstdlib>
#include <cstring>

namespace pinball::funhouse {

constexpr int MostPuffs = 40;
constexpr const char* SoundNames[] = {"Coin", "Start", "Plunge", "FlipperUp", "FlipperDown", "Bumper", "Sling", "Target", "TargetsReset", "Lane", "Spinner", "Rail", "Chain", "OverTheTop", "CoasterEnd", "DinkyBite", "DinkyPrize",
                                      "VaultOpen", "VaultLock", "VaultClang", "Countdown", "Launch", "Jackpot", "SuperJackpot", "ModeStart", "ModeDone", "Combo", "Kickback", "BallSaved", "Drain", "Warning", "Tilt", "Bonus", "ExtraBall", "GameOver", "Record", "Nudge", "Horn", "Engine", "Fuel", "Brakes"};

class Row {
    std::vector<float> numbers;
    void add(const figure::Rigid& r) {
        for (const auto& v : {r.x, r.y, r.z, r.at}) add({v.x, v.y, v.z});
    }

public:
    void add(std::initializer_list<float> more) { numbers.insert(numbers.end(), more); }
    void take(const Game& game, const Story& story, float now) {
        numbers.clear();
        const Table& table = game.table;
        add({now, float(game.score), table.left.lift, table.right.lift, game.doorOpen, game.rocketAt, game.dinkyBites, game.spinnerTurn, float(int(game.picture)), float(int(game.phase)), story.effects.blast, story.effects.quake});
        for (const Part part : {Part::Securitron1, Part::Securitron2, Part::Securitron3, Part::LoopGate}) add({table.there[std::size_t(part)] ? 1.f : 0.f});
        for (int k = 0; k < 16; ++k) add({k < int(game.line.size()) ? float(static_cast<unsigned char>(game.line[std::size_t(k)])) : 32.f});
        for (const float glow : game.bumperGlow) add({glow});
        add({game.slingGlow[0], game.slingGlow[1]});
        for (const float lamp : game.lamps) add({lamp});
        for (const Ball& ball : table.balls) {
            const auto at = table.place(ball);
            const bool seen = ball.where != Where::Gone && !(ball.where == Where::Held && ball.holder != int(Zone::Vault));
            add({float(int(ball.where)), seen ? 1.f : 0.f, at.x, at.y, at.z + data::BallRadius});
        }
        int puffs = 0;
        for (const Puff& puff : story.effects.all())
            if (puff.seen() && puffs < MostPuffs) add({float(puff.kind), puff.x, puff.y, puff.z, puff.widthNow()}), ++puffs;
        for (; puffs < MostPuffs; ++puffs) add({-1, 0, 0, 0, 0});
        for (const Actor& a : story.actors) {
            const bool robot = a.role == Role::Securitron || a.role == Role::PrimmSlim;
            const float sink = a.doing == Actor::Doing::Lies ? std::max(0.f, a.since - 1.2f) * .02f : 0;
            add({float(int(a.role)), float(int(a.doing)), a.at.x, a.at.y, a.at.z - sink});
            add(Story::standing(a, robot));
            const auto body = figure::pose(Story::stance(a));
            for (const auto& bone : body.bones) add(bone);
            add(body.gun);
        }
    }
    void write(FILE* file) const { fwrite(numbers.data(), sizeof(float), numbers.size(), file); }
    std::size_t size() const { return numbers.size(); }
};

int record(int count, char** words) {
    if (count < 4) return 1;
    const bool list = !strcmp(words[1], "list");
    const double from = list ? 0 : atof(words[3]), to = atof(words[list ? 3 : 4]);
    FILE* const file = list ? nullptr : fopen(words[5], "wb");
    Take take(unsigned(atoi(words[2])));
    const Game& game = take.game;
    const Story& story = take.story;
    Row row;
    Talk talk;
    for (int k = 0; k < int(to * Take::Rate); ++k) {
        const Controls hands = take.step();
        const double now = take.now;
        if (hands.letGo) printf("%.3f LetGo %.2f\n", now, hands.pulled);
        int balls = 0;
        for (const Ball& ball : game.table.balls) balls += ball.where != Where::Gone;
        for (const Sound heard : game.sounds) printf("%.3f %s | %s | %.0f | balls %d mode %d\n", now, SoundNames[int(heard)], game.line.c_str(), game.score, balls, int(game.playing()));
        for (const auto& shot : story.shots) printf("%.3f %s\n", now, shot.laser ? "Laser" : "Shot");
        if (story.explosions) printf("%.3f Boom\n", now);
        if (story.nukes) printf("%.3f MiniNuke\n", now);
        if (story.bigNukes) printf("%.3f BigNuke\n", now);
        for (const auto& line : story.lines) talk.later(line.voice, line.length, now);
        talk.listen(game, now);
        for (const Voice line : talk.said) printf("%.3f Voice %d\n", now, int(line));
        talk.said.clear();
        take.hush();
        if (now < from || !file) continue;
        row.take(game, story, float(now));
        row.write(file);
    }
    if (file) fclose(file), printf("columns %zu\n", row.size());
    return 0;
}
}

int main(int count, char** words) { return pinball::funhouse::record(count, words); }
