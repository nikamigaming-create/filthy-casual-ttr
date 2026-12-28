// Night Haul as one machine: the game, and the smoke and fireworks over its road.
#pragma once
#include "../machine.hpp"
#include "talk.hpp"
#include "view.hpp"

namespace pinball::night_haul {

class Machine final : public pinball::Machine {
    Game rules;
    View model;
    Talk voice;
    Effects effects;
    double smokeAt = 0;
    int delivered = 0;

    static constexpr scene::Vec West{.075f, 1.468f, .033f};      // where the road begins, see layout.py
    static constexpr float Chimney = .030f, TruckHalf = .018f;   // its height on the truck, and how far behind the truck's middle

    float truckAt() const { return West.x + rules.road * RoadLength; }

    void smoke(double now) {
        if (!rules.hauling() || now < smokeAt) return;
        smokeAt = now + .16;
        effects.exhaust(truckAt() - TruckHalf, West.y, West.z + Chimney);
    }
    void celebrate(Speaker& speaker, Form* here) {
        int all = rules.feats.coastToCoast;
        for (const int times : rules.feats.delivered) all += times;
        if (all == delivered) return;
        delivered = all;
        effects.burst(truckAt(), West.y, .11f, .07f);
        speaker.boom(here);
    }

public:
    Game& game() override { return rules; }
    TableView& view() override { return model; }
    Talk& talk() override { return voice; }
    std::vector<std::string> missing() const override { return model.missing; }

    bool show(Speaker& speaker, Form* here, scene::Vec eye, float pulled, float passed, double now) override {
        smoke(now), celebrate(speaker, here);
        effects.tick(passed);
        model.TableView::show(effects, eye);
        model.show(rules, pulled, passed);
        return false;
    }
};
}
