#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <cassert>
#include <cstring>
#include "biped_model_adapter.hpp"

// Model the x86 ARMO/ARMA common prefix with adjacent sentinels. The
// head pair must be identical after a successful or rejected model load.
int main(){
 using namespace biped_model;
 struct Sample{Biped b;unsigned char world[0x40];} value{};
 auto* form=reinterpret_cast<Form*>(&value.b);
 int refs[4]={};
 for(unsigned type:{0x18u,0x60u})for(int slot=2;slot<=4;++slot){
  memset(&value,0x65,sizeof value);
  form->type=static_cast<unsigned char>(type);
  form->id=0x53367;
  value.b.mask=(1u<<slot)|0x11600u;
  value.b.worn[0].swaps={refs,refs+1};
  value.b.worn[1].swaps={refs+2,refs+3};
  const auto original=value;
  for(int result:{1,0,-1,2}){
   int calls=0;
   int answer=fitted(form,slot,[&]{
    ++calls;
    auto expected=original;
    for(auto& worn:expected.b.worn)worn.swaps={};
    assert(!memcmp(&expected,&value,sizeof value));
    return result;
   });
   assert(answer==result&&calls==1&&!memcmp(&original,&value,sizeof value));
  }
  auto reject=[](){assert(false);return 1;};
  assert(!fitted(form,6,reject)&&!fitted(nullptr,slot,reject));
  value.b.mask=31;
  assert(!fitted(form,slot,reject));
  value.b.mask=1u<<slot;
  form->type=40;
  assert(!fitted(form,slot,reject));
  form->type=0x18;
  for(auto& worn:value.b.worn)worn.swaps={};
  assert(fitted(form,slot,[]{return 3;})==3);
 }
}
