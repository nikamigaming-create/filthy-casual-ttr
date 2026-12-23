#pragma once
#include "build_adapter.hpp"
#include "nvse_api.hpp"

// FalloutNV 1.4.0.525 x86. TESObjectARMO and TESObjectARMA have the
// same TESBipedModelForm at +70. xNVSE and JIP GameForms.h agree on
// both worn TESModelTextureSwap entries and their intrusive list heads.
// Never traverse, allocate or free a list node or change a texture form.
namespace biped_model {
struct Head {void* value;void* next;};
struct Worn {unsigned char model[0x18];Head swaps;};
struct Biped {
 unsigned char prefix[0x74];
 unsigned mask;
 unsigned flags;
 Worn worn[2];
};
static_assert(sizeof(void*)==4&&sizeof(Worn)==0x20);
static_assert(offsetof(Biped,worn)==0x7c&&offsetof(Worn,swaps)==0x18);
inline bool supported(){
 if(!ttr_field::is130()||!build_adapter::inventory120)return false;
 auto module=reinterpret_cast<HMODULE>(build_adapter::inventory120);
 if(!build_adapter::selected13(build_adapter::identifyTTWVR(module)))return false;
 constexpr unsigned char expected[]={0x51,0x8c,0x87,0xf5,0x8a,0x6c,0x4d,0x98,0x26,0xe9,0xef,0x8f,0xbb,0x7f,0x42,0x13,
                                    0x88,0x2f,0xa7,0x08,0x22,0x67,0x56,0x10,0xd4,0x5a,0xea,0x24,0x64,0x50,0x2a,0x57};
 unsigned char digest[32]{};
 return build_adapter::moduleDigest(GetModuleHandleW(nullptr),digest)&&!memcmp(digest,expected,sizeof digest);
}

// The game applies MODS / MO3S by shape index, even when the fitted
// mesh carries a different material and UV layout. Exclude both worn
// lists for exactly the synchronous player reload (female models may
// fall back to male). Keep the world models and the ARMA list intact.
template<class Fn> int fitted(Form* form,int slot,Fn reload){
 if(!form||!form->id||(form->type!=0x18&&form->type!=0x60)||slot<2||slot>4)return 0;
 auto& biped=*reinterpret_cast<Biped*>(form);
 if((biped.mask&31)!=(1u<<slot))return 0;
 auto& male=biped.worn[0].swaps;
 auto& female=biped.worn[1].swaps;
 if(!male.value&&!female.value)return reload();
 const Head m=male,f=female;
 int result=0;
 __try {
  male={};female={};
  result=reload();
 } __finally {
  male=m;female=f;
 }
 return result;
}
}
