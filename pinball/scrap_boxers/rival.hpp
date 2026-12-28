// The one on the other side of the ring, and its temper. Every rival has a character of its own, and each loses its temper
// in its own way: then it forgets its guard and strikes wildly, and afterwards it stands there with its arms down.
#pragma once
#include "boxer.hpp"

namespace pinball::scrap_boxers {

struct Character {
    const char* name;                      // no longer than a line of the display
    Pace pace;                             // of its blows while it is calm
    float uneven;                          // how much longer it may draw back for one than for another, as a share
    float tough;                           // how many times as much its neck bears
    float dazed;                           // seconds it is open after a blow that was stopped just in time
    float rest;                            // seconds between them, more or less
    int most;                              // how many it may strike in a row
    float guard;                           // how often it sees a blow coming, 0 to 1
    float learns;                          // how much more often from the side it was hit from before

    // What heats it, as a share of all it can bear.
    float byHit, byStopped;                // a blow it takes, and a blow of its own that was stopped
    float byItself, byWaiting;             // a second that passes, and a second in which nobody strikes

    Pace rage;
    int blows;                             // how many it strikes in its rage
    bool heavy;                            // both fists at once, that no guard stops altogether
    float spent;                           // seconds it stands open afterwards
};

constexpr Character Rivals[] = {
    // A butler. He bears a lot, and is sorry afterwards.
    {"MANNERLY MORT", {.44f, .13f, .30f}, .1f, 1.15f, .62f, 1.15f, 1, .42f, 0, .19f, .13f, -.010f, 0, {.20f, .11f, .16f}, 4, false, 1.9f},
    // A drill sergeant under pressure. He boils over all by himself, and faster when he misses.
    {"SGT KETTLE", {.30f, .10f, .24f}, .30f, 1.15f, .62f, .92f, 2, .50f, 0, .07f, .14f, .080f, 0, {.17f, .10f, .13f}, 6, false, 2.0f},
    // He remembers which side you like. Nothing angers him but customers who do not pay.
    {"THE AUDITOR", {.17f, .09f, .18f}, .8f, 2.1f, .22f, .36f, 3, .62f, .28f, -.02f, .20f, 0, .40f, {.70f, .10f, .30f}, 1, true, 1.6f},
};
constexpr int RivalCount = int(std::size(Rivals));

class Rival {
public:
    enum class Mood { Calm, Raging, Spent };

    Mood mood = Mood::Calm;
    float temper = 0;                      // 0 to 1

    void meet(const Character& next) { *this = {}, who = &next, rest = next.rest; }
    const Character& character() const { return *who; }

    void hit(int from) { heat(who->byHit), lastHitFrom = from; }
    void stopped() { heat(who->byStopped); }
    void stoppedOne() { rest = std::min(rest, .08f); }          // whoever runs into its guard gets an answer at once

    // ``dice(n)`` gives a number below n.
    template<class Dice> Orders think(Boxer& self, const Boxer& other, float seconds, const Dice& dice) {
        self.pace = mood == Mood::Raging ? who->rage : who->pace;
        self.unshaken = mood == Mood::Raging, self.spent = mood == Mood::Spent;
        const bool quiet = !other.arms[Left].striking() && !other.arms[Right].striking();
        waited = quiet ? waited + seconds : 0;
        if (mood == Mood::Calm) heat(who->byItself * seconds + (waited > 1.2f ? who->byWaiting * seconds : 0));
        switch (mood) {
        case Mood::Calm: return beCalm(self, other, seconds, dice);
        case Mood::Raging: return rage(self);
        default: return pant(seconds);
        }
    }

private:
    const Character* who = &Rivals[0];
    float rest = 1, waited = 0, left = 0;  // seconds: until the next blow, without any blow of the other, of this mood
    bool boiling = false;                  // has had enough, and goes off as soon as its arms are free
    int blows = 0, side = Left, lastHitFrom = -1;
    std::array<bool, 2> saw{};             // the other one's blows that it has made up its mind about
    std::array<float, 2> raiseIn{}, holdFor{};

    void heat(float much) {
        if (mood != Mood::Calm || boiling) return;
        temper = std::clamp(temper + much, 0.f, 1.f);
        boiling = temper >= 1;
    }

    template<class Dice> Orders beCalm(Boxer& self, const Boxer& other, float seconds, const Dice& dice) {
        Orders orders;
        watch(other, seconds, dice, orders);
        const bool free = !self.arms[Left].striking() && !self.arms[Right].striking();
        if (boiling && free) return lose(), orders;
        rest -= seconds;
        if (rest > 0 || self.arms[std::size_t(side)].move != Arm::Move::Ready) return orders;
        self.arms[std::size_t(side)].heavy = false;
        self.pace.draw *= 1 + who->uneven * .01f * float(dice(100));
        orders.strike[std::size_t(side)] = true, orders.guard = {};
        side = dice(3) ? across(side) : side;
        if (--blows > 0) rest = .10f;
        else blows = 1 + dice(who->most), rest = who->rest * (.6f + .008f * float(dice(100)));
        return orders;
    }

    // Raises an arm against a blow that it sees coming, but only after a moment.
    template<class Dice> void watch(const Boxer& other, float seconds, const Dice& dice, Orders& orders) {
        for (int from = 0; from < 2; ++from) {
            const auto mine = std::size_t(across(from));
            const bool coming = other.arms[std::size_t(from)].striking();
            if (coming && !saw[std::size_t(from)]) {
                const float chance = who->guard + (from == lastHitFrom ? who->learns : 0);
                if (float(dice(1000)) < chance * 1000) raiseIn[mine] = .05f + .0008f * float(dice(100)), holdFor[mine] = .30f;
            }
            saw[std::size_t(from)] = coming;
            if (raiseIn[mine] > 0) raiseIn[mine] -= seconds;
            else if (holdFor[mine] > 0) holdFor[mine] -= seconds, orders.guard[mine] = true;
        }
    }

    void lose() { mood = Mood::Raging, boiling = false, blows = who->blows, holdFor = raiseIn = {}; }

    Orders rage(Boxer& self) {
        Orders orders;
        const bool ready = self.arms[Left].move == Arm::Move::Ready && self.arms[Right].move == Arm::Move::Ready;
        if (blows > 0) {
            if (who->heavy ? !ready : self.arms[std::size_t(side)].move != Arm::Move::Ready || self.arms[std::size_t(across(side))].striking()) return orders;
            for (int k = 0; k < 2; ++k) self.arms[std::size_t(k)].heavy = who->heavy, orders.strike[std::size_t(k)] = who->heavy || k == side;
            for (auto& arm : self.arms) arm.spring = 1;
            side = across(side), --blows;
        } else if (ready) {
            mood = Mood::Spent, left = who->spent;
        }
        return orders;
    }

    Orders pant(float seconds) {
        left -= seconds, temper = std::max(0.f, left / who->spent);
        if (left <= 0) mood = Mood::Calm, temper = 0, rest = who->rest, blows = 1;
        return {};
    }
};
}
