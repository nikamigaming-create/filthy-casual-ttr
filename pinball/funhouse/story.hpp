// The stories of the Mojave, acted out on the table by little people: who defends, who attacks, who falls.
// Defenders stand on the covers of the slings, attackers come down the playfield, and the ball runs them over.
// It knows the game and its table, not New Vegas; people.hpp dresses whoever is told of here.
#pragma once
#include "../effects.hpp"
#include "../figure.hpp"
#include "../forms.hpp"
#include "../model_data.hpp"
#include "game.hpp"

namespace pinball::funhouse {
using forms::Voice;

enum class Role { Sunny, Settler, Ganger1, Ganger2, Dynamiter, Courier, Securitron, Benny, Chairman, Trooper, Raider1, Raider2, PrimmSlim, Convict, Boone, Ranger, Legionary1, Legionary2, Lanius, Count };
enum class Weapon { Rifle, Pistol, Dynamite, Blade, Laser };

struct Actor {
    enum class Doing { Away, Walks, Fights, Throws, Falls, Flies, Lies, Cheers };
    Role role = Role::Settler;
    Weapon weapon = Weapon::Rifle;
    bool defends = false;
    Doing doing = Doing::Away;
    figure::V at, goal, speed;                 // metres on the table
    float facing = 0, slope = 0;               // to the left, in radians; how far the gun points down
    float since = 0;                           // seconds in what it is doing
    float nextShot = 0, kick = 0, stride = 0, spin = 0, whim = 0;

    bool alive() const { return doing == Doing::Walks || doing == Doing::Fights || doing == Doing::Throws || doing == Doing::Cheers; }
    void start(Doing what) { doing = what, since = 0; }
};

constexpr float PersonHigh = .062f;                // metres; the ball is .027 wide
constexpr float PersonScale = PersonHigh * model::UnitsPerMetre / 128;

class Story {
public:
    struct Line { Voice voice; float length; };
    struct Shot { bool laser; };
    static constexpr int Defenders = 3, Attackers = 5;

    std::array<Actor, Defenders + Attackers> actors;
    Effects effects;
    std::vector<Line> lines;                       // to be said, one after the other
    std::vector<Shot> shots;                       // to be heard
    int explosions = 0, nukes = 0, bigNukes = 0;   // to be heard

    void tick(Game& game, float seconds) {
        now += seconds;
        follow(game);
        for (auto& actor : actors) act(actor, seconds);
        if (bomb.left > 0) burn(seconds);
        bowl(game);
        effects.tick(seconds);
    }

    // Where somebody stands and how they are turned, as units of a grown body. Whoever falls turns over around the hips.
    static figure::Rigid standing(const Actor& a, bool robot) {
        using Doing = Actor::Doing;
        const auto turned = figure::around({0, 0, 1}, a.facing);
        if (a.doing == Doing::Flies) return turned * figure::about({0, 0, 60}, figure::around({1, 0, 0}, a.since * a.spin));
        if (a.doing == Doing::Falls || a.doing == Doing::Lies) {
            const float over = a.doing == Doing::Falls ? 1.5f * std::min(1.f, a.since * a.since * 4) : 1.5f;
            return turned * figure::shift({0, 0, 9}) * figure::about({0, 0, 9}, figure::around({1, 0, 0}, over));
        }
        return robot ? turned * figure::around({0, 1, 0}, .05f * std::sin(a.since * (a.doing == Doing::Cheers ? 14.f : 3.f))) : turned;
    }

    // How somebody stands right now.
    static figure::Stance stance(const Actor& a) {
        const bool rifle = a.weapon == Weapon::Rifle;
        using Doing = Actor::Doing;
        switch (a.doing) {
        case Doing::Walks: return figure::walking(a.stride, rifle);
        case Doing::Throws: return figure::throwing(std::min(1.f, a.since / .8f));
        case Doing::Cheers: return figure::cheering(a.since + a.whim, rifle);
        case Doing::Falls: case Doing::Flies: return figure::mixed(ready(a), figure::limp(1, a.whim), std::min(1.f, a.since * 4));
        case Doing::Lies: return figure::limp(1, a.whim);
        default: return ready(a);
        }
    }

private:
    using Doing = Actor::Doing;
    struct Cast { Role role; Weapon weapon; };
    struct Play {
        Cast defenders[Defenders], attackers[Attackers];
        Line opening[2], won, lost;
    };
    static const Play& play(int number) {
        static const Play plays[ModeCount + 1] = {
            {{{Role::Sunny, Weapon::Rifle}, {Role::Settler, Weapon::Rifle}, {Role::Settler, Weapon::Rifle}},
             {{Role::Ganger1, Weapon::Pistol}, {Role::Dynamiter, Weapon::Dynamite}, {Role::Ganger2, Weapon::Pistol}, {Role::Ganger1, Weapon::Pistol}, {Role::Dynamiter, Weapon::Dynamite}},
             {{Voice::GoodsLook, 3.6f}, {Voice::GoodsGang3, 5}}, {Voice::GoodsWin, 4.5f}, {Voice::GoodsGang2, 3.5f}},
            {{{Role::Courier, Weapon::Pistol}, {Role::Securitron, Weapon::Laser}, {Role::Securitron, Weapon::Laser}},
             {{Role::Benny, Weapon::Pistol}, {Role::Chairman, Weapon::Pistol}, {Role::Chairman, Weapon::Pistol}, {Role::Chairman, Weapon::Pistol}, {Role::Chairman, Weapon::Pistol}},
             {{Voice::StripWelcome, 2.2f}, {Voice::StripBenny, 4.5f}}, {Voice::Jackpot, 2.2f}, {Voice::StripLost, 2.8f}},
            {{{Role::Trooper, Weapon::Rifle}, {Role::Trooper, Weapon::Rifle}, {Role::Trooper, Weapon::Rifle}},
             {{Role::Raider1, Weapon::Pistol}, {Role::Raider2, Weapon::Rifle}, {Role::Raider1, Weapon::Pistol}, {Role::Raider2, Weapon::Rifle}, {Role::Raider1, Weapon::Pistol}},
             {{Voice::HeliosWelcome, 2.2f}, {Voice::Watch1, 1.5f}}, {Voice::HeliosWin, 4}, {Voice::HeliosOld, 3}},
            {{{Role::PrimmSlim, Weapon::Laser}, {Role::Settler, Weapon::Rifle}, {Role::Trooper, Weapon::Rifle}},
             {{Role::Convict, Weapon::Pistol}, {Role::Convict, Weapon::Pistol}, {Role::Dynamiter, Weapon::Dynamite}, {Role::Convict, Weapon::Pistol}, {Role::Ganger2, Weapon::Pistol}},
             {{Voice::PrimmAsk, 3.4f}, {Voice::PrimmRobot1, 3.4f}}, {Voice::PrimmWin, 3}, {Voice::GoodsGang1, 3.4f}},
            {{{Role::Boone, Weapon::Rifle}, {Role::Settler, Weapon::Rifle}, {Role::Ranger, Weapon::Rifle}},
             {{Role::Legionary1, Weapon::Blade}, {Role::Legionary2, Weapon::Blade}, {Role::Legionary1, Weapon::Blade}, {Role::Legionary2, Weapon::Blade}, {Role::Legionary1, Weapon::Blade}},
             {{Voice::NovacReady, 3}, {Voice::NovacBoone, 1.6f}}, {Voice::NovacWin, 4.6f}, {Voice::DamLanius3, 2.4f}},
            {{{Role::Ranger, Weapon::Rifle}, {Role::Trooper, Weapon::Rifle}, {Role::Boone, Weapon::Rifle}},
             {{Role::Legionary1, Weapon::Blade}, {Role::Legionary2, Weapon::Pistol}, {Role::Lanius, Weapon::Blade}, {Role::Legionary1, Weapon::Blade}, {Role::Legionary2, Weapon::Pistol}},
             {{Voice::DamYesMan, 2.8f}, {Voice::DamLanius1, 3}}, {Voice::DamWin, 4.5f}, {Voice::DamLost, 2.6f}},
        };
        return plays[number];
    }

    double now = 0;
    int stage = -1, cast = -1, hits = 0, won = 0, wins = 0, supers = 0, jackpots = 0;
    double restUntil = 0;
    std::uint32_t chance = 362436069u;

    float random(float low, float high) {
        chance ^= chance << 13, chance ^= chance >> 17, chance ^= chance << 5;
        return low + (high - low) * float(chance >> 8) / float(1 << 24);
    }
    static figure::Stance ready(const Actor& a) {
        const float breath = std::sin(a.since * 2 + a.whim * 9);
        figure::Stance s = figure::aiming(a.weapon == Weapon::Rifle, a.kick, a.slope, breath);
        if (a.weapon == Weapon::Blade || a.weapon == Weapon::Dynamite) {
            const float raised = .5f + .5f * std::sin(a.since * 7 + a.whim * 5);
            s.twoHanded = false;
            s.gunAt = {17, 12 + 8 * raised, 96 + 22 * raised}, s.gunWay = {-.2f, .9f - .7f * raised, .3f + .7f * raised}, s.gunUp = {0, -1, .4f};
            s.hand[0] = {-20, 14, 84};
        }
        return s;
    }

    static figure::V post(int defender) {
        constexpr figure::V posts[Defenders] = {{.157f, .437f, .045f}, {.533f, .437f, .045f}, {.512f, .388f, .045f}};
        return posts[defender];
    }

    // ---- what the game tells
    void follow(Game& game) {
        const int wanted = game.lastStand() ? ModeCount : game.playing() == Mode::None ? -1 : int(game.playing());
        if (wanted != stage) {
            if (stage >= 0) finish(stage == ModeCount ? game.feats.finalWins > wins : game.feats.modesDone > won);
            won = game.feats.modesDone, wins = game.feats.finalWins, hits = 0;
            stage = wanted;
            if (stage >= 0) open(stage);
        }
        if (stage < 0 && now > restUntil) man(game.lastStand() ? ModeCount : int(game.nextUp()));
        const int counted = stage == ModeCount ? game.partsHeld() : stage >= 0 ? game.hitsInMode() : 0;
        if (counted > hits) strike();
        hits = counted;
        if (game.tally.supers > supers) smallBang();
        supers = game.tally.supers;
        if (game.tally.jackpots > jackpots && game.tally.jackpots % 3 == 0 && stage < 0) smallBang();
        jackpots = game.tally.jackpots;
    }

    // The defenders of a place take their posts before its story begins.
    void man(int number) {
        if (cast == number) return;
        cast = number;
        for (int k = 0; k < Defenders; ++k) {
            Actor& a = actors[std::size_t(k)];
            a = {};
            a.role = play(number).defenders[k].role, a.weapon = play(number).defenders[k].weapon;
            a.defends = true, a.at = a.goal = post(k), a.whim = random(-1, 1), a.nextShot = random(.3f, 1.5f);
            a.start(Doing::Fights);
        }
        for (int k = 0; k < Attackers; ++k) {
            Actor& a = actors[std::size_t(Defenders + k)];
            a = {};
            a.role = play(number).attackers[k].role, a.weapon = play(number).attackers[k].weapon;
            a.since = -float(k) * .9f;
        }
    }
    void open(int number) {
        cast = -1;
        man(number);
        lines.push_back(play(number).opening[0]), lines.push_back(play(number).opening[1]);
    }
    void finish(bool victory) {
        const Play& played = play(stage);
        lines.clear();
        lines.push_back(victory ? played.won : played.lost);
        for (auto& a : actors) {
            if (!a.alive()) continue;
            if (a.defends == victory) a.start(Doing::Cheers);
            else fell(a);
        }
        if (stage == ModeCount) bigBang();             // the last stand ends with it, won or lost
        else if (victory) blowUp(.345f, .66f, .10f);
        restUntil = now + 4;
    }

    // ---- blows
    void strike() {
        int fallen = 0;
        figure::V where{.345f, .62f, 0};
        for (auto& a : actors)
            if (!a.defends && a.alive() && fallen < 2) where = a.at, hurl(a, {random(-.25f, .25f), random(.1f, .4f), .9f}), ++fallen;
        if (stage == int(Mode::Helios)) effects.beam(where.x, where.y), ++explosions;
        else blowUp(where.x, where.y, .07f);
    }
    void blowUp(float x, float y, float wide) { effects.burst(x, y, 0, wide), ++explosions; }
    void smallBang() {
        effects.nuke(.345f, .70f, .26f), ++nukes;
        lines.push_back({Voice::Goner, 2});
    }
    void bigBang() {
        effects.nuke(.345f, .74f, .62f), ++bigNukes;
        for (auto& a : actors) if (!a.defends && a.alive()) hurl(a, {(a.at.x - .345f) * 4, random(-.2f, .4f), 1.4f});
        lines.push_back({Voice::NuclearWinter, 5});
    }
    void fell(Actor& a) { a.start(Doing::Falls), a.whim = random(-1, 1); }
    void hurl(Actor& a, figure::V speed) {
        a.start(Doing::Flies);
        a.speed = speed, a.spin = random(5, 11), a.whim = random(-1, 1);
    }

    // The ball runs over whoever stands in its way. It does not feel them.
    void bowl(Game& game) {
        for (const auto& ball : game.table.balls) {
            if (ball.where != Where::Wood || ball.height > .03f) continue;
            for (auto& a : actors) {
                if (a.defends || !a.alive()) continue;
                const float x = a.at.x - ball.at.x, y = a.at.y - ball.at.y;
                if (x * x + y * y > .024f * .024f || length(ball.speed) < .12f) continue;
                hurl(a, {ball.speed.x * .8f, ball.speed.y * .8f, .5f + .35f * length(ball.speed)});
                game.bowledOver();
            }
        }
    }

    // ---- one person
    void act(Actor& a, float seconds) {
        a.since += seconds;
        a.kick = std::max(0.f, a.kick - 7 * seconds);
        switch (a.doing) {
        case Doing::Away: if (stage >= 0 && !a.defends && a.since > 1) enter(a); break;
        case Doing::Walks: walk(a, seconds); break;
        case Doing::Fights: if (stage >= 0) fight(a); break;
        case Doing::Throws:
            if (a.since > .55f && a.nextShot > 0) a.nextShot = 0, thrown(a);
            if (a.since > 1) a.start(Doing::Fights), a.nextShot = random(1.6f, 3.2f);
            break;
        case Doing::Falls: if (a.since > .55f) a.start(Doing::Lies); break;
        case Doing::Flies: fly(a, seconds); break;
        case Doing::Lies: if (a.since > 1.6f) a.start(Doing::Away), a.since = random(-1.5f, 0); break;
        case Doing::Cheers: if (a.since > 3.4f) a.start(a.defends ? Doing::Fights : Doing::Away); break;
        }
    }
    void enter(Actor& a) {
        constexpr float gates[] = {.093f, .235f, .475f, .600f};
        const float gate = gates[int(random(0, 3.99f))];
        a.at = {gate, .86f, 0};
        a.goal = {std::clamp(gate + random(-.10f, .10f), .13f, .56f), a.weapon == Weapon::Blade ? random(.47f, .56f) : random(.55f, .73f), 0};
        a.whim = random(-1, 1), a.nextShot = random(.4f, 1.6f), a.stride = random(0, 1);
        a.start(Doing::Walks);
    }
    void walk(Actor& a, float seconds) {
        const float x = a.goal.x - a.at.x, y = a.goal.y - a.at.y, left = std::sqrt(x * x + y * y);
        const float pace = .085f * seconds;
        if (left <= pace) { a.start(Doing::Fights); return; }
        a.at.x += x / left * pace, a.at.y += y / left * pace;
        a.facing = std::atan2(-x, y);
        a.stride += pace * model::UnitsPerMetre / (figure::Stride * PersonScale);
    }
    const Actor* enemy(const Actor& a) const {
        const Actor* nearest = nullptr;
        float least = 9;
        for (const auto& other : actors) {
            if (other.defends == a.defends || !other.alive()) continue;
            const float x = other.at.x - a.at.x, y = other.at.y - a.at.y;
            if (x * x + y * y < least) least = x * x + y * y, nearest = &other;
        }
        return nearest;
    }
    void fight(Actor& a) {
        const Actor* const foe = enemy(a);
        if (!foe) return;
        const float x = foe->at.x - a.at.x, y = foe->at.y - a.at.y, far_ = std::max(.03f, std::sqrt(x * x + y * y));
        a.facing = std::atan2(-x, y);
        a.slope = std::clamp((a.at.z - foe->at.z) / far_, -.5f, .5f);
        if (a.weapon == Weapon::Blade || a.since < a.nextShot) return;
        if (a.weapon == Weapon::Dynamite) { a.start(Doing::Throws), a.nextShot = 1; return; }
        a.nextShot = a.since + random(.5f, 1.7f), a.kick = 1;
        const auto muzzle = placeOf(a, a.weapon == Weapon::Rifle ? figure::V{0, 62, 108} : figure::V{3, 45, 105});
        effects.muzzle(muzzle.x, muzzle.y, muzzle.z);
        shots.push_back({a.weapon == Weapon::Laser});
        if (a.defends && random(0, 1) < .22f) fell(actors[std::size_t(foe - actors.data())]);
    }
    void fly(Actor& a, float seconds) {
        a.speed.z -= 3.2f * seconds;
        a.at = a.at + a.speed * seconds;
        a.at.x = std::clamp(a.at.x, .04f, .64f), a.at.y = std::clamp(a.at.y, .23f, 1.20f);      // the walls and the glass
        a.at.z = std::min(a.at.z, .30f);
        if (a.at.z <= 0 && a.speed.z < 0) a.at.z = 0, a.start(Doing::Lies);
    }

    // ---- one stick of dynamite in the air at a time
    struct Bomb { figure::V at, speed; float left = 0; } bomb;
    void thrown(const Actor& a) {
        const Actor* const foe = enemy(a);
        if (!foe || bomb.left > 0) return;
        constexpr float Time = .7f;
        const auto from = placeOf(a, {18, 10, 120});
        const float short_ = .75f;                 // it falls short of them
        bomb = {from, {(foe->at.x - from.x) * short_ / Time, (foe->at.y - from.y) * short_ / Time, 1.0f}, Time};
    }
    void burn(float seconds) {
        bomb.speed.z -= 2.8f * seconds;
        bomb.at = bomb.at + bomb.speed * seconds;
        bomb.left -= seconds;
        if (bomb.left <= 0) blowUp(bomb.at.x, bomb.at.y, .05f);
    }

    static figure::V placeOf(const Actor& a, figure::V own) {
        const float c = std::cos(a.facing), s = std::sin(a.facing), k = PersonScale / model::UnitsPerMetre;
        return {a.at.x + (own.x * c - own.y * s) * k, a.at.y + (own.x * s + own.y * c) * k, a.at.z + own.z * k};
    }
};
}
