#pragma once
#include "equipment_adapter.hpp"
#include "visible_pose_contract.hpp"
#include <atomic>
#include <mutex>
// 119A085A, final native held-root WORLD publisher. Read-only observer:
// original fastcall child update always runs once before copied observation.
// Observe only the actual child-update branch after a successful WORLD write.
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
 auto b=pool_equipment::module;const bool v120=pool_equipment::is120;
 const unsigned flags[]={v120?ttr_field::get().firstHeld:0x1538805u,v120?ttr_field::get().secondHeld:0x15388D4u};
 const unsigned nodes[]={v120?ttr_field::get().firstNode:0x15395E4u,v120?ttr_field::get().secondNode:0x15388E0u};
 const unsigned enabled[]={ttr_field::is130()?ttr_field::revision(0x166887Au,0x166e33au,0x19389bau):v120?0x182D8A5u:0x153969Du,ttr_field::is130()?ttr_field::revision(0x1667BF4u,0x166d6b4u,0x1937d34u):v120?0x182CC14u:0x1538A0Cu};
 const unsigned render[]={v120?ttr_field::get().hasRoot:0x153965Eu,ttr_field::is130()?ttr_field::revision(0x1667B64u,0x166d624u,0x1937ca4u):v120?0x182CB84u:0x153897Cu};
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
 const bool v120=pool_equipment::is120;
 const unsigned handAt[]={v120?ttr_field::get().firstHand:0x1035E60u,v120?ttr_field::get().secondHand:0x15388D8u};
 const unsigned refAt[]={v120?ttr_field::get().firstRef:0x15395E0u,v120?ttr_field::get().secondRef:0x15388DCu};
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
 auto b=pool_equipment::module;const bool v120=pool_equipment::is120;
 const unsigned callRva=ttr_field::is130()?ttr_field::revision(0x11B5F9u,0x11B5F9u,0x11cb69u):v120?0x60EB79u:0x1B3D89u,writesRva=ttr_field::is130()?ttr_field::revision(0x11B55Bu,0x11B55Bu,0x11cacbu):v120?0x60EADBu:0x1B3CEBu;
 const unsigned char expected[]={0xB8,0x60,0x9C,0xA5,0x00,0xFF,0xD0};
 const unsigned char writes[]={0x0F,0x11,0x47,0x68};
 if(memcmp(b+callRva,expected,sizeof expected)||memcmp(b+writesRva,writes,4))return false;
 LARGE_INTEGER f{};if(!QueryPerformanceFrequency(&f)||f.QuadPart<=0)return false;
 DWORD protection=0;if(!VirtualProtect(b+callRva+1,4,PAGE_EXECUTE_READWRITE,&protection))return false;
 original=reinterpret_cast<Update>(0xA59C60);cueBase=baseID;frequency=f.QuadPart;
 auto target=reinterpret_cast<uintptr_t>(&observe);static_assert(sizeof target==4);
 memcpy(b+callRva+1,&target,4);FlushInstructionCache(GetCurrentProcess(),b+callRva,7);
 DWORD ignored=0;VirtualProtect(b+callRva+1,4,protection,&ignored);installed=true;return true;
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
