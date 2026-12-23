#pragma once
#include "scene_adapter.hpp"
#include "ttr_gameplay_adapter.hpp"
#include <atomic>
#include <cmath>

// TTWVR 119A085A only. Exact calls and native loot field reads verified. Both custom target-info and container-loot paths
// publish manager+3040. They project an actor centre onto the hand ray every
// update, then convert world position and world orientation to tracking space.
// Latch BEFORE those conversions, so snap-turn/locomotion still use the native
// conversion and the result remains in the world instead of following a hand.
namespace floating_hud_adapter {
using Vec=scene::Vec;
struct Matrix {float v[9];};
struct Anchor {
 uintptr_t key=0; unsigned form=0; ULONGLONG seen=0;
 Vec position{},head{},target{}; Matrix rotation{};
 bool valid=false,rotationValid=false;
 bool sample(uintptr_t identity,unsigned id,Vec wanted,Vec eye,Vec actor,
             float units,ULONGLONG now){
  const bool fresh=!valid||key!=identity||form!=id||now-seen>600||
    scene::distance(head,eye)>1.25f*units||scene::distance(target,actor)>.75f*units;
  seen=now;
  if(fresh){
   key=identity;form=id;head=eye;target=actor;position=wanted;
   auto delta=wanted-eye;const float distance=scene::distance(wanted,eye);
   if(distance>.001f&&distance<.85f*units)position=eye+delta*(.85f*units/distance);
   valid=true;rotationValid=false;
  }
  return fresh;
 }
};
inline unsigned char* base=nullptr;inline bool is120=false;inline std::atomic<bool> enabled{false};
inline thread_local Anchor anchors[2];
struct Target {uintptr_t key=0;unsigned form=0;Vec centre{};};
inline thread_local Target targets[2];
inline std::atomic<unsigned> samples[2]{},relocations[2]{},pages{0};
inline std::atomic<ULONGLONG> lootInputAt{0},rawInputAt{0};
inline std::atomic<float> rawHorizontal{0};
struct HorizontalGate {
 bool inPanel=false,armed=false,draining=false;
 bool update(bool panel,float x,bool active){
  if(!active||!std::isfinite(x)){*this={};return false;}
  const bool neutral=std::abs(x)<.25f;
  if(!panel){
   if(inPanel&&armed&&!neutral)draining=true;
   inPanel=false;armed=false;
   if(neutral)draining=false;
   return draining;
  }
  if(!inPanel){inPanel=true;armed=neutral;}
  if(neutral){armed=true;draining=false;}
  return armed||draining;
 }
};
inline std::atomic<bool> pagingOwned{false};
inline bool horizontalInput(float x,bool active){
 static HorizontalGate gate;
 rawHorizontal=active?x:0;rawInputAt=GetTickCount64();
 const bool panel=enabled&&base&&GetTickCount64()-lootInputAt.load()<100;
 const bool owned=gate.update(panel,x,active);
 pagingOwned=panel&&owned;
 return owned;
}
inline Vec lastWorld[2]{};
template<int Kind> bool __cdecl target(void* ref,Vec* centre,float* extent){
 bool ok=reinterpret_cast<bool(__cdecl*)(void*,Vec*,float*)>(base+(is120?ttr_field::get().hudTarget:0x1C8650u))(ref,centre,extent);
 targets[Kind]={};
 if(ok&&ref){targets[Kind]={reinterpret_cast<uintptr_t>(ref),*reinterpret_cast<unsigned*>(static_cast<char*>(ref)+0xC),*centre};}
 return ok;
}
template<int Kind> Vec* __fastcall position(void* manager,void*,Vec* out,const Vec* world){
 auto& a=anchors[Kind];const auto& t=targets[Kind];
 if(enabled&&t.key){
  Vec eye{};
  reinterpret_cast<Vec*(__thiscall*)(void*,Vec*,const Vec*)>(base+(is120?ttr_field::get().worldPoint:0x70EC40u))(manager,&eye,
   reinterpret_cast<const Vec*>(static_cast<unsigned char*>(manager)+(is120?0x60u:0x20u)));
  auto nativeSettings=reinterpret_cast<unsigned char*(__cdecl*)()>(base+(is120?ttr_field::get().settings:0xB235u))();
  float units=*reinterpret_cast<float*>(nativeSettings+0x28);
  if(std::isfinite(units)&&units>1.f&&units<1000.f){
   if(a.sample(t.key,t.form,*world,eye,t.centre,units,GetTickCount64()))++relocations[Kind];
   ++samples[Kind];lastWorld[Kind]=a.position;world=&a.position;
  }else a.valid=false;
 }else a.valid=false;
 return reinterpret_cast<Vec*(__thiscall*)(void*,Vec*,const Vec*)>(base+(is120?ttr_field::get().trackingPoint:0x711040u))(manager,out,world);
}
template<int Kind> float* __fastcall rotation(void* manager,void*,float* out,const Matrix* world){
 auto& a=anchors[Kind];
 if(enabled&&a.valid&&a.key==targets[Kind].key){
  if(!a.rotationValid){a.rotation=*world;a.rotationValid=true;}
  world=&a.rotation;
 }
 return reinterpret_cast<float*(__thiscall*)(void*,float*,const Matrix*)>(base+(is120?ttr_field::get().trackingRotation:0x710D30u))(manager,out,world);
}
struct List {unsigned char* first;unsigned char* end;unsigned char* capacity;};
inline int __cdecl selection(List* list,unsigned selected,int* remembered){
 int index=reinterpret_cast<int(__cdecl*)(List*,unsigned,int*)>(base+0x13A4E0)(list,selected,remembered);
 static uintptr_t lastTarget=0;static int previousDirection=0;static ULONGLONG repeatAt=0;
 auto manager=static_cast<unsigned char*>(reinterpret_cast<void*(__cdecl*)()>(base+0x141CD)());
 const uintptr_t current=*reinterpret_cast<uintptr_t*>(base+0x124C014);
 if(current!=lastTarget){previousDirection=0;repeatAt=0;lastTarget=current;}
 // Native item-detail mode owns horizontal quantity/option adjustment.
 // Only the top-level loot list gains paging; vertical selection stays native.
 if(!enabled||!current||base[0x124AB5C]||manager[0xC72]||manager[0x18D8]||!list||!list->first||index<0){lootInputAt=0;previousDirection=0;return index;}
 lootInputAt=GetTickCount64();
 if(!pagingOwned){previousDirection=0;return index;}
 const float x=GetTickCount64()-rawInputAt.load()<250?rawHorizontal.load():*reinterpret_cast<float*>(manager+0x124),y=*reinterpret_cast<float*>(manager+0x128);
 if(!std::isfinite(x)||!std::isfinite(y)){previousDirection=0;return index;}
 int direction=(std::abs(x)>.65f&&std::abs(x)>std::abs(y))?(x>0?1:-1):0;
 if(!direction){if(std::abs(x)<.35f)previousDirection=0;return index;}
 auto now=GetTickCount64();if(direction==previousDirection&&now<repeatAt)return index;
 previousDirection=direction;repeatAt=now+400;
 const auto bytes=reinterpret_cast<uintptr_t>(list->end)-reinterpret_cast<uintptr_t>(list->first);
 if(bytes%160||bytes/160>100000)return index;
 const int count=int(bytes/160);if(count<=0)return index;
 auto& top=*reinterpret_cast<int*>(base+0xF7D150);
 const int newTop=std::clamp(top+direction*7,0,std::max(0,count-7));
 const int newIndex=std::clamp(index+direction*7,0,count-1);
 if(newIndex!=index){top=newTop;++pages;}
 return newIndex;
}
inline bool install(unsigned char* module,bool v120=false){
 if(base)return true;
 struct Site {unsigned rva,target;void* hook;};
 Site sites117[]={
  {0x11CAA6,0x2B85,reinterpret_cast<void*>(&target<0>)},
  {0x128893,0x2B85,reinterpret_cast<void*>(&target<1>)},
  {0x11CF57,0x2A400,reinterpret_cast<void*>(&position<0>)},
  {0x128DE2,0x2A400,reinterpret_cast<void*>(&position<1>)},
  {0x11CF7E,0x1901,reinterpret_cast<void*>(&rotation<0>)},
  {0x128E09,0x1901,reinterpret_cast<void*>(&rotation<1>)},
  {0x1276A9,0x13A4E0,reinterpret_cast<void*>(&selection)}};
 // TTR 1.2 (exact V120 digest): verified target-info and container-loot sites.
 // Native loot scrolling is left untouched on 1.2.
 Site sites120[]={
  {0x12DE46,0x302B,reinterpret_cast<void*>(&target<0>)},
  {0x13A8A3,0x302B,reinterpret_cast<void*>(&target<1>)},
  {0x12E2F7,0x3092C,reinterpret_cast<void*>(&position<0>)},
  {0x13ADF2,0x3092C,reinterpret_cast<void*>(&position<1>)},
  {0x12E31E,0x1A28,reinterpret_cast<void*>(&rotation<0>)},
  {0x13AE19,0x1A28,reinterpret_cast<void*>(&rotation<1>)}};
 // Direct calls on 1.3. Validate native bounds (cdecl, 12 bytes),
 // position and rotation (thiscall, ret 8) before changing any site.
 Site sites130[]={
  {ttr_field::revision(0x8dc9f,0x8dcef,0x8f1df),0x12f930,reinterpret_cast<void*>(&target<0>)},
  {ttr_field::revision(0x99914,0x99954,0x9ae44),0x12f930,reinterpret_cast<void*>(&target<1>)},
  {ttr_field::revision(0x8e150,0x8e1a0,0x8f690),ttr_field::revision(0x5fa370,0x600450,0x628090),reinterpret_cast<void*>(&position<0>)},
  {ttr_field::revision(0x99e71,0x99eb1,0x9b3a1),ttr_field::revision(0x5fa370,0x600450,0x628090),reinterpret_cast<void*>(&position<1>)},
  {ttr_field::revision(0x8e177,0x8e1c7,0x8f6b7),ttr_field::revision(0x5fa100,0x6001e0,0x627e20),reinterpret_cast<void*>(&rotation<0>)},
  {ttr_field::revision(0x99e9c,0x99edc,0x9b3cc),ttr_field::revision(0x5fa100,0x6001e0,0x627e20),reinterpret_cast<void*>(&rotation<1>)}};
 const Site* sites=ttr_field::is130()?sites130:v120?sites120:sites117;
 const unsigned count=v120?6u:7u;
 DWORD protections[7]{};unsigned reserved=0;
 for(unsigned i=0;i<count;++i){const auto& s=sites[i];int rel{};memcpy(&rel,module+s.rva+1,4);
  if(module[s.rva]!=0xE8||module+s.rva+5+rel!=module+s.target)return false;}
 for(unsigned i=0;i<count;++i){const auto& s=sites[i];
  if(!VirtualProtect(module+s.rva,5,PAGE_EXECUTE_READWRITE,&protections[reserved])){
   DWORD ignored;while(reserved){--reserved;VirtualProtect(module+sites[reserved].rva,5,protections[reserved],&ignored);}return false;
  }++reserved;
 }
 base=module;is120=v120;
 for(unsigned i=0;i<count;++i){const auto& s=sites[i];int rel=int(static_cast<unsigned char*>(s.hook)-(module+s.rva+5));
  memcpy(module+s.rva+1,&rel,4);FlushInstructionCache(GetCurrentProcess(),module+s.rva,5);
 }
 // Sites share memory pages. Write the complete set before restoring, then
 // unwind in reverse so the first protection saved for each page wins.
 DWORD ignored;while(reserved){--reserved;VirtualProtect(module+sites[reserved].rva,5,protections[reserved],&ignored);}
 return true;
}
}
