#pragma once
#include <cstdint>

namespace fc_field_comfort {
struct State {
    uint32_t size = sizeof(State);
    uint32_t version = 1;
    uint8_t hasHeight = 0;
    uint8_t hasGrip = 0;
    uint8_t hasWalking = 0;
    uint8_t hasBottles = 0;
    uint8_t heightEnabled = 0;
    uint8_t gripEnabled = 0;
    uint8_t walkingEnabled = 0;
    uint8_t reserved = 0;
    float heightCm = 20.f;
    float gripPress = 0.55f;
    float gripRelease = 0.25f;
    float walkDeadzone = 0.15f;
    float walkRunStart = 0.60f;
    float walkSpeed = 0.55f;
};

using ReadFn = bool(__cdecl*)(State*, uint32_t);
using WriteFn = bool(__cdecl*)(const State*, uint32_t);
} // namespace fc_field_comfort
