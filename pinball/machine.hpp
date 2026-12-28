// One machine as New Vegas sees it: its rules, its model, its voice, and whatever else goes on under its glass.
#pragma once
#include "speaker.hpp"
#include "table_view.hpp"

namespace pinball {

class Machine {
public:
    virtual ~Machine() = default;
    virtual Game& game() = 0;
    virtual TableView& view() = 0;
    virtual Talk& talk() = 0;

    virtual void arrive() {}                       // reads what it needs from the game's files, as soon as its model is there
    virtual void leave() { view().leave(); }
    virtual void light() { view().light(); }       // gives everything under the glass its light
    virtual std::vector<std::string> missing() const = 0;      // models that this game does not have

    // Moves everything on by a frame and shows it. ``eye``: where the player looks from, in metres on the table.
    // Says whether something new hangs there that the lamps have not met yet.
    virtual bool show(Speaker& speaker, Form* here, scene::Vec eye, float pulled, float passed, double now) = 0;
};
}
