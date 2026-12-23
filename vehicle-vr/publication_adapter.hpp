#pragma once
#include "../build_adapter.hpp"
#include "../native_pose_dispatch.hpp"
// Exact 119A085A host only. Native camera/pose publication is cdecl(void):
// RVA 3F52D0 has a six-byte relocatable prologue; 3F5893 reads player+680.
// No instruction is patched until both the file hash and byte guards match.
namespace vehicle_publication {
using Contact=void(__cdecl*)(void*,void*,bool,void*);
using ContactObserver=void(*)(void*);
inline Contact originalContact=nullptr;inline ContactObserver beforeContact=nullptr;
inline void __cdecl contacts(void* actor,void* opaque,bool enabled,void* extra){if(beforeContact)beforeContact(actor);originalContact(actor,opaque,enabled,extra);}
using Callback=void(*)();
using Origin=scene::Vec*(__cdecl*)(scene::Vec*,void*,const scene::Vec*);
using Finalize=void(__cdecl*)(void*,unsigned);
using FinalAnchor=void(*)(void*);
using Anchor=bool(*)(void*,scene::Vec&);
using Body=void(__cdecl*)(void*,void*,const void*);
using BodyObserver=void(*)(void*,void*,bool);
inline Body originalBody=nullptr;inline BodyObserver observeBody=nullptr;
inline void __cdecl body(void* actor,void* root,const void* head){
 if(observeBody)observeBody(actor,root,false);
 originalBody(actor,root,head);
 if(observeBody)observeBody(actor,root,true);
}
inline Callback before=nullptr,after=nullptr;
inline Origin originalOrigin=nullptr;inline Finalize originalFinalize=nullptr;inline FinalAnchor finalAnchor=nullptr;
inline Anchor anchor=nullptr;
inline scene::Vec* __cdecl origin(scene::Vec* out,void* actor,const scene::Vec* camera){
 auto result=originalOrigin(out,actor,camera);if(anchor)anchor(actor,*result);return result;
}
inline thread_local unsigned nesting=0;
// In 1.3 both native origin paths now converge on the same stack Vec.
// EDI is the actor and the displaced six-byte LEA publishes the result in
// EAX. Keep the native calculation, including the invalid-position path.
inline void __cdecl seatOrigin130(void* actor,scene::Vec* out){
 if(nesting==1&&anchor)anchor(actor,*out);
}
__declspec(naked) inline void origin130(){
 __asm {
  pushfd
  push ecx
  push edx
  lea eax, [ebp-62Ch]
  push eax
  push edi
  call seatOrigin130
  add esp, 8
  pop edx
  pop ecx
  popfd
  lea eax, [ebp-62Ch]
  ret
 }
}
inline void __cdecl finalize(void* manager,unsigned mode){
 originalFinalize(manager,mode);if(nesting==1&&finalAnchor)finalAnchor(manager);
}
inline bool install(Callback begin,Callback finish,Anchor source,FinalAnchor completed,BodyObserver observer,ContactObserver contactObserver){
 static bool subscribed=false;if(subscribed)return true;
 auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();if(!b)return false;
 const bool v120=build_adapter::inventory120!=nullptr;
 const unsigned flagsRva=v120?ttr_field::get().frameFlags:0x4691D7u;
 const bool v130=ttr_field::is130();
 const unsigned originSite=v130?ttr_field::revision(0x30FD07u,0x311c17u,0x313fd7u):v120?0x4B1DF9u:0x4693BFu,originTarget=v120?0x4BAED0u:0x471F20u;
 const unsigned finalSite=v120?ttr_field::get().finalSite:0x46A439u,finalTarget=v120?ttr_field::get().finalize:0x46E9D0u;
 const unsigned bodySite=v120?ttr_field::get().bodySite:0x46B28Cu,bodyThunk=v120?0x264A9u:0x21512u,bodyTarget=v120?ttr_field::get().body:0x6B2F0u;
 const unsigned contactSite=v120?0x4B3B3Bu:0x46AE39u,contactThunk=v120?0x24181u:0x1F6F9u,contactTarget=v120?0x17C760u:0x168FF0u;
 const unsigned char flags[]={0x0F,0xB6,0x87,0x80,0x06,0x00,0x00};
 if(memcmp(b+flagsRva,flags,7))return false;
 if(v130){
  const unsigned char join[]={0x83,0xc4,0x18,0x8d,0x85,0xd4,0xf9,0xff,0xff,0xc6,0x85,0x9b,0xfa,0xff,0xff,1,0xf3,0x0f,0x7e,0x00,0x8b,0x40,8};
  if(memcmp(b+originSite-3,join,sizeof join))return false;
  const unsigned char clean8[]={0x83,0xc4,8},clean12[]={0x83,0xc4,12};
  if(memcmp(b+finalSite+5,clean8,3)||memcmp(b+bodySite+5,clean12,3))return false;
 }else if(b[originSite]!=0xE8||b+originSite+5+*reinterpret_cast<int*>(b+originSite+1)!=b+originTarget)return false;
 if(b[finalSite]!=0xE8||b+finalSite+5+*reinterpret_cast<int*>(b+finalSite+1)!=b+finalTarget)return false;
 if(b[bodySite]!=0xE8||b+bodySite+5+*reinterpret_cast<int*>(b+bodySite+1)!=b+(v130?bodyTarget:bodyThunk))return false;
 if(!v130&&(b[bodyThunk]!=0xE9||b+bodyThunk+5+*reinterpret_cast<int*>(b+bodyThunk+1)!=b+bodyTarget))return false;
 if(!v120){
  if(b[contactSite]!=0xE8||b+contactSite+5+*reinterpret_cast<int*>(b+contactSite+1)!=b+contactThunk)return false;
  if(b[contactThunk]!=0xE9||b+contactThunk+5+*reinterpret_cast<int*>(b+contactThunk+1)!=b+contactTarget)return false;
 }
 struct Site{unsigned rva,length;unsigned char opcode;void* target;DWORD old;};
 Site sites[]={{originSite,5,0xE8,reinterpret_cast<void*>(&origin),0},{finalSite,5,0xE8,reinterpret_cast<void*>(&finalize),0},{bodySite,5,0xE8,reinterpret_cast<void*>(&body),0},{contactSite,5,0xE8,reinterpret_cast<void*>(&contacts),0}};
 if(v130)sites[0]={originSite,6,0xE8,reinterpret_cast<void*>(&origin130),0};
 const unsigned siteCount=v120?3u:4u;
 unsigned prepared=0;for(;prepared<siteCount;prepared++)if(!VirtualProtect(b+sites[prepared].rva,sites[prepared].length,PAGE_EXECUTE_READWRITE,&sites[prepared].old))break;
 if(prepared!=siteCount){for(int i=int(prepared)-1;i>=0;i--){DWORD unused;VirtualProtect(b+sites[i].rva,sites[i].length,sites[i].old,&unused);}return false;}
 subscribed=native_pose_dispatch::subscribe([](){++nesting;if(before)before();},[](bool completed){if(completed&&after)after();--nesting;});
 if(!subscribed){for(int i=int(siteCount)-1;i>=0;i--){DWORD unused;VirtualProtect(b+sites[i].rva,sites[i].length,sites[i].old,&unused);}return false;}
 originalContact=v120?nullptr:reinterpret_cast<Contact>(b+contactTarget);beforeContact=v120?nullptr:contactObserver;
 originalBody=reinterpret_cast<Body>(b+bodyTarget);observeBody=observer;
 before=begin;after=finish;anchor=source;finalAnchor=completed;
 originalOrigin=v130?nullptr:reinterpret_cast<Origin>(b+originTarget);originalFinalize=reinterpret_cast<Finalize>(b+finalTarget);
 for(unsigned i=0;i<siteCount;i++){auto& site=sites[i];b[site.rva]=site.opcode;*reinterpret_cast<int*>(b+site.rva+1)=int(reinterpret_cast<unsigned char*>(site.target)-(b+site.rva+5));if(site.length==6)b[site.rva+5]=0x90;FlushInstructionCache(GetCurrentProcess(),b+site.rva,site.length);}
 // Final-anchor and contact calls share a code page. Write all sites first,
 // then unwind protection changes in reverse so the original RX wins.
 for(int i=int(siteCount)-1;i>=0;i--){DWORD unused;VirtualProtect(b+sites[i].rva,sites[i].length,sites[i].old,&unused);}
 return true;
}
}
