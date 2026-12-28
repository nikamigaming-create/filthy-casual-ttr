// What a test may ask of a machine, through the game's surroundings (environment variables). A player never sets them.
//   FC_PINBALL_SELF=1              the table plays by itself, from the moment this is set until the player leaves
//   FC_PINBALL_KEYS=<number>       these buttons are down, one bit each, in the order of Button
//   FC_PINBALL_HEARD=<file>        writes down every sound with its time, for the sound of a film
#pragma once
#include "self_player.hpp"
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <optional>
#include <string>

namespace pinball::trial {

inline std::optional<std::string> asked(const char* name) {
    char text[260];
    const DWORD length = GetEnvironmentVariableA(name, text, sizeof text);
    if (!length || length >= sizeof text) return {};
    return text;
}

inline std::unique_ptr<Player> self() { return asked("FC_PINBALL_SELF") ? std::make_unique<Player>(1, .9f) : nullptr; }
inline std::optional<int> keys() {
    const auto text = asked("FC_PINBALL_KEYS");
    return text ? std::optional(std::atoi(text->c_str())) : std::nullopt;
}

// ``what`` counts the machine's own sounds first and then the voices, in the order of forms.hpp.
inline void heard(const char* kind, int what) {
    const auto file = asked("FC_PINBALL_HEARD");
    if (!file) return;
    LARGE_INTEGER now, second;
    QueryPerformanceCounter(&now), QueryPerformanceFrequency(&second);
    std::FILE* list = nullptr;
    if (!fopen_s(&list, file->c_str(), "a")) {
        std::fprintf(list, "%.4f %s %d\n", double(now.QuadPart) / double(second.QuadPart), kind, what);
        std::fclose(list);
    }
}
}
