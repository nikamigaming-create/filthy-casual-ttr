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
    // 1.3 uses a native SM3 composite, s3 for scene data, and two draw
    // paths (screen quad and projected mesh) sharing a single upload.
    unsigned meshDraw = 0, sourceLength = 2906, depthSampler = 3;
    // 1.3.1 keeps the ps_2_0 fallback in EBP instead of reloading ESI.
    bool fallbackProfileInEbp = false;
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
    constexpr static Layout v130{
        "1.3h2", 0x3fe4c7, 0x3a0f80, {0x312b7c,0x312b96}, 0x210f0f8,
        0xaac740, 0x130ea68, 0x4d8b6e, 0x210f238, 0x210f244, 0x130ddc8, true,
        0x4d91ec, 0x4da840, 0x847744, 0x517de5, 0x517e00,
        0x1314960, 0x1314994, 0x1314998, 0x4d91b2, 4305, 4
    };
    constexpr static Layout v130h4{
        "1.3h4", 0x400437, 0x3a2ec0, {0x314a8c,0x314aa6}, 0x2114bb8,
        0xab2740, 0x1314a70, 0x4daa9e, 0x2114cf8, 0x2114d04, 0x1313dd0, true,
        0x4db11c, 0x4dc770, 0x84d744, 0x519ce5, 0x519d00,
        0x131a420, 0x131a454, 0x131a458, 0x4db0e2, 4305, 4
    };
    constexpr static Layout v131{
        "1.3.1", 0x40386c, 0x3a5420, {0x316e4c,0x316e66}, 0x24061c0,
        0xb22878, 0x15deac0, 0x4eeb9e, 0x2406300, 0x240630c, 0x15dde20, true,
        0x4ef21c, 0x4f13c0, 0x877a6c, 0x52f015, 0x52f030,
        0x15e4760, 0x15e4794, 0x15e4798, 0x4ef1e2, 4305, 4, true
    };
    switch (build) {
    case build_adapter::TtrBuild::V130: return &v130;
    case build_adapter::TtrBuild::V130h4: return &v130h4;
    case build_adapter::TtrBuild::V131: return &v131;
    case build_adapter::TtrBuild::V118: return &v118;
    case build_adapter::TtrBuild::V119: return &v119;
    case build_adapter::TtrBuild::V120: return &v120;
    default: return nullptr;
    }
}
}
