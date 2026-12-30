#pragma once
// Optional private simulator build. Leave both real headsets and ordinary
// games alone. Only the already-loaded, verified pair can activate it.
#include "../build_adapter.hpp"

namespace license_studio {
inline bool requested() {
    for (const auto flag : {"FC_PRIVATE_WIRE", "FC_PRIVATE_RENDERER", "FC_STUDIO_PORTRAIT"}) {
        char value[4]{};
        if (GetEnvironmentVariableA(flag, value, DWORD(sizeof(value))) != 1 || value[0] != '1') return false;
    }
    return true;
}

inline bool matching(HMODULE simulator) {
    constexpr unsigned char supported[32] = {
        0xcf, 0xc4, 0x83, 0x99, 0xd8, 0xb2, 0x7d, 0x3f, 0x75, 0xd9, 0xe2, 0xa7, 0xa7, 0x98, 0x14, 0x07,
        0x48, 0xef, 0xcc, 0xbe, 0x9e, 0x28, 0xa1, 0x0f, 0x79, 0xb6, 0xa1, 0xe6, 0x36, 0x7c, 0xe2, 0xd5
    };
    unsigned char current[32]{};
    return build_adapter::moduleDigest(simulator, current) &&
           std::memcmp(current, supported, sizeof(current)) == 0 &&
           build_adapter::identifyTTWVR(GetModuleHandleW(L"TTWVR.dll")) == build_adapter::TtrBuild::V131;
}
}
