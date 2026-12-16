#pragma once
#include "build_adapter.hpp"

namespace ttr_rt {
struct Layout {
    const char* version;
    unsigned sharedDlssQuery, wristUpdate, wristSites[2], tracingEnabled;
    unsigned compositeSource, compositeSlot, compositeUpload;
    unsigned eyePosition, eyeBasis, submittedEye;
    bool rasterProjector = false;
    unsigned compositeDraw = 0, compositeProfileInstruction = 0, compositeProfileName = 0;
    unsigned rtSceneWalkCall = 0, rtSceneWalkTarget = 0;
    unsigned neckNodeSlot = 0, neckOrigScale = 0, neckOrigValid = 0;
};

inline const Layout* layout(build_adapter::TtrBuild build) {
    constexpr static Layout v118{
        "1.1.8", 0x5cf6ad, 0xeb74, {0x48a5ec,0x48a606}, 0x1f1f58b,
        0xce5ee8, 0x12eadb0, 0x6a6cc8, 0x1f1f690, 0x1f1f69c, 0x12e9e80
    };
    constexpr static Layout v119{
        "1.1.9", 0x5d91e0, 0xecaa, {0x48fd98,0x48fdb2}, 0x1fae31b,
        0xd71338, 0x1377e58, 0x6b1f18, 0x1fae420, 0x1fae42c, 0x1376f20
    };
    constexpr static Layout v120{
        "1.2", 0x604770, 0xed4a, {0x4b4971,0x4b498b}, 0x200cc3b,
        0xdcaf88, 0x13d20a8, 0x6de504, 0x200cd40, 0x200cd4c, 0x13d1170, true,
        0x6dea6f, 0x6e063d, 0xdcc21c,
        0x74d365, 0x74d390,
        0x13d9f50, 0x13d9f84, 0x13d9f88
    };
    switch (build) {
    case build_adapter::TtrBuild::V118: return &v118;
    case build_adapter::TtrBuild::V119: return &v119;
    case build_adapter::TtrBuild::V120: return &v120;
    default: return nullptr;
    }
}
}
