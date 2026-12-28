// The rules of Night Haul: loads from coast to coast, on a tank that runs dry, and convoys of all the rigs at the dock.
//   The diner hands out a haul to the next of five towns. Good shots drive the truck; the pumps F-U-E-L fill its tank.
//   A dry tank only parks it: the miles stay, and the diner sends it off again. Five towns light the last run.
#pragma once
#include "../game.hpp"
#include "table_data.hpp"

namespace pinball::night_haul {

struct Town { const char* name; double miles; };           // from the town before it, as the roads really go
constexpr Town Towns[] = {{"FLAGSTAFF", 250}, {"AMARILLO", 610}, {"ST LOUIS", 760}, {"PITTSBURGH", 600}, {"THE CAPITAL", 250}};
constexpr int TownCount = 5, Pumps = 4, Riders = 4, GaugeLamps = 5;

class Game final : public pinball::Game {
public:
    float road = 0;                           // how far the little truck has come, 0 in the Mojave to 1 in the Capital

    // How often each thing of this table happened, over all games.
    struct Feats {
        int hauls = 0, parked = 0, tanks = 0, cargoes = 0, rigs = 0, convoys = 0, coffees = 0, riders = 0, lastRuns = 0, coastToCoast = 0;
        std::array<int, TownCount> delivered{};
    } feats;

    Game() : pinball::Game(Layout, {"EASY, DRIVER", "TOW TRUCK"}) {}

    bool hauling() const { return onTheRoad; }
    bool multiball() const override { return convoy || lastRun; }

    data::Row<Aim> aims(int side) const override {
        static constexpr Aim left[] = {{.21f, int(Lamp::Odometer)}, {.475f, int(Lamp::Dock)}, {.55f, int(Lamp::Dock)}, {.57f, int(Lamp::Dock)}, {.74f, int(Lamp::Overpass)}, {.92f, int(Lamp::Diner)}, {1.04f, int(Lamp::RightLoop)}};
        static constexpr Aim right[] = {{.40f, int(Lamp::Dock)}, {.475f, int(Lamp::Dock)}, {.525f, int(Lamp::Dock)}, {.71f, int(Lamp::Odometer)}, {.74f, int(Lamp::Odometer)}, {.92f, int(Lamp::Fuel)}, {1.04f, int(Lamp::LeftLoop)}};
        return side ? right : left;
    }

private:
    static constexpr float TankLasts = 26;    // seconds
    static constexpr int RigsForConvoy = 2;

    int town = 0;                             // the next one
    double miles = 0;                         // driven towards it
    float fuel = 0;                           // 0 to 1
    bool onTheRoad = false, dockLit = false, convoy = false, lastRun = false, superLit = false;
    std::array<bool, Riders> aboard{};
    double pumpsBackAt = 0;
    int overpasses = 0;
    std::vector<Wait> dock, diner;

    static constexpr int Shots = 6;
    enum Shot { LeftLoop, OverpassShot, OdometerShot, DockShot, DinerShot, RightLoop };
    std::uint32_t lastRunShots = 0;

    void shot(Shot which) {
        inARow();
        if (lastRun) lastRunShot(which);
    }

    // ================================================================ a game and its balls

    // The truck stays where the driver before left it.
    void newGame() override {
        onTheRoad = dockLit = convoy = lastRun = superLit = false;
        aboard = {}, overpasses = 0;
    }
    void newBall() override {
        dock.clear(), diner.clear();
        standUp();
    }
    void ballOver() override { onTheRoad = false; }
    void letAllGo() override {
        onTheRoad = false;
        for (auto& wait : dock) wait.until = now;
        for (auto& wait : diner) wait.until = now;
        for (const int ball : locked) dock.push_back({ball, now});
        locked.clear();
    }

    // ================================================================ what the table tells

    void bumped() override {
        if (convoy) jackpot += 1000;
        drive(20);
    }
    void looped(int side) override {
        shot(side ? RightLoop : LeftLoop);
        drive(150);
        if (convoy) convoyJackpot();
    }
    void lanesDone() override { lightDock(); }

    void hit(int number, float) override {
        const Part part = Part(number);
        play(Sound::Target);
        award(2500), bonus += 250;
        if (part >= Part::PumpF && part <= Part::PumpL) pump(part);
        else if (part >= Part::Rider1 && part <= Part::Rider4) pickUp(number - int(Part::Rider1));
        skillOpen = false;
    }

    void entered(int zone, int ball, float speed) override {
        const bool upwards = table.balls[std::size_t(ball)].speed.y > 0;
        switch (Zone(zone)) {
        case Zone::Odometer:
            spin(speed, upwards);
            drive(15 + 20 * double(speed));
            if (upwards) shot(OdometerShot);
            break;
        case Zone::Dock: intoDock(ball); break;
        case Zone::Diner: intoDiner(ball); break;
        default: break;
        }
    }

    // ================================================================ the truck on the road

    void startHaul() {
        onTheRoad = true, fuel = 1;
        ++feats.hauls;
        say(std::string("TO ") + Towns[town].name, 2.6);
        play(Sound::Engine);
    }
    void drive(double far) {
        if (!onTheRoad) return;
        miles += far;
        award(far * 40);
        if (miles >= Towns[town].miles) deliver();
    }
    void deliver() {
        onTheRoad = false, miles = 0;
        ++feats.delivered[std::size_t(town)];
        const double worth = 75000 + 25000.0 * town;
        award(worth), bonus += 5000;
        say("PAID " + figures(worth), 2.6, Picture::Delivered);
        play(Sound::ModeDone);
        ++town;
        if (town == 2) lightExtraBall();
    }
    void park() {
        onTheRoad = false;
        ++feats.parked;
        say("OUT OF GAS", 2.2, Picture::Fuel);
        play(Sound::Brakes);
    }

    void overTheTop() override {
        const double worth = (12000 + 3000.0 * std::min(overpasses, 10)) * (now < railLitUntil ? 2 : 1);
        ++overpasses;
        award(worth), bonus += 1000;
        play(Sound::OverTheTop);
        say("OVERPASS " + figures(worth), 1.8, Picture::Overpass);
        shot(OverpassShot);
        drive(200);
        if (convoy) convoyJackpot();
        if (overpasses == 5 || overpasses == 15) lightExtraBall();
    }

    void lightExtraBall() {
        ++extraBallsLit;
        say("STOP AT DINER", 2);
    }

    // ================================================================ pumps and hitchhikers

    int pumpsDown() const {
        int down = 0;
        for (int k = 0; k < Pumps; ++k) down += !table.there[std::size_t(int(Part::PumpF) + k)];
        return down;
    }
    void standUp() {
        if (pumpsDown() > 0) play(Sound::TargetsReset);
        for (int k = 0; k < Pumps; ++k) table.there[std::size_t(int(Part::PumpF) + k)] = true;
        pumpsBackAt = 0;
    }
    void pump(Part which) {
        table.part(which) = false;
        fuel = std::min(1.f, fuel + .15f);
        if (pumpsDown() < Pumps) return;
        ++feats.tanks;
        fuel = 1, pumpsBackAt = now + 1.2;
        award(15000);
        say("TANK IS FULL", 1.8, Picture::Fuel);
        play(Sound::Fuel);
        lightDock();
    }
    void pickUp(int rider) {
        aboard[std::size_t(rider)] = true;
        if (!std::all_of(aboard.begin(), aboard.end(), [](bool on) { return on; })) return;
        aboard = {};
        ++feats.riders;
        doubledUntil = now + 25, kickbackLit = true;
        say("ALL ABOARD  2X", 2);
        play(Sound::ModeStart);
    }

    // ================================================================ the dock

    void lightDock() {
        if (dockLit || multiball()) return;
        dockLit = true;
        play(Sound::VaultOpen);
    }

    void intoDock(int ball) {
        shot(DockShot);
        drive(80);
        if (multiball()) {
            dock.push_back({ball, now + 1.0});
            if (convoy && superLit) superJackpot();
            else award(15000), play(Sound::Target);
            return;
        }
        if (!dockLit) {
            dock.push_back({ball, now + 1.5});
            unload();
            return;
        }
        dockLit = false;
        ++feats.rigs;
        award(10000);
        locked.push_back(ball);
        play(Sound::VaultLock);
        ++toServe, serveAt = now + 1.2;
        ballStarted = false;
        serveByItself = int(locked.size()) >= RigsForConvoy;
        if (serveByItself) startConvoy();
        else say("RIG " + std::to_string(locked.size()) + " IS READY", 2, Picture::Convoy);
    }

    // A box of who knows what comes off the truck.
    void unload() {
        ++feats.cargoes;
        award(5000), bonus += 1000;
        play(Sound::DinkyPrize);
        switch (pick(5)) {
        case 0: award(30000), say("CARGO 30,000", 1.8); break;
        case 1: raiseBonus(); break;
        case 2: bonus += 15000, say("BONUS +15,000", 1.8); break;
        case 3: savedUntil = now + 14, say("BALL SAVER ON", 1.8); break;
        default: jackpot += 25000, say("JACKPOT +25,000", 1.8); break;
        }
    }

    void startConvoy() {
        convoy = true, superLit = false;
        ++feats.convoys;
        savedUntil = now + 18;
        rollOut();
        say("CONVOY", 3, Picture::Convoy);
        play(Sound::Horn);
    }
    void rollOut() {
        for (int k = 0; k < int(locked.size()); ++k) dock.push_back({locked[std::size_t(k)], now + 1.4 + .9 * k});
        locked.clear();
    }
    void convoyJackpot() {
        winJackpot();
        superLit = true;
    }
    void superJackpot() {
        superLit = false;
        ++tally.supers;
        const double worth = jackpot * 3;
        award(worth);
        say("SUPER " + figures(worth), 2.4, Picture::Convoy);
        play(Sound::SuperJackpot);
    }

    void endMultiball() override {
        if (lastRun) town = 0, miles = 0;     // and home again for the next load
        convoy = lastRun = superLit = false;
        jackpot = 50000;
        say("ONE BALL LEFT", 1.4);
    }

    // ================================================================ the diner, and the last run

    void intoDiner(int ball) {
        diner.push_back({ball, now + 1.4 + .8 * double(diner.size())});
        award(5000), bonus += 1000;
        shot(DinerShot);
        if (extraBallsLit > 0) {
            --extraBallsLit, ++extraBalls, ++tally.extras;
            say("EXTRA BALL", 2.2, Picture::Diner);
            play(Sound::ExtraBall);
        } else if (multiball()) {
            award(15000), play(Sound::Target);
        } else if (onTheRoad) {
            ++feats.coffees;
            fuel = std::min(1.f, fuel + .35f);
            say("COFFEE AND GAS", 1.6, Picture::Diner);
            play(Sound::Fuel);
        } else if (town < TownCount) {
            startHaul();
        } else {
            startLastRun();
        }
    }

    void startLastRun() {
        lastRun = true, lastRunShots = 0;
        ++feats.lastRuns;
        jackpot = 200000;
        savedUntil = now + 30;
        toServe += std::max(0, 2 - int(locked.size())), serveByItself = true, serveAt = now + 1;
        rollOut();
        say("THE LONG HAUL", 3, Picture::LongHaul);
        play(Sound::Horn);
    }
    int lastRunDone() const {
        int done = 0;
        for (int k = 0; k < Shots; ++k) done += lastRunShots >> k & 1;
        return done;
    }
    void lastRunShot(Shot which) {
        if (lastRunShots >> which & 1) return;
        lastRunShots |= 1u << which;
        ++tally.jackpots;
        award(jackpot);
        play(Sound::Jackpot);
        if (lastRunDone() < Shots) {
            say(std::to_string(lastRunDone()) + " OF 6 STATES", 1.6, Picture::LongHaul);
            return;
        }
        ++feats.coastToCoast;
        award(1000000);
        say("COAST TO COAST", 5, Picture::LongHaul);
        play(Sound::SuperJackpot);
        lastRunShots = 0;
    }

    // ================================================================ every tick

    float goal() const {
        double whole = 0, driven = 0;
        for (int k = 0; k < TownCount; ++k) whole += Towns[k].miles, driven += k < town ? Towns[k].miles : 0;
        return float((driven + miles) / whole);
    }
    void run(float seconds) override {
        road += std::clamp(goal() - road, -.35f * seconds, .12f * seconds);
        const bool rolling = onTheRoad && phase == Phase::Playing && !table.ballWaits() && dock.empty() && diner.empty();
        if (rolling && (fuel -= seconds / TankLasts) <= 0) park();
    }

    void whilePlaying() override {
        letGo(dock, [this](int ball) { table.release(ball, {.3575f, .836f}, {(pick(2) ? .10f : -.10f) + .02f * float(pick(3)), -.75f}); });
        letGo(diner, [this](int ball) { table.release(ball, {.5775f, .866f}, {-.17f - .03f * float(pick(4)), -.75f}); });
        if (pumpsBackAt > 0 && now > pumpsBackAt && !ballAtThePumps()) standUp();
    }

    bool ballAtThePumps() const {
        return std::any_of(table.balls.begin(), table.balls.end(), [](const Ball& ball) { return ball.where == Where::Wood && ball.at.y > .74f && ball.at.y < .86f && ball.at.x > .06f && ball.at.x < .21f; });
    }

    // ================================================================ lamps and words

    void lightOwn() override {
        for (int k = 0; k < Pumps; ++k) set(int(Lamp::PumpF) + k, table.there[std::size_t(int(Part::PumpF) + k)] ? slow() : 1);
        for (int k = 0; k < Riders; ++k) set(int(Lamp::Rider1) + k, aboard[std::size_t(k)] ? 1.f : 0.f);
        for (int k = 0; k < TownCount; ++k) set(int(Lamp::Flagstaff) + k, k < town ? 1.f : k == town && onTheRoad ? fast() : k == town ? slow() : 0.f);
        if (onTheRoad)
            for (int k = 0; k < GaugeLamps; ++k) set(int(Lamp::Gauge1) + k, fuel * GaugeLamps > float(k) ? (fuel < .2f ? fast() : 1) : 0);
        if (lastRun) {
            constexpr Lamp shots[Shots] = {Lamp::LeftLoop, Lamp::Overpass, Lamp::Odometer, Lamp::Dock, Lamp::Diner, Lamp::RightLoop};
            for (int k = 0; k < Shots; ++k) set(shots[k], lastRunShots >> k & 1 ? 0 : fast());
            set(Lamp::LongHaul, fast());
            return;
        }
        if (convoy) set(Lamp::LeftLoop, fast()), set(Lamp::RightLoop, fast()), set(Lamp::Overpass, fast()), set(Lamp::Dock, superLit ? fast() : 0);
        if (onTheRoad) set(Lamp::LeftLoop, slow()), set(Lamp::RightLoop, slow()), set(Lamp::Overpass, slow()), set(Lamp::Odometer, slow()), set(Lamp::Fuel, fuel < .4f ? fast() : slow());
        else if (!convoy) set(Lamp::Diner, slow()), set(Lamp::Fuel, dockLit ? 0 : slow());
        if (town == TownCount) set(Lamp::LongHaul, slow());
        if (dockLit) set(Lamp::Dock, fast());
        if (extraBallsLit > 0) set(Lamp::Diner, fast());
        if (now < railLitUntil) set(Lamp::Overpass, fast());
    }

    std::string status() const override {
        if (multiball()) return "JACKPOT " + figures(jackpot);
        if (onTheRoad) return std::to_string(int(Towns[town].miles - miles) + 1) + " MI  FUEL " + std::to_string(int(fuel * 100)) + "%";
        if (dockLit) return "PARK AT THE DOCK";
        return "STOP AT DINER";
    }
};
}
