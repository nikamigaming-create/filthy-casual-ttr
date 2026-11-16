#pragma once
#include "equipment_adapter.hpp"
#include "visible_pose_contract.hpp"
#include <atomic>
#include <mutex>
// 7EB72860, final native held-root WORLD publisher 1954B0. Read-only observer:
// original fastcall child update always runs once before copied observation.
// Observe only the actual child-update branch after a successful WORLD write.
// 283BD1 is an earlier LOCAL update and is deliberately not intercepted.
// This site is verified structurally; final-eye QPC proof gates visual acceptance.
namespace pool_visible {
struct Sample {Stamp stamp{};scene::Transform pose{},leafPose{};uintptr_t leaf=0;};
inline std::mutex cacheMutex;
inline Sample cache[2];
inline std::atomic<uint64_t> epoch{1},foreignThread{0};
inline uint64_t sequences[2]{};
inline unsigned cueBase=0;inline int64_t frequency=0;
using Update=void(__fastcall*)(void*,unsigned,void*);
inline Update original=nullptr;inline bool installed=false;
inline int64_t clock(){LARGE_INTEGER value{};QueryPerformanceCounter(&value);return value.QuadPart;}
inline void reset(){std::lock_guard<std::mutex> lock(cacheMutex);epoch.fetch_add(1);cache[0]={};cache[1]={};}
inline bool eligible(unsigned slot){
 auto b=pool_equipment::module;
 constexpr unsigned flags[]={0x1416775,0x1416844},nodes[]={0x1417414,0x1416850};
 constexpr unsigned enabled[]={0x14174CD,0x141697C},render[]={0x141748E,0x14168EC};
 return b[flags[slot]]&&!*reinterpret_cast<void**>(b+nodes[slot])&&b[enabled[slot]]&&b[render[slot]];
}
inline void __fastcall observe(void* child,unsigned flags,void* updateData){
 const auto before=epoch.load();original(child,flags,updateData);
 if(!pool_equipment::onOwnerThread()){++foreignThread;return;}
 auto b=pool_equipment::module;
 if(!pool_equipment::readable(child,0x9C))return;
 auto node=scene::parent(child);if(!node)return;
 // This exact call follows a real root WORLD write and successful native
 // hand-pose retrieval; skipped native slots cannot generate a fresh sample.
 // Slots swap, so retain their actual native hand identity.
 constexpr unsigned handAt[]={0xF6B520,0x1416848},refAt[]={0x1417410,0x141684C};
 Sample pending[2];bool valid[2]{};
 for(unsigned i=0;i<2;i++){
  if(!eligible(i))continue;
  const int hand=*reinterpret_cast<int*>(b+handAt[i]);if(hand<0||hand>1)continue;
  void* ref=*reinterpret_cast<void**>(b+refAt[i]);auto item=pool_equipment::readReference(ref);
  if(!item.misc||!item.poseValid||item.baseID!=cueBase||item.root!=node)continue;
  // Our imported cue is one rigid leaf. Never publish a different child.
  if(!pool_equipment::readable(node,0xA8)||scene::field<unsigned short>(node,0xA6)!=1)continue;
  auto children=scene::field<void**>(node,0xA0);
  if(!pool_equipment::readable(children,sizeof(void*))||children[0]!=child)continue;
  Sample sample;sample.pose=item.pose;sample.leaf=reinterpret_cast<uintptr_t>(child);sample.leafPose=scene::world(child);
  if(!pool_equipment::validPose(sample.leafPose))continue;
  sample.stamp={before,0,clock(),reinterpret_cast<uintptr_t>(node),reinterpret_cast<uintptr_t>(ref),item.refID,hand};
  pending[hand]=sample;valid[hand]=true;
 }
 std::lock_guard<std::mutex> lock(cacheMutex);
 if(epoch.load()!=before)return;
 for(unsigned hand=0;hand<2;hand++)if(valid[hand]){
  pending[hand].stamp.sequence=++sequences[hand];cache[hand]=pending[hand];
 }
}
inline bool install(unsigned baseID){
 if(installed)return cueBase==baseID;
 if(!baseID||!pool_equipment::onOwnerThread())return false;
 auto b=pool_equipment::module;
 // 195CE9: mov eax,A59C60; call eax. ECX=child, EDX=0, one pushed
 // NiUpdateData pointer; caller has no ADD ESP, original pops its one arg.
 // Replace only the immediate target of this one verified native call.
 const unsigned char expected[]={0xB8,0x60,0x9C,0xA5,0x00,0xFF,0xD0};
 const unsigned char writes[]={0x0F,0x11,0x47,0x68};
 if(memcmp(b+0x195CE9,expected,sizeof expected)||memcmp(b+0x195C4B,writes,4))return false;
 LARGE_INTEGER f{};if(!QueryPerformanceFrequency(&f)||f.QuadPart<=0)return false;
 DWORD protection=0;if(!VirtualProtect(b+0x195CEA,4,PAGE_EXECUTE_READWRITE,&protection))return false;
 original=reinterpret_cast<Update>(0xA59C60);cueBase=baseID;frequency=f.QuadPart;
 auto target=reinterpret_cast<uintptr_t>(&observe);static_assert(sizeof target==4);
 memcpy(b+0x195CEA,&target,4);FlushInstructionCache(GetCurrentProcess(),b+0x195CE9,7);
 DWORD ignored=0;VirtualProtect(b+0x195CEA,4,protection,&ignored);installed=true;return true;
}
inline bool read(const pool_equipment::Slot& slot,Sample& out){
 if(!installed||!slot.active||slot.hand<0||slot.hand>1)return false;
 {std::lock_guard<std::mutex> lock(cacheMutex);out=cache[slot.hand];}
 const auto& stamp=out.stamp;
 return stamp.epoch==epoch.load()&&stamp.root==reinterpret_cast<uintptr_t>(slot.root)&&
  stamp.reference==reinterpret_cast<uintptr_t>(slot.reference)&&stamp.refID==slot.refID&&
  stamp.hand==slot.hand&&fresh(stamp,clock(),frequency)&&pool_equipment::validPose(out.pose);
}
}
