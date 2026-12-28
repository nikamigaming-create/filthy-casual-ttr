// Astro's Funhouse: what the machine makes of a ball. Points, lamps, words, sounds and the state of its moving things.
// It knows the table, not New Vegas. Whoever shows it reads the public fields after each tick.
#pragma once
#include "table.hpp"
#include <cstdio>
#include <string>

namespace pinball {
using data::Lamp;
constexpr int LampCount = int(Lamp::Count);

enum class Sound { Coin, Start, Plunge, FlipperUp, FlipperDown, Bumper, Sling, Target, TargetsReset, Lane, Mill, Rail, Chain, OverTheTop, CoasterEnd, DinkyBite, DinkyPrize,
                   VaultOpen, VaultLock, VaultClang, Countdown, Launch, Jackpot, SuperJackpot, ModeStart, ModeDone, Combo, Kickback, BallSaved, Drain, Warning, Tilt, Bonus, ExtraBall, GameOver, Record, Nudge, Count };
enum class Picture { None, Title, Rocket, Dinky, Coaster, Vault, Dam, Nuka, Tilt, Count };
enum class Mode { Goodsprings, Strip, Helios, Primm, Novac, Count, None = Count };
constexpr int ModeCount = int(Mode::Count);

struct Record {
    std::string name;
    double score = 0;
};
constexpr int RecordCount = 5;

struct Controls {
    bool left = false, right = false;
    bool start = false;                       // true for one tick
    float pulled = 0;                         // how far the plunger is drawn, 0 to 1
    bool letGo = false;                       // true for one tick
    Vec nudge;                                // a shove in this tick, m/s
};

class Game {
public:
    enum class Phase { Attract, Playing, Bonus, Over };

    Table table;
    Phase phase = Phase::Attract;
    double score = 0;
    int ballNumber = 0, bonusTimes = 1, extraBalls = 0, warnings = 0;
    bool tilted = false;
    std::array<float, LampCount> lamps{};     // 0 dark, 1 bright
    std::vector<Sound> sounds;                // since they were last read
    std::string line;                         // up to 16 letters, above the score
    Picture picture = Picture::None;
    std::array<Record, RecordCount> records;
    std::string player = "COURIER";
    int capsWon = 0;                          // in this game, for whoever pays them out
    int ballsPerGame = 3;

    // The moving things, for the models.
    float millTurn = 0, millSpeed = 0;        // radians, radians a second
    float doorOpen = 0;                       // 0 closed, 1 rolled aside
    float rocketAt = 0;                       // seconds since the launch, 0 on the ground
    float dinkyBites = 0;                     // seconds that Dinky still chews
    std::array<float, 3> bumperGlow{};
    float slingGlow[2] = {0, 0};

    // How often each thing happened, over all games. The tests read it.
    struct Tally {
        int games = 0, balls = 0, rides = 0, rolledBack = 0, prizes = 0, locks = 0, launches = 0, jackpots = 0, supers = 0, modesDone = 0, finals = 0, finalWins = 0,
            skillShots = 0, combos = 0, loops = 0, kickbacks = 0, saves = 0, tilts = 0, extras = 0, searches = 0, nuka = 0, mills = 0, lanesDone = 0;
        std::array<int, ModeCount> modes{};
    } tally;

    void tick(const Controls& controls, float seconds) {
        now += seconds;
        press(controls);
        spare += seconds;
        while (spare >= Step) {
            table.step();
            spare -= Step;
            if (!table.events.empty()) hear();
        }
        progress(seconds);
        light();
        speak();
    }

    // For the little people who act out what is played.
    Mode playing() const { return mode; }
    Mode nextUp() const { return Mode(nextMode); }
    int hitsInMode() const { return modeHits; }
    bool lastStand() const { return final; }
    int partsHeld() const {
        int held = 0;
        for (int k = 0; k < Shots; ++k) held += finalShots >> k & 1;
        return held;
    }
    void bowledOver() { award(3000), bonus += 300; }      // a ball ran down one of the attackers

    double modeLeft() const { return mode == Mode::None ? 0 : std::max(0.0, modeUntil - now); }
    bool multiball() const { return launched || final; }

private:
    // ---- time and words
    double now = 0;
    float spare = 0;
    std::string said;
    double saidUntil = 0, pictureUntil = 0;

    // ---- one game
    double savedUntil = 0, doubledUntil = 0, coasterLitUntil = 0, comboUntil = 0, phaseUntil = 0;
    double bonus = 0;
    int toServe = 0, combo = 0, ridesThisGame = 0, extraBallsLit = 0;
    bool serveByItself = false, ballStarted = false, skillOpen = false;
    int skillLane = 0;
    bool kickbackLit = true, vaultLit = false, launchReady = false, firstLocks = true;
    std::array<bool, 3> topLanes{};
    std::array<bool, 4> nuka{};
    double serveAt = 0, targetsBackAt = 0;
    float shake = 0;
    double lastLoop[2] = {-9, -9};
    std::uint32_t chance = 88172645u;

    // ---- modes
    Mode mode = Mode::None;
    int nextMode = 0, modeHits = 0;
    double modeUntil = 0;
    std::array<bool, ModeCount> played{}, done{};
    bool launched = false, final = false;
    double jackpot = 50000;
    std::uint32_t finalShots = 0;

    // ---- balls in holes: what waits there, and until when
    struct Wait {
        int ball = -1;
        double until = 0;
    };
    std::vector<Wait> dinky, repcon, backFromVault;
    std::vector<int> locked;
    bool countingDown = false;
    int counted = 0;
    double launchAt = 0;

    static constexpr int Shots = 7;
    enum Shot { LeftLoop, DinkyShot, CoasterShot, VaultShot, MillShot, RepconShot, RightLoop };

    int pick(int count) {
        chance ^= chance << 13, chance ^= chance >> 17, chance ^= chance << 5;
        return int(chance % unsigned(count));
    }
    void play(Sound sound) { sounds.push_back(sound); }
    void say(const std::string& words, double seconds = 1.8, Picture shown = Picture::None) {
        said = words, saidUntil = now + seconds;
        picture = shown, pictureUntil = now + seconds;
    }
    static std::string figures(double value) {
        char plain[32];
        snprintf(plain, sizeof plain, "%.0f", value);
        std::string text = plain;
        for (int k = int(text.size()) - 3; k > 0; k -= 3) text.insert(k, ",");
        return text;
    }
    void award(double points) {
        if (!tilted && phase == Phase::Playing) score += points * (now < doubledUntil ? 2 : 1);
    }

    // ================================================================ hands

    void press(const Controls& controls) {
        const bool playing = phase == Phase::Playing && !tilted;
        for (int side = 0; side < 2; ++side) {
            Flipper& flipper = side ? table.right : table.left;
            const bool wanted = playing && (side ? controls.right : controls.left);
            if (wanted != flipper.pressed) {
                play(wanted ? Sound::FlipperUp : Sound::FlipperDown);
                if (wanted) turnLanes(side ? 1 : -1);
            }
            flipper.pressed = wanted;
        }
        if (controls.start && (phase == Phase::Attract || phase == Phase::Over)) begin();
        if (controls.letGo && phase == Phase::Playing && table.ballWaits()) {
            table.plunge(controls.pulled);
            play(Sound::Plunge);
        }
        if ((controls.nudge.x != 0 || controls.nudge.y != 0) && playing) shove(controls.nudge);
    }

    void turnLanes(int way) {
        std::array<bool, 3> moved{};
        for (int k = 0; k < 3; ++k) moved[(k + way + 3) % 3] = topLanes[k];
        topLanes = moved;
        if (skillOpen) skillLane = (skillLane + way + 3) % 3;
    }

    void shove(Vec push) {
        table.nudge(push);
        play(Sound::Nudge);
        shake += length(push) * 3.2f;
        if (shake < 1.9f) return;
        shake = .9f;
        if (++warnings < 3) {
            say(warnings == 1 ? "EASY, COURIER" : "LAST WARNING", 1.5);
            play(Sound::Warning);
            return;
        }
        tilted = true;
        ++tally.tilts;
        mode = Mode::None;
        letAllGo();
        say("TILT", 4, Picture::Tilt);
        play(Sound::Tilt);
    }

    // ================================================================ a game and its balls

    void begin() {
        const auto keepRecords = records;
        for (auto& ball : table.balls) ball = {};
        records = keepRecords;
        phase = Phase::Playing;
        score = 0, ballNumber = 0, extraBalls = 0, capsWon = 0, ridesThisGame = 0, extraBallsLit = 0;
        mode = Mode::None;                        // the places already played stay lit until the dam has been held or lost
        chooseMode();
        locked.clear();
        vaultLit = launchReady = launched = final = countingDown = false;
        firstLocks = true, jackpot = 50000;
        nuka = {}, topLanes = {};
        bonusTimes = 1;
        ++tally.games;
        play(Sound::Start);
        nextBall();
    }

    void nextBall() {
        ++ballNumber;
        startBall();
    }

    void startBall() {
        phase = Phase::Playing;
        ++tally.balls;
        tilted = false, warnings = 0, shake = 0, bonus = 0, combo = 0;
        kickbackLit = true, ballStarted = false, skillOpen = true, skillLane = pick(3);
        savedUntil = 0, coasterLitUntil = 0, comboUntil = 0, doubledUntil = 0;
        dinky.clear(), repcon.clear(), backFromVault.clear();
        rocketAt = 0, dinkyBites = 0;
        standUp();
        openVault(vaultLit);
        table.part(Part::LoopGate) = true;
        toServe = 1, serveByItself = false, serveAt = now + .7;
        say("BALL " + std::to_string(ballNumber), 2);
    }

    void serve() {
        if (toServe <= 0 || now < serveAt || table.ballWaits()) return;
        if (table.serve() < 0) return;
        --toServe;
        serveAt = now + 1.1;
        table.part(Part::LoopGate) = true;
        plungeAt = serveByItself ? now + .5 : 0;
    }
    double plungeAt = 0;

    void drained() {
        const int left = table.inPlay() - int(locked.size());
        if (phase != Phase::Playing) return;
        if (!tilted && now < savedUntil) {
            ++tally.saves;
            ++toServe, serveByItself = true, serveAt = std::max(serveAt, now + .4);
            if (!multiball()) say("BALL SAVED", 1.6), play(Sound::BallSaved);
            if (!multiball()) savedUntil = now + 2;                      // once, and a moment for a second one on its heels
            return;
        }
        if (left + toServe > 1) return;
        if (left + toServe == 1) {
            if (multiball()) endMultiball();
            return;
        }
        endBall();
    }

    void endBall() {
        play(Sound::Drain);
        if (multiball()) endMultiball();
        if (mode != Mode::None) endMode(false);
        phase = Phase::Bonus;
        phaseUntil = now + 2.6;
        if (tilted) return;
        const double paid = bonus * bonusTimes;
        score += paid;
        say("BONUS " + figures(paid), 2.6);
        play(Sound::Bonus);
    }

    void afterBonus() {
        if (extraBalls > 0) {
            --extraBalls;
            bonusTimes = 1;
            startBall();
            say("SHOOT AGAIN", 2.2);
        } else if (ballNumber < ballsPerGame) {
            bonusTimes = 1;
            nextBall();
        } else {
            finish();
        }
    }

    void finish() {
        phase = Phase::Over;
        phaseUntil = now + 8;
        for (auto& ball : table.balls) ball = {};
        locked.clear();
        capsWon = int(std::min(score / 100000, 200.0));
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

    // ================================================================ what the table tells

    void hear() {
        std::vector<Event> heard;
        heard.swap(table.events);
        for (const auto& event : heard) {
            switch (event.what) {
            case Happening::Hit: hit(Part(event.which), event.strength); break;
            case Happening::Entered: entered(Zone(event.which), event.ball, event.strength); break;
            case Happening::OntoCoaster: play(Sound::Rail); break;
            case Happening::RolledBack: ++tally.rolledBack; break;
            case Happening::OverTheTop: overTheTop(); break;
            case Happening::OffCoaster: play(Sound::CoasterEnd); break;
            case Happening::Drained: drained(); break;
            case Happening::Search: ++tally.searches; break;
            default: break;
            }
        }
    }

    void hit(Part part, float strength) {
        const int number = int(part);
        if (part >= Part::Bumper1 && part <= Part::Bumper3) {
            bumperGlow[number - int(Part::Bumper1)] = 1;
            play(Sound::Bumper);
            award(1000), bonus += 100;
            if (launched) jackpot += 1000;
            forMode(Mode::Goodsprings);
        } else if (part == Part::LeftSling || part == Part::RightSling) {
            slingGlow[part == Part::RightSling] = 1;
            play(Sound::Sling);
            award(150);
            chooseMode();
        } else if (part >= Part::Securitron1 && part <= Part::Securitron3) {
            table.part(part) = false;
            play(Sound::Target);
            award(5000), bonus += 500;
            if (securitronsDown() == 3) allSecuritrons();
        } else if (part >= Part::NukaN && part <= Part::NukaA) {
            play(Sound::Target);
            award(2500), bonus += 250;
            nuka[number - int(Part::NukaN)] = true;
            if (std::all_of(nuka.begin(), nuka.end(), [](bool on) { return on; })) drinkNuka();
        } else if (part == Part::MirrorLeft || part == Part::MirrorRight) {
            play(Sound::Target);
            award(2500), bonus += 250;
            forMode(Mode::Helios);
        } else if (part == Part::VaultDoor && strength > .3f) {
            play(Sound::VaultClang);
            award(1000);
        }
        if (part <= Part::MirrorRight) skillOpen = false;
    }

    void entered(Zone zone, int ball, float speed) {
        const bool upwards = table.balls[ball].speed.y > 0;
        switch (zone) {
        case Zone::ShooterTop:
            if (!upwards) return;
            table.part(Part::LoopGate) = true;
            if (ballStarted) return;
            ballStarted = true;
            savedUntil = now + 11;
            return;
        case Zone::TopLane1: case Zone::TopLane2: case Zone::TopLane3: topLane(int(zone) - int(Zone::TopLane1)); return;
        case Zone::LeftLoop: loop(0, upwards); return;
        case Zone::RightLoop: loop(1, upwards); return;
        case Zone::Mill: mill(speed, upwards); return;
        case Zone::LeftInlane: case Zone::RightInlane:
            award(2000), bonus += 200;
            coasterLitUntil = now + 7;
            comboUntil = std::max(comboUntil, now + 3.5);
            play(Sound::Lane);
            break;
        case Zone::LeftOutlane: case Zone::RightOutlane: award(8000), play(Sound::Lane); break;
        case Zone::Kickback: kickback(table.balls[ball]); break;
        case Zone::Dinky: dinkyEats(ball); break;
        case Zone::Repcon: intoRepcon(ball); break;
        case Zone::Vault: intoVault(ball); break;
        default: break;
        }
        skillOpen = false;
    }

    void topLane(int lane) {
        award(3000), bonus += 300;
        play(Sound::Lane);
        if (skillOpen && lane == skillLane) {
            ++tally.skillShots;
            award(25000.0 * ballNumber);
            say("SKILL SHOT", 1.6);
            play(Sound::Jackpot);
        }
        skillOpen = false;
        topLanes[lane] = true;
        if (!(topLanes[0] && topLanes[1] && topLanes[2])) return;
        topLanes = {};
        ++tally.lanesDone;
        raiseBonus();
        if (mode == Mode::None && !multiball() && !allPlayed()) startMode(Mode(nextMode));
    }

    void raiseBonus() {
        if (bonusTimes < 6) say("BONUS " + std::to_string(++bonusTimes) + "X", 1.6);
        else award(25000), say("LANES 25,000", 1.6);
    }

    void loop(int side, bool upwards) {
        if (upwards) {
            table.part(Part::LoopGate) = false;
            lastLoop[side] = now;
            return;
        }
        if (now - lastLoop[1 - side] > 4) return;
        lastLoop[1 - side] = -9;
        ++tally.loops;
        award(7500), bonus += 500;
        shot(side ? LeftLoop : RightLoop);        // it went in on the other side
        forMode(Mode::Strip);
    }

    void mill(float speed, bool upwards) {
        ++tally.mills;
        const int turns = 1 + int(speed * 5);
        millSpeed = std::max(millSpeed, speed * 16) * (upwards ? 1 : .6f);
        award(700.0 * turns);
        play(Sound::Mill);
        if (upwards) shot(MillShot);
    }

    void kickback(Ball& ball) {
        if (!kickbackLit || tilted || ball.speed.y > 0) return;
        kickbackLit = false;
        ++tally.kickbacks;
        ball.speed = {.0f, 2.3f};
        say("REX SAYS NO", 1.4);
        play(Sound::Kickback);
    }

    // Shots in quick succession are worth more and more. Every big shot also counts in the last battle.
    void shot(Shot which) {
        combo = now < comboUntil ? combo + 1 : 0;
        comboUntil = now + 4.5;
        if (combo > 0) {
            ++tally.combos;
            award(5000.0 * combo);
            say("COMBO " + std::to_string(combo) + "  " + figures(5000.0 * combo), 1.3);
            play(Sound::Combo);
        }
        if (final) finalShot(which);
    }

    // ================================================================ the coaster, Dinky, Nuka-Cola

    void overTheTop() {
        ++tally.rides, ++ridesThisGame;
        const double worth = (10000 + 2500.0 * std::min(ridesThisGame - 1, 12)) * (now < coasterLitUntil ? 2 : 1);
        award(worth), bonus += 1000;
        play(Sound::OverTheTop);
        say("EL DIABLO " + figures(worth), 1.8, Picture::Coaster);
        shot(CoasterShot);
        forMode(Mode::Primm);
        if (launched) winJackpot();
        if (ridesThisGame == 4 || ridesThisGame == 15) lightExtraBall();
        table.part(Part::LoopGate) = false;
    }

    void winJackpot() {
        ++tally.jackpots;
        award(jackpot);
        say("JACKPOT " + figures(jackpot), 2);
        play(Sound::Jackpot);
        jackpot += 10000;
    }

    void lightExtraBall() {
        ++extraBallsLit;
        say("FEED DINKY", 2);
    }

    void dinkyEats(int ball) {
        dinky.push_back({ball, now + 1.9 + .8 * double(dinky.size())});
        dinkyBites = 1.9f;
        ++tally.prizes;
        award(5000), bonus += 1000;
        play(Sound::DinkyBite);
        shot(DinkyShot);
        forMode(Mode::Novac);
        if (extraBallsLit > 0) {
            --extraBallsLit, ++extraBalls, ++tally.extras;
            say("EXTRA BALL", 2.2, Picture::Dinky);
            play(Sound::ExtraBall);
            return;
        }
        givePrize();
    }

    void givePrize() {
        play(Sound::DinkyPrize);
        switch (pick(6)) {
        case 0: award(40000), say("DINO 40,000", 2, Picture::Dinky); break;
        case 1: raiseBonus(); break;
        case 2:
            if (kickbackLit) award(20000), say("DINO 20,000", 2, Picture::Dinky);
            else kickbackLit = true, say("KICKBACK LIT", 2, Picture::Dinky);
            break;
        case 3: bonus += 15000, say("BONUS +15,000", 2, Picture::Dinky); break;
        case 4: savedUntil = now + 14, say("BALL SAVER ON", 2, Picture::Dinky); break;
        default: jackpot += 25000, say("JACKPOT +25,000", 2, Picture::Dinky); break;
        }
    }

    void drinkNuka() {
        nuka = {};
        ++tally.nuka;
        doubledUntil = now + 25;
        say("ALL SCORES 2X", 2, Picture::Nuka);
        play(Sound::ModeStart);
    }

    // ================================================================ Securitrons, vault, rocket

    int securitronsDown() const {
        int down = 0;
        for (int k = 0; k < 3; ++k) down += !table.there[int(Part::Securitron1) + k];
        return down;
    }
    void standUp() {
        if (securitronsDown() > 0) play(Sound::TargetsReset);
        for (int k = 0; k < 3; ++k) table.there[int(Part::Securitron1) + k] = true;
        targetsBackAt = 0;
    }
    void openVault(bool open) {
        if (open && !vaultLit) play(Sound::VaultOpen);
        vaultLit = open;
        if (open) for (int k = 0; k < 3; ++k) table.there[int(Part::Securitron1) + k] = false;
    }
    void allSecuritrons() {
        award(10000);
        if (launchReady && !multiball()) {
            award(20000), say("GUARDS 20,000", 1.5);
            targetsBackAt = now + 1.2;
            return;
        }
        openVault(true);
        say("VAULT OPEN", 1.8, Picture::Vault);
    }

    void intoVault(int ball) {
        shot(VaultShot);
        if (multiball()) {
            ++tally.supers;
            const double worth = jackpot * 3;
            award(worth);
            say("SUPER " + figures(worth), 2.4, Picture::Vault);
            play(Sound::SuperJackpot);
            openVault(false);
            targetsBackAt = now + 1.8;
            backFromVault.push_back({ball, now + 1.2});
            return;
        }
        ++tally.locks;
        award(10000);
        locked.push_back(ball);
        play(Sound::VaultLock);
        say("BALL " + std::to_string(locked.size()) + " LOCKED", 2, Picture::Vault);
        if (firstLocks || locked.size() >= 2) launchReady = true;     // the first flight needs one ball, later ones two
        openVault(false), targetsBackAt = now + 1.0;
        ++toServe, serveByItself = false, serveAt = now + 1.2;
        ballStarted = false;
    }

    void letOutOfVault(int ball) {
        table.release(ball, {data::Places[int(Zone::Vault)].at.x, .985f}, {pick(2) ? .06f : -.06f, -.75f});
    }

    void intoRepcon(int ball) {
        repcon.push_back({ball, now + 1.3 + .8 * double(repcon.size())});
        award(5000), bonus += 1000;
        shot(RepconShot);
        if (multiball()) {
            award(15000), play(Sound::Target);
            return;
        }
        if (launchReady) {
            countingDown = true, counted = 0;
            repcon.back().until = launchAt = now + 3.4;
            return;
        }
        if (mode != Mode::None) {
            modeUntil += 8;
            say("MORE TIME", 1.3), play(Sound::Target);
            return;
        }
        if (allPlayed()) startFinal();
        else startMode(Mode(nextMode));
    }

    void countDown() {
        const int second = int(launchAt - now) + 1;
        if (second != counted && second >= 1 && second <= 3) {
            counted = second;
            say("LAUNCH IN " + std::to_string(second), 1, Picture::Rocket);
            play(Sound::Countdown);
        }
    }

    void launch() {
        countingDown = launchReady = false;
        if (firstLocks) ++toServe, serveByItself = true, serveAt = now + 2;
        launched = true, firstLocks = false;
        ++tally.launches;
        rocketAt = .001f;
        savedUntil = now + 16;
        play(Sound::Launch);
        say("COME FLY WITH ME", 2.6, Picture::Rocket);
        standUpAfterRelease();
    }

    void standUpAfterRelease() {
        for (int k = 0; k < 3; ++k) table.there[int(Part::Securitron1) + k] = false;
        for (int k = 0; k < int(locked.size()); ++k) backFromVault.push_back({locked[k], now + .5 + .7 * k});
        locked.clear();
        targetsBackAt = now + 3.2;
    }

    void endMultiball() {
        if (final) played = {}, done = {};
        launched = final = false;
        jackpot = 50000;
        openVault(false);
        standUp();
        say("ONE BALL LEFT", 1.4);
    }

    // ================================================================ the five places, and the dam

    void chooseMode() {
        if (mode != Mode::None) return;
        for (int step = 0; step < ModeCount; ++step) {
            const int next = (nextMode + step) % ModeCount;
            if (!played[next]) { nextMode = next; return; }
        }
    }

    bool allPlayed() const { return std::all_of(played.begin(), played.end(), [](bool was) { return was; }); }

    static int wanted(Mode mode) {
        constexpr int hits[ModeCount] = {12, 2, 3, 2, 2};
        return hits[int(mode)];
    }

    void startMode(Mode which) {
        if (played[int(which)]) chooseMode(), which = Mode(nextMode);
        static const char* const orders[ModeCount] = {"HIT THE CAPS", "RIDE THE LOOPS", "AIM THE MIRRORS", "RIDE EL DIABLO", "FEED DINKY"};
        mode = which, modeHits = 0, modeUntil = now + 30;
        played[int(which)] = true;
        ++tally.modes[int(which)];
        say(orders[int(which)], 2.6);
        play(Sound::ModeStart);
    }

    void forMode(Mode which) {
        if (mode != which) return;
        ++modeHits;
        award(8000);
        if (modeHits >= wanted(which)) endMode(true);
    }

    void endMode(bool won) {
        const Mode was = mode;
        mode = Mode::None;
        chooseMode();
        if (!won) return;
        done[int(was)] = true;
        ++tally.modesDone;
        award(60000), bonus += 5000;
        say("WELL DONE 60,000", 2.2);
        play(Sound::ModeDone);
        if (std::count(done.begin(), done.end(), true) == 2) lightExtraBall();
    }

    void startFinal() {
        final = true, finalShots = 0;
        ++tally.finals;
        jackpot = 75000 + 25000.0 * double(std::count(done.begin(), done.end(), true));
        savedUntil = now + 30;
        toServe += std::max(0, 3 - int(locked.size())), serveByItself = true, serveAt = now + 1;
        launchReady = false;
        standUpAfterRelease();
        openVault(true);
        targetsBackAt = 0;
        say("HOLD HOOVER DAM", 3, Picture::Dam);
        play(Sound::Launch);
    }

    void finalShot(Shot which) {
        if (finalShots >> which & 1) return;
        finalShots |= 1u << which;
        ++tally.jackpots;
        award(jackpot);
        play(Sound::Jackpot);
        const int held = partsHeld();
        if (held < Shots) {
            say(std::to_string(held) + " OF 7 HELD", 1.6, Picture::Dam);
            return;
        }
        ++tally.finalWins;
        award(1000000);
        say("THE DAM IS OURS", 5, Picture::Dam);
        play(Sound::SuperJackpot);
        finalShots = 0;
        played = {}, done = {};
    }

    // ================================================================ every tick

    // A ball that a hole holds comes out towards the flippers.
    template<class Out> void letGo(std::vector<Wait>& hole, const Out& out) {
        for (std::size_t k = 0; k < hole.size();) {
            if (now < hole[k].until) { ++k; continue; }
            out(hole[k].ball);
            hole.erase(hole.begin() + std::ptrdiff_t(k));
            play(Sound::Kickback);
        }
    }
    void letAllGo() {
        countingDown = false;
        for (auto* hole : {&dinky, &repcon})
            for (auto& wait : *hole) wait.until = now;
        for (const int ball : locked) backFromVault.push_back({ball, now});
        locked.clear();
        launchReady = false;
        openVault(true);
        targetsBackAt = now + 2;
    }

    void progress(float seconds) {
        shake = std::max(0.f, shake - .55f * seconds);
        millTurn += millSpeed * seconds, millSpeed *= std::exp(-1.1f * seconds);
        doorOpen += std::clamp((vaultLit ? 1.f : 0.f) - doorOpen, -1.1f * seconds, 1.1f * seconds);
        dinkyBites = std::max(0.f, dinkyBites - seconds);
        if (rocketAt > 0) rocketAt = rocketAt > 7 ? 0 : rocketAt + seconds;
        for (auto& glow : bumperGlow) glow = std::max(0.f, glow - 6 * seconds);
        for (auto& glow : slingGlow) glow = std::max(0.f, glow - 6 * seconds);
        table.part(Part::VaultDoor) = !(vaultLit && doorOpen > .7f);

        if (phase == Phase::Bonus && now > phaseUntil) afterBonus();
        if (phase == Phase::Over && now > phaseUntil) phase = Phase::Attract;
        if (phase != Phase::Playing) return;
        serve();
        if (plungeAt > 0 && now > plungeAt) {
            table.plunge(.62f + .02f * float(pick(10)));
            play(Sound::Plunge);
            plungeAt = 0;
        }
        if (countingDown) countDown();
        if (countingDown && now > launchAt) launch();
        letGo(dinky, [this](int ball) { table.release(ball, {.1165f, .866f}, {.17f + .03f * float(pick(4)), -.75f}); });
        letGo(repcon, [this](int ball) { table.release(ball, {.5775f, .866f}, {-.17f - .03f * float(pick(4)), -.75f}); });
        letGo(backFromVault, [this](int ball) { letOutOfVault(ball); });
        if (targetsBackAt > 0 && now > targetsBackAt && !ballAtTheTargets()) {
            if (tilted) openVault(false);
            if (!vaultLit) standUp();
            targetsBackAt = 0;
        }
        if (mode != Mode::None && now > modeUntil) say("TIME IS UP", 1.4), endMode(false);
    }

    bool ballAtTheTargets() const {
        return std::any_of(table.balls.begin(), table.balls.end(), [](const Ball& ball) {
            return ball.where == Where::Wood && ball.at.y > .895f && ball.at.y < 1.02f && ball.at.x > .27f && ball.at.x < .45f;
        });
    }

    // ================================================================ lamps and words

    float slow() const { return std::fmod(now, .7) < .35 ? 1.f : .12f; }
    float fast() const { return std::fmod(now, .24) < .12 ? 1.f : .10f; }

    void light() {
        lamps.fill(0);
        const auto set = [this](Lamp lamp, float how) { lamps[int(lamp)] = std::max(lamps[int(lamp)], how); };
        if (phase == Phase::Attract || phase == Phase::Over) {
            for (int k = 0; k < LampCount; ++k) lamps[k] = std::fmod(now * 1.4 + k * .071, 1.0) < .35 ? 1.f : .08f;
            return;
        }
        if (tilted) return;
        for (int k = 0; k < 3; ++k) {
            set(Lamp(int(Lamp::TopLane1) + k), topLanes[k] ? 1.f : skillOpen && k == skillLane ? fast() : 0.f);
            set(Lamp(int(Lamp::Securitron1) + k), table.there[int(Part::Securitron1) + k] ? slow() : 1);
        }
        for (int k = 0; k < 4; ++k) set(Lamp(int(Lamp::NukaN) + k), nuka[k] ? 1.f : 0.f);
        for (int k = 0; k < ModeCount; ++k) {
            const Lamp lamp = Lamp(int(Lamp::ModeGoodsprings) + k);
            set(lamp, done[k] ? 1 : mode == Mode(k) ? fast() : played[k] ? .35f : k == nextMode && mode == Mode::None ? slow() : 0);
        }
        for (int k = 2; k <= bonusTimes; ++k) set(Lamp(int(Lamp::Bonus2) + k - 2), 1);
        if (final) set(Lamp::FinalMode, fast());
        else if (allPlayed() && mode == Mode::None) set(Lamp::FinalMode, slow());

        const Lamp shots[Shots] = {Lamp::LeftLoop, Lamp::Dinky, Lamp::Coaster, Lamp::Vault, Lamp::Mill, Lamp::Repcon, Lamp::RightLoop};
        if (final) for (int k = 0; k < Shots; ++k) set(shots[k], finalShots >> k & 1 ? 0 : fast());
        if (vaultLit) set(Lamp::Vault, fast());
        if (launchReady) set(Lamp::Repcon, fast());
        else if (mode == Mode::None && !multiball()) set(Lamp::Repcon, slow());
        if (launched || now < coasterLitUntil) set(Lamp::Coaster, fast());
        if (extraBallsLit > 0) set(Lamp::ExtraBall, slow()), set(Lamp::Dinky, slow());
        if (now < comboUntil) set(Lamp::Combo, fast());
        if (now < doubledUntil) set(Lamp::NukaDouble, now > doubledUntil - 5 ? fast() : 1);
        if (kickbackLit) set(Lamp::Kickback, 1);
        if (now < savedUntil || !ballStarted) set(Lamp::ShootAgain, slow());
        else if (extraBalls > 0) set(Lamp::ShootAgain, 1);
        if (now < comboUntil) set(Lamp::LeftInlane, 1), set(Lamp::RightInlane, 1);
        lightMode(set);
    }

    template<class Set> void lightMode(const Set& set) const {
        switch (mode) {
        case Mode::Strip: set(Lamp::LeftLoop, fast()), set(Lamp::RightLoop, fast()); break;
        case Mode::Helios: set(Lamp::MirrorLeft, fast()), set(Lamp::MirrorRight, fast()); break;
        case Mode::Primm: set(Lamp::Coaster, fast()); break;
        case Mode::Novac: set(Lamp::Dinky, fast()); break;
        case Mode::Goodsprings: set(Lamp::Mill, fast()); break;
        default: break;
        }
    }

    void speak() {
        if (now > pictureUntil) picture = phase == Phase::Attract && std::fmod(now, 12.0) < 4 ? Picture::Title : Picture::None;
        if (now < saidUntil) {
            line = said;
            return;
        }
        if (phase == Phase::Attract) attract();
        else if (phase == Phase::Over) line = "GAME OVER";
        else if (table.ballWaits()) line = "PULL THE PLUNGER";
        else if (final) line = "DAM " + figures(jackpot);
        else if (launched) line = "JACKPOT " + figures(jackpot);
        else if (mode != Mode::None) line = std::to_string(wanted(mode) - modeHits) + " MORE   " + std::to_string(int(modeLeft())) + " S";
        else line = "BALL " + std::to_string(ballNumber);
    }

    void attract() {
        const int turn = int(std::fmod(now, 4.0 + 2.0 * RecordCount) / 2);
        if (turn < 2 || records[std::size_t(turn - 2)].score <= 0) line = "PRESS START";
        else line = std::to_string(turn - 1) + " " + records[std::size_t(turn - 2)].name + " " + figures(records[std::size_t(turn - 2)].score);
    }
};
}
