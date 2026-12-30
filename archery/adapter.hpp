#pragma once
#include "bridge.hpp"
#include "geometry.hpp"
#include "sellers.hpp"
#include "../scene_segment.hpp"

namespace archery::adapter {
// Reuse the same verified cdecl manager and thiscall world conversion as
// physical_reload_adapter. Do not install a code hook for projectile creation.
inline bool verified(HMODULE ttr){
 if(!ttr||!build_adapter::is13(build_adapter::identifyTTWVR(ttr)))return false;
 unsigned char got[32]{};
 constexpr unsigned char expected[32]={0x51,0x8c,0x87,0xf5,0x8a,0x6c,0x4d,0x98,0x26,0xe9,0xef,0x8f,0xbb,0x7f,0x42,0x13,
    0x88,0x2f,0xa7,0x08,0x22,0x67,0x56,0x10,0xd4,0x5a,0xea,0x24,0x64,0x50,0x2a,0x57};
 return build_adapter::moduleDigest(GetModuleHandleW(nullptr),got)&&!memcmp(got,expected,32);
}
inline bool aim(const fc_archery::Axes& a,Transform& result){
 Vec p={a.origin[0],a.origin[1],a.origin[2]};
 Vec f={a.forward[0],a.forward[1],a.forward[2]},u={a.up[0],a.up[1],a.up[2]};
 Vec start{},front{},up{};
 if(!physical_reload_adapter::trackingToWorld120(p,start)||
    !physical_reload_adapter::trackingToWorld120(p+f,front)||
    !physical_reload_adapter::trackingToWorld120(p+u,up))return false;
 if(distance(front,start)<10||distance(up,start)<10)return false;
 result=look(start,front-start,up-start);
 return true;
}
// Layout follows the local 32-bit JIP LN nvse/GameObjects.h. Only our own
// missile forms launched from a matching source weapon may be redirected.
using scene::field;
inline void* base(void* ref){return ref?field<void*>(ref,0x20):nullptr;}
inline Vec position(void* ref){return ref?field<Vec>(ref,0x30):Vec{};}
inline void* shooter(void* p){return field<void*>(p,0xFC);}
inline void* source(void* p){return field<void*>(p,0xF8);}
inline Vec velocity(void* p){return field<Vec>(p,0x104);}
inline float damage(void* p){return field<float>(p,0xDC);}
inline bool impact(void* p,Vec& point){
 auto data=field<void*>(p,0x88);
 if(!data||!field<unsigned char>(p,0x90))return false;
 point=field<Vec>(data,4);
 return valid(point)&&distance(point,position(p))<400;
}
// Archery already aims in tracked world space. Use the native constructor
// that the VR host itself calls after applying its gun-specific transform.
// x86 cdecl, sixteen 4-byte slots, caller discards 0x40. The ShowOff create
// and impact events still run inside the engine. Read-only verification.
// The 1.3 executable, VR host, ShowOff image and installed call destination
// must all agree. Do not patch code, replace the handler or scan for a fallback.
using Dispatch=void*(__cdecl*)(void*,void*,void*,void*,float,float,float,
                                float,float,void*,void*,char,char,float,float,void*);
inline Dispatch dispatch(){
 auto m=GetModuleHandleW(L"ShowOffNVSE.dll");
 if(!m)return nullptr;
 constexpr unsigned char expected[32]={0x37,0xcb,0x22,0xc5,0x28,0x8f,0xed,0xd0,
  0xd5,0x71,0x96,0xc8,0xc2,0xf6,0xbb,0xab,0xa5,0xa1,0xda,0xfd,0x9c,0xe5,0x8f,0x14,
  0xda,0xc9,0x41,0x0d,0xbe,0xe7,0xef,0x3e};
 unsigned char got[32]{};
 if(!build_adapter::moduleDigest(m,got)||memcmp(got,expected,32))return nullptr;
 auto ptr=reinterpret_cast<unsigned char*>(m);
 auto native=reinterpret_cast<unsigned char*>(0x5245BD);
 int32_t offset=0;
 std::memcpy(&offset,native+1,sizeof offset);
 if(native[0]!=0xE8||reinterpret_cast<uintptr_t>(native)+5+offset!=reinterpret_cast<uintptr_t>(ptr+0x94870))return nullptr;
 constexpr unsigned char start[]={0x55,0x8b,0xec,0xff,0x75,0x14,0x8d,0x45,0x08,0xff,0x75,0x08};
 constexpr unsigned char ret[]={0xff,0xd0,0x83,0xc4,0x40,0x5d,0xc3};
 if(memcmp(ptr+0x94870,start,sizeof start)||memcmp(ptr+0x94908,ret,sizeof ret)||!field<void*>(ptr,0x102924))return nullptr;
 auto host=reinterpret_cast<unsigned char*>(GetModuleHandleW(L"TTWVR.dll"));
 if(!host||field<uintptr_t>(ptr,0x102924)!=0x9BCA60)return nullptr;
 auto enters=[](const unsigned char* p,uintptr_t dest){
  int32_t displacement=0;std::memcpy(&displacement,p+1,4);
  return p[0]==0xe9&&reinterpret_cast<uintptr_t>(p)+5+displacement==dest;
 };
 auto ctor=reinterpret_cast<unsigned char*>(0x9BCA60);
 constexpr unsigned char after[]={0x68,0x49,0xb1,0xf1,0,0x64,0xa1,0,0,0,0,0x50};
 constexpr unsigned char tail[]={0xff,0xd0,0x83,0xc4,0x40,0x8b,0xf0};
 if(!enters(ctor,reinterpret_cast<uintptr_t>(host+ttr_field::revision(0x18ee20,0x1908d0,0x192300)))||
    memcmp(ctor+5,after,sizeof after)||memcmp(host+ttr_field::revision(0x18f899,0x191349,0x192d79),tail,sizeof tail))return nullptr;
 auto original=field<unsigned char*>(host,ttr_field::revision(0x17421b4,0x1747c74,0x1a12308));
 MEMORY_BASIC_INFORMATION mb{};
 if(!original||!VirtualQuery(original,&mb,sizeof mb)||mb.State!=MEM_COMMIT||
    (mb.Protect&PAGE_GUARD)||!(mb.Protect&(PAGE_EXECUTE_READ|PAGE_EXECUTE_READWRITE))||
    reinterpret_cast<uintptr_t>(original)-reinterpret_cast<uintptr_t>(mb.BaseAddress)+10>mb.RegionSize)return nullptr;
 constexpr unsigned char prologue[]={0x55,0x8b,0xec,0x6a,0xff};
 if(memcmp(original,prologue,5)||!enters(original+5,0x9BCA65))return nullptr;
 return reinterpret_cast<Dispatch>(original);
}
inline void* launch(Dispatch fn,void* ref,void* actor,void* weapon,const Launch& l){
 if(!fn||!ref||!actor||!weapon||!scene::cell(actor)||!valid(l.dir)||!valid(l.point))return nullptr;
 const float heading=std::atan2(l.dir.x,l.dir.y);
 const float pitch=-std::asin(std::clamp(l.dir.z,-1.f,1.f));
 return fn(ref,actor,nullptr,weapon,l.point.x,l.point.y,l.point.z,heading,pitch,
           nullptr,nullptr,0,0,0,0,scene::cell(actor));
}
inline void tune(void* p,const Launch& l){
 // The constructor can still apply the actor's firearm spread. Set the
 // departure angles from the released string before first simulation.
 field<Vec>(p,0x24)={-std::asin(std::clamp(l.dir.z,-1.f,1.f)),0,std::atan2(l.dir.x,l.dir.y)};
 auto& w=gear[l.item];auto& load=loads[l.ammo];
 field<float>(p,0xD0)=l.speed/(w.speed*load.speed);
 field<float>(p,0xDC)=l.damage;
}
inline void show(void* node,bool yes){
 if(!node)return;
 if(yes)field<unsigned>(node,0x30)&=~1u;
 else field<unsigned>(node,0x30)|=1;
}
inline bool visible(void* node){
 if(!node)return false;
 for(auto p=node;p;p=scene::parent(p))if(field<unsigned>(p,0x30)&1)return false;
 return true;
}
}
