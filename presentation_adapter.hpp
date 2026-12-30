#pragma once
#include "build_adapter.hpp"
#include "scene_adapter.hpp"
#include <atomic>
#include <algorithm>
#include <cmath>
#ifdef FC_SCOPE_DIAGNOSTICS
#include "local-runtime/scope_surface_adapter.hpp"
#endif
#include "floating_hud_adapter.hpp"
#include "dialogue_anchor.hpp"
#include "dialogue_layout.hpp"
// Exact 119A085A... TTWVR build only. Keep positioning in the native transaction:
// its helper produces BOTH the visual pose and the world-space anchor direction.
namespace presentation_adapter {
using Vec=scene::Vec;
struct Pose {Vec position;float rotation[4];bool valid;unsigned char pad[3];};
static_assert(sizeof(Pose)==32);
inline unsigned char* base=nullptr;inline bool is120=false;inline std::atomic<bool> enabled{false};
inline thread_local float targetDistance=0;
inline std::atomic<unsigned> placements{0};
inline std::atomic<float> lastDistance{0},lastAngle{0};
inline Vec lensTracking{};
inline Vec speakerTracking{};
inline unsigned lensSamples=0;
inline std::mutex speakerMutex;
inline Vec speakerWorld{};
inline unsigned speakerId=0,speakerEpoch=0;
inline DialogueAnchor speakerAnchor{};
inline ULONGLONG speakerPublished=0;
inline std::atomic<unsigned> speakerFrameUpdates{0};
inline void setSpeaker(unsigned id,Vec world){
 std::lock_guard<std::mutex> lock(speakerMutex);
 if(id!=speakerId){speakerId=id;++speakerEpoch;speakerPublished=0;}
 speakerWorld=world;
}
inline Vec* __fastcall publishSpeaker(void* manager,void*,Vec* out,const Vec* world){
 auto convert=reinterpret_cast<Vec*(__thiscall*)(void*,Vec*,const Vec*)>(base+(is120?ttr_field::get().trackingPoint:0x711040u));
 auto result=convert(manager,out,world);
 if(!enabled)return result;
 ++speakerFrameUpdates;
 std::lock_guard<std::mutex> lock(speakerMutex);
 if(speakerId&&reinterpret_cast<int(__cdecl*)()>(base+(is120?ttr_field::get().currentMenu:0xDFE4u))()==0x3F1){
  Vec point{};convert(manager,&point,&speakerWorld);
  const auto eye=*reinterpret_cast<Vec*>(static_cast<unsigned char*>(manager)+(is120?0x60u:0x20u));
  speakerAnchor={speakerEpoch,{point.x,point.y,point.z},{eye.x,eye.y,eye.z}};
  speakerPublished=GetTickCount64();
 }
 return result;
}
inline bool readSpeaker(DialogueAnchor& out){
 if(!enabled)return false;
 std::lock_guard<std::mutex> lock(speakerMutex);
 if(!speakerId||!speakerPublished||GetTickCount64()-speakerPublished>200)return false;
 out=speakerAnchor;return true;
}
inline bool __fastcall inspectLens(Vec* center,void*){
 auto result=reinterpret_cast<bool(__thiscall*)(const Vec*)>(base+0x62F10)(center);
 auto manager=reinterpret_cast<void*(__cdecl*)()>(base+0x141CD)();
 if(result)reinterpret_cast<Vec*(__thiscall*)(void*,Vec*,const Vec*)>(base+0x711040)(manager,&lensTracking,center);
 ++lensSamples;return result;
}
// Read-only diagnostics for the private test mailbox. Exact-build globals:
// 2A7070 returns DCE548; 32C71C increments 122F068 on scope render.
inline void diagnostics(std::ostream& out){
 auto b=build_adapter::heldModule();if(!b)return;
 auto s=b+0x1041118;
 out<<",\"nativeScopeActive\":"<<unsigned(*s)<<",\"nativeScopeFrames\":"<<*reinterpret_cast<unsigned*>(b+0x1A0C448);
 out<<",\"nativeTopMenu\":"<<reinterpret_cast<int(__cdecl*)()>(b+0xDFE4)();
 auto settings=reinterpret_cast<unsigned char*(__cdecl*)()>(b+0xB235)();
 out<<",\"nativeScopeInFrame\":"<<unsigned(settings[0x541]);
#ifdef FC_SCOPE_DIAGNOSTICS
 out<<",\"scopeSurfaceAttempts\":"<<scope_surface_adapter::attempts.load()
    <<",\"scopeSurfaceRestored\":"<<scope_surface_adapter::restored.load()
    <<",\"scopeSurfaceFailures\":"<<scope_surface_adapter::failures.load()
    <<",\"scopeSurfaceHRESULT\":"<<scope_surface_adapter::lastResult.load()
    <<",\"scopeSurfaceSize\":["<<scope_surface_adapter::width.load()<<","<<scope_surface_adapter::height.load()<<"]"
    <<",\"scopeSurfaceSamples\":"<<scope_surface_adapter::samples.load();
#endif
 out<<",\"lensSamples\":"<<lensSamples<<",\"lensTracking\":["<<lensTracking.x<<","<<lensTracking.y<<","<<lensTracking.z<<"]";
 auto manager=static_cast<unsigned char*>(reinterpret_cast<void*(__cdecl*)()>(b+0x141CD)());
 // Backend private diagnostic layout intentionally omitted on 119A085A.
 out<<",\"speakerTracking\":["<<speakerTracking.x<<","<<speakerTracking.y<<","<<speakerTracking.z<<"]";
 auto head=reinterpret_cast<Vec*>(manager+0x20);
 out<<",\"nativeHeadTracking\":["<<head->x<<","<<head->y<<","<<head->z<<"]";
 out<<",\"nativePanelAnchored\":"<<unsigned(manager[0xBA8])<<",\"nativePopupMode\":"<<*reinterpret_cast<unsigned*>(b+0x124AA68);
 out<<",\"worldHud\":{\"active\":"<<unsigned(manager[0x30E4])<<",\"target\":"<<*reinterpret_cast<unsigned*>(b+0x124C014)
    <<",\"pages\":"<<floating_hud_adapter::pages.load()<<",\"selected\":"<<*reinterpret_cast<int*>(b+0x124C030)
    <<",\"top\":"<<*reinterpret_cast<int*>(b+0xF7D150)<<",\"paths\":[";
 for(unsigned i=0;i<2;++i){if(i)out<<",";const auto p=floating_hud_adapter::lastWorld[i];
  out<<"{\"samples\":"<<floating_hud_adapter::samples[i].load()<<",\"relocations\":"<<floating_hud_adapter::relocations[i].load()
     <<",\"world\":["<<p.x<<","<<p.y<<","<<p.z<<"]}";
 }auto hudPos=reinterpret_cast<Vec*>(manager+0x3084);out<<"],\"tracking\":["<<hudPos->x<<","<<hudPos->y<<","<<hudPos->z<<"]}";
}
inline void testScopeSchedule(bool inFrame){
 // Caller is the simulator-only game-thread mailbox. Never changes disk INIs.
 auto b=build_adapter::heldModule();if(!b)return;
 auto settings=reinterpret_cast<unsigned char*(__cdecl*)()>(b+0xB235)();settings[0x541]=inFrame?1:0;
}
inline Vec* __fastcall targetToTracking(void* manager,void*,Vec* out,const Vec* world){
 auto result=reinterpret_cast<Vec*(__thiscall*)(void*,Vec*,const Vec*)>(base+(is120?ttr_field::get().trackingPoint:0x711040u))(manager,out,world);
 if(!enabled)return result;
 const auto head=*reinterpret_cast<Vec*>(static_cast<unsigned char*>(manager)+(is120?0x60u:0x20u));
 targetDistance=scene::distance(*result,head);
 speakerTracking=*result;
 return result;
}
inline bool __cdecl besideSpeaker(const Pose* head,const Vec* toward,Pose* out,Vec* direction,float nativeDegrees){
 const auto place=reinterpret_cast<bool(__cdecl*)(const Pose*,const Vec*,Pose*,Vec*,float)>(base+(is120?ttr_field::get().place:0x707220u));
 if(!enabled)return place(head,toward,out,direction,nativeDegrees);
 Vec offset=*toward;
 // Only Dialogue (3F1). Other target panels keep their native placement.
 int menu=reinterpret_cast<int(__cdecl*)()>(base+(is120?ttr_field::get().currentMenu:0xDFE4u))();
 if(menu==0x3F1&&std::isfinite(targetDistance)&&targetDistance>0.01f){
  const auto settings=reinterpret_cast<unsigned char*(__cdecl*)()>(base+(is120?ttr_field::get().settings:0xB235u))();
  float distance=*reinterpret_cast<float*>(settings+(ttr_field::is130()?0x61cu:is120?0x614u:0x5E8u));
  float width=*reinterpret_cast<float*>(settings+(ttr_field::is130()?0x618u:is120?0x610u:0x5E4u));
  if(std::isfinite(distance)&&distance>=0.75f&&std::isfinite(width)&&width>0){
   // Clear the speaker's silhouette by the panel's half-width plus a small
   // body margin. Choose whichever side has more forward-view space.
   // Native anchoring keeps this initial choice fixed during the conversation.
   const auto q=head->rotation;
   const Vec right{1-2*(q[1]*q[1]+q[2]*q[2]),2*(q[0]*q[1]+q[3]*q[2]),2*(q[0]*q[2]-q[3]*q[1])};
   const float actorRight=toward->x*right.x+toward->y*right.y+toward->z*right.z;
   const float degrees=dialogue_layout::sideAngle(width,distance,targetDistance,actorRight);
   // The helper's degree argument is DOWNWARD PITCH, not yaw. Rotate its
   // incoming horizontal direction instead, preserving native 12-degree tilt.
   const float radians=degrees*.01745329252f,c=std::cos(radians),s=std::sin(radians);
   offset.x=toward->x*c-toward->z*s;offset.z=toward->x*s+toward->z*c;
   lastDistance=targetDistance;lastAngle=degrees;placements++;
  }
 }
 targetDistance=0;
 return place(head,&offset,out,direction,nativeDegrees);
}
inline bool callMatches(unsigned char* at,unsigned char* to){
 int rel{};memcpy(&rel,at+1,4);return at[0]==0xE8&&at+5+rel==to;

}
inline bool trackingConversionVerified(unsigned char* entry,const unsigned char* expected,unsigned size){
 if(!memcmp(entry,expected,size))return true;
 auto owner=GetModuleHandleW(L"FilthyCasualVehicles.dll");
 using Verify=bool(__cdecl*)(const unsigned char*);
 auto verify=owner?reinterpret_cast<Verify>(GetProcAddress(owner,"FC_NativeTrackingHook")):nullptr;
 return verify&&verify(entry);
}
inline const char* install(bool configured=false){
 char test[8]{};const bool privateTest=GetEnvironmentVariableA("SC_TEST_PRESENTATION",test,8)&&!strcmp(test,"1");
 if(!configured&&!privateTest)return "world panels disabled by configuration";
 if(base)return "already installed";
 auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();if(!b)return "refused unsupported build";
 const bool v120=build_adapter::inventory120!=nullptr;
 unsigned char conversion[]={0x83,0xEC,0x60,0x56,0x8B,0xF1,0x57};if(ttr_field::is130())conversion[2]=0x34;
 const unsigned char helper[]={0x55,0x8B,0xEC,0x83,0xE4,0xF8,0x83,0xEC,0x5C};
 const unsigned rvaTargetCall=v120?ttr_field::get().dialoguePosition:0x70A534u;
 const unsigned rvaTargetThunk=ttr_field::is130()?ttr_field::get().trackingPoint:v120?0x3092Cu:0x2A400u;
 const unsigned rvaPlaceCall=v120?ttr_field::get().dialoguePlace:0x70A602u;
 const unsigned rvaPlaceThunk=ttr_field::is130()?ttr_field::get().place:v120?0x1442u:0x13C5u;
 const unsigned rvaToTracking=v120?ttr_field::get().trackingPoint:0x711040u;
 const unsigned rvaPlaceFn=v120?ttr_field::get().place:0x707220u;
 const unsigned rvaSpeakerCall=v120?ttr_field::get().dialogueSpeaker:0x70FE06u;
 if(!callMatches(b+rvaTargetCall,b+rvaTargetThunk)||!callMatches(b+rvaPlaceCall,b+rvaPlaceThunk)||!trackingConversionVerified(b+rvaToTracking,conversion,sizeof(conversion))||memcmp(b+rvaPlaceFn,helper,sizeof(helper)))return "refused dialogue call guards";
 if(!callMatches(b+rvaSpeakerCall,b+rvaTargetThunk))return "refused speaker publication guard";
 // Reserve both sites before changing either; install only at DeferredInit.
 DWORD old1{},old2{};
 if(!VirtualProtect(b+rvaTargetCall,5,PAGE_EXECUTE_READWRITE,&old1))return "refused target protection";
 if(!VirtualProtect(b+rvaPlaceCall,5,PAGE_EXECUTE_READWRITE,&old2)){DWORD ignored;VirtualProtect(b+rvaTargetCall,5,old1,&ignored);return "refused pose protection";}
 base=b;is120=v120;
 // Read-only lens probe, only in this explicitly enabled diagnostic route (1.1.7).
 if(!v120&&privateTest&&callMatches(b+0x3D78CE,b+0x1F96)){
  DWORD old{};if(VirtualProtect(b+0x3D78CE,5,PAGE_EXECUTE_READWRITE,&old)){
   int rel=int(reinterpret_cast<unsigned char*>(&inspectLens)-(b+0x3D78D3));memcpy(b+0x3D78CF,&rel,4);
   FlushInstructionCache(GetCurrentProcess(),b+0x3D78CE,5);DWORD ignored;VirtualProtect(b+0x3D78CE,5,old,&ignored);
  }
 }
 int first=int(reinterpret_cast<unsigned char*>(&targetToTracking)-(b+rvaTargetCall+5));
 int second=int(reinterpret_cast<unsigned char*>(&besideSpeaker)-(b+rvaPlaceCall+5));
 memcpy(b+rvaTargetCall+1,&first,4);memcpy(b+rvaPlaceCall+1,&second,4);
 FlushInstructionCache(GetCurrentProcess(),b+rvaTargetCall,5);FlushInstructionCache(GetCurrentProcess(),b+rvaPlaceCall,5);
 DWORD ignored;VirtualProtect(b+rvaPlaceCall,5,old2,&ignored);VirtualProtect(b+rvaTargetCall,5,old1,&ignored);
 DWORD oldSpeaker{};
 if(VirtualProtect(b+rvaSpeakerCall,5,PAGE_EXECUTE_READWRITE,&oldSpeaker)){
  int rel=int(reinterpret_cast<unsigned char*>(&publishSpeaker)-(b+rvaSpeakerCall+5));memcpy(b+rvaSpeakerCall+1,&rel,4);
  FlushInstructionCache(GetCurrentProcess(),b+rvaSpeakerCall,5);VirtualProtect(b+rvaSpeakerCall,5,oldSpeaker,&ignored);
 }
 // The scope capture and fix are exercised only in the isolated fixture.
#ifdef FC_SCOPE_DIAGNOSTICS
 if(!v120&&privateTest&&!scope_surface_adapter::install(b))return "world panels: scope test guard refused";
#endif
 if(!floating_hud_adapter::install(b,v120))return "dialogue installed; floating HUD guards refused";
 return v120?"TTR field build installed dialogue placement and stable world HUDs":"installed dialogue placement and stable world HUDs with loot paging";
}
}
