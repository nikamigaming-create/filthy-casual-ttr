// Shows the recorded game at whatever moment a film wants: FC_PINBALL_FILM=<seconds> <how far the plunger is drawn>
#pragma once
#include "../trial.hpp"
#include "take.hpp"

namespace pinball::funhouse {

class Film {
    std::unique_ptr<Take> take;
    double shown = 0;

public:
    float pull = 0;

    // Gives the game at the moment that is asked for, or nothing if there is no film.
    Take* moment() {
        const auto text = trial::asked("FC_PINBALL_FILM");
        if (!text) return take.reset(), nullptr;
        char* rest = nullptr;
        const double wanted = std::strtod(text->c_str(), &rest);
        pull = std::strtof(rest, nullptr);
        if (!take || wanted < shown) take = std::make_unique<Take>(1);
        shown = wanted;
        while (take->now < wanted) take->step();
        take->hush();
        return take.get();
    }
};
}
