#pragma once
#include <windows.h>
#include <bcrypt.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include "ttr_gameplay_adapter.hpp"
#pragma comment(lib,"bcrypt.lib")
// Exact TTR 1.1.7 adapters. Unknown builds keep their original behavior.
namespace build_adapter {
enum class TtrBuild { Unknown, V117, V118, V119, V120, V130, V130h4, V131 };
inline void freeGameString(void* p) {
 // FalloutNV 1.4.0.525, runtime 040020D0; xNVSE GameAPI.cpp FormHeap_Free.
 reinterpret_cast<void(__cdecl*)(void*)>(0x401030)(p);
}
inline bool moduleDigest(HMODULE m,unsigned char (&digest)[32]) {
 if(!m)return false;
 wchar_t path[MAX_PATH];DWORD length=GetModuleFileNameW(m,path,MAX_PATH);
 if(!length||length>=MAX_PATH)return false;
 FILE* f=nullptr;if(_wfopen_s(&f,path,L"rb"))return false;
 BCRYPT_ALG_HANDLE alg=nullptr;BCRYPT_HASH_HANDLE hash=nullptr;
 DWORD objectSize=0,got=0;
 bool ok=BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)>=0;
 if(ok)ok=BCryptGetProperty(alg,BCRYPT_OBJECT_LENGTH,(PUCHAR)&objectSize,sizeof(objectSize),&got,0)>=0;
 std::vector<unsigned char> object(objectSize),buf(65536);
 if(ok)ok=BCryptCreateHash(alg,&hash,object.data(),objectSize,nullptr,0,0)>=0;
 size_t n;while(ok&&(n=fread(buf.data(),1,buf.size(),f))>0)ok=BCryptHashData(hash,buf.data(),static_cast<ULONG>(n),0)>=0;
 if(ferror(f))ok=false;fclose(f);
 if(ok)ok=BCryptFinishHash(hash,digest,sizeof(digest),0)>=0;
 if(hash)BCryptDestroyHash(hash);if(alg)BCryptCloseAlgorithmProvider(alg,0);
 return ok;
}
// A part that cannot work here, in the flat game or beside a TTWVR it does not know, does nothing. Its
// NVSEPlugin_Load still says yes: xNVSE has counted it by then, so after a refusal the plugin numbers
// are wrong for everyone after it, and JIP LN and JohnnyGuitar stop the start with a message.
inline bool headsetLoaded(){return GetModuleHandleW(L"TTWVR.dll")!=nullptr;}
inline TtrBuild identifyTTWVR(HMODULE m) {
 unsigned char digest[32]{};
 if(!moduleDigest(m,digest))return TtrBuild::Unknown;
 constexpr unsigned char v117[32]={0x11,0x9A,0x08,0x5A,0x5B,0x01,0x01,0xF0,0x61,0x8B,0x8E,0x07,0x6A,0x42,0x1B,0x4B,0x89,0xE3,0x0D,0x72,0xD9,0xB6,0xEA,0xE8,0x74,0xF4,0xE5,0xAF,0x7B,0xD3,0xFB,0x27};
 constexpr unsigned char v118[32]={0x34,0xA4,0xE6,0x92,0x92,0x7E,0x33,0x1E,0x31,0x7B,0xE9,0x93,0xE5,0xA7,0x3C,0x17,0x69,0x56,0x34,0xA5,0x44,0x2E,0x7F,0x85,0xBD,0x9B,0x3C,0xE5,0x47,0xC7,0xFF,0x0D};
 if(!memcmp(digest,v117,sizeof digest))return TtrBuild::V117;
 if(!memcmp(digest,v118,sizeof digest))return TtrBuild::V118;
 constexpr unsigned char v119[32]={0x1C,0xFF,0xC5,0xD2,0x38,0x7D,0x97,0x45,0xCF,0xB5,0xFD,0x52,0x51,0x20,0x71,0xBB,0x5B,0x58,0x53,0x3E,0x39,0xBE,0x7D,0x79,0xCA,0x3A,0x58,0x13,0xD8,0x76,0x62,0x4D};
 if(!memcmp(digest,v119,sizeof digest))return TtrBuild::V119;
 constexpr unsigned char v120[32]={0x31,0x62,0x52,0x12,0xd1,0xd9,0xe9,0xa7,0x0f,0x42,0x7d,0x18,0x43,0x5b,0xdc,0x1c,0xf3,0x8b,0x7f,0x7c,0x6c,0x50,0x79,0x79,0x5f,0x9b,0x21,0xb3,0xfd,0xfc,0x69,0x50};
 if(!memcmp(digest,v120,sizeof digest))return TtrBuild::V120;
 constexpr unsigned char v130[32]={0xf8,0xd6,0xf2,0xf7,0xbe,0x58,0xe6,0x04,0xb3,0x33,0x2c,0x23,0x2a,0xcc,0x2d,0x03,0x12,0x01,0xde,0xc7,0xa3,0x8b,0x6f,0x54,0x66,0xe4,0xbc,0x4f,0x05,0x0d,0xcc,0x08};
 if(!memcmp(digest,v130,sizeof digest))return TtrBuild::V130;
 constexpr unsigned char h4[32]={0x06,0x98,0x7f,0x46,0x5a,0x10,0x3d,0xec,0xe6,0xea,0x66,0x64,0xd0,0xe2,0x88,0x8d,0xf1,0x81,0x8a,0xe4,0xf8,0xec,0x6a,0x04,0x21,0x22,0xd2,0x17,0xc1,0x32,0x82,0x0b};
 if(!memcmp(digest,h4,sizeof digest))return TtrBuild::V130h4;
 constexpr unsigned char v131[32]={0x08,0xd0,0x48,0x24,0xc5,0x5b,0xe2,0x65,0xf0,0xcc,0x06,0x21,0x80,0xd0,0xe3,0x12,0x1e,0x2d,0x31,0x28,0x26,0x58,0x8b,0x35,0x71,0x1b,0x3c,0x58,0xde,0xff,0x79,0x08};
 if(!memcmp(digest,v131,sizeof digest))return TtrBuild::V131;
 return TtrBuild::Unknown;
}
inline bool verifiedTTWVR(HMODULE m) {return identifyTTWVR(m)==TtrBuild::V117;}
inline const char* testDisableUpscaler() {
 char flag[8]{};if(!GetEnvironmentVariableA("SC_TEST_NO_UPSCALER",flag,sizeof(flag))||strcmp(flag,"1"))return "not requested";
 auto m=GetModuleHandleW(L"TTWVR.dll");if(!m||!verifiedTTWVR(m))return "refused build mismatch";
 struct Entry{const char* section;const char* key;const char* value;};
 auto e=reinterpret_cast<Entry*>(reinterpret_cast<unsigned char*>(m)+0x8FA18C);
 if(strcmp(e->section,"DLSS")||strcmp(e->key,"bEnabled")||strcmp(e->value,"1"))return "refused table mismatch";
 static const char off[]="0";DWORD old=0;if(!VirtualProtect(&e->value,4,PAGE_READWRITE,&old))return "protection failed";
 InterlockedExchangePointer((void* volatile*)(void*)&e->value,const_cast<char*>(off));DWORD unused;VirtualProtect(&e->value,4,old,&unused);
 return "DLSS bEnabled=0 (test only)";
}
// In 1.3 the call targets are direct. Check their native callers, x86
// caller cleanup, swap/tail-call picker and selected-hand data operands.
// The getter and picker can be called without touching an unavailable slot.
inline bool is13(TtrBuild id){return id==TtrBuild::V130||id==TtrBuild::V130h4||id==TtrBuild::V131;}
inline const ttr_field::Layout& layout13(TtrBuild id){
 return id==TtrBuild::V131?ttr_field::v131:id==TtrBuild::V130h4?ttr_field::v130h4:ttr_field::v130;
}
inline bool selected13(TtrBuild id){return is13(id)&&ttr_field::selected==&layout13(id);}
inline bool fieldBuild(TtrBuild id){return id==TtrBuild::V120||is13(id);}
inline bool checkInventory130(unsigned char* b,TtrBuild build){
 auto& x=layout13(build);
 auto site=[build](unsigned h2,unsigned h4,unsigned v131){
  return build==TtrBuild::V131?v131:build==TtrBuild::V130h4?h4:h2;
 };
 auto branch=[&](unsigned a,unsigned target,unsigned char opcode=0xe8){
  int d;memcpy(&d,b+a+1,4);
  return b[a]==opcode&&a+5+d==target;
 };
 auto ref=[&](unsigned a,unsigned target){
  unsigned char* p;memcpy(&p,b+a,4);return p==b+target;
 };
 auto cleanup=[&](unsigned a,unsigned n){return b[a]==0x83&&b[a+1]==0xc4&&b[a+2]==n;};
 const unsigned char getter[]={0x0f,0x49,0xc1,0xc3};
 const unsigned char select[]={0x53,0x56,0x8b,0x74,0x24,0x0c,0x57,0x83,0xfe,0x01};
 const unsigned char cancel[]={0x56,0x8b,0x35};
 const unsigned char swap[]={0x81,0xec,0xcc,0,0,0,0x56,0x57};
 const unsigned char manual[]={0x88,0x87,0xd8,0x04,0,0};
 return branch(site(0x3046c4,0x306584,0x308934),x.drawHand)&&ref(x.drawHand+2,x.drawIndex)&&ref(x.drawHand+9,x.activeIndex)&&
  !memcmp(b+x.drawHand+13,getter,sizeof getter)&&branch(site(0xeaa20,0xeaa70,0xebfb0),x.stim)&&cleanup(site(0xeaa25,0xeaa75,0xebfb5),4)&&
  !memcmp(b+x.stim,select,sizeof select)&&ref(x.stim+14,x.stimHand)&&
  branch(site(0x2fd6a6,0x2ff566,0x301916),x.cancelStim)&&cleanup(site(0x2fd6ab,0x2ff56b,0x30191b),8)&&!memcmp(b+x.cancelStim,cancel,sizeof cancel)&&
  ref(x.cancelStim+3,x.stimHand)&&branch(site(0x11df32,0x11df32,0x11f4a2),x.grab)&&ref(x.grab+2,x.firstHeld)&&ref(x.grab+11,x.secondHeld)&&
  branch(x.grab+18,x.swapHands)&&branch(x.grab+23,site(0x136d70,0x136d70,0x1382d0),0xe9)&&branch(site(0x13c322,0x13c322,0x13d882),site(0x136d70,0x136d70,0x1382d0))&&cleanup(site(0x13c327,0x13c327,0x13d887),16)&&
  branch(site(0x12ff46,0x12ff46,0x1314a6),x.release)&&cleanup(site(0x12ff4b,0x12ff4b,0x1314ab),4)&&branch(site(0x12ff57,0x12ff57,0x1314b7),x.swapHands)&&
  !memcmp(b+x.swapHands,swap,sizeof swap)&&branch(site(0x12ff6d,0x12ff6d,0x1314cd),x.cancelPull)&&
  branch(site(0x17ed33,0x1807e3,0x181da3),x.drawWeapon)&&cleanup(site(0x17ed38,0x1807e8,0x181da8),8)&&ref(site(0x17ed0c,0x1807bc,0x181d7c),x.drawSource)&&ref(site(0x17ed3d,0x1807ed,0x181dad),x.drawIndex)&&
  ref(site(0x17ed45,0x1807f5,0x181db5),x.drawTimer)&&ref(site(0x17ed53,0x180803,0x181dc3),x.drawStarted)&&ref(site(0x17ed5a,0x18080a,0x181dca),x.drawDistance)&&ref(site(0x17ed64,0x180814,0x181dd4),x.drawTarget)&&
  ref(site(0x163fd3,0x165ad3,0x167053),x.offHand)&&ref(site(0x458a9,0x458c9,0x45b09),x.settingsData)&&!memcmp(b+site(0x4a51b,0x4a56b,0x4a77b),manual,sizeof manual);
}
// This historical name is the common validated inventory base for both
// field releases. No 1.1.x path is enabled by a 1.2 or 1.3 image.
inline unsigned char* inventory120=nullptr;
inline bool enableInventory120(HMODULE host){
 const auto build=identifyTTWVR(host);
 if(!fieldBuild(build))return false;
 auto b=reinterpret_cast<unsigned char*>(host);
 if(is13(build)){
  if(!checkInventory130(b,build))return false;
  ttr_field::selected=&layout13(build);
  inventory120=b;return true;
 }
 auto call=[&](unsigned site,unsigned target){int d;memcpy(&d,b+site+1,4);return b[site]==0xe8&&site+5+d==target;};
 const unsigned char pick[]={0xe8,0x4b,0xe2,0xfd,0xff,0x84,0xc0,0x75,0x03,0x33,0xc0,0xc3};
 // Native quick-select takes one hand index, returns AL. The native
 // cancellation path takes player and reason. Both are caller-cleaned.
 const unsigned char select[]={0x53,0x56,0x8b,0x74,0x24,0x0c,0x57,0x83,0xfe,0x01};
 const unsigned char cancel[]={0x56,0x8b,0x35};
 // Read-only native pending/active hand getter. Verify both relocated
 // operands and the branchless result selection before calling it.
 auto getter=b+0x25b3d0;
 const unsigned char choose[]={0x0f,0x49,0xc1,0xc3};
 int jump;memcpy(&jump,b+0x2fe6a,4);
 if(!call(0x4a1c91,0x2fe69)||b[0x2fe69]!=0xe9||0x2fe6e + jump!=0x25b3d0||
    getter[0]!=0x8b||getter[1]!=0x0d||*reinterpret_cast<unsigned char**>(getter+2)!=b+0x132affc||
    getter[6]!=0x85||getter[7]!=0xc9||getter[8]!=0xa1||
    *reinterpret_cast<unsigned char**>(getter+9)!=b+0x132b140||memcmp(getter+13,choose,sizeof(choose)))return false;
 if(!call(0x19d11a,0x13106)||b[0x13106]!=0xe9||!call(0x496150,0x4955c0)||
    memcmp(b+0x495930,select,sizeof(select))||memcmp(b+0x4955c0,cancel,sizeof(cancel)))return false;
 if(memcmp(b+0x204330,pick,sizeof(pick))||!call(0x1f80b6,0x65bf20)||!call(0x1f80c7,0x1fc3e0)||
    !call(0x1f80dd,0x474a00)||!call(0x25a21a,0x1586b)||b[0x1586b]!=0xe9)return false;
 ttr_field::selected=&ttr_field::v120;inventory120=b;return true;
}
inline int readerDrawHand120(){
 if(!inventory120)return -1;
 auto value=reinterpret_cast<int(__cdecl*)()>(inventory120+ttr_field::get().drawHand)();
 return unsigned(value)<2?value:-1;
}
inline const char* requestHandDraw(int hand=1) {
 if(auto b=inventory120){
  *reinterpret_cast<void**>(b+ttr_field::get().drawSource)=nullptr;
  reinterpret_cast<void(__cdecl*)(bool,const char*)>(b+ttr_field::get().drawWeapon)(hand==0,"Filthy weapon wheel");
  *reinterpret_cast<ULONGLONG*>(b+ttr_field::get().drawTimer)=GetTickCount64();
  *reinterpret_cast<int*>(b+ttr_field::get().drawIndex)=hand;b[ttr_field::get().drawStarted]=0;
  *reinterpret_cast<float*>(b+ttr_field::get().drawDistance)=0;*reinterpret_cast<void**>(b+ttr_field::get().drawTarget)=nullptr;
  return "native 1.2 hand draw armed";
 }
 auto m=GetModuleHandleW(L"TTWVR.dll");
 static HMODULE verified=nullptr;
 if(!m)return "refused module absent";
 if(verified!=m){if(!verifiedTTWVR(m))return "refused build mismatch";verified=m;}
 auto b=reinterpret_cast<unsigned char*>(m);
 // Verified original holster draw transition, RVA 1ED055..1ED0A6:
 // clear the released-weapon latch, choose the requested hand convention,
 // set draw timestamp/pending hand, and reset release timeout.
 *reinterpret_cast<void**>(b+0x1614B3C)=nullptr;
 reinterpret_cast<void(__cdecl*)(bool,const char*)>(b+0x219940)(hand==0,"SeatedControls selection");
 *reinterpret_cast<ULONGLONG*>(b+0x1614B48)=GetTickCount64();
 *reinterpret_cast<int*>(b+0x1038D74)=hand;
 *reinterpret_cast<unsigned char*>(b+0x1614B29)=0;
 *reinterpret_cast<float*>(b+0x1614B58)=0;
 *reinterpret_cast<void**>(b+0x1614B68)=nullptr; // Native default draw transition202894.
 return "hand draw armed";
}
// Native held-item entry points for the exact hash above. These execute on the
// game's main thread. The selector does not clone aid meshes or consume items.
inline unsigned char* heldModule() {
 auto m=GetModuleHandleW(L"TTWVR.dll");if(!m)return nullptr;
 static const HMODULE verified=verifiedTTWVR(m)?m:nullptr;
 return verified==m?reinterpret_cast<unsigned char*>(m):nullptr;
}
inline bool temporalEyeCopyActive() {
 auto b=heldModule();if(!b)return false;
 // TTR 1.1.7: this byte is set after the first successful temporal eye
 // copy and cleared by the native upscaler setup/reset function.
 const unsigned char copied[]={0xc6,0x05};
 if(memcmp(b+0x5AF67B,copied,sizeof(copied))||b[0x5AF681]!=1||
    *reinterpret_cast<unsigned char**>(b+0x5AF67D)!=b+0x1B771B0)return false;
 return b[0x1B771B0]!=0;
}
inline void* grabbedItem() {
 if(auto b=inventory120){
  if(b[ttr_field::get().secondHeld]&&*reinterpret_cast<int*>(b+ttr_field::get().secondHand)==1)return *reinterpret_cast<void**>(b+ttr_field::get().secondRef);
  return b[ttr_field::get().firstHeld]?*reinterpret_cast<void**>(b+ttr_field::get().firstRef):nullptr;
 }
 auto b=heldModule();if(!b)return nullptr;
 if(b[0x15388D4]&&*reinterpret_cast<int*>(b+0x15388D8)==1)return *reinterpret_cast<void**>(b+0x15388DC);
 return b[0x1538805]?*reinterpret_cast<void**>(b+0x15395E0):nullptr;
}
inline void ignoreSyntheticBookSlotHold(int hand) {
 // A wheel-drawn weapon must remain squeezed until the real hand takes over.
 // In TTR 1.1.7 the same action advances a per-hand holster edit timer. Only
 // discard elapsed time from our synthetic book hold, before a drag has begun.
 // A real press starts its own native timer; the other hand is independent.
 auto b=heldModule();if(!b||unsigned(hand)>1)return;
 const unsigned char storeElapsed[]={0xf3,0x0f,0x11,0x47,0xf8};
 if(memcmp(b+0x224f38,storeElapsed,sizeof storeElapsed))return;
 auto slot=b+0x1038e4c+16*hand;
 if(*reinterpret_cast<int*>(slot)>=0&&!slot[8])*reinterpret_cast<float*>(slot+4)=0.f;
}
inline int grabbedHand() {
 if(auto b=inventory120){if(b[ttr_field::get().secondHeld]&&*reinterpret_cast<int*>(b+ttr_field::get().secondHand)==1)return 1;return b[ttr_field::get().firstHeld]?*reinterpret_cast<int*>(b+ttr_field::get().firstHand):-1;}
 auto b=heldModule();if(!b)return -1;if(b[0x15388D4]&&*reinterpret_cast<int*>(b+0x15388D8)==1)return 1;return b[0x1538805]?*reinterpret_cast<int*>(b+0x1035E60):-1;}
inline int stimHand() {if(inventory120)return *reinterpret_cast<int*>(inventory120+ttr_field::get().stimHand);auto b=heldModule();return b?*reinterpret_cast<int*>(b+0x1041574):-1;}
inline int drawnWeaponHand() {
 if(inventory120){int other=inventory120[ttr_field::get().offHand];return other<2?1-other:-1;}
 auto b=heldModule();if(!b)return -1;
 // 209E80 excludes the offhand stored at 15F51D6 from primary ownership.
 const unsigned char code[]={0x8A,0x44,0x24,0x04,0x3A,0x05};
 if(memcmp(b+0x2111D2,code,sizeof(code))||*reinterpret_cast<unsigned char**>(b+0x2111D8)!=b+0x1611D36)return -1;
 int offhand=b[0x1611D36];return offhand<2?1-offhand:-1;
}
inline void releaseGrab() {if(auto b=heldModule())reinterpret_cast<void(__cdecl*)(const char*)>(b+0x1C8DD0)("selector replacement");}
inline void clearStim(void* player,bool eitherHand=false) {
 if(auto b=inventory120){
  const int hand=stimHand();
  if(player&&(hand==1||(eitherHand&&hand==0)))
   reinterpret_cast<void(__cdecl*)(void*,const char*)>(b+ttr_field::get().cancelStim)(player,"selector replacement");
  return;
 }
 if(auto b=heldModule())reinterpret_cast<void(__cdecl*)(void*,const char*)>(b+0x44CB70)(player,"selector replacement");
}
inline bool stowSelectedGrab(void* player,void* wanted){
 auto b=inventory120?inventory120:heldModule();if(!b||!player||!wanted)return false;
 void* first=b[(inventory120?ttr_field::get().firstHeld:0x1538805)]?*reinterpret_cast<void**>(b+(inventory120?ttr_field::get().firstRef:0x15395E0)):nullptr;
 void* second=b[(inventory120?ttr_field::get().secondHeld:0x15388D4)]?*reinterpret_cast<void**>(b+(inventory120?ttr_field::get().secondRef:0x15388DC)):nullptr;
 bool primary=first==wanted,secondary=second==wanted;
 if(!primary&&!secondary)return false;
 // Native IsSameGrabbedObject (194E00) recognizes a legitimate two-hand hold.
 // 197479..1974A3 releases both aliases before activating that reference once.
 bool shared=primary&&secondary;
 // The optional slot context may be null in both aliases; native equality permits it.
 if(shared&&*reinterpret_cast<void**>(b+(inventory120?ttr_field::get().firstNode:0x15395E4))!=*reinterpret_cast<void**>(b+(inventory120?ttr_field::get().secondNode:0x15388E0)))return false;
 // Exact native release-all routine 1930E0 uses this swap/release/swap sequence
 // to address slot two. Use it for the selected slot only, preserving the other.
 const unsigned char swapCode[]={0x81,0xEC,0xCC,0,0,0,0x56,0x57};
 if(memcmp(b+(inventory120?ttr_field::get().swapHands:0x1CC310),swapCode,sizeof(swapCode)))return false;
 int otherHand=*reinterpret_cast<int*>(b+(inventory120?ttr_field::get().firstHand:0x1035E60));
 int hand=*reinterpret_cast<int*>(b+(secondary?(inventory120?ttr_field::get().secondHand:0x15388D8):(inventory120?ttr_field::get().firstHand:0x1035E60)));
 auto swap=reinterpret_cast<void(__cdecl*)()>(b+(inventory120?ttr_field::get().swapHands:0x1CC310));
 auto release=reinterpret_cast<void(__cdecl*)(const char*)>(b+(inventory120?ttr_field::get().release:0x1C8DD0));
 if(shared){release("sticky shared item stow");swap();release("sticky shared item stow");swap();}
 else {if(secondary)swap();release("sticky item stow");if(secondary)swap();}
 auto cancelPull=reinterpret_cast<void(__cdecl*)(int,const char*)>(b+(inventory120?ttr_field::get().cancelPull:0x1BD270));
 cancelPull(hand,"sticky item stow");
 if(shared&&otherHand!=hand)cancelPull(otherHand,"sticky shared item stow");
 if((b[(inventory120?ttr_field::get().firstHeld:0x1538805)]&&*reinterpret_cast<void**>(b+(inventory120?ttr_field::get().firstRef:0x15395E0))==wanted)||(b[(inventory120?ttr_field::get().secondHeld:0x15388D4)]&&*reinterpret_cast<void**>(b+(inventory120?ttr_field::get().secondRef:0x15388DC))==wanted))return false;
 reinterpret_cast<void(__thiscall*)(void*,void*,int,int,int)>(0x573170)(wanted,player,0,0,1);
 return true;
}
inline void stowGrab(void* player) {
 auto b=heldModule();if(!b||!player)return;
 void* first=b[0x1538805]?*reinterpret_cast<void**>(b+0x15395E0):nullptr;
 void* second=b[0x15388D4]?*reinterpret_cast<void**>(b+0x15388DC):nullptr;
 // The native dual-hand cleanup swaps/releases both slots and cancels pulls.
 // Releasing only the primary slot can leave an already-stowed ref in slot two.
 reinterpret_cast<void(__cdecl*)(const char*)>(b+0x1C8D80)("selector replacement");
 // Same TESObjectREFR::Activate call used by TTWVR's backpack at RVA 19C4DD.
 if(first)reinterpret_cast<void(__thiscall*)(void*,void*,int,int,int)>(0x573170)(first,player,0,0,1);
 if(second&&second!=first)reinterpret_cast<void(__thiscall*)(void*,void*,int,int,int)>(0x573170)(second,player,0,0,1);
}
inline int grabSelected(void* player,const float* head,void* item,int hand=1) {
 if(inventory120&&player&&head&&item)return reinterpret_cast<int(__cdecl*)(void*,const float*,bool,void*)>(inventory120+ttr_field::get().grab)(player,head,hand==1,item);
 auto b=heldModule();if(!b||!player||!head||!item)return 0;
 // cdecl(player, world head position, right-hand bool, required reference).
 // Required reference restricts native proximity picking to the selected item.
 return reinterpret_cast<int(__cdecl*)(void*,const float*,bool,void*)>(b+0x1D1C40)(player,head,hand==1,item);
}
inline void* dropOneAid(void* player,void* form,void* extra) {
 if(!player||!form)return nullptr;
 // TESObjectREFR::RemoveItem virtual 0x17C, JIP LN GameObjects.h. Returns the
 // actual dropped reference; GetDroppedRefs is not populated for player aid.
 using Drop=void*(__thiscall*)(void*,void*,void*,unsigned,bool,bool,void*,unsigned,unsigned,bool,bool);
 auto vt=*reinterpret_cast<void***>(player);
 return reinterpret_cast<Drop>(vt[0x17C/4])(player,form,extra,1,true,true,nullptr,0,0,true,false);
}
inline bool selectStim(void* player) {
 if(auto b=inventory120)
  return player&&stimHand()<0&&reinterpret_cast<bool(__cdecl*)(int)>(b+ttr_field::get().stim)(1)&&stimHand()==1;
 auto b=heldModule();if(!b||!player)return false;
 if(reinterpret_cast<int(__cdecl*)(void*)>(b+0x9AF2)(player)<=0)return false;
 auto bone=reinterpret_cast<void*(__cdecl*)(void*,int)>(b+0x44BD20)(player,1);
 if(!bone||!reinterpret_cast<bool(__cdecl*)(void*,int)>(b+0x44BEA0)(bone,1))return false;
 // Reproduce only the successful native neck-selection transition (316641).
 *reinterpret_cast<ULONGLONG*>(b+0x1A08590)=GetTickCount64();
 *reinterpret_cast<int*>(b+0x1041574)=1;b[0x1A08586]=0;b[0x1A08587]=0;b[0x1041578]=1;
 *reinterpret_cast<int*>(b+0x1A088B4)=0;b[0x1A0858A]=0;b[0x1A0858B]=0; // New native stim reset3DA67D..3DA68E.
 *reinterpret_cast<int*>(b+0x1A08898)=0;*reinterpret_cast<void**>(b+0x1A0889C)=nullptr;
 *reinterpret_cast<int*>(b+0x1A08990)=0;*reinterpret_cast<void**>(b+0x1A08994)=nullptr;b[0x1A0858C]=0;
 reinterpret_cast<void(__cdecl*)(bool,const void*,int)>(b+0xF0C4)(true,b+0xAC9BE0,0);
 return true;
}
}
