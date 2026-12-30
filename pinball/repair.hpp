// Only the three original placements in the Long Haul's arcade need parts.
// A second cabinet of the same kind (including the saloon's) is ready to play.
#pragma once
#include "forms.hpp"
#include <array>
#include <cstddef>

namespace pinball::repair {

struct Recipe {
    unsigned placement, base;
    std::array<unsigned, 3> parts;           // one of each from FalloutNV.esm
};

inline constexpr Recipe recipes[] = {
    {0x810, forms::Funhouse,    {0x022102, 0x022109, 0x13B2B1}},
    {0x811, forms::NightHaul,   {0x022112, 0x0220FF, 0x13B2B2}},
    {0x812, forms::ScrapBoxers, {0x09A808, 0x022113, 0x034062}},
};

inline const Recipe* forMachine(unsigned reference, unsigned base, int arcadeIndex) {
    // Index 0 is the game itself. A missing mod must never match a temporary reference.
    if (arcadeIndex <= 0 || arcadeIndex >= 255 || reference >> 24 != unsigned(arcadeIndex)) return nullptr;
    for (const auto& recipe : recipes)
        if ((reference & 0xFFFFFF) == recipe.placement && base == recipe.base) return &recipe;
    return nullptr;
}

enum class Result { Repaired, AlreadyWorking, Missing, Failed, RefundFailed };
struct Attempt {
    Result result;
    unsigned missing = 0;
};

// One activation, on the game's thread. Read everything before taking anything.
// A failed remove or save mark must not cost the player a partial set of parts.
template<class Inventory> Attempt install(const Recipe& recipe, Inventory& inventory) {
    const int working = inventory.repaired();
    if (working == 1) return {Result::AlreadyWorking};
    if (working != 0) return {Result::Failed};

    const auto& parts = recipe.parts;
    std::array<int, 3> original{};
    unsigned missing = 0;
    for (std::size_t k = 0; k < parts.size(); ++k) {
        original[k] = inventory.count(parts[k]);
        if (original[k] < 0) return {Result::Failed};
        if (original[k] == 0) missing |= 1u << k;
    }
    if (missing) return {Result::Missing, missing};

    std::size_t taken = 0;
    for (; taken < parts.size(); ++taken) {
        inventory.take(parts[taken]);
        if (inventory.count(parts[taken]) != original[taken] - 1) break;
    }
    if (taken == parts.size() && inventory.markRepaired()) return {Result::Repaired};

    // A call can fail even though the game changed the inventory. Check the
    // failing part too, and never give an item back that was never taken.
    bool restored = true;
    for (std::size_t k = 0; k < parts.size() && k <= taken; ++k) {
        if (inventory.count(parts[k]) == original[k] - 1) inventory.putBack(parts[k]);
        if (inventory.count(parts[k]) != original[k]) restored = false;
    }
    return {restored ? Result::Failed : Result::RefundFailed};
}

}
