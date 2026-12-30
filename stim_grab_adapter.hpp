#pragma once
// Per-hand Live-Stim circle, after TTWVR has done its own spatial test,
// control remapping, occupancy checks and grip debounce. Never change the
// global Stimpak count helper, the holster layout or the user's settings.
namespace stim_grab {
inline volatile LONG routeRobot=0,request=-1;
inline unsigned char* originalCount=nullptr;
inline void enable(bool value){
 InterlockedExchange(&routeRobot,value?1:0);
 if(!value)InterlockedExchange(&request,-1);
}
inline int take(){return int(InterlockedExchange(&request,-1));}

// Original is int __cdecl(PlayerCharacter*). ESI is the accepted hand,
// EDI the player. Keep the original caller's stack cleanup in both cases.
// A zero result suppresses the injector and retains the short native tap.
__declspec(naked) inline int __cdecl route(void*){
 __asm {
  cmp dword ptr [routeRobot],0
  je passThrough
  mov eax,esi
  xchg eax,dword ptr [request]
  xor eax,eax
  ret
 passThrough:
  jmp dword ptr [originalCount]
 }
}
inline const char* install(){
 if(originalCount)return "active";
 auto base=build_adapter::inventory120;
 if(!base||!ttr_field::is130())return "unsupported";
 const auto build=build_adapter::identifyTTWVR(reinterpret_cast<HMODULE>(base));
 if(!build_adapter::selected13(build))
  return "unknown hash";
 auto site=base+ttr_field::revision(0x2fd3fd,0x2ff2bd,0x30166d);
 auto count=base+ttr_field::revision(0xab5b0,0xab5f0,0xacae0);
 auto latch=base+ttr_field::revision(0x1a8a814,0x1a902d4,0x1d629cc);
 auto operand=[](unsigned char* p){unsigned char* value;memcpy(&value,p,4);return value;};
 auto destination=[](unsigned char* p){int d;memcpy(&d,p+1,4);return p+5+d;};
 constexpr unsigned char hit[]={0x76,0x7d};
 constexpr unsigned char setup[]={0x57,0xc6,0x86};
 constexpr unsigned char cleanup[]={0x83,0xc4,4,0x85,0xc0,0x7f,0x17};
 constexpr unsigned char entry[]={0x83,0x7c,0x24,4,0,0x74,0x1e};
 if(memcmp(site-0x87,hit,sizeof hit)||memcmp(site-8,setup,sizeof setup)||
    operand(site-5)!=latch||site[-1]!=1||site[0]!=0xe8||destination(site)!=count||
    memcmp(site+5,cleanup,sizeof cleanup)||memcmp(count,entry,sizeof entry)||
    count[0x24]!=0xc3||count[0x27]!=0xc3)return "circle ABI mismatch";
 DWORD old=0;
 if(!VirtualProtect(site,5,PAGE_EXECUTE_READWRITE,&old))return "circle protection failed";
 originalCount=count;
 const auto disp=reinterpret_cast<uintptr_t>(&route)-reinterpret_cast<uintptr_t>(site+5);
 static_assert(sizeof(disp)==4);
 memcpy(site+1,&disp,4);
 FlushInstructionCache(GetCurrentProcess(),site,5);
 DWORD unused;VirtualProtect(site,5,old,&unused);
 return "native Live-Stim circle";
}
}
