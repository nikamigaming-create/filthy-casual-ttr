// Scrap Boxers as one machine: the fight, its levers, and the sparks and steam over the ring.
#pragma once
#include "../machine.hpp"
#include "hands.hpp"
#include "self_player.hpp"
#include "talk.hpp"
#include "view.hpp"

namespace pinball::scrap_boxers {

class Machine final : public pinball::Machine {
    Game rules;
    View model;
    Talk voice;
    Effects effects;
    Hands hands;
    std::unique_ptr<SelfPlayer> selfPlayer;
    Levers levers{};
    double steamAt = 0;

    void play(const Controls& controls, float passed) { rules.tick(controls, passed); }
    static Levers leversOf(const Orders& orders) {
        Levers out{};
        for (std::size_t side = 0; side < 2; ++side) out[side] = orders.strike[side] ? 1.f : orders.guard[side] ? -1.f : 0.f;
        return out;
    }

    // Sparks fly where a blow meets something.
    void spark() {
        for (const Event& event : rules.events) {
            if (event.what == Event::What::Raging || event.what == Event::What::Spent) continue;
            const float to = event.byKid == (event.what == Event::What::Stopped || event.what == Event::What::Parried) ? -.3f : .7f;
            const float at = std::sin(Axis) * Apart * to;
            for (int k = 0; k < (event.what == Event::What::Hit || event.what == Event::What::Stopped ? 1 : 3); ++k) effects.muzzle(at + .012f * float(k), at - .010f * float(k), Size * (.225f + .014f * float(k)));
            if (event.what == Event::What::HeadOff) effects.quake = .30f, effects.burst(at, at, Size * .20f, .05f);
        }
    }
    // The nearer a rival is to the end of its patience, the more it steams.
    void steam(double now) {
        const auto& rival = rules.rival;
        const bool here = rules.phase == Arcade::Phase::Playing && rules.stage == Game::Stage::Fighting;
        if (!here || rival.temper < .5f || now < steamAt) return;
        steamAt = now + (rival.mood == Rival::Mood::Calm ? .55 - .4 * rival.temper : .07);
        const auto from = View::crown(rules);
        effects.steam(from.x, from.y, from.z);
    }

public:
    Game& game() override { return rules; }
    View& view() override { return model; }
    Talk& talk() override { return voice; }

    void sit(bool) override { hands = {}, selfPlayer.reset(); }
    Stance stance() const override { return {43, 31, 53}; }
    const char* hint(bool worn) const override {
        return worn ? "Take a lever in each hand. Push one away to hit, pull it back to guard. A starts, B leaves."
                    : "A and D hit. Hold Space or S to guard. A slow fist hits hardest. E leaves.";
    }
    bool within(scene::Vec eye) const override { return eye.y > -2.1f && eye.y < 1.6f && std::abs(eye.x) < 1.5f; }

    void idle(float passed) override {
        levers = {};
        play({}, passed);
    }
    void flat(const Buttons& buttons, float passed, double) override {
        Controls controls;
        controls.start = buttons.fresh(Start);
        controls.levers.strike = {buttons.down(FlipLeft), buttons.down(FlipRight)};
        controls.levers.guard = {buttons.down(Plunge), buttons.down(Plunge)};
        levers = leversOf(controls.levers);
        play(controls, passed);
    }
    void worn(const Palms& palms, float passed) override {
        const auto controls = hands.read(palms);
        levers = hands.levers;
        play(controls, passed);
    }
    void byItself(float passed, double now) override {
        if (!selfPlayer) selfPlayer = std::make_unique<SelfPlayer>(1, .9f);
        const auto controls = selfPlayer->play(rules, now);
        levers = leversOf(controls.levers);
        play(controls, passed);
    }

    bool show(Speaker&, Form*, scene::Vec eye, float passed, double now) override {
        voice.follow(rules, now);
        spark(), steam(now);
        rules.events.clear();
        effects.tick(passed);
        model.ModelView::show(effects, eye);
        model.show(rules, levers, passed);
        return false;
    }
};
}
