#pragma once
#include "wrist_light.hpp"
#include "ttr118_wrist_cone.hpp"

// TTR 1.1.8 applies the stock Pip-Boy emitter after updating the player rig.
// Adjust that same engine-owned light so TTR can trace it in both eyes.
namespace ttr118_wrist_light {
using Update = void(__cdecl*)(void*);
using Log = void(*)(const char*, ...);
inline Update updateNative;
inline const unsigned char* rtEnabled;
inline bool rasterProjector;
inline Log log;
inline void* emitter;
inline scene::Transform originalTransform;
inline scene::Vec originalColor;
inline float originalFade, originalRadius;
inline ULONGLONG nextDiagnostic;
inline ULONGLONG nextStockBeamSearch;
inline void* currentCell;
inline bool menuOpen = false;

inline void prepareRenderer() {
    if(!rasterProjector || projected_render_adapter::attempted)return;
    projected_render_adapter::install(true);
    projected_render_adapter::warmWrist=projected_render_adapter::installed;
    lamp_shadow_renderer::snapshot.restoreLegacyHead=false;
}

inline void deactivate() {
    wrist_light::headFound=false;
    if(rasterProjector){wrist_light::restoreStockBeam();nextStockBeamSearch=0;}
    ttr118_wrist_cone::clear();
    if (rasterProjector) {
        lamp_shadow_renderer::gameplay = false;
        lamp_shadow_renderer::valid = false;
        projected_lighting::publish(false,nullptr,nullptr,0,0,nullptr,0);
        projected_depth_adapter::requested = false;
    }
}
inline void restoreNative() {
    if (!emitter) return;
    scene::local(emitter) = originalTransform;
    scene::field<scene::Vec>(emitter,0xd4) = originalColor;
    scene::field<float>(emitter,0xc4) = originalFade;
    scene::field<float>(emitter,0xe0) = originalRadius;
    if (scene::parent(emitter)) scene::update(emitter);
    scene::release(emitter);
    emitter = nullptr;
}
inline void restore() {
    deactivate();
    restoreNative();
    if(rasterProjector){lamp_shadow_renderer::clearScene();currentCell=nullptr;}
}

inline scene::Vec unit(scene::Vec value) {
    const auto length = scene::distance(value, {});
    return std::isfinite(length) && length > .01f ? value*(1.f/length) : scene::Vec{};
}

inline void __cdecl update(void* player) {
    // Scope the changes to the interval observed by the renderer. The stock
    // next update starts with native values, even when the player swaps cells.
    restoreNative();
    if(rasterProjector){
        auto cell=scene::cell(player);
        if(cell!=currentCell){
            wrist_light::restoreStockBeam();
            lamp_shadow_renderer::clearScene();
            currentCell=cell;
        }
    }
    // The valid-to-valid update keeps the previous complete render state
    // available until its replacement is published.
    struct Publication {
        bool complete=false;
        ~Publication(){if(!complete)deactivate();}
    } publication;
    updateNative(player);
    // The game still owns the Pip-Boy toggle. A disabled add-on leaves the
    // freshly updated stock emitter intact and withdraws the last projection.
    if (!wrist_light::config.enabled) return;
    if (wrist_light::beamPin.node) scene::field<unsigned>(wrist_light::beamPin.node,0x30)|=1u;
    const auto now=GetTickCount64();
    if(!*rtEnabled)ttr118_wrist_cone::lastComposite.store(0,std::memory_order_relaxed);
    const auto last=ttr118_wrist_cone::lastComposite.load(std::memory_order_relaxed);
    const bool traced = *rtEnabled && (!rasterProjector || (last && now-last<500));
    if (!traced && !rasterProjector) return;
    const auto& config = wrist_light::config;
    auto* root = scene::root(player);
    auto* hand = scene::find(root,"Bip01 L Hand");
    auto* forearm = scene::find(root,"Bip01 L Forearm");
    auto* index = scene::find(hand,"Bip01 L Finger1");
    auto* pinky = scene::find(hand,"Bip01 L Finger4");
    auto* light = wrist_light::nativeLight(player);
    if (!hand || !forearm || !index || !pinky || !light || !scene::parent(light) ||
        scene::field<uintptr_t>(light,0) != 0x109dd0c) return;

    const auto h = scene::world(hand), arm = scene::world(forearm);
    const auto position = h.p;
    const auto a = scene::world(index).p-position, b = scene::world(pinky).p-position;
    auto forward = unit(a+b), dorsal = unit(scene::cross(a,b));
    if (scene::distance(forward,{}) < .5f || scene::distance(dorsal,{}) < .5f) return;
    const auto armForward = scene::rotate(arm,{1,0,0}), armUp = scene::rotate(arm,{0,-1,0});
    const auto mountPoint = position + armForward*config.forward + armUp*config.above;
    auto target = scene::world(light);
    target.p = position + forward*4.f + dorsal*4.1f;
    if (!config.gloveMount) target.p = mountPoint + armUp + forward;
    head_lamp::Frame headPose;
    wrist_light::wearer = root;
    wrist_light::headFound = config.headMount && wrist_light::headFrame(root,headPose);
    if (wrist_light::headFound) {
        forward = headPose.forward; dorsal = headPose.up;
        target.p = head_lamp::brow(headPose);
    }

    originalTransform = scene::local(light);
    originalFade = scene::field<float>(light,0xc4);
    originalRadius = scene::field<float>(light,0xe0);
    originalColor = scene::field<scene::Vec>(light,0xd4);
    scene::retain(light);
    emitter = light;
    if (rasterProjector) {
        if (!traced && !projected_render_adapter::installed) { restore(); return; }
        projected_lighting::enabled = !traced;
        projected_lighting::beamVolume = true;
        lamp_shadow_renderer::snapshot.restoreLegacyHead = false;
    }
    // When the shadow-mapped wrist cone is active in RT, zero the native 360-degree
    // point light's fade, radius, and colour so TTR's RT light selector never pits
    // it against room lights or bounces omnidirectional GI in small dark rooms.
    const bool useNativeRt = traced && (!rasterProjector || !projected_render_adapter::installed);
    scene::field<float>(light,0xc4) = useNativeRt ? originalFade * config.brightness : 0.f;
    scene::field<float>(light,0xe0) = useNativeRt ? config.range : 0.f;
    scene::field<scene::Vec>(light,0xd4) = useNativeRt ? scene::Vec{config.rgb[0],config.rgb[1],config.rgb[2]} : scene::Vec{0.f,0.f,0.f};
    if (!scene::setWorld(light,target)) {restore();return;}
    if (traced) {
        ttr118_wrist_cone::publish(target.p,forward,config.angle);
    }
    if (rasterProjector && projected_render_adapter::installed) {
        projected_lighting::publish(true,&target.p.x,&forward.x,config.range,config.angle,config.rgb,config.brightness);
        lamp_shadow_renderer::needsSampleableDepth = !traced;
        projected_depth_adapter::requested = !traced;
        ++lamp_shadow_renderer::generation;
        lamp_shadow_renderer::gameplay = true;
    }
    if (!traced) ttr118_wrist_cone::clear();
    publication.complete=true;
    wrist_light::lastOrigin = target.p;
    wrist_light::lastDirection = forward;
    const auto pip = wrist_light::pipSocket(root);
    if(rasterProjector && (wrist_light::stockBeamShape || now>=nextStockBeamSearch)){
        wrist_light::suppressStockBeam(pip?pip:root);
        nextStockBeamSearch=now+1000;
    }
    // The housing must follow the final VR hand pose. This hook runs inside the
    // stock update, before that pose is applied; wrist_light::publish (native pose
    // dispatch) owns the housing, so writing it here too makes it jump between two
    // poses. Only place it here if that publisher is unavailable.
    if(!wrist_light::installed && !menuOpen)wrist_light::publishHousing(pip,h,forward,dorsal,armForward,armUp,mountPoint,position+forward*7.f,1.f,false);

    if (log && now >= nextDiagnostic) {
        nextDiagnostic = now + 1000;
        if (projected_lighting::measureGpu) {
            char dir[MAX_PATH]{},file[MAX_PATH]{};
            if(GetEnvironmentVariableA("SEATED_TEST_DIR",dir,MAX_PATH) &&
               sprintf_s(file,"%s\\wrist-shadow-filter.txt",dir)>0){
                FILE* filter=nullptr;
                int omit=0;
                if(!fopen_s(&filter,file,"r")){if(fscanf_s(filter,"%d",&omit)!=1)omit=0;fclose(filter);}
                lamp_shadow_renderer::qaOmit=omit;
            }
            auto* right=scene::find(root,"Bip01 R Hand");
            const auto palm=right?scene::world(right).p:scene::Vec{};
            auto* indexJoint=scene::find(right,"Bip01 R Finger11");
            const auto joint=indexJoint?scene::world(indexJoint).p:palm;
            log("Wrist shadow offhand=%.2f,%.2f,%.2f index=%.2f,%.2f,%.2f filter=%d",
                palm.x,palm.y,palm.z,joint.x,joint.y,joint.z,lamp_shadow_renderer::qaOmit);
            log("Wrist lamp native beam mesh suppressed=%d RT requested=%d composite recent=%d",
                wrist_light::stockBeamShape!=nullptr,*rtEnabled!=0,traced);
            log("Wrist shadow maps=%u failures=%u casters=%u alpha=%u grass=%u skinned=%u projector=0x%08x",
                lamp_shadow_renderer::maps,lamp_shadow_renderer::failures,lamp_shadow_renderer::casterDraws,
                lamp_shadow_renderer::snapshot.alpha,unsigned(lamp_shadow_renderer::snapshot.grasses.size()),
                lamp_shadow_renderer::snapshot.skinned,unsigned(projected_lighting::lastResult));
        }
        const auto cordNodes = std::count_if(std::begin(wrist_light::cable),std::end(wrist_light::cable),[](void* node){return node!=nullptr;});
        log("%s wrist emitter %p origin=%.2f,%.2f,%.2f direction=%.3f,%.3f,%.3f radius=%.2f tint=%.2f,%.2f,%.2f housing=%d cord=%d socket=%d",
            traced?"RT":"Raster",light,target.p.x,target.p.y,target.p.z,forward.x,forward.y,forward.z,
            config.range,config.rgb[0],config.rgb[1],config.rgb[2],wrist_light::lamp!=nullptr,int(cordNodes),pip!=nullptr);
    }
}

inline bool install(HMODULE module, const ttr_rt::Layout& layout, Log logger) {
    auto* base = reinterpret_cast<unsigned char*>(module);
    unsigned char* sites[]{base+layout.wristSites[0],base+layout.wristSites[1]};
    constexpr unsigned char suffix[]{0x83,0xc4,0x08};
    for (auto site : sites) {
        int relative;
        memcpy(&relative,site+1,sizeof relative);
        if (site[-1]!=0x57 || site[0]!=0xe8 || site+5+relative!=base+layout.wristUpdate ||
            memcmp(site+5,suffix,sizeof suffix)) return false;
    }
    DWORD protections[2]{}, ignored;
    if (!VirtualProtect(sites[0],5,PAGE_EXECUTE_READWRITE,&protections[0])) return false;
    if (!VirtualProtect(sites[1],5,PAGE_EXECUTE_READWRITE,&protections[1])) {
        VirtualProtect(sites[0],5,protections[0],&ignored);
        return false;
    }
    log = logger;
    updateNative = reinterpret_cast<Update>(base+layout.wristUpdate);
    // The effective switch also honors the native `rt on` override.
    rtEnabled = base+layout.tracingEnabled;
    rasterProjector = layout.rasterProjector;
    for (unsigned i=0;i<2;++i) {
        const auto relative = static_cast<int>(reinterpret_cast<uintptr_t>(&update)-reinterpret_cast<uintptr_t>(sites[i]+5));
        memcpy(sites[i]+1,&relative,sizeof relative);
        FlushInstructionCache(GetCurrentProcess(),sites[i],5);
    }
    // Both call sites share a page, so restore the nested protection first.
    for (int i=1;i>=0;--i) VirtualProtect(sites[i],5,protections[i],&ignored);
    return true;
}
}
