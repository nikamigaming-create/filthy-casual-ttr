// What moves on Astr0's Funhouse alone: the vault's door, Dinky, REPCON's rocket and the mirrors of HELIOS One.
#pragma once
#include "../table_view.hpp"
#include "game.hpp"
#include "miniatures.hpp"

namespace pinball::funhouse {

class View : public TableView {
    static constexpr Dropping Guards[] = {{int(Part::Securitron1), "Securitron1"}, {int(Part::Securitron2), "Securitron2"}, {int(Part::Securitron3), "Securitron3"}};

    void showDoor(const Game& game) {
        const float open = game.doorOpen, turn = -4.2f * open, sink = -.140f * std::max(0.f, open - .25f) / .75f;
        native::move(node("VaultDisc"), rolled({.3575f, 1.004f, .064f + sink}, turn));
        const Mover* const gear = mover("VaultDoor");
        if (!gear) return;
        // The gear turns around its own middle: what lies between its zero and that middle turns with it.
        const Transform& home = gear->home;
        const scene::Vec middle = scene::Vec{.3575f, 1.006f, .064f} * Units;
        Transform to = rolled({}, turn, home.scale);
        to.p = middle + scene::rotate(to, home.p - middle) + scene::Vec{0, 0, sink * Units};
        native::move(gear->node, to);
    }

    void showRocket(const Game& game) {
        const float t = game.rocketAt;
        const float up = t < .6f ? 0 : .55f * (t - .6f) * (t - .6f);
        const bool back = t > 5.5f;
        const float shiver = t > 0 && t < 2 ? .0008f * std::sin(clock * 90) : 0;
        if (back) moveMiniature("Rocket", {}, 0, 0, std::min(1.f, (t - 5.5f) / 1.2f));
        else moveMiniature("Rocket", {shiver, 0, up}, 0, 0, up > 2.2f ? .001f : 1);
    }

    void showMiniatures(const Game& game) {
        const float chewing = game.dinkyBites;
        moveMiniature("Dinky", {0, chewing > 0 ? -.012f : 0, 0}, chewing > 0 ? .22f + .12f * std::sin(clock * 16) : 0, 0);
        showRocket(game);
        for (int k = 0; k < 5; ++k) moveMiniature(("Mirror" + std::to_string(k + 1)).c_str(), {}, 0, .35f * std::sin(clock * .7f + float(k)));
    }

public:
    View() : TableView(Layout, Miniatures, Guards, int(Picture::Count) - 1) {}

    using TableView::show;
    void show(const Game& game, float pulled, float seconds) {
        TableView::show(game, pulled, seconds);
        showDoor(game);
        showMiniatures(game);
    }
};
}
