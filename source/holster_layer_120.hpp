#pragma once
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <shlobj.h>
#pragma comment(lib, "shell32.lib")
#include <string>
#include <vector>
#include "native-holster-layout.hpp"
#include "holster_hover.hpp"
#include "workshop-native-adapter.hpp"

// Independent TTR 1.2 holster add-on layer: named layouts (Infinity, Diamond,
// Arc), saved holster profiles (slot positions, enabled flags, equipment
// favorites), and brief rotating hover previews at Kupo's native holster slots.
// Never replaces Kupo's 8 virtual holsters or their grab/draw handling.
namespace holster_layer_120 {
using Layout = workshop_native_holsters::Layout;
struct Profile {
    Layout layout{};
    u32 favorite[8]{};
    u32 saved = 0;
    u32 options = 1; // bit 0: hover previews enabled
};
struct File {
    u32 magic = 0x314C4346;
    u32 selected = 0;
    Profile profile[3]{};
};

inline File store{};
inline bool initialized = false;
inline bool previewsEnabled = true;
inline std::wstring storePath;
inline Script *getFavorite = nullptr, *setFavorite = nullptr, *clearFavorites = nullptr;
inline Script *getCount = nullptr, *getModelPath = nullptr;

inline void* miniature = nullptr;
inline void* orb = nullptr;
inline u32 miniatureModel = 0;
inline HolsterHover hover{};
inline float modelExtent = 1.f;
inline scene::Vec modelCenter{};

inline const char* layoutName(unsigned index) {
    static constexpr const char* presets[3] = {"1 Infinity", "2 Diamond", "3 Arc"};
    static constexpr const char* saved[3] = {"1 Saved", "2 Saved", "3 Saved"};
    index %= 3;
    return store.profile[index].saved ? saved[index] : presets[index];
}

inline void prepareVisual(void* node) {
    if (!node) return;
    auto& collision = scene::field<void*>(node, 0x1C);
    auto original = collision;
    collision = nullptr;
    scene::release(original);
    const auto vtable = scene::field<void**>(node, 0);
    if (!reinterpret_cast<void*(__thiscall*)(void*)>(vtable[3])(node)) return;
    auto children = scene::field<void**>(node, 0xA0);
    const auto count = scene::field<unsigned short>(node, 0xA6);
    if (!children || count > 4096) return;
    for (unsigned i = 0; i < count; ++i) if (children[i]) prepareVisual(children[i]);
}

inline void releaseVisual() {
    for (auto node : {miniature, orb}) if (node) {
        if (auto p = scene::parent(node))
            reinterpret_cast<void(__thiscall*)(void*, void*)>(scene::field<void**>(p, 0)[0xE8 / 4])(p, node);
        scene::release(node);
    }
    miniature = orb = nullptr;
    miniatureModel = 0;
}

inline void clearPreview() {
    releaseVisual();
    hover = {};
}

inline bool init(Scripts* scripts) {
    if (initialized) return true;
    if (!scripts) return false;
    wchar_t folder[MAX_PATH]{};
    if (FAILED(SHGetFolderPathW(nullptr, CSIDL_PERSONAL, nullptr, SHGFP_TYPE_CURRENT, folder))) return false;
    storePath = std::wstring(folder) + L"\\My Games\\FalloutNV\\FilthyCasualHolsterLayouts.dat";
    wchar_t fixture[MAX_PATH]{};
    auto testLen = GetEnvironmentVariableW(L"SEATED_TEST_DIR", fixture, MAX_PATH);
    if (!testLen) testLen = GetEnvironmentVariableW(L"FC_PROFILE_DIR", fixture, MAX_PATH);
    if (testLen && testLen < MAX_PATH)
        storePath = std::wstring(fixture) + L"\\physical-holster-layouts.dat";
    FILE* f = nullptr;
    if (!_wfopen_s(&f, storePath.c_str(), L"rb")) {
        File input{};
        if (fread(&input, sizeof input, 1, f) == 1 && input.magic == store.magic && input.selected < 3)
            store = input;
        fclose(f);
    }
    getFavorite = scripts->compile("int slot\nbegin function {slot}\nSetFunctionValue (GetHotkeyItem slot)\nend");
    setFavorite = scripts->compile("int slot\nref item\nbegin function {slot,item}\nSetHotkeyItem slot item\nSetFunctionValue 1\nend");
    clearFavorites = scripts->compile("begin function {}\nClearAllHotkeys\nSetFunctionValue 1\nend");
    getCount = scripts->compile("ref item\nbegin function {item}\nSetFunctionValue (player.GetItemCount item)\nend");
    getModelPath = scripts->compile("ref item\nbegin function {item}\nSetFunctionValue (GetModelPath item)\nend");
    previewsEnabled = (store.profile[store.selected].options & 1) != 0;
    initialized = getFavorite && setFavorite && clearFavorites && getCount && getModelPath;
    return initialized;
}

inline bool saveFile() {
    if (storePath.empty()) return false;
    const auto tmp = storePath + L".tmp";
    FILE* f = nullptr;
    if (_wfopen_s(&f, tmp.c_str(), L"wb")) return false;
    const bool ok = fwrite(&store, sizeof store, 1, f) == 1;
    const bool closed = fclose(f) == 0;
    const bool moved = ok && closed && MoveFileExW(tmp.c_str(), storePath.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH);
    if (!moved) DeleteFileW(tmp.c_str());
    return moved;
}

inline bool seedLayout(unsigned shape, Layout& layout) {
    if (!workshop_native_holsters::read(layout)) return false;
    constexpr float shapes[3][8][2]{
        {{-.25f,-.245f},{-.155f,-.147f},{-.155f,-.343f},{0,-.201f},{.155f,-.147f},{.25f,-.245f},{.155f,-.343f},{0,-.289f}},
        {{0,-.10f},{.108f,-.17f},{.215f,-.24f},{.108f,-.31f},{0,-.38f},{-.108f,-.31f},{-.215f,-.24f},{-.108f,-.17f}},
        {{-.32f,-.32f},{-.24f,-.25f},{-.148f,-.20f},{-.05f,-.17f},{.05f,-.17f},{.148f,-.20f},{.24f,-.25f},{.32f,-.32f}}
    };
    const float scale = 69.99125f; // standard FNV units per metre
    for (unsigned i = 0; i < 8; ++i) {
        const auto right = shapes[shape % 3][i][0], up = shapes[shape % 3][i][1];
        layout.point[i] = {.46f, right, up, .048f};
        layout.anchor[i] = {1, {(up + .4114f) * scale, .5243f * scale, -right * scale}, 0};
    }
    return true;
}

inline bool saveCurrentProfile(Scripts* scripts) {
    if (!initialized || !scripts) return false;
    auto& slot = store.profile[store.selected];
    auto p = slot;
    if (!workshop_native_holsters::read(p.layout)) return false;
    for (unsigned i = 0; i < 8; ++i) {
        Element r{};
        scripts->call(getFavorite, nullptr, nullptr, &r, 1, int(i + 1));
        p.favorite[i] = (r.type == 2 && r.value.form) ? r.value.form->id : 0;
    }
    p.saved = 1;
    p.options = (p.options & ~1u) | (previewsEnabled ? 1u : 0u);
    const auto previous = slot;
    slot = p;
    if (saveFile()) return true;
    slot = previous;
    return false;
}

inline bool loadProfile(Scripts* scripts) {
    if (!initialized || !scripts) return false;
    auto& p = store.profile[store.selected];
    Layout target{};
    if (p.saved) {
        target = p.layout;
    } else if (!seedLayout(store.selected, target)) {
        return false;
    }
    if (!workshop_native_holsters::apply(target)) return false;
    if (p.saved) {
        Element cleared{};
        scripts->call(clearFavorites, nullptr, nullptr, &cleared, 0);
        for (unsigned i = 0; i < 8; ++i) {
            auto item = workshop_native::lookup(p.favorite[i]);
            if (!item) continue;
            Element cnt{};
            scripts->call(getCount, nullptr, nullptr, &cnt, 1, item);
            if (cnt.type == 1 && cnt.value.number > 0) {
                Element setRes{};
                scripts->call(setFavorite, nullptr, nullptr, &setRes, 2, int(i + 1), item);
            }
        }
    }
    previewsEnabled = (p.options & 1) != 0;
    return saveFile();
}

inline bool togglePreviews() {
    auto& options = store.profile[store.selected].options;
    const auto old = options;
    options = (options & ~1u) | (previewsEnabled ? 0u : 1u);
    if (!saveFile()) { options = old; return false; }
    previewsEnabled = !previewsEnabled;
    if (!previewsEnabled) clearPreview();
    return true;
}

inline void showPreview(Scripts* scripts, Form* item, void* anchor) {
    if (!item || !anchor) return;
    if (miniature && miniatureModel == item->id) return;
    releaseVisual();
    Element path{};
    scripts->call(getModelPath, nullptr, nullptr, &path, 1, item);
    if (path.type != 3 || !path.value.string) return;
    std::string model = path.value.string;
    build_adapter::freeGameString(path.value.string);
    if (model.empty()) return;
    std::string full = "meshes\\" + model;
    miniature = workshop_native::loadModel(full.c_str());
    if (!miniature) return;
    prepareVisual(miniature);
    auto& flags = scene::field<unsigned>(miniature, 0x30);
    flags &= ~1u;
    flags |= 0x800;
    std::vector<scene::Box> mesh;
    scene::update(miniature);
    scene::boxes(miniature, mesh);
    if (mesh.empty()) { releaseVisual(); return; }
    scene::Vec extent{};
    modelCenter = scene::boxCenter(mesh, &extent) - scene::world(miniature).p;
    modelExtent = std::max({extent.x, extent.y, extent.z, 1.f});
    miniatureModel = item->id;
    scene::moveParent(miniature, anchor);
    orb = workshop_native::loadModel("meshes\\FilthyCasual\\HolsterPreviewOrb.nif");
    if (orb) {
        prepareVisual(orb);
        scene::moveParent(orb, anchor);
    }
}

inline void tick(Scripts* scripts, Form* player, void* playerRoot, bool usable, ULONGLONG now) {
    if (!initialized || !previewsEnabled || !usable || !player || !playerRoot ||
        build_adapter::grabbedItem() || build_adapter::stimHand() >= 0) {
        clearPreview();
        return;
    }
    Layout layout{};
    if (!workshop_native_holsters::read(layout)) { clearPreview(); return; }
    const scene::Vec hands[2] = {scene::palm(playerRoot, 0), scene::palm(playerRoot, 1)};
    int hitSlot = -1;
    scene::Vec hitCenter{};
    float bestDist = 1e9f;
    for (unsigned i = 0; i < 8; ++i) {
        scene::Vec center{};
        if (!workshop_native_holsters::volume(i, layout, center)) continue;
        const float radius = std::clamp(layout.point[i].radius * 69.99125f, 3.5f, 14.f);
        for (int h = 0; h < 2; ++h) {
            const float d = scene::distance(hands[h], center);
            if (d <= radius + 4.f && d < bestDist) {
                bestDist = d;
                hitSlot = int(i);
                hitCenter = center;
            }
        }
    }
    if (hitSlot < 0) { clearPreview(); return; }
    if (hover.enter(hitSlot, now)) {
        Element fav{};
        scripts->call(getFavorite, nullptr, nullptr, &fav, 1, hitSlot + 1);
        Form* item = (fav.type == 2) ? fav.value.form : nullptr;
        if (!item) { releaseVisual(); return; }
        showPreview(scripts, item, playerRoot);
    }
    if (!miniature) return;
    // Brief flash (~1.8 s) as hand reaches the slot, rotating gently.
    if (hover.expired(now)) { releaseVisual(); return; }
    const auto rootW = scene::world(playerRoot);
    const scene::Vec localPos = scene::inverseRotate(rootW, hitCenter - rootW.p) * (rootW.scale > 1e-4f ? 1.f / rootW.scale : 1.f);
    const float angle = float((now - hover.start) % 4000) * (6.2831853f / 4000.f);
    const float c = std::cos(angle), s = std::sin(angle);
    const float sc = 6.5f / modelExtent;
    auto& ml = scene::local(miniature);
    ml.r[0][0] = c; ml.r[0][1] = -s; ml.r[0][2] = 0;
    ml.r[1][0] = s; ml.r[1][1] = c;  ml.r[1][2] = 0;
    ml.r[2][0] = 0; ml.r[2][1] = 0;  ml.r[2][2] = 1;
    ml.scale = sc;
    ml.p = localPos - scene::rotate(ml, modelCenter) * sc;
    scene::update(miniature);
    if (orb) {
        auto& ol = scene::local(orb);
        ol.p = localPos;
        ol.scale = 1.f;
        scene::update(orb);
    }
}
} // namespace holster_layer_120
