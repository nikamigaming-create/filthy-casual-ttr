#pragma once
#include "ttr_rt_layout.hpp"

namespace ttr118_dlss {
inline bool useNativeCopy(HMODULE module, const ttr_rt::Layout& layout) {
    auto* site = reinterpret_cast<unsigned char*>(module) + layout.sharedDlssQuery;
    // This capability query returns AL. A false result selects TTR's other
    // DLSS output copy while keeping the game's upscaling and RT selections.
    constexpr unsigned char expected[]{0x8b,0x07,0x8b,0x40,0x60,0xff,0xd0};
    constexpr unsigned char useCopy[]{0x31,0xc0};
    if (memcmp(site,expected,sizeof expected)) return false;
    site += sizeof expected - sizeof useCopy;
    DWORD old{}, ignored{};
    if (!VirtualProtect(site,sizeof useCopy,PAGE_EXECUTE_READWRITE,&old)) return false;
    memcpy(site,useCopy,sizeof useCopy);
    FlushInstructionCache(GetCurrentProcess(),site,sizeof useCopy);
    VirtualProtect(site,sizeof useCopy,old,&ignored);
    return true;
}
}
