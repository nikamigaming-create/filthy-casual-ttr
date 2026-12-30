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
// Arc), saved holster profiles (slot positions and enabled flags),
// and brief rotating hover previews at Kupo's native holster slots.
// Never replaces Kupo's 8 virtual holsters or their grab/draw handling.
namespace holster_layer_120 {
using Layout = workshop_native_holsters::Layout;
struct Profile {
    Layout layout{};
    u32 legacyFavorites[8]{}; // Preserve v1 file size. Form IDs are local to a load order.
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
inline Script *getFavorite[8]{}, *getModelPath = nullptr;
struct SlotProbe {
    int available=0, phase=0;
    scene::Vec center[8]{};
    u32 favorite=0;
};
inline SlotProbe probe{};

inline void* miniature = nullptr;
inline void* orb = nullptr;
inline bool presented = false;
inline scene::Vec previewPoint{};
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

// Build the same engine-owned instances as the radial inventory selector.
// A raw model can have a valid transform but never reach the final-eye pass.
inline Scripts* api=nullptr;
inline Script *insertNode=nullptr,*removeNode=nullptr,*attachModel=nullptr,*detachModel=nullptr;
inline bool visualCall(Script* fn,const std::string& name){
    Element result{};
    return api && fn && api->call(fn,nullptr,nullptr,&result,1,name.c_str()) &&
           result.type==1 && result.value.number!=0;
}
struct Icon {
    std::string holder,asset;
    bool inserted=false,attached=false;
    scene::WorldPin pin{};
    void clear(){
        pin.restore();
        if(attached)visualCall(detachModel,asset);
        if(inserted)visualCall(removeNode,holder);
        attached=inserted=false;
    }
    bool create(void* rig,const char* name,const std::string& model){
        holder=name;asset=holder+"|"+model;
        if(!rig||model.empty()||asset.size()>=230)return false;
        if(!(inserted=visualCall(insertNode,holder)))return false;
        if(!(attached=visualCall(attachModel,asset)))return false;
        return pin.attach(scene::find(rig,name));
    }
};
inline Icon weaponIcon,glassIcon;
inline void releaseVisual() {
    presented=false;
    weaponIcon.clear();glassIcon.clear();
    miniature=orb=nullptr;
    miniatureModel=0;
}

inline void clearPreview() {
    releaseVisual();
    hover = {};
}

inline bool init(Scripts* scripts,Script* insert,Script* remove,Script* attach,Script* detach) {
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
    // Resolve the same numbered favorites that the game's hotkey menu uses.
    // No numeric argument crosses the variadic script boundary.
    for (int i=0; i<8; ++i) {
        char query[100];
        sprintf_s(query,"begin function {}\nSetFunctionValue (GetHotkeyItem %d)\nend",i+1);
        if (!(getFavorite[i]=scripts->compile(query))) return false;
    }
    getModelPath = scripts->compile("ref item\nbegin function {item}\nSetFunctionValue (GetModelPath item)\nend");
    previewsEnabled = (store.profile[store.selected].options & 1) != 0;
    api=scripts;insertNode=insert;removeNode=remove;attachModel=attach;detachModel=detach;
    initialized = getModelPath && insert && remove && attach && detach;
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
    // A layout moves the eight physical targets. The current character
    // retains the hotkeys assigned in the inventory across every change.
    for(auto& id:p.legacyFavorites)id=0;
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
    previewsEnabled = (p.options & 1) != 0;
    if (!previewsEnabled) clearPreview();
    // A successful native apply is valid for this session even on a
    // read-only profile. Save the selected slot when the profile permits.
    saveFile();
    return true;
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
    probe.phase=4;
    if(_strnicmp(model.c_str(),"meshes\\",7)==0)model.erase(0,7);
    if(model.empty() || !weaponIcon.create(anchor,"FCHolsterWeapon","*FCHP*"+model) ||
       !glassIcon.create(anchor,"FCHolsterGlass","FilthyCasual\\HolsterPreviewOrb.nif")){
        releaseVisual();return;
    }
    miniature=weaponIcon.pin.node;orb=glassIcon.pin.node;
    probe.phase=5;
    scene::Transform initial{};
    initial.scale=1;
    initial.r[0][0]=initial.r[1][1]=initial.r[2][2]=1;
    initial.p=scene::world(anchor).p;
    if(!scene::setWorld(miniature,initial)){releaseVisual();return;}
    std::vector<scene::Box> mesh,glass;
    scene::boxes(miniature,mesh);scene::boxes(orb,glass);
    if(mesh.empty()||glass.empty()){releaseVisual();return;}
    scene::Vec extent{};
    modelCenter=scene::boxCenter(mesh,&extent)-initial.p;
    modelExtent=std::max({extent.x,extent.y,extent.z,1.f});
    miniatureModel=item->id;
    probe.phase=6;
}

// The preview and the aid picker need to agree even when marker graphics
// are disabled. This margin is ours. It never changes the native radius.
inline float previewReach(const Layout& layout, unsigned i) {
    return std::clamp(layout.point[i].radius * 69.99125f, 3.5f, 14.f) + 4.f;
}

inline void tick(Scripts* scripts, Form* player, void* playerRoot, bool usable, ULONGLONG now) {
    probe.available=0;
    if (!initialized || !previewsEnabled || !usable || !player || !playerRoot ||
        build_adapter::grabbedItem() || build_adapter::stimHand() >= 0) {
        probe.phase=0;
        clearPreview();
        return;
    }
    Layout layout{};
    if (!workshop_native_holsters::read(layout)) { probe.phase=1; clearPreview(); return; }
    scene::Vec hands[2] = {scene::palm(playerRoot, 0), scene::palm(playerRoot, 1)};
    for (int h=0;h<2;++h) {
        // Use the grip pose that enters the native slot even if the rendered
        // arm is constrained by an idle or a weapon pose.
        const auto grip=physical_reload_adapter::gripPoint(h);
        if (scene::distance(grip,{})>.01f && scene::distance(grip,scene::world(playerRoot).p)<210.f)
            hands[h]=grip;
    }
    int hitSlot = -1;
    scene::Vec hitCenter{};
    float bestDist = 1e9f;
    for (unsigned i = 0; i < 8; ++i) {
        scene::Vec center{};
        if (!workshop_native_holsters::volume(i, layout, center, player)) continue;
        probe.available|=1<<i;
        probe.center[i]=center;
        const float radius = previewReach(layout, i);
        for (int h = 0; h < 2; ++h) {
            const float d = scene::distance(hands[h], center);
            if (d <= radius && d < bestDist) {
                bestDist = d;
                hitSlot = int(i);
                hitCenter = center;
            }
        }
    }
    if (hitSlot < 0) { probe.phase=2; probe.favorite=0; clearPreview(); return; }
    if (hover.enter(hitSlot, now)) {
        Element fav{};
        probe.phase=3;
        scripts->call(getFavorite[hitSlot], nullptr, nullptr, &fav, 0);
        Form* item = (fav.type == 2) ? fav.value.form : nullptr;
        probe.favorite=item?item->id:0;
        if (!item) { releaseVisual(); return; }
        showPreview(scripts, item, playerRoot);
    }
    if (!miniature) return;
    // Brief flash (~1.8 s) as hand reaches the slot, rotating gently.
    if (hover.expired(now)) { releaseVisual(); return; }
    // Keep the icon just above and inboard of the palm. The center of
    // the actual tracked grab volume and its hit radius never move.
    const auto head=scene::find(playerRoot,"Bip01 Head");
    auto toward=head?scene::world(head).p-hitCenter:scene::Vec{};
    toward.z=0;
    // Give the arm and the selector separate silhouettes in both eyes.
    auto body=scene::world(playerRoot);
    auto forward=scene::rotate(body,{0,1,0});forward.z=0;
    auto offset=scene::Vec{0,0,7.3f}+toward*.42f+forward*16.f;
    auto span=scene::distance(offset,{});
    auto anchor=hitCenter+offset*std::min(1.f,15.f/span);
    const float angle = float((now - hover.start) % 4000) * (6.2831853f / 4000.f);
    const float c = std::cos(angle), s = std::sin(angle);
    scene::Transform model{};
    model.r[0][0] = c; model.r[0][1] = -s;
    model.r[1][0] = s; model.r[1][1] = c; model.r[2][2] = 1.f;
    model.scale = 7.6f / modelExtent;
    model.p = anchor - scene::rotate(model, modelCenter) * model.scale;
    scene::Transform glass{};
    glass.p=anchor;glass.scale=1.06f;
    // The indicator is a concave lens with a single visible face. A
    // world-axis identity rotation leaves just an arc in most views.
    auto yAxis=head?anchor-scene::world(head).p:forward;
    const float facing=scene::distance(yAxis,{});
    if(facing>.01f)yAxis=yAxis*(1.f/facing);
    auto xAxis=scene::cross(yAxis,{0,0,1});
    const float side=scene::distance(xAxis,{});
    if(facing>.01f && side>.01f){
        xAxis=xAxis*(1.f/side);
        auto zAxis=scene::cross(xAxis,yAxis);
        glass.r[0][0]=xAxis.x;glass.r[1][0]=xAxis.y;glass.r[2][0]=xAxis.z;
        glass.r[0][1]=yAxis.x;glass.r[1][1]=yAxis.y;glass.r[2][1]=yAxis.z;
        glass.r[0][2]=zAxis.x;glass.r[1][2]=zAxis.y;glass.r[2][2]=zAxis.z;
    }else glass.r[0][0]=glass.r[1][1]=glass.r[2][2]=1;
    presented = orb && scene::parent(miniature) && scene::parent(miniature)==scene::parent(orb) &&
        scene::setWorld(miniature,model) && scene::setWorld(orb,glass) &&
        scene::distance(scene::world(orb).p,anchor)<.2f && scene::distance(scene::world(miniature).p,model.p)<.2f;
    if(!presented) { releaseVisual(); return; }
    previewPoint=scene::world(orb).p;
}
} // namespace holster_layer_120
