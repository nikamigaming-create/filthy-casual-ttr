// The rules of Astr0's Funhouse: El Diablo, Dinky, the vault, REPCON's rocket, five places of the Mojave and Hoover Dam.
#pragma once
#include "../game.hpp"
#include "table_data.hpp"

namespace pinball::funhouse {

enum class Mode { Goodsprings, Strip, Helios, Primm, Novac, Count, None = Count };
constexpr int ModeCount = int(Mode::Count);

class Game final : public pinball::Game {
public:
    // The moving things, for the models.
    float doorOpen = 0;                       // 0 closed, 1 rolled aside
    float rocketAt = 0;                       // seconds since the launch, 0 on the ground
    float dinkyBites = 0;                     // seconds that Dinky still chews

    // How often each thing of this table happened, over all games.
    struct Feats {
        int prizes = 0, locks = 0, launches = 0, modesDone = 0, finals = 0, finalWins = 0, nuka = 0;
        std::array<int, ModeCount> modes{};
    } feats;

    Game() : pinball::Game(Layout, {"EASY, COURIER", "REX SAYS NO"}) {}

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
    bool multiball() const override { return launched || final; }

    data::Row<Aim> aims(int side) const override {
        static constexpr Aim left[] = {{.21f, int(Lamp::Coaster)}, {.45f, int(Lamp::Vault)}, {.53f, int(Lamp::Vault)}, {.60f, int(Lamp::Vault)}, {.75f, int(Lamp::Mill)}, {.92f, int(Lamp::Repcon)}, {1.04f, int(Lamp::RightLoop)}};
        static constexpr Aim right[] = {{.43f, int(Lamp::Vault)}, {.50f, int(Lamp::Vault)}, {.57f, int(Lamp::Vault)}, {.72f, int(Lamp::Coaster)}, {.75f, int(Lamp::Coaster)}, {.92f, int(Lamp::Dinky)}, {1.04f, int(Lamp::LeftLoop)}};
        return side ? right : left;
    }

private:
    bool vaultLit = false, launchReady = false, firstLocks = true;
    std::array<bool, 4> nuka{};
    double targetsBackAt = 0;
    int ridesThisGame = 0;

    // ---- modes
    Mode mode = Mode::None;
    int nextMode = 0, modeHits = 0;
    double modeUntil = 0;
    std::array<bool, ModeCount> played{}, done{};
    bool launched = false, final = false;
    std::uint32_t finalShots = 0;

    std::vector<Wait> dinky, repcon, backFromVault;
    bool countingDown = false;
    int counted = 0;
    double launchAt = 0;

    static constexpr int Shots = 7;
    enum Shot { LeftLoop, DinkyShot, CoasterShot, VaultShot, MillShot, RepconShot, RightLoop };

    // Every big shot also counts in the last battle.
    void shot(Shot which) {
        inARow();
        if (final) finalShot(which);
    }

    // ================================================================ a game and its balls

    void newGame() override {
        ridesThisGame = 0;
        mode = Mode::None;                        // the places already played stay lit until the dam has been held or lost
        chooseMode();
        vaultLit = launchReady = launched = final = countingDown = false;
        firstLocks = true;
        nuka = {};
    }
    void newBall() override {
        dinky.clear(), repcon.clear(), backFromVault.clear();
        rocketAt = 0, dinkyBites = 0;
        standUp();
        openVault(vaultLit);
    }
    void ballOver() override {
        if (mode != Mode::None) endMode(false);
    }
    void letAllGo() override {
        mode = Mode::None;
        countingDown = false;
        for (auto* hole : {&dinky, &repcon})
            for (auto& wait : *hole) wait.until = now;
        for (const int ball : locked) backFromVault.push_back({ball, now});
        locked.clear();
        launchReady = false;
        openVault(true);
        targetsBackAt = now + 2;
    }

    // ================================================================ what the table tells

    void bumped() override {
        if (launched) jackpot += 1000;
        forMode(Mode::Goodsprings);
    }
    void slung() override { chooseMode(); }
    void looped(int side) override {
        shot(side ? RightLoop : LeftLoop);
        forMode(Mode::Strip);
    }
    void lanesDone() override {
        if (mode == Mode::None && !multiball() && !allPlayed()) startMode(Mode(nextMode));
    }

    void hit(int number, float strength) override {
        const Part part = Part(number);
        if (part >= Part::Securitron1 && part <= Part::Securitron3) {
            table.part(part) = false;
            play(Sound::Target);
            award(5000), bonus += 500;
            if (securitronsDown() == 3) allSecuritrons();
        } else if (part >= Part::NukaN && part <= Part::NukaA) {
            play(Sound::Target);
            award(2500), bonus += 250;
            nuka[std::size_t(number - int(Part::NukaN))] = true;
            if (std::all_of(nuka.begin(), nuka.end(), [](bool on) { return on; })) drinkNuka();
        } else if (part == Part::MirrorLeft || part == Part::MirrorRight) {
            play(Sound::Target);
            award(2500), bonus += 250;
            forMode(Mode::Helios);
        } else if (part == Part::VaultDoor && strength > .3f) {
            play(Sound::VaultClang);
            award(1000);
        }
        if (part != Part::VaultDoor) skillOpen = false;
    }

    void entered(int zone, int ball, float speed) override {
        const bool upwards = table.balls[std::size_t(ball)].speed.y > 0;
        switch (Zone(zone)) {
        case Zone::Mill:
            spin(speed, upwards);
            if (upwards) shot(MillShot);
            break;
        case Zone::Dinky: dinkyEats(ball); break;
        case Zone::Repcon: intoRepcon(ball); break;
        case Zone::Vault: intoVault(ball); break;
        default: break;
        }
    }

    // ================================================================ the coaster, Dinky, Nuka-Cola

    void overTheTop() override {
        ++ridesThisGame;
        const double worth = (10000 + 2500.0 * std::min(ridesThisGame - 1, 12)) * (now < railLitUntil ? 2 : 1);
        award(worth), bonus += 1000;
        play(Sound::OverTheTop);
        say("EL DIABLO " + figures(worth), 1.8, Picture::Coaster);
        shot(CoasterShot);
        forMode(Mode::Primm);
        if (launched) winJackpot();
        if (ridesThisGame == 4 || ridesThisGame == 15) lightExtraBall();
    }

    void lightExtraBall() {
        ++extraBallsLit;
        say("FEED DINKY", 2);
    }

    void dinkyEats(int ball) {
        dinky.push_back({ball, now + 1.9 + .8 * double(dinky.size())});
        dinkyBites = 1.9f;
        ++feats.prizes;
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
        ++feats.nuka;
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
        ++feats.locks;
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
        table.release(ball, {Places[int(Zone::Vault)].at.x, .985f}, {pick(2) ? .06f : -.06f, -.75f});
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
        ++feats.launches;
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

    void endMultiball() override {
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
        ++feats.modes[int(which)];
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
        ++feats.modesDone;
        award(60000), bonus += 5000;
        say("WELL DONE 60,000", 2.2);
        play(Sound::ModeDone);
        if (std::count(done.begin(), done.end(), true) == 2) lightExtraBall();
    }

    void startFinal() {
        final = true, finalShots = 0;
        ++feats.finals;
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
        ++feats.finalWins;
        award(1000000);
        say("THE DAM IS OURS", 5, Picture::Dam);
        play(Sound::SuperJackpot);
        finalShots = 0;
        played = {}, done = {};
    }

    // ================================================================ every tick

    void run(float seconds) override {
        doorOpen += std::clamp((vaultLit ? 1.f : 0.f) - doorOpen, -1.1f * seconds, 1.1f * seconds);
        dinkyBites = std::max(0.f, dinkyBites - seconds);
        if (rocketAt > 0) rocketAt = rocketAt > 7 ? 0 : rocketAt + seconds;
        table.part(Part::VaultDoor) = !(vaultLit && doorOpen > .7f);
    }

    void whilePlaying() override {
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

    void lightOwn() override {
        for (int k = 0; k < 3; ++k) set(int(Lamp::Securitron1) + k, table.there[std::size_t(int(Part::Securitron1) + k)] ? slow() : 1);
        for (int k = 0; k < 4; ++k) set(int(Lamp::NukaN) + k, nuka[std::size_t(k)] ? 1.f : 0.f);
        for (int k = 0; k < ModeCount; ++k) set(int(Lamp::ModeGoodsprings) + k, done[std::size_t(k)] ? 1 : mode == Mode(k) ? fast() : played[std::size_t(k)] ? .35f : k == nextMode && mode == Mode::None ? slow() : 0);
        if (final) set(Lamp::FinalMode, fast());
        else if (allPlayed() && mode == Mode::None) set(Lamp::FinalMode, slow());

        const Lamp shots[Shots] = {Lamp::LeftLoop, Lamp::Dinky, Lamp::Coaster, Lamp::Vault, Lamp::Mill, Lamp::Repcon, Lamp::RightLoop};
        if (final) for (int k = 0; k < Shots; ++k) set(shots[k], finalShots >> k & 1 ? 0 : fast());
        if (vaultLit) set(Lamp::Vault, fast());
        if (launchReady) set(Lamp::Repcon, fast());
        else if (mode == Mode::None && !multiball()) set(Lamp::Repcon, slow());
        if (launched || now < railLitUntil) set(Lamp::Coaster, fast());
        if (extraBallsLit > 0) set(Lamp::Dinky, slow());
        lightMode();
    }

    void lightMode() {
        switch (mode) {
        case Mode::Strip: set(Lamp::LeftLoop, fast()), set(Lamp::RightLoop, fast()); break;
        case Mode::Helios: set(Lamp::MirrorLeft, fast()), set(Lamp::MirrorRight, fast()); break;
        case Mode::Primm: set(Lamp::Coaster, fast()); break;
        case Mode::Novac: set(Lamp::Dinky, fast()); break;
        case Mode::Goodsprings: set(Lamp::Mill, fast()); break;
        default: break;
        }
    }

    std::string status() const override {
        if (final) return "DAM " + figures(jackpot);
        if (launched) return "JACKPOT " + figures(jackpot);
        if (mode != Mode::None) return std::to_string(wanted(mode) - modeHits) + " MORE   " + std::to_string(int(modeLeft())) + " S";
        return "BALL " + std::to_string(ballNumber);
    }
};
}
