#pragma once
#include "../scene_adapter.hpp"
namespace road_contacts {
using scene::Vec;
inline Form* owner(void* node){for(unsigned n=0;node&&n<64;n++,node=scene::parent(node))if(scene::field<unsigned>(node,0)==0x10A8F90){auto ref=scene::field<Form*>(node,0xCC);if(ref)return ref;}return nullptr;}
inline bool ray(Vec start,Vec& end,Vec& normal,Form*& ref,Form* ignore,Form* ignoreSecond){
 const unsigned char signature[]={0x55,0x8B,0xEC,0x83,0xEC,0x0C,0x89,0x4D,0xF8};if(memcmp(reinterpret_cast<void*>(0x458440),signature,sizeof signature))return false;
 auto tes=*reinterpret_cast<void**>(0x11DEA10);if(!tes)return false;auto delta=end-start;float length=scene::distance(delta,{});if(!std::isfinite(length)||length<1)return false;auto direction=delta*(1/length);
 for(unsigned i=0;i<8;i++){
  alignas(16) unsigned char data[0xB0]{};scene::field<Vec>(data,0)=start*.14287498593330383f;scene::field<Vec>(data,0x10)=end*.14287498593330383f;
  scene::field<unsigned>(data,0x24)=6;scene::field<float>(data,0x40)=1;scene::field<int>(data,0x44)=scene::field<int>(data,0x50)=-1;
  auto node=reinterpret_cast<void*(__thiscall*)(void*,void*,bool)>(0x458440)(tes,data,true);if(!node)return false;
  auto fraction=scene::field<float>(data,0x40);if(!std::isfinite(fraction)||fraction<0||fraction>1)return false;auto hit=start+(end-start)*fraction;ref=owner(node);
  if(ref!=ignore&&ref!=ignoreSecond){normal=scene::field<Vec>(data,0x30);float n=scene::distance(normal,{});normal=n>.1f?normal*(1/n):Vec{0,0,1};end=hit;return true;}
  start=hit+direction*2;if(scene::distance(start,end)<2)return false;
 }return false;
}

}
