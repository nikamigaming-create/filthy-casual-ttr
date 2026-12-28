// What every machine of the Funhouse has, pinball or not: a coin and a game, points and high scores, lamps, sounds, and
// words on the display. A machine's own rules derive from it.
// It knows nothing of New Vegas. Whoever shows it reads the public fields after each tick.
#pragma once
#include "layout.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

namespace pinball {

// All machines together, in the order of sounds.py.
enum class Sound { Coin, Start, Plunge, FlipperUp, FlipperDown, Bumper, Sling, Target, TargetsReset, Lane, Spinner, Rail, Chain, OverTheTop, CoasterEnd, DinkyBite, DinkyPrize,
                   VaultOpen, VaultLock, VaultClang, Countdown, Launch, Jackpot, SuperJackpot, ModeStart, ModeDone, Combo, Kickback, BallSaved, Drain, Warning, Tilt, Bonus, ExtraBall, GameOver, Record, Nudge,
                   Horn, Engine, Fuel, Brakes,
                   Bell, Swing, Clank, Clunk, Parry, Neck, HeadOff, Steam, Toast, Riser, Count };

struct Record {
    std::string name;
    double score = 0;
};
constexpr int RecordCount = 5;
using Records = std::array<Record, RecordCount>;

class Arcade {
public:
    // Bonus is the pause in which a machine pays out what was earned, and goes on.
    enum class Phase { Attract, Playing, Bonus, Over };

    Phase phase = Phase::Attract;
    double score = 0;
    int gamesBegun = 0;                       // since the machine was found
    std::vector<float> lamps;                 // 0 dark, 1 bright
    std::vector<Sound> sounds;                // since they were last read
    static constexpr std::size_t LineLetters = 16;
    std::string line;                         // no longer than LineLetters, above the large figure
    double largeFigure = 0;                   // the score, or one of the high scores while nobody plays
    int picture = 0;                          // one of the machine's own pictures, 0 for none
    Records records;
    std::string player = "COURIER";
    int capsWon = 0;                          // in this game, for whoever pays them out

    virtual ~Arcade() = default;
    bool idle() const { return phase == Phase::Attract || phase == Phase::Over; }

protected:
    explicit Arcade(int lampCount) : lamps(std::size_t(lampCount)) {}

    double now = 0;

    // What the display says when there is nothing special to say, while a game is on.
    virtual std::string status() const = 0;

    void beginGame() {
        phase = Phase::Playing;
        score = 0, capsWon = 0;
        ++gamesBegun;
        play(Sound::Start);
    }
    // Writes a good score into the list.
    void finishGame(int caps) {
        phase = Phase::Over;
        overUntil = now + 8;
        capsWon = caps;
        const auto place = std::find_if(records.begin(), records.end(), [this](const Record& r) { return score > r.score; });
        if (place == records.end() || score <= 0) {
            say("GAME OVER", 4);
            play(Sound::GameOver);
            return;
        }
        const int rank = int(place - records.begin()) + 1;
        std::move_backward(place, records.end() - 1, records.end());
        *place = {player, score};
        say(rank == 1 ? "NEW CHAMPION" : "HIGH SCORE NO " + std::to_string(rank), 6);
        play(Sound::Record);
    }
    void rest() {
        if (phase == Phase::Over && now > overUntil) phase = Phase::Attract;
    }

    int pick(int count) {
        chance ^= chance << 13, chance ^= chance >> 17, chance ^= chance << 5;
        return int(chance % unsigned(count));
    }
    void play(Sound sound) { sounds.push_back(sound); }
    void say(const std::string& words, double seconds = 1.8, int shown = 0) {
        said = words, saidUntil = now + seconds;
        picture = shown, pictureUntil = now + seconds;
    }
    template<class Name> void say(const std::string& words, double seconds, Name shown) { say(words, seconds, int(shown)); }
    static std::string figures(double value) {
        char plain[32];
        snprintf(plain, sizeof plain, "%.0f", value);
        std::string text = plain;
        for (int k = int(text.size()) - 3; k > 0; k -= 3) text.insert(std::size_t(k), ",");
        return text;
    }

    float slow() const { return std::fmod(now, .7) < .35 ? 1.f : .12f; }
    float fast() const { return std::fmod(now, .24) < .12 ? 1.f : .10f; }
    template<class Name> void set(Name lamp, float how) { lamps[std::size_t(lamp)] = std::max(lamps[std::size_t(lamp)], how); }

    // All lamps run around while nobody plays.
    void lampsAtRest() {
        for (std::size_t k = 0; k < lamps.size(); ++k) lamps[k] = std::fmod(now * 1.4 + double(k) * .071, 1.0) < .35 ? 1.f : .08f;
    }

    // ``title``: the picture that a machine shows now and then while it waits.
    void speak(int title) {
        largeFigure = score;
        if (now > pictureUntil) picture = phase == Phase::Attract && std::fmod(now, 12.0) < 4 ? title : 0;
        if (now < saidUntil) line = said;
        else if (phase == Phase::Attract) attract();
        else if (phase == Phase::Over) line = "GAME OVER";
        else line = status();
    }

private:
    std::string said;
    double saidUntil = 0, pictureUntil = 0, overUntil = 0;
    std::uint32_t chance = 88172645u;

    void attract() {
        const int turn = int(std::fmod(now, 4.0 + 2.0 * RecordCount) / 2);
        if (turn < 2 || records[std::size_t(turn - 2)].score <= 0) line = "PRESS START";
        else {
            const Record& record = records[std::size_t(turn - 2)];
            line = (std::to_string(turn - 1) + " " + record.name).substr(0, LineLetters);
            largeFigure = record.score;
        }
    }
};
}
