// What moves on Night Haul alone: the little truck on the road behind the arch.
#pragma once
#include "../table_view.hpp"
#include "game.hpp"
#include "miniatures.hpp"

namespace pinball::night_haul {

constexpr float RoadLength = .535f;           // metres, from the Mojave to the Capital

class View : public TableView {
    static constexpr Dropping Pumps[] = {{int(Part::PumpF), "PumpF"}, {int(Part::PumpU), "PumpU"}, {int(Part::PumpE), "PumpE"}, {int(Part::PumpL), "PumpL"}};

public:
    View() : TableView(Layout, Miniatures, Pumps, int(Picture::Count) - 1) {}

    using TableView::show;
    void show(const Game& game, float pulled, float seconds) {
        TableView::show(game, pulled, seconds);
        const float shiver = game.hauling() ? .0005f * std::sin(clock * 55) : 0;
        moveMiniature("Truck", {game.road * RoadLength, 0, shiver});
    }
};
}
