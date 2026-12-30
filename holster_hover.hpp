#pragma once
#include <cstdint>

// One lookup per approach, including empty slots and missing models.
// Releasing the visual must not re-arm a stationary hand.
struct HolsterHover {
    int slot = -1;
    std::uint64_t start = 0;
    bool enter(int next, std::uint64_t now) {
        if (next == slot) return false;
        slot = next;
        start = now;
        return true;
    }
    bool expired(std::uint64_t now) const { return now - start >= 1800; }
};
