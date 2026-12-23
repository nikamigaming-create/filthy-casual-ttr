#pragma once
#include "../build_adapter.hpp"
namespace vehicle_body {
inline bool verified(){
 auto base=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();
 const unsigned rva=build_adapter::inventory120?ttr_field::get().unpin:0x45EB30u;
 if(ttr_field::is130()){
  const unsigned char start[]={0x83,0xec,0x64,0x33,0xc9,0x57,0x8b,0x3d};
  return base&&!memcmp(base+rva,start,sizeof start)&&
      *reinterpret_cast<unsigned char**>(base+rva+8)==base+ttr_field::revision(0x1a8c8d0,0x1a92390,0x1d64a88);
 }
 const unsigned char bytes[]={0x83,0xEC,0x64,0xFF,0x74,0x24,0x68,0xE8,0x24,0xFD,0xFF,0xFF,0x8B,0xC8,0x83,0xC4};
 return base&&!memcmp(base+rva,bytes,sizeof bytes);
}
// Same remove-before-local-write path used by native skeleton restoration at
// 920E5. Remove only the mounted lower branch, never clear global pose overrides.
inline void releaseWorldOverride(void* node){
 auto base=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();
 const unsigned rva=build_adapter::inventory120?ttr_field::get().unpin:0x45EB30u;
 if(base)reinterpret_cast<void(__cdecl*)(void*)>(base+rva)(node);
}
}
