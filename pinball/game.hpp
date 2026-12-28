// What every pinball machine of the Funhouse does: serving, bonus, tilt, the top lanes, the kickback, combos and lamps.
// A table's own rules derive from it and add what its middle does.
#pragma once
#include "arcade.hpp"
#include "table.hpp"

namespace pinball {

struct Controls {
    bool left = false, right = false;
    bool start = false;                       // true for one tick
    float pulled = 0;                         // how far the plunger is drawn, 0 to 1
    bool letGo = false;                       // true for one tick
    Vec nudge;                                // a shove in this tick, m/s
};

// A place on a flipper that makes a certain shot, and the lamp that asks for it: for the machine that plays itself.
struct Aim { float at; int lamp; };

class Game : public Arcade {
public:
    Table table;
    int ballNumber = 0, bonusTimes = 1, extraBalls = 0, warnings = 0;
    bool tilted = false;
    int ballsPerGame = 3;

    // The moving things that every table has, for the models.
    float spinnerTurn = 0, spinnerSpeed = 0;  // radians, radians a second
    std::array<float, 3> bumperGlow{};
    float slingGlow[2] = {0, 0};

    // How often each thing happened, over all games. The tests read it.
    struct Tally {
        int games = 0, balls = 0, rides = 0, rolledBack = 0, jackpots = 0, supers = 0, skillShots = 0, combos = 0, loops = 0, kickbacks = 0, saves = 0, tilts = 0, extras = 0, searches = 0, spins = 0, lanesDone = 0;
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
        speak(int(Picture::Title));
    }

    virtual bool multiball() const = 0;
    virtual data::Row<Aim> aims(int side) const = 0;

protected:
    struct Manners { const char *easy, *kickback; };      // how the machine warns, and what it says when it saves a ball

    Game(const data::Layout& layout, Manners manners) : Arcade(layout.lamps), table(layout), manners(manners) {}

    // ================================================================ what a table's own rules answer

    virtual void newGame() = 0;
    virtual void newBall() = 0;
    virtual void hit(int part, float strength) = 0;                // one of the table's own parts
    virtual void entered(int zone, int ball, float speed) = 0;     // one of its own places
    virtual void bumped() {}
    virtual void slung() {}
    virtual void overTheTop() = 0;                                 // a ball made it up the rail
    virtual void looped(int side) = 0;                             // round the back of the table, in at this side
    virtual void lanesDone() = 0;                                  // all three top lanes
    virtual void letAllGo() = 0;                                   // a tilt frees every ball
    virtual void ballOver() {}
    virtual void endMultiball() = 0;
    virtual void run(float seconds) = 0;                           // the table's own moving things and clocks, always
    virtual void whilePlaying() = 0;                               // what only goes on while a ball is played
    virtual void lightOwn() = 0;
    virtual std::string words() const = 0;                         // the words above the score when there is nothing to say

    // ================================================================ what they can use

    double bonus = 0, savedUntil = 0, doubledUntil = 0, railLitUntil = 0, comboUntil = 0;
    int toServe = 0, combo = 0, extraBallsLit = 0;
    bool serveByItself = false, ballStarted = false, skillOpen = false, kickbackLit = true;
    double serveAt = 0;
    double jackpot = 50000;

    // Balls in holes: what waits there, and until when.
    struct Wait {
        int ball = -1;
        double until = 0;
    };
    std::vector<int> locked;                  // kept for a multiball

    void award(double points) {
        if (!tilted && phase == Phase::Playing) score += points * (now < doubledUntil ? 2 : 1);
    }

    void raiseBonus() {
        if (bonusTimes < 6) say("BONUS " + std::to_string(++bonusTimes) + "X", 1.6);
        else award(25000), say("LANES 25,000", 1.6);
    }

    void spin(float speed, bool upwards) {
        ++tally.spins;
        const int turns = 1 + int(speed * 5);
        spinnerSpeed = std::max(spinnerSpeed, speed * 16) * (upwards ? 1 : .6f);
        award(700.0 * turns);
        play(Sound::Spinner);
    }

    // Shots in quick succession are worth more and more.
    void inARow() {
        combo = now < comboUntil ? combo + 1 : 0;
        comboUntil = now + 4.5;
        if (combo <= 0) return;
        ++tally.combos;
        award(5000.0 * combo);
        say("COMBO " + std::to_string(combo) + " " + figures(5000.0 * combo), 1.3);
        play(Sound::Combo);
    }

    void winJackpot() {
        ++tally.jackpots;
        award(jackpot);
        say("JACKPOT " + figures(jackpot), 2);
        play(Sound::Jackpot);
        jackpot += 10000;
    }

    // A ball that a hole holds comes out towards the flippers.
    template<class Out> void letGo(std::vector<Wait>& hole, const Out& out) {
        for (std::size_t k = 0; k < hole.size();) {
            if (now < hole[k].until) { ++k; continue; }
            out(hole[k].ball);
            hole.erase(hole.begin() + std::ptrdiff_t(k));
            play(Sound::Kickback);
        }
    }

private:
    const Manners manners;
    float spare = 0, shake = 0;
    double phaseUntil = 0, plungeAt = 0;
    int skillLane = 0;
    std::array<bool, 3> topLanes{};
    double lastLoop[2] = {-9, -9};

    std::string status() const override { return table.ballWaits() ? "PULL THE PLUNGER" : words(); }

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
        if (controls.start && idle()) begin();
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
            say(warnings == 1 ? manners.easy : "LAST WARNING", 1.5);
            play(Sound::Warning);
            return;
        }
        tilted = true;
        ++tally.tilts;
        letAllGo();
        say("TILT", 4, Picture::Tilt);
        play(Sound::Tilt);
    }

    // ================================================================ a game and its balls

    void begin() {
        for (auto& ball : table.balls) ball = {};
        beginGame();
        ballNumber = 0, extraBalls = 0, extraBallsLit = 0;
        locked.clear();
        jackpot = 50000;
        topLanes = {};
        bonusTimes = 1;
        newGame();
        ++tally.games;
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
        savedUntil = 0, railLitUntil = 0, comboUntil = 0, doubledUntil = 0;
        newBall();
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
        ballOver();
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
        for (auto& ball : table.balls) ball = {};
        locked.clear();
        finishGame(int(std::min(score / 100000, 200.0)));
    }

    // ================================================================ what the table tells

    void hear() {
        std::vector<Event> heard;
        heard.swap(table.events);
        for (const auto& event : heard) {
            switch (event.what) {
            case Happening::Hit: struck(event.which, event.strength); break;
            case Happening::Entered: passed(event.which, event.ball, event.strength); break;
            case Happening::OntoRail: play(Sound::Rail); break;
            case Happening::RolledBack: ++tally.rolledBack; break;
            case Happening::OverTheTop:
                ++tally.rides;
                overTheTop();
                table.part(Part::LoopGate) = false;
                break;
            case Happening::OffRail: play(Sound::CoasterEnd); break;
            case Happening::Drained: drained(); break;
            case Happening::Search: ++tally.searches; break;
            default: break;
            }
        }
    }

    void struck(int part, float strength) {
        if (part >= int(Part::Bumper1) && part <= int(Part::Bumper3)) {
            bumperGlow[std::size_t(part - int(Part::Bumper1))] = 1;
            play(Sound::Bumper);
            award(1000), bonus += 100;
            skillOpen = false;
            bumped();
        } else if (part == int(Part::LeftSling) || part == int(Part::RightSling)) {
            slingGlow[part == int(Part::RightSling)] = 1;
            play(Sound::Sling);
            award(150);
            slung();
        } else if (part >= int(Part::FirstOwn)) {
            hit(part, strength);
        }
    }

    void passed(int zone, int ball, float speed) {
        const bool upwards = table.balls[std::size_t(ball)].speed.y > 0;
        switch (Zone(zone)) {
        case Zone::ShooterTop:
            if (!upwards) return;
            table.part(Part::LoopGate) = true;
            if (ballStarted) return;
            ballStarted = true;
            savedUntil = now + 11;
            return;
        case Zone::TopLane1: case Zone::TopLane2: case Zone::TopLane3: topLane(zone - int(Zone::TopLane1)); return;
        case Zone::LeftLoop: loop(0, upwards); return;
        case Zone::RightLoop: loop(1, upwards); return;
        case Zone::LeftInlane: case Zone::RightInlane:
            award(2000), bonus += 200;
            railLitUntil = now + 7;
            comboUntil = std::max(comboUntil, now + 3.5);
            play(Sound::Lane);
            break;
        case Zone::LeftOutlane: case Zone::RightOutlane: award(8000), play(Sound::Lane); break;
        case Zone::Kickback: kickback(table.balls[std::size_t(ball)]); break;
        default: entered(zone, ball, speed); break;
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
        topLanes[std::size_t(lane)] = true;
        if (!(topLanes[0] && topLanes[1] && topLanes[2])) return;
        topLanes = {};
        ++tally.lanesDone;
        raiseBonus();
        lanesDone();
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
        looped(1 - side);
    }

    void kickback(Ball& ball) {
        if (!kickbackLit || tilted || ball.speed.y > 0) return;
        kickbackLit = false;
        ++tally.kickbacks;
        ball.speed = {.0f, 2.3f};
        say(manners.kickback, 1.4);
        play(Sound::Kickback);
    }

    // ================================================================ every tick

    void progress(float seconds) {
        shake = std::max(0.f, shake - .55f * seconds);
        spinnerTurn += spinnerSpeed * seconds, spinnerSpeed *= std::exp(-1.1f * seconds);
        for (auto& glow : bumperGlow) glow = std::max(0.f, glow - 6 * seconds);
        for (auto& glow : slingGlow) glow = std::max(0.f, glow - 6 * seconds);
        run(seconds);

        if (phase == Phase::Bonus && now > phaseUntil) afterBonus();
        rest();
        if (phase != Phase::Playing) return;
        serve();
        if (plungeAt > 0 && now > plungeAt) {
            table.plunge(.62f + .02f * float(pick(10)));
            play(Sound::Plunge);
            plungeAt = 0;
        }
        whilePlaying();
    }

    // ================================================================ lamps

    void light() {
        std::fill(lamps.begin(), lamps.end(), 0.f);
        if (idle()) return lampsAtRest();
        if (tilted) return;
        for (int k = 0; k < 3; ++k) set(int(Lamp::TopLane1) + k, topLanes[std::size_t(k)] ? 1.f : skillOpen && k == skillLane ? fast() : 0.f);
        for (int k = 2; k <= bonusTimes; ++k) set(int(Lamp::Bonus2) + k - 2, 1);
        if (extraBallsLit > 0) set(Lamp::ExtraBall, slow());
        if (now < comboUntil) set(Lamp::Combo, fast()), set(Lamp::LeftInlane, 1), set(Lamp::RightInlane, 1);
        if (now < doubledUntil) set(Lamp::DoubleScore, now > doubledUntil - 5 ? fast() : 1);
        if (kickbackLit) set(Lamp::Kickback, 1);
        if (now < savedUntil || !ballStarted) set(Lamp::ShootAgain, slow());
        else if (extraBalls > 0) set(Lamp::ShootAgain, 1);
        lightOwn();
    }
};
}
