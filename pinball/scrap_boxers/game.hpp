// Scrap Boxers: a coin buys fights against three rivals, one after the other, until a head comes off. It is told what the
// levers do and knows nothing of New Vegas.
#pragma once
#include "../arcade.hpp"
#include "rival.hpp"

namespace pinball::scrap_boxers {

struct Controls {
    bool start = false;                        // true for one tick
    Orders levers;
};

// A thing that happened in the ring, for whoever shows and voices it.
struct Event {
    enum class What { Hit, Counter, Stopped, Parried, HeadOff, Raging, Spent } what;
    bool byKid;                                // the player's boxer did it; for the last two it is always the rival
    int side;                                  // of the one who did it
    float strength;
};

class Game : public Arcade {
public:
    enum class Stage { Entering, Fighting, HeadOff };

    Boxer kid, other;
    Rival rival;
    int bout = 0;                              // which of the rivals is in the ring, from 0
    int beaten = 0;                            // in this game
    Stage stage = Stage::Entering;
    float stageFor = 0;                        // seconds
    std::array<FlyingHead, 2> heads;           // the player's and the rival's, once they are off
    std::vector<Event> events;                 // since they were last read

    // How often each thing happened, over all games. The tests read it.
    struct Tally {
        int games = 0, hits = 0, counters = 0, stopped = 0, parried = 0, rages = 0, taken = 0, champions = 0, weak = 0;
        std::array<int, RivalCount> met{}, beaten{};
        std::array<double, RivalCount> seconds{};
    } tally;

    Game() : Arcade(int(Lamp::Count)) { rival.meet(Rivals[0]); }

    bool weakSprings() const { return stage == Stage::Fighting && stageFor > Tired; }

    void tick(const Controls& controls, float seconds) {
        now += seconds;
        if (controls.start && idle()) begin();
        spare += seconds;
        for (; spare >= Step; spare -= Step) step(controls.levers);
        const bool wasOver = phase == Phase::Over;
        rest();
        if (wasOver && phase == Phase::Attract) bout = 0, rival.meet(Rivals[0]), kid.rise(), other.rise();
        light();
        speak(int(Picture::Title));
    }

private:
    static constexpr float Step = 1 / 240.f;
    static constexpr float Entrance = 2.6f, Celebration = 4.2f, Tired = 45;            // seconds
    static constexpr float CleanHit = .095f, Counter = 1.3f, Heavy = 1.7f, OnWeakSprings = 1.8f;
    static constexpr int Prizes[RivalCount + 1] = {0, 1, 3, 8};                        // caps, by the number of rivals beaten
    static constexpr Sound Outbursts[RivalCount] = {Sound::Toast, Sound::Steam, Sound::Coin};      // what a rival's temper sounds like
    float spare = 0;

    // ================================================================ from one fight to the next

    void begin() {
        beginGame();
        ++tally.games;
        beaten = 0;
        meet(0);
    }

    void meet(int next) {
        bout = next;
        rival.meet(Rivals[next]);
        kid.rise(), other.rise();
        go(Stage::Entering);
        ++tally.met[std::size_t(next)];
        say(Rivals[next].name, Entrance, int(Picture::Mort) + next);
        play(Sound::Riser);
    }
    void go(Stage next) { stage = next, stageFor = 0; }

    void step(const Orders& levers) {
        stageFor += Step;
        const bool fighting = phase == Phase::Playing && stage == Stage::Fighting;
        if (!fighting) {
            kid.tick({}, Step), other.tick({}, Step);
            if (kid.headOff) heads[0].tick(Step);
            if (other.headOff) heads[1].tick(Step);
            if (phase == Phase::Playing) goOn();
            return;
        }
        tally.seconds[std::size_t(bout)] += Step;
        fight(levers);
    }

    void goOn() {
        if (stage == Stage::Entering && stageFor > Entrance) {
            go(Stage::Fighting);
            play(Sound::Bell);
            say("FIGHT!", 1);
        }
        if (stage != Stage::HeadOff || stageFor < Celebration) return;
        if (kid.headOff) return finishGame(Prizes[beaten]);
        if (beaten < RivalCount) return meet(beaten);
        ++tally.champions;
        finishGame(Prizes[beaten]);
        say("CHAMPION", 6, Picture::Champion);
    }

    // ================================================================ the fight

    void fight(const Orders& levers) {
        const auto mood = rival.mood;
        const Orders answer = rival.think(other, kid, Step, [this](int below) { return pick(below); });
        if (rival.mood != mood) moodChanged();
        const bool wasSlow = weakSprings() && stageFor - Step <= Tired;
        if (wasSlow) say("SPRINGS ARE WEAK", 2), play(Sound::Warning), ++tally.weak;

        swings(kid, levers), swings(other, answer);
        const auto mine = kid.tick(levers, Step), theirs = other.tick(answer, Step);
        for (int side = 0; side < 2 && stage == Stage::Fighting; ++side) if (mine[std::size_t(side)]) land(kid, other, side);
        for (int side = 0; side < 2 && stage == Stage::Fighting; ++side) if (theirs[std::size_t(side)]) land(other, kid, side);
        kid.settle(Step, weakSprings()), other.settle(Step, weakSprings());
    }

    // A blow is heard when it is let fly.
    void swings(const Boxer& who, const Orders& orders) {
        for (std::size_t side = 0; side < 2; ++side)
            if (orders.strike[side] && !who.arms[side].told && who.arms[side].move == Arm::Move::Ready && !who.spent) play(Sound::Swing);
    }

    void moodChanged() {
        if (rival.mood == Rival::Mood::Raging) {
            ++tally.rages;
            tell(Event::What::Raging, false, 0, 1);
            say("IT IS FURIOUS!", 1.6), play(Outbursts[bout]);
        } else if (rival.mood == Rival::Mood::Spent) {
            tell(Event::What::Spent, false, 0, 1);
            say("NOW HIT IT!", 1.4);
        }
    }

    void tell(Event::What what, bool byKid, int side, float strength) { events.push_back({what, byKid, side, strength}); }
    void earn(double points) { score += points; }

    void land(Boxer& from, Boxer& to, int side) {
        const bool byKid = &from == &kid;
        const Arm blow = from.arms[std::size_t(side)];
        Arm& met = to.arms[std::size_t(across(side))];
        if (met.guarding()) return stop(from, to, side, blow, met, byKid);

        const bool counter = to.arms[Left].striking() || to.arms[Right].striking();
        const float strength = CleanHit * blow.power * blow.power * (counter ? Counter : 1) * (blow.heavy ? Heavy : 1) * (weakSprings() ? OnWeakSprings : 1);
        const float before = to.neck;
        to.neck += strength / (byKid ? rival.character().tough : 1), to.calm = 0;
        if (to.neck < 1 && std::floor(before * 4) != std::floor(to.neck * 4)) play(Sound::Neck);      // another quarter of its spring is out
        to.push((side == Left ? 1.f : -1.f) * .9f * blow.power, 1.6f * blow.power);
        if (counter && !to.unshaken && blow.power > .5f)              // a tap stops nobody
            for (auto& arm : to.arms) if (arm.striking()) arm.begin(Arm::Move::Returning, to.pace.back);
        tell(counter ? Event::What::Counter : Event::What::Hit, byKid, side, blow.power);
        play(Sound::Clank);
        if (byKid) {
            ++tally.hits, tally.counters += counter;
            rival.hit(side);
            earn((counter ? 1500 : 500) * std::round(blow.power * 10) / 10);
            if (counter) say("COUNTER!", .9);
        } else {
            ++tally.taken;
        }
        if (to.neck >= 1) loseHead(to, from, side);
    }

    void stop(Boxer& from, Boxer& to, int side, const Arm& blow, Arm& met, bool byKid) {
        constexpr float InTime = .17f;         // seconds since the arm went up
        const bool parried = met.guardFor < InTime && !blow.heavy;
        if (parried) {
            const float open = byKid ? .58f : rival.character().dazed;
            if (!from.unshaken) from.daze(Left, open), from.daze(Right, open);
            from.push(0, .8f);
            to.arms[Left].spring = to.arms[Right].spring = 1;
        } else {
            to.neck = std::min(.97f, to.neck + (blow.heavy ? .10f : .02f) * blow.power);
            met.strength = std::max(0.f, met.strength - .28f * blow.power), to.push(0, .5f * blow.power);
            if (!from.unshaken) from.daze(side, .32f);
        }
        tell(parried ? Event::What::Parried : Event::What::Stopped, !byKid, across(side), blow.power);
        play(parried ? Sound::Parry : Sound::Clunk);
        if (byKid) return rival.stoppedOne();
        rival.stopped();
        ++(parried ? tally.parried : tally.stopped);
        earn(parried ? 1000 : 100);
        if (parried) say("WELL TIMED!", .9);
    }

    void loseHead(Boxer& loser, Boxer& winner, int side) {
        const bool byKid = &winner == &kid;
        const float left = std::max(0.f, Tired - stageFor);          // seconds until the springs would have been weak
        loser.headOff = true, loser.neck = 1;
        const float out = std::cos(Axis) * Apart * (byKid ? 1.f : -1.f), away = side == Left ? 1.f : -1.f;
        FlyingHead& head = heads[byKid ? 1 : 0];
        head = {};
        head.at = {out, out, Size * (Builds[byKid ? 1 + bout : 0].neck + SpringLength + NeckRise)};
        // To where the player sees it lie: a rival's towards the front, the player's own across the mat.
        if (byKid) head.speed = {.03f + .13f * away, -.27f + .03f * away, 1.f};
        else head.speed = {.17f - .13f * away, .17f + .13f * away, 1.f};
        head.spin = away * 9;
        for (auto& arm : loser.arms) arm.guardFor = -1;
        go(Stage::HeadOff);
        tell(Event::What::HeadOff, byKid, side, 1);
        play(Sound::HeadOff);
        say("ITS HEAD IS OFF!", Celebration);
        if (!byKid) return say("YOUR HEAD IS OFF", Celebration, Picture::Headless);
        ++tally.beaten[std::size_t(bout)], ++beaten;
        const double fast = left * 200, whole = std::floor((1 - kid.neck) * 10) * 1000;
        earn(10000.0 * beaten + std::floor(fast / 100) * 100 + whole);
    }

    // ================================================================ lamps and words

    void light() {
        std::fill(lamps.begin(), lamps.end(), 0.f);
        if (idle()) return lampsAtRest();
        const int hot = int(rival.temper * 6 + .02f);
        const bool raging = rival.mood == Rival::Mood::Raging;
        for (int k = 0; k < 6; ++k) set(int(Lamp::Temper1) + k, raging ? fast() : k < hot ? 1.f : 0.f);
        for (int k = 0; k < RivalCount; ++k) set(int(Lamp::Beaten1) + k, k < beaten ? 1.f : k == bout ? slow() : 0.f);
    }

    std::string status() const override {
        if (weakSprings()) return "SPRINGS ARE WEAK";
        return Rivals[bout].name;
    }
};
}
