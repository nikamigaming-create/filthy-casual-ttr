// Fire, smoke and flashes over the table: small pictures that rise, grow and fade out one after another.
#pragma once
#include "model_data.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>

namespace pinball {

struct Puff {
    enum Kind { Fire, Smoke, Flash, KindCount } kind = Fire;
    float x = 0, y = 0, z = 0;                 // metres on the table
    float speedX = 0, speedY = 0, speedZ = 0;
    float width = .02f, growth = 0;            // metres, metres a second
    float age = 0, life = 1;                   // seconds; a puff with a negative age is still to come
    float slowing = 1.5f;

    bool seen() const { return age >= 0 && age < life; }
    float widthNow() const {
        const float left = 1 - age / life;
        return width * std::min(1.f, left * 3) * std::min(1.f, .35f + age * 12);
    }
};

class Effects {
    std::vector<Puff> puffs;
    std::uint32_t chance = 2463534242u;
    static constexpr int most[Puff::KindCount] = {model::FireCount, model::SmokeCount, model::FlashCount};

    float random(float low, float high) {
        chance ^= chance << 13, chance ^= chance >> 17, chance ^= chance << 5;
        return low + (high - low) * float(chance >> 8) / float(1 << 24);
    }
    void add(const Puff& puff) {
        const auto same = [&](const Puff& other) { return other.kind == puff.kind; };
        if (std::count_if(puffs.begin(), puffs.end(), same) >= most[puff.kind]) puffs.erase(std::find_if(puffs.begin(), puffs.end(), same));
        puffs.push_back(puff);
    }

public:
    float blast = 0;                           // light of an explosion on the whole table, 1 to 0
    float quake = 0;                           // how much the cabinet shakes, 1 to 0

    const std::vector<Puff>& all() const { return puffs; }

    void muzzle(float x, float y, float z) {
        Puff flash{Puff::Flash, x, y, z};
        flash.width = random(.022f, .032f), flash.life = .07f;
        add(flash);
    }
    // One breath of an engine.
    void exhaust(float x, float y, float z) {
        Puff smoke{Puff::Smoke, x, y, z};
        smoke.speedX = random(-.03f, 0), smoke.speedZ = random(.03f, .05f), smoke.width = .010f, smoke.growth = .022f, smoke.life = random(.8f, 1.2f);
        add(smoke);
    }
    // Steam that shoots up out of something hot.
    void steam(float x, float y, float z) {
        Puff cloud{Puff::Smoke, x, y, z};
        cloud.speedX = random(-.06f, .06f), cloud.speedZ = random(.10f, .18f), cloud.width = .024f, cloud.growth = .085f, cloud.life = random(.5f, .8f);
        add(cloud);
    }
    // A stick of dynamite, a rocket, a barrel.
    void burst(float x, float y, float z, float wide = .06f) {
        Puff flash{Puff::Flash, x, y, z + wide * .3f};
        flash.width = wide * 1.5f, flash.life = .09f;
        add(flash);
        for (int k = 0; k < 3; ++k) {
            Puff fire{Puff::Fire, x + random(-.2f, .2f) * wide, y + random(-.2f, .2f) * wide, z + wide * .25f};
            fire.speedX = random(-.1f, .1f), fire.speedY = random(-.1f, .1f), fire.speedZ = random(.05f, .16f);
            fire.width = wide * random(.7f, 1.1f), fire.growth = wide, fire.life = random(.35f, .55f);
            add(fire);
        }
        Puff smoke{Puff::Smoke, x, y, z + wide * .4f};
        smoke.speedZ = .10f, smoke.width = wide * .9f, smoke.growth = wide * .8f, smoke.age = -.25f, smoke.life = 1.4f;
        add(smoke);
        blast = std::max(blast, .35f);
    }
    // The light of ARCHIMEDES from above.
    void beam(float x, float y) {
        for (int k = 0; k < 7; ++k) {
            Puff light{Puff::Flash, x, y, .03f + .055f * float(k)};
            light.width = .075f - .004f * float(k), light.life = .55f;
            add(light);
        }
        burst(x, y, 0, .08f);
        blast = 1;
    }
    // A mushroom cloud. ``high`` in metres.
    void nuke(float x, float y, float high) {
        const float wide = high * .42f, rise = high * .55f;
        Puff flash{Puff::Flash, x, y, wide * .4f};
        flash.width = high * 1.3f, flash.life = .22f;
        add(flash);
        for (int k = 0; k < 5; ++k) {              // the stem
            Puff stem{k < 3 ? Puff::Fire : Puff::Smoke, x + random(-.08f, .08f) * wide, y, high * .06f * float(k)};
            stem.speedZ = rise * (.18f + .13f * float(k)), stem.slowing = .55f;
            stem.width = wide * .50f, stem.growth = wide * .06f, stem.age = -.10f - .10f * float(k), stem.life = 2.6f + .2f * float(k);
            add(stem);
        }
        for (int k = 0; k < 9; ++k) {              // the cap, that rolls outwards as it rises
            const float turn = 6.2832f * float(k) / 8;
            Puff cap{k % 2 ? Puff::Fire : Puff::Smoke, x, y, high * .12f};
            const float out = k == 8 ? 0 : wide * .55f;
            cap.speedX = std::cos(turn) * out, cap.speedY = std::sin(turn) * out * .5f, cap.speedZ = rise * (k == 8 ? 1.12f : 1.f), cap.slowing = .60f;
            cap.width = wide * .72f, cap.growth = wide * .16f, cap.age = -.06f, cap.life = k % 2 ? 1.9f : 3.4f;
            add(cap);
        }
        for (int k = 0; k < 6; ++k) {              // dust along the ground
            const float turn = 6.2832f * float(k) / 6;
            Puff dust{Puff::Smoke, x, y, wide * .10f};
            dust.speedX = std::cos(turn) * wide * 1.2f, dust.speedY = std::sin(turn) * wide * 1.2f, dust.slowing = 1.4f;
            dust.width = wide * .35f, dust.growth = wide * .1f, dust.life = 1.6f;
            add(dust);
        }
        blast = 1, quake = std::min(1.f, .35f + high);
    }

    void tick(float seconds) {
        for (auto& puff : puffs) {
            puff.age += seconds;
            if (puff.age < 0) continue;
            puff.x += puff.speedX * seconds, puff.y += puff.speedY * seconds, puff.z += puff.speedZ * seconds;
            const float left = std::exp(-puff.slowing * seconds);
            puff.speedX *= left, puff.speedY *= left, puff.speedZ *= left;
            puff.width += puff.growth * seconds;
        }
        puffs.erase(std::remove_if(puffs.begin(), puffs.end(), [](const Puff& puff) { return puff.age >= puff.life; }), puffs.end());
        blast = std::max(0.f, blast - 1.6f * seconds);
        quake = std::max(0.f, quake - .55f * seconds);
    }
};
}
