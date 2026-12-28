#pragma once

// TTR 1.1.7 (119A085A…) reads SavedSlots at 2272F0. The eight native
// fallback positions start at 1614A98, their bone anchors at 1038D78 (stride 20),
// and their enable bytes at 1614B18. 229920 obtains each bone frame through
// 225590 and transforms the same local offset before native hit testing.
//
// TTR 1.2 (exact V120 digest, enabled via build_adapter::enableInventory120):
// Evidence from the verified module:
//   - "SavedSlots" string at RVA C56AA4 (xrefs 25C59E reader, 25DFC2 writer)
//   - Reader 25C570 sets loaded byte at RVA 19186BB
//   - Writer 25DFB0 loops point[8] at RVA 19186D0 (stride 16) and anchor[8] at
//     RVA 132B000 (stride 32; +0 bone, +4 offset, +16 rebind)
//   - enabled[8] at RVA 1918750 (checked at 2603EA and written at 25E214)
//   - bonePose cdecl(int,Vec*,Vec*,float*) at RVA 259C50 (called at 260666)
//   - markersVisible byte at RVA 1918760, toggle cdecl() at RVA 262770
namespace workshop_native_holsters {
struct Point { float forward, right, up, radius; };
struct Anchor {
    int bone;
    scene::Vec offset;
    unsigned char rebind;
    unsigned char reserved[3];
};
static_assert(offsetof(Anchor,reserved)==17);
struct Layout {
    Point point[8];
    Anchor anchor[8];
    unsigned char enabled[8];
};
static_assert(sizeof(Point)==16 && sizeof(Anchor)==20 && sizeof(Layout)==296);

struct Table {
    unsigned char* base = nullptr;
    unsigned point = 0, anchor = 0, anchorStride = 0, enabled = 0, loaded = 0;
    unsigned readFn = 0, writeFn = 0, bonePoseFn = 0, markersVis = 0, toggleMarkersFn = 0;
    bool is120 = false;
};

inline Table resolve() {
    if (const auto b = build_adapter::inventory120) {
        const unsigned char entry[]{0x83,0xEC,0x74,0xA1};
        if (ttr_field::is130()) {
            // Direct cdecl getters, setter and marker toggle. The native loop
            // at 18419A indexes eight points and 0x20-byte anchor records.
            if (std::memcmp(b+ttr_field::revision(0x17e8a0,0x180350,0x181910),entry,sizeof entry) ||
                *reinterpret_cast<void**>(b+ttr_field::revision(0x18419b,0x185c3b,0x18720b))!=b+ttr_field::revision(0x1741f20,0x17479e0,0x1a12060) ||
                *reinterpret_cast<void**>(b+ttr_field::revision(0x1841a8,0x185c48,0x187218))!=b+ttr_field::revision(0xfe0e3c,0xfe6e3c,0x12b0e3c) ||
                *reinterpret_cast<void**>(b+ttr_field::revision(0x185ec2,0x187962,0x188f32))!=b+ttr_field::revision(0x1741f0b,0x17479cb,0x1a1204b) ||
                *reinterpret_cast<void**>(b+ttr_field::revision(0x185ed0,0x187970,0x188f40))!=b+ttr_field::revision(0x1741fb0,0x1747a70,0x1a120f0))return {};
            if (!b[ttr_field::revision(0x1741f0b,0x17479cb,0x1a1204b)]) reinterpret_cast<void(__cdecl*)()>(b+ttr_field::revision(0x180b90,0x182640,0x183c00))();
            if (b[ttr_field::revision(0x1741f0b,0x17479cb,0x1a1204b)]!=1)return {};
            return {b,ttr_field::revision(0x1741f20,0x17479e0,0x1a12060),ttr_field::revision(0xfe0e20,0xfe6e20,0x12b0e20),0x20,ttr_field::revision(0x1741fa0,0x1747a60,0x1a120e0),ttr_field::revision(0x1741f0b,0x17479cb,0x1a1204b),ttr_field::revision(0x180b90,0x182640,0x183c00),ttr_field::revision(0x182200,0x183ca0,0x185270),ttr_field::revision(0x17e8a0,0x180350,0x181910),ttr_field::revision(0x1741fb0,0x1747a70,0x1a120f0),ttr_field::revision(0x185ec0,0x187960,0x188f30),true};
        }
        if (!std::memcmp(b+0x259C50,entry,sizeof entry) &&
            *reinterpret_cast<void**>(b+0x2603C7) == b+0x19186D0 &&
            *reinterpret_cast<void**>(b+0x2603CE) == b+0x132B01C) {
            if (!b[0x19186BB]) reinterpret_cast<void(__cdecl*)()>(b+0x25C570)();
            if (b[0x19186BB])
                return {b,0x19186D0,0x132B000,0x20,0x1918750,0x19186BB,0x25C570,0x25DFB0,0x259C50,0x1918760,0x262770,true};
        }
        return {};
    }
    const auto b = build_adapter::heldModule();
    const unsigned char entry[]{0x83,0xEC,0x74,0xA1};
    if (!b || std::memcmp(b+0x225590,entry,sizeof entry)) return {};
    if (*reinterpret_cast<void**>(b+0x22989B) != b+0x1614A98 ||
        *reinterpret_cast<void**>(b+0x229896) != b+0x1038D78) return {};
    if (!b[0x1614A83]) reinterpret_cast<void(__cdecl*)()>(b+0x2272F0)();
    if (!b[0x1614A83]) return {};
    return {b,0x1614A98,0x1038D78,sizeof(Anchor),0x1614B18,0x1614A83,0x2272F0,0x228140,0x225590,0x1614B28,0x22A970,false};
}

inline unsigned char* module() {
    return resolve().base;
}

inline bool read(Layout& result) {
    const auto t = resolve();
    if (!t.base) return false;
    std::memcpy(result.point,t.base+t.point,sizeof result.point);
    for(unsigned i=0;i<8;++i){
        result.anchor[i]={};
        std::memcpy(&result.anchor[i],t.base+t.anchor+i*t.anchorStride,offsetof(Anchor,reserved));
    }
    std::memcpy(result.enabled,t.base+t.enabled,sizeof result.enabled);
    return true;
}

inline bool bonePose(int bone, scene::Transform& pose) {
    const auto t=resolve();
    scene::Vec angles{};
    return t.base && reinterpret_cast<bool(__cdecl*)(int,scene::Vec*,scene::Vec*,float*)>(t.base+t.bonePoseFn)
        (bone,&pose.p,&angles,&pose.r[0][0]);
}

// 1.3.1 moves an off-body anchor to the head rather than leaving a
// body pose available. Mirror the live head branch in the slot loop only.
// Neither of these cdecl helpers changes a slot or commits a layout.
inline constexpr unsigned headFrame131=0x183180,headPoint131=0x182ef0;
inline constexpr unsigned headFrameCall131=0x187345,headPointCall131=0x187490;
inline bool headVolume131(unsigned i,void* player,scene::Vec& world){
    if(i>=8||!player||!ttr_field::v131Selected())return false;
    const auto t=resolve();
    const auto b=t.base;
    if(!b||b!=build_adapter::inventory120||t.anchorStride!=32)return false;
    constexpr unsigned char frameEntry[]{0x55,0x8b,0xec,0x83,0xe4,0xf8,0x81,0xec,0x94,0,0,0};
    constexpr unsigned char pointEntry[]{0x83,0xec,0x50,0x8b,0x44,0x24,0x60,0xf3,0x0f,0x10,0};
    constexpr unsigned char frameUse[]{0xe8,0x36,0xbe,0xff,0xff,0x83,0xc4,0x0c,0x80,0x7e,0xf6,0};
    constexpr unsigned char pointUse[]{0xe8,0x5b,0xba,0xff,0xff,0x83,0xc4,0x14};
    if(std::memcmp(b+headFrame131,frameEntry,sizeof frameEntry)||
       std::memcmp(b+headPoint131,pointEntry,sizeof pointEntry)||
       std::memcmp(b+headFrameCall131,frameUse,sizeof frameUse)||
       std::memcmp(b+headPointCall131,pointUse,sizeof pointUse))return false;
    const auto anchor=b+t.anchor+t.anchorStride*i;
    // Native ESI is anchor+28. A head slot needs a valid head offset
    // at +20, separate from the last bone-local position at +4.
    if(anchor[18]!=1||!b[t.enabled+i]||*reinterpret_cast<const int*>(anchor)!=-1)return false;
    scene::Vec local{},origin{},forward{};
    std::memcpy(&local,anchor+20,sizeof local);
    const auto settings=reinterpret_cast<unsigned char*(__cdecl*)()>(b+ttr_field::get().settings)();
    if(!settings||!(scene::distance(local,{})<3.f))return false;
    float units=*reinterpret_cast<const float*>(settings+0x28);
    if(!(units>1&&units<1000))return false;
    using Frame=void(__cdecl*)(void*,scene::Vec*,scene::Vec*);
    using PointAt=scene::Vec*(__cdecl*)(scene::Vec*,const scene::Vec*,const scene::Vec*,const scene::Vec*,float);
    reinterpret_cast<Frame>(b+headFrame131)(player,&origin,&forward);
    if(!(forward.x*forward.x+forward.y*forward.y>.01f))return false;
    auto result=reinterpret_cast<PointAt>(b+headPoint131)(&world,&local,&origin,&forward,units);
    return result==&world&&scene::distance(world,origin)<units*3.f;
}

inline bool volume(unsigned i, const Layout& layout, scene::Vec& world,void* player=nullptr) {
    if (i >= 8 || !layout.enabled[i]) return false;
    const auto& a = layout.anchor[i];
    if (a.bone == -1 && !a.rebind) return headVolume131(i,player,world);
    if (a.bone < 0 || a.bone > 9 || a.rebind) return false;
    // cdecl(bone, position, extra vector, row-major rotation). All three
    // caller-owned outputs are initialized and separate as in native 229A27.
    scene::Transform pose{};
    if (!bonePose(a.bone,pose)) return false;
    world = pose.p + scene::rotate(pose,a.offset);
    return std::isfinite(world.x) && std::isfinite(world.y) && std::isfinite(world.z);
}

// At 224F3D (1.1.7), the native long-grip timer selects the branch that arms
// marker dragging. Jump to its existing wait path while locked. On 1.2 we leave
// native marker dragging untouched unless a verified patch is added.
inline bool lockMovement(bool locked) {
    const auto t = resolve();
    if (!t.base) return false;
    if (t.is120) return !locked;
    auto entry = t.base+0x224F3D;
    constexpr unsigned char movable[]{0x0F,0x87,0xF5,0x02,0x00,0x00};
    constexpr unsigned char fixed[]{0x90,0xE9,0xF5,0x02,0x00,0x00};
    const auto target = locked ? fixed : movable;
    const auto prior = locked ? movable : fixed;
    if (!std::memcmp(entry,target,sizeof movable)) return true;
    if (std::memcmp(entry,prior,sizeof movable)) return false;
    DWORD protect=0;
    if (!VirtualProtect(entry,2,PAGE_EXECUTE_READWRITE,&protect)) return false;
    std::memcpy(entry,target,2);
    FlushInstructionCache(GetCurrentProcess(),entry,2);
    DWORD unused=0;
    VirtualProtect(entry,2,protect,&unused);
    return true;
}

inline bool markersVisible() {
    const auto t = resolve();
    return t.base && t.base[t.markersVis] != 0;
}

inline bool showMarkers(bool visible) {
    const auto t = resolve();
    if (!t.base) return false;
    if (bool(t.base[t.markersVis]) != visible)
        reinterpret_cast<bool(__cdecl*)()>(t.base+t.toggleMarkersFn)();
    return bool(t.base[t.markersVis]) == visible;
}

inline bool apply(const Layout& layout) {
    const auto t = resolve();
    if (!t.base || build_adapter::grabbedItem()) return false;
    for (unsigned i=0;i<8;++i) {
        const auto& p=layout.point[i]; const auto& a=layout.anchor[i];
        if (!std::isfinite(p.forward) || !std::isfinite(p.right) || !std::isfinite(p.up) ||
            !std::isfinite(p.radius) || p.radius < .02f || p.radius > .50f ||
            std::abs(p.forward)>3 || std::abs(p.right)>3 || std::abs(p.up)>3 ||
            a.bone < -1 || a.bone > 9 || !std::isfinite(a.offset.x) || !std::isfinite(a.offset.y) ||
            !std::isfinite(a.offset.z) || scene::distance(a.offset,{})>250.f ||
            a.rebind>1 || layout.enabled[i]>1) return false;
    }
    std::memcpy(t.base+t.point,layout.point,sizeof layout.point);
    // Older profile files may carry unrelated native bytes after the flag.
    // Leave trailing native bytes untouched when restoring each anchor.
    for(unsigned i=0;i<8;++i)
        std::memcpy(t.base+t.anchor+i*t.anchorStride,&layout.anchor[i],offsetof(Anchor,reserved));
    std::memcpy(t.base+t.enabled,layout.enabled,sizeof layout.enabled);
    // Stock numbered-holster movement uses this same no-argument writer.
    reinterpret_cast<void(__cdecl*)()>(t.base+t.writeFn)();
    return true;
}
} // namespace workshop_native_holsters
