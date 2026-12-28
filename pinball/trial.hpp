// What a test may ask of the table, through the game's surroundings (environment variables). A player never sets them.
//   FC_PINBALL_SELF=1              the table plays by itself
//   FC_PINBALL_KEYS=<number>       these buttons are down, one bit each, in the order of Button
//   FC_PINBALL_FILM=<seconds> <pull>  shows this moment of the recorded game, with the plunger drawn that far
#pragma once
#include "take.hpp"
#include <cstdlib>
#include <memory>
#include <optional>
#include <string>

namespace pinball::trial {

inline std::optional<std::string> asked(const char* name) {
    char text[64];
    const DWORD length = GetEnvironmentVariableA(name, text, sizeof text);
    if (!length || length >= sizeof text) return {};
    return text;
}

inline std::unique_ptr<Player> self() { return asked("FC_PINBALL_SELF") ? std::make_unique<Player>(1, .9f) : nullptr; }
inline std::optional<int> keys() {
    const auto text = asked("FC_PINBALL_KEYS");
    return text ? std::optional(std::atoi(text->c_str())) : std::nullopt;
}

// Stops the recorded game wherever the film wants it.
class Film {
    std::unique_ptr<Take> take;

public:
    float pull = 0;

    // Gives the game at the moment that is asked for, or nothing if there is no film.
    Take* moment() {
        const auto text = asked("FC_PINBALL_FILM");
        if (!text) return take.reset(), nullptr;
        char* rest = nullptr;
        const double wanted = std::strtod(text->c_str(), &rest);
        pull = std::strtof(rest, nullptr);
        if (!take || take->now > wanted) take = std::make_unique<Take>(1);
        while (take->now < wanted) take->step();
        take->hush();
        return take.get();
    }
};

}
