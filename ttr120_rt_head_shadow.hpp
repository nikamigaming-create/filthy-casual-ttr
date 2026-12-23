#pragma once
#include "scene_adapter.hpp"
#include "ttr_rt_layout.hpp"
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <windows.h>

// Exact TTR 1.2 RT scene-walk adapter: temporarily restores the player's
// first-person-shrunk Bip01 Neck1 / Bip01 Head subtree world transforms and
// culled head/face/hair flags ONLY for the duration of TTR's synchronous
// [rt scene] walk (call site 0x74D365 -> 0x74D390), then restores every
// touched byte immediately before either VR eye renders.
namespace ttr120_rt_head_shadow {

using WalkFn = void(__cdecl*)(void*, void*);
using LogFn = void(*)(const char*, ...);

inline std::atomic<bool> enabled{true};
inline std::atomic<bool> active{false};
inline std::atomic<unsigned> restoredFrames{0};
inline std::atomic<unsigned> lastBonesRestored{0};
inline std::atomic<unsigned> lastNodesUnhidden{0};
inline std::atomic<bool> loggedFirst{false};

inline unsigned char* ttrBase = nullptr;
inline ttr_rt::Layout activeLayout{};
inline WalkFn originalWalk = nullptr;
inline LogFn logger = nullptr;

inline bool installed() { return active.load(std::memory_order_relaxed); }

struct SavedTransform {
    void* node = nullptr;
    scene::Transform original{};
};

struct SavedFlags {
    void* node = nullptr;
    unsigned original = 0;
};

struct ScopedHeadRestore {
    std::array<SavedTransform, 128> transforms{};
    unsigned transformCount = 0;
    std::array<SavedFlags, 32> flags{};
    unsigned flagCount = 0;
    bool applied = false;

    static scene::Transform join(const scene::Transform& p, const scene::Transform& l) {
        scene::Transform t{};
        t.p = p.p + scene::rotate(p, l.p) * p.scale;
        t.scale = p.scale * l.scale;
        for (int r = 0; r < 3; ++r)
            for (int c = 0; c < 3; ++c)
                for (int k = 0; k < 3; ++k)
                    t.r[r][c] += p.r[r][k] * l.r[k][c];
        return t;
    }

    static bool isNode(void* obj) {
        if (!obj) return false;
        auto vt = scene::field<void**>(obj, 0);
        if (!vt) return false;
        return reinterpret_cast<void*(__thiscall*)(void*)>(vt[3])(obj) != nullptr;
    }

    void saveAndSetWorld(void* node, const scene::Transform& pose) {
        if (!node || transformCount >= transforms.size()) return;
        transforms[transformCount++] = {node, scene::world(node)};
        scene::field<scene::Transform>(node, 0x68) = pose;
    }

    void restoreSubtree(void* node, const scene::Transform& pose, unsigned depth = 0) {
        if (!node || depth > 24 || transformCount >= transforms.size()) return;
        saveAndSetWorld(node, pose);
        if (!isNode(node)) return;
        const unsigned n = scene::field<unsigned short>(node, 0xA6);
        auto children = scene::field<void**>(node, 0xA0);
        if (!children || n > 128) return;
        for (unsigned i = 0; i < n; ++i) {
            void* child = children[i];
            if (!child) continue;
            scene::Transform l = scene::local(child);
            // If TTR also shrank a child local scale near zero, restore unit local scale.
            if (!std::isfinite(l.scale) || l.scale < 0.1f) l.scale = 1.0f;
            restoreSubtree(child, join(pose, l), depth + 1);
        }
    }

    void unhideIfCulled(void* node) {
        if (!node || flagCount >= flags.size()) return;
        unsigned& f = scene::field<unsigned>(node, 0x30);
        if ((f & 1u) != 0) {
            flags[flagCount++] = {node, f};
            f &= ~1u;
        }
    }

    void unhideHeadAttachments(void* node, bool hasHatHair, unsigned depth = 0) {
        if (!node || depth > 12 || flagCount >= flags.size()) return;
        const char* name = scene::name(node);
        if (name && name[0]) {
            const bool isFace = !strcmp(name, "FaceGenFace") || !strcmp(name, "BSFaceGenNiNodeBiped");
            const bool isHair = !hasHatHair && !strcmp(name, "FaceGenHairNoHat");
            if (isFace || isHair) unhideIfCulled(node);
        }
        if (!isNode(node)) return;
        const unsigned n = scene::field<unsigned short>(node, 0xA6);
        auto children = scene::field<void**>(node, 0xA0);
        if (!children || n > 128) return;
        for (unsigned i = 0; i < n; ++i) {
            if (children[i]) unhideHeadAttachments(children[i], hasHatHair, depth + 1);
        }
    }

    ScopedHeadRestore() {
        if (!enabled.load(std::memory_order_relaxed) || !ttrBase) return;
        void* player = *reinterpret_cast<void**>(0x11DEA3C);
        void* root = scene::root(player);
        if (!root) return;

        void* neck = scene::find(root, "Bip01 Neck1");
        void* head = scene::find(root, "Bip01 Head");
        if (!neck || !head || scene::parent(head) != neck || !scene::parent(neck)) return;

        const auto nwOrig = scene::world(neck);
        const auto hwOrig = scene::world(head);
        // Only act when TTR has shrunk the head/neck for first-person VR.
        if (nwOrig.scale >= 0.5f && hwOrig.scale >= 0.5f) return;

        const float parentScale = scene::world(scene::parent(neck)).scale;
        if (!std::isfinite(parentScale) || parentScale < 0.1f || parentScale > 10.0f) return;

        float origNeckLocalScale = 1.0f;
        if (activeLayout.neckNodeSlot && activeLayout.neckOrigScale && activeLayout.neckOrigValid) {
            void* savedNeck = *reinterpret_cast<void**>(ttrBase + activeLayout.neckNodeSlot);
            const bool valid = ttrBase[activeLayout.neckOrigValid] != 0;
            if (savedNeck == neck && valid) {
                const float s = *reinterpret_cast<const float*>(ttrBase + activeLayout.neckOrigScale);
                if (std::isfinite(s) && s >= 0.1f && s <= 10.0f) origNeckLocalScale = s;
            }
        }

        scene::Transform nw = nwOrig;
        nw.scale = parentScale * origNeckLocalScale;
        if (!std::isfinite(nw.scale) || nw.scale < 0.1f || nw.scale > 10.0f) return;

        scene::Transform hw = hwOrig;
        hw.scale = nw.scale; // Head local scale is 1.0 in standard skeleton.

        saveAndSetWorld(neck, nw);
        restoreSubtree(head, hw);

        void* hatHair = scene::find(root, "FaceGenHairHat");
        const bool hasHatHair = hatHair && ((scene::field<unsigned>(hatHair, 0x30) & 1u) == 0);
        unhideHeadAttachments(root, hasHatHair);

        applied = true;
        restoredFrames.fetch_add(1, std::memory_order_relaxed);
        lastBonesRestored.store(transformCount, std::memory_order_relaxed);
        lastNodesUnhidden.store(flagCount, std::memory_order_relaxed);

        if (!loggedFirst.exchange(true) && logger) {
            logger("TTR %s RT head shadow active: neckScale %.4f->%.3f headScale %.4f->%.3f bones=%u unhidden=%u",
                   activeLayout.version, nwOrig.scale, nw.scale, hwOrig.scale, hw.scale,
                   transformCount, flagCount);
        }
    }

    ~ScopedHeadRestore() {
        if (!applied) return;
        for (unsigned i = flagCount; i > 0; --i) {
            scene::field<unsigned>(flags[i - 1].node, 0x30) = flags[i - 1].original;
        }
        for (unsigned i = transformCount; i > 0; --i) {
            scene::field<scene::Transform>(transforms[i - 1].node, 0x68) = transforms[i - 1].original;
        }
    }
};

inline void __cdecl walkHook(void* node, void* ctx) {
    ScopedHeadRestore guard;
    originalWalk(node, ctx);
}

inline bool install(HMODULE ttr, const ttr_rt::Layout& layout, LogFn logFn) {
    if (active.load()) return true;
    if (!ttr || !layout.rtSceneWalkCall || !layout.rtSceneWalkTarget) return false;
    auto* base = reinterpret_cast<unsigned char*>(ttr);
    unsigned char* callSite = base + layout.rtSceneWalkCall;
    int delta{};
    memcpy(&delta,callSite+1,4);
    constexpr unsigned char cleanup[]{0x83,0xc4,0x08};
    // Both field builds push the two scene arguments and clean up eight
    // bytes. The linker shortened the 1.3 forward call to a 0x16 delta.
    if (callSite[0]!=0xe8 || callSite[-1]!=0x50 ||
        callSite+5+delta!=base+layout.rtSceneWalkTarget ||
        memcmp(callSite+5,cleanup,sizeof cleanup))return false;

    ttrBase = base;
    activeLayout = layout;
    originalWalk = reinterpret_cast<WalkFn>(base + layout.rtSceneWalkTarget);
    logger = logFn;

    DWORD oldProtect = 0;
    if (!VirtualProtect(callSite, 5, PAGE_EXECUTE_READWRITE, &oldProtect)) return false;
    const auto rel = static_cast<std::int32_t>(
        reinterpret_cast<std::intptr_t>(&walkHook) - reinterpret_cast<std::intptr_t>(callSite + 5));
    memcpy(callSite + 1, &rel, 4);
    DWORD dummy = 0;
    VirtualProtect(callSite, 5, oldProtect, &dummy);
    FlushInstructionCache(GetCurrentProcess(), callSite, 5);

    active.store(true);
    return true;
}

} // namespace ttr120_rt_head_shadow
