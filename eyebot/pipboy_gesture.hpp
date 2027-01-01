#pragma once
#include <atomic>
#include <cstdint>

namespace eyebot {
// The XR samples and the game's grip callback can run in different parts
// of a frame. Track press edges, never the duration of a held grip.
struct PipboyGesture {
    std::atomic<uint64_t> triggerStart{}, gripStart{};
    void reset() { triggerStart=0; gripStart=0; }
    void trigger(bool active,float pressure,uint64_t now) {
        if (!active || !(pressure>.20f)) triggerStart=0;
        else if (pressure>.55f && !triggerStart.load()) triggerStart=now;
    }
    static bool recent(uint64_t start,uint64_t now) {
        return start && now>=start && now-start<=100;
    }
    bool newTrigger(uint64_t now) const { return recent(triggerStart.load(),now); }
    bool blockPointer(bool gripping,bool categoryTab,uint64_t now) const {
        return gripping && (!categoryTab || recent(gripStart.load(),now));
    }
};
}
