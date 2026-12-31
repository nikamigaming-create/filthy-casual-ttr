#include "book_discovery.hpp"
#include "equipment_wheel_profiles.hpp"
#include "equipment_layout_view.hpp"
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "empty_bottles.hpp"
#include "feature_store.hpp"
#include "core_perf.hpp"
#include "profile_settings.hpp"
#include "held_pose_adapter.hpp"
#include <windows.h>
#include <chrono>
#include <cstddef>
#include <cstdio>
#include <share.h>
#include <cstdarg>
#include <cstring>
#include <cmath>
#include <atomic>
#include <mutex>
#include <vector>
#include <string>
#include <fstream>
#include <sstream>
#include <iomanip>
#include <unordered_map>
#include <algorithm>
#include "nvse_function.hpp"
#include "build_adapter.hpp"
#include "stim_grab_adapter.hpp"
#include "biped_model_adapter.hpp"
#include "reload_adapter.hpp"
#include "native_worldmag_recovery.hpp"
#include "reload_trace_adapter.hpp"
#include "scene_adapter.hpp"
#include "held_middle.hpp"
#include "memory_notice.hpp"
#include "slow_frame.hpp"
#include "controls_book_visual.hpp"
#include "wheel_preview.hpp"
#include "field_rig_debug.hpp"
#include "kill_camera_head_adapter.hpp"
#include "physical_reload_adapter.hpp"
#include "bottle_impact_adapter.hpp"
#include "heavy_throws.hpp"
#include "glass_decal_adapter.hpp"
#include "bottle_shard_visual.hpp"
#include "wrist_controls.hpp"
#include "robot_power.hpp"
#include "finger_adapter.hpp"
#include "hold_controls.hpp"
#include "reload_tutorial.hpp"
#include "tutorial_adapter.hpp"
#include "tutorial_visual.hpp"
#include "native_pose_dispatch.hpp"
#include "sticky_food.hpp"
#include "sprint_controls.hpp"
#include "settings_pages.hpp"
#include "comfort_controls.hpp"
#include "sprint_adapter.hpp"
#include "wrist_light.hpp"
#include "ttr118_dlss_adapter.hpp"
#include "ttr118_wrist_light_adapter.hpp"
#include "ttr120_rt_head_shadow.hpp"
#include "holster_layer_120.hpp"
#include "shoulder_span.hpp"
#include "field_menu_model.hpp"
#include "settlement-vr/base_manifest.hpp"
#include "presentation_adapter.hpp"
#include "layer_discovery.hpp"
#ifdef FC_ARCHERY
#include "archery/adapter.hpp"
#endif
namespace {
 Scripts* scripts=nullptr;Arrays* arrays=nullptr;Console* consoleApi=nullptr;std::string gameDirectory;
 InventoryRef*(__cdecl* inventoryRef)(u32)=nullptr;
 FILE* logfile=nullptr;FILE* headsetLog=nullptr;std::mutex logMutex,inputMutex,displayMutex;
 std::string displayText;ULONGLONG displayUntil=0;
 std::atomic<bool> controlsEditor{false};
 Form* bookForm=nullptr;Script* bookGive=nullptr;Script* bookWarm=nullptr;bool bookWarmed=false;Script* bookFind[4]{};bool bookFindDone[4]{};u32 bookFindRefs[4]{};ULONGLONG bookFindAt=0;Script *bookPlace=nullptr,*bookPlaced=nullptr;bool bookGiven=false,bookRouted=false;
 unsigned bookWorldRef=0;bool bookDropPending=false;ULONGLONG bookDropDeadline=0;int bookDropHand=0;
 std::atomic<bool> bookActive{false};controls_book::State bookState;bool bookVisible=false;
 std::atomic<unsigned> bookNativeFrames{0};
 ULONGLONG bookCloseUntil=0;
 void initBook();void tickBook(const struct Input&,const struct Input&,bool,ULONGLONG);void publishBook(bool);
#ifdef FC_ARCHERY
 namespace bowplay { extern bool live, aimArc; bool setAimArc(bool); bool grantSupply(); }
#endif
 std::atomic<uint32_t> featureMask{fc_features::allowedMask};uint32_t addonSessionMask=0;
 std::mutex featureMutex;fc_features::View featureView;fc_features::Selection featureSelection;
 std::atomic<bool> featureMenu{false};std::atomic<int> featureEvent{-1},featureHover{-1};
 std::string featurePath;ULONGLONG featureInputAt=0;
 bool nativeReloadCaptured=false,nativeReloadManual=false;
 uint32_t playModules=0,installedFieldModules=0;
 bool fieldMenu=false,fieldGround=false,fieldFlight=false,fieldRide=false,fieldHolsters=false,fieldLightInstalled=false,fieldSettlements=false,fieldTroops=false,fieldEyebot=false,fieldPool=false;
 fc_base::Manifest baseManifest{};
 unsigned cabinSeat(char* text,unsigned size,int command){
  auto m=GetModuleHandleW(L"FilthyCasualVehicles.dll");
  auto fn=m?reinterpret_cast<unsigned(__cdecl*)(char*,unsigned,int)>(GetProcAddress(m,"FC_CabinSeat")):nullptr;
  return fn?fn(text,size,command):0;
 }
 fc_field_menu::BuiltPage fieldMenuPage{};
 fc_settings::Page lastFieldTab=fc_settings::TabQuick;
 int lastFieldRow=0;
 bool readFieldComfort(fc_field_comfort::State& out){
  auto m=GetModuleHandleW(L"FilthyFieldComfort.dll");
  auto fn=m?reinterpret_cast<fc_field_comfort::ReadFn>(GetProcAddress(m,"FC_FieldComfortRead")):nullptr;
  return fn&&fn(&out,sizeof(out));
 }
 bool writeFieldComfort(const fc_field_comfort::State& in){
  auto m=GetModuleHandleW(L"FilthyFieldComfort.dll");
  auto fn=m?reinterpret_cast<fc_field_comfort::WriteFn>(GetProcAddress(m,"FC_FieldComfortWrite")):nullptr;
  return fn&&fn(&in,sizeof(in));
 }
 bool isFieldTab(fc_settings::Page p){
  return p==fc_settings::TabQuick||p==fc_settings::TabLight||p==fc_settings::TabComfort||p==fc_settings::TabGear||p==fc_settings::TabControls||p==fc_settings::TabWorld;
 }
 bool feature(int id){return (featureMask.load()&fc_features::bit(id))!=0;}
 void openFeatures();uint32_t availableFeatures();void applyFeatures(uint32_t mask);
 void setTutorial(bool want);
 bool nativeSettingsAvailable(){
  using Probe=unsigned(__cdecl*)();
  static std::atomic<Probe> published{nullptr};
  auto probe=published.load();
  if(!probe){
   auto module=GetModuleHandleW(L"FilthyCasualNativeSettings.dll");
   if(module){probe=reinterpret_cast<Probe>(GetProcAddress(module,"FC_WristSettingsHostVersion"));published=probe;}
  }
  return probe&&probe()==1;
 }
 bool toggleReload(bool notify=true);
 bool changeReloadMode(int direction,bool notify);
 void featureTick(const struct Input& current,ULONGLONG now);

 std::atomic<unsigned> controlsOverrides{0};
 float physicalGrip[2]{},physicalTrigger[2]{};ULONGLONG physicalAt[2]{};
 std::atomic<bool> enabled{false},selectorOpen{false},heightMenu{false},showSelectorPopups{false};
 std::atomic<bool> weaponTransition{false};
 std::atomic<int> weaponHand{-1},aidHand{-1};std::atomic<float> heightOffset{0},physicalHeight{0};std::mutex heightSampleMutex;ULONGLONG heightSampleAt=0;
 std::atomic<float> seatOffsets[5]{};int seatContext=0;
 constexpr const char* seatKeys[]={"HeightOffsetCm","CarSeatOffsetCm","FlightSeatOffsetCm","BighornerSeatOffsetCm","DeathclawSeatOffsetCm"};
 constexpr const char* seatNames[]={"DEFAULT","CAR","VERTIBIRD","BIGHORNER","DEATHCLAW"};
 std::atomic<unsigned> uiEpoch{0};bool controlDrain[2][6]{};
 char settingsPath[MAX_PATH]{};float desiredHeight=1.65f;bool automaticReload=true;
 bool beamInserted=false,beamAttached=false;ULONGLONG beamRetry=0;
 void* beamRig=nullptr;bool lightWasOn=false,lightRestorePending=false;ULONGLONG lightRestoreAt=0;
 void* lastWristCell=nullptr;bool wristLightWasOn=false;ULONGLONG wristLightRestoreAt=0;
 Script* lightOn=nullptr;
 Script* emptyEventFlag=nullptr;bool emptyFlagDirty=true;
 bool reloadPreferenceApplied=false,reloadModeExplicit=false;
 sprint_controls::Config sprintConfig; sprint_controls::State sprintState;
 Script *sprintAP=nullptr,*sprintDrain=nullptr,*sprintAllowed=nullptr;
 bool sprintNoticeEnabled=true;unsigned sprintNoticeCount=0;std::atomic<ULONGLONG> sprintNoticeUntil{0};
 ULONGLONG sprintAt=0;
 std::mutex settingsMutex;fc_settings::View settingsView;fc_settings::Navigation settingsNav;
 fc_settings::Page settingsPage=fc_settings::Home;std::atomic<int> settingsHover{-1};
 std::atomic_bool wristSettings=false,wristSettingsPresented=false;
 bool usingWristSettings(){return wristSettings.load()&&wristSettingsPresented.load();}
 // The camera, clip library and other device tabs own the same controls.
 // Check both when sampling a hold and again before dispatching a queued edge.
 bool deviceInputOwned(){
  if(usingWristSettings())return true;
  auto host=GetModuleHandleW(L"FilthyCasualNativeSettings.dll");
  auto owns=host?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(host,"FC_WristOwnsFieldInput")):nullptr;
  return owns&&owns();
 }
 int wristFeaturePage=0;
 fc_features::Selection wristFeatures;
 std::string wristSettingsStatus;
 void settingsText();void openSettings();void settingsTick(const struct Input&,ULONGLONG);

 bool seatedAmmoPouch=true,pouchApplied=false;float pouchForward=.40f,pouchSide=-.18f,pouchBelow=.45f;
 bool wristEnabled=false,wristInserted=false,wristAttached=false;
 hold_controls::State holdState;
 std::atomic<bool> controlsActive{false};
 std::atomic<int> pendingControl{-1};
 int crashStrength=0,throwMode=0;
 bool bringCompanions=false,sandboxOverride=false,sandboxSynced=false;
 bool throwHard=false;
 std::mutex comfortMutex;fc_comfort::Config comfortConfig;
 std::atomic<ULONGLONG> comfortGameplayAt{0};std::atomic<unsigned> walkRequest{0};
 float skeletalCurls[2][5]{};ULONGLONG skeletalAt[2]{};


 bool tutorialEnabled=false,tutorialDataLoaded=false,tutorialInserted=false,tutorialAttached=false;
 ULONGLONG tutorialVisualRetry=0;
 tutorial_data::Database tutorialWeapons;std::string tutorialError,tutorialEditor;
 reload_tutorial::ManualGuide manualGuide;
 reload_tutorial::Step tutorialStep=reload_tutorial::Step::Hidden;
 reload_tutorial::Mechanism tutorialMechanism=reload_tutorial::Mechanism::Generic;
 bool tutorialAnchorValid=false;scene::Vec tutorialAnchor{},tutorialAnchorEye{};
 bool tutorialPublished=false;DWORD tutorialThread=0;unsigned tutorialPublications=0;
 void* tutorialRig=nullptr;void* tutorialCarrier=nullptr;
 scene::Vec tutorialLocalAnchor{},tutorialLocalEye{};
 tutorial_adapter::Snapshot tutorialNative;
 const tutorial_data::Weapon* tutorialWeapon=nullptr;unsigned tutorialForm=0;
 Script *tutorialEditorQuery=nullptr,*tutorialRoundsQuery=nullptr,*tutorialCapacityQuery=nullptr;
 bool fingerGestures=true;
 std::atomic<bool> gestureGameplayAllowed{false}; // Gameplay gate; native adapter checks each hand's occupancy.
 struct Gesture {bool active=false,thumb=false,index=false;ULONGLONG time=0,blendTime=0;float thumbCurl=0,indexCurl=0,lift=0;};
 Gesture gestures[2];
 void* wristNode=nullptr;void* wristRig=nullptr;ULONGLONG wristRetry=0;
 wrist_controls::Frame wristFrame;wrist_controls::TouchState wristTouch;
 struct WristPlunger {void* node=nullptr;scene::Vec rest{};float depression=0;};
 WristPlunger wristPlungers[5];
 const char* wristPlungerNames[5]={"FC_Weapons_Press","FC_Consumables_Press","FC_Reload_Auto_Press","FC_Reload_Manual_Press","FC_Settings_Press"};
 const char* wristHolder="FCWristMount";
 // The cuff's authored FC_* node names are already unique. JIP's optional
 // *suffix* syntax renames every child and would hide the plunger/mode nodes
 // from exact scene lookups.
 const char* wristAttachment="FCWristMount|FilthyCasual\\wrist-controls-auto.nif";

 struct Hand {bool active=false,stick=false,primary=false,secondary=false;float grip=0,trigger=0,x=0,y=0;};
 struct Input {Hand h[2];scene::Vec head,mouth;ULONGLONG mouthTime=0;bool headValid=false;ULONGLONG time=0;} input,previous;
 bool ready=false,loaded=false,waitingRelease=false;int openHand=-1,page=0,selected=-1;
 struct Settings {float forward=42,below=10,radius=14,reach=2.1f,size=16,capSize=8.4f,walkAway=85;} settings;
 ULONGLONG heldSince[2]{},lastLoop=0,lastAnnounce=0;
 constexpr int slots=6,capSlot=slots,previewCount=slots+1;constexpr float pi=3.14159265359f;
 static_assert(slots==fc::wheels::slotCount);
 using Vec=scene::Vec;
 void publishTutorial(bool completed);
 void cullNode(void* node,bool hidden);
 Vec selectorPalms[2]{};
 void* wheelCarrier=nullptr;bool wheelCarrierLost=false;scene::Transform wheelCarrierFrame{},wheelLocalBasis{};
 Vec wheelLocalHead{},wheelLocalRoot{};
 Vec wheelHead, wheelRoot,wheelXRHead;bool wheelXRValid=false;scene::Transform wheelBasis{};void* wheelCell=nullptr;
 ULONGLONG openedAt=0,touchSince=0,chordSince=0,heightStepAt=0;int touchSlot=-1,touchHand=-1;bool chordLatch=false,triggerArmed=false;
 struct Item {Form* form=nullptr;u32 id=0;std::string name,model;int count=0;float scale=.25f;bool powerCell=false;};
 std::vector<Item> items;Item heldAid;Form* selectedRef=nullptr;std::atomic<bool> aidGripLatch{false};
 sticky_food::MouthGate mouthGate;bool heldFood=false;float mouthDistance=-1;
 Vec foodMouthPoint{};
 std::atomic<bool> stickyAidButtons{false};
 bool pendingAid=false,aidDropPending=false;ULONGLONG aidDeadline=0;
 // An in-flight drop belongs to one character and one world reference.
 // Re-resolve the ID on the game thread before using its address again.
 struct AidDrop {
  u32 id=0;
  Form *address=nullptr,*base=nullptr,*owner=nullptr;
  Form* resolve(Form* player)const{
   if(!id||!base||!player||player!=owner)return nullptr;
   auto ref=static_cast<Form*>(physical_reload_adapter::lookup(id));
   if(!ref||ref!=address||ref->id!=id||(ref->flags&0x820))return nullptr;
   return physical_reload_adapter::referenceBase(ref)==base?ref:nullptr;
  }
 } pendingDrop{},suspendedDrop{},reclaimedDrop{};
 ULONGLONG aidConfirmAt=0;
 Item pendingWeapon;int pendingHand=-1,pendingStage=0;ULONGLONG pendingAt=0;
 Script* releaseWheelCue=nullptr;Script* restoreWheelCue=nullptr;
 ULONGLONG wheelDeadline=0;u32 wheelFrom=0;bool cueReleased=false;
 u32 selectedWeaponID=0;ULONGLONG redrawAfter=0;
 Script *dialogueTarget=nullptr,*dialoguePartner=nullptr,*combatDisabled=nullptr,*playerDead=nullptr,*killCameraQuery=nullptr,*firstPersonQuery=nullptr;
 bool replayHeadEnabled=true,replayHeadProbe=false;
 struct Preview {std::string holder,attachment;bool inserted=false,attached=false;scene::WorldPin pin;scene::Transform carrierLocal{};Vec trackingCenter{};std::vector<scene::Box> mesh;};
 Preview previews[previewCount];
 Preview wheelGuide;
 bool wheelMarkers=false;
 bool touchMustLeave[2][previewCount]{};
 Script* getCap=nullptr;
 Script *getPlayer=nullptr,*getMenu=nullptr,*getWeapons=nullptr,*getAid=nullptr,*getName=nullptr,*getModel=nullptr,*getCount=nullptr,*getDimension=nullptr,*rootScale=nullptr,*getEquipped=nullptr,*weaponOut=nullptr,*holster=nullptr,*draw=nullptr;
 Script *insert=nullptr,*removeNode=nullptr,*attach=nullptr,*detach=nullptr,*translate=nullptr,*scale=nullptr,*position=nullptr,*equip=nullptr,*notice=nullptr;
 Script *getInventoryRefs=nullptr,*moveRef=nullptr,*takeRef=nullptr;

 void log(const char* fmt,...){
  std::lock_guard<std::mutex> lock(logMutex);
  const auto ticks=GetTickCount64();
  va_list args;va_start(args,fmt);
  for(auto file:{logfile,headsetLog})if(file){
   fprintf(file,"[%llu] ",ticks);
   va_list copy;va_copy(copy,args);vfprintf(file,fmt,copy);va_end(copy);
   fputc('\n',file);fflush(file);
  }
  va_end(args);
 }
 void release(Element& e){if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);e={};}
 template<typename... Args> bool call(Script* s,Element& out,Args... args){if(!s)return false;return scripts->call(s,nullptr,nullptr,&out,sizeof...(args),args...);}
 template<typename... Args> double number(Script* s,Args... args){Element e;bool ok=call(s,e,args...);double value=ok&&e.type==1?e.value.number:0;release(e);return value;}
 template<typename... Args> std::string string(Script* s,Args... args){Element e;std::string value;if(call(s,e,args...)&&e.type==3&&e.value.string)value=e.value.string;release(e);return value;}
 u32 bits(float f){u32 b;memcpy(&b,&f,4);return b;}
 void tell(const std::string& s,bool height=false){
  if(!height&&(!feature(fc_features::Hints)||!showSelectorPopups)){std::lock_guard<std::mutex> lock(displayMutex);displayText.clear();log("UI (muted): %s",s.c_str());return;}
  {std::lock_guard<std::mutex> lock(displayMutex);
   displayText=openHand>=0?std::string(openHand==1?"WEAPONS":"CONSUMABLES")+"   "+std::to_string(page+1)+" / "+std::to_string(std::max(1,int((items.size()+slots-1)/slots)))+"\n"+s+"\nX previous | A next | B close":s;
   displayUntil=GetTickCount64()+2200;}
  if(notice){Element e;call(notice,e,s.c_str());release(e);}log("UI: %s",s.c_str());
 }
 void readSettings(){
  char path[MAX_PATH]{};GetModuleFileNameA(GetModuleHandleA("SeatedControls.dll"),path,MAX_PATH);
  auto dot=strrchr(path,'.');if(dot)strcpy_s(dot,5,".ini");
  auto local=fc_profile::file("SeatedControls.ini");
  if(!local.empty())strcpy_s(path,local.c_str());
  // Explicit local test profile: keep its choices out of MO2's shared overwrite.
  char localTest[MAX_PATH]{};DWORD localTestLen=GetEnvironmentVariableA("FC_TEST_CONFIG",localTest,MAX_PATH);
  if(localTestLen>2&&localTestLen<MAX_PATH&&localTest[1]==':'&&(localTest[2]=='\\'||localTest[2]=='/')&&GetFileAttributesA(localTest)!=INVALID_FILE_ATTRIBUTES)strcpy_s(path,localTest);
  strcpy_s(settingsPath,path);
  int mode=int(GetPrivateProfileIntA("HeavyThrows","Mode",0,path));
  throwMode=(mode==1||mode==2)?mode:0;
  throwHard=GetPrivateProfileIntA("HeavyThrows","HardImpact",0,path)!=0;
  // Optional installation-local runtime selection for ordinary MO2 launches.
  // Explicit launcher/simulator environments take precedence; never edit HKLM.
  char runtime[MAX_PATH]{};GetPrivateProfileStringA("OpenXR","RuntimeJson","",runtime,MAX_PATH,path);
  if(runtime[0]&&!GetEnvironmentVariableA("XR_RUNTIME_JSON",nullptr,0)){
   auto attributes=GetFileAttributesA(runtime);
   if(attributes!=INVALID_FILE_ATTRIBUTES&&!(attributes&FILE_ATTRIBUTE_DIRECTORY)){
    log("Configured OpenXR runtime: %s (%s)",runtime,SetEnvironmentVariableA("XR_RUNTIME_JSON",runtime)?"applied":"failed");
   }else log("Configured OpenXR runtime missing: %s",runtime);
  }
  auto value=[&](const char* key,float def,float lo,float hi){char tmp[40],fallback[40];sprintf_s(fallback,"%.2f",def);GetPrivateProfileStringA("Selector",key,fallback,tmp,sizeof(tmp),path);float v=float(atof(tmp));return std::isfinite(v)?std::clamp(v,lo,hi):def;};
  settings.forward=value("ForwardCm",60.f,25,65)*.7f;settings.below=value("BelowEyesCm",14.3f,0,35)*.7f;
  settings.radius=value("RadiusCm",20,10,30)*.7f;settings.reach=value("TouchRadiusCm",3.f,1,8)*.7f;
  settings.size=value("PreviewSizeCm",22.9f,10,40)*.7f;
  settings.capSize=value("CenterCapSizeCm",12,6,16)*.7f;
  crashStrength=std::clamp(int(GetPrivateProfileIntA("Driving","CrashStrength",0,path)),0,2);
  bringCompanions=GetPrivateProfileIntA("Driving","BringCompanions",0,path)!=0;
  sandboxOverride=GetPrivateProfileIntA("Sandbox","Override",0,path)!=0;
  showSelectorPopups=GetPrivateProfileIntA("UI","ShowSelectorPopups",0,path)!=0;
  wheelMarkers=GetPrivateProfileIntA("Selector","WheelMarkers",0,path)!=0&&
    GetFileAttributesA((gameDirectory+"Data\\meshes\\FilthyCasual\\wheel-guide.nif").c_str())!=INVALID_FILE_ATTRIBUTES&&
    GetFileAttributesA((gameDirectory+"Data\\textures\\FilthyCasual\\wheel-guide.dds").c_str())!=INVALID_FILE_ATTRIBUTES&&
    GetFileAttributesA((gameDirectory+"Data\\textures\\FilthyCasual\\Book\\flat_n.dds").c_str())!=INVALID_FILE_ATTRIBUTES;
  char reloadMode[24]{};
  GetPrivateProfileStringA("Weapons","ReloadPreference","",reloadMode,sizeof reloadMode,path);
  const bool explicitAutomatic=!_stricmp(reloadMode,"Automatic");
  reloadModeExplicit=explicitAutomatic||!_stricmp(reloadMode,"Manual");
  automaticReload=reloadModeExplicit?explicitAutomatic:GetPrivateProfileIntA("Weapons","AutomaticReload",1,path)!=0;
  seatedAmmoPouch=GetPrivateProfileIntA("Weapons","SeatedAmmoPouch",1,path)!=0;
  sprintConfig.enabled=GetPrivateProfileIntA("Sprint","Enabled",1,path)!=0;
  sprintNoticeEnabled=GetPrivateProfileIntA("Sprint","ShowNotification",1,path)!=0;
  auto sprintValue=[&](const char* key,float fallback){char text[40],def[40];sprintf_s(def,"%.3f",fallback);GetPrivateProfileStringA("Sprint",key,def,text,sizeof text,path);return float(atof(text));};
  sprintConfig.start=sprintValue("StartThreshold",.97f);sprintConfig.stop=sprintValue("StopThreshold",.90f);
  sprintConfig.multiplier=sprintValue("SpeedMultiplier",2.f);sprintConfig.apPerSecond=sprintValue("APPerSecond",15.f);sprintConfig.sanitize();
  wrist_light::config.enabled=GetPrivateProfileIntA("WristLight","Enabled",1,path)!=0;
  wrist_light::config.projected=GetPrivateProfileIntA("WristLight","Projected",1,path)!=0;
  if(GetPrivateProfileIntA("WristLight","TraceProjection",0,path))
   projected_lighting::contact_trace::log=log;
  wrist_light::config.gloveMount=GetPrivateProfileIntA("WristLight","GloveMount",1,path)!=0;
  wrist_light::config.headMount=GetPrivateProfileIntA("WristLight","HeadMount",0,path)!=0;
  auto lightValue=[&](const char* key,float fallback,float lo,float hi){char text[40],def[40];sprintf_s(def,"%.3f",fallback);GetPrivateProfileStringA("WristLight",key,def,text,sizeof text,path);float v=float(atof(text));return std::isfinite(v)?std::clamp(v,lo,hi):fallback;};
  wrist_light::config.brightness=lightValue("Brightness",1.3f,0,5);wrist_light::config.angle=lightValue("BeamDegrees",32,10,90);wrist_light::config.range=lightValue("RangeMetres",35,2,50)*69.99125f;
  wrist_light::config.forward=lightValue("ForwardCm",-4.29f,-10,20)*.6999125f;wrist_light::config.above=lightValue("AboveCm",6.0f,0,10)*.6999125f;
  wrist_light::config.rgb[0]=lightValue("Red",1,0,1);wrist_light::config.rgb[1]=lightValue("Green",.93f,0,1);wrist_light::config.rgb[2]=lightValue("Blue",.78f,0,1);
  ttr120_rt_head_shadow::enabled.store(GetPrivateProfileIntA("RayTracing","PlayerHeadShadow",1,path)!=0);
  wristEnabled=false; // Thumbrest double taps and left Menu replace the cuff.
  holdState.delayMs=std::clamp(GetPrivateProfileIntA("Controls","HoldMs",1000,path),500u,2000u);
  holdState.doubleTapMs=std::clamp(GetPrivateProfileIntA("Controls","DoubleTapMs",450,path),200u,700u);
  replayHeadEnabled=GetPrivateProfileIntA("Recording","ThirdPersonHead",1,path)!=0;
  fingerGestures=GetPrivateProfileIntA("Hands","FingerGestures",1,path)!=0;
  {std::lock_guard<std::mutex> lock(comfortMutex);auto& c=comfortConfig;
   c.fingers=GetPrivateProfileIntA("Hands","IndexFingers",1,path)!=0;c.grip=GetPrivateProfileIntA("Hands","CustomGrip",0,path)!=0;c.smoothing=GetPrivateProfileIntA("Hands","Smoothing",0,path)!=0;c.walking=GetPrivateProfileIntA("Walking","Enabled",0,path)!=0;c.autoWalk=GetPrivateProfileIntA("Walking","AutoWalk",0,path)!=0;
   auto read=[&](const char* section,const char* key,float def){char text[40],fallback[40];sprintf_s(fallback,"%.3f",def);GetPrivateProfileStringA(section,key,fallback,text,sizeof text,path);return float(atof(text));};
   c.press=read("Hands","GripPress",.7f);c.release=read("Hands","GripRelease",.25f);c.smoothMs=read("Hands","SmoothingMs",12);c.walkSpeed=read("Walking","Speed",.55f);c.deadzone=read("Walking","Deadzone",.15f);c.runStart=read("Walking","RunStart",.60f);c.sprintStart=sprintConfig.start;fc_comfort::sanitize(c);
  }
  auto pouchValue=[&](const char* key,float def,float lo,float hi){char text[40],fallback[40];sprintf_s(fallback,"%.1f",def);GetPrivateProfileStringA("Weapons",key,fallback,text,sizeof(text),path);float v=float(atof(text));return (std::isfinite(v)?std::clamp(v,lo,hi):def)*.01f;};
  pouchForward=pouchValue("PouchForwardCm",40,10,70);pouchSide=pouchValue("PouchSideCm",-18,-60,60);pouchBelow=pouchValue("PouchBelowEyesCm",45,20,120);
  char tmp[40]{};GetPrivateProfileStringA("Seated","HeightOffsetCm","0",tmp,sizeof(tmp),path);const float groundOffset=float(atof(tmp))*.01f;
  heightOffset=std::isfinite(groundOffset)?std::clamp(groundOffset,-.5f,1.2f):0;
  seatOffsets[0]=heightOffset.load();
  for(int i=1;i<5;i++){GetPrivateProfileStringA("Seated",seatKeys[i],"0",tmp,sizeof(tmp),path);float v=float(atof(tmp))*.01f;seatOffsets[i]=std::isfinite(v)?std::clamp(v,-.5f,.5f):0;}
  GetPrivateProfileStringA("Seated","TargetEyeHeightCm","165",tmp,sizeof(tmp),path);desiredHeight=std::clamp(float(atof(tmp))*.01f,1.1f,2.1f);
 }
 void readFeatures(){
  featurePath=std::string(settingsPath)+".features.ini";
  uint32_t saved=0;bool exists=fc_features::read(featurePath,saved);
  if(!exists){
   bool fresh=GetPrivateProfileIntA("FeatureSetup","FirstRun",0,settingsPath)!=0;
   saved=fresh?0:(fc_features::allowedMask&~(fc_features::bit(fc_features::Book)|fc_features::bit(fc_features::Workshop)|fc_features::bit(fc_features::Command)));
   if(!fresh){
    auto clear=[&](int id,bool on){if(!on)saved&=~fc_features::bit(id);};
    clear(fc_features::Fingers,fingerGestures);clear(fc_features::Sprint,sprintConfig.enabled);
    clear(fc_features::Pouch,seatedAmmoPouch);clear(fc_features::Light,wrist_light::config.enabled);
    clear(fc_features::Hints,showSelectorPopups);clear(fc_features::Magazines,GetPrivateProfileIntA("Reload","RecoverWorldMagazines",0,settingsPath)!=0);
    clear(fc_features::Presentation,GetPrivateProfileIntA("Presentation","StableWorldPanels",0,settingsPath)!=0);
   }
  }
  featureMask=saved;addonSessionMask=saved&fc_features::addonMask;
  presentation_adapter::enabled=feature(fc_features::Presentation);floating_hud_adapter::enabled=feature(fc_features::Presentation);
  log("FEATURES saved=%d mask=%08X",exists,saved);
 }
 bool enableInputLayer(){
  wchar_t path[MAX_PATH]{};if(!GetModuleFileNameW(GetModuleHandleW(L"SeatedControls.dll"),path,MAX_PATH))return false;
  auto slash=wcsrchr(path,L'\\');if(!slash)return false;*slash=0;
  std::wstring dir=std::wstring(path)+L"\\SeatedControls";
  if(GetFileAttributesW((dir+L"\\SeatedInput.json").c_str())==INVALID_FILE_ATTRIBUTES)return false;
  // xNVSE loads us before TTWVR creates its XR instance. Process-local discovery
  // makes an ordinary MO2 archive install sufficient; no registry changes.
  bool ok=layer_discovery::append(L"XR_API_LAYER_PATH",dir,true)&&layer_discovery::append(L"XR_ENABLE_API_LAYERS",L"XR_APILAYER_LOCAL_seated_controls");
  wchar_t paths[4096]{};GetEnvironmentVariableW(L"XR_API_LAYER_PATH",paths,4096);log("Input layer discovery: %ls",paths);
  return ok;
 }
 Script* compile(const char* label,const char* text,bool expression=false){auto s=expression?scripts->expression(text):scripts->compile(text);log("compile %s: %s",label,s?"OK":"FAILED");if(!s)log("source: %s",text);return s;}
 void initWristHousingScripts(){
  insert=compile("insert","string_var n\nbegin function {n}\nSetFunctionValue (InsertNode player 3 \"%z\" n)\nend");
  removeNode=compile("remove node","string_var n\nbegin function {n}\nSetFunctionValue (InsertNode player 2 \"%z\" n)\nend");
  attach=compile("attach","string_var n\nbegin function {n}\nSetFunctionValue (AttachModel player 3 \"%z\" n)\nend");
  detach=compile("detach","string_var n\nbegin function {n}\nSetFunctionValue (AttachModel player 2 \"%z\" n)\nend");
  if(!lightOn)lightOn=compile("restore light","begin function {}\nTogglePipBoyLight 1\nSetFunctionValue 1\nend");
 }
 bool init(){
  getPlayer=compile("player","player",true);getMenu=compile("menu","MenuMode",true);
  getCap=compile("center bottle cap","Caps001",true);
  rootScale=compile("tracked root scale","player.GetNifBlockScale \"Scene Root\" 1",true);
  tutorialEditorQuery=compile("tutorial editor id","ref item\nbegin function {item}\nSetFunctionValue (GetEditorID item)\nend");
  tutorialRoundsQuery=compile("tutorial rounds","player.GetCurrentAmmoRounds",true);
  tutorialCapacityQuery=compile("tutorial capacity","ref item\nbegin function {item}\nSetFunctionValue (GetWeaponClipRounds item)\nend");
  getEquipped=compile("equipped","player.GetEquippedObject 5",true);
  weaponOut=compile("weapon out","player.IsWeaponOut",true);
  dialogueTarget=compile("dialogue target","GetDialogueTarget",true);
  dialoguePartner=compile("dialogue menu partner","GetMenuTargetRef 1009",true);
  combatDisabled=compile("combat controls disabled","GetPlayerControlsDisabled 0 1 0 0 0 0 0",true);
  playerDead=compile("player dead","player.GetDead",true);
  killCameraQuery=compile("kill camera","IsInKillCam",true);
  firstPersonQuery=compile("native camera mode","IsPC1stPerson",true);
  holster=compile("holster","begin function {}\nplayer.SetWeaponOut 0\nSetFunctionValue 1\nend");
  draw=compile("draw","begin function {}\nplayer.SetWeaponOut 1\nSetFunctionValue 1\nend");
  getWeapons=compile("weapons","player.GetAllItems 40 1",true);getAid=compile("aid","player.GetAllItems 47 1",true);
  getName=compile("name","ref item\nbegin function {item}\nSetFunctionValue (GetName item)\nend");
  getModel=compile("model","ref item\nbegin function {item}\nSetFunctionValue (GetModelPath item)\nend");
  getCount=compile("count","ref item\nbegin function {item}\nSetFunctionValue (player.GetItemCount item)\nend");
  getDimension=compile("dimensions","ref item\nbegin function {item}\nSetFunctionValue (GetObjectDimensions X item + GetObjectDimensions Y item + GetObjectDimensions Z item)\nend");
  initWristHousingScripts();
  equip=compile("equip or consume","ref item\nint weapon\nbegin function {item,weapon}\nif player.GetItemCount item > 0\nplayer.EquipItemAlt item 0 1\nif weapon\nplayer.SetWeaponOut 1\nendif\nSetFunctionValue 1\nelse\nSetFunctionValue 0\nendif\nend");
  if(ttr_field::v131Selected()){
   releaseWheelCue=compile("stow blocked pool cue",R"(begin function {}
if eval player.IsWeaponOut == 0 && (player.GetEquippedObject 5) == (StringToRef "00004346") && (player.GetItemCount (StringToRef "00004346")) > 0
    player.UnequipItem (StringToRef "00004346") 0 1
    SetFunctionValue 1
endif
end)");
   restoreWheelCue=compile("recover blocked pool cue",R"(begin function {}
if eval player.IsWeaponOut == 0 && (player.GetEquippedObject 5) == 0 && (player.GetItemCount (StringToRef "00004346")) > 0
    player.EquipItem (StringToRef "00004346") 0 1
    SetFunctionValue 1
endif
end)");
  }
  notice=compile("notice","string_var text\nbegin function {text}\nMessageExAlt 2 \"%z\" text\nSetFunctionValue 1\nend");
  getInventoryRefs=compile("owned item instances","ref item\nbegin function {item}\nSetFunctionValue (player.GetInvRefsForItem item)\nend");
  // Selected refs are already in the player cell. MoveTo queues relocation and
  // can strand their rendered root after a native grab/release. SetPosEx performs
  // one synchronous reference + collision placement before native pickup.
  moveRef=compile("position selected item","ref target\nfloat x\nfloat y\nfloat z\nbegin function {target,x,y,z}\ntarget.SetPosEx x y z\nSetFunctionValue 1\nend");
  takeRef=compile("return selected item","ref target\nbegin function {target}\ntarget.Activate player\nSetFunctionValue 1\nend");
  sprintAP=compile("sprint AP","player.GetAV ActionPoints",true);
  lightOn=fc::nvse::loadFunction(*scripts, "Player/RestoreLight");
  sprintDrain=fc::nvse::loadFunction(*scripts, "Player/DrainSprintAP");
  sprintAllowed=compile("sprint allowed","(player.GetDead == 0) && (player.IsSneaking == 0) && (player.IsSwimming == 0) && (player.GetAV InventoryWeight <= player.GetAV CarryWeight) && (GetPlayerControlsDisabled == 0)",true);
  ready=getPlayer&&getMenu&&getWeapons&&getAid&&getName&&getModel&&getCount&&insert&&removeNode&&attach&&detach&&equip&&notice&&rootScale&&getEquipped&&weaponOut&&holster&&draw&&getInventoryRefs&&inventoryRef&&moveRef&&takeRef;
  log("script initialization %s",ready?"READY":"FAILED; controls left unchanged");return ready;
 }
 bool pos(const char* name,int mode,Vec& out){
  static std::unordered_map<std::string,Script*> cache;
  std::string key=std::string(name)+std::to_string(mode);auto& query=cache[key];
  if(!query){std::string text="player.GetNifBlockTranslation \""+std::string(name)+"\" 1 "+std::to_string(mode);query=compile(key.c_str(),text.c_str(),true);}
  Element e;if(!call(query,e)||e.type!=4||!e.value.array){log("position %s mode%d failed type=%u array=%p",name,mode,e.type,e.value.array);release(e);return false;}
  auto count=arrays->size(e.value.array);if(count!=3){log("position %s mode%d size=%u",name,mode,count);release(e);return false;}
  Element coords[3];bool ok=arrays->elements(e.value.array,coords,nullptr);if(ok&&coords[0].type==1&&coords[1].type==1&&coords[2].type==1)out={float(coords[0].value.number),float(coords[1].value.number),float(coords[2].value.number)};else ok=false;
  for(auto& c:coords)release(c);release(e);return ok;
 }

 Form* playerForm(){Element e;Form* p=nullptr;if(call(getPlayer,e)&&e.type==2)p=e.value.form;release(e);return p;}
 // WIP native-worldmag bridge: existing scripts only, no per-drop compilation.
 void* __cdecl worldmagPlayer() noexcept {
  if(!ready||!loaded||!gestureGameplayAllowed||!enabled||selectorOpen||heightMenu||weaponTransition||controlsEditor||selectedRef)return nullptr;
  auto vehicleModule=GetModuleHandleW(L"FilthyCasualVehicles.dll");
  auto vehicleActive=vehicleModule?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(vehicleModule,"FC_VehicleActive")):nullptr;
  if(vehicleModule&&(!vehicleActive||vehicleActive()))return nullptr;
  {std::lock_guard<std::mutex> lock(inputMutex);if(GetTickCount64()-input.time>=500||!input.h[0].active||!input.h[1].active)return nullptr;}
  Element menu;bool ok=call(getMenu,menu)&&menu.type==1&&menu.value.number==0;release(menu);
  return ok?playerForm():nullptr;
 }
 bool __cdecl worldmagInventory(void* player,void* ammo,int* out) noexcept {
  if(!ready||!getCount||!player||!ammo||!out)return false;
  Element e;bool ok=call(getCount,e,static_cast<Form*>(ammo));
  double count=ok&&e.type==1?e.value.number:-1;release(e);
  if(!std::isfinite(count)||count<0||count>INT_MAX||std::floor(count)!=count)return false;
  *out=int(count);return true;
 }


 // First physical-magazine slice. World references retain engine collision;
 // only their visible geometry is replaced by a separately retained clone.
 struct PhysicalMag {unsigned refID=0,weaponID=0,ammoID=0;bool wasHeld=false,wasNearPouch=false,identityDirty=false;int lastHeldHand=-1;ULONGLONG identityAt=0,contactAt=0;float contactDistance=-1;int contactHand=-1;unsigned contactWeapon=0;void* visual=nullptr;scene::Transform pose{};Vec center{},velocity{};ULONGLONG born=0;bool attached=false;std::string cache;scene::Transform relative{};bool restoring=false;bool fullModel=false,modelAssigned=false;bool metadataDirty=false;ULONGLONG retryAt=0,metadataAt=0;};
 std::vector<PhysicalMag> physicalMags;
 bool physicalPartsEnabled=false;
 Script *partSet=nullptr,*partGet=nullptr,*partKeys=nullptr,*partErase=nullptr,*partModel=nullptr,*partIdentitySet=nullptr,*partIdentityGet=nullptr,*removeEmptyPart=nullptr;ULONGLONG partDiscoverAt=0;
 bool initPartMetadata(){
  if(partSet&&partGet&&partKeys&&partErase&&partModel&&partIdentitySet&&partIdentityGet&&removeEmptyPart)return true;
  static bool attempted=false;if(attempted)return false;attempted=true;
  partSet=compile("save part appearance","ref target\nstring_var value\nbegin function {target,value}\ntarget.RefMapSetStr \"_FC_PhysicalReload_v1\" \"$value\"\nSetFunctionValue 1\nend");
  partGet=compile("read part appearance","ref target\nbegin function {target}\nSetFunctionValue (target.RefMapGetStr \"_FC_PhysicalReload_v1\")\nend");
  partKeys=compile("part appearance keys","RefMapKeys \"_FC_PhysicalReload_v1\"",true);
  partErase=compile("forget removed part appearance","ref target\nbegin function {target}\ntarget.RefMapErase \"_FC_PhysicalReload_v1\"\ntarget.RefMapErase \"_FC_PhysicalReloadWeapon\"\ntarget.RefMapErase \"_FC_PhysicalReloadAmmo\"\nSetFunctionValue 1\nend");
  partModel=compile("physical part model","ref target\nstring_var value\nbegin function {target,value}\ntarget.SetRefrModelPath \"$value\"\nSetFunctionValue 1\nend");
  partIdentitySet=compile("part source identity","ref target\nstring_var key\nref source\nbegin function {target,key,source}\ntarget.RefMapSetRef \"$key\" source\nSetFunctionValue 1\nend");
  partIdentityGet=compile("read part source identity","ref target\nstring_var key\nbegin function {target,key}\nSetFunctionValue (target.RefMapGetRef \"$key\")\nend");
  removeEmptyPart=compile("consume original empty carrier","ref base\nbegin function {base}\nplayer.RemoveItem base 1 1\nSetFunctionValue 1\nend");
  return partSet&&partGet&&partKeys&&partErase&&partModel&&partIdentitySet&&partIdentityGet&&removeEmptyPart;
 }
 unsigned partIdentity(Form* ref,const char* key){Element e;unsigned id=0;if(call(partIdentityGet,e,ref,key)&&e.type==2&&e.value.form)id=e.value.form->id;release(e);return id;}
 void rememberIdentity(PhysicalMag& m,Form* ref){
  m.identityDirty=false;m.identityAt=GetTickCount64();
  const char* keys[]={"_FC_PhysicalReloadWeapon","_FC_PhysicalReloadAmmo"};unsigned ids[]={m.weaponID,m.ammoID};
  for(int i=0;i<2;i++)if(auto source=static_cast<Form*>(physical_reload_adapter::lookup(ids[i]))){Element e;call(partIdentitySet,e,ref,keys[i],source);release(e);if(partIdentity(ref,keys[i])!=ids[i]){m.identityDirty=true;log("PHYSICAL MAG identity write failed ref=%08X key=%s",m.refID,keys[i]);}}
 }
 bool rememberPart(PhysicalMag& m){
  m.metadataDirty=true;m.metadataAt=GetTickCount64();
  auto ref=static_cast<Form*>(physical_reload_adapter::lookup(m.refID));if(!ref||!initPartMetadata()||m.cache.size()<68)return false;
  std::ostringstream text;text<<std::setprecision(9)<<(m.fullModel?"2 ":"1 ")<<((m.attached||m.restoring)?2:1)<<" "<<m.cache.substr(m.cache.size()-68,64);
  const auto& transform=(m.attached||m.restoring)?m.relative:m.pose;const auto values=reinterpret_cast<const float*>(&transform);
  for(unsigned i=0;i<13;i++)text<<" "<<values[i];
  text<<" "<<m.center.x<<" "<<m.center.y<<" "<<m.center.z<<" "<<m.velocity.x<<" "<<m.velocity.y<<" "<<m.velocity.z;
  const auto value=text.str();Element result;bool written=call(partSet,result,ref,value.c_str());release(result);bool ok=written&&string(partGet,ref)==value;if(!ok)log("PHYSICAL MAG metadata roundtrip failed ref=%08X stored=%s",m.refID,string(partGet,ref).substr(0,100).c_str());m.metadataDirty=!ok;return ok;
 }
 Form* emptyReloadPart(){
  static Script* query=nullptr;static bool tried=false;
  if(!tried){tried=true;query=compile("empty reload part","GetFormFromMod \"Filthy Casual Reload Parts.esp\" \"000800\"",true);}
  Element e;Form* base=nullptr;if(query&&call(query,e)&&e.type==2)base=e.value.form;release(e);return base&&base->type==31?base:nullptr;
 }
 bool __cdecl commitPhysicalMag(const physical_reload_adapter::Drop& d);
 int __cdecl recoverPhysicalMag(void* player,int hand);
 const char* installPhysicalParts(){
  // This exact upstream build owns world magazines. Never install competing
  // release/recovery hooks, including under the old private test override.
  physicalPartsEnabled=false;
  return "disabled: upstream TTR owns dropped ammunition";
 }

 void discoverParts(){
  if(!ready||!loaded||!initPartMetadata())return;Element e;
  if(call(partKeys,e)&&e.type==4&&e.value.array){auto n=arrays->size(e.value.array);if(n<=8192){std::vector<Element> entries(n);if(arrays->elements(e.value.array,entries.data(),nullptr))for(auto& key:entries){
   auto ref=key.type==2?key.value.form:nullptr;if(!ref||(ref->flags&0x20))continue;
   if(std::any_of(physicalMags.begin(),physicalMags.end(),[&](const PhysicalMag& m){return m.refID==ref->id;}))continue;
   std::istringstream text(string(partGet,ref));unsigned version=0,mode=0;std::string digest;PhysicalMag m{};text>>version>>mode>>digest;
   if((version!=1&&version!=2)||(mode!=1&&mode!=2)||digest.size()!=64||digest.find_first_not_of("0123456789abcdef")!=std::string::npos)continue;
   auto& transform=mode==1?m.pose:m.relative;auto values=reinterpret_cast<float*>(&transform);bool valid=true;
   for(unsigned i=0;i<13;i++){if(!(text>>values[i])||!std::isfinite(values[i]))valid=false;}
   if(!(text>>m.center.x>>m.center.y>>m.center.z>>m.velocity.x>>m.velocity.y>>m.velocity.z))valid=false;
   if(!valid||!std::isfinite(m.center.x)||!std::isfinite(m.center.y)||!std::isfinite(m.center.z)||transform.scale<=0||transform.scale>100)continue;
   m.fullModel=version==2;m.refID=ref->id;m.cache="FilthyCasualLocal\\Reload\\"+digest+".nif";m.restoring=mode==2;m.born=GetTickCount64();
   m.weaponID=partIdentity(ref,"_FC_PhysicalReloadWeapon");m.ammoID=partIdentity(ref,"_FC_PhysicalReloadAmmo");
   physicalMags.push_back(std::move(m));log("PHYSICAL MAG discovered appearance ref=%08X mode=%u",ref->id,mode);
  }for(auto& key:entries)release(key);}}
  release(e);
 }

 std::vector<std::string> partSourceModels(Form* weapon,Form* ammo=nullptr){
  std::vector<std::string> paths;
  auto add=[&](Form* form){if(!form)return;auto path=string(getModel,form);if(path.empty())return;path="meshes\\"+path;if(std::find(paths.begin(),paths.end(),path)==paths.end())paths.push_back(path);};
  if(weapon&&weapon->type==40){for(unsigned offset=0x250;offset<0x270;offset+=4)add(scene::field<Form*>(weapon,offset));add(weapon);}add(ammo);return paths;
 }
 bool __cdecl commitPhysicalMag(const physical_reload_adapter::Drop& d){
  if(!ready||!loaded||!initPartMetadata())return false;
  auto carrier=physical_reload_adapter::loadVisual("meshes\\FilthyCasual\\reload-carrier.nif");if(!carrier)return false;scene::retain(carrier);
  auto model=physical_reload_adapter::clone(d.visual);if(!model){scene::release(carrier);return false;}scene::retain(model);
  Element sourceWeapon;Form* weapon=nullptr;if(call(getEquipped,sourceWeapon)&&sourceWeapon.type==2)weapon=sourceWeapon.value.form;
  auto sources=partSourceModels(weapon,static_cast<Form*>(d.ammo));release(sourceWeapon);
  if(!physical_reload_adapter::restoreAuthoredUV(model,sources)){log("PHYSICAL MAG authored UV restore failed (%u paths); left native",unsigned(sources.size()));for(auto& path:sources)log("PHYSICAL MAG UV source %s",path.c_str());scene::release(model);scene::release(carrier);return false;}
  physical_reload_adapter::stripControllers(model);
  scene::Transform identity{};identity.r[0][0]=identity.r[1][1]=identity.r[2][2]=1;identity.scale=1;
  scene::local(carrier)=identity;scene::local(model)=identity;scene::local(model).scale=d.pose.scale;scene::update(model);
  std::vector<scene::Box> meshes;scene::boxes(model,meshes);if(meshes.empty()){scene::release(model);scene::release(carrier);return false;}
  Vec extent;auto center=scene::boxCenter(meshes,&extent);auto half=extent*.5f;half={std::max(.3f,half.x),std::max(.3f,half.y),std::max(.3f,half.z)};
  auto target=d.pose;target.p=d.pose.p+scene::rotate(d.pose,center);target.scale=1;
  if(auto visual=scene::find(carrier,"FCReloadCarrierVisual")){scene::retain(visual);reinterpret_cast<void(__thiscall*)(void*,void*)>(scene::field<void**>(carrier,0)[0xE8/4])(carrier,visual);scene::release(visual);}
  scene::moveParent(model,carrier);scene::local(model).p=center*-1.f;scene::field<unsigned>(model,0x30)&=~1u;scene::update(carrier);
  const auto folder=gameDirectory+"Data\\meshes\\FilthyCasualLocal\\Reload";
  CreateDirectoryA((gameDirectory+"Data\\meshes").c_str(),nullptr);CreateDirectoryA((gameDirectory+"Data\\meshes\\FilthyCasualLocal").c_str(),nullptr);CreateDirectoryA(folder.c_str(),nullptr);
  const auto temporary=folder+"\\pending-"+std::to_string(GetCurrentProcessId())+".nif";
  bool exported=physical_reload_adapter::exportVisual(carrier,temporary.c_str());scene::release(model);scene::release(carrier);
  if(exported)exported=physical_reload_adapter::fitCarrierFile(temporary.c_str(),half);
  auto digest=exported?physical_reload_adapter::hashFile(temporary.c_str()):std::string{};
  if(digest.empty()){log("PHYSICAL MAG fitted model cache failed; transaction left native");return false;}
  const auto cache="FilthyCasualLocal\\Reload\\"+digest+".nif";const auto finalPath=folder+"\\"+digest+".nif";
  if(GetFileAttributesA(finalPath.c_str())!=INVALID_FILE_ATTRIBUTES)DeleteFileA(temporary.c_str());else if(!MoveFileA(temporary.c_str(),finalPath.c_str()))return false;
  auto before=d.ammo?number(getCount,static_cast<Form*>(d.ammo)):0;
  if(before<d.rounds)return false;
  Form* ref=nullptr;
  if(d.rounds){ref=static_cast<Form*>(physical_reload_adapter::dropAmmo(d.player,d.ammo,unsigned(d.rounds)));}
  else {
   if(auto base=emptyReloadPart())ref=static_cast<Form*>(physical_reload_adapter::placeEmpty(d.player,base));
  }
  if(!ref){
   const auto after=d.ammo?number(getCount,static_cast<Form*>(d.ammo)):0;
   if(after!=before){log("PHYSICAL MAG unresolved reference after debit %.0f->%.0f; native second debit suppressed",before,after);return true;}
   return false;
  }
  // Native RemoveItem owns the inventory transaction and creates the reference.
  // Position after 3D creation; MoveTo queues a relocation that can overwrite SetPos.
  PhysicalMag part{};part.refID=ref->id;part.pose=target;part.velocity=d.velocity;part.born=GetTickCount64();part.cache=cache;part.fullModel=true;physicalMags.push_back(std::move(part));
  auto& created=physicalMags.back();Element equipped;if(call(getEquipped,equipped)&&equipped.type==2&&equipped.value.form)created.weaponID=equipped.value.form->id;release(equipped);created.ammoID=d.ammo?static_cast<Form*>(d.ammo)->id:0;rememberIdentity(created,ref);
  rememberPart(created);
  physical_reload_adapter::lastRefID=ref->id;
  log("PHYSICAL MAG ref=%08X ammo=%08X rounds=%d inventory=%.0f->%.0f",ref->id,d.ammo?static_cast<Form*>(d.ammo)->id:0,d.rounds,before,d.ammo?number(getCount,static_cast<Form*>(d.ammo)):0);
  return true;
 }

 bool takePhysicalPart(PhysicalMag& m,Form* ref,void* player,bool held){
  auto base=scene::field<Form*>(ref,0x20);bool empty=base&&base==emptyReloadPart();
  if(!base||(!empty&&(base->type!=41||base->id!=m.ammoID)))return false;
  int count=empty?1:int(physical_reload_adapter::stackCount(ref));if(count<1||count>10000)return false;
  double before=number(getCount,base);unsigned id=m.refID;
  // Retire all associations while the exact reference is still alive. Native
  // Activate may destroy it synchronously. A failed transfer restores metadata
  // only if this same live reference remains; never dereference a freed ref.
  auto restoreMetadata=[&](){auto live=static_cast<Form*>(physical_reload_adapter::lookup(id));if(live==ref&&!(live->flags&0x20)){rememberPart(m);rememberIdentity(m,live);}};
  number(partErase,ref);
  if(!string(partGet,ref).empty()||partIdentity(ref,"_FC_PhysicalReloadWeapon")||partIdentity(ref,"_FC_PhysicalReloadAmmo")){restoreMetadata();return false;}
  if(held){if(!build_adapter::stowSelectedGrab(player,ref)){restoreMetadata();return false;}}
  else reinterpret_cast<void(__thiscall*)(void*,void*,int,int,int)>(0x573170)(ref,player,0,0,1);
  double after=number(getCount,base);
  if(after-before!=count){log("PHYSICAL MAG recovery inventory mismatch ref=%08X %.0f->%.0f expected=%d",id,before,after,count);restoreMetadata();return false;}
  if(empty){number(removeEmptyPart,base);if(number(getCount,base)!=before){log("PHYSICAL MAG empty carrier removal failed ref=%08X",id);return false;}}
  m.wasHeld=false;m.wasNearPouch=false;m.refID=0;
  log("PHYSICAL MAG recovered ref=%08X rounds=%d",id,empty?0:count);return true;
 }
 int __cdecl recoverPhysicalMag(void* player,int hand){
  if(!ready||!loaded||!gestureGameplayAllowed||!player||!initPartMetadata())return -1;auto b=build_adapter::heldModule();
  physical_reload_adapter::recoverStage=4;
  auto first=b[0x1538805]?static_cast<Form*>(*reinterpret_cast<void**>(b+0x15395E0)):nullptr;
  auto second=b[0x15388D4]?static_cast<Form*>(*reinterpret_cast<void**>(b+0x15388DC)):nullptr;
  physical_reload_adapter::recoverStage=5;
  auto ref=first?first:second;if(!ref||(first&&second&&first!=second))return -1;
  physical_reload_adapter::recoverStage=6;
  int heldHand=*reinterpret_cast<int*>(b+(first?0x1035E60:0x15388D8));if(heldHand!=hand)return -1;
  physical_reload_adapter::recoverStage=7;
  auto it=std::find_if(physicalMags.begin(),physicalMags.end(),[&](const PhysicalMag& m){return m.refID==ref->id;});
  if(it==physicalMags.end()||!it->weaponID||!it->ammoID)return -1;
  physical_reload_adapter::recoverStage=8;
  Element equipped;unsigned weapon=0;if(call(getEquipped,equipped)&&equipped.type==2&&equipped.value.form)weapon=equipped.value.form->id;release(equipped);
  auto ammo=static_cast<Form*>(reinterpret_cast<void*(__cdecl*)(void*)>(b+0x37F910)(player));
  physical_reload_adapter::recoverStage=9;
  if(weapon!=it->weaponID||!ammo||ammo->id!=it->ammoID)return -1;
  physical_reload_adapter::recoverStage=10;
  auto base=scene::field<Form*>(ref,0x20);bool empty=base==emptyReloadPart();if(!empty&&base!=ammo)return -1;
  physical_reload_adapter::recoverStage=11;
  int count=empty?0:int(physical_reload_adapter::stackCount(ref));int capacity=reinterpret_cast<int(__cdecl*)()>(b+0x3852E0)();
  if(count<0||count>capacity||capacity<1)return -1;
  // Actual native grab ownership is the pickup/catch event. Hand over now,
  // not only after approaching the well with an arbitrary physics grab pose.
  // The native initializer computes this weapon's held offset and orientation.
  physical_reload_adapter::recoverStage=16;
  if(!takePhysicalPart(*it,ref,player,true))return -1;
  return count;
 }
 bool nearPhysicalPouch(void* ref){
  auto b=physical_reload_adapter::module;auto reloadSettings=build_adapter::liveReloadSettings();if(!b||!reloadSettings||reloadSettings[0x4a0]!=1)return false;
  auto pouch=*reinterpret_cast<void**>(b+0x19F6864);auto root=scene::root(ref);
  if(!build_adapter::readPouchNode(pouch).readable&&!*reinterpret_cast<int*>(b+0x19F6948))pouch=*reinterpret_cast<void**>(b+0x19F6850);
  if(!root||!build_adapter::readPouchNode(pouch).readable)return false;
  auto pose=scene::world(pouch);auto center=pose.p+scene::rotate(pose,*reinterpret_cast<Vec*>(b+0x19F6854))*pose.scale;
  auto bound=scene::field<float*>(root,0x20);if(!bound)return false;
  float threshold=*reinterpret_cast<float*>(reloadSettings+0x4d0)**reinterpret_cast<float*>(reloadSettings+0x28);
  float distance=scene::distance(center,{bound[0],bound[1],bound[2]});
  return std::isfinite(threshold)&&threshold>0&&std::isfinite(distance)&&distance<threshold;
 }
 void tickPhysicalMags(){
  if(!physicalPartsEnabled)return;
  if(!build_adapter::heldModule())return;
  if(GetTickCount64()-partDiscoverAt>3000){partDiscoverAt=GetTickCount64();discoverParts();}
  for(auto it=physicalMags.begin();it!=physicalMags.end();){auto ref=static_cast<Form*>(physical_reload_adapter::lookup(it->refID));
   if(!it->refID||(ref&&(ref->flags&0x20))){if(partErase&&ref)number(partErase,ref);if(it->visual)scene::release(it->visual);it=physicalMags.erase(it);}else ++it;}
  Input partInput;{std::lock_guard<std::mutex> lock(inputMutex);partInput=input;}
  for(auto& m:physicalMags){if(!m.refID)continue;
   auto ref=static_cast<Form*>(physical_reload_adapter::lookup(m.refID));if(!ref)continue;
   if(m.metadataDirty&&GetTickCount64()-m.metadataAt>1000)rememberPart(m);
   if(m.identityDirty&&GetTickCount64()-m.identityAt>1000)rememberIdentity(m,ref);
   bool held=physical_reload_adapter::isHeld(ref);bool nearPouch=nearPhysicalPouch(ref);
   m.contactAt=0;m.contactDistance=-1;m.contactHand=-1;m.contactWeapon=0;
   if(held&&gestureGameplayAllowed&&physical_reload_adapter::module){
    auto root=scene::root(ref);scene::Transform rest{};auto reloadSettings=build_adapter::liveReloadSettings();
    if(reloadSettings&&reloadSettings[0x4a0]==1&&build_adapter::readPouchNode(root).readable&&physical_reload_adapter::installedRest(rest)){
     auto bound=scene::field<float*>(root,0x20);float units=*reinterpret_cast<float*>(reloadSettings+0x28);
     if(bound&&std::isfinite(units)&&units>1){m.contactDistance=scene::distance({bound[0],bound[1],bound[2]},rest.p)/units;if(std::isfinite(m.contactDistance)&&m.contactDistance<=.12f){
      auto b=physical_reload_adapter::module;m.contactHand=(b[0x1538805]&&*reinterpret_cast<void**>(b+0x15395E0)==ref)?*reinterpret_cast<int*>(b+0x1035E60):build_adapter::grabbedHand();
      Element equipped;if(call(getEquipped,equipped)&&equipped.type==2&&equipped.value.form)m.contactWeapon=equipped.value.form->id;release(equipped);m.contactAt=GetTickCount64();
     }}
    }
   }
   if(m.wasHeld&&!held&&m.wasNearPouch&&nearPouch&&m.weaponID&&m.ammoID&&m.lastHeldHand>=0&&partInput.h[m.lastHeldHand].active&&partInput.h[m.lastHeldHand].grip<.2f&&GetTickCount64()-partInput.time<100&&gestureGameplayAllowed){if(takePhysicalPart(m,ref,playerForm(),false)){physical_reload_adapter::recoveredPouch++;continue;}}
   if(held){auto b=physical_reload_adapter::module;m.lastHeldHand=(b&&b[0x1538805]&&*reinterpret_cast<void**>(b+0x15395E0)==ref)?*reinterpret_cast<int*>(b+0x1035E60):build_adapter::grabbedHand();}
   m.wasHeld=held;m.wasNearPouch=held&&nearPouch;
   auto root=scene::root(ref);
   if(m.fullModel){
    // Once native pickup owns a pending ref, its current pose wins. Never apply
    // delayed release placement or momentum to an already-held world object.
    if(!m.attached&&!m.restoring&&physical_reload_adapter::isHeld(ref)){
     m.restoring=true;m.relative=root?scene::local(root):m.pose;rememberPart(m);
    }
    if(m.attached&&root!=m.visual){scene::release(m.visual);m.visual=nullptr;m.attached=false;m.restoring=true;m.modelAssigned=false;m.retryAt=0;}
    if(m.restoring&&!root)continue; // JIP clears per-reference paths on destruction; wait for the returning object.
    if(!m.modelAssigned){
     if(physical_reload_adapter::isHeld(ref)||GetTickCount64()<m.retryAt)continue;m.retryAt=GetTickCount64()+3000;
     if(GetFileAttributesA((gameDirectory+"Data\\meshes\\"+m.cache).c_str())==INVALID_FILE_ATTRIBUTES)continue;
     auto candidateCache=m.cache;if(!physical_reload_adapter::worldCache(gameDirectory+"Data\\meshes\\",candidateCache,partSourceModels(static_cast<Form*>(physical_reload_adapter::lookup(m.weaponID)),static_cast<Form*>(physical_reload_adapter::lookup(m.ammoID)))))continue;
     auto checked=physical_reload_adapter::loadVisual(("meshes\\"+candidateCache).c_str());if(!checked)continue;scene::retain(checked);bool fitted=!scene::find(checked,"FCReloadCarrierVisual")&&strcmp(scene::name(checked),"FCReloadPart")==0;scene::release(checked);if(!fitted)continue;
     if(number(partModel,ref,candidateCache.c_str())!=1)continue;
     if(candidateCache!=m.cache){m.cache=candidateCache;rememberPart(m);log("PHYSICAL MAG migrated world shader ref=%08X",m.refID);}
     m.modelAssigned=true;m.retryAt=0;if(root)physical_reload_adapter::rebuildReference(ref);continue;
    }
    if(!root||m.attached)continue;
    if(strcmp(scene::name(root),"FCReloadPart")||scene::find(root,"FCReloadCarrierVisual")){if(GetTickCount64()>m.retryAt){m.retryAt=GetTickCount64()+3000;physical_reload_adapter::rebuildReference(ref);}continue;}
    if(!m.restoring){
     static Script* place=nullptr;if(!place)place=compile("place fitted part","ref target\nfloat x\nfloat y\nfloat z\nfloat ax\nfloat ay\nfloat az\nbegin function {target,x,y,z,ax,ay,az}\ntarget.SetAngleEx ax ay az 1\ntarget.SetPosEx x y z\nSetFunctionValue 1\nend");
     constexpr float deg=57.295779513f;const auto& r=m.pose.r;
     auto ax=std::atan2(r[2][1],r[2][2])*deg,ay=-std::asin(std::clamp(r[2][0],-1.f,1.f))*deg,az=std::atan2(r[1][0],r[0][0])*deg;
     if(!place||number(place,ref,bits(m.pose.p.x),bits(m.pose.p.y),bits(m.pose.p.z),bits(ax),bits(ay),bits(az))!=1)continue;
     physical_reload_adapter::momentum(root,m.velocity);
    }
    m.visual=root;scene::retain(root);m.attached=true;m.relative=scene::local(root);rememberPart(m);log("PHYSICAL MAG fitted model ready ref=%08X restored=%d",m.refID,m.restoring?1:0);continue;
   }
   if(m.attached&&(!root||scene::parent(m.visual)!=root)){scene::release(m.visual);m.visual=nullptr;m.attached=false;m.restoring=true;}
   if(!root||m.attached)continue;
   if(!reinterpret_cast<void*(__thiscall*)(void*)>(scene::field<void**>(root,0)[3])(root))continue;
   if(!m.visual&&!m.cache.empty()){if(GetTickCount64()<m.retryAt)continue;m.retryAt=GetTickCount64()+3000;m.visual=physical_reload_adapter::loadVisual(("meshes\\"+m.cache).c_str());if(m.visual)scene::retain(m.visual);}
   if(m.restoring){
    if(!m.visual)continue;
    std::vector<scene::Box> donor;scene::boxes(root,donor);if(donor.empty())continue;
    scene::moveParent(m.visual,root);scene::local(m.visual)=m.relative;scene::field<unsigned>(m.visual,0x30)&=~1u;scene::update(m.visual);
    for(auto& box:donor)scene::field<unsigned>(box.node,0x30)|=1;scene::update(root);
    m.attached=true;log("PHYSICAL MAG restored appearance ref=%08X",m.refID);continue;
   }
   if(!m.visual)continue;
   if(!reinterpret_cast<void*(__thiscall*)(void*)>(scene::field<void**>(root,0)[3])(root)){log("PHYSICAL MAG visual refused non-NiNode root %08X",m.refID);continue;}
   static bool triedPosition=false;static Script* positionPart=nullptr;
   if(!triedPosition){triedPosition=true;positionPart=compile("position physical part","ref target\nfloat x\nfloat y\nfloat z\nbegin function {target,x,y,z}\ntarget.SetPosEx x y z\nSetFunctionValue 1\nend");}
   if(!positionPart)continue;
   const auto target=m.pose.p+scene::rotate(m.pose,m.center)*m.pose.scale;
   if(number(positionPart,ref,bits(target.x),bits(target.y),bits(target.z))!=1)continue;
   // Preserve donor root and its native Havok collision. Cull only donor meshes.
   std::vector<scene::Box> donor;scene::boxes(root,donor);if(donor.empty())continue;
   auto donorCenter=scene::boxCenter(donor);auto wanted=m.pose;
   wanted.p=donorCenter-scene::rotate(wanted,m.center)*wanted.scale;
   scene::moveParent(m.visual,root);scene::field<unsigned>(m.visual,0x30)&=~1u;
   if(!scene::setWorld(m.visual,wanted)){log("PHYSICAL MAG placement failed; donor retained %08X",m.refID);continue;}
   for(auto& mesh:donor)scene::field<unsigned>(mesh.node,0x30)|=1;
   scene::update(root);
   log("PHYSICAL MAG attach delay=%llu ms rootDelta=%.3f",GetTickCount64()-m.born,scene::distance(donorCenter,m.pose.p));
   physical_reload_adapter::momentum(root,m.velocity);
   m.relative=scene::local(m.visual);m.attached=true;rememberPart(m);log("PHYSICAL MAG visual attached ref=%08X root=%p clone=%p",m.refID,root,m.visual);
  }
 }
 void clearPhysicalMags(){for(auto& m:physicalMags)if(m.visual)scene::release(m.visual);physicalMags.clear();partDiscoverAt=0;physical_reload_adapter::lastRefID=0;}



 namespace bottle_host {
  bool empties(){return feature(fc_features::Bottles);}
  bool glass(){return feature(fc_features::Glass);}
  Form* held(){return static_cast<Form*>(build_adapter::grabbedItem());}
  Form* lookup(unsigned id){return static_cast<Form*>(physical_reload_adapter::lookup(id));}
  bool handedOver(unsigned id){return pendingDrop.id==id||suspendedDrop.id==id;}
  void trace(Form* ref,bool held){
   auto root=scene::root(ref);auto b=bottle_impact_adapter::body(root);auto wp=scene::world(root).p;auto rp=scene::field<Vec>(ref,0x30);Vec hp{};unsigned mt=0;if(b){hp=scene::field<Vec>(b,0x120);mt=scene::field<unsigned char>(b,0xE8);}log("BOTTLE POSE ref=%08X held=%d root=%.3f %.3f %.3f refpos=%.3f %.3f %.3f body=%p hk=%.3f %.3f %.3f motion=%u nodeflags=%08X collision=%04X local=%.3f %.3f %.3f",ref->id,held,wp.x,wp.y,wp.z,rp.x,rp.y,rp.z,b,hp.x,hp.y,hp.z,mt,scene::field<unsigned>(root,0x30),scene::field<void*>(root,0x1C)?scene::field<unsigned short>(scene::field<void*>(root,0x1C),0xC):0,scene::local(root).p.x,scene::local(root).p.y,scene::local(root).p.z);
  if(held&&build_adapter::inventory120){
   scene::Transform grip{};
   if(held_pose_adapter::grip(grip)){
    const auto at=held_pose_adapter::relative(grip,scene::world(scene::root(ref))).p;
    auto module=build_adapter::inventory120;Vec target{},origin{};
    memcpy(&target,module+held_pose_adapter::target120(),sizeof target);memcpy(&origin,module+ttr_field::get().rootPosition,sizeof origin);
    log("BOTTLE HOLD ref=%08X hand=%.3f %.3f %.3f target=%.3f %.3f %.3f origin=%.3f %.3f %.3f",ref->id,at.x,at.y,at.z,target.x,target.y,target.z,origin.x,origin.y,origin.z);
   }
  }
  }
 }
#include "fragile_bottles.inl"
#include "heavy_throws.inl"
 void clearPreview(Preview& p){
  p.pin.restore();
  if(p.attached)number(detach,p.attachment.c_str());
  if(p.inserted)number(removeNode,p.holder.c_str());
  p={};
 }
 void clearPreviews(){for(auto& p:previews)clearPreview(p);}
 void forgetHeldAid(){held_pose_adapter::pending=false;stickyAidButtons=false;mouthGate.reset();mouthDistance=-1;heldFood=false;aidConfirmAt=0;aidHand=-1;aidGripLatch=false;aidDropPending=false;pendingDrop={};selectedRef=nullptr;heldAid={};}
 void beginAidDrop(Form* ref,Form* player){
  pendingDrop={ref->id,ref,heldAid.form,player};
  aidDropPending=true;
 }
 void returnAidDrop(const AidDrop& drop,Form* player){
  auto ref=drop.resolve(player);
  if(!ref){log("AID RETURN skipped stale or inactive ref=%08X",drop.id);return;}
  // Stowing a native grab and activating a loose item are mutually exclusive.
  // Never add a copy, even if a mod intercepts the activation.
  const bool held=build_adapter::grabbedItem()==ref;
  const bool sent=held ? build_adapter::stowSelectedGrab(player,ref) : number(takeRef,ref)==1;
  log("AID RETURN ref=%08X held=%d requested=%d",drop.id,held,sent);
  if(sent)reclaimedDrop=drop;
 }
 void resetAidForLoad(){
  suspendedDrop={};reclaimedDrop={};forgetHeldAid();
  pendingStage=0;pendingWeapon={};weaponTransition=false;pendingAid=false;
 }
 namespace robot_repair {void cancel();}
 void clearAid(){
  robot_repair::cancel();
  if(aidHand>=0){
   if(heldAid.id==0x15169)build_adapter::clearStim(playerForm());
   else if(aidDropPending)returnAidDrop(pendingDrop,playerForm());
   else if(selectedRef&&build_adapter::grabbedItem()==selectedRef)build_adapter::stowSelectedGrab(playerForm(),selectedRef);
  }
  forgetHeldAid();
 }
 void close(){clearPreviews();clearPreview(wheelGuide);wheelCarrier=nullptr;wheelCarrierLost=false;selectorOpen=false;openHand=-1;selected=-1;items.clear();touchSlot=-1;touchHand=-1;touchSince=0;uiEpoch++;}
 InventoryRef* ownedInstance(Form* item){
  InventoryRef* result=nullptr;Element e;
  if(call(getInventoryRefs,e,item)&&e.type==4&&e.value.array){Element first,key;key.type=1;key.value.number=0;
   if(arrays->get(e.value.array,key,first)&&first.type==2&&first.value.form)result=inventoryRef(first.value.form->id);release(first);}
  release(e);return result&&result->type==item&&result->container==playerForm()?result:nullptr;
 }
 std::atomic<ULONGLONG> poseAt[2]{};
 bool trackedHand(int hand){
  const auto at=poseAt[hand].load();
  return at&&GetTickCount64()-at<250;
 }
 struct PickupReach {
  int slot=0;
  float distance=1e6f;
  bool blocked=false,valid=false;
 };
 PickupReach pickupReach(){
  PickupReach reach;
  if(!ttr_field::v131Selected()||!fieldHolsters||!holster_layer_120::initialized)return reach;
  const Vec grip=physical_reload_adapter::gripPoint(1);
  workshop_native_holsters::Layout slotsNow{};
  const float norm=scene::distance(grip,{});
  if(!std::isfinite(norm)||norm<=.01f||!workshop_native_holsters::read(slotsNow))return reach;
  reach.valid=true;
  for(unsigned i=0;i<8;++i){
   if(!slotsNow.enabled[i])continue;
   Vec center{};
   // No enabled slots is safe. An unreadable active slot is not clearance.
   if(!workshop_native_holsters::volume(i,slotsNow,center,playerForm())){
    reach.valid=false;continue;
   }
   const float d=scene::distance(grip,center);
   const auto preview=holster_layer_120::previewReach(slotsNow,i);
   // Selecting food adds a native grip. The saved Diamond slot can take
   // that grip back even 14.2 cm from its center after a head turn.
   // Leave room for the object as well as the palm. This only delays the
   // handoff and never changes the player's native holster configuration.
   const float radius=std::max(preview,.165f*69.99125f);
   if(!std::isfinite(d)||!std::isfinite(radius)){reach.valid=false;continue;}
   if(d<reach.distance){reach.slot=int(i)+1;reach.distance=d;}
   if(d<=radius)reach.blocked=true;
  }
  return reach;
 }
 void pickupTrace(const char* phase){
  if(!ttr_field::v131Selected()||!GetEnvironmentVariableA("SEATED_TEST_DIR",nullptr,0))return;
  const auto reach=pickupReach();
  log("AID TRACE %s id=%08X slot=%d cm=%.2f latch=%d hand=%d same=%d",phase,heldAid.id,reach.slot,
      reach.slot?reach.distance/.6999125f:-1.f,int(aidGripLatch.load()),build_adapter::grabbedHand(),int(build_adapter::grabbedItem()==selectedRef));
 }
 struct PickupGuard {
  ULONGLONG start=0,clearAt=0;
  bool prompted=false;
 } pickupGuard;
 // Never suppress native holsters or manufacture a replacement item. The
 // player keeps the original in inventory while the right grip is in a slot.
 bool cancelPickup(const char* message){
  pickupGuard={};pendingWeapon={};pendingStage=0;pendingAid=false;weaponTransition=false;
  tell(message,true);return true;
 }
 bool waitForHolster(const Input& current,ULONGLONG now){
  if(!ttr_field::v131Selected())return false;
  // Even a touch by the left hand transfers to the right. Never queue
  // a drop that could catch the player by surprise on tracking recovery.
  if(!trackedHand(1))
   return cancelPickup("Right hand tracking lost. Item kept in inventory.");
  if(!pendingWeapon.form||pendingWeapon.form->type!=47||
     pendingWeapon.id==0x15169||pendingWeapon.powerCell||!fieldHolsters)return false;
  const bool pressed=current.h[1].secondary&&!previous.h[1].secondary;
  const auto reach=pickupReach();
  if(reach.blocked||!reach.valid){
   if(!pickupGuard.start)pickupGuard.start=now;
   pickupGuard.clearAt=now+165;
  }
  if(!pickupGuard.start)return false;
  if(pressed||now-pickupGuard.start>=4000||build_adapter::grabbedHand()==1||build_adapter::stimHand()==1)
   return cancelPickup("Selection canceled. Item kept in inventory.");
  if(reach.valid&&!reach.blocked&&now>=pickupGuard.clearAt){pickupGuard={};return false;}
  if(!pickupGuard.prompted&&now-pickupGuard.start>=270){
   pickupGuard.prompted=true;
   tell(reach.valid?"Move right hand clear of holster. B cancels.":"Waiting for holster position. B cancels.",true);
  }
  return true;
 }
 bool holdAid(const Item& item){
  // TTWVR requires squeeze before grabSelected, including the first
  // grip sample after grabbing. Only publish it once the slot is clear.
  heldAid=item;aidHand=1;aidGripLatch=true;
  // All native ingestibles use their normal inventory-use effect. Food flags
  // describe subcategories, not whether a selected consumable may be used.
  mouthGate.reset();mouthDistance=-1;heldFood=item.form&&item.form->type==47&&item.id!=0x15169;
  if(item.id==0x15169){if(!build_adapter::selectStim(playerForm())){forgetHeldAid();return false;}log("NATIVE STIM selected right count=%.0f",number(getCount,item.form));return true;}
  auto instance=ownedInstance(item.form);if(!instance){clearAid();return false;}
  auto owner=playerForm();double count=number(getCount,item.form);selectedRef=static_cast<Form*>(build_adapter::dropOneAid(owner,item.form,instance->extra));
  if(selectedRef){instance->removed=true;beginAidDrop(selectedRef,owner);}
  if(number(getCount,item.form)!=count-1){clearAid();return false;}
  if(!selectedRef){log("NATIVE AID drop could not resolve new reference; item remains in world");clearAid();return false;}
  auto palm=scene::palm(scene::root(playerForm()),1);number(moveRef,selectedRef,bits(palm.x),bits(palm.y),bits(palm.z));
  pickupTrace("drop");
  log("NATIVE AID dropped %08X ref=%08X for right hand",item.id,selectedRef->id);return true;
 }
 // An ordinary game-owned empty reference, handed to native TTR once. No
 // replacement physics, persistent hand latch, custom save records or cloning.
 unsigned lastEmptyBottle=0;
 unsigned stagedBottle=0;
 bool settleForPickup(Form* ref,void* root){
  if(build_adapter::inventory120){
   // The magazine momentum helper only accepts 1.1.7. Ask JIP to stop the
   // newly dropped body before native pickup computes its hand offset.
   static Script* stop=compile("empty bottle velocity","ref target\nstring_var blockName\nbegin function {target,blockName}\ntarget.SetAngularVelocityEx \"$blockName\" 0 0 0\ntarget.SetLinearVelocity \"$blockName\" 0 0 0\nSetFunctionValue 1\nend");
   if(!stop||number(stop,ref,"")!=1)return false;
   const auto body=bottle_impact_adapter::body(root);
   if(!body||!(bottle_impact::length(bottle_impact_adapter::velocity(body))<.001f))return false;
  }else physical_reload_adapter::momentum(root,{0,0,0});
  return true;
 }
 bool placeEmptyForPickup(Form* ref){
  scene::Transform replacement{};
  if(!held_pose_adapter::target(replacement))return false;
  auto root=scene::root(ref);
  if(!bottle_impact_adapter::body(root))return false;
  // The held offset is computed from the actual rigid body at pickup.
  // Wait for the reference move to reach the loaded scene before binding it.
  static Script* place=nullptr;
  if(!place)place=compile("empty bottle pose","ref target\nfloat x\nfloat y\nfloat z\nfloat ax\nfloat ay\nfloat az\nbegin function {target,x,y,z,ax,ay,az}\ntarget.SetAngleEx ax ay az 1\ntarget.SetPosEx x y z\nSetFunctionValue 1\nend");
  constexpr float deg=57.295779513f;
  const auto& r=replacement.r;
  const auto ax=std::atan2(r[2][1],r[2][2])*deg;
  const auto ay=-std::asin(std::clamp(r[2][0],-1.f,1.f))*deg;
  const auto az=std::atan2(r[1][0],r[0][0])*deg;
  if(!place||number(place,ref,bits(replacement.p.x),bits(replacement.p.y),bits(replacement.p.z),bits(ax),bits(ay),bits(az))!=1)return false;
  root=scene::root(ref);
  if(!root)return false;
  if(!settleForPickup(ref,root))return false;
  const auto actual=scene::world(root);
  const auto error=scene::distance(actual.p,replacement.p);
  float angular=0;
  for(int i=0;i<3;i++)for(int j=0;j<3;j++)
   angular=std::max(angular,std::abs(actual.r[i][j]-replacement.r[i][j]));
  // An immediate scene update can precede the physics body's first step.
  // Re-evaluate the moving hand on the next pickup tick before binding.
  const bool aligned=error<.4f&&angular<.05f;
  const bool pickupReady=aligned&&stagedBottle==ref->id;
  stagedBottle=aligned?ref->id:0;
  log("EMPTY BOTTLE placement ref=%08X position error=%.3f rotation=%.4f",ref->id,error,angular);
  return pickupReady;
 }
 // A drink dropped at the palm starts to fall, and the native grab keeps
 // whatever gap it finds. Hold it in the palm and stop it until then, as the
 // empties already do.
 bool placeDrinkForPickup(Form* ref){
  auto root=scene::root(ref);
  if(!root||!bottle_impact_adapter::body(root))return false;
  const auto palm=scene::palm(scene::root(playerForm()),1)-held_middle::offset(root);
  if(number(moveRef,ref,bits(palm.x),bits(palm.y),bits(palm.z))!=1)return false;
  root=scene::root(ref);
  if(!root||!settleForPickup(ref,root))return false;
  const auto gap=scene::distance(scene::world(root).p,palm);
  // As with an empty, let the body take one step in place before binding it.
  const bool aligned=gap<.4f,settled=aligned&&stagedBottle==ref->id;
  stagedBottle=aligned?ref->id:0;
  if(settled)log("DRINK placed in palm ref=%08X gap=%.3f",ref->id,gap);
  return settled;
 }
 void leaveEmptyBottle(Form* base,double inventoryBefore,const scene::Transform* heldPose){
  if(!base||weaponTransition)return;auto player=playerForm();Form* ref=nullptr;
  // Reuse one empty already returned by another consumption mod, if present.
  if(number(getCount,base)>inventoryBefore){if(auto instance=ownedInstance(base)){ref=static_cast<Form*>(build_adapter::dropOneAid(player,base,instance->extra));if(ref)instance->removed=true;}}
  else {
   static Script* spawn=nullptr;if(!spawn)spawn=compile("empty drink bottle","ref item\nbegin function {item}\nSetFunctionValue (player.PlaceAtMe item 1)\nend");
   Element made;if(spawn&&call(spawn,made,base)&&made.type==2)ref=made.value.form;release(made);
  }
  if(!ref)return;
  stagedBottle=0;
  if(heldPose){held_pose_adapter::localPose=*heldPose;held_pose_adapter::pending=true;}
  // Use the same staged native pickup as selecting an ordinary inventory item:
  // publish squeeze ownership before grabbing, and allow the new 3D to load.
  heldAid={};heldAid.form=base;heldAid.id=base->id;heldAid.name=string(getName,base);
  trackBottle(ref);selectedRef=ref;lastEmptyBottle=ref->id;aidHand=1;aidGripLatch=true;beginAidDrop(ref,player);heldFood=false;
  // As soon as the replacement has a body, stage it in the captured frame.
  // Dropping it at the palm for 150 ms first lets it fall or hit the player.
  pendingWeapon=heldAid;pendingAid=true;pendingStage=3;pendingAt=GetTickCount64()+(heldPose?0:150);aidDeadline=pendingAt+2000;weaponTransition=true;
  if(!heldPose){
   auto palm=scene::palm(scene::root(player),1);number(moveRef,ref,bits(palm.x),bits(palm.y),bits(palm.z));
  }
  log("EMPTY BOTTLE staged native pickup ref=%08X base=%08X",ref->id,base->id);
 }
 void eatStickyFood(){
  if(!heldFood||!aidGripLatch||!selectedRef||build_adapter::grabbedItem()!=selectedRef)return;
  // Clear native grab ownership before activation can delete its world ref.
  // Consume through the engine inventory-use path, retaining all normal effects.
  scene::Transform oldPose{};bool preservePose=held_pose_adapter::capture(selectedRef);if(preservePose)oldPose=held_pose_adapter::localPose;
  Item food=heldAid;double before=number(getCount,food.form);
  unsigned emptyID=feature(fc_features::Bottles)?empty_bottles::baseForModel(string(getModel,food.form)):0;auto empty=emptyID?static_cast<Form*>(physical_reload_adapter::lookup(emptyID)):nullptr;
  if(empty&&empty->type!=31)empty=nullptr;double emptyBefore=empty?number(getCount,empty):0;
  if(auto b=build_adapter::heldModule())log("FOOD stow input wanted=%p primary=(%u,%p,%p,%d) secondary=(%u,%p,%p,%d)",selectedRef,b[0x1538805],*reinterpret_cast<void**>(b+0x15395E0),*reinterpret_cast<void**>(b+0x15395E4),*reinterpret_cast<int*>(b+0x1035E60),b[0x15388D4],*reinterpret_cast<void**>(b+0x15388DC),*reinterpret_cast<void**>(b+0x15388E0),*reinterpret_cast<int*>(b+0x15388D8));
  if(!build_adapter::stowSelectedGrab(playerForm(),selectedRef)){
   if(auto b=build_adapter::heldModule())log("FOOD stow refused wanted=%p primary=(%u,%p,%d) secondary=(%u,%p,%d) swap=%02X%02X%02X%02X",selectedRef,b[0x1538805],*reinterpret_cast<void**>(b+0x15395E0),*reinterpret_cast<int*>(b+0x1035E60),b[0x15388D4],*reinterpret_cast<void**>(b+0x15388DC),*reinterpret_cast<int*>(b+0x15388D8),b[0x1CC310],b[0x1CC311],b[0x1CC312],b[0x1CC313]);
   mouthGate.reset();return;
  }
  forgetHeldAid();
  double returned=number(getCount,food.form);
  if(returned!=before+1){log("FOOD mouth cancelled: stow count %.0f -> %.0f",before,returned);return;}
  number(emptyEventFlag,"FC.Empty.Owned",1);
  double result=number(equip,food.form,0);
  number(emptyEventFlag,"FC.Empty.Owned",0);
  double after=number(getCount,food.form);
  log("FOOD mouth %08X native-use=%.0f inventory %.0f -> %.0f -> %.0f",food.id,result,before,returned,after);
  if(after==before){tell(std::string(empty?"Drank: ":"Ate: ")+food.name);if(empty)leaveEmptyBottle(empty,emptyBefore,preservePose?&oldPose:nullptr);}
 }

#include "empty_drinks.inl"


 // Races in the headset: only on the known builds of the headset program.
 namespace race_host {
  constexpr bool headset=true;
  bool present(){return ttr_field::is130();}
  bool supported(){return biped_model::supported();}
  Form* lookup(unsigned id){return static_cast<Form*>(physical_reload_adapter::lookup(id));}
 }
 #include "playable_races.inl"
 #include "robot_repair.inl"
 void selectItem(int index){
  int hand=1; // The controls book alone belongs in the left hand.
  if(index<0||index>=int(items.size())||!items[index].form)return;Item chosen=items[index];bool weapon=openHand==1;close();
  if(bookForm&&chosen.id==bookForm->id)hand=0;
  if(chosen.powerCell){
   robot_repair::scan();
   if(!robot_repair::stock.total){robot_repair::sound(3);tell("EMPTY   0 cells. Find energy ammo or a battery.");return;}
  }else if(number(getCount,chosen.form)<=0){tell("Item no longer in inventory");return;}
  if(build_adapter::inventory120&&((build_adapter::grabbedHand()==1&&build_adapter::grabbedItem()!=selectedRef)||(build_adapter::stimHand()==1&&heldAid.id!=0x15169))){tell("Free your right hand first",true);return;}
  clearAid();selectedWeaponID=0;Element e;u32 equippedID=0;if(call(getEquipped,e)&&e.type==2&&e.value.form)equippedID=e.value.form->id;release(e);
  if(!build_adapter::inventory120)build_adapter::clearStim(playerForm());
  build_adapter::stowGrab(playerForm());
  if(weapon&&equippedID==chosen.id&&number(weaponOut)){weaponHand=-1;number(holster);log("TOUCH HOLSTER %08X",chosen.id);tell("Holstered: "+chosen.name);return;}
  // Give TTWVR a native holster frame before replacing its held scene object.
  // Arming draw before EquipItemAlt can be cancelled by the original mod's
  // weapon-change cleanup, especially when switching hands at the same time.
  pickupGuard={};
  weaponHand=-1;number(holster);pendingWeapon=chosen;pendingAid=!weapon;pendingHand=hand;pendingStage=1;pendingAt=GetTickCount64()+100;weaponTransition=true;
 }
 void selectNone(){
  close();weaponTransition=false;pendingWeapon={};pendingAid=false;selectedWeaponID=0;
  clearAid();if(!build_adapter::inventory120)build_adapter::clearStim(playerForm());
  build_adapter::stowGrab(playerForm());
  weaponHand=-1;number(holster);log("TOUCH NEUTRAL: native holster/stow");tell("Hands empty");
 }
 Script *callButtercup=nullptr,*buttercupStatus=nullptr,*buttercupParts=nullptr,*seedButtercup=nullptr;
 using PocketHorse=unsigned(__cdecl*)(unsigned);
 PocketHorse pocketHorse=nullptr;
 Script *sandboxFreeBuild=nullptr,*sandboxSupplyScript=nullptr;
 void initButtercup(){
  sandboxFreeBuild=compile("Sandbox free build",R"FC(int on
ref g
begin function {on}
let g := GetFormFromMod "Filthy City Plans.esp" "000800"
if eval !g
 let g := EditorIDToFormID "FCCityFreeBuilding"
endif
if eval g
 SetGlobalValue g on
 SetFunctionValue 1
endif
end)FC");
  sandboxSupplyScript=compile("Sandbox supply",R"FC(ref piece
int i
begin function {}
let piece := GetFormFromMod "FalloutNV.esm" "031944"
if eval piece
 player.AddItem piece 100 1
endif
let piece := GetFormFromMod "Filthy Casual Buttercup.esp" "000803"
if eval piece && player.GetItemCount piece == 0
 player.AddItem piece 1 1
endif
let piece := GetFormFromMod "Filthy Casual Buttercup.esp" "000804"
if eval piece && player.GetItemCount piece == 0
 player.AddItem piece 1 1
endif
let piece := GetFormFromMod "Filthy Casual Buttercup.esp" "000805"
if eval piece && player.GetItemCount piece == 0
 player.AddItem piece 1 1
endif
let piece := GetFormFromMod "Filthy Casual Buttercup.esp" "000806"
if eval piece && player.GetItemCount piece == 0
 player.AddItem piece 1 1
endif
if eval piece
 player.AuxVarSetFlt "_FCButtercupBuilt" 1
endif
SetFunctionValue 1
end)FC");
  if(!GetModuleHandleW(L"FilthyCasualVehicles.dll"))return;
  auto lookup=compile("Buttercup form","GetFormFromMod \"Filthy Casual Buttercup.esp\" \"000800\"",true);
  Element e;
  if(call(lookup,e)&&e.type==2&&e.value.form){
   if(ttr_field::h4())pocketHorse=reinterpret_cast<PocketHorse>(GetProcAddress(
    GetModuleHandleW(L"FilthyCasualVehicles.dll"),"FC_ButtercupCommand"));
   callButtercup=compile("Call Buttercup","int ov\nbegin function {ov}\nSetFunctionValue (Call (CompileScript \"FCButtercupCall.txt\") ov)\nend");
   buttercupStatus=compile("Buttercup status","player.AuxVarGetFlt \"_FCButtercupStatus\"",true);
   buttercupParts=compile("Buttercup parts","player.AuxVarGetFlt \"_FCButtercupParts\"",true);
   seedButtercup=compile("Seed Buttercup parts",R"FC(ref part
ref chest
begin function {}
if eval player.AuxVarGetFlt "_FCButtercupSeeded" > 0
 return
endif
player.AuxVarSetFlt "_FCButtercupSeeded" 1
let part := GetFormFromMod "Filthy Casual Buttercup.esp" "000803"
if eval part
 let chest := GetFormFromMod "FalloutNV.esm" "104C7A"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
 let chest := GetFormFromMod "FalloutNV.esm" "172678"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
 let chest := GetFormFromMod "Fallout3.esm" "0B4207"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
endif
let part := GetFormFromMod "Filthy Casual Buttercup.esp" "000804"
if eval part
 let chest := GetFormFromMod "FalloutNV.esm" "0A23D6"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
 let chest := GetFormFromMod "FalloutNV.esm" "0FD56D"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
 let chest := GetFormFromMod "Fallout3.esm" "068EB3"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
endif
let part := GetFormFromMod "Filthy Casual Buttercup.esp" "000805"
if eval part
 let chest := GetFormFromMod "FalloutNV.esm" "113216"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
 let chest := GetFormFromMod "FalloutNV.esm" "17B7E8"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
 let chest := GetFormFromMod "Fallout3.esm" "0B4213"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
endif
let part := GetFormFromMod "Filthy Casual Buttercup.esp" "000806"
if eval part
 let chest := GetFormFromMod "FalloutNV.esm" "0ED4CF"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
 let chest := GetFormFromMod "FalloutNV.esm" "0E3415"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
 let chest := GetFormFromMod "Fallout3.esm" "0B4229"
 if eval chest && chest.GetItemCount part == 0
  chest.AddItem part 1 1
 endif
endif
SetFunctionValue 1
end)FC");
  }
  release(e);
 }
 Form* closedBookForm=nullptr;
 Script* bookSwap=nullptr;
 Script* closeReader=nullptr;
 bool isBookRef(Form* ref){
  auto base=ref?scene::field<Form*>(ref,0x20):nullptr;
  return base&&(base==bookForm||base==closedBookForm);
 }
 void initBook(){
  auto lookup=compile("controls book form","GetFormFromMod \"Filthy Casual Controls Book.esp\" \"800\"",true);
  Element e;if(call(lookup,e)&&e.type==2&&e.value.form&&e.value.form->type==40)bookForm=e.value.form;release(e);
  if(!bookForm){log("BOOK optional plugin absent");return;}
  if(build_adapter::inventory120){
   closeReader=compile("put reader away","ref item\nbegin function {item}\nplayer.SetWeaponOut 0\nplayer.UnequipItem item 0 1\nSetFunctionValue (player.GetItemCount item)\nend");
   auto loose=compile("closed book form","GetFormFromMod \"Filthy Casual Controls Book.esp\" \"806\"",true);
   Element item;
   if(call(loose,item)&&item.type==2&&item.value.form&&item.value.form->type==31)closedBookForm=item.value.form;
   release(item);
   if(closedBookForm)bookSwap=compile("book exchange","ref oldBook\nref newBook\nint beforeCount\nbegin function {oldBook,newBook}\nif player.GetItemCount oldBook < 1\nreturn\nendif\nlet beforeCount := player.GetItemCount newBook\nplayer.AddItem newBook 1 1\nif eval (player.GetItemCount newBook) > beforeCount\nplayer.RemoveItem oldBook 1 1\nSetFunctionValue 1\nendif\nend");
   log("BOOK closed form %08X",closedBookForm?closedBookForm->id:0);
  }
  bookGive=compile("controls book once","ref item\nbegin function {item}\nif eval !(player.AuxVarGetFlt \"_FC.ControlsBook.Given\")\nif player.GetItemCount item == 0\nplayer.AddItem item 1 1\nendif\nplayer.AuxVarSetFlt \"_FC.ControlsBook.Given\" 1\nendif\nSetFunctionValue 1\nend");
  bookPlace=compile("book placed reference","ref item\nbegin function {item}\nplayer.AuxVarSetRef \"_FC.ControlsBook.Placed\" item\nSetFunctionValue 1\nend");
  bookPlaced=compile("book placed lookup","player.AuxVarGetRef \"_FC.ControlsBook.Placed\"",true);
  // JIP ModelHasBlock warms the native model/texture cache without cloning,
  // equipping, or changing inventory. First-use upload belongs to save loading.
  bookWarm=compile("book asset warmup","ref model\nbegin function {}\nlet model := GetFormFromMod \"Filthy Casual Controls Book.esp\" \"801\"\nSetFunctionValue (ModelHasBlock model \"FC_ControlsBook\")\nend");
  for(unsigned i=0;i<4;i++){
   const auto& place=book_discovery::locations[i];char text[2048];
   sprintf_s(text,"ref item\nref copy\nbegin function {item}\nlet copy := GetFormFromMod \"Filthy Casual Controls Book.esp\" \"%X\"\nif eval !(IsFormValid copy)\nreturn\nendif\nif eval !(player.AuxVarGetFlt \"_FC.Book.Find.%s\")\ncopy.Enable\nplayer.AuxVarSetRef \"_FC.Book.FindRef.%s\" copy\nplayer.AuxVarSetFlt \"_FC.Book.Find.%s\" 1\nendif\nSetFunctionValue 1\nend",0x802+i,place.key,place.key,place.key);
   bookFind[i]=compile("discoverable book",text);
  }
  log("BOOK form=%08X ready=%d",bookForm->id,bookGive!=nullptr);
 }
 void warmBook(){
  if(bookWarmed||!bookWarm||!feature(fc_features::Book))return;
  bookWarmed=true;auto start=GetTickCount64();auto warmed=number(bookWarm);
  log("BOOK asset warmup ready=%.0f ms=%llu",warmed,GetTickCount64()-start);
 }
 void publishBook(bool completed){
  if(!completed||!bookActive)return;
  build_adapter::PouchDiagnostics facts;
  void* root=nullptr;if(build_adapter::readPouchDiagnostics(facts))root=facts.weaponRoot;
  if(!root||!scene::find(root,"FC_ControlsBook"))root=scene::root(playerForm());
  bookVisible=root&&controls_book::publish(root,scene::root(playerForm()),bookState,GetTickCount64());
 }
 ULONGLONG bookPrepareAt=0,bookOpenAt=0;
 bool bookDrawRetried=false,bookInterruptedLoad=false;
 ULONGLONG bookHandoffUntil=0;
 bool bookBodyPlaced=false;
 int bookGrabAttempts=0,bookGrabResult=0;
 float bookGripDistance=-1,bookPalmDistance=-1;
 void tickBook(const Input& current,const Input& prior,bool usable,ULONGLONG now){
  if(!bookForm)return;
  // Closing the equipped reader clears a native hand slot asynchronously.
  // Do not remove the inventory copy until the old hand is free.
  if(bookPrepareAt){
   if(!usable||!feature(fc_features::Book)||current.h[bookDropHand].grip<.2f||
      build_adapter::grabbedItem()||weaponTransition||selectorOpen||now>=bookCloseUntil){
    bookPrepareAt=0;return;
   }
   if(now<bookPrepareAt||number(weaponOut)!=0)return;
   bookPrepareAt=0;
   Form* loose=bookForm;
   if(bookSwap){
    if(number(bookSwap,bookForm,closedBookForm)!=1)return;
    loose=closedBookForm;
   }
   auto instance=ownedInstance(loose);
   if(!instance){if(bookSwap)number(bookSwap,loose,bookForm);return;}
   auto palm=scene::palm(scene::root(playerForm()),bookDropHand);
   auto ref=static_cast<Form*>(build_adapter::dropOneAid(playerForm(),loose,instance->extra));
   if(!ref&&bookSwap)number(bookSwap,loose,bookForm);
   if(ref){
    instance->removed=true;bookWorldRef=ref->id;number(bookPlace,ref);
    number(moveRef,ref,bits(palm.x),bits(palm.y),bits(palm.z));
    bookDropPending=true;bookBodyPlaced=false;bookGrabAttempts=bookGrabResult=0;
    bookGripDistance=bookPalmDistance=-1;bookDropDeadline=now+1500;
   }
   return;
  }
  // The equipped reader can be handed to native clutter once. After pickup,
  // native grip/release and Havok own the reference; never pin it each frame.
  if(bookDropPending){
   auto ref=static_cast<Form*>(physical_reload_adapter::lookup(bookWorldRef));
   if(!ref||!usable||!feature(fc_features::Book)||current.h[bookDropHand].grip<.2f||now>=bookDropDeadline){bookDropPending=false;return;}
   if(auto body=scene::root(ref)){
    if(!isBookRef(ref)||build_adapter::grabbedItem()){bookDropPending=false;return;}
    auto palm=scene::palm(scene::root(playerForm()),bookDropHand);
    auto grip=physical_reload_adapter::gripPoint(bookDropHand);
    // The drop can be processed before the scene node exists. Place once
    // after attachment, then leave the body to the native picker and Havok.
    if(!bookBodyPlaced&&build_adapter::inventory120){
     bookBodyPlaced=true;
     auto point=scene::distance(grip,palm)<18.f?grip:palm;
     number(moveRef,ref,bits(point.x),bits(point.y),bits(point.z));
    }
    bookGripDistance=scene::distance(grip,scene::world(body).p);
    bookPalmDistance=scene::distance(palm,scene::world(body).p);
    Vec head;if(pos("Bip01 Head",1,head)){++bookGrabAttempts;bookGrabResult=build_adapter::grabSelected(playerForm(),&head.x,ref,bookDropHand);}
    if(build_adapter::grabbedItem()==ref&&build_adapter::grabbedHand()==bookDropHand){bookDropPending=false;log("BOOK native world handoff ref=%08X hand=%d",bookWorldRef,bookDropHand);}
   }
   return;
  }
  if(!feature(fc_features::Book)){if(bookActive){weaponHand=-1;number(holster);}bookActive=false;bookState.close();bookVisible=false;bookRouted=false;return;}
  if(loaded&&now>=bookFindAt){bookFindAt=now+1000;
   for(unsigned i=0;i<4;i++)if(!bookFindDone[i]&&bookFind[i]&&number(bookFind[i],bookForm)!=0){
    bookFindDone[i]=true;char expression[128];sprintf_s(expression,"player.AuxVarGetRef \"_FC.Book.FindRef.%s\"",book_discovery::locations[i].key);
    auto script=compile("book discovery reference",expression,true);Element ref;
    if(call(script,ref)&&ref.type==2&&ref.value.form)bookFindRefs[i]=ref.value.form->id;release(ref);
    log("BOOK discovery %s ref=%08X",book_discovery::locations[i].key,bookFindRefs[i]);
   }
  }
  if(loaded&&!bookWarmed)warmBook();
  if(loaded&&!bookGiven&&bookGive){bookGiven=number(bookGive,bookForm)!=0;
   Element placed;if(call(bookPlaced,placed)&&placed.type==2&&placed.value.form)bookWorldRef=placed.value.form->id;release(placed);
  }
  // Only an actual inventory pickup converts the loose copy back.
  static ULONGLONG nextBookCheck=0;
  if(loaded&&usable&&bookSwap&&now>=nextBookCheck){
   nextBookCheck=now+160;
   if(number(getCount,closedBookForm)>0)number(bookSwap,closedBookForm,bookForm);
  }
  // Native proximity pickup of our saved resting book, on a real squeeze edge.
  // No transform writes or synthetic held grip; TTR owns the resulting grab.
  for(int hand=0;hand<2;hand++)if(usable&&!bookActive&&!heightMenu&&!selectorOpen&&!controlsEditor&&current.h[hand].grip>.65f&&prior.h[hand].grip<=.65f&&!build_adapter::grabbedItem()){
   const u32 refs[]={bookWorldRef,bookFindRefs[0],bookFindRefs[1],bookFindRefs[2],bookFindRefs[3]};
   for(auto id:refs){if(!id)continue;auto ref=static_cast<Form*>(physical_reload_adapter::lookup(id));auto root=ref?scene::root(ref):nullptr;
    auto handPt=build_adapter::inventory120?scene::palm(scene::root(playerForm()),hand):physical_reload_adapter::gripPoint(hand);
    if(root&&isBookRef(ref)&&scene::distance(handPt,scene::world(root).p)<18.f){
     Vec head;if(pos("Bip01 Head",1,head))build_adapter::grabSelected(playerForm(),&head.x,ref,hand);
     if(build_adapter::grabbedItem())break;
    }
   }
  }
  Element e;bool equipped=call(getEquipped,e)&&e.type==2&&e.value.form==bookForm;release(e);
  bool drawn=equipped&&number(weaponOut)!=0;
   // A console load can bypass the menu that normally stows the reader.
   // Reacquire only an already selected copy in the new save. Native draw
   // starts before IsWeaponOut becomes true, so cover that short interval
   // with the same hold used by an inventory selection.
   if(bookInterruptedLoad&&equipped&&usable&&!heightMenu&&!selectorOpen&&!controlsEditor&&!weaponTransition){
    bookInterruptedLoad=false;
    int hand=build_adapter::readerDrawHand120();
    if(hand<0)hand=build_adapter::drawnWeaponHand();
    if(!drawn&&hand>=0&&current.h[hand].grip<=.65f&&weaponHand<0&&aidHand<0
       &&!build_adapter::grabbedItem()&&number(playerDead)==0){
     bookHandoffUntil=now+550;
     weaponHand=hand;selectedWeaponID=bookForm->id;redrawAfter=bookHandoffUntil;
     log("BOOK pending draw after load hand=%d",hand);
    }
   }
   if(bookHandoffUntil){
    int hand=weaponHand.load();
    if(!equipped||!usable||hand<0||now>=bookHandoffUntil||current.h[hand].grip>.65f||weaponTransition){
     if(selectedWeaponID==bookForm->id){weaponHand=-1;selectedWeaponID=0;}
     bookHandoffUntil=0;
    }else if(drawn)bookHandoffUntil=0;
   }
  if(bookActive&&(!usable||!drawn))log("BOOK reader interrupted equipped=%d drawn=%d usable=%d owned=%.0f hand=%d latch=%d elapsed=%llu",equipped,drawn,usable,number(getCount,bookForm),build_adapter::readerDrawHand120(),weaponHand.load(),now-bookOpenAt);
  if(!equipped){
   bookRouted=false;
   if(selectedWeaponID==bookForm->id&&!weaponTransition){weaponHand=-1;selectedWeaponID=0;}
  }
  bool canRead=usable&&drawn&&now>=bookCloseUntil&&!heightMenu&&!selectorOpen&&!controlsEditor&&!weaponTransition&&number(playerDead)==0;
  if(!canRead){if(equipped&&!drawn&&bookActive){weaponHand=-1;if(selectedWeaponID==bookForm->id)selectedWeaponID=0;}bookActive=false;bookVisible=false;bookState.close();return;}
  int holdingHand=build_adapter::drawnWeaponHand();if(holdingHand<0)return;
  if(!bookRouted){
   if(build_adapter::inventory120){
    // An inventory or save draw already has a hand. Claim that hand in
    // place. A second holster/draw leaves the outgoing hand exposed to
    // the native drop action while its model is still being replaced.
    if(current.h[holdingHand].grip<=.65f){
     weaponHand=holdingHand;
     selectedWeaponID=bookForm->id;
     log("BOOK claim existing hand=%d %s",holdingHand,build_adapter::requestHandDraw(holdingHand));
    }
    bookRouted=true;
   }else if(holdingHand==0){
    bookRouted=true;
   }else{
   pendingWeapon={bookForm,bookForm->id,"Kupo's Controls","FilthyCasual\\controls-book.nif",1,1.f};
   // The book is already equipped. Wait for one native holster transition,
   // then draw left, without re-equipping and holstering it a second time.
   wheelFrom=bookForm->id;cueReleased=false;wheelDeadline=now+820;
   pendingHand=0;pendingAid=false;pendingStage=2;pendingAt=now+100;weaponTransition=true;
   clearAid();weaponHand=-1;number(holster);log("BOOK route to native left hand");return;
   }
  }
  // A direct load may clear the pending owner before the new reader's
  // model is published. Follow the native claim, which can precede the
  // visible hand switch. A real squeeze ends our hold for this draw.
  if(build_adapter::inventory120&&selectedWeaponID==bookForm->id&&weaponHand>=0){
   const int claim=build_adapter::readerDrawHand120();
   if(claim>=0){
    if(weaponHand!=claim)log("BOOK native claim changed to %d",claim);
    weaponHand=claim;
   }else if(bookActive&&!bookDrawRetried&&now-bookOpenAt<600&&current.h[weaponHand].grip<=.65f){
    bookDrawRetried=true;
    log("BOOK restore initial hand claim: %s",build_adapter::requestHandDraw(weaponHand));
   }
  }
  bookState.hand=holdingHand;
  if(!bookActive){bookOpenAt=now;bookDrawRetried=false;bookState.open(now);bookActive=true;log("BOOK reader opened hand=%d claim=%d latch=%d",holdingHand,build_adapter::readerDrawHand120(),weaponHand.load());}
  if(weaponHand==holdingHand&&selectedWeaponID==bookForm->id){
   if(current.h[holdingHand].grip>.65f){weaponHand=-1;selectedWeaponID=0;}
   else build_adapter::ignoreSyntheticBookSlotHold(holdingHand);
  }
  // Finish the grip + A/X gesture before creating loose clutter. TTR uses
  // that same button to take held items, and a loose book falls under Havok.
  if(current.h[holdingHand].grip>.65f&&prior.h[holdingHand].grip>.65f&&!current.h[holdingHand].primary&&prior.h[holdingHand].primary){
   if(build_adapter::inventory120){
    bookDropHand=holdingHand;bookPrepareAt=now+320;
    bookActive=false;bookState.close();bookVisible=false;bookRouted=false;
    bookCloseUntil=now+1200;weaponHand=-1;selectedWeaponID=0;number(holster);
    return;
   }
   auto instance=ownedInstance(bookForm);
   if(instance){
    auto palm=build_adapter::inventory120?scene::palm(scene::root(playerForm()),holdingHand):physical_reload_adapter::gripPoint(holdingHand);bookDropHand=holdingHand;
    bookActive=false;bookState.close();bookVisible=false;bookRouted=false;bookCloseUntil=now+1000;weaponHand=-1;selectedWeaponID=0;number(holster);
    auto ref=static_cast<Form*>(build_adapter::dropOneAid(playerForm(),bookForm,instance->extra));
    if(ref){instance->removed=true;bookWorldRef=ref->id;number(bookPlace,ref);number(moveRef,ref,bits(palm.x),bits(palm.y),bits(palm.z));bookDropPending=true;bookBodyPlaced=false;bookGrabAttempts=bookGrabResult=0;bookGripDistance=bookPalmDistance=-1;bookDropDeadline=now+1500;log("BOOK physical transfer ref=%08X",bookWorldRef);}
   }
   return;
  }
  if(current.h[1].secondary&&!prior.h[1].secondary){
   bookActive=false;bookState.close();bookVisible=false;bookCloseUntil=now+1000;
   if(closeReader)number(closeReader,bookForm);else number(holster);
   weaponHand=-1;selectedWeaponID=0;log("BOOK reader holstered");return;
  }
  auto before=bookState.page;bookState.tick(now,current.h[0].trigger,current.h[1].trigger,current.h[1].x);
  if(before!=bookState.page)log("BOOK page %d -> %d",before,bookState.page);
 }
 bool atPool(){
  auto m=GetModuleHandleW(L"FilthyCasualPool.dll");
  auto fn=m?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(m,"FC_PoolActive")):nullptr;
  return fn&&fn();
 }
 // Inventory membership only means that the engine received a request.
 // Observe both the selected slot and the native draw before announcing it.
 void updateWheelWeapon(ULONGLONG now){
  Element equipped{},out{};
  const bool readable=call(getEquipped,equipped)&&
      (equipped.type==2||(equipped.type==1&&equipped.value.number==0.))&&
      call(weaponOut,out)&&out.type==1;
  const u32 id=equipped.type==2&&equipped.value.form?equipped.value.form->id:0;
  const bool drawn=out.type==1&&out.value.number!=0;
  release(equipped);release(out);
  auto finish=[&](bool ok){
   if(ok){
    log("TOUCH DRAW confirmed %08X hand=%d",id,pendingHand);
    tell("Equipped: "+pendingWeapon.name);
   }else{
    log("TOUCH DRAW refused %08X held=%08X out=%d valid=%d stage=%d",pendingWeapon.id,id,drawn,readable,pendingStage);
    weaponHand=-1;selectedWeaponID=0;
    // Only restore a cue removed by this request to an unchanged empty
    // slot. Never replace the player's new selection or draw a fallback.
    if(cueReleased&&readable&&!id&&!drawn&&!atPool()&&restoreWheelCue)number(restoreWheelCue);
    tell("Could not draw "+pendingWeapon.name,true);
   }
   weaponTransition=false;pendingWeapon={};cueReleased=false;wheelFrom=0;wheelDeadline=0;
  };
  if(!readable||!pendingWeapon.form||number(playerDead)!=0){finish(false);return;}
  auto submit=[&](){
   const double sent=id==pendingWeapon.id?1:number(equip,pendingWeapon.form,0);
   log("TOUCH EQUIP %08X hand=%d result=%.0f already=%d",pendingWeapon.id,pendingHand,sent,id==pendingWeapon.id);
   if(!sent){finish(false);return;}
   // In 1.3.1 the native favorite restore can briefly equip the requested
   // pistol, then revert to the previous cue on the next animation tick.
   pendingStage=2;pendingAt=now+((wheelFrom==0x4346&&!cueReleased)?260:100);wheelDeadline=now+720;
  };
  if(pendingStage==1){
   wheelFrom=id;cueReleased=false;
   if(id==0x4346&&atPool()&&id!=pendingWeapon.id){finish(false);return;}
   submit();return;
  }
  if(pendingStage==4){
   if(!id&&!drawn&&!atPool()){submit();return;}
   if((id&&id!=0x4346)||drawn||now>=wheelDeadline||atPool())finish(false);
   return;
  }
  if(pendingStage==2){
   if(id!=pendingWeapon.id){
    if(id&&id!=wheelFrom){finish(false);return;}
    if(now<wheelDeadline)return;
    // A stowed stock pool cue can block both EquipItem and EquipItemAlt.
    // Retry it once only if it is still the original selection, outside
    // a rack. Prize cues and quest gear are never force-unequipped.
    if(ttr_field::v131Selected()&&!cueReleased&&!drawn&&id==0x4346&&wheelFrom==id&&
       !atPool()&&releaseWheelCue&&restoreWheelCue&&number(getCount,pendingWeapon.form)>0&&
       number(releaseWheelCue)==1){
     log("TOUCH CUE waiting for empty slot");
     cueReleased=true;pendingStage=4;pendingAt=now+60;wheelDeadline=now+720;
    }else finish(false);
    return;
   }
   weaponHand=pendingHand;selectedWeaponID=pendingWeapon.id;
   if(bookForm&&id==bookForm->id)bookRouted=true;
   redrawAfter=now+1000;
   log("Draw request: %s",build_adapter::requestHandDraw(pendingHand));
   number(draw);pendingStage=5;pendingAt=now+((wheelFrom==0x4346&&!cueReleased)?175:65);wheelDeadline=now+1550;
   return;
  }
  if(pendingStage==5&&!cueReleased&&!drawn&&id==0x4346&&id==wheelFrom&&id!=pendingWeapon.id&&
     ttr_field::v131Selected()&&!atPool()){
   // Only the original stowed cue may take the bounded retry path.
   weaponHand=-1;selectedWeaponID=0;
   pendingStage=2;pendingAt=wheelDeadline=now+80;return;
  }
  if(pendingStage==5&&id==pendingWeapon.id){
   if(drawn)finish(true);
   else if(now>=wheelDeadline)finish(false);
  }else finish(false);
 }
 bool mountedVehicle(){
  auto m=GetModuleHandleW(L"FilthyCasualVehicles.dll");
  auto fn=m?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(m,"FC_VehicleActive")):nullptr;
  return fn&&fn();
 }
 void* mountedUIFrame(scene::Transform& frame){
  auto m=GetModuleHandleW(L"FilthyCasualVehicles.dll");
  auto fn=m?reinterpret_cast<void*(__cdecl*)(scene::Transform*)>(GetProcAddress(m,"FC_VehicleTutorialFrame")):nullptr;
  return fn?fn(&frame):nullptr;
 }
 scene::Vec cabinPoint(const scene::Transform& f,scene::Vec p){return f.p+scene::rotate(f,p)*f.scale;}
 scene::Transform cabinLocal(const scene::Transform& f,const scene::Transform& world){
  auto t=held_pose_adapter::relative(f,world);t.p=t.p*(1/f.scale);t.scale/=f.scale;return t;
 }
 scene::Transform cabinWorld(const scene::Transform& f,const scene::Transform& local){
  scene::Transform t{};t.p=cabinPoint(f,local.p);t.scale=f.scale*local.scale;
  for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int k=0;k<3;k++)t.r[i][j]+=f.r[i][k]*local.r[k][j];return t;
 }
 void hideCabinSelector(){
  wheelCarrierLost=true;
  for(auto& p:previews)if(p.pin.node)cullNode(p.pin.node,true);
  if(wheelGuide.pin.node)cullNode(wheelGuide.pin.node,true);
 }
 void publishSelector(){
  if(!selectorOpen||!wheelCarrier)return;
  scene::Transform frame{};
  if(mountedUIFrame(frame)!=wheelCarrier){
   hideCabinSelector();return;
  }
  auto rig=scene::root(playerForm());for(int h=0;h<2;h++)selectorPalms[h]=physical_reload_adapter::trackingPoint(scene::palm(rig,h));
  wheelCarrierFrame=frame;wheelHead=cabinPoint(frame,wheelLocalHead);wheelRoot=cabinPoint(frame,wheelLocalRoot);wheelBasis=cabinWorld(frame,wheelLocalBasis);
  for(auto& p:previews)if(p.pin.node){scene::setWorld(p.pin.node,cabinWorld(frame,p.carrierLocal));p.trackingCenter=physical_reload_adapter::trackingPoint(p.mesh.empty()?scene::world(p.pin.node).p:scene::boxCenter(p.mesh));}
  if(wheelGuide.pin.node)scene::setWorld(wheelGuide.pin.node,cabinWorld(frame,wheelGuide.carrierLocal));
 }
 // A separate, optional mesh leaves inventory materials, touch bounds and
 // item ownership alone. Retain it over page changes and hide unfilled slots.
 bool showWheelGuide(void* root,float forward){
  auto& g=wheelGuide;
  if(!g.pin.node){
   g.holder="FCGuideMount";
   g.attachment=g.holder+"|FilthyCasual\\wheel-guide.nif";
   g.inserted=number(insert,g.holder.c_str())!=0;
   if(!g.inserted)return false;
   g.attached=number(attach,g.attachment.c_str())!=0;
   if(!g.attached)return false;
   auto mount=scene::find(root,g.holder.c_str());
   if(!mount||!g.pin.attach(mount))return false;
  }
  auto desired=wheelBasis;
  // Back the plate away and enlarge it about the eye so the silhouettes
  // remain centered when switching between standing and seated reach.
  const float depth=std::min(settings.radius*.38f,settings.size*.5f);
  const float ratio=1.f+depth/forward;
  desired.p=wheelHead+scene::rotate(wheelBasis,{0,forward+depth,0})+Vec{0,0,-settings.below*ratio};
  desired.scale=settings.radius*ratio/14.f;
  if(!scene::setWorld(g.pin.node,desired))return false;
  if(wheelCarrier)g.carrierLocal=cabinLocal(wheelCarrierFrame,scene::world(g.pin.node));
  unsigned mask=0;
  for(int i=0;i<previewCount;++i){
   auto plate=scene::find(g.pin.node,("FCWheel"+std::to_string(i)).c_str());
   if(!plate)return false;
   cullNode(plate,!previews[i].pin.node);
   if(previews[i].pin.node)mask|=1u<<i;
  }
  log("WHEEL guide mask=%u mounted=%d",mask,wheelCarrier!=nullptr);
  return true;
 }
 bool buildPage(){
  clearPreviews();for(auto& hand:touchMustLeave)for(auto& slot:hand)slot=true;auto root=scene::root(playerForm());if(!root)return false;int displayed=0;
  // The seated native arm solve has a shorter forward reach than standing.
  // Keep previews on the cabin side of the dashboard, without changing the
  // user's on-foot spacing or increasing invisible touch hitboxes.
  const float forward=wheelCarrier?std::min(settings.forward,30.f):settings.forward;
  Item cap;Element e;if(call(getCap,e)&&e.type==2&&e.value.form){cap.form=e.value.form;cap.id=cap.form->id;cap.model=string(getModel,cap.form);}release(e);
  for(int i=0;i<previewCount;i++){
   bool neutral=i==capSlot;int index=page*slots+i;if(!neutral&&index>=int(items.size()))continue;auto& item=neutral?cap:items[index];if(item.model.empty())continue;
   auto& p=previews[i];p.holder="SeatedPick"+std::to_string(i);
   // JIP appends *SCn* to every block name. The unique charger reads
   // its own named lenses and never exists twice, so preserve those names.
   p.attachment=p.holder+"|"+(item.powerCell?"":"*SC"+std::to_string(i)+"*")+item.model;
   if(p.attachment.size()>=230)continue;p.inserted=number(insert,p.holder.c_str())!=0;if(!p.inserted)continue;
   p.attached=number(attach,p.attachment.c_str())!=0;if(!p.attached)continue;
   auto node=scene::find(root,p.holder.c_str());if(!node)continue;
   if(item.powerCell&&!robot_repair::display(node,item.count,robot_repair::kind())){
    log("RACES charge readout unavailable");clearPreview(p);continue;
   }
   float angle=2*pi*float(i)/slots;auto desired=wheelBasis;
   desired.p=wheelHead+scene::rotate(wheelBasis,{settings.radius*std::sin(angle),forward,0})+Vec{0,0,-settings.below+settings.radius*std::cos(angle)};
   if(neutral){
    desired.p=wheelHead+scene::rotate(wheelBasis,{0,forward,0})+Vec{0,0,-settings.below};
    // The cap is authored flat on Z. Present its top toward the player (-Y).
    for(int r=0;r<3;r++){desired.r[r][1]=wheelBasis.r[r][2];desired.r[r][2]=-wheelBasis.r[r][1];}
   }
   desired.scale=neutral?1.f:item.scale;if(!scene::setWorld(node,desired))continue;scene::boxes(node,p.mesh);
   if(!p.mesh.empty()){
    // Inventory bounds can include invisible helpers. Fit the actual geometry
    // inside its sector and show long models broadside instead of end-on.
    Vec extent;
    if(neutral)scene::boxCenter(p.mesh,&extent);
    else extent=wheel_preview::extent(p.mesh,desired);
    const float diameter=std::max({extent.x,extent.y,extent.z});
    if(diameter>.001f&&std::isfinite(diameter)){
     if(!neutral&&!item.powerCell)wheel_preview::broadside(desired,wheelBasis,extent);
     const float limit=std::min(settings.size,settings.radius*.80f);
     desired.scale*=neutral?settings.capSize/diameter:std::clamp(limit/diameter,.15f,4.f);
     if(!scene::setWorld(node,desired))continue;
    }
   }
   if(!p.mesh.empty()){auto centered=desired;centered.p=centered.p+desired.p-scene::boxCenter(p.mesh);if(!scene::setWorld(node,centered))continue;}
   if(!p.pin.attach(node))continue;
   if(wheelCarrier)p.carrierLocal=cabinLocal(wheelCarrierFrame,scene::world(node));
   // Preview lifetime is retained explicitly, separate from the moving player.
   log("PIN %d %08X world=%.3f %.3f %.3f parent=%s",i,item.id,desired.p.x,desired.p.y,desired.p.z,scene::name(p.pin.anchor));displayed++;
  }
  if(displayed&&wheelMarkers&&!showWheelGuide(root,forward)){log("WHEEL guide unavailable");clearPreview(wheelGuide);}
  selected=-1;touchSlot=-1;touchSince=0;openedAt=GetTickCount64();tell(openHand==1?"Touch to equip; center cap clears your hand":"Touch to hold; center cap returns held aid");return displayed>0;
 }
 Item wheelItem(int hand,Form* form,bool preview){
  if(!form || form->type!=(hand==1?40:47) || (hand==0&&(form->flags&0x400)))return {};
  Item item;item.count=int(number(getCount,form));
  if(item.count<=0)return {};
  item.form=form;item.id=form->id;item.name=string(getName,form);
  if(preview){
   item.model=string(getModel,form);
   if(item.model.empty()){
    item.model=hand==1?"Weapons\\1HandPistol\\10mmPistol.NIF":"Clutter\\Chems\\Buffout01.NIF";
    item.name+=" (generic preview)";
   }
   float dimension=float(number(getDimension,form));
   item.scale=dimension>1?std::clamp(settings.size/dimension,.04f,1.5f):.25f;
  }
  return item;
 }
 bool readWheelInventory(int hand,std::vector<Item>& inventory,bool loadModels){
  inventory.clear();
  Element e;
  if(!call(hand==1?getWeapons:getAid,e)||(e.type!=4&&!(e.type==1&&e.value.number==0))){release(e);return false;}
  // An empty native inventory still exposes the neutral center cap.
  auto count=e.type==4&&e.value.array?arrays->size(e.value.array):0;
  if(count>4096){release(e);return false;}
  std::vector<Element> values(count);
  if(count&&!arrays->elements(e.value.array,values.data(),nullptr)){release(e);return false;}
  for(auto& value:values){
   if(value.type==2){
    auto item=wheelItem(hand,value.value.form,loadModels);
    if(item.form)inventory.push_back(std::move(item));
   }
   release(value);
  }
  release(e);
  std::sort(inventory.begin(),inventory.end(),[](const Item&a,const Item&b){return a.name<b.name;});
  return true;
 }
 #include "equipment_wheels.hpp"
 void open(int hand){
  if(!feature(hand==1?fc_features::Weapons:fc_features::Consumables))return;
  if(!hand&&ttr_field::v131Selected()&&!trackedHand(1)){
   tell("Right hand tracking lost. Reopen the aid wheel when ready.",true);return;
  }
  robot_repair::cancel();
  if(openHand>=0)close();items.clear();auto player=playerForm();auto root=scene::root(player);if(!root)return;
  Vec head;if(!pos("Bip01 Head",1,head))return;wheelHead=head;wheelRoot=scene::world(root).p;wheelBasis=scene::world(root);wheelBasis.scale=1;wheelCell=scene::cell(player);
  {std::lock_guard<std::mutex> lock(inputMutex);wheelXRHead=input.head;wheelXRValid=input.headValid;}
  wheelCarrierLost=false;wheelCarrier=mountedUIFrame(wheelCarrierFrame);
  if(wheelCarrier){
   wheelLocalHead=scene::inverseRotate(wheelCarrierFrame,wheelHead-wheelCarrierFrame.p)*(1/wheelCarrierFrame.scale);
   wheelLocalRoot=scene::inverseRotate(wheelCarrierFrame,wheelRoot-wheelCarrierFrame.p)*(1/wheelCarrierFrame.scale);
   wheelLocalBasis=cabinLocal(wheelCarrierFrame,wheelBasis);
   tutorialThread=GetCurrentThreadId();
   if(!tutorialPublished)tutorialPublished=native_pose_dispatch::subscribe(kill_camera_head::restore,publishTutorial);
   if(!tutorialPublished){wheelCarrier=nullptr;tell("Vehicle selector unavailable");return;}
  }
  if(!wheelEquipment::readWheel(hand,items)){tell("Inventory unavailable");return;}
  if(!hand)robot_repair::wheel(items);
  openHand=hand;page=0;uiEpoch++;selectorOpen=true;if(!buildPage())close();
 }
 void saveSprint(){
  WritePrivateProfileStringA("Sprint","Enabled",sprintConfig.enabled?"1":"0",settingsPath);
  WritePrivateProfileStringA("Sprint","ShowNotification",sprintNoticeEnabled?"1":"0",settingsPath);
  char value[40];sprintf_s(value,"%.1f",sprintConfig.apPerSecond);WritePrivateProfileStringA("Sprint","APPerSecond",value,settingsPath);
  sprintf_s(value,"%.2f",sprintConfig.start);WritePrivateProfileStringA("Sprint","StartThreshold",value,settingsPath);
  sprintf_s(value,"%.2f",sprintConfig.stop);WritePrivateProfileStringA("Sprint","StopThreshold",value,settingsPath);
  sprintf_s(value,"%.2f",sprintConfig.multiplier);WritePrivateProfileStringA("Sprint","SpeedMultiplier",value,settingsPath);
 }
 void saveLight(){
  WritePrivateProfileStringA("WristLight","Enabled",wrist_light::config.enabled?"1":"0",settingsPath);
  WritePrivateProfileStringA("WristLight","Projected",wrist_light::config.projected?"1":"0",settingsPath);
  WritePrivateProfileStringA("WristLight","HeadMount",wrist_light::config.headMount?"1":"0",settingsPath);
  auto write=[&](const char* key,float v){char text[40];sprintf_s(text,"%.3f",v);WritePrivateProfileStringA("WristLight",key,text,settingsPath);};
  auto& c=wrist_light::config;write("Brightness",c.brightness);write("BeamDegrees",c.angle);write("RangeMetres",c.range/69.99125f);write("Red",c.rgb[0]);write("Green",c.rgb[1]);write("Blue",c.rgb[2]);write("ForwardCm",c.forward/.6999125f);write("AboveCm",c.above/.6999125f);
 }
 void saveComfort(){auto& c=comfortConfig;auto put=[&](const char* section,const char* key,float value){char text[32];sprintf_s(text,"%.3f",value);WritePrivateProfileStringA(section,key,text,settingsPath);};
  auto flag=[&](const char* section,const char* key,unsigned value){WritePrivateProfileStringA(section,key,value?"1":"0",settingsPath);};
  flag("Hands","IndexFingers",c.fingers);flag("Hands","CustomGrip",c.grip);flag("Hands","Smoothing",c.smoothing);flag("Walking","Enabled",c.walking);flag("Walking","AutoWalk",c.autoWalk);put("Hands","GripPress",c.press);put("Hands","GripRelease",c.release);put("Hands","SmoothingMs",c.smoothMs);put("Walking","Speed",c.walkSpeed);put("Walking","Deadzone",c.deadzone);put("Walking","RunStart",c.runStart);
 }
 void heightText(){settingsText();}
 void adjustSprintStart(int direction){
  std::lock_guard<std::mutex> lock(comfortMutex);
  auto& c=comfortConfig;
  const float minimum=c.walking?std::max(.80f,c.runStart+.12f):.80f;
  sprintConfig.start=std::clamp(sprintConfig.start+direction*.01f,minimum,1.f);
  sprintConfig.stop=sprintConfig.start-.07f;
  c.sprintStart=sprintConfig.start;
  fc_comfort::sanitize(c);
 }
 void settingsText(){
  fc_settings::View v;v.epoch=uiEpoch;v.page=settingsPage;fc_comfort::Config comfort;
  bool fresh=false;
  if(settingsPage==fc_settings::Hands||settingsPage==fc_settings::Walking){
   std::lock_guard<std::mutex> lock(comfortMutex);
   comfort=comfortConfig;
   const auto now=GetTickCount64();
   fresh=(skeletalAt[0]&&now-skeletalAt[0]<150)||(skeletalAt[1]&&now-skeletalAt[1]<150);
  }
  namespace pages = fc_settings::pages;
  auto fieldCapabilities=[&](){
   fc_field_menu::Capabilities cap{};
   cap.hasHeavyThrows=build_adapter::inventory120!=0;
   bool dummy=false;
   cap.hasReload=(installedFieldModules&fc_features::bit(fc_features::Reload))!=0 && build_adapter::readManualReload(dummy);
   cap.hasLight=fieldLightInstalled;
   cap.hasRtHead=ttr120_rt_head_shadow::installed();
   cap.hasHolsters=fieldHolsters&&holster_layer_120::initialized;
   cap.hasTutorial=(installedFieldModules&fc_features::bit(fc_features::Tutorial))!=0;
   cap.hasPresentation=(installedFieldModules&fc_features::bit(fc_features::Presentation))!=0 && presentation_adapter::base!=nullptr;
   cap.hasRemapping=(installedFieldModules&fc_features::bit(fc_features::Remapping))!=0;
   cap.hasWeapons=(installedFieldModules&fc_features::bit(fc_features::Weapons))!=0;
   cap.hasConsumables=(installedFieldModules&fc_features::bit(fc_features::Consumables))!=0;
   cap.hasMouth=(installedFieldModules&fc_features::bit(fc_features::Mouth))!=0;
   cap.hasFingers=(installedFieldModules&fc_features::bit(fc_features::Fingers))!=0;
   cap.hasBook=(installedFieldModules&fc_features::bit(fc_features::Book))!=0;
   cap.hasButtercup=callButtercup!=nullptr;
   if(cap.hasButtercup&&pocketHorse)cap.buttercupMode=pocketHorse(0);
   cap.hasDriving=fieldGround&&GetModuleHandleW(L"FilthyCasualVehicles.dll")!=nullptr;
   cap.hasFlight=fieldFlight&&GetModuleHandleW(L"FilthyCasualVehicles.dll")!=nullptr;
   if(cap.hasDriving||cap.hasFlight){
    auto seats=reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(GetModuleHandleW(L"FilthyCasualVehicles.dll"),"FC_PassengerSeatsReady"));
    cap.hasPassengerSeats=seats&&seats();
   }
   cap.hasSettlements=fieldSettlements&&GetModuleHandleW(L"FilthyCasualSettlements.dll")!=nullptr;
   cap.hasTroops=fieldTroops&&GetModuleHandleW(L"FilthyCasualEnclave.dll")!=nullptr;
   cap.hasEyebot=fieldEyebot;
   cap.hasPool=fieldPool;
#ifdef FC_ARCHERY
   cap.hasArchery=bowplay::live;
#endif
   cap.hasPlayableRaces=playable_races::available&&playable_races::current>=0;
   readFieldComfort(cap.comfort);
   if(cabinSeat(cap.vehicle,sizeof cap.vehicle,1))cap.comfort.hasHeight=false;
   return cap;
  };
  auto fieldLiveValues=[&](){
   fc_field_menu::LiveValues val{};
   build_adapter::readManualReload(val.manualReload);
   val.rtHeadShadow=ttr120_rt_head_shadow::enabled.load();
   val.tutorialEnabled=tutorialEnabled;
   val.hudEnabled=presentation_adapter::enabled.load();
   val.fingersEnabled=feature(fc_features::Fingers);
   val.mouthEnabled=feature(fc_features::Mouth);
   val.weaponsEnabled=feature(fc_features::Weapons);
   val.consumablesEnabled=feature(fc_features::Consumables);
   val.bookEnabled=feature(fc_features::Book);
   const auto sel=holster_layer_120::store.selected;
   val.holsterSelected=sel;
   val.holsterLayoutName=holster_layer_120::layoutName(sel);
   val.holsterProfileSaved=holster_layer_120::store.profile[sel].saved;
   val.holsterPreviews=holster_layer_120::previewsEnabled;
   val.holsterMarkers=workshop_native_holsters::markersVisible();
   val.throwMode=throwMode;
   val.hardImpact=throwHard;
   val.crashStrength=crashStrength;
   val.bringCompanions=bringCompanions;
   val.baseOverrideAllegiance=(baseManifest.allegiance==fc_base::Allegiance::UnifiedBaseTeam);
#ifdef FC_ARCHERY
   val.archeryAimArc=bowplay::aimArc;
#endif
   val.sandboxOverride=sandboxOverride;
   val.playerRace=playable_races::current;
   val.mutantKitClaimed=playable_races::hasKit;
   val.mutantSize=playable_races::fullSize;
   val.chargeCount=robot_repair::stock.total;
   if(robot_repair::stock.next>=0){
    const auto& source=robot_power::sources[robot_repair::stock.next];
    val.chargeHP=source.hp;val.chargeCode=source.code;
   }
   val.light=wrist_light::config;
   return val;
  };
  switch(settingsPage){
  case fc_settings::TabQuick:
  case fc_settings::TabLight:
  case fc_settings::TabComfort:
  case fc_settings::TabGear:
  case fc_settings::TabControls:
  case fc_settings::TabWorld: {
   fieldMenuPage=fc_field_menu::build(fieldCapabilities(),fieldLiveValues(),unsigned(settingsPage));
   v=fieldMenuPage.view;
   v.epoch=uiEpoch.load();
   settingsPage=static_cast<fc_settings::Page>(v.page);
   lastFieldTab=settingsPage;
   break;
  }
  case fc_settings::WristHome: {
   if(fieldMenu){
    settingsPage=fc_settings::TabQuick;
    fieldMenuPage=fc_field_menu::build(fieldCapabilities(),fieldLiveValues(),unsigned(settingsPage));
    v=fieldMenuPage.view;
    v.epoch=uiEpoch.load();
    lastFieldTab=settingsPage;
    break;
   }
   bool manual=false;
   const bool canReload=build_adapter::readManualReload(manual);
   pages::wristHome(v, seatNames[seatContext], canReload, manual, feature(fc_features::Tutorial), tutorialEnabled);
   break;
  }
  case fc_settings::WristFeatures: {
   pages::features(v, wristFeatures, wristFeaturePage);
   break;
  }
  case fc_settings::WristControls: {
   pages::remapping(v);
   break;
  }
  case fc_settings::Home: {
   pages::home(v, seatNames[seatContext]);
   break;
  }
  case fc_settings::Height: {
   pages::height(v, seatNames[seatContext], seatContext, heightOffset, showSelectorPopups);
   break;
  }
  case fc_settings::Sprint: {
   pages::sprint(v, sprintConfig, sprintNoticeEnabled, feature(fc_features::Sprint));
   break;
  }
  case fc_settings::Light: {
   pages::light(v, wrist_light::config, feature(fc_features::Light));
   break;
  }
  case fc_settings::Comfort: {
   pages::comfort(v);
   if(feature(fc_features::Driving) && GetModuleHandleW(L"FilthyCasualVehicles.dll")){
    const char* levels[]={"NORMAL","HEAVY","INSANE"};
    pages::add(v,"Crash strength",levels[crashStrength],fc_settings::Number,"Change how far a struck car slides. Select to cycle or use the arrows.");
   }
   break;
  }
  case fc_settings::Hands: {
   pages::hands(v, comfort, fresh);
   break;
  }
  case fc_settings::WristHolsters: {
   strcpy_s(v.title,"HOLSTER LAYOUTS");
   const auto sel=holster_layer_120::store.selected;
   pages::add(v,"Layout",holster_layer_120::layoutName(sel),fc_settings::Number,"Pick a slot, then load it or save your current positions.");
   pages::add(v,"Load profile",holster_layer_120::store.profile[sel].saved?"SAVED":"PRESET",fc_settings::Action,"Empty both hands to load a layout. Your favorites stay assigned.");
   pages::add(v,"Save current","SAVE",fc_settings::Action,"Save the eight holster positions and preview setting in this slot.");
   pages::add(v,"Hover previews",holster_layer_120::previewsEnabled?"ON":"OFF",fc_settings::Toggle,"Briefly show the item miniature when your hand reaches a slot.");
   pages::add(v,"Edit markers",workshop_native_holsters::markersVisible()?"ON":"OFF",fc_settings::Toggle,"Toggle Kupo's numbered holster markers.");
   break;
  }
  case fc_settings::Walking: {
   pages::walking(v, comfort);
   break;
  }
  default: {
   pages::lampPosition(v, wrist_light::config);
   break;
  }
  }
  if(wristSettings&&!wristSettingsStatus.empty())strncpy_s(v.note,wristSettingsStatus.c_str(),_TRUNCATE);
  settingsNav.selected=std::clamp(settingsNav.selected,0,std::max(0,int(v.count)-(wristSettings?1:0)));v.selected=settingsNav.selected;
  std::lock_guard<std::mutex> lock(settingsMutex);settingsView=v;
 }
 void openSettings(){if(wristSettings||nativeSettingsAvailable())return;settingsPage=fc_settings::Home;settingsNav={};settingsHover=-1;heightMenu=true;++uiEpoch;settingsText();}
 void saveHeight(float offset){
  if(offset==heightOffset.load())return;
  char value[32];sprintf_s(value,"%.1f",offset*100);
  if(!WritePrivateProfileStringA("Seated",seatKeys[seatContext],value,settingsPath)){
   tell("Could not save the seat height. Previous height kept.",true);
   return;
  }
  const float saved=float(atof(value))*.01f;
  seatOffsets[seatContext]=saved;heightOffset=saved;
  log("HEIGHT saved context=%s offset=%s cm",seatNames[seatContext],value);
 }
 void settingsBack(){
  settingsHover=-1;settingsNav={};
  wristSettingsStatus.clear();
  if(fieldMenu){
   if(settingsPage==fc_settings::WristControls||settingsPage==fc_settings::WristSettlement||settingsPage==fc_settings::WristEyebot||settingsPage==fc_settings::WristEquipment||settingsPage==fc_settings::WristPool){settingsPage=lastFieldTab;settingsNav.selected=lastFieldRow;settingsText();return;}
   wristSettings=false;return;
  }
  if(settingsPage==fc_settings::WristHome){wristSettings=false;return;}
  if(settingsPage==fc_settings::Home){heightMenu=false;tell("Settings saved",true);return;}
  settingsPage=settingsPage==fc_settings::LampPosition?fc_settings::Light:(settingsPage==fc_settings::Hands||settingsPage==fc_settings::Walking)?fc_settings::Comfort:wristSettings?fc_settings::WristHome:fc_settings::Home;settingsText();
 }
 void settingsActivate(int direction,bool select){
  int row=settingsNav.selected;auto oldPage=settingsPage;
  unsigned count;{std::lock_guard<std::mutex> lock(settingsMutex);count=settingsView.count;}
  if(row==int(count)){if(select)settingsBack();return;}
  if(wristSettings)wristSettingsStatus.clear();
  if(isFieldTab(settingsPage)){
   using R=fc_field_menu::RowId;
   const R id=(row>=0&&row<int(fc_settings::MaxRows))?fieldMenuPage.rowIds[row]:R::None;
   auto toggleBit=[&](int bitId){
    const uint32_t b=fc_features::bit(bitId);
    const bool next=direction?direction>0:!(featureMask.load()&b);
    if(next)featureMask.fetch_or(b);else featureMask.fetch_and(~b);
   };
   fc_field_comfort::State fc{};
   auto saveComfortRow=[&]{
    if(writeFieldComfort(fc))return true;
    wristSettingsStatus="Could not save comfort settings.";
    return false;
   };
   auto& lightCfg=wrist_light::config;
   switch(id){
   case R::ReloadMode:
    if((select||direction)&&!changeReloadMode(direction,false))wristSettingsStatus="Could not change reload mode.";
    break;
   case R::VehicleSeat:
    if(select)wristSettingsStatus=cabinSeat(nullptr,0,2)?"Close Pip-Boy to adjust seat.":"Board a vehicle first.";
    break;
   case R::HeightEnabled:
    if((select||direction)&&readFieldComfort(fc)){
     fc.heightEnabled=(direction?direction>0:!fc.heightEnabled)?1:0;
     saveComfortRow();
    }
    break;
   case R::HeightOffset:
    if(readFieldComfort(fc)){
     if(direction){fc.heightEnabled=1;fc.heightCm=std::clamp(fc.heightCm+float(direction),-50.f,120.f);saveComfortRow();}
     else if(select&&settingsPage==fc_settings::TabQuick){fc.heightEnabled=fc.heightEnabled?0:1;saveComfortRow();}
    }
    break;
   case R::HeightReset:
    if(select&&readFieldComfort(fc)){fc.heightCm=0.f;if(saveComfortRow())wristSettingsStatus="Height reset to 0 cm.";}
    break;
   case R::GripEnabled:
    if((select||direction)&&readFieldComfort(fc)){fc.gripEnabled=(direction?direction>0:!fc.gripEnabled)?1:0;saveComfortRow();}
    break;
   case R::GripPress:
    if(direction&&readFieldComfort(fc)){fc.gripEnabled=1;fc.gripPress=std::clamp(fc.gripPress+direction*.05f,std::max(.15f,fc.gripRelease+.05f),.95f);saveComfortRow();}
    break;
   case R::GripRelease:
    if(direction&&readFieldComfort(fc)){fc.gripEnabled=1;fc.gripRelease=std::clamp(fc.gripRelease+direction*.05f,.05f,fc.gripPress-.05f);saveComfortRow();}
    break;
   case R::WalkEnabled:
    if((select||direction)&&readFieldComfort(fc)){fc.walkingEnabled=(direction?direction>0:!fc.walkingEnabled)?1:0;saveComfortRow();}
    break;
   case R::WalkDeadzone:
    if(direction&&readFieldComfort(fc)){fc.walkingEnabled=1;fc.walkDeadzone=std::clamp(fc.walkDeadzone+direction*.01f,.05f,std::min(.40f,fc.walkRunStart-.10f));saveComfortRow();}
    break;
   case R::WalkRunStart:
    if(direction&&readFieldComfort(fc)){fc.walkingEnabled=1;fc.walkRunStart=std::clamp(fc.walkRunStart+direction*.01f,fc.walkDeadzone+.10f,.85f);saveComfortRow();}
    break;
   case R::WalkSpeed:
    if(direction&&readFieldComfort(fc)){fc.walkingEnabled=1;fc.walkSpeed=std::clamp(fc.walkSpeed+direction*.05f,.20f,.85f);saveComfortRow();}
    break;
   case R::FingersEnabled:
    if(select||direction)toggleBit(fc_features::Fingers);
    break;
   case R::LightEnabled:
    if(select||direction){lightCfg.enabled=direction?direction>0:!lightCfg.enabled;saveLight();}
    break;
   case R::LightMount:
    if(select||direction){
     lightCfg.headMount=direction?direction>0:!lightCfg.headMount;wrist_light::cordSwing.ready=false;saveLight();
     wristSettingsStatus=lightCfg.headMount?"Lamp on your head. Look to aim.":"Lamp on your wrist. Point to aim.";
    }
    break;
   case R::LightBrightness:
    if(direction){lightCfg.brightness=std::clamp(lightCfg.brightness+direction*.1f,0.f,5.f);saveLight();}
    break;
   case R::LightAngle:
    if(direction){lightCfg.angle=std::clamp(lightCfg.angle+direction*2.f,10.f,90.f);saveLight();}
    break;
   case R::LightRange:
    if(direction){lightCfg.range=std::clamp(lightCfg.range+direction*350.f,350.f,3500.f);saveLight();}
    break;
   case R::LightColor:
    if(select||direction){
     const float colours[][3]={{1,.93f,.78f},{1,1,1},{.55f,1,.55f},{1,.6f,.25f}};
     int preset=lightCfg.rgb[0]<.8f?2:lightCfg.rgb[1]<.8f?3:lightCfg.rgb[2]<.9f?0:1;
     const int step=direction?direction:1;
     memcpy(lightCfg.rgb,colours[(preset+step+4)%4],sizeof lightCfg.rgb);
     saveLight();
    }
    break;
   case R::LightForward:
    if(direction){lightCfg.forward=std::clamp(lightCfg.forward+direction*.7f,-7.f,14.f);saveLight();}
    break;
   case R::LightAbove:
    if(direction){lightCfg.above=std::clamp(lightCfg.above+direction*.7f,0.f,7.f);saveLight();}
    break;
   case R::RtHeadShadow:
    if(select||direction){
     const bool next=direction?direction>0:!ttr120_rt_head_shadow::enabled.load();
     ttr120_rt_head_shadow::enabled.store(next);
     WritePrivateProfileStringA("RayTracing","PlayerHeadShadow",next?"1":"0",settingsPath);
     log("TTR RT head shadow toggled=%d",next?1:0);
    }
    break;
   case R::HolsterLayout:
    if(direction){
     holster_layer_120::store.selected=(holster_layer_120::store.selected+(direction<0?2:1))%3;
    }else if(select){
     if(settingsPage==fc_settings::TabQuick)
      wristSettingsStatus=holster_layer_120::loadProfile(scripts)?"Holster layout loaded.":"Clear both hands first.";
     else
      holster_layer_120::store.selected=(holster_layer_120::store.selected+1)%3;
    }
    break;
   case R::HolsterLoad:
    if(select)wristSettingsStatus=holster_layer_120::loadProfile(scripts)?"Holster profile loaded.":"Clear both hands first.";
    break;
   case R::HolsterSave:
    if(select)wristSettingsStatus=holster_layer_120::saveCurrentProfile(scripts)?"Holster profile saved.":"Could not save holster profile.";
    break;
   case R::HolsterPreviews:
    if(select||direction){
     const bool next=direction?direction>0:!holster_layer_120::previewsEnabled;
     if(next!=holster_layer_120::previewsEnabled&&!holster_layer_120::togglePreviews())
      wristSettingsStatus="Could not save hover previews. Setting unchanged.";
    }
    break;
   case R::HolsterMarkers:
    if(select||direction){
     const bool next=direction?direction>0:!workshop_native_holsters::markersVisible();
     workshop_native_holsters::showMarkers(next);
    }
    break;
   case R::MouthUse:
    if(select||direction)toggleBit(fc_features::Mouth);
    break;
   case R::WeaponWheel:
    if(select||direction)toggleBit(fc_features::Weapons);
    break;
   case R::AidWheel:
    if(select||direction)toggleBit(fc_features::Consumables);
    break;
   case R::ControlsBook:
    if(select||direction)toggleBit(fc_features::Book);
    break;
   case R::Tutorials:
    if(select||direction)setTutorial(direction?direction>0:!tutorialEnabled);
    break;
   case R::HudDialogue:
    if(select||direction){
     const bool next=direction?direction>0:!presentation_adapter::enabled.load();
     presentation_adapter::enabled=next;floating_hud_adapter::enabled=next;
     if(!next)presentation_adapter::setSpeaker(0,{});
     WritePrivateProfileStringA("Presentation","StableWorldPanels",next?"1":"0",settingsPath);
     log("TTR %s HUD & dialogue toggled=%d",ttr_field::is130()?"1.3":"1.2",next?1:0);
    }
    break;
   case R::OpenControls:
    if(select)settingsPage=fc_settings::WristControls;
    break;
   case R::OpenSettlements:
   case R::OpenTroops:
    if(select)settingsPage=fc_settings::WristSettlement;
    break;
   case R::NpcAllegiance:
    if(select||direction){
     const bool next=direction?(direction>0):(baseManifest.allegiance!=fc_base::Allegiance::UnifiedBaseTeam);
     const auto previousPolicy=baseManifest.allegiance;
     baseManifest.allegiance=next?fc_base::Allegiance::UnifiedBaseTeam:fc_base::Allegiance::NativeFactions;
     const std::string manifestPath=gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\BaseManifest.json";
     if(!baseManifest.save(manifestPath)){
      baseManifest.allegiance=previousPolicy;
      wristSettingsStatus="Could not save faction settings.";
      break;
     }
     log("TTR %s NPC allegiance -> %s",ttr_field::is130()?"1.3":"1.2",fc_base::Manifest::allegianceName(baseManifest.allegiance));
    }
    break;
   case R::OpenEquipment:
    if(select)settingsPage=fc_settings::WristEquipment;
    break;
   case R::OpenPool:
    if(select)settingsPage=fc_settings::WristPool;
    break;
   case R::OpenEyebot:
    if(select)settingsPage=fc_settings::WristEyebot;
    break;
   case R::ThrowImpact:
    if(select||direction){
     bool hard=direction?direction>0:!throwHard;
     if(WritePrivateProfileStringA("HeavyThrows","HardImpact",hard?"1":"0",settingsPath)){throwHard=hard;heavy_game::reset();}
     else wristSettingsStatus="Could not save impact setting.";
    }
    break;
   case R::HeavyThrows:
    if(select||direction){
     const int next=!direction?(throwMode+1)%3:std::clamp(throwMode+direction,0,2);
     const char digits[]={char('0'+next),0};
     if(WritePrivateProfileStringA("HeavyThrows","Mode",digits,settingsPath)){throwMode=next;heavy_game::reset();}
     else wristSettingsStatus="Could not save throw mode.";
    }
    break;
   case R::CallButtercup:
    if(select&&callButtercup){
     if(mountedVehicle())wristSettingsStatus="Dismount first.";
     else if(pocketHorse){
      switch(pocketHorse(sandboxOverride?2u:1u)){
       case 2:wristSettingsStatus="Close the Pip-Boy to unfold Buttercup.";break;
       case 3:wristSettingsStatus="Close the Pip-Boy to pocket Buttercup.";break;
       case 4:{
        char msg[96];sprintf_s(msg,"Buttercup parts %d/4. Find the head, body, legs and drive.",
            buttercupParts?int(number(buttercupParts)):0);
        wristSettingsStatus=msg;break;
       }
       case 5:wristSettingsStatus="Call Buttercup outdoors on open, level ground.";break;
       case 6:wristSettingsStatus="Dismount first.";break;
       default:wristSettingsStatus="Buttercup is unavailable.";break;
      }
     }
     else {
      Element e;
      const bool ok=call(callButtercup,e,bits(float(sandboxOverride?1:0)))&&e.type==2&&e.value.form;
      release(e);
      if(ok){wristSettingsStatus="Buttercup is here. Grip both sides.";}
      else if(buttercupStatus&&int(number(buttercupStatus))==2){
       const int have=buttercupParts?int(number(buttercupParts)):0;
       char msg[96];sprintf_s(msg,"Need 4 Buttercup parts (%d/4). Scavenge traders or enable Sandbox override.",have);
       wristSettingsStatus=msg;
      }else{
       wristSettingsStatus="Call Buttercup outdoors on foot.";
      }
     }
    }
    break;
   case R::ArcheryAimArc:
#ifdef FC_ARCHERY
    if(select||direction){
     const bool next=direction?direction>0:!bowplay::aimArc;
     bowplay::setAimArc(next);
     wristSettingsStatus=next?"Archery aim arc ON.":"Archery aim arc OFF.";
    }
#endif
    break;
   case R::RobotRepair:
    if(select&&robot_repair::active())wristSettingsStatus=robot_repair::repair();
    break;
   case R::MutantSize:
    if((select||direction)&&playable_races::available){
     playable_races::fullSize=direction?direction>0:!playable_races::fullSize;playable_races::sizeAt=0;
     WritePrivateProfileStringA("Races","FullSizeMutant",playable_races::fullSize?"1":"0",settingsPath);
     wristSettingsStatus=playable_races::fullSize?"Close the menu to stand at full mutant height.":"Close the menu to return to human height.";
    }
    break;
   case R::MutantKit:
    if(select&&playable_races::available&&playable_races::current==2){
     if(number(playable_races::isChild)||mountedVehicle())
      wristSettingsStatus="Finish childhood or dismount to take the kit.";
     else if(number(playable_races::claimed))
      wristSettingsStatus="Kit claimed. Loot mutants for more armor.";
     else if(number(playable_races::claim)){
      playable_races::hasKit=true;
      wristSettingsStatus="Kit added. Equip it in Items > Apparel.";
      log("RACES issued mutant kit");
     }else wristSettingsStatus="Kit unavailable. Check FCPlayableRaces.";
    }
    break;
   case R::SandboxOverride:
    if(select||direction){
     const bool next=direction?direction>0:!sandboxOverride;
     if(WritePrivateProfileStringA("Sandbox","Override",next?"1":"0",settingsPath)){
      sandboxOverride=next;
      if(sandboxFreeBuild)number(sandboxFreeBuild,bits(float(next?1:0)));
      wristSettingsStatus=next?"Sandbox on. Supplies unlocked.":"Sandbox off. Supplies locked.";
      log("SANDBOX override=%d",next?1:0);
     }else wristSettingsStatus="Could not save sandbox setting.";
    }
    break;
   case R::SandboxSupply:
    if(select&&sandboxOverride){
     bool any=false;
     if(sandboxSupplyScript&&number(sandboxSupplyScript)>0)any=true;
#ifdef FC_ARCHERY
     if(bowplay::grantSupply())any=true;
#endif
     wristSettingsStatus=any?"Added supplies for installed modules.":"Load a save first.";
     log("SANDBOX supply granted=%d",any?1:0);
    }
    break;
   case R::BringCompanions:
    if(select||direction){
     const bool next=direction?direction>0:!bringCompanions;
     if(WritePrivateProfileStringA("Driving","BringCompanions",next?"1":"0",settingsPath))bringCompanions=next;
     else wristSettingsStatus="Could not save passenger setting.";
    }
    break;
   case R::CrashStrength:
    if(select||direction){
     const int next=!direction?(crashStrength+1)%3:std::clamp(crashStrength+direction,0,2);
     const char digits[]={char('0'+next),0};
     if(WritePrivateProfileStringA("Driving","CrashStrength",digits,settingsPath))crashStrength=next;
     else wristSettingsStatus="Could not save crash strength.";
    }
    break;
   default: return;
   }
  }else if(settingsPage==fc_settings::WristHome){
   if(row==0){
    if((select||direction)&&!changeReloadMode(direction,false))wristSettingsStatus="Could not change reload mode.";
   }else if(row==7){
    if(select&&feature(fc_features::Tutorial))setTutorial(!tutorialEnabled);
   }else if(select){
    constexpr fc_settings::Page pages[]{fc_settings::WristHome,fc_settings::Height,fc_settings::Sprint,
        fc_settings::Light,fc_settings::Comfort,fc_settings::WristFeatures,fc_settings::WristControls};
    settingsPage=pages[row];
    if(settingsPage==fc_settings::WristFeatures){wristFeaturePage=0;const auto available=availableFeatures();wristFeatures.begin(featureMask,available);wristFeatures.available=available;}
   }
  }else if(settingsPage==fc_settings::WristFeatures){
   if(!select)return;
   const auto featureRows=fc_settings::pages::wristFeatureRows(wristFeatures.available,wristFeaturePage);
   if(row<featureRows.count){wristFeatures.toggle(featureRows.ids[row]);}
   else if(row<featureRows.count+2){
    wristFeaturePage=(wristFeaturePage+(row==featureRows.count?featureRows.pages-1:1))%featureRows.pages;
    settingsNav={};
   }else if(fc_features::write(featurePath,wristFeatures.pending)){
    const bool restart=fc_features::restartNeeded(wristFeatures.pending,addonSessionMask);
    applyFeatures(wristFeatures.pending);settingsPage=fc_settings::WristHome;
    wristSettingsStatus=restart?"Saved. Restart for add-on changes.":"Features saved.";
   }else wristSettingsStatus="Could not save features.";
  }else if(settingsPage==fc_settings::WristControls){
   return; // The device host gives the existing input editor its own focus.
  }else if(settingsPage==fc_settings::Home){if(!select)return;
   if(row==0)settingsPage=fc_settings::Height;
   else if(row==1)settingsPage=fc_settings::Sprint;
   else if(row==2)settingsPage=fc_settings::Light;
   else if(row==3){openFeatures();return;}
   else if(row==4){auto m=GetModuleHandleW(L"SeatedInput.dll");using Open=void(__cdecl*)();auto fn=m?reinterpret_cast<Open>(GetProcAddress(m,"SC_OpenControls")):nullptr;if(fn){heightMenu=false;fn();}return;}
   else if(row==5)settingsPage=fc_settings::Comfort;
   else {settingsBack();return;}
  }else if(settingsPage==fc_settings::Height){
   if(row==0&&direction)saveHeight(std::clamp(heightOffset+direction*.01f,-.5f,seatContext?.5f:1.2f));
   else if(row==1&&select&&!seatContext){
    float sample=0;
    {std::lock_guard<std::mutex> lock(heightSampleMutex);if(heightSampleAt&&GetTickCount64()-heightSampleAt<300)sample=physicalHeight.load();}
    if(sample>.2f)saveHeight(std::clamp(desiredHeight-sample,-.5f,1.2f));
    else {tell("Hold your head steady, then calibrate again",true);return;}
   }
   else if(row==2&&select)saveHeight(0);
   else if(row==3&&(select||direction)){showSelectorPopups=direction?direction>0:!showSelectorPopups;WritePrivateProfileStringA("UI","ShowSelectorPopups",showSelectorPopups?"1":"0",settingsPath);}
  }else if(settingsPage==fc_settings::Sprint){
   if(row==0&&(select||direction))sprintConfig.enabled=direction?direction>0:!sprintConfig.enabled;
   else if(row==1&&direction)sprintConfig.multiplier=std::clamp(sprintConfig.multiplier+direction*.1f,1.f,2.5f);
   else if(row==2&&direction)sprintConfig.apPerSecond=std::clamp(sprintConfig.apPerSecond+direction,0.f,100.f);
   else if(row==3&&direction)adjustSprintStart(direction);
   else if(row==4&&(select||direction))sprintNoticeEnabled=direction?direction>0:!sprintNoticeEnabled;
   saveSprint();
  }else if(settingsPage==fc_settings::Light){auto& c=wrist_light::config;
   if(row==0&&(select||direction))c.enabled=direction?direction>0:!c.enabled;
   else if(row==1&&direction)c.brightness=std::clamp(c.brightness+direction*.1f,0.f,5.f);
   else if(row==2&&direction)c.angle=std::clamp(c.angle+direction*2.f,10.f,90.f);
   else if(row==3&&direction)c.range=std::clamp(c.range+direction*350.f,350.f,3500.f);
   else if(row==4&&direction){const float colours[][3]={{1,.93f,.78f},{1,1,1},{.55f,1,.55f},{1,.6f,.25f}};int preset=c.rgb[0]<.8f?2:c.rgb[1]<.8f?3:c.rgb[2]<.9f?0:1;memcpy(c.rgb,colours[(preset+direction+4)%4],sizeof c.rgb);}
   else if(row==5&&select)settingsPage=fc_settings::LampPosition;
   saveLight();
  }else if(settingsPage==fc_settings::WristHolsters){
   if(row==0&&(select||direction)){
    holster_layer_120::store.selected=(holster_layer_120::store.selected+(direction<0?2:1))%3;
   }else if(row==1&&select){
    wristSettingsStatus=holster_layer_120::loadProfile(scripts)?"Holster profile loaded.":"Clear both hands first.";
   }else if(row==2&&select){
    wristSettingsStatus=holster_layer_120::saveCurrentProfile(scripts)?"Holster profile saved.":"Could not save holster profile.";
   }else if(row==3&&(select||direction)){
    if(!holster_layer_120::togglePreviews())wristSettingsStatus="Could not save hover previews. Setting unchanged.";
   }else if(row==4&&(select||direction)){
    workshop_native_holsters::showMarkers(!workshop_native_holsters::markersVisible());
   }
  }else if(settingsPage==fc_settings::Comfort){
   if(row==2 && feature(fc_features::Driving)){
    const int next=!direction?(crashStrength+1)%3:std::clamp(crashStrength+direction,0,2);
    const char digits[]={char('0'+next),0};
    if(WritePrivateProfileStringA("Driving","CrashStrength",digits,settingsPath))crashStrength=next;
   }else if(select&&row<2)settingsPage=row?fc_settings::Walking:fc_settings::Hands;
  }else if(settingsPage==fc_settings::Walking&&row==3){
   if(direction){adjustSprintStart(direction);saveSprint();}
  }else if(settingsPage==fc_settings::Hands||settingsPage==fc_settings::Walking){
   std::lock_guard<std::mutex> lock(comfortMutex);auto& c=comfortConfig;auto toggle=[&](uint32_t& value){if(select||direction)value=direction?direction>0:!value;};
   if(settingsPage==fc_settings::Hands){if(row==0)toggle(c.fingers);else if(row==1)toggle(c.grip);else if(row==2&&direction)c.press+=direction*.05f;else if(row==3&&direction)c.release+=direction*.05f;else if(row==4)toggle(c.smoothing);else if(row==5&&direction)c.smoothMs+=direction;}
   else {
    if(row==0)toggle(c.walking);
    else if(row==1&&direction)c.deadzone=std::min(c.deadzone+direction*.01f,c.runStart-.10f);
    else if(row==2&&direction)c.runStart+=direction*.01f;
    else if(row==4&&direction)c.walkSpeed+=direction*.05f;
    else if(row==5)toggle(c.autoWalk);
   }
   fc_comfort::sanitize(c);saveComfort();
  }else{auto& c=wrist_light::config;if(direction){if(row==0)c.forward=std::clamp(c.forward+direction*.7f,-7.f,14.f);else c.above=std::clamp(c.above+direction*.7f,0.f,7.f);}saveLight();}
  if(settingsPage!=oldPage){if(isFieldTab(oldPage))lastFieldRow=row;settingsNav={};settingsHover=-1;}
  settingsText();
 }
 void settingsTick(const Input& current,ULONGLONG now){
  const auto& r=current.h[1];const auto& l=current.h[0];const auto& pr=previous.h[1];const auto& pl=previous.h[0];
  if(r.secondary&&!pr.secondary){settingsBack();return;}
  float x=r.x,y=r.y;if(x*x+y*y<l.x*l.x+l.y*l.y){x=l.x;y=l.y;}
  int count;{std::lock_guard<std::mutex> lock(settingsMutex);count=int(settingsView.count);}
  if(!count)return;
  int was=settingsNav.selected;int direction=settingsNav.step(x,y,now,count+1);
  if(direction){settingsActivate(direction,false);return;}
  if(was!=settingsNav.selected)settingsText();
  int pointer=settingsHover.load();bool trigger=false;
  if(pointer>=0){int hand=pointer>>16;trigger=hand==0?(l.trigger>.65f&&pl.trigger<=.65f):(r.trigger>.65f&&pr.trigger<=.65f);}
  bool confirm=(r.primary&&!pr.primary)||(l.primary&&!pl.primary);
  if(trigger){int hit=pointer&65535;if(hit==fc_settings::Back){settingsBack();return;}int row=hit/3;if(row>=count)return;settingsNav.selected=row;settingsActivate(hit%3==1?-1:hit%3==2?1:0,true);}
  else if(confirm)settingsActivate(0,true);
 }

 void applyReloadPreference(){
   if(!nativeReloadCaptured)nativeReloadCaptured=build_adapter::readManualReload(nativeReloadManual);
   if((reloadModeExplicit||feature(fc_features::Reload))&&!reloadPreferenceApplied&&nativeReloadCaptured&&
      build_adapter::setManualReload(!automaticReload)){
    reloadPreferenceApplied=true;
    log("RELOAD preference applied: %s",automaticReload?"automatic":"manual");
   }
 }

 bool toggleReload(bool notify){
   return feature(fc_features::Reload)&&changeReloadMode(0,notify);
 }

 bool changeReloadMode(int direction,bool notify){
   bool manual=false;
   if(build_adapter::readManualReload(manual)){
    const bool nextManual=direction?direction<0:!manual;
    if(nextManual==manual){
     if(!nextManual&&tutorialEnabled)setTutorial(false);
     return true;
    }
    if(build_adapter::setManualReload(nextManual)){
     if(WritePrivateProfileStringA("Weapons","ReloadPreference",nextManual?"Manual":"Automatic",settingsPath)){
      automaticReload=!nextManual;
      if(!nextManual&&tutorialEnabled)setTutorial(false);
      reloadModeExplicit=reloadPreferenceApplied=true;
      if(notify)tell(automaticReload?"Automatic reload ON":"Manual reload ON",true);
      log("RELOAD MODE: %s",automaticReload?"automatic":"manual");
      return true;
     }
     build_adapter::setManualReload(manual);
    }
   }
   if(notify)tell("Reload mode unavailable; unchanged",true);
   log("RELOAD MODE: change refused");
   return false;
 }
 void cullNode(void* node,bool hidden){if(node){auto& flags=scene::field<unsigned>(node,0x30);flags=hidden?flags|1:flags&~1u;}}
 void cullWristBranch(void* node,bool hidden,int depth=0){
  if(!node||depth>32)return;cullNode(node,hidden);
  // The native VR draw list may retain already-collected geometry for an eye.
  // Collapse only this addon's alternate mode branch as well as culling it.
  // Its authored root scale is one; use a finite nonzero hidden scale.
  if(depth==0){scene::local(node).scale=hidden?.0001f:1.f;scene::update(node);}
  auto vt=scene::field<void**>(node,0);
  if(!reinterpret_cast<void*(__thiscall*)(void*)>(vt[3])(node))return;
  auto count=scene::field<unsigned short>(node,0xA6);auto children=scene::field<void**>(node,0xA0);
  if(!children||count>4096)return;
  for(unsigned i=0;i<count;i++)cullWristBranch(children[i],hidden,depth+1);
 }
 void clearWrist(){
  for(auto& p:wristPlungers)p={};
  wristTouch.reset();wristFrame={};wristNode=nullptr;wristRig=nullptr;
  if(wristAttached)number(detach,wristAttachment);if(wristInserted)number(removeNode,wristHolder);
  wristAttached=wristInserted=false;wristRetry=0;
 }
 int updateWrist(void* root,ULONGLONG now,bool usable){
  if(!wristEnabled){wristTouch.reset();return -1;}
  if(wristRig&&root!=wristRig){for(auto& p:wristPlungers)p={};wristNode=wristRig=nullptr;wristInserted=wristAttached=false;wristRetry=0;wristTouch.reset();}
  wristFrame=wrist_controls::sample(root);
  if(!wristFrame.valid||!usable){cullNode(wristNode,true);wristTouch.update(wristFrame,now,false);return -1;}
  if(!wristNode&&now>=wristRetry){
   wristRetry=now+2000;
   if(!wristInserted)wristInserted=number(insert,wristHolder)!=0;
   if(wristInserted&&!wristAttached)wristAttached=number(attach,wristAttachment)!=0;
   if(wristAttached){wristNode=scene::find(root,wristHolder);wristRig=root;if(wristNode){scene::moveParent(wristNode,wristFrame.anchor);
    for(int i=0;i<5;i++){auto& p=wristPlungers[i];p.node=scene::find(wristNode,wristPlungerNames[i]);if(p.node)p.rest=scene::local(p.node).p;}
    log("WRIST native model attached");}}
  }
  if(!wristNode){wristTouch.update(wristFrame,now,false);return -1;}
  if(!scene::setWorld(wristNode,wristFrame.world)){cullNode(wristNode,true);wristTouch.update(wristFrame,now,false);return -1;}
  cullNode(wristNode,false);
  bool manual=false;bool known=build_adapter::readManualReload(manual);
  // TTR also traverses draw geometry directly; hide the variant's actual shapes,
  // not only its parent NiNode, so the alternate letter cannot remain visible.
  cullWristBranch(scene::find(wristNode,"FC_Reload_Auto"),!known||manual);
  cullWristBranch(scene::find(wristNode,"FC_Reload_Manual"),!known||!manual);
  // Move only the button plunger; bezels and cuff stay rigid on the forearm.
  // Rest transforms come from the NIF, so depression never accumulates.
  for(int i=0;i<5;i++){auto& p=wristPlungers[i];if(!p.node)continue;
   int action=i<2?i:(i<4?2:3);
   p.depression=wrist_controls::visualPress(wristFrame,action);
   scene::local(p.node).p=p.rest+scene::Vec{0,0,-wrist_controls::PressTravel*p.depression};
   scene::update(p.node);
  }
  return wristTouch.update(wristFrame,now,!selectorOpen&&!heightMenu&&!weaponTransition);
 }
 void clearTutorialVisual(){
  tutorialAnchorValid=false;tutorialCarrier=nullptr;tutorialRig=nullptr;
  tutorial_visual::clear();
  if(tutorialAttached)number(detach,"FCTutorialMount|FilthyCasual\\tutorial.nif");
  if(tutorialInserted)number(removeNode,"FCTutorialMount");
  tutorialAttached=tutorialInserted=false;
 }
 bool ensureTutorialVisual(){
  if(tutorial_visual::pin.node)return true;
  auto now=GetTickCount64();if(now<tutorialVisualRetry)return false;tutorialVisualRetry=now+2000;
  if(!tutorialInserted)tutorialInserted=number(insert,"FCTutorialMount")!=0;
  if(tutorialInserted&&!tutorialAttached)tutorialAttached=number(attach,"FCTutorialMount|FilthyCasual\\tutorial.nif")!=0;
  auto node=scene::find(scene::root(playerForm()),"FC_Tutorial");
  bool ok=node&&tutorial_visual::bind(node);log("TUTORIAL visual insert=%d attach=%d bind=%d",tutorialInserted,tutorialAttached,ok);return ok;
 }
 // Only the completed rig owns these transforms. A detached magazine can
 // still be named ##Clip, even after it has fallen through the world. Never
 // use the clip's current position as the receiving socket.
 bool guideAtWell=false;
 scene::Vec guideWell{},guideHand{};
 void drawWellGuide(){
  guideAtWell=false;
  if(!build_adapter::inventory120||!tutorialRig||!tutorialWeapon||!tutorialWeapon->mag.present||
     !tutorialForm||!manualGuide.empty||manualGuide.weapon!=tutorialForm||
     (tutorialStep!=reload_tutorial::Step::FetchAmmo&&tutorialStep!=reload_tutorial::Step::InsertMagazine))return;
  const auto& part=tutorialWeapon->mag;
  const int hand=build_adapter::drawnWeaponHand();
  if(hand!=0&&hand!=1)return;
  auto wrist=scene::find(tutorialRig,hand?"Bip01 R Hand":"Bip01 L Hand");
  if(!wrist)return;
  auto frame=scene::find(wrist,"Weapon");
  if(!frame)frame=scene::find(tutorialRig,"Weapon");
  if(!frame)return;
  const auto& handle=tutorialWeapon->handle;
  // Only accept the drawn model with a known, attached moving part.
  auto witness=handle.present?scene::find(frame,handle.node.c_str()):scene::find(frame,part.node.c_str());
  if(!witness)return;
  const auto f=scene::world(frame);
  const auto palm=scene::world(wrist).p;
  const auto centre=tutorial_adapter::position(frame,part.face);
  if(!(f.scale>.1f&&f.scale<3.f&&scene::distance(f.p,palm)<24.f&&
       scene::distance(centre,palm)<36.f&&scene::distance(scene::world(witness).p,f.p)<75.f*f.scale))return;
  tutorial_visual::box(0,centre,std::clamp(part.spread*.78f,1.7f,3.5f)*f.scale,f);
  guideAtWell=tutorial_visual::shown==12;
  guideWell=centre;guideHand=palm;
 }
 void drawTutorial(){
  if(tutorialStep==reload_tutorial::Step::Hidden){tutorial_visual::hide();return;}
  if(!tutorial_visual::pin.node||!tutorialRig)return;
  tutorial_visual::begin();auto& r=tutorialNative.reload;
  guideAtWell=false;
  if(!tutorialNative.valid)drawWellGuide();
  if(tutorialNative.valid&&tutorialWeapon){
   auto frame=scene::world(r.weaponRoot);
   auto point=[&](tutorial_data::Vec p){return tutorial_adapter::position(r.weaponRoot,p);};
   if(tutorialWeapon->charger.present&&!tutorialWeapon->charger.values.empty()){
    auto node=scene::find(r.weaponRoot,tutorialWeapon->charger.node.c_str());
    if(node){auto axis=tutorialWeapon->charger.axis;
     auto entry=scene::world(node).p+scene::rotate(frame,{axis.x,axis.y,axis.z})*(tutorialWeapon->charger.values[0]*frame.scale);
     tutorial_visual::box(0,entry,2.f,frame);}
   }
   else if(tutorialWeapon->mag.present)tutorial_visual::box(0,point(tutorialWeapon->mag.face),std::clamp(tutorialWeapon->mag.spread*.65f,1.5f,3.5f),frame);
   else if(tutorialWeapon->hasRounds)tutorial_visual::box(0,tutorial_adapter::loadingPoint(tutorialNative,*tutorialWeapon),2.0f,frame);
   if(tutorialWeapon->handle.present)tutorial_visual::box(1,point(tutorialWeapon->handle.face),2.0f,frame);
   else if(tutorialMechanism==reload_tutorial::Mechanism::Cylinder||tutorialMechanism==reload_tutorial::Mechanism::Gate){
    std::vector<void*> parts;tutorial_adapter::namedParts(r.weaponRoot,parts);
    const char* token=tutorialMechanism==reload_tutorial::Mechanism::Cylinder?"cylinder":"loadinggate";
    for(auto node:parts){auto label=tutorial_data::key(scene::name(node));
     if(label.find(token)==std::string::npos||label.find(":0")==std::string::npos)continue;
     std::vector<scene::Box> mesh;scene::boxes(node,mesh);
     if(!mesh.empty()){auto& box=mesh.front();auto t=scene::world(box.node);auto center=t.p+scene::rotate(t,(box.lo+box.hi)*.5f)*t.scale;
      tutorial_visual::box(1,center,2.0f,t);}
     break;
    }
   }
   if(r.primary.readable&&r.primaryShown){auto pouch=scene::world(r.primaryNode);auto p=pouch.p;
    if(r.spareCenterValid)p=p+scene::rotate(pouch,{r.spareLocalCenter[0],r.spareLocalCenter[1],r.spareLocalCenter[2]})*pouch.scale;
    tutorial_visual::box(2,p,4.0f,pouch);
   }
  }
  auto head=scene::find(tutorialRig,"Bip01 Head");if(!head)return;
  const auto eye=scene::world(head).p;
  // A reading card stays in its world zone; manipulating the gun must not
  // pull it into the face or across the action. Only the part outlines follow.
  float units=(tutorialNative.valid&&std::isfinite(r.metresToUnits)&&r.metresToUnits>=1.f)?r.metresToUnits:69.99125f;
  // Cabin-local anchor uses the same completed native pose as the gun.
  // On foot the reading card retains its original stable world zone.
  using Carrier=void*(__cdecl*)(scene::Transform*);
  auto module=GetModuleHandleW(L"FilthyCasualVehicles.dll");
  auto query=module?reinterpret_cast<Carrier>(GetProcAddress(module,"FC_VehicleTutorialFrame")):nullptr;
  scene::Transform carrierFrame{};auto carrier=query?query(&carrierFrame):nullptr;
  if(carrier!=tutorialCarrier){tutorialAnchorValid=false;tutorialCarrier=carrier;}
  if(carrier&&tutorialAnchorValid){
   tutorialAnchor=carrierFrame.p+scene::rotate(carrierFrame,tutorialLocalAnchor)*carrierFrame.scale;
   tutorialAnchorEye=carrierFrame.p+scene::rotate(carrierFrame,tutorialLocalEye)*carrierFrame.scale;
  }
  if(!tutorialAnchorValid||scene::distance(eye,tutorialAnchorEye)>.8f*units){
   // Reuse the selector's established player-facing frame. A weapon may
   // still be at the hip when drawn, so its direction cannot place the card.
   auto body=scene::world(tutorialRig);
   tutorialAnchor=eye+scene::rotate(body,{-.10f*units,.72f*units,0});tutorialAnchor.z+=.15f*units;
   tutorialAnchorEye=eye;tutorialAnchorValid=true;
   if(carrier){
    tutorialLocalAnchor=scene::inverseRotate(carrierFrame,tutorialAnchor-carrierFrame.p)*(1/carrierFrame.scale);
    tutorialLocalEye=scene::inverseRotate(carrierFrame,tutorialAnchorEye-carrierFrame.p)*(1/carrierFrame.scale);
   }
  }
  tutorial_visual::card(reload_tutorial::card(tutorialStep,tutorialMechanism),tutorialAnchor,tutorialAnchorEye);
  scene::update(tutorial_visual::pin.node); // Recompute aggregate bounds after moving children.
 }
#ifdef FC_ARCHERY
#include "archery/runtime.inl"
#endif
 void publishTutorial(bool completed){
  kill_camera_head::publish(completed);
  wrist_light::publish(completed);
#ifdef FC_ARCHERY
  bowplay::publish(completed);
#endif
  if(completed&&bookActive){
   publishBook(true);
   if(bookVisible)++bookNativeFrames;
  }
  if(GetCurrentThreadId()!=tutorialThread)return;
  if(!completed){tutorial_visual::hide();if(wheelCarrier)hideCabinSelector();return;}
  publishSelector();
  if(tutorialStep==reload_tutorial::Step::Hidden||!tutorial_visual::pin.node)return;
  tutorialNative=tutorial_adapter::read();
  drawTutorial();++tutorialPublications;
 }
 void setTutorial(bool want){
  want=want&&feature(fc_features::Tutorial);
  if(want&&!tutorialDataLoaded){
   std::ifstream pack(gameDirectory+"Data\\NVSE\\Plugins\\TTWVR\\TTWVR.dat",std::ios::binary);
   tutorialDataLoaded=tutorial_data::readPack(pack,tutorialWeapons,tutorialError);
   log("TUTORIAL metadata %s: weapons=%u %s",tutorialDataLoaded?"loaded":"unavailable",unsigned(tutorialWeapons.size()),tutorialError.c_str());
  }
  const bool tutorialReady=(tutorialDataLoaded||build_adapter::inventory120!=nullptr)&&tutorialEditorQuery&&tutorialRoundsQuery&&tutorialCapacityQuery;
  if(want&&(!tutorialReady||!changeReloadMode(-1,false))){
   const char* error=tutorialReady?"Manual reload unavailable. Tutorial unchanged.":"Tutorial data unavailable.";
   if(usingWristSettings())wristSettingsStatus=error;else tell(error,true);
   return;
  }
  if(!want)clearTutorialVisual();
  tutorialEnabled=want;
  manualGuide={};tutorialStep=reload_tutorial::Step::Hidden;tutorialForm=0;tutorialWeapon=nullptr;tutorialEditor.clear();
  if(!usingWristSettings())tell(tutorialEnabled?"Tutorial ON / Manual reload":"Weapon tutorial OFF",true);
 }
 void tickTutorial(){
  tutorialNative={};
  if(tutorialEnabled){
   bool manual=false;
   if(build_adapter::readManualReload(manual)&&!manual)setTutorial(false);
  }
  bool visible=tutorialEnabled&&enabled&&!selectorOpen&&!heightMenu&&!weaponTransition&&!bookActive;
  if(!visible){tutorialStep=reload_tutorial::Step::Hidden;tutorial_visual::hide();return;}
  Element e;Form* weapon=nullptr;if(call(getEquipped,e)&&e.type==2)weapon=e.value.form;release(e);
  if(!number(weaponOut))weapon=nullptr;
  // Keep the road and table clear. A drawn weapon can still request
  // its tutorial, and the user's setting survives both transitions.
  if((!weapon&&mountedVehicle())||atPool()){
   tutorialStep=reload_tutorial::Step::Hidden;tutorialAnchorValid=false;tutorial_visual::hide();return;
  }
  if(tutorialForm!=(weapon?weapon->id:0)){
   manualGuide={};tutorialAnchorValid=false;tutorialStep=reload_tutorial::Step::Hidden;
   tutorialForm=weapon?weapon->id:0;tutorialEditor=weapon?tutorial_data::key(string(tutorialEditorQuery,weapon)):"";
   auto i=tutorialWeapons.find(tutorialEditor);tutorialWeapon=i==tutorialWeapons.end()?nullptr:&i->second;
   log("TUTORIAL weapon=%08X editor=%s mapped=%d",tutorialForm,tutorialEditor.c_str(),tutorialWeapon!=nullptr);
  }
  tutorialNative=tutorial_adapter::read();auto& r=tutorialNative.reload;
  reload_tutorial::State state;state.visible=visible;state.weapon=weapon!=nullptr;
  build_adapter::readManualReload(state.manual);
  state.chamberKnown=tutorialNative.chamberKnown;state.chambered=tutorialNative.chambered;
  state.rounds=weapon?int(number(tutorialRoundsQuery)):0;state.capacity=weapon?int(number(tutorialCapacityQuery,weapon)):0;
  state.installed=tutorialNative.valid?r.installedMode:-1;state.installedRounds=r.installedRounds;state.held=r.nativeMode;
  auto facts=tutorial_adapter::facts(weapon);state.weaponType=facts.type;state.reloadAnimation=facts.reload;
  tutorialMechanism=reload_tutorial::mechanism(tutorialWeapon,state);
  auto next=reload_tutorial::choose(tutorialWeapon,state);
  Input tutorialInput;{std::lock_guard<std::mutex> lock(inputMutex);tutorialInput=input;}
  if(build_adapter::inventory120){
   const int gun=build_adapter::drawnWeaponHand();
   const bool known=gun==0||gun==1;
   const bool button=known?tutorialInput.h[gun].primary:(tutorialInput.h[0].primary||tutorialInput.h[1].primary);
   const bool firing=known?tutorialInput.h[gun].trigger>.25f:
     tutorialInput.h[0].trigger>.25f||tutorialInput.h[1].trigger>.25f;
   const bool spare=known&&tutorialInput.h[1-gun].active&&tutorialInput.h[1-gun].grip>.55f;
   const bool modern=ttr_field::v131Selected();
   const bool tracked=known&&(!modern||(tutorialInput.headValid&&trackedHand(1-gun)));
   bool reached=!modern;
   if(modern&&tracked&&spare&&!manualGuide.gripping){
    auto world=physical_reload_adapter::gripPoint(1-gun);
    if(scene::distance(world,{})>.01f){
     auto p=physical_reload_adapter::trackingPoint(world);
     const auto d=p-tutorialInput.head;
     reached=reload_tutorial::supplyReach(d.x,-d.y,d.z);
    }
   }
   next=manualGuide.observe(next,state,tutorialMechanism,tutorialForm,GetTickCount64(),button,firing,spare,reached,tracked);
  }
  const bool cyclingControls=tutorialInput.h[0].trigger>.55f||tutorialInput.h[1].trigger>.55f||
   ((tutorialInput.h[0].primary||tutorialInput.h[1].primary)&&(tutorialInput.h[0].grip>.55f||tutorialInput.h[1].grip>.55f));
  next=reload_tutorial::settle(tutorialStep,next,cyclingControls);
  if(next!=tutorialStep)log("TUTORIAL step=%s rounds=%d installed=%d held=%d chamber=%d",reload_tutorial::name(next),state.rounds,state.installed,state.held,state.chambered);
  tutorialStep=next;
  tutorialThread=GetCurrentThreadId();tutorialRig=scene::root(playerForm());
  if(next!=reload_tutorial::Step::Hidden){
   ensureTutorialVisual();
   if(!tutorialPublished)tutorialPublished=native_pose_dispatch::subscribe(kill_camera_head::restore,publishTutorial);
   if(tutorialPublished){}
   else if(build_adapter::inventory120&&tutorial_visual::pin.node){drawTutorial();++tutorialPublications;}
   else tutorial_visual::hide();
  }else tutorial_visual::hide();
 }
 void tutorialDiagnostics(std::ostream& out){
  auto anchor=physical_reload_adapter::trackingPoint(tutorialAnchor);
  out<<",\"tutorialPublications\":"<<tutorialPublications<<",\"tutorialMounted\":"<<(tutorialCarrier?"true":"false");
  out<<",\"tutorialCardLocal\":["<<tutorialLocalAnchor.x<<","<<tutorialLocalAnchor.y<<","<<tutorialLocalAnchor.z<<"]";
  out<<",\"tutorialCardWorld\":["<<tutorialAnchor.x<<","<<tutorialAnchor.y<<","<<tutorialAnchor.z<<"]";
  out<<",\"tutorialCardAnchor\":["<<anchor.x<<","<<anchor.y<<","<<anchor.z<<"]";

  out<<",\"tutorial\":{\"enabled\":"<<(tutorialEnabled?"true":"false")<<",\"visualElements\":"<<tutorial_visual::shown<<",\"metadataCount\":"<<tutorialWeapons.size()
     <<",\"wellGuide\":"<<(manualGuide.empty?"true":"false")<<",\"guideRounds\":"<<manualGuide.last
     <<",\"socketVisible\":"<<(guideAtWell&&tutorial_visual::shown>12?"true":"false")
     <<",\"socketHandUnits\":"<<(guideAtWell?scene::distance(guideWell,guideHand):0.f)
     <<",\"socketWorld\":["<<guideWell.x<<","<<guideWell.y<<","<<guideWell.z<<"]"
     <<",\"weapon\":"<<tutorialForm<<",\"editor\":"<<std::quoted(tutorialEditor)<<",\"step\":\""<<reload_tutorial::name(tutorialStep)
     <<"\",\"card\":"<<std::quoted(reload_tutorial::card(tutorialStep,tutorialMechanism))<<",\"valid\":"<<(tutorialNative.valid?"true":"false")<<",\"chamberKnown\":"<<(tutorialNative.chamberKnown?"true":"false")
     <<",\"chambered\":"<<(tutorialNative.chambered?"true":"false")<<",\"parts\":[";
  if(tutorialNative.valid&&tutorialWeapon){
   const tutorial_data::Part* parts[]={&tutorialWeapon->mag,&tutorialWeapon->handle,&tutorialWeapon->loader};
   bool first=true;for(auto p:parts)if(p->present){
    if(!first)out<<",";first=false;auto node=scene::find(tutorialNative.reload.weaponRoot,p->node.c_str());
    auto partPosition=tutorial_adapter::position(tutorialNative.reload.weaponRoot,p->face);
    auto track=physical_reload_adapter::trackingPoint(partPosition);
    auto pullPoint=tutorial_adapter::position(tutorialNative.reload.weaponRoot,{p->face.x-p->axis.x*10.f,p->face.y-p->axis.y*10.f,p->face.z-p->axis.z*10.f});
    auto pullTrack=physical_reload_adapter::trackingPoint(pullPoint);
    auto nodeTrack=node?physical_reload_adapter::trackingPoint(scene::world(node).p):Vec{};
    out<<"{\"node\":"<<std::quoted(p->node)<<",\"found\":"<<(node?"true":"false")<<",\"tracking\":["<<track.x<<","<<track.y<<","<<track.z<<"],\"pullTracking\":["<<pullTrack.x<<","<<pullTrack.y<<","<<pullTrack.z<<"],\"nodeTracking\":["<<nodeTrack.x<<","<<nodeTrack.y<<","<<nodeTrack.z<<"]}";
   }
  }
  if(tutorialNative.valid&&tutorialWeapon&&tutorialWeapon->hasRounds){
   auto track=physical_reload_adapter::trackingPoint(tutorial_adapter::loadingPoint(tutorialNative,*tutorialWeapon));
   if(tutorialWeapon->mag.present||tutorialWeapon->handle.present||tutorialWeapon->loader.present)out<<",";
   out<<"{\"node\":\"loading-port\",\"found\":true,\"tracking\":["<<track.x<<","<<track.y<<","<<track.z<<"]}";
  }
  Element equipped;Form* weapon=nullptr;if(call(getEquipped,equipped)&&equipped.type==2)weapon=equipped.value.form;release(equipped);
  auto facts=tutorial_adapter::facts(weapon);
  out<<"],\"weaponType\":"<<facts.type<<",\"reloadAnimation\":"<<facts.reload<<",\"namedParts\":[";
  std::vector<void*> named;if(tutorialNative.valid)tutorial_adapter::namedParts(tutorialNative.reload.weaponRoot,named);
  for(size_t i=0;i<named.size();i++){
   if(i)out<<",";auto node=named[i];auto p=physical_reload_adapter::trackingPoint(scene::world(node).p);
   out<<"{\"node\":"<<std::quoted(scene::name(node))<<",\"tracking\":["<<p.x<<","<<p.y<<","<<p.z<<"],\"basis\":[";
   auto t=scene::world(node);
   for(int c=0;c<3;c++){if(c)out<<",";Vec axis{};if(c==0)axis.x=70;else if(c==1)axis.y=70;else axis.z=70;
    auto end=physical_reload_adapter::trackingPoint(t.p+scene::rotate(t,axis));auto v=tutorial_visual::unit(end-p);
    out<<"["<<v.x<<","<<v.y<<","<<v.z<<"]";}
   out<<"]}";
  }
  out<<"],\"pointer\":[";
  auto rig=scene::root(playerForm());const char* names[]={"Bip01 L Finger1","Bip01 L Finger12"};
  for(int i=0;i<2;i++){
   if(i)out<<",";auto node=scene::find(rig,names[i]);auto p=node?physical_reload_adapter::trackingPoint(scene::world(node).p):Vec{};
   out<<"["<<p.x<<","<<p.y<<","<<p.z<<"]";
  }
  out<<"]}";
 }
 void updateSeatContext(){
  using Context=int(__cdecl*)();auto mod=GetModuleHandleW(L"FilthyCasualVehicles.dll");auto fn=mod?reinterpret_cast<Context>(GetProcAddress(mod,"FC_SeatContext")):nullptr;
  int next=fn?fn():0;if(next<0||next>4)next=0;
  if(next!=seatContext){
   seatContext=next;heightOffset=seatOffsets[next].load();mouthGate.reset();
   if(heightMenu&&settingsPage==fc_settings::Height){settingsNav={};settingsHover=-1;heightText();}
  }
 }
 void clearBeam(){
  wrist_light::restore();wrist_light::beamPin.restore();wrist_light::clearSocket();
  wrist_light::lamp=nullptr;wrist_light::gloveBand=nullptr;wrist_light::mount=nullptr;wrist_light::plug=nullptr;for(auto& n:wrist_light::cable)n=nullptr;
  // Return the pinned visual before removing our mount. A surviving mount
  // otherwise makes InsertNode fail on reload and prevents the beam rebind.
  if(beamAttached)number(detach,"FCWristBeamMount|FilthyCasual\\wrist-beam.nif");
  if(beamInserted)number(removeNode,"FCWristBeamMount");
  beamInserted=beamAttached=false;beamRetry=0;
  scene::release(beamRig);beamRig=nullptr;
 }
 void bindWristHousing(void* root,ULONGLONG now,bool keepParent=false){
  if(!root||wrist_light::beamPin.node||now<beamRetry)return;
  beamRetry=now+3000;
  if(!beamRig){beamRig=root;scene::retain(beamRig);}
  if(!beamInserted)beamInserted=scene::find(root,"FCWristBeamMount")||number(insert,"FCWristBeamMount")!=0;
  if(beamInserted&&!beamAttached)beamAttached=scene::find(root,"FCWristBeam")||number(attach,"FCWristBeamMount|FilthyCasual\\wrist-beam.nif")!=0;
  if(beamAttached){
   const bool bound=wrist_light::bindBeam(scene::find(root,"FCWristBeam"),keepParent);
   log("WRIST LIGHT beam insert=%d attach=%d bind=%d keepParent=%d",beamInserted,beamAttached,bound,keepParent?1:0);
   if(!bound)beamAttached=false;
  }
 }
 void tickSprint(const Input& current,bool usable,ULONGLONG now){
  float dt=sprintAt&&now>=sprintAt?float(now-sprintAt)*.001f:0;sprintAt=now;
  bool allowed=feature(fc_features::Sprint)&&usable&&seatContext==0&&!selectorOpen&&!heightMenu&&!weaponTransition&&!controlsEditor&&pendingControl.load()<0;
  allowed=allowed&&sprint_adapter::installed&&sprintAP&&sprintDrain&&sprintAllowed&&number(sprintAllowed)!=0;
  float ap=allowed?float(number(sprintAP)):0;
  bool wasSprinting=sprintState.active;
  float cost=sprintState.update(sprintConfig,allowed,current.h[0].x,current.h[0].y,ap,dt);
  if(cost>0&&!number(sprintDrain,bits(cost)))sprintState.reset();
  sprint_adapter::factor=sprintState.active?sprintConfig.multiplier:1.f;
  if(sprintState.active&&!wasSprinting&&sprintNoticeEnabled){sprintNoticeUntil=now+2200;++sprintNoticeCount;log("SPRINT start cue");}
  if(!sprintState.active)sprintNoticeUntil=0;
 }
 uint32_t availableFeatures(){
  uint32_t available=fc_features::coreMask;
  if(!bookForm)available&=~fc_features::bit(fc_features::Book);
  if(auto module=GetModuleHandleW(L"FilthyCasualVehicles.dll"))if(GetProcAddress(module,"FC_FeatureGateVersion")){
   static auto cars=compile("driving requirement","IsModLoaded \"UmDrivingVIIIb.esp\"",true);
   if(number(cars))available|=fc_features::bit(fc_features::Driving);
  }
  if(auto module=GetModuleHandleW(L"FilthyCasualPool.dll"))if(GetProcAddress(module,"FC_FeatureGateVersion"))available|=fc_features::bit(fc_features::Pool);
  if(auto module=GetModuleHandleW(L"FilthyCasualSettlements.dll"))if(GetProcAddress(module,"FC_SettlementDesk")){
   static auto master=compile("Workshop requirement","IsModLoaded \"Wasteland Forts.esm\"",true);
   if(number(master))available|=fc_features::bit(fc_features::Workshop);
  }
  if(auto module=GetModuleHandleW(L"FilthyCasualEnclave.dll"))if(GetProcAddress(module,"FC_EnclaveMode")){
   static auto master=compile("Command requirement","IsModLoaded \"EnclaveCommanderNV.esm\"",true);
   if(number(master))available|=fc_features::bit(fc_features::Command);
  }
  return available;
 }
 void openFeatures(){
  if(usingWristSettings())return;
  if(selectorOpen)close();settingsHover=-1;pendingControl=-1;featureHover=-1;featureEvent=-1;
  const auto available=availableFeatures();
  std::lock_guard<std::mutex> lock(featureMutex);featureSelection.begin(featureMask,available);
  featureView={};featureView.visible=1;featureView.epoch=++uiEpoch;featureView.pending=featureSelection.pending;featureView.available=available;
  strcpy_s(featureView.status,"Stick: page / select | A / trigger: toggle | B: cancel");
  featureMenu=true;heightMenu=true;featureInputAt=GetTickCount64()+300;
 }
 void applyFeatures(uint32_t mask){
  // Legacy feature INIs do not own flight or riding. Preserve the explicit
  // installer choices when an unrelated preference is applied.
  mask=(mask&fc_features::allowedMask)|(addonSessionMask&~fc_features::allowedMask);
  uint32_t old=featureMask.exchange(mask);
  if((old^mask)&fc_features::vehicleMask){
   const auto vehicles=GetModuleHandleW(L"FilthyCasualVehicles.dll");
   using Notify=void(__cdecl*)(bool,bool,bool);
   const auto notify=vehicles?reinterpret_cast<Notify>(GetProcAddress(vehicles,"FC_VehicleFeaturesChanged")):nullptr;
   if(notify)notify(feature(fc_features::Driving),feature(fc_features::Flight),feature(fc_features::Riding));
  }
  if((old^mask)&fc_features::bit(fc_features::Bottles)){
   number(emptyEventFlag,"FC.Empty.Enabled",feature(fc_features::Bottles)?1:0);
   // Clear once at the transition, not by polling every disabled frame.
   for(auto& e:emptyEvents)number(e.read);
  }
  presentation_adapter::enabled=feature(fc_features::Presentation);floating_hud_adapter::enabled=feature(fc_features::Presentation);
  if(!feature(fc_features::Presentation))presentation_adapter::setSpeaker(0,{});
  if(!feature(fc_features::Tutorial)){tutorialEnabled=false;clearTutorialVisual();}
  if(!feature(fc_features::Light)){wrist_light::gameplay=false;clearBeam();}
  if(!feature(fc_features::Magazines))native_worldmag_recovery::reset();
  if(!feature(fc_features::Glass))clearBottleImpacts();
  if(!feature(fc_features::Sprint)){sprintState.suspend();sprint_adapter::factor=1.f;}
  if(!feature(fc_features::Weapons)){weaponHand=-1;selectedWeaponID=0;}
  if(!feature(fc_features::Consumables)){aidGripLatch=false;stickyAidButtons=false;}
  mouthGate.reset();
  if(!reloadModeExplicit&&((old^mask)&fc_features::bit(fc_features::Reload))){
   reloadPreferenceApplied=false;
   if(feature(fc_features::Reload))applyReloadPreference();
   else if(nativeReloadCaptured)build_adapter::setManualReload(nativeReloadManual);
  }
  log("FEATURES applied core=%08X addons-next-launch=%08X",mask&fc_features::coreMask,mask&fc_features::addonMask);
 }
 void featureTick(const Input& current,ULONGLONG now){
  pendingControl=-1;mouthGate.reset();if(now<featureInputAt)return;
  auto& r=current.h[1];auto& l=current.h[0];auto& pr=previous.h[1];auto& pl=previous.h[0];
  int event=featureEvent.exchange(-1);bool cancel=r.secondary&&!pr.secondary;
  std::lock_guard<std::mutex> lock(featureMutex);
  if(event>=0&&event<=fc_features::Count+4)featureSelection.selected=event;
  int hover=featureHover.load();bool press=(r.primary&&!pr.primary)||(l.primary&&!pl.primary);
  bool trigger=(r.trigger>.65f&&pr.trigger<=.65f)||(l.trigger>.65f&&pl.trigger<=.65f);
  if(trigger&&hover>=0){featureSelection.selected=hover;press=true;}
  float axis=std::abs(r.y)>.65f?r.y:l.y;
  if(std::abs(axis)>.65f){featureSelection.selected=(featureSelection.selected+(axis>0?-1:1)+fc_features::Count+3)%(fc_features::Count+3);featureInputAt=now+220;}
  float pageAxis=std::abs(r.x)>.65f?r.x:l.x;
  if(std::abs(pageAxis)>.65f){int nextPage=(int(featureView.page)+(pageAxis>0?1:2))%3;featureSelection.selected=nextPage*8;featureInputAt=now+300;}
  if(press||event>=0){
   int row=featureSelection.selected;
   if(row<fc_features::Count){if(!featureSelection.toggle(row))strcpy_s(featureView.status,fc_features::definitions[row].locked?"Unavailable in this release.":"Required module is unavailable. Check installation.");}
   else if(row==fc_features::Count)featureSelection.clear();
   else if(row==fc_features::Count+1){
    if(fc_features::write(featurePath,featureSelection.pending)){
     bool restart=fc_features::restartNeeded(featureSelection.pending,addonSessionMask);
     applyFeatures(featureSelection.pending);featureMenu=false;heightMenu=false;featureView.visible=0;
     tell(restart?"Features saved. Restart the game to apply addon changes.":"Features saved",true);return;
    }else strcpy_s(featureView.status,"Could not save settings. Selections have not been applied.");
   }else if(row==fc_features::Count+3||row==fc_features::Count+4){
    int nextPage=(int(featureView.page)+(row==fc_features::Count+4?1:2))%3;
    featureSelection.selected=nextPage*8;
   }else cancel=true;
  }
  if(cancel){featureMenu=false;heightMenu=false;featureView.visible=0;tell("Feature changes cancelled",true);return;}
  featureView.pending=featureSelection.pending;featureView.selected=featureSelection.selected;
  if(featureSelection.selected<fc_features::Count)featureView.page=featureSelection.selected/8;
  featureView.restart=fc_features::restartNeeded(featureSelection.pending,addonSessionMask);
 }
 void tickInventory(const Input& current,Form* player,void* root,bool usable,ULONGLONG now){
  const bool suspend=featureMenu||controlsEditor.load()||heightMenu||bookActive;
  if(aidDropPending&&(!usable||suspend||(ttr_field::v131Selected()&&!trackedHand(1))||
     !pendingDrop.resolve(player))){
   // Cancel the synthetic squeeze immediately. During a pause retain only
   // identity, never an instruction to grab on a later frame.
   suspendedDrop=pendingDrop;
   forgetHeldAid();
   pickupGuard={};pendingWeapon={};pendingStage=0;pendingAid=false;weaponTransition=false;
   pendingControl=-1;
  }
  if(suspendedDrop.id&&usable&&!suspend){
   const auto drop=suspendedDrop;
   suspendedDrop={}; // Activate may re-enter. Return at most once.
   if(loaded&&root&&player==drop.owner){
    returnAidDrop(drop,player);
    tell("Pickup interrupted. Check inventory.",true);
   }
   previous=current;return;
  }
  robot_repair::tick(root,now,usable&&!featureMenu&&!controlsEditor.load()&&!heightMenu&&
                     !bookActive&&!weaponTransition&&!selectorOpen,current);
  if(featureMenu){if(!usable){featureMenu=false;heightMenu=false;std::lock_guard<std::mutex> lock(featureMutex);featureView.visible=0;}else featureTick(current,now);previous=current;return;}
  if(controlsEditor.load()){mouthGate.reset();pendingControl=-1;previous=current;return;}
  int wristAction=-1;
  int action=pendingControl.exchange(-1);
  if(action>=0&&deviceInputOwned())action=-1;
  if(selectorOpen||heightMenu||weaponTransition||action>=0)mouthGate.reset();
  if(usable&&!selectorOpen&&!heightMenu&&!weaponTransition)wristAction=action;
  if(!usable){mouthGate.reset();stickyAidButtons=false;redrawAfter=now+250;if(selectorOpen)close();pickupGuard={};pendingStage=0;pendingAid=false;heightMenu=false;weaponTransition=false;pendingWeapon={};previous=current;return;}
  if(wristAction>=0){
   log("HOLD CONTROL action=%d",action);
   if(wristAction==wrist_controls::Weapons)open(1);
   else if(wristAction==wrist_controls::Consumables)open(0);
   else if(wristAction==wrist_controls::Reload)toggleReload();
   else if(wristAction==hold_controls::Tutorial)setTutorial(!tutorialEnabled);
   else if(wristAction==wrist_controls::Settings){openSettings();}
   previous=current;return;
  }
  bool manualNow=false;
#ifdef FC_ARCHERY
  if(bowplay::inHands&&!weaponTransition&&!selectorOpen&&!heightMenu){mouthGate.reset();previous=current;return;}
#endif
  if(bookActive){mouthGate.reset();previous=current;return;}
  if(build_adapter::readManualReload(manualNow)){
   bool wantPouch=feature(fc_features::Pouch)&&seatedAmmoPouch&&manualNow;
   if(build_adapter::setSeatedPouch(wantPouch,pouchForward,pouchSide,pouchBelow,.8f)&&pouchApplied!=wantPouch){pouchApplied=wantPouch;log("SEATED POUCH: %s",pouchApplied?"native torso anchor applied":"native position restored");}
  }
  if(weaponTransition){
   if(pendingAid&&pendingStage==1&&waitForHolster(current,now)){previous=current;return;}
   if(now>=pendingAt){
    if(pendingAid){
     if(pendingStage==1){
      if(pendingWeapon.powerCell){
       weaponTransition=false;pendingWeapon={};pendingAid=false;
       if(!robot_repair::hold(root,1,false))tell("Charger unavailable. Check power supply.",true);
      }
      else if(!holdAid(pendingWeapon)){weaponTransition=false;tell("Could not hold "+pendingWeapon.name+". Check your hands.",true);}
      else if(pendingWeapon.id==0x15169){weaponTransition=false;tell("Stimpak ready in right hand");}
       // Place the object on the first native pickup frame, before gravity
       // can move it out of the hand.
      else {pendingStage=3;pendingAt=now+(build_adapter::inventory120?1:150);aidDeadline=now+2000;}
     }else{
       const bool preservePose=held_pose_adapter::pending;
      Vec head;
      int result=0;
      // Some items never settle. Take those as they lie rather than drop them.
      const bool placed=preservePose?placeEmptyForPickup(selectedRef):
       !build_adapter::inventory120||placeDrinkForPickup(selectedRef)||now+1200>=aidDeadline;
      if(placed&&pos("Bip01 Head",1,head))
       result=build_adapter::grabSelected(playerForm(),&head.x,selectedRef);
      if(build_adapter::grabbedItem()==selectedRef&&build_adapter::grabbedHand()==1){
       if(preservePose&&build_adapter::inventory120){
        Vec change{};
        const bool ok=held_pose_adapter::align120(selectedRef,change);
        log("EMPTY BOTTLE adjusted=%d ref=%08X delta=%.3f %.3f %.3f",ok,selectedRef->id,change.x,change.y,change.z);
       }
       aidDropPending=false;pendingDrop={};held_pose_adapter::pending=false;
       if(current.h[1].grip>.65f)aidGripLatch=false;
       stickyAidButtons=aidGripLatch.load();weaponTransition=false;
       log("NATIVE AID handoff %08X result=%d",heldAid.id,result);
       pickupTrace("grab");
       if(ttr_field::v131Selected()&&heldFood&&aidGripLatch)aidConfirmAt=now+200;
       else tell(heldAid.name+" in right hand");
      }
      else if(now>=aidDeadline){clearAid();weaponTransition=false;tell("Could not hold item. Check your inventory.",true);}
      else if(preservePose){pendingAt=now+1;}
      else {pendingAt=now+(build_adapter::inventory120?1:100);auto palm=scene::palm(root,1);number(moveRef,selectedRef,bits(palm.x),bits(palm.y),bits(palm.z));}
     }
    }else updateWheelWeapon(now);
   }previous=current;return;
  }
  // A deliberate fresh squeeze takes over from the selector's convenience
  // hold. Native release/holster behavior must not be undone by menu resume.
  if(!selectorOpen&&!heightMenu&&weaponHand==1&&current.h[1].grip>.65f&&previous.h[1].grip<=.65f){
   weaponHand=-1;selectedWeaponID=0;log("Weapon grip: native control resumed");
  }
  // Remember only selection intent, never an inventory copy or save record.
  // TTWVR may holster on dialogue/menu teardown after our forced grip stops.
  // Resume its native draw only for the same equipped weapon in live gameplay.
  if(selectedWeaponID&&weaponHand==1&&now>=redrawAfter&&dialogueTarget&&combatDisabled&&playerDead){
   Element equipped;u32 id=0;if(call(getEquipped,equipped)&&equipped.type==2&&equipped.value.form)id=equipped.value.form->id;release(equipped);
   if(id!=selectedWeaponID||((id==0x4346||build_adapter::inventory120)&&!number(weaponOut))){
    // Once TTR puts the cue away, the selector must forget its convenience hold.
    selectedWeaponID=0;weaponHand=-1;
   }
   else if(!selectorOpen&&!heightMenu&&!number(weaponOut)){
    Element target;bool talking=call(dialogueTarget,target)&&target.type==2&&target.value.form;release(target);
    if(!talking&&!number(combatDisabled)&&!number(playerDead)){
     log("RESUME selected weapon %08X: %s",id,build_adapter::requestHandDraw(1));number(draw);redrawAfter=now+1000;
    }
   }
  }
  const auto& l=current.h[0];const auto& r=current.h[1];const auto& oldL=previous.h[0];const auto& oldR=previous.h[1];
  bool b=r.secondary&&!oldR.secondary,a=r.primary&&!oldR.primary,x=l.primary&&!oldL.primary;
  if(heightMenu){settingsTick(current,now);previous=current;return;}
  if(b&&selectorOpen){close();tell("Selector closed");previous=current;return;}
  if(selectorOpen){
   if(!openHand&&ttr_field::v131Selected()&&!trackedHand(1)){
    close();tell("Right hand tracking lost. Aid wheel closed.",true);previous=current;return;
   }
   if(wheelXRValid&&current.headValid&&scene::distance(current.head,wheelXRHead)>1.2f){close();tell("Selector dismissed");previous=current;return;}
   if(!wheelCarrier&&l.x*l.x+l.y*l.y>.16f){close();tell("Selector dismissed");previous=current;return;}
   if(wheelCarrierLost||(wheelCarrier?!mountedVehicle():(scene::cell(player)!=wheelCell||scene::distance(scene::world(root).p,wheelRoot)>settings.walkAway))){close();tell("Selector dismissed");previous=current;return;}
   Vec head;if(!pos("Bip01 Head",1,head)||scene::distance(head,wheelHead)>settings.walkAway){close();tell("Selector dismissed");previous=current;return;}
   if(a||x){int pages=std::max(1,int((items.size()+slots-1)/slots));page=(page+(a?1:pages-1))%pages;if(!buildPage())close();previous=current;return;}
   int pick=-1,hand=-1;float nearest=settings.reach;
   for(int h=0;h<2;h++){
    if(ttr_field::v131Selected()&&!trackedHand(h))continue;
    Vec hp;if(!pos(h?"Bip01 R Hand":"Bip01 L Hand",1,hp))continue;
    Vec points[3]{hp,scene::palm(root,h),hp};if(auto tip=scene::find(root,h?"Bip01 R Finger12":"Bip01 L Finger12"))points[2]=scene::world(tip).p;
    for(int i=0;i<previewCount;i++){auto& preview=previews[i];auto node=preview.pin.node;if(!node)continue;float distance=1e20f;for(auto point:points)distance=std::min(distance,preview.mesh.empty()?scene::distance(point,scene::world(node).p):scene::touchDistance(preview.mesh,point));
     if(distance>settings.reach+.7f)touchMustLeave[h][i]=false;
     if(!touchMustLeave[h][i]&&distance<nearest){nearest=distance;pick=i;hand=h;}}}
   if(pick!=selected){selected=pick;if(pick==capSlot)tell("Empty hand");else if(pick>=0){auto& item=items[page*slots+pick];tell(item.name+" x"+std::to_string(item.count));}else tell("Touch an item");}
   if(pick!=touchSlot||hand!=touchHand){touchSlot=pick;touchHand=hand;touchSince=now;}
   // Short contact debounce rejects a one-frame sweep. No grip press required.
   if(pick>=0&&now-openedAt>180&&now-touchSince>=70){if(pick==capSlot)selectNone();else selectItem(page*slots+pick);}
  }else if(aidHand>=0){
   bool held=heldAid.id==0x15169?build_adapter::stimHand()==1:build_adapter::grabbedItem()==selectedRef;
   if(!held){
    if(aidConfirmAt){pickupTrace("early loss");tell("Pickup lost. Move clear of the holster and try again.",true);}
    forgetHeldAid();
   }else if(aidGripLatch&&r.grip>.65f){aidConfirmAt=0;aidGripLatch=false;stickyAidButtons=false;mouthGate.reset();log("Aid grip: native control resumed");}
   else if(aidGripLatch&&heldAid.id!=0x15169){
    if(aidConfirmAt&&now>=aidConfirmAt){
     aidConfirmAt=0;pickupTrace("held");tell(heldAid.name+" in right hand");
    }
    stickyAidButtons=true;
    if(a||x){if(build_adapter::stowSelectedGrab(player,selectedRef)){forgetHeldAid();tell("Item returned to inventory");}else mouthGate.reset();}
    else if(feature(fc_features::Mouth)) {
     auto head=scene::find(root,"Bip01 Head");auto itemRoot=scene::root(selectedRef);
     mouthDistance=-1;
     Vec mouth{};
     if(heldFood&&head&&itemRoot&&current.mouthTime&&now-current.mouthTime<250&&physical_reload_adapter::worldTrackingPoint(current.mouth,scene::world(head).p,mouth)){
      foodMouthPoint=mouth;
      if(core_perf::enabled)++core_perf::mouthMeshes;
      std::vector<scene::Box> mesh;scene::boxes(itemRoot,mesh);
      mouthDistance=mesh.empty()?scene::distance(scene::world(itemRoot).p,mouth):scene::touchDistance(mesh,mouth);
     }
     if(mouthGate.update(feature(fc_features::Mouth)&&heldFood&&mouthDistance>=0,mouthDistance,now))eatStickyFood();
    }
   }
  }
  previous=current;
 }

 memory_notice::Notice memoryNotice;
 void tick(){
  updateSeatContext();
  native_worldmag_recovery::tick(feature(fc_features::Magazines)&&ready&&loaded&&gestureGameplayAllowed&&!selectorOpen&&!heightMenu&&!weaponTransition&&!controlsEditor);
  if(!ready||!loaded){kill_camera_head::enabled=false;kill_camera_head::requested=false;kill_camera_head::external=false;lamp_shadow_renderer::gameplay=false;++lamp_shadow_renderer::generation;sprintState.suspend();sprint_adapter::factor=1.f;sprintAt=0;sprintNoticeUntil=0;enabled=false;gestureGameplayAllowed=false;return;}auto now=GetTickCount64();if(now-lastLoop<10)return;lastLoop=now;
  if(feature(fc_features::Presentation)&&presentation_adapter::base){
   if(core_perf::enabled)++core_perf::speakerQueries;
   unsigned id=0;Vec namePoint{};
   if(reinterpret_cast<int(__cdecl*)()>(presentation_adapter::base+0xDFE4)()==0x3F1){
    Element e;if(call(dialoguePartner,e)&&e.type==2&&e.value.form){
     auto actorRoot=scene::root(e.value.form);auto head=scene::find(actorRoot,"Bip01 Head");
     if(head){namePoint=scene::world(head).p;auto nativeSettings=reinterpret_cast<unsigned char*(__cdecl*)()>(presentation_adapter::base+0xB235)();
      // Head joint is inside the skull: allow crown height plus a visible air gap.
      namePoint.z+=.32f*(*reinterpret_cast<float*>(nativeSettings+0x28));id=e.value.form->id;}
    }release(e);
   }
   presentation_adapter::setSpeaker(id,namePoint);
  }
  Input current;{std::lock_guard<std::mutex> lock(inputMutex);current=input;}
  applyReloadPreference();
  auto player=playerForm();auto root=scene::root(player);
  if(player&&!sandboxSynced){
   sandboxSynced=true;
   if(seedButtercup)number(seedButtercup);
   if(sandboxOverride&&sandboxFreeBuild)number(sandboxFreeBuild,bits(1.f));
  }bool usable=root&&number(getMenu)==0&&now-current.time<500&&current.h[0].active&&current.h[1].active;
  if(usable&&memoryNotice.due(now,memory_notice::freeMegabytes)){
   log("MEMORY low: %u MB left",memory_notice::freeMegabytes());
   tell("Memory is nearly full. Save now, then close other games and apps.",true);
  }
  if(beamRig&&beamRig!=root)clearBeam();
  const bool dead=number(playerDead)!=0;
  kill_camera_head::enabled=false;
  kill_camera_head::dead=dead;
  kill_camera_head::requested=kill_camera_head::enabled.load()&&root&&(dead||number(killCameraQuery)!=0);
  // The adapter additionally refuses cameras inside the head. Gameplay
  // first-person visibility stays unchanged even with this setting enabled.
  Element cameraMode;const bool validCameraMode=call(firstPersonQuery,cameraMode);
  kill_camera_head::external=replayHeadEnabled&&root&&!dead&&((validCameraMode&&cameraMode.type==1&&cameraMode.value.number==0)||replayHeadProbe);release(cameraMode);
  lamp_shadow_renderer::gameplay=usable&&!dead;
  wrist_light::player=player;wrist_light::gameplay=feature(fc_features::Light)&&usable&&number(playerDead)==0&&!selectorOpen&&!controlsEditor;
  if(wrist_light::gameplay){
   if(lightRestorePending&&wrist_light::config.enabled){
    if(!lightRestoreAt)lightRestoreAt=now+500;
    if(wrist_light::nativeLight())lightRestorePending=false;
    else if(now>=lightRestoreAt){number(lightOn);lightRestorePending=false;log("WRIST LIGHT restored after reload");}
   }
   if(!lightRestorePending)lightWasOn=wrist_light::nativeLight()!=nullptr;
  }
  if(feature(fc_features::Light)&&usable&&wrist_light::config.enabled)bindWristHousing(root,now);
  tickSprint(current,usable,now);
  tickBottleImpacts(usable);
  if(fieldHolsters)holster_layer_120::tick(scripts,player,root,usable,now);
  if(feature(fc_features::Tutorial))tickTutorial();
  if(feature(fc_features::Book)){tickBook(current,previous,usable,now);if(bookActive)publishBook(true);}
  enabled=usable;
  tickBook(current,previous,usable,now);
  finger_adapter::bookContact=bookActive.load()?bookState.hand:-1;
  auto grabbedBook=static_cast<Form*>(build_adapter::grabbedItem());
  bool isPhysicalBook=usable&&feature(fc_features::Book)&&bookForm&&grabbedBook&&isBookRef(grabbedBook);
  finger_adapter::physicalBookHand=isPhysicalBook?build_adapter::grabbedHand():-1;
  gestureGameplayAllowed=usable&&!weaponTransition;
  comfortGameplayAt=usable&&seatContext==0&&!selectorOpen&&!heightMenu&&!featureMenu&&!weaponTransition&&!controlsEditor?now:0;
  native_worldmag_recovery::tick(feature(fc_features::Magazines)&&usable&&!selectorOpen&&!heightMenu&&!weaponTransition&&!controlsEditor);
  static ULONGLONG nextGestureLog=0;static unsigned gestureLogs=0;
  if(now>=nextGestureLog&&gestureLogs<90){nextGestureLog=now+2000;++gestureLogs;
   std::lock_guard<std::mutex> lock(inputMutex);
   log("GESTURE gameplay=%d usable=%d controls=%d L(active=%d thumb=%d index=%d grip=%.2f trigger=%.2f applied=%lu) R(active=%d thumb=%d index=%d grip=%.2f trigger=%.2f applied=%lu)",int(gestureGameplayAllowed.load()),usable,int(controlsActive.load()),gestures[0].active,gestures[0].thumb,gestures[0].index,input.h[0].grip,input.h[0].trigger,finger_adapter::applied[0].load(),gestures[1].active,gestures[1].thumb,gestures[1].index,input.h[1].grip,input.h[1].trigger,finger_adapter::applied[1].load());
  }
  tickInventory(current,player,root,usable,now);
 }

 bool querySkeletal(int h,float* curls){if(h<0||h>1||!gestureGameplayAllowed)return false;std::lock_guard<std::mutex> lock(comfortMutex);if(!comfortConfig.fingers||!skeletalAt[h]||GetTickCount64()-skeletalAt[h]>150)return false;memcpy(curls,skeletalCurls[h],sizeof skeletalCurls[h]);return true;}
 bool queryGesture(int hand,float& thumb,float& index,float& lift,float& freeGrip){
  if(hand==robot_repair::side.load()&&gestureGameplayAllowed){
   thumb=.67f;index=.56f;lift=.0f;freeGrip=.75f;return true;
  }
  if(((!feature(fc_features::Fingers)||!fingerGestures)&&!bookActive)||!gestureGameplayAllowed.load())return false;
  std::lock_guard<std::mutex> lock(inputMutex);auto now=GetTickCount64();auto& g=gestures[hand];
  if(!g.active||now-g.time>250){g.blendTime=0;return false;}
  float trigger=std::clamp(now-physicalAt[hand]<250?physicalTrigger[hand]:input.h[hand].trigger,0.f,1.f);
  float grip=std::clamp(now-physicalAt[hand]<250?physicalGrip[hand]:input.h[hand].grip,0.f,1.f);
  auto vehicleModule=GetModuleHandleW(L"FilthyCasualVehicles.dll");
  // All free fingers need the undamped physical squeeze near a weapon, too.
  // finger_adapter's per-hand ownership checks exclude actual grips/contacts.
  freeGrip=grip;
  // Thumb contact closes from relaxed to the full authored fist as grip rises.
  // A lifted thumb stays extended, independently of the finger grip.
  float targetThumb=g.thumb?(.20f+.80f*grip):.12f;
  float targetIndex=g.index?std::max(grip,.20f+.80f*trigger):trigger;
  float targetLift=g.thumb?0.f:grip;
  auto contact=vehicleModule?reinterpret_cast<bool(__cdecl*)(int)>(GetProcAddress(vehicleModule,"FC_VehicleHandContact")):nullptr;
  if(contact&&contact(hand)){targetThumb=.62f;targetIndex=.65f+.25f*trigger;targetLift=0;freeGrip=.72f;}
  auto field=GetModuleHandleW(L"FilthyCasualEnclave.dll");auto fieldContact=field?reinterpret_cast<bool(__cdecl*)(int)>(GetProcAddress(field,"FC_FieldHandContact")):nullptr;
  if(fieldContact&&fieldContact(hand)){targetThumb=.72f;targetIndex=hand?.55f+.25f*trigger:.72f;targetLift=0;freeGrip=.82f;}


  float dt=g.blendTime?std::min(float(now-g.blendTime)*.001f,.1f):.016f;g.blendTime=now;
  float blend=1.f-std::exp(-dt/0.09f);
  g.thumbCurl+=(targetThumb-g.thumbCurl)*blend;g.indexCurl+=(targetIndex-g.indexCurl)*blend;
  g.lift+=(targetLift-g.lift)*blend;
  thumb=g.thumbCurl;index=g.indexCurl;lift=g.lift;return true;
 }
 void testMailbox(){
  // Only enabled by the private simulator launcher, on the game's own thread.
  static char dir[MAX_PATH]{};static bool checked=false;static ULONGLONG last=0;
  if(!checked){GetEnvironmentVariableA("SEATED_TEST_DIR",dir,MAX_PATH);checked=true;}
  if(!dir[0]||!GetModuleHandleW(L"bvr_xrsim32.dll")||GetTickCount64()-last<200)return;
  last=GetTickCount64();std::string path=std::string(dir)+"\\game-command.txt";
  std::ifstream file(path);if(!file)return;std::vector<std::string> lines;std::string line;
  while(std::getline(file,line))if(!line.empty())lines.push_back(line);file.close();
  if(!DeleteFileA(path.c_str()))return;
  for(const auto& cmd:lines){
   if(cmd=="sc_field_state"){
    std::ofstream out(std::string(dir)+"\\field-play.txt");
    out<<openHand<<" "<<previewCount<<" "<<enabled<<" "<<finger_adapter::applied[0]<<" "<<finger_adapter::applied[1]<<" "<<selectedWeaponID<<" "<<heldAid.id<<" "<<weaponTransition<<" "<<controlsEditor<<" "<<featureMask<<" "<<build_adapter::drawnWeaponHand()<<" "<<(selectedRef&&selectedRef==build_adapter::grabbedItem())<<" "<<build_adapter::grabbedHand()<<" "<<number(weaponOut);
    for(int i=0;i<previewCount;i++)if(previews[i].pin.node){const auto& preview=previews[i];auto p=preview.mesh.empty()?scene::world(preview.pin.node).p:scene::boxCenter(preview.mesh);out<<"\n"<<i<<" "<<(i==capSlot?0:items[page*slots+i].id)<<" "<<p.x<<" "<<p.y<<" "<<p.z;}
    if(auto root=scene::root(playerForm()))for(int h=0;h<2;h++){auto p=scene::palm(root,h);out<<"\npalm "<<h<<" "<<p.x<<" "<<p.y<<" "<<p.z;}
    continue;
   }
   if(cmd=="sc_lamp_unshadowed"||cmd=="sc_lamp_shadowed"){
    projected_lighting::lampShadow=cmd=="sc_lamp_shadowed"?lamp_shadow_renderer::bindLamp:nullptr;
    continue;
   }
   if(cmd=="sc_rt_head_on"||cmd=="sc_rt_head_off"){
    const bool on=cmd=="sc_rt_head_on";
    ttr120_rt_head_shadow::enabled.store(on);
    log("TEST RT head shadow=%d frames=%u bones=%u unhidden=%u",on?1:0,
        ttr120_rt_head_shadow::restoredFrames.load(),
        ttr120_rt_head_shadow::lastBonesRestored.load(),
        ttr120_rt_head_shadow::lastNodesUnhidden.load());
    continue;
   }
   if(cmd=="sc_lamp_contact"){
    auto& map=lamp_shadow_renderer::lampMap;
    auto device=projected_render_adapter::device();
    IDirect3DSurface9* staging=nullptr;
    float distance=0;
    bool sampled=false;
    unsigned covered=0,closest=~0u;
    const float farPlane=wrist_light::config.range;
    if(device&&lamp_shadow_renderer::valid&&map.surface&&SUCCEEDED(device->CreateOffscreenPlainSurface(map.w,map.h,D3DFMT_R32F,D3DPOOL_SYSTEMMEM,&staging,nullptr))){
     D3DLOCKED_RECT locked{};
     if(SUCCEEDED(device->GetRenderTargetData(map.surface,staging))&&SUCCEEDED(staging->LockRect(&locked,nullptr,D3DLOCK_READONLY))){
      const auto row=reinterpret_cast<const float*>(static_cast<const char*>(locked.pBits)+(map.h/2)*locked.Pitch);
      sampled=true;
      const float z=row[map.w/2];
      if(z>=0&&z<1)distance=farPlane/(farPlane-z*(farPlane-1));
      // Diagnostic only. Never substitute a nearby pixel for the center.
      for(unsigned y=0;y<map.h;++y){
       const auto depthRow=reinterpret_cast<const float*>(static_cast<const char*>(locked.pBits)+y*locked.Pitch);
       for(unsigned x=0;x<map.w;++x)if(depthRow[x]>=0&&depthRow[x]<1){
        const int dx=int(x)-int(map.w/2),dy=int(y)-int(map.h/2);
        closest=std::min(closest,unsigned(dx*dx+dy*dy));++covered;
       }
      }
      staging->UnlockRect();
     }
     staging->Release();
    }
    // JIP reports distance from the hit to the *end* of the cast. Trace
    // independently to the maximum adjustable reach, even for a short beam.
    // A clear centre pixel alone cannot distinguish a distant wall from sky.
    static Script* lampProbe=compile("QA lamp path",
     "float sx\nfloat sy\nfloat sz\nfloat ex\nfloat ey\nfloat ez\nbegin function {sx,sy,sz,ex,ey,ez}\n"
     "SetFunctionValue (GetP2PRayCastRange sx sy sz ex ey ez 6)\nend");
    projected_lighting::Parameters probe;
    {std::lock_guard<std::mutex> lock(projected_lighting::parameterMutex);probe=projected_lighting::parameters;}
    constexpr float span=50.f*69.99125f;
    double collision=-1;
    if(lampProbe&&probe.active){
     auto o=probe.origin,d=probe.direction;
     auto rem=number(lampProbe,bits(o[0]),bits(o[1]),bits(o[2]),
                     bits(o[0]+d[0]*span),bits(o[1]+d[1]*span),bits(o[2]+d[2]*span));
     collision=rem>0&&rem<=span?span-rem:0;
    }
    std::ofstream result(std::string(dir)+"\\lamp-contact.json");
    result<<"{\"shadowDistance\":"<<distance<<",\"readback\":"<<sampled<<",\"farPlane\":"<<farPlane
          <<",\"collisionDistance\":"<<collision
          <<",\"covered\":"<<covered<<",\"nearestPixels\":"<<(covered?std::sqrt(float(closest)):-1.f)<<"}";continue;
   }
   if(cmd.rfind("sc_light_power ",0)==0){wrist_light::config.brightness=std::clamp(float(atof(cmd.c_str()+15)),0.f,5.f);continue;}
   if(cmd=="sc_lamp_head"||cmd=="sc_lamp_wrist"){wrist_light::config.headMount=cmd=="sc_lamp_head";wrist_light::cordSwing.ready=false;continue;}
   if(cmd=="sc_projected_on"||cmd=="sc_projected_off"){wrist_light::config.projected=cmd=="sc_projected_on";continue;}
    if(cmd=="sc_light_baseline"||cmd=="sc_light_enhanced"){wrist_light::baselineComparison=cmd=="sc_light_baseline";log("LIGHT A/B baseline=%d",wrist_light::baselineComparison);continue;}
   if(cmd.rfind("sc_target ",0)==0){
    unsigned refId=0;sscanf_s(cmd.c_str()+10,"%x",&refId);
    auto ref=static_cast<Form*>(physical_reload_adapter::lookup(refId));
     auto b=build_adapter::heldModule();Vec centre{},tracking{};float extent=0,height=0,coverUp=0;
    bool ok=ref&&b&&!build_adapter::inventory120;
    if(ref&&build_adapter::inventory120){
     std::vector<scene::Box> mesh;
      if(auto node=scene::root(ref)){
       scene::boxes(node,mesh);
       if(auto cover=scene::find(node,"FCBookWorld_Cover"))
        coverUp=scene::world(cover).r[2][2];
      }
     if(!mesh.empty()){
      Vec size{};
      centre=scene::boxCenter(mesh,&size);
      extent=std::max({size.x,size.y,size.z});
      height=size.z;
      tracking=physical_reload_adapter::trackingPoint(centre);
      ok=std::isfinite(extent)&&extent>0&&std::isfinite(tracking.x)&&std::isfinite(tracking.y)&&std::isfinite(tracking.z);
     }
    }else{
    if(ok){auto cell=scene::field<Form*>(ref,0x40);auto base=scene::field<Form*>(ref,0x20);log("TARGET ref=%08X flags=%08X cell=%08X base=%08X pos=%.2f,%.2f,%.2f root=%p",ref->id,scene::field<u32>(ref,8),cell?cell->id:0,base?base->id:0,scene::field<float>(ref,0x30),scene::field<float>(ref,0x34),scene::field<float>(ref,0x38),scene::root(ref));}
    if(ok)ok=reinterpret_cast<bool(__cdecl*)(void*,Vec*,float*)>(b+0x1C8650)(ref,&centre,&extent);
    if(ok){auto manager=reinterpret_cast<void*(__cdecl*)()>(b+0x141CD)();
     reinterpret_cast<Vec*(__thiscall*)(void*,Vec*,const Vec*)>(b+0x711040)(manager,&tracking,&centre);}
    }
    std::ofstream probe(std::string(dir)+"\\target-probe.json");
     probe<<"{\"ok\":"<<(ok?"true":"false")<<",\"tracking\":["<<tracking.x<<","<<tracking.y<<","<<tracking.z<<"],\"extent\":"<<extent<<",\"height\":"<<height<<",\"coverUp\":"<<coverUp<<"}";
    continue;
   }
   if(cmd=="sc_perf_begin"){core_perf::begin();continue;}
   if(cmd=="sc_perf_end"){core_perf::finish(std::string(dir)+"\\core-perf.json");continue;}
   if(cmd=="sc_fingers_off"||cmd=="sc_fingers_on"){fingerGestures=cmd=="sc_fingers_on";continue;}
   if(cmd=="sc_rig_snapshot"){std::ofstream out(std::string(dir)+"\\rig-state.json");out<<"[";bool first=true;field_rig_debug::dump(out,scene::root(playerForm()),first);out<<"]";continue;}
#ifdef FC_SCOPE_DIAGNOSTICS
   if(cmd=="sc_scope_guard"||cmd=="sc_scope_native"){scope_surface_adapter::enabled=(cmd=="sc_scope_guard");continue;}
#endif
   if(cmd=="sc_scope_inline"||cmd=="sc_scope_separate"){presentation_adapter::testScopeSchedule(cmd=="sc_scope_inline");continue;}
   if(cmd=="sc_controls"||cmd=="sc_controls_state"){
    auto m=GetModuleHandleW(L"SeatedInput.dll");if(m){if(cmd=="sc_controls"){using F=void(__cdecl*)();auto f=reinterpret_cast<F>(GetProcAddress(m,"SC_OpenControls"));if(f)f();}else{using F=void(__cdecl*)(char*,unsigned);auto f=reinterpret_cast<F>(GetProcAddress(m,"SC_ControlsDebug"));if(f){char data[4096]{};f(data,sizeof(data));std::ofstream out(std::string(dir)+"\\controls-state.json");out<<data;}}}
   }
   else if(cmd.rfind("sc_track_bottle ",0)==0){unsigned id=0;sscanf_s(cmd.c_str()+16,"%x",&id);trackBottle(static_cast<Form*>(physical_reload_adapter::lookup(id)));bottleTrace=true;}
   else if(cmd=="sc_glass_state"){auto center=lastGlassPoint;auto t=physical_reload_adapter::trackingPoint(center);std::ofstream out(std::string(dir)+"\\glass-state.json");out<<"[{\"world\":["<<center.x<<","<<center.y<<","<<center.z<<"],\"tracking\":["<<t.x<<","<<t.y<<","<<t.z<<"]}]";}
   else if(cmd.rfind("sc_throw_options ",0)==0){
    using namespace fc_settings;
    int target=-1,hard=-1;
    auto api=reinterpret_cast<DeviceSettings>(GetProcAddress(GetModuleHandleW(L"SeatedControls.dll"),"FC_WristSettings"));
    View view{};
    if(sscanf_s(cmd.c_str(),"sc_throw_options %d %d",&target,&hard)==2&&target>=0&&target<=2&&
       build_adapter::inventory120&&!wristSettings&&api&&api(DeviceOpen,0,0,&view,sizeof view)){
     for(unsigned i=0;i<view.tabCount;++i)if(view.tabs[i].page==TabWorld){
      if(!api(DeviceTab,i,0,&view,sizeof view)||view.page!=TabWorld)break;
      for(unsigned r=0;r<view.count;r++){
       auto id=fieldMenuPage.rowIds[r];
       if(id==fc_field_menu::RowId::HeavyThrows){
        for(unsigned k=0;k<2&&throwMode!=target;k++)api(DeviceAdjust,r,target>throwMode?1:-1,&view,sizeof view);
       }else if(id==fc_field_menu::RowId::ThrowImpact&&throwHard!=bool(hard)){
        api(DeviceSelect,r,0,&view,sizeof view);
       }
      }
      log("HEAVY options mode=%d hard=%d",throwMode,throwHard);
      break;
     }
     api(DeviceClose,0,0,&view,sizeof view);
    }
    continue;
   }
   else if(cmd.rfind("sc_test_throw ",0)==0){
    int variant=-1;
    if(sscanf_s(cmd.c_str(),"sc_test_throw %d",&variant)==1&&build_adapter::inventory120)
     heavy_game::testStage(variant);
    continue;
   }
   else if(cmd.rfind("sc_test_light ",0)==0){
    using namespace fc_settings;
    int row=0,steps=0;
    auto api=reinterpret_cast<DeviceSettings>(GetProcAddress(GetModuleHandleW(L"SeatedControls.dll"),"FC_WristSettings"));
    View view{};
    if(sscanf_s(cmd.c_str(),"sc_test_light %d %d",&row,&steps)==2&&row>=0&&row<8&&steps>=-50&&steps<=50&&
       !wristSettings&&api&&api(DeviceOpen,0,0,&view,sizeof view)){
     for(unsigned i=0;i<view.tabCount;++i)if(view.tabs[i].page==TabLight){
      if(!api(DeviceTab,i,0,&view,sizeof view)||view.page!=TabLight||row>=int(view.count))break;
      int n=0;
      for(;n<std::abs(steps)&&api(DeviceAdjust,row,steps>0?1:-1,&view,sizeof view);++n){}
      if(n==std::abs(steps)){
       std::ofstream out(std::string(dir)+"\\light-step.json");
       out<<"{\"row\":"<<row<<",\"value\":\""<<view.rows[row].value<<"\"}";
      }
      break;
     }
     api(DeviceClose,0,0,&view,sizeof view);
    }
   }
   else if(cmd=="sc_test_vehicle_seat"){
    // QA invokes the same device commands as the wrist. No direct editor shortcut.
    using namespace fc_settings;
    auto api=reinterpret_cast<DeviceSettings>(GetProcAddress(GetModuleHandleW(L"SeatedControls.dll"),"FC_WristSettings"));
    View view{};
    if(api&&api(DeviceOpen,0,0,&view,sizeof view)){
     for(unsigned i=0;i<view.count;i++)if(!strcmp(view.rows[i].label,"Adjust seat")){
      log("QA seat row %s",view.rows[i].value);
      api(DeviceSelect,i,0,&view,sizeof view);break;
     }
     api(DeviceClose,0,0,&view,sizeof view);
    }
   }
   else if(cmd=="sc_state"){
    std::ofstream state(std::string(dir)+"\\addon-state.json");auto rig=scene::root(playerForm());
    state<<"{\"seatContext\":"<<seatContext<<",\"groundHeightOffset\":"<<seatOffsets[0].load()<<",\"pid\":"<<GetCurrentProcessId()<<",\"openHand\":"<<openHand<<",\"aidHand\":"<<aidHand.load()<<",\"weaponHand\":"<<weaponHand.load()<<",\"heightMenu\":"<<(heightMenu?"true":"false")<<",\"heightOffset\":"<<heightOffset.load()<<",\"physicalHeight\":"<<physicalHeight.load()<<",\"menu\":"<<number(getMenu)<<",\"uiEpoch\":"<<uiEpoch.load();
    state<<",\"featureMask\":"<<featureMask.load()<<",\"nativeEmptyAwarded\":"<<nativeEmptyAwarded<<",\"featureMenu\":"<<(featureMenu?"true":"false");
    state<<",\"book\":{\"form\":"<<(bookForm?bookForm->id:0)<<",\"active\":"<<(bookActive?"true":"false")<<",\"visible\":"<<(bookVisible?"true":"false")<<",\"page\":"<<bookState.page<<",\"turn\":"<<bookState.direction<<",\"worldRef\":"<<bookWorldRef<<",\"dropPending\":"<<(bookDropPending?"true":"false")<<"}";
    state<<",\"dialoguePlacements\":"<<presentation_adapter::placements.load()<<",\"dialogueTargetDistance\":"<<presentation_adapter::lastDistance.load()<<",\"dialogueSideDegrees\":"<<presentation_adapter::lastAngle.load();
    tutorialDiagnostics(state);presentation_adapter::diagnostics(state);reload_trace_adapter::diagnostics(state);physical_reload_adapter::diagnostics(state);
    {const auto d=native_worldmag_recovery::readInsertion();state<<",\"insertion\":{\"valid\":"<<(d.valid?"true":"false");
     if(d.valid){auto t=physical_reload_adapter::trackingPoint({d.rest.p[0],d.rest.p[1],d.rest.p[2]});auto h=physical_reload_adapter::trackingPoint({d.held.p[0],d.held.p[1],d.held.p[2]});
      state<<",\"target\":["<<t.x<<","<<t.y<<","<<t.z<<"],\"held\":["<<h.x<<","<<h.y<<","<<h.z<<"]";
      scene::Transform rest{},held{};memcpy(&rest,&d.rest,sizeof(rest));memcpy(&held,&d.held,sizeof(held));
      state<<",\"restBasis\":";physical_reload_adapter::trackingBasis(state,rest);state<<",\"heldBasis\":";physical_reload_adapter::trackingBasis(state,held);}
     state<<",\"pouchValid\":"<<(d.pouchValid?"true":"false");if(d.pouchValid){auto p=physical_reload_adapter::trackingPoint({d.pouch[0],d.pouch[1],d.pouch[2]});state<<",\"pouchTarget\":["<<p.x<<","<<p.y<<","<<p.z<<"]";}state<<"}";}

    {DialogueAnchor anchor{};bool valid=presentation_adapter::readSpeaker(anchor);state<<",\"speakerSourceId\":"<<presentation_adapter::speakerId<<",\"speakerFrameUpdates\":"<<presentation_adapter::speakerFrameUpdates.load()<<",\"speakerNameActive\":"<<(valid?"true":"false")<<",\"speakerNameTracking\":["<<anchor.position[0]<<","<<anchor.position[1]<<","<<anchor.position[2]<<"]";
     using Debug=void(__cdecl*)(char*,unsigned);auto layer=GetModuleHandleW(L"SeatedInput.dll");auto debug=layer?reinterpret_cast<Debug>(GetProcAddress(layer,"SC_LabelDebug")):nullptr;
     if(debug){char json[512]{};debug(json,sizeof(json));state<<",\"speakerNameCrop\":"<<json;}}
    state<<",\"nativeGripPoints\":[";for(int h=0;h<2;h++){auto p=physical_reload_adapter::gripPoint(h);if(h)state<<",";state<<"["<<p.x<<","<<p.y<<","<<p.z<<"]";}state<<"]";
    {
     auto& fit=shoulder_span::player;
     state<<",\"shoulderFit\":{\"measured\":"<<fit.measured<<",\"samples\":"<<fit.samples<<",\"corrections\":"<<fit.corrections
          <<",\"observed\":"<<fit.observed<<",\"stage\":"<<fit.stage<<",\"pre\":["<<fit.before[0]<<','<<fit.before[1]
          <<"],\"postCount\":"<<fit.postCount<<",\"rejected\":"<<fit.rejected<<",\"residual\":"<<fit.residual
          <<",\"offsets\":["<<fit.offsets[0]<<','<<fit.offsets[1]
          <<"],\"host\":"<<ttr_field::v131Selected()<<",\"loaded\":"<<loaded<<",\"ready\":"<<ready<<"}";
    }
    state<<",\"nativeGripTracking\":[";for(int h=0;h<2;h++){auto p=physical_reload_adapter::trackingPoint(physical_reload_adapter::gripPoint(h));if(h)state<<",";state<<"["<<p.x<<","<<p.y<<","<<p.z<<"]";}state<<"]";
    state<<",\"physicalParts\":[";bool firstPart=true;
    for(const auto& m:physicalMags){auto ref=physical_reload_adapter::lookup(m.refID);auto root=ref?scene::root(ref):nullptr;if(!root||!m.attached||(m.fullModel?m.visual!=root:scene::parent(m.visual)!=root))continue;
     std::vector<scene::Box> mesh;scene::boxes(m.visual,mesh);if(mesh.empty())continue;auto c=scene::boxCenter(mesh);
     if(!firstPart)state<<",";firstPart=false;auto bound=scene::field<float*>(root,0x20);auto track=physical_reload_adapter::trackingPoint(bound?Vec{bound[0],bound[1],bound[2]}:c);state<<"{\"ref\":"<<m.refID<<",\"stackCount\":"<<physical_reload_adapter::stackCount(ref)<<",\"center\":["<<c.x<<","<<c.y<<","<<c.z<<"],\"bound\":["<<(bound?bound[0]:0)<<","<<(bound?bound[1]:0)<<","<<(bound?bound[2]:0)<<","<<(bound?bound[3]:0)<<"],\"tracking\":["<<track.x<<","<<track.y<<","<<track.z<<"]";physical_reload_adapter::physicsDiagnostics(state,root);physical_reload_adapter::meshDiagnostics(state,root);state<<"}";
    }state<<"]";
    if(robot_repair::active()){
     using namespace robot_repair;
     state<<",\"repairCount\":"<<stock.total<<",\"repairSource\":"<<(stock.next>=0?forms[stock.next]->id:0)
          <<",\"repairHeld\":"<<(hand.pin.node?"true":"false")<<",\"repairRange\":"<<range
          <<",\"repairHand\":"<<side.load()<<",\"repairKicks\":"<<kicks<<",\"repairProgress\":"<<contact.elapsed
          <<",\"repairCircle\":"<<(circleHold?"true":"false");
     if(hand.pin.node){
      const Vec t=physical_reload_adapter::trackingPoint(target),p=physical_reload_adapter::trackingPoint(terminal);
      state<<",\"repairTarget\":["<<t.x<<","<<t.y<<","<<t.z<<"],\"repairTerminal\":["<<p.x<<","<<p.y<<","<<p.z<<"]";
     }
    }
    auto engineGrab=scene::field<Form*>(playerForm(),0x638);state<<",\"engineGrabRef\":"<<(engineGrab?engineGrab->id:0);
    auto grab=static_cast<Form*>(build_adapter::grabbedItem());auto grabRoot=scene::root(grab);
    state<<",\"nativeStimHand\":"<<build_adapter::stimHand()<<",\"nativeGrabHand\":"<<build_adapter::grabbedHand()<<",\"nativeGrabRef\":"<<(grab?grab->id:0)<<",\"nativeGrabBase\":"<<(grab&&scene::field<Form*>(grab,0x20)?scene::field<Form*>(grab,0x20)->id:0)<<",\"nativeGrabScale\":"<<(grabRoot?scene::world(grabRoot).scale:0)<<",\"aidGripLatch\":"<<(aidGripLatch?"true":"false");
    auto returned=reclaimedDrop.resolve(playerForm());
    state<<",\"aidReclaimedRef\":"<<reclaimedDrop.id
         <<",\"aidReclaimedLive\":"<<(returned&&scene::root(returned)?"true":"false")
         <<",\"aidReclaimPending\":"<<(suspendedDrop.id?"true":"false");
    state<<",\"aidWaiting\":"<<(weaponTransition&&pendingAid&&pendingStage==1&&pickupGuard.start?"true":"false")
         <<",\"aidPrompted\":"<<(weaponTransition&&pendingAid&&pendingStage==1&&pickupGuard.prompted?"true":"false");
    if(grabRoot&&(heldFood||(lastEmptyBottle&&grab->id==lastEmptyBottle))){
     scene::Transform grip{};
     if(held_pose_adapter::grip(grip)){
      const auto pose=held_pose_adapter::relative(grip,scene::world(grabRoot));
      state<<",\"heldLocal\":["<<pose.p.x<<","<<pose.p.y<<","<<pose.p.z<<"]";
      if(lastEmptyBottle&&grab->id==lastEmptyBottle){
       float rotationError=0;
       for(int i=0;i<3;i++)for(int j=0;j<3;j++)
        rotationError=std::max(rotationError,std::abs(pose.r[i][j]-held_pose_adapter::localPose.r[i][j]));
       state<<",\"emptyPoseError\":"<<scene::distance(pose.p,held_pose_adapter::localPose.p)<<",\"emptyRotationError\":"<<rotationError;
      }
     }
    }
    state<<",\"bottleBreaks\":"<<bottleBreaks<<",\"glassPending\":"<<glass_decal_adapter::count()<<",\"trackedBottles\":"<<fragileBottles.size()<<",\"emptyBottleRef\":"<<lastEmptyBottle<<",\"heldFood\":"<<(heldFood?"true":"false")<<",\"mouthDistance\":"<<mouthDistance<<",\"mouthArmed\":"<<(mouthGate.armed?"true":"false")<<",\"freePoseWeight\":["<<finger_adapter::freePoseWeight[0].load()<<","<<finger_adapter::freePoseWeight[1].load()<<"]";
    state<<",\"nativeApproachWeight\":["<<finger_adapter::nativeApproachWeight[0].load()<<","<<finger_adapter::nativeApproachWeight[1].load()<<"]";
    const auto& bc=controls_book::contacts;
    state<<",\"bookFit\":{\"frames\":"<<bc.frames.load()<<",\"turns\":"<<bc.turns.load()<<",\"missing\":"<<bc.missing.load()<<",\"lift\":"<<bc.lift.load()
         <<",\"nativeFrames\":"<<bookNativeFrames.load()
         <<",\"initial\":["<<bc.initial[0].load()<<","<<bc.initial[1].load()<<"],\"overlap\":["<<bc.overlap[0].load()<<","<<bc.overlap[1].load()<<"]}";
    state<<",\"bookGrab\":["<<bookDropHand<<","<<bookGrabAttempts<<","<<bookGrabResult<<","<<bookGripDistance<<","<<bookPalmDistance<<"]";
    state<<",\"bookHoldingHand\":"<<bookState.hand<<",\"nativeWeaponHand\":"<<build_adapter::drawnWeaponHand();
    if(fieldHolsters){
     const auto& probe=holster_layer_120::probe;
     state<<",\"holsters\":{\"enabled\":"<<holster_layer_120::previewsEnabled<<",\"phase\":"<<probe.phase
          <<",\"slot\":"<<holster_layer_120::hover.slot+1<<",\"favorite\":"<<probe.favorite
          <<",\"preview\":"<<holster_layer_120::miniatureModel<<",\"orb\":"<<(holster_layer_120::orb?1:0)
          <<",\"presented\":"<<holster_layer_120::presented;
     if(holster_layer_120::presented){
      auto center=physical_reload_adapter::trackingPoint(holster_layer_120::previewPoint);
      state<<",\"icon\":["<<center.x<<","<<center.y<<","<<center.z<<"]";
     }
     state<<",\"slots\":[";
     for(int i=0;i<8;++i){
      if(i)state<<",";
      if(!(probe.available&(1<<i))){state<<"null";continue;}
      auto point=physical_reload_adapter::trackingPoint(probe.center[i]);
      state<<"["<<point.x<<","<<point.y<<","<<point.z<<"]";
     }
     state<<"]}";
    }
    {native_worldmag_recovery::WorldRef refs[256]{};unsigned count=native_worldmag_recovery::readWorldRefs(refs,256);
     state<<",\"nativeWorldMags\":[";
     for(unsigned i=0;i<count;i++){const auto& r=refs[i];if(i)state<<",";
      state<<"{\"ref\":"<<r.id<<",\"ammo\":"<<r.ammoID<<",\"count\":"<<r.recordedCount<<",\"actualCount\":"<<r.actualCount
           <<",\"valid\":"<<int(r.valid)<<",\"rootValid\":"<<int(r.rootValid)<<",\"boundValid\":"<<int(r.boundValid)
           <<",\"center\":["<<r.rootCenter[0]<<","<<r.rootCenter[1]<<","<<r.rootCenter[2]<<"],\"bound\":["<<r.bound[0]<<","<<r.bound[1]<<","<<r.bound[2]<<","<<r.bound[3]<<"]";
      if(r.boundValid){auto point=physical_reload_adapter::trackingPoint({r.bound[0],r.bound[1],r.bound[2]});
       if(std::isfinite(point.x)&&std::isfinite(point.y)&&std::isfinite(point.z))state<<",\"tracking\":["<<point.x<<","<<point.y<<","<<point.z<<"]";}
      state<<"}";}
     state<<"]";}
    {const auto& d=native_worldmag_recovery::diagnostics;
     auto chamber=tutorial_adapter::read();state<<",\"chamberKnown\":"<<(chamber.chamberKnown?"true":"false")<<",\"chambered\":"<<(chamber.chambered?"true":"false");
     state<<",\"worldmagRecovery\":{\"installed\":"<<int(d.installed)<<",\"poisoned\":"<<int(d.poisoned)
          <<",\"candidate\":"<<d.candidate<<",\"transferred\":"<<d.transferred<<",\"rounds\":"<<d.rounds<<",\"hand\":"<<d.hand
          <<",\"firstEntries\":"<<d.firstEntries<<",\"secondEntries\":"<<d.secondEntries<<",\"prepared\":"<<d.prepared
          <<",\"attempts\":"<<d.attempts<<",\"committed\":"<<d.committed<<",\"failures\":"<<d.failures
          <<",\"inventoryBefore\":"<<d.inventoryBefore<<",\"inventoryAfter\":"<<d.inventoryAfter<<",\"reason\":\""<<d.reason<<"\"}";}
    bool manual=false;bool reloadKnown=build_adapter::readManualReload(manual);state<<",\"manualReloadKnown\":"<<(reloadKnown?"true":"false")<<",\"manualReload\":"<<(manual?"true":"false")<<",\"seatedPouchApplied\":"<<(pouchApplied?"true":"false");
    build_adapter::PouchDiagnostics pouch;
    if(build_adapter::readPouchDiagnostics(pouch)){
     auto node=[&](const build_adapter::PouchNodeDiagnostics& n){state<<"{\"readable\":"<<(n.readable?"true":"false")<<",\"culled\":"<<(n.culled?"true":"false")<<",\"position\":["<<n.world[0]<<","<<n.world[1]<<","<<n.world[2]<<"],\"scale\":"<<n.scale<<"}";};
     state<<",\"pouch\":{\"spareEnabled\":"<<(pouch.spareEnabled?"true":"false")<<",\"anchor\":"<<(pouch.torsoAnchor?"true":"false")<<",\"shown\":"<<(pouch.primaryShown?"true":"false")<<",\"mode\":"<<pouch.nativeMode<<",\"unitsPerMetre\":"<<pouch.metresToUnits<<",\"primary\":";node(pouch.primary);state<<",\"copy\":";node(pouch.copy);
     state<<",\"heldRounds\":"<<pouch.heldRounds<<",\"detachedMode\":"<<pouch.detachedMode<<",\"detachedRounds\":"<<pouch.detachedRounds<<",\"installedMode\":"<<pouch.installedMode<<",\"installedRounds\":"<<pouch.installedRounds<<",\"discardAmmo\":"<<(pouch.discardAmmo?"true":"false")<<",\"flightAge\":"<<pouch.flightAge;
     if(pouch.primary.readable){auto t=scene::world(pouch.primaryNode);auto center=t.p;if(pouch.spareCenterValid)center=center+scene::rotate(t,{pouch.spareLocalCenter[0],pouch.spareLocalCenter[1],pouch.spareLocalCenter[2]})*t.scale;state<<",\"center\":["<<center.x<<","<<center.y<<","<<center.z<<"]";}
     state<<",\"roundFlags\":[";for(int i=0;i<5;i++){if(i)state<<",";state<<unsigned(pouch.roundFlags[i]);}state<<"]";
     state<<",\"roundTargetValid\":"<<(pouch.roundTargetValid?"true":"false");
     if(pouch.roundTargetValid){auto q=physical_reload_adapter::trackingPoint(tutorial_adapter::position(pouch.weaponRoot,{pouch.roundTargetLocal[0],pouch.roundTargetLocal[1],pouch.roundTargetLocal[2]}));state<<",\"roundTargetTracking\":["<<q.x<<","<<q.y<<","<<q.z<<"]";}
     state<<",\"heldBoundValid\":"<<(pouch.primary.boundValid?"true":"false");
     if(pouch.primary.boundValid){auto q=physical_reload_adapter::trackingPoint({pouch.primary.bound[0],pouch.primary.bound[1],pouch.primary.bound[2]});state<<",\"heldBoundTracking\":["<<q.x<<","<<q.y<<","<<q.z<<"]";}
     state<<"}";
    }
    auto vec=[&](Vec p){state<<"["<<p.x<<","<<p.y<<","<<p.z<<"]";};
    state<<",\"trackedHead\":";{std::lock_guard<std::mutex> lock(inputMutex);vec(input.head);}state<<",\"mouthPoint\":";vec(foodMouthPoint);state<<",\"heldCenter\":";
    {std::vector<scene::Box> mesh;if(grabRoot)scene::boxes(grabRoot,mesh);auto center=mesh.empty()?Vec{}:scene::boxCenter(mesh);vec(center);state<<",\"heldTracking\":";vec(physical_reload_adapter::trackingPoint(center));state<<",\"mouthTracking\":";vec(physical_reload_adapter::trackingPoint(foodMouthPoint));}
    state<<",\"wrist\":{\"attached\":"<<(wristNode?"true":"false")<<",\"valid\":"<<(wristFrame.valid?"true":"false")<<",\"facing\":"<<(wristFrame.facing?"true":"false")<<",\"tip\":";vec(wristFrame.fingertip);state<<",\"origin\":";vec(wristFrame.world.p);state<<",\"normal\":";vec(wrist_controls::axis(wristFrame.world,2));state<<",\"targets\":[";for(int i=0;i<4;i++){if(i)state<<",";vec(wrist_controls::buttonWorld(wristFrame,i));}state<<"]}";
    state<<",\"wristEye\":";vec(wristFrame.eye);
    state<<",\"leftFingertips\":[";const char* fingers[]={"Bip01 L Thumb12","Bip01 L Finger12","Bip01 L Finger22","Bip01 L Finger32","Bip01 L Finger42"};
    for(int i=0;i<5;i++){if(i)state<<",";auto n=scene::find(rig,fingers[i]);vec(n?scene::world(n).p:Vec{});}state<<"]";
    state<<",\"gestureGameplayAllowed\":"<<(gestureGameplayAllowed?"true":"false")<<",\"fingerGestures\":[";
    {std::lock_guard<std::mutex> lock(inputMutex);for(int h=0;h<2;h++){if(h)state<<",";auto& g=gestures[h];state<<"{\"active\":"<<(g.active?"true":"false")<<",\"thumb\":"<<g.thumbCurl<<",\"index\":"<<g.indexCurl<<",\"lift\":"<<g.lift<<",\"applied\":"<<finger_adapter::applied[h].load()<<",\"tips\":[";
     for(int f=0;f<5;f++){if(f)state<<",";char name[40];sprintf_s(name,"Bip01 %c %s",h?'R':'L',f==0?"Thumb12":f==1?"Finger12":f==2?"Finger22":f==3?"Finger32":"Finger42");auto n=scene::find(rig,name);auto w=scene::find(rig,h?"Bip01 R Hand":"Bip01 L Hand");vec(n&&w?scene::inverseRotate(scene::world(w),scene::world(n).p-scene::world(w).p):Vec{});}state<<"]}";}}state<<"]";
    state<<",\"wristPlungers\":[";for(int i=0;i<5;i++){if(i)state<<",";auto& p=wristPlungers[i];state<<"{\"found\":"<<(p.node?"true":"false")<<",\"depression\":"<<p.depression<<",\"localZ\":"<<(p.node?scene::local(p.node).p.z:0)<<"}";}state<<"]";
    state<<",\"hands\":[";for(int h=0;h<2;h++){if(h)state<<",";auto wrist=scene::find(rig,h?"Bip01 R Hand":"Bip01 L Hand");vec(wrist?scene::world(wrist).p:Vec{});}state<<"],\"palms\":[";vec(scene::palm(rig,0));state<<",";vec(scene::palm(rig,1));
    state<<"],\"wheelPage\":"<<page<<",\"wheelCount\":"<<items.size()<<",\"wheelPages\":"<<std::max(1,int((items.size()+slots-1)/slots))<<",\"selectorMounted\":"<<(wheelCarrier?"true":"false")<<",\"selectorPalms\":[";vec(wheelCarrier?selectorPalms[0]:physical_reload_adapter::trackingPoint(scene::palm(rig,0)));state<<",";vec(wheelCarrier?selectorPalms[1]:physical_reload_adapter::trackingPoint(scene::palm(rig,1)));state<<"],\"previews\":[";bool first=true;for(int i=0;i<previewCount;i++){auto& p=previews[i];if(!p.pin.node)continue;if(!first)state<<",";first=false;state<<"{\"slot\":"<<i<<",\"form\":"<<(i==capSlot?15:items[page*slots+i].id)<<",\"center\":";Vec extent;const auto center=p.mesh.empty()?scene::world(p.pin.node).p:scene::boxCenter(p.mesh,&extent);vec(center);state<<",\"tracking\":";vec(wheelCarrier?p.trackingCenter:physical_reload_adapter::trackingPoint(center));state<<",\"extent\":";vec(extent);state<<"}";}state<<"]";
    {std::lock_guard<std::mutex> lock(displayMutex);state<<",\"selectorPopups\":"<<(showSelectorPopups?"true":"false")<<",\"popupVisible\":"<<(!displayText.empty()&&(selectorOpen||heightMenu||GetTickCount64()<=displayUntil)?"true":"false");}
    {std::lock_guard<std::mutex> guard(comfortMutex);state<<",\"comfort\":{\"grip\":"<<comfortConfig.grip<<",\"press\":"<<comfortConfig.press<<",\"smoothing\":"<<comfortConfig.smoothing<<"}";}
    state<<",\"settingsPage\":"<<int(settingsPage)<<",\"settingsRow\":"<<settingsNav.selected<<",\"settingsHover\":"<<settingsHover.load()<<",\"sprintSpeed\":"<<sprintConfig.multiplier<<",\"sprintStart\":"<<sprintConfig.start;
    state<<",\"lampShadow\":{\"active\":"<<lamp_shadow_renderer::valid<<",\"maps\":"<<lamp_shadow_renderer::maps<<",\"failures\":"<<lamp_shadow_renderer::failures<<"}";
    state<<",\"sprint\":{\"enabled\":"<<(sprintConfig.enabled?"true":"false")<<",\"active\":"<<(sprintState.active?"true":"false")<<",\"installed\":"<<(sprint_adapter::installed?"true":"false")<<",\"apPerSecond\":"<<sprintConfig.apPerSecond<<",\"showNotification\":"<<(sprintNoticeEnabled?"true":"false")<<",\"notifications\":"<<sprintNoticeCount<<",\"factor\":"<<sprint_adapter::factor<<",\"applied\":"<<sprint_adapter::applied<<",\"ap\":"<<number(sprintAP)<<"}";
    unsigned visibleSheets = 0;
    for (auto mesh : wrist_light::airBeam)
        if (mesh && !(scene::field<unsigned>(mesh,0x30)&1)) ++visibleSheets;
    state<<",\"visibleBeamSheets\":"<<visibleSheets;
    if (wrist_light::lamp) {
        const auto frame = scene::world(wrist_light::lamp);
        const auto lens = frame.p + scene::rotate(frame,{0,-.12f,0}) * frame.scale;
        state<<",\"lampLens\":["<<lens.x<<","<<lens.y<<","<<lens.z<<"]";
    }
    state<<",\"headLamp\":{\"on\":"<<(wrist_light::config.headMount?"true":"false")<<",\"found\":"<<(wrist_light::headFound?"true":"false")<<",\"stretch\":"<<wrist_light::cordStretch<<",\"span\":"<<wrist_light::cordSpan<<",\"head\":[";
    vec(wrist_light::headLast.p);state<<"],\"look\":[";vec(wrist_light::headLast.forward);state<<"],\"from\":[";vec(wrist_light::cordStart);state<<"],\"draws\":"<<wrist_light::draws<<"}";
    state<<",\"wristLight\":{\"installed\":"<<(wrist_light::installed?"true":"false")<<",\"calls\":"<<wrist_light::calls<<",\"projectedDraws\":"<<projected_lighting::draws<<",\"projectedCpuMeanUs\":"<<(projected_lighting::cpuSamples?projected_lighting::cpuTotalUs/projected_lighting::cpuSamples:0)<<",\"projectedCpuMaxUs\":"<<projected_lighting::cpuMaxUs<<",\"projectedGpuSamples\":"<<projected_lighting::gpuSamples<<",\"projectedGpuMeanMs\":"<<(projected_lighting::gpuSamples?projected_lighting::gpuTotalMs/projected_lighting::gpuSamples:0)<<",\"projectedGpuMaxMs\":"<<projected_lighting::gpuMaxMs<<",\"projectedFailures\":"<<projected_lighting::failures<<",\"projectedResult\":"<<projected_lighting::lastResult<<",\"depthSwaps\":"<<projected_depth_adapter::swaps<<",\"temporalEyeCopy\":"<<(wrist_light::temporalCopy?"true":"false")<<",\"fillSupported\":"<<(lamp_lights::supported?"true":"false")<<",\"fillHits\":"<<wrist_light::fillHits<<",\"fillActive\":"<<lamp_lights::activeCount<<",\"fillAllocated\":"<<lamp_lights::allocations<<",\"lightCpuMeanUs\":"<<(wrist_light::lightingSamples?wrist_light::lightingMicros/wrist_light::lightingSamples:0)<<",\"lightCpuMaxUs\":"<<wrist_light::lightingMaxMicros<<",\"lampBound\":"<<(wrist_light::lamp?"true":"false")<<",\"fixedSocket\":"<<(wrist_light::fixedSocket?"true":"false")<<",\"cordNodes\":"<<std::count_if(std::begin(wrist_light::cable),std::end(wrist_light::cable),[](void* n){return n!=nullptr;})<<",\"cordSpan\":"<<scene::distance(wrist_light::cordStart,wrist_light::cordEnd)<<",\"lampScale\":"<<(wrist_light::lamp?scene::world(wrist_light::lamp).scale:0)<<",\"beamBound\":"<<(wrist_light::beamPin.node?"true":"false")<<",\"beamVisible\":"<<((wrist_light::beamPin.node && !(scene::field<unsigned>(wrist_light::beamPin.node,0x30)&1))?"true":"false")<<",\"stockBeamDetached\":"<<(wrist_light::stockBeamShape&&!scene::parent(wrist_light::stockBeamShape)?"true":"false")<<",\"nativeOn\":"<<(wrist_light::nativeLight(playerForm())?"true":"false")<<",\"direction\":["<<wrist_light::lastDirection.x<<","<<wrist_light::lastDirection.y<<","<<wrist_light::lastDirection.z<<"],\"draws\":"<<wrist_light::draws<<",\"fail\":"<<wrist_light::fail<<",\"depthFormat\":"<<wrist_light::depthFormat<<",\"hit\":"<<(wrist_light::hit?"true":"false")<<",\"origin\":["<<wrist_light::lastOrigin.x<<","<<wrist_light::lastOrigin.y<<","<<wrist_light::lastOrigin.z<<"],\"target\":["<<wrist_light::lastHit.x<<","<<wrist_light::lastHit.y<<","<<wrist_light::lastHit.z<<"]}";
    state<<"}";log("TEST STATE captured");
   }
   else if(cmd=="sc_weapons")open(1);
   else if(cmd=="sc_aid")open(0);
   else if(cmd=="sc_features"){openFeatures();}
   else if(cmd.rfind("sc_feature_event ",0)==0){featureEvent=atoi(cmd.c_str()+17);}
   else if(cmd=="sc_recording_camera_on"){replayHeadProbe=true;}
   else if(cmd=="sc_recording_camera_off"){replayHeadProbe=false;}
   else if(cmd=="sc_settings"){if(selectorOpen)close();openSettings();}
   else if(cmd=="sc_reload")toggleReload();
   else if(cmd.rfind("sc_pick ",0)==0){unsigned id=0;sscanf_s(cmd.c_str()+8,"%x",&id);for(size_t i=0;i<items.size();i++)if(items[i].id==id){selectItem(static_cast<int>(i));break;}}
   else if(cmd.rfind("expr ",0)==0){auto s=compile("test expression",cmd.c_str()+5,true);Element e;bool ok=call(s,e);log("TEST EXPR %s => ok=%d type=%u number=%g form=%08X text=%.128s",cmd.c_str()+5,ok,e.type,e.type==1?e.value.number:0,e.type==2&&e.value.form?e.value.form->id:0,e.type==3&&e.value.string?e.value.string:"");release(e);}
   else {bool ok=consoleApi&&consoleApi->run(cmd.c_str(),nullptr);log("TEST CMD %s => %d",cmd.c_str(),ok);}
  }
 }
 // Inventory grant and placed copies belong to the loaded character.
 void resetBookForLoad(){
  bookActive=false;finger_adapter::bookContact=-1;finger_adapter::physicalBookHand=-1;bookState.close();
  bookVisible=false;bookRouted=false;bookGiven=false;bookWarmed=false;
  memset(bookFindDone,0,sizeof(bookFindDone));memset(bookFindRefs,0,sizeof(bookFindRefs));
  bookFindAt=0;bookDropPending=false;bookPrepareAt=0;bookOpenAt=0;bookWorldRef=0;bookCloseUntil=0;bookHandoffUntil=0;
 }
 void __cdecl message(Message* m){
  static bool seen[64]{};if(m->type<64&&!seen[m->type]){seen[m->type]=true;log("NVSE message %u dataLen=%u",m->type,m->len);}
  if(m->type==DeferredInit){init();initBook();initEmptyEvents();log("WRIST LIGHT adapter %s",wrist_light::install()?"installed":"REFUSED");tutorialPublished=native_pose_dispatch::subscribe(kill_camera_head::restore,publishTutorial);log("SPRINT adapter %s",sprint_adapter::install()?"installed":"REFUSED");log("RELOAD TRACE %s",reload_trace_adapter::install());log("PHYSICAL RELOAD %s",installPhysicalParts());log("FINGERS %s",(finger_adapter::skeletal=querySkeletal,finger_adapter::install(queryGesture)));log("PRESENTATION %s",presentation_adapter::install(true));return;}
  if(m->type==NewGame||m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)){wheelEquipment::editor={};resetBookForLoad();}
  // xNVSE Serialization.cpp sends the boolean value cast to void*, not a pointer.
  if(m->type==PostLoadGame){loaded=m->data!=nullptr;if(loaded)warmBook();else resetAidForLoad();log("PostLoadGame loaded=%d",loaded);return;}
  if(m->type==NewGame||m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)){kill_camera_head::enabled=false;kill_camera_head::requested=false;kill_camera_head::external=false;replayHeadProbe=false;kill_camera_head::restore();emptyFlagDirty=true;lamp_shadow_renderer::gameplay=false;++lamp_shadow_renderer::generation;sprintState.suspend();sprint_adapter::factor=1.f;sprintAt=0;sprintNoticeUntil=0;wristSettings=false;wristSettingsStatus.clear();settingsPage=fc_settings::Home;settingsNav={};lightRestorePending=m->type==PreLoadGame&&lightWasOn;lightRestoreAt=0;if(m->type!=PreLoadGame)lightWasOn=false;clearBeam();wrist_light::player=nullptr;wrist_light::gameplay=false;native_worldmag_recovery::reset();}
  if(m->type==NewGame){clearPhysicalMags();clearWrist();loaded=true;resetAidForLoad();log("NewGame");return;}
  // Native TTWVR owns held-item save/load and teardown. Only discard addon
  // pointers here; never activate/stow a native object during lifecycle events.
  if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)){manualGuide={};featureMenu=false;for(auto& e:emptyEvents)number(e.read);{std::lock_guard<std::mutex> lock(featureMutex);featureView.visible=0;}clearBottleImpacts();lastEmptyBottle=0;clearTutorialVisual();tutorialStep=reload_tutorial::Step::Hidden;tutorialForm=0;tutorialWeapon=nullptr;clearPhysicalMags();clearWrist();enabled=false;gestureGameplayAllowed=false;weaponHand=-1;selectedWeaponID=0;weaponTransition=false;pendingWeapon={};if(selectorOpen)close();resetAidForLoad();heightMenu=false;loaded=false;return;}
  if(m->type==MainLoop){testMailbox();core_perf::Scope timing;if(core_perf::enabled&&loaded&&feature(fc_features::Bottles))++core_perf::emptyPolls;tickEmptyEvents();tick();if(loaded){tickPhysicalMags();tickTutorial();}}
 }
 const ttr_rt::Layout* rayTracingLayout=nullptr;
 void putReaderAway(){
  if(bookActive&&bookForm){
   Element equipped;
   if(call(getEquipped,equipped)&&equipped.type==2&&equipped.value.form==bookForm){
    if(closeReader){double owned=number(closeReader,bookForm);log("BOOK put away count=%.0f",owned);}
    else number(holster);
   }
   release(equipped);
   bookActive=false;bookState.close();bookVisible=false;bookRouted=false;
   if(selectedWeaponID==bookForm->id){weaponHand=-1;selectedWeaponID=0;}
  }
 }
 // Two minutes without a button or stick starts the game's idle camera. In VR nobody sees it, but the game
 // refuses to open the Pip-Boy until it ends. The game does not read this setting from FalloutPrefs.ini.
 void keepIdleCameraOff(){
  Element none;
  call(compile("idle camera off","begin function {}\nSetNumericINISetting \"bDisableAutoVanityMode:General\" 1\nend"),none);
  release(none);
  const auto isOff=number(compile("idle camera setting","GetNumericINISetting \"bDisableAutoVanityMode:General\"",true));
  log("IDLE CAMERA %s",isOff==1?"off":"STILL ON");
 }
 // Listen on the same game thread that supplied the player. Query the
 // current root again on each side of the native pose, and drop the token
 // when leaving play. Never retain a bone or call NVSE inside the callback.
 thread_local Form* fitPlayer=nullptr;
 thread_local void* fitRoot=nullptr;
 bool fitSubscribed=false;
 bool trackedArms(){return trackedHand(0)&&trackedHand(1);}
 int liveSeatContext(){
  auto module=GetModuleHandleW(L"FilthyCasualVehicles.dll");
  auto query=module?reinterpret_cast<int(__cdecl*)()>(GetProcAddress(module,"FC_SeatContext")):nullptr;
  return query?query():0;
 }
 void sampleShoulders(bool post){
  if(!fitPlayer||!fitRoot||!ready||!loaded||!ttr_field::v131Selected()||!trackedArms())return;
  auto root=scene::root(fitPlayer);
  if(root==fitRoot&&!liveSeatContext()&&!mountedVehicle())shoulder_span::player.observe(root,post);
 }
 void beforeShoulders(){sampleShoulders(false);}
 void afterShoulders(bool finished){if(finished)sampleShoulders(true);}
 void fieldInventoryMessage(Message* m){
#ifdef FC_ARCHERY
  if(!bowplay::installed)
#endif
  if(!playModules&&!fieldMenu&&!fieldGround&&!fieldFlight&&!fieldRide&&!fieldHolsters&&!fieldSettlements&&!fieldTroops&&!fieldEyebot&&!fieldPool)return;
  if(m->type==DeferredInit){
   init();
   keepIdleCameraOff();
   initButtercup();
   playable_races::init();
   playable_races::fullSize=GetPrivateProfileIntA("Races","FullSizeMutant",1,settingsPath)!=0;
   robot_repair::init();
#ifdef FC_ARCHERY
   bowplay::init();
#endif
   if(feature(fc_features::Book))initBook();
   if(feature(fc_features::Presentation)){
    log("TTR %s presentation: %s",ttr_field::is130()?"1.3":"1.2",presentation_adapter::install(true));
    const bool panels=GetPrivateProfileIntA("Presentation","StableWorldPanels",1,settingsPath)!=0;
    presentation_adapter::enabled=panels;floating_hud_adapter::enabled=panels;
   }
   if(fieldHolsters)log("TTR %s holster layer %s",ttr_field::is130()?"1.3":"1.2",holster_layer_120::init(scripts,insert,removeNode,attach,detach)?"ready":"unavailable");
   if(feature(fc_features::Fingers)){
    finger_adapter::skeletal=querySkeletal;
    log("TTR %s fingers %s",ttr_field::is130()?"1.3":"1.2",finger_adapter::install(queryGesture));
   }
  }
#ifdef FC_ARCHERY
  if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)||m->type==NewGame||m->type==PostLoadGame)bowplay::clear();
#endif
  if(m->type==NewGame||m->type==PostLoadGame)loaded=m->type==NewGame||m->data!=nullptr;
  if(m->type==PostLoadGame&&!loaded)resetAidForLoad();
  // Never mutate the retiring character's equipment in PreLoadGame.
  if(m->type==PreLoadGame)bookInterruptedLoad=loaded&&ready&&bookActive&&build_adapter::inventory120;
  if(m->type==NewGame||m->type==ExitMenu||exitToDesktop(m->type)||(m->type==PostLoadGame&&!loaded))
   bookInterruptedLoad=false;
  if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)||m->type==NewGame){
   robot_repair::reset(exitToDesktop(m->type));
   fitPlayer=nullptr;fitRoot=nullptr;shoulder_span::player.clear();
   playable_races::reset();
   sandboxSynced=false;
   enabled=false;gestureGameplayAllowed=false;pendingControl=-1;weaponHand=-1;selectedWeaponID=0;
   resetAidForLoad();heavy_game::reset();clearBottleImpacts();holster_layer_120::clearPreview();clearTutorialVisual();tutorialStep=reload_tutorial::Step::Hidden;tutorialForm=0;tutorialWeapon=nullptr;resetBookForLoad();if(selectorOpen)close();heightMenu=false;wristSettings=false;
   if(m->type!=NewGame)loaded=false;
  }
  if(m->type==MainLoop&&ready&&!loaded&&consoleApi){
   // Separate simulator instances cannot share TTWVR's global console
   // inbox. At the menu accept only this isolated, read-only fixture load.
   static bool started=false;
   static const bool peers=GetEnvironmentVariableA("FC_QA_SEAT",nullptr,0)==2;
   if(peers&&!started&&GetModuleHandleW(L"bvr_xrsim32.dll")){
    char dir[MAX_PATH]{};
    auto n=GetEnvironmentVariableA("SEATED_TEST_DIR",dir,sizeof dir);
    if(n&&n<sizeof dir&&DeleteFileA((std::string(dir)+"\\load-stocked.flag").c_str())){
     started=true;
     consoleApi->run("load FC_Stocked",nullptr);
    }
   }
  }
  if(m->type!=MainLoop||!ready||!loaded)return;
  testMailbox();
  core_perf::Scope timing;
  slow_frame::Watch watch("core",[](const char* format,const char* part,double ms){log(format,part,ms);});
  auto now=GetTickCount64();
  Input current;{std::lock_guard<std::mutex> lock(inputMutex);current=input;}
  auto player=playerForm();auto root=scene::root(player);
  if(player&&!sandboxSynced){
   sandboxSynced=true;
   if(seedButtercup)number(seedButtercup);
   if(sandboxOverride&&sandboxFreeBuild)number(sandboxFreeBuild,bits(1.f));
  }
  const bool tracked=root&&now-current.time<500&&current.h[0].active&&current.h[1].active;
  const bool inMenu=root&&number(getMenu)!=0;
  const bool usable=tracked&&!inMenu;
  fitPlayer=nullptr;fitRoot=nullptr;
  if(root){
   const bool onFoot=liveSeatContext()==0&&!mountedVehicle();
   if(ttr_field::v131Selected()&&onFoot&&tracked&&trackedArms()&&number(playerDead)==0){
    if(!fitSubscribed)fitSubscribed=native_pose_dispatch::subscribe(beforeShoulders,afterShoulders);
    if(fitSubscribed){fitPlayer=player;fitRoot=root;}
   }
   playable_races::tick(now,inMenu,current,tracked,onFoot&&!atPool());
  }
  // Finish the temporary hold before menu input suspension.
  if(inMenu)putReaderAway();
  // The 1.2 field loop runs independently of the legacy speaker update.
  // Resolve the dialogue reference on the game thread, then publish only
  // a world point to the existing frame callback.
  if(presentation_adapter::base && presentation_adapter::enabled){
   unsigned speaker=0;Vec point{};
   if(inMenu){
    static Script* activeMenu=compile("active dialogue menu","GetActiveMenuMode",true);
    if(activeMenu && number(activeMenu)==1009){
     Element partner{};
     if(call(dialoguePartner,partner)&&partner.type==2&&partner.value.form){
      auto actor=scene::root(partner.value.form);
      if(auto head=actor?scene::find(actor,"Bip01 Head"):nullptr){
       point=scene::world(head).p;
       // Tall authored headwear may supply a clearance point. Keep the
       // native speaker's lateral anchor as the actor nods and turns.
       auto crown=scene::find(head,"FC_DialogueCrown");
       point.z=std::max(point.z+.32f*70.f,crown?scene::world(crown).p.z:point.z);
       speaker=partner.value.form->id;
      }
     }
     release(partner);
    }
   }
   presentation_adapter::setSpeaker(speaker,point);
  }
  // Finger animation has per-hand ownership checks. Keep free hands
  // articulated in the wheels while gameplay actions remain gated.
  enabled=usable;
  gestureGameplayAllowed=tracked&&(!inMenu||usingWristSettings())&&!weaponTransition;
  if(feature(fc_features::Reload))applyReloadPreference();
  // tickInventory advances previous even on early returns. Preserve button
  // edges for the book pickup, set-down and close gestures on this frame.
  const Input bookPrior=previous;
  tickInventory(current,player,root,usable,now);
  heavy_game::tick(usable,now);
  tickBottleImpacts(usable);
  if(fieldHolsters)holster_layer_120::tick(scripts,player,root,usable,now);
  if(feature(fc_features::Tutorial))tickTutorial();
  if(feature(fc_features::Book)){
   tickBook(current,bookPrior,usable,now);
   // Input is processed before the native 1.2 hand pose. Use the same
   // completed pass as the selector, even when tutorials have never run.
   // A second write here would use the previous frame's hand transforms.
   if(bookActive&&!tutorialPublished){
    tutorialPublished=native_pose_dispatch::subscribe(kill_camera_head::restore,publishTutorial);
    if(!tutorialPublished)publishBook(true);
   }
  }
#ifdef FC_ARCHERY
  bowplay::tick(current,player,usable,inMenu,now);
#endif
  finger_adapter::bookContact=feature(fc_features::Book)&&bookActive.load()?bookState.hand:-1;
  auto grabbedBook=static_cast<Form*>(build_adapter::grabbedItem());
  finger_adapter::physicalBookHand=usable&&feature(fc_features::Book)&&bookForm&&grabbedBook&&isBookRef(grabbedBook)?build_adapter::grabbedHand():-1;
 }
 void __cdecl ttrRtMessage(Message* m){
#ifdef FC_FLASHLIGHT_FRAME
  if(m->type==MainLoop)testMailbox();
#else
  fieldInventoryMessage(m);
#endif
  if(m->type==DeferredInit&&feature(fc_features::Light)){
   getPlayer=compile("player","player",true);getMenu=compile("menu","MenuMode",true);
   initWristHousingScripts();
   log("TTR %s RT wrist emitter %s",rayTracingLayout->version,ttr118_wrist_light::install(GetModuleHandleW(L"TTWVR.dll"),*rayTracingLayout,log)?"installed":"refused");
   ttr118_wrist_light::prepareRenderer();
  }else if(m->type==PreLoadGame||m->type==NewGame||m->type==ExitMenu||exitToDesktop(m->type)){
   // Drop our NiGeometryData references while the game heap is alive.
   // DLL static destruction is too late, including after a console quit.
   const auto retained=world_shadow_scene::cache.size()+world_shadow_scene::uvCache.size();
   ttr118_wrist_light::restore();
   if(exitToDesktop(m->type)){
    if(projected_render_adapter::installed){
     projected_render_adapter::warmWrist=false;
     projected_lighting::enabled=false;
     lamp_shadow_renderer::release();
     projected_lighting::release();
    }
    log("Shadow cleanup message=%u cached=%zu remaining=%zu batches=%zu",m->type,retained,
        world_shadow_scene::cache.size()+world_shadow_scene::uvCache.size(),
        lamp_shadow_renderer::snapshot.batches.size());
   }
   clearBeam();
   lastWristCell=nullptr;wristLightWasOn=false;wristLightRestoreAt=0;
  }else if(m->type==MainLoop&&ttr118_wrist_light::updateNative&&getPlayer&&getMenu){
   const bool inMenu=number(getMenu)!=0;
   ttr118_wrist_light::menuOpen=inMenu;
   if(!wrist_light::config.enabled){
    if(beamRig||ttr118_wrist_light::emitter){
     ttr118_wrist_light::restore();
     clearBeam();
    }
    lastWristCell=nullptr;wristLightWasOn=false;wristLightRestoreAt=0;
    return;
   }
   if(inMenu){
    if(wrist_light::beamPin.node)scene::field<unsigned>(wrist_light::beamPin.node,0x30)|=1u;
   }else{
    const auto player=playerForm();
    const auto root=scene::root(player);
    const auto cell=scene::cell(player);
    const auto now=GetTickCount64();
    ttr118_wrist_light::prepareRenderer();
    if(beamRig&&beamRig!=root)clearBeam();
    bindWristHousing(root,now,true);
    const bool on=wrist_light::nativeLight(player)!=nullptr;
    if(cell&&lastWristCell&&cell!=lastWristCell&&wristLightWasOn&&!on&&lightOn){
     wristLightRestoreAt=now+250;
    }
    lastWristCell=cell;
    if(wristLightRestoreAt){
     if(on)wristLightRestoreAt=0;
     else if(now>=wristLightRestoreAt){number(lightOn);wristLightRestoreAt=0;log("WRIST LIGHT restored after cell change");}
    }else{
     wristLightWasOn=on;
    }
   }
  }
 }
}
#ifdef FC_ARCHERY
extern "C" __declspec(dllexport) unsigned __cdecl SC_ArcheryPose(int hand,const fc_archery::Axes* pose){
 return bowplay::track(hand,pose);
}
#endif
extern "C" __declspec(dllexport) unsigned __cdecl SC_RepairPulse(int hand){
 return unsigned(hand)<2?robot_repair::pulse[hand].exchange(0):0;
}
extern "C" __declspec(dllexport) u32 __cdecl SC_Input(const char* name,int hand,int kind,float x,float y){
 if(hand<0||hand>1||!name)return 0;
 static std::atomic<bool> announced{false};if(!announced.exchange(true))log("OpenXR input bridge connected");
 bool active=(kind&8)!=0;kind&=7;
 if(!strncmp(name,"fc_diag:",8)){log("GESTURE XR %s result=%d",name+8,int(x));return 0;}
 if(!strcmp(name,"fc_pose")){poseAt[hand]=active?GetTickCount64():0;return 0;}
 if(!strcmp(name,"fc_controls")){
  auto now=GetTickCount64();int action=holdState.update(unsigned(x),now,active,enabled&&!selectorOpen&&!heightMenu&&!weaponTransition&&!controlsEditor&&!deviceInputOwned(),false);
  static unsigned lastMask=~0u,events=0;if(unsigned(x)!=lastMask&&events++<100){lastMask=unsigned(x);log("SHORTCUT mask=%u active=%d enabled=%d action=%d",unsigned(x),active,int(enabled.load()),action);}
  controlsActive=active;if(action>=0&&!(controlsOverrides.load()&(1u<<action)))pendingControl=action;return 0;
 }
 if(!strcmp(name,"fc_gestures")){
  std::lock_guard<std::mutex> lock(inputMutex);auto& g=gestures[hand];g.active=active;g.thumb=x>.5f;g.index=y>.5f;g.time=GetTickCount64();if(!active)g.blendTime=0;return 0;
 }
 if(!strcmp(name,"fc_physical")){std::lock_guard<std::mutex> lock(inputMutex);physicalGrip[hand]=x;physicalTrigger[hand]=y;physicalAt[hand]=active?GetTickCount64():0;return 0;}
 bool stick=!strcmp(name,"thumbstick_click");
 const bool lootHorizontal=hand==1&&kind==2&&!strcmp(name,"thumbstick")&&floating_hud_adapter::horizontalInput(x,active);
 {std::lock_guard<std::mutex> lock(inputMutex);input.time=GetTickCount64();auto& h=input.h[hand];
  if(stick){h.stick=x>.5f;h.active=active;}else if(!strcmp(name,"primary_click"))h.primary=x>.5f;else if(!strcmp(name,"secondary_click"))h.secondary=x>.5f;else if(!strcmp(name,"squeeze"))h.grip=x;else if(!strcmp(name,"trigger"))h.trigger=x;else if(!strcmp(name,"thumbstick")){h.x=x;h.y=y;}
 }
 // Menu/dialogue suspension must not manufacture a grip-release edge for
 // already selected aid. Lifecycle cleanup still clears this latch, and
 // inactive XR actions are never forced active.
 if(active&&!strcmp(name,"squeeze")&&aidHand.load()==hand&&aidGripLatch.load())return 2;
 if(!enabled.load())return 0;
 bool modal=controlsEditor.load()||selectorOpen.load()||heightMenu.load()||weaponTransition.load();
 int control=stick?0:!strcmp(name,"primary_click")?1:!strcmp(name,"secondary_click")?2:!strcmp(name,"squeeze")?3:!strcmp(name,"trigger")?4:!strcmp(name,"thumbstick")?5:-1;
 if(control<0)return 0;
 bool pressed=kind==2?(x*x+y*y>.09f):x>.15f;
 bool vehicleMotion=control==5&&mountedVehicle()&&!heightMenu.load()&&!controlsEditor.load();
 bool locomotion=vehicleMotion||(selectorOpen.load()&&!heightMenu.load()&&hand==0&&control==5);
 bool bookOwned=bookActive&&(control==1||(hand==1&&control==2)||control==4||(hand==1&&control==5));
 bool owned=bookOwned||(modal&&!locomotion)||(stickyAidButtons.load()&&aidGripLatch.load()&&control==1)||(control==4&&native_worldmag_recovery::cycleRequiredHand.load()==hand);
#ifdef FC_ARCHERY
 if(bowplay::inHands.load()&&!modal){
  if(active&&control==3&&hand==bowplay::held.load())return 2;
  if(control==3||control==4||(control==1&&hand==0)||control==2)owned=true;
 }
#endif
 bool suppress=owned;
 {std::lock_guard<std::mutex> lock(inputMutex);auto& drain=controlDrain[hand][control];
  if(vehicleMotion)drain=false;
  if(owned&&pressed)drain=true;if(drain){suppress=true;if(!pressed)drain=false;}}
 if(active&&weaponHand.load()==hand&&control==3)return 2;
 return suppress?1:lootHorizontal?3:0;
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){info->infoVersion=1;info->name="SeatedControls";info->version=2;return !nvse->isEditor&&nvse->runtime==0x040020D0&&nvse->version>=6;}
static bool setUp(const NVSE* nvse){
 gameDirectory=nvse->runtimeDirectory();std::string path=gameDirectory+"SeatedControls.log";logfile=_fsopen(path.c_str(),"w",_SH_DENYNO);
 // A flat start leaves the log of the last headset session alone.
 if(build_adapter::headsetLoaded()&&!GetEnvironmentVariableA("SEATED_TEST_DIR",nullptr,0)&&!GetEnvironmentVariableA("BVR_XRSIM_DIR",nullptr,0))
  headsetLog=_fsopen((gameDirectory+"SeatedControls-headset.log").c_str(),"w",_SH_DENYNO);
 scripts=static_cast<Scripts*>(nvse->queryInterface(6));arrays=static_cast<Arrays*>(nvse->queryInterface(5));consoleApi=static_cast<Console*>(nvse->queryInterface(1));auto messaging=static_cast<Messaging*>(nvse->queryInterface(2));
 if(auto data=static_cast<DataInterface*>(nvse->queryInterface(7)))inventoryRef=reinterpret_cast<InventoryRef*(__cdecl*)(u32)>(data->function(2));
 log("SeatedControls 1.8.0-beta.4-rc.3; runtime %08X; nvse %u",nvse->runtime,nvse->version);
 if(!scripts||!arrays||!messaging||!inventoryRef)return false;
 auto image=build_adapter::heldModule();
#ifdef FC_FLASHLIGHT_FRAME
 if(image)return false;
#endif
 if(!image){
  auto ttr=GetModuleHandleW(L"TTWVR.dll");
  const auto ttrBuild=build_adapter::identifyTTWVR(ttr);
  if(const auto* layout=ttr_rt::layout(ttrBuild)){
#ifdef FC_FLASHLIGHT_FRAME
   if(ttrBuild!=build_adapter::TtrBuild::V131)return false;
   readSettings();
   featureMask=fc_features::bit(fc_features::Light);
   log("Standalone flashlight: TTWVR owns OpenXR and upscaling");
#else
   readSettings();readFeatures();
   if(build_adapter::fieldBuild(ttrBuild)){
    for(int id:{fc_features::Weapons,fc_features::Consumables,fc_features::Fingers,fc_features::Remapping,fc_features::Reload,fc_features::Tutorial,fc_features::Book,fc_features::Presentation}){
     auto marker=gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\"+fc_features::definitions[id].key+".ini";
     if(GetFileAttributesA(marker.c_str())!=INVALID_FILE_ATTRIBUTES)playModules|=fc_features::bit(id);
    }
    if((playModules&fc_features::bit(fc_features::Consumables))&&GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\MouthConsumption.ini").c_str())!=INVALID_FILE_ATTRIBUTES)playModules|=fc_features::bit(fc_features::Mouth);
    if(GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\Bottles.ini").c_str())!=INVALID_FILE_ATTRIBUTES && (playModules&fc_features::bit(fc_features::Consumables)))
     playModules|=fc_features::bit(fc_features::Bottles)|fc_features::bit(fc_features::Glass);
    fieldMenu=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\FilthyMenu.ini").c_str())!=INVALID_FILE_ATTRIBUTES;
    fieldGround=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\GroundVehicles.ini").c_str())!=INVALID_FILE_ATTRIBUTES;
    fieldFlight=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\VertibirdFlight.ini").c_str())!=INVALID_FILE_ATTRIBUTES;
    fieldRide=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\CreatureRiding.ini").c_str())!=INVALID_FILE_ATTRIBUTES;
    fieldHolsters=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\HolsterLayer.ini").c_str())!=INVALID_FILE_ATTRIBUTES;
    fieldSettlements=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\Settlements.ini").c_str())!=INVALID_FILE_ATTRIBUTES;
    fieldTroops=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\TroopCommand.ini").c_str())!=INVALID_FILE_ATTRIBUTES;
    fc_base::Manifest::loadAllegiance(gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\BaseManifest.json",baseManifest.allegiance);
    fieldEyebot=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\EyebotRecorder.ini").c_str())!=INVALID_FILE_ATTRIBUTES ||
                GetFileAttributesA((gameDirectory+"Data\\RobCo Eyebot.esp").c_str())!=INVALID_FILE_ATTRIBUTES;
    fieldPool=GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\Pool.ini").c_str())!=INVALID_FILE_ATTRIBUTES ||
              GetFileAttributesA((gameDirectory+"Data\\Filthy Casual Pool.esp").c_str())!=INVALID_FILE_ATTRIBUTES;
#ifdef FC_ARCHERY
    bowplay::installed=GetFileAttributesA((gameDirectory+"Data\\FCArchery.esp").c_str())!=INVALID_FILE_ATTRIBUTES&&archery::adapter::verified(ttr);
    bowplay::api=static_cast<bowplay::Events*>(nvse->queryInterface(8));
    log("Archery build gate %d",bowplay::installed);
    const bool archeryLoaded=bowplay::installed;
#else
    constexpr bool archeryLoaded=false;
#endif
    if(archeryLoaded||playModules||fieldMenu||fieldGround||fieldFlight||fieldRide||fieldHolsters||fieldSettlements||fieldTroops||fieldEyebot||fieldPool){
     if(!build_adapter::enableInventory120(ttr)||!enableInputLayer())return false;
     const bool lampInstalled=
      GetFileAttributesA((gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\Flashlight.ini").c_str())!=INVALID_FILE_ATTRIBUTES ||
      GetFileAttributesA((gameDirectory+"Data\\meshes\\FilthyCasual\\WristLamp.nif").c_str())!=INVALID_FILE_ATTRIBUTES;
     fieldLightInstalled=lampInstalled;
     installedFieldModules=playModules;
     // The marker controls availability. Enabled is a live preference,
     // including on the next boot when the player left the lamp disabled.
     featureMask=(lampInstalled?fc_features::bit(fc_features::Light):0u)|playModules;
     addonSessionMask=(fieldGround?fc_features::bit(fc_features::Driving):0u)|
                      (fieldFlight?fc_features::bit(fc_features::Flight):0u)|
                      (fieldRide?fc_features::bit(fc_features::Riding):0u)|
                      (fieldSettlements?fc_features::bit(fc_features::Workshop):0u)|
                      (fieldTroops?fc_features::bit(fc_features::Command):0u)|
                      (fieldPool?fc_features::bit(fc_features::Pool):0u);
     featureMask.fetch_or(addonSessionMask);
     log("TTR %s field gameplay mask %08X addons %08X",ttr_field::is130()?"1.3":"1.2",playModules,addonSessionMask);
    }
   }
#endif
   rayTracingLayout=layout;
   if(!messaging->listen(nvse->getPluginHandle(),"NVSE",ttrRtMessage))return false;
#ifndef FC_FLASHLIGHT_FRAME
   log("TTR %s alternate DLSS output copy %s",layout->version,ttr118_dlss::useNativeCopy(ttr,*layout)?"installed":"refused");
#endif
   if(feature(fc_features::Light))
    log("TTR %s native RT beam %s",layout->version,ttr118_wrist_cone::install(ttr,*layout,log)?"installed":"refused");
#ifndef FC_FLASHLIGHT_FRAME
   if(layout->rtSceneWalkCall)
    log("TTR %s RT head shadow %s (enabled=%d)",layout->version,
        ttr120_rt_head_shadow::install(ttr,*layout,log)?"installed":"refused",
        ttr120_rt_head_shadow::enabled.load()?1:0);
#endif
   return true;
  }
  if(!build_adapter::headsetLoaded()){
   log("TTWVR.dll is not loaded; nothing to do in the flat game");
   return true;
  }
  log("TTR adapter refused: unsupported TTWVR.dll hash");
  return false;
 }
 if(!enableInputLayer()){log("Input layer missing; reinstall the complete addon archive");return false;}
 log("OpenXR input layer enabled for this process");
 readSettings();readFeatures();
 if(!messaging->listen(nvse->getPluginHandle(),"NVSE",message))return false;
 log("Reload preference: %s (applied after native initialization)",automaticReload?"automatic":"manual");
 log("Renderer isolation: %s",build_adapter::testDisableUpscaler());
 // Install only at startup after all load-failure paths. Default off until native QA passes.
 log("WORLD MAG RECOVERY %s",native_worldmag_recovery::install({worldmagPlayer,worldmagInventory}));
 return true;
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Load(const NVSE* nvse){setUp(nvse);return true;} // never refuse: see build_adapter.hpp
extern "C" __declspec(dllexport) u32 __cdecl SC_UI(char* text,u32 capacity){
 if(!text||capacity<2||!enabled.load())return 0;
 std::lock_guard<std::mutex> lock(displayMutex);
 if(displayText.empty()||(!selectorOpen.load()&&!heightMenu.load()&&GetTickCount64()>displayUntil)){
  char seat[220]{};
  if(cabinSeat(seat,sizeof seat,0)){_snprintf_s(text,capacity,_TRUNCATE,"@FC_SEAT@%s",seat);return 1;}
  if(GetTickCount64()<sprintNoticeUntil.load()){strncpy_s(text,capacity,"@FC_SPRINT@",_TRUNCATE);return 1;}
  auto pool=GetModuleHandleW(L"FilthyCasualPool.dll");auto status=pool?reinterpret_cast<u32(__cdecl*)(char*,u32)>(GetProcAddress(pool,"FC_PoolStatus")):nullptr;
  return status?status(text,capacity):0;
 }
 strncpy_s(text,capacity,displayText.c_str(),_TRUNCATE);return 1;
}

extern "C" __declspec(dllexport) float __cdecl SC_Height(float rawHeadHeight){if(!std::isfinite(rawHeadHeight)||rawHeadHeight>0){
 std::lock_guard<std::mutex> lock(heightSampleMutex);
 if(!std::isfinite(rawHeadHeight)){physicalHeight=0;heightSampleAt=0;}
 else {physicalHeight=rawHeadHeight;heightSampleAt=GetTickCount64();}
}return feature(fc_features::Height)?seatOffsets[0].load():0;}
extern "C" __declspec(dllexport) float __cdecl SC_SeatOffset(int mode){return feature(fc_features::Height)&&mode>0&&mode<5?seatOffsets[mode].load():0;}
extern "C" __declspec(dllexport) float __cdecl SC_LiveEyeMeters(){std::lock_guard<std::mutex> lock(inputMutex);return input.headValid?input.head.y:0.f;}
extern "C" __declspec(dllexport) bool __cdecl SC_DialogueAnchor(DialogueAnchor* out){return out&&presentation_adapter::readSpeaker(*out);}
extern "C" __declspec(dllexport) void __cdecl SC_Head(float x,float y,float z){std::lock_guard<std::mutex> lock(inputMutex);input.head={x,y,z};input.headValid=std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}
extern "C" __declspec(dllexport) unsigned __cdecl SC_UIState(){return (uiEpoch.load()<<2)|(selectorOpen.load()?1:0)|(heightMenu.load()?2:0);}

extern "C" __declspec(dllexport) void __cdecl SC_ControlsState(unsigned modal,unsigned overrides){controlsEditor=modal!=0;controlsOverrides=feature(fc_features::Remapping)?overrides:0;}
extern "C" __declspec(dllexport) void __cdecl SC_ControlAction(int action){
 if(controlsEditor.load()||deviceInputOwned())return;
 if(action==5){
  if(comfortGameplayAt.load()&&GetTickCount64()-comfortGameplayAt.load()<200)++walkRequest;
  return;
 }
 if(action>=0&&action<=4)pendingControl=action;
}

extern "C" __declspec(dllexport) bool __cdecl FC_NativePoseOwner(){return native_pose_dispatch::original!=nullptr;}
extern "C" __declspec(dllexport) bool __cdecl FC_NativePoseSubscribe(native_pose_dispatch::Callback before,native_pose_dispatch::Completed after){return native_pose_dispatch::local(before,after);}

extern "C" __declspec(dllexport) void __cdecl SC_Mouth(float x,float y,float z){
 std::lock_guard<std::mutex> lock(inputMutex);
 if(std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z)){input.mouth={x,y,z};input.mouthTime=GetTickCount64();}else input.mouthTime=0;
}



extern "C" __declspec(dllexport) bool __cdecl SC_FeaturesView(fc_features::View* out,unsigned size){if(!out||size!=sizeof(*out))return false;std::lock_guard<std::mutex> lock(featureMutex);*out=featureView;return featureMenu&&enabled;}
extern "C" __declspec(dllexport) void __cdecl SC_FeatureHover(int row){featureHover=row;}
extern "C" __declspec(dllexport) bool __cdecl FC_FieldEditorAvailable(){return !build_adapter::inventory120||feature(fc_features::Remapping);}
extern "C" __declspec(dllexport) bool __cdecl FC_FeatureEnabled(const char* key){int id=fc_features::find(key);if(id<0)return false;const auto bit=fc_features::bit(id);
 if(bit&fc_features::vehicleMask)return (addonSessionMask&featureMask.load()&bit)!=0;
 return ((fc_features::definitions[id].addon?addonSessionMask:featureMask.load())&bit)!=0;}

extern "C" __declspec(dllexport) bool __cdecl SC_SettingsView(fc_settings::View* out,unsigned size){if(!out||size!=sizeof(*out)||!heightMenu||featureMenu||!enabled)return false;std::lock_guard<std::mutex> lock(settingsMutex);*out=settingsView;return true;}
extern "C" __declspec(dllexport) void __cdecl SC_SettingsHover(int hit){settingsHover=hit;}

// Called by the native menu on the game thread, alongside FC_WristSettings.
extern "C" __declspec(dllexport) int __cdecl FC_WheelProfile(int hand){return wheelEquipment::activeProfile(hand);}
extern "C" __declspec(dllexport) int __cdecl FC_WheelProfiles(int hand){return wheelEquipment::profileMask(hand);}
extern "C" __declspec(dllexport) bool __cdecl FC_UseWheelProfile(int hand,int profile){return wheelEquipment::useProfile(hand,profile);}
extern "C" __declspec(dllexport) bool __cdecl FC_EquipmentWheels(unsigned command,int row,int direction,fc_settings::View* out,unsigned size){return wheelEquipment::handle(command,row,direction,out,size);}
extern "C" __declspec(dllexport) bool __cdecl FC_WheelLayoutView(int hand,int profile,fc_equipment::LayoutView* out,unsigned size){
    return out && size==sizeof(*out) && wheelEquipment::preview(hand,profile,*out);
}
// Called only by the native menu's main-loop owner. This never raises an XR panel.
extern "C" __declspec(dllexport) bool __cdecl FC_WristSettings(unsigned command,int row,int direction,fc_settings::View* out,unsigned size){
 using namespace fc_settings;
 if(command==DeviceClose){wristSettingsPresented=false;wristSettings=false;return true;}
 if(command==DevicePresent){wristSettingsPresented=direction!=0&&wristSettings.load();return true;}
 if(!out||size!=sizeof(*out)||!ready||!loaded)return false;
 if(command==DeviceOpen){
  heightMenu=false;featureMenu=false;
  if(selectorOpen)close();
  wristSettings=true;wristSettingsPresented=true;settingsPage=fieldMenu?TabQuick:WristHome;settingsNav={};settingsHover=-1;wristSettingsStatus.clear();
  settingsText();
 }
 if(!wristSettings)return false;
 if(command==DeviceBack)settingsBack();
 else if(command==DeviceTab&&fieldMenu){
  unsigned tc=0,cur=0;fc_settings::Tab tabs[fc_settings::MaxTabs]{};
  {std::lock_guard<std::mutex> lock(settingsMutex);tc=settingsView.tabCount;cur=settingsView.activeTab;memcpy(tabs,settingsView.tabs,sizeof(tabs));}
  if(tc>0){
   unsigned next=cur;
   if(row>=0&&row<int(tc))next=unsigned(row);
   else if(direction)next=(cur+(direction>0?1:tc-1))%tc;
   if(next!=cur){
    settingsPage=static_cast<fc_settings::Page>(tabs[next].page);
    settingsNav={};settingsHover=-1;wristSettingsStatus.clear();
    settingsText();
   }
  }
 }else if(command==DeviceFocus){
  if(!canFocus(settingsView,row))return false;
  wristSettingsStatus.clear();settingsNav.selected=row;settingsHover=-1;settingsText();
 }else if(command==DeviceMove&&direction){
  const int count=int(settingsView.count);
  wristSettingsStatus.clear();settingsNav.selected=moveRow(settingsNav.selected,direction>0?1:-1,count);settingsText();
 }else if((command==DeviceSelect||command==DeviceAdjust)&&row>=0&&row<int(settingsView.count)){
  settingsNav.selected=row;
  settingsActivate(std::clamp(direction,-1,1),command==DeviceSelect);
 }
 if(!wristSettings)return false;
 std::lock_guard<std::mutex> lock(settingsMutex);*out=settingsView;
 return true;
}

extern "C" __declspec(dllexport) int __cdecl FC_CrashStrength(){return crashStrength;}
extern "C" __declspec(dllexport) bool __cdecl FC_BringCompanions(){return bringCompanions;}
extern "C" __declspec(dllexport) bool __cdecl FC_ComfortConfig(fc_comfort::Config* out,unsigned size){if(!out||size!=sizeof(*out))return false;std::lock_guard<std::mutex> lock(comfortMutex);*out=comfortConfig;auto at=comfortGameplayAt.load();out->gameplay=at&&GetTickCount64()-at<200&&!heightMenu&&!featureMenu&&!selectorOpen&&!controlsEditor;out->walkRequest=walkRequest.load();return true;}
extern "C" __declspec(dllexport) void __cdecl FC_SkeletalFingers(int hand,const float* curls){if(hand<0||hand>1)return;std::lock_guard<std::mutex> lock(comfortMutex);skeletalAt[hand]=0;if(!curls)return;for(int f=0;f<5;f++)if(!std::isfinite(curls[f])||curls[f]<0||curls[f]>1)return;memcpy(skeletalCurls[hand],curls,sizeof skeletalCurls[hand]);skeletalAt[hand]=GetTickCount64();}
