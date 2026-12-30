#pragma once
#include "../build_adapter.hpp"
#include "../workshop-native-adapter.hpp"

#ifdef FC_TWO_SEAT_TEST
#include "../tests/peer_robot_adapter.hpp"
#endif

namespace pete {
constexpr u32 referenceId=0x00104C80, actorId=0x00104C7F;
inline bool knownGame() {
    constexpr unsigned char expected[32]={
        0x51,0x8C,0x87,0xF5,0x8A,0x6C,0x4D,0x98,0x26,0xE9,0xEF,0x8F,0xBB,0x7F,0x42,0x13,
        0x88,0x2F,0xA7,0x08,0x22,0x67,0x56,0x10,0xD4,0x5A,0xEA,0x24,0x64,0x50,0x2A,0x57};
    unsigned char actual[32]{};
    if(!build_adapter::moduleDigest(GetModuleHandleW(nullptr),actual))return false;
#ifdef FC_TWO_SEAT_TEST
    if(peer_robot::second(actual))return true;
#endif
    return !memcmp(actual,expected,sizeof expected);
}
inline void* actorRoot() {
    Form* ref=workshop_native::lookup(referenceId);
    Form* actor=ref && ref->type==0x3B ? workshop_native::base(ref) : nullptr;
    return actor && actor->id==actorId ? scene::root(ref) : nullptr;
}
// xNVSE GameForms.h, TESGlobal (0x28). Read only our own short GLOB,
// resolved from its current plugin index. No actor state is written.
inline bool isMarker(Form* form){
    return form && form->type==6 && (form->id&0xffffff)==0x808 &&
           scene::field<char>(form,0x20)=='s';
}
inline int currentLine(u32 formId){
    auto form=workshop_native::lookup(formId);
    if(!isMarker(form))return 0;
    float v=scene::field<float>(form,0x24);
    return v>=1 && v<=9?int(v):0;
}
// Same FNV NiAVObject / NiNode layout and __thiscall queries as scene_adapter.hpp.
inline u32& flags(void* node) {return scene::field<u32>(node,0x30);}
inline bool query(void* node,unsigned slot) {
    auto fn=scene::field<void**>(node,0)[slot];
    return reinterpret_cast<void*(__thiscall*)(void*)>(fn)(node)!=nullptr;
}
template<class F> void walk(void* node,F& visit,unsigned depth=0) {
    if(!node || depth>48 || !visit(node,depth) || !query(node,3))return;
    auto size=scene::field<unsigned short>(node,0xA6);
    auto children=scene::field<void**>(node,0xA0);
    if(children && size<=4096)
        for(unsigned i=0;i<size;i++)walk(children[i],visit,depth+1);
}
}
