#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../feature_client.hpp"
#include <windows.h>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <algorithm>
#include <atomic>
#include <mutex>
#include <string>
#include <fstream>
#include <share.h>
#include "../nvse_function.hpp"
#include "../scene_adapter.hpp"
#include "../build_adapter.hpp"
#include "../controls_provider.hpp"
#include "../interaction_provider.hpp"
#include "adapter.hpp"
#include "field_device.hpp"
#include "fort_messages_save.hpp"
#include "../settlement-vr/crew.hpp"
#include "../settlement-vr/ui.hpp"
namespace {
Scripts* scripts{};FILE* logFile{};unsigned modIndex=255,fortIndex=255;
// One placement contract for native construction previews and command flags.
struct Placement {
 unsigned context=0;float radius=250;bool released=false,held=false,valid=false,initialized=false;
 ULONGLONG retryUntil=0,retryAt=0;
 int retryStage=0;
 ULONGLONG nextSupportCheck=0;
 bool hasFooting=false;
 scene::Vec point{},normal{0,0,1};
 void reset(){*this=Placement{};}
} placement;
unsigned builderQueries=0,markerQueries=0;bool placing=false;std::atomic<bool> movingPlacement{false};ULONGLONG confirmUntil=0;int confirmStage=0;
ULONGLONG markerConfirmUntil=0;
Script *browseCityPlan{}, *assignPost{}, *postName{}, *restoreDrawDuringGrip{};
char guardCaption[64]{};
bool postNeedsGripUp=false,leavingBuilderForDraw=false,wristHadFocus=false;
field_radio::WristRequest wristRequest{};
Form* postingGuard{};
std::atomic<bool> postInput{false};
Script *freeCityPlace{}, *freeCityBrowse{};
Script *getBuildMarker{},*getCommandMarker{},*getBuildRotation{},*setBuildRotation{},*buildAllowed{};
Script *previewCollision{},*setPreviewHeight{},*ensurePreview3D{};
float buildRotation=0;
std::atomic<bool> buildingMode{false},listFocus{false};int buildStage=0;float buildRange=300,playerYaw=0,playerPitch=0;
std::atomic<bool> available{false},loaded{false},selected{false},markerMode{false},gameplay{false};
std::mutex mutex;float values[2][6][2]{};ULONGLONG inputAt[2][6]{},poseAt[2]{};bool drains[2][6]{},previous[7]{};
fc_interaction::Ray poses[2]{};scene::Vec target{};Form* targetRef{};bool targetValid=false;
float distance=800;bool confirm=false,command=false;ULONGLONG polled=0,lastTick=0;
Script *getState{},*getDistance{},*getMenu{},*getPlayer{},*radio{},*options{},*markers{},*cancel{},*getWeapon{},*startWorkshop{},*getBuildRange{},*getYaw{},*getPitch{};Form* player{};
ULONGLONG physicalUntil=0;int physicalAction=-1,pendingMode=0;
void log(const char* s){if(logFile){fprintf(logFile,"%s\n",s);fflush(logFile);}}
Element call(Script* s){Element e{};if(s)scripts->call(s,nullptr,nullptr,&e,0);return e;}
double number(Script* s){auto e=call(s);double n=e.type==1?e.value.number:0;if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);return n;}
bool checkFooting(Form* preview,bool fresh,ULONGLONG now){
 if(!fresh&&now<placement.nextSupportCheck)return placement.hasFooting;
 placement.nextSupportCheck=now+80;
 enclave_adapter::supportReason="mesh";
 if(!enclave_adapter::loadFootprint(preview))return placement.hasFooting=false;
 // The Forts preview regains its collision in the review stage. Use its own
 // JIP command to exclude it only for these casts. Preserve the JIP LN
 // disable-collision bit that Forts or another owner may already have set.
 const bool enabled=(scene::field<unsigned char>(preview,0x5F)&2)==0;
 Element result{};
 if(enabled&&(!previewCollision||!scripts->call(previewCollision,nullptr,nullptr,&result,2,preview,0)))
  return placement.hasFooting=false;
 float height=0;
 if(buildStage==2&&setPreviewHeight&&enclave_adapter::floorOrigin(preview,player,height)){
  unsigned bits;memcpy(&bits,&height,sizeof(bits));
  scripts->call(setPreviewHeight,nullptr,nullptr,&result,2,preview,bits);
 }
 placement.hasFooting=enclave_adapter::groundedPreview(preview,player);
 if(enabled)scripts->call(previewCollision,nullptr,nullptr,&result,2,preview,1);
 return placement.hasFooting;
}
bool wristOwnsFieldInput(){
 if(!field_device::wristHost)return false;
 auto host=GetModuleHandleW(L"FilthyCasualNativeSettings.dll");
 if(!host)host=GetModuleHandleW(L"RobCoEyebot.dll");
 const auto owns=host?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(host,"FC_WristOwnsFieldInput")):nullptr;
 return owns&&owns();
}
bool source(Script* s,unsigned id){auto f=reinterpret_cast<Form*>(s);return available&&loaded&&modIndex<255&&f&&(f->id>>24)==modIndex&&(f->id&0xFFFFFF)==id;}
float value(int h,int c,int axis=0){return GetTickCount64()-inputAt[h][c]<250?values[h][c][axis]:0;}
#define ARGS void* params,void* data,Form* object,Form* container,Script* script,void* events,double* result,unsigned* offset
#define PASS params,data,object,container,script,events,result,offset
using Exec=bool(__cdecl*)(ARGS);using Extract=bool(__cdecl*)(void*,void*,unsigned*,Script*,void*,...);
struct Command{const char*name,*shortName;unsigned opcode;const char*help;unsigned short parent,count;void*params;Exec execute;void*parse;void*eval;unsigned flags;};
struct Table{unsigned version;void*start,*end,*opcode;const Command*(__cdecl*byName)(const char*);};
static_assert(sizeof(Command)==0x28);Table* table{};Exec originals[8]{};
bool canReadFortMessages(){
 const auto device=GetModuleHandleW(L"FilthyCasualNativeSettings.dll");
 const auto settlement=GetModuleHandleW(L"FilthyCasualSettlements.dll");
 const auto host=device?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(device,"FC_WristWorkshopHostReady")):nullptr;
 const auto desk=settlement?reinterpret_cast<bool(__cdecl*)(int)>(GetProcAddress(settlement,"FC_SettlementDesk")):nullptr;
 return fort_messages::save::ready()&&host&&host()&&desk&&desk(0);
}
void traceFortMenu(const char* action,unsigned source,unsigned subject){
 static const bool tracing=GetEnvironmentVariableA("SEATED_TEST_DIR",nullptr,0)!=0;
 if(tracing){char line[144];sprintf_s(line,"Forts %s source=%08X subject=%08X queued=%zu",action,source,subject,fort_messages::inbox.messages.size());log(line);}
}
Script* destinationMask=nullptr;
int markerDestinations(Form* message,Script* script){
 if(!source(script,0x25C14)||!destinationMask||!message||
    message->id!=((modIndex<<24)|0x2A781))return -1;
 auto e=call(destinationMask);
 if(e.type!=1||!(e.value.number>=0&&e.value.number<=31))return -1;
 const int mask=int(e.value.number);
 if(GetEnvironmentVariableA("SEATED_TEST_DIR",nullptr,0)){char detail[80];sprintf_s(detail,"Command destination flags %02X",mask);log(detail);}
 return mask;
}
template<int I> bool __cdecl query(ARGS){unsigned start=*offset;
 auto scriptForm=reinterpret_cast<Form*>(script);
 const unsigned localScript=scriptForm?scriptForm->id&0xFFFFFF:0;
 const bool commandPage=modIndex<255&&scriptForm&&(scriptForm->id>>24)==modIndex&&(localScript==0x25C14||localScript==0x25C0D||localScript==0x25EF8||localScript==0x26BE4||(field_device::wristHost&&localScript==0x0EB5));
 const bool deviceScript=available&&loaded&&(commandPage||(field_device::enabled&&!field_device::wristHost&&buildingMode&&scriptForm&&(scriptForm->id>>24)==fortIndex));
 if constexpr(I==5||I==6||I==7){
  const bool fortCaller=available&&loaded&&fortIndex<255&&scriptForm&&(scriptForm->id>>24)==fortIndex;
  if constexpr(I==6){if(available&&loaded&&scriptForm&&fort_messages::inbox.poll(scriptForm->id,field_menus::ownerObject(object),*result))return true;}
  if constexpr(I==5){if(available&&loaded&&fortIndex<255&&scriptForm&&canReadFortMessages()){
   Form* msg=nullptr;float arguments[9]{};auto parsed=*offset;
   const bool decoded=reinterpret_cast<Extract>(scripts->extract)(params,data,&parsed,script,events,&msg,&arguments[0],&arguments[1],&arguments[2],&arguments[3],&arguments[4],&arguments[5],&arguments[6],&arguments[7],&arguments[8]);
   // Both Enclave startup notices are authored by J3XVertibirdAiQuestScript.
   // Every other Enclave record retains its normal presentation and conditions.
   const bool commandStartup=decoded&&msg&&modIndex<255&&(msg->id>>24)==modIndex
    &&source(script,0xF73A)&&((msg->id&0xFFFFFF)==0x290A1||(msg->id&0xFFFFFF)==0x290A2);
   if(decoded&&msg&&((msg->id>>24)==fortIndex||commandStartup)&&field_menus::captureFort(msg,script,object,arguments)){
    traceFortMenu("record queued",scriptForm->id,msg->id);*offset=parsed;*result=1;return true;
   }
  }}
  if constexpr(I==7){if(fortCaller&&canReadFortMessages()&&scripts->extractFormat){
   using Format=bool(__cdecl*)(unsigned,char*,void*,void*,unsigned*,Script*,void*,unsigned,...);
   static const unsigned count=table->byName("MessageBoxEx")->count;
   char formatted[0x4000]{};auto parsed=*offset;
   if(reinterpret_cast<Format>(scripts->extractFormat)(0,formatted,params,data,&parsed,script,events,count)&&field_menus::captureFortBox(formatted,script,object)){
    traceFortMenu("formatted box queued",scriptForm->id,field_menus::ownerObject(object));*offset=parsed;*result=0;return true;
   }
  }}
 }
 if constexpr(I==5){if(deviceScript){Form* msg=nullptr;float arguments[9]{};log("Device ShowMessage intercepted");unsigned parsed=*offset;
  if(reinterpret_cast<Extract>(scripts->extract)(params,data,&parsed,script,events,&msg,&arguments[0],&arguments[1],&arguments[2],&arguments[3],&arguments[4],&arguments[5],&arguments[6],&arguments[7],&arguments[8])&&msg&&field_menus::capture(msg,script,markerDestinations(msg,script))){*offset=parsed;*result=1;if(commandPage)selected=true;return true;}
 }}
 if constexpr(I==6){if(deviceScript&&field_menus::current.owner==scriptForm->id){*result=field_menus::current.pending;field_menus::current.pending=-1;return true;}}
 if constexpr(I==5){if(deviceScript){char detail[100];sprintf_s(detail,"ShowMessage fallback device=%d captureReason=%d",int(deviceScript),field_menus::reason);log(detail);}}
 bool ok=originals[I](PASS);if(!ok||!gameplay||(!selected&&!buildingMode))return ok;
 auto sf=reinterpret_cast<Form*>(script);bool builder=buildingMode&&buildStage==2&&sf&&(sf->id>>24)==fortIndex&&(sf->id&0xFFFFFF)==0x10AF;
 bool marker=source(script,0x1BF1D),soldier=source(script,0x26BE4);if(!marker&&!soldier&&!builder)return ok;
 unsigned arg=0;if(I<4&&!reinterpret_cast<Extract>(scripts->extract)(params,data,&start,script,events,&arg))return ok;
 if(I==2||I==3){if(arg>='a'&&arg<='z')arg-=32;}
 if(builder&&I==2)++builderQueries;if(marker&&I==2)++markerQueries;
 if(I==0){if(soldier)*result=command?1:0;else if(arg==264||arg==265)*result=0;}
 if(I==1&&marker&&arg==5)*result=confirm&&targetValid?1:0;
 // The upstream marker formula adds sin/cos * distance and a fixed +100 Z.
 // Translate only this script's input queries so it places its own marker at
 // the tracked ray hit. Never move the actual player or replace the script.
 const bool hasPreview=placing&&placement.context&&placement.initialized;
 if(I==2&&marker&&object==player&&hasPreview){if(arg=='X')*result=target.x;else if(arg=='Y')*result=target.y-float(number(getDistance));else if(arg=='Z')*result=target.z-100;}
 if(I==3&&marker&&object==player&&hasPreview)*result=0;
 if(I==2&&builder&&object==player&&hasPreview){
  float yaw=playerYaw*.01745329252f,pitch=playerPitch*.01745329252f;
  if(arg=='X')*result=target.x-std::sin(yaw)*buildRange;
  else if(arg=='Y')*result=target.y-std::cos(yaw)*buildRange;
  else if(arg=='Z'){
   // Forts continuously repositions the preview. Feed it the height of the
   // mesh origin so the visible base stays on the selected surface.
   const auto& foot=enclave_adapter::footprint;
   float baseHeight=0;
   if(foot.valid&&foot.id==placement.context&&foot.root==scene::root(foot.ref))
    baseHeight=foot.lo.z*scene::world(foot.root).scale;
   *result=target.z-baseHeight+std::sin(pitch)*buildRange-75;
  }
 }
 if(I==4&&soldier){*result=0;*reinterpret_cast<unsigned*>(result)=targetRef?targetRef->id:0;}
 return ok;
}
bool install(){const char* names[]={"IsKeyPressed","IsControlPressed","GetPos","GetAngle","GetCrosshairRef","ShowMessage","GetButtonPressed","MessageBoxEx"};Exec repl[]={query<0>,query<1>,query<2>,query<3>,query<4>,query<5>,query<6>,query<7>};Command* slots[8]{};DWORD old[8]{};
 for(int i=0;i<8;i++){slots[i]=const_cast<Command*>(table->byName(names[i]));if(!slots[i]||!slots[i]->execute)return false;}
 int n=0;for(;n<8;n++)if(!VirtualProtect(slots[n],sizeof(Command),PAGE_READWRITE,&old[n]))break;
 if(n<8){for(int i=0;i<n;i++){DWORD v;VirtualProtect(slots[i],sizeof(Command),old[i],&v);}return false;}
 for(int i=0;i<8;i++){originals[i]=slots[i]->execute;slots[i]->execute=repl[i];DWORD v;VirtualProtect(slots[i],sizeof(Command),old[i],&v);}return true;
}
void selectGuard(Form* guard){
 postingGuard=guard;postInput=guard!=nullptr;guardCaption[0]=0;
 const float radius=placement.radius;
 placement.reset();placement.radius=radius;field_device::hitValid=false;
 if(!guard)return;
 Element name{};
 scripts->call(postName,nullptr,nullptr,&name,1,guard);
 strncpy_s(guardCaption,name.type==3&&name.value.string?name.value.string:"Fort guard",_TRUNCATE);
 if(name.type==3&&name.value.string)build_adapter::freeGameString(name.value.string);
}
void nextGuard(bool backwards){
 Element next{};scripts->call(assignPost,nullptr,nullptr,&next,5,postingGuard,backwards?4:3,0,0,0);
 selectGuard(next.type==2?next.value.form:nullptr);
}
void reset(){listFocus=false;wristRequest={};wristHadFocus=leavingBuilderForDraw=false;postingGuard=nullptr;postInput=false;field_menus::reset();placement.reset();placing=false;confirmUntil=0;confirmStage=0;markerConfirmUntil=0;builderQueries=markerQueries=0;field_device::reset();physicalUntil=0;physicalAction=-1;pendingMode=0;selected=false;markerMode=false;gameplay=false;confirm=command=targetValid=false;targetRef=nullptr;player=nullptr;lastTick=0;
 std::lock_guard<std::mutex> guard(mutex);memset(values,0,sizeof(values));memset(inputAt,0,sizeof(inputAt));memset(poses,0,sizeof(poses));memset(previous,0,sizeof(previous));}
void tick(){auto now=GetTickCount64();if(now-polled<16)return;polled=now;
 auto e=call(getPlayer);player=e.type==2?e.value.form:nullptr;gameplay=player&&number(getMenu)==0;
 auto settlement=GetModuleHandleW(L"FilthyCasualSettlements.dll");
 auto read=settlement?reinterpret_cast<settlement_ui::Snapshot>(GetProcAddress(settlement,"FC_SettlementUI")):nullptr;
 auto action=settlement?reinterpret_cast<void(__cdecl*)(int,bool)>(GetProcAddress(settlement,"FC_SettlementAction")):nullptr;
 settlement_ui::State city;bool building=fortIndex<255&&read&&read(&city,sizeof(city))&&city.mode==1;const bool wasBuilding=buildingMode.exchange(building);buildStage=city.stage;
 // Kupo decides the holster, weapon and draw hand from the original squeeze.
 // Once a weapon is out, hold Forts' own Back action until it exits the
 // preview/review. Restoring it to the holster does not reopen either tool.
 const bool weaponDrawn=gameplay&&number(getWeapon)!=0;
 if(building&&weaponDrawn)leavingBuilderForDraw=true;
 if(!building&&gameplay)leavingBuilderForDraw=false;
 if((leavingBuilderForDraw&&building)||(weaponDrawn&&postingGuard)){
  if(postingGuard)selectGuard(nullptr);
  placement.reset();movingPlacement=placing=false;confirm=command=targetValid=false;
  confirmUntil=markerConfirmUntil=0;physicalAction=-1;physicalUntil=0;
  field_device::hitValid=false;field_device::tick(player,0,gameplay,weaponDrawn);
  if(building&&action)action(1,true);
  lastTick=now;return;
 }
 if(building&&!wasBuilding&&!field_device::wristHost){
  const auto host=GetModuleHandleW(L"FilthyCasualNativeSettings.dll");
  const auto ready=host?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(host,"FC_WristWorkshopHostReady")):nullptr;
  if(ready&&ready())field_device::wristHost=true;
 }
 int touch=field_device::event.exchange(-1);
 if(touch>=306&&touch<=311&&building){physicalAction=touch-300;physicalUntil=now+180;touch=-1;}
 if(touch==110){field_screen::page=1-field_screen::page;touch=-1;}
 if(touch>=200&&touch<212){field_menus::choose(touch-200);touch=-1;}
 if(touch==5&&building&&field_screen::page&&!field_menus::current.open){field_screen::page=0;touch=-1;}
 if(touch==5&&field_menus::current.open){field_menus::back();touch=-1;}
 if(touch>=0){
  if(touch==0||touch==2){if(building){physicalAction=1;physicalUntil=now+1600;pendingMode=touch;}else{if(touch==0)number(cancel);selected=touch==2;}}
  else if(touch==1&&!building){number(cancel);selected=false;number(startWorkshop);}
  else if(touch==3){if(building){physicalAction=0;physicalUntil=now+180;}else {physicalAction=0;physicalUntil=now+180;}}
  else if(touch==4){if(building){physicalAction=2;physicalUntil=now+180;}else number(radio);}
  else if(touch==6&&!building)number(markers);
  else if(touch>=100&&building){physicalAction=touch==100?4:touch==101?5:touch==102?2:3;physicalUntil=now+180;}
  else if(touch==5){if(building){physicalAction=1;physicalUntil=now+1600;}else{number(cancel);selected=false;}}
 }
 if(now>=physicalUntil)physicalAction=-1;
 if(!building&&pendingMode){selected=pendingMode==2;pendingMode=0;}
 if(building||modIndex==255)selected=false;
 if(weaponDrawn)selected=false;
 if(postingGuard&&building)selectGuard(nullptr);
 field_device::tick(player,(building||postingGuard)?1:(selected?2:0),gameplay,weaponDrawn);
 // A missing quest or failed script read must never count as a valid
 // zero. Preserve wrist ownership until a real menu completion.
 Element sample{};
 const bool ok=getState&&scripts->call(getState,nullptr,nullptr,&sample,0);
 const bool valid=ok&&sample.type==1&&std::isfinite(sample.value.number)&&sample.value.number>=0&&sample.value.number<=15&&
                  sample.value.number==int(sample.value.number);
 const int state=valid?int(sample.value.number):-1;
 if(sample.type==3&&sample.value.string)build_adapter::freeGameString(sample.value.string);
 const bool marking=valid?(state&1)!=0:markerMode.load();
 markerMode=marking;
 if(valid&&state)selected=true;
 // The live radio used the right trigger and grip to *open* the wrist.
 // Release them when the chosen order completes, so a second request can
 // start. Never drop an active marker or a direct apparel command.
 if(wristRequest.ended(state)){
  selected=false;confirm=command=false;markerConfirmUntil=0;
  log("Wrist order complete, native input restored");
 }
 {static int old=-999;int diagnostic=state+100*int(gameplay.load())+1000*int(selected.load());if(old!=diagnostic){char msg[160];sprintf_s(msg,"state=%d gameplay=%d selected=%d player=%p",state,int(gameplay.load()),int(selected.load()),player);log(msg);old=diagnostic;}}
 if(building&&(field_device::wristHost||field_screen::live)){
  auto pointer=reinterpret_cast<settlement_ui::Pointer>(GetProcAddress(settlement,"FC_SettlementPointer"));
  if(pointer)pointer(-1,-1,true);
 }
 listFocus=field_menus::current.open&&!field_device::wristHost;
 if(wristOwnsFieldInput()){
  confirm=command=false;confirmUntil=markerConfirmUntil=placement.retryUntil=0;physicalUntil=0;physicalAction=-1;
  if(building&&action)action(0,false);
  // Earlier providers can zero a held select while the wrist owns it.
  // Resample the first raw frame on return before detecting any new edge.
  wristHadFocus=true;
  lastTick=now;return;
 }
 if(!gameplay||(!selected&&!building&&!postingGuard)){placement.reset();placing=false;confirm=command=targetValid=false;targetRef=nullptr;lastTick=now;return;}
 float dt=lastTick?std::clamp(float(now-lastTick)*.001f,0.f,.05f):0;lastTick=now;
 fc_interaction::Ray ray{};float trigger=0,grip=0,x=0,y=0;bool press[7]{},previousPiece=false,categoryHeld=false;
 {std::lock_guard<std::mutex> guard(mutex);previousPiece=value(0,1)>.55f;categoryHeld=value(0,0)>.55f;if(now-poseAt[1]<250)ray=poses[1];trigger=value(1,0);grip=value(1,1);x=value(1,4);y=value(1,4,1);
  bool buttons[]={value(1,2)>.55f,value(1,3)>.55f,value(0,2)>.55f,value(0,3)>.55f,value(1,5)>.55f,value(1,0)>.65f,value(0,0)>.65f};
  for(int i=0;i<7;i++){press[i]=!wristHadFocus&&buttons[i]&&!previous[i];previous[i]=buttons[i];}
  wristHadFocus=false;}
 if(building&&field_device::enabled&&gameplay&&(grip>.55f||previousPiece))number(restoreDrawDuringGrip);
 field_device::triggerDown=trigger>.65f;
 if((press[5]||press[0])&&field_device::hovered>=0)field_device::event=field_device::hovered.load();
 buildRange=building?float(number(getBuildRange)):300;playerYaw=float(number(getYaw));playerPitch=float(number(getPitch));
 const bool reviewing=building&&buildStage==5;
 placing=postingGuard||marking||(building&&buildStage==2)||reviewing;
 Form* preview=nullptr;
 if(postingGuard)preview=postingGuard;
 else if(placing){auto ref=call(building?getBuildMarker:getCommandMarker);if(ref.type==2)preview=ref.value.form;}
 const unsigned context=preview?preview->id:0;
 if(building&&buildStage==2&&preview&&!scene::root(preview)&&ensurePreview3D){
  static ULONGLONG last3d=0;
  if(now-last3d>=1000){last3d=now;Element r{};scripts->call(ensurePreview3D,nullptr,nullptr,&r,1,preview);}
 }
 if(context!=placement.context){
  const float radius=placement.context&&context?placement.radius:Placement{}.radius;
  placement.reset();placement.context=context;placement.radius=radius;enclave_adapter::footprint={};
  confirmUntil=markerConfirmUntil=0;
  if(building&&preview)buildRotation=float(number(getBuildRotation));
 }
 bool held=grip>.65f&&(placement.held||field_device::hovered<0);
 if(postingGuard&&postNeedsGripUp){held=false;if(grip<=.5f)postNeedsGripUp=false;}
 // Point freely until a deliberate grip release parks the preview.
 const bool worldAim=placing&&!reviewing&&!field_menus::current.open&&field_screen::page==0&&field_device::hovered<0;
 const bool pending=now<confirmUntil||now<markerConfirmUntil||now<placement.retryUntil;
 const bool follow=worldAim&&!pending&&(held||(!placement.held&&!placement.released));
 const bool moving=follow&&held;
 movingPlacement=follow;
 if(placing&&moving&&std::abs(y)>.2f)placement.radius=std::clamp(placement.radius+y*std::max(220.f,placement.radius*.65f)*dt,35.f,8000.f);
 distance=placing?placement.radius:800.f;
 if(building&&moving&&std::abs(x)>.2f){buildRotation+=x*50*dt;Element result;unsigned bits;memcpy(&bits,&buildRotation,4);scripts->call(setBuildRotation,nullptr,nullptr,&result,1,bits);}
 targetRef=nullptr;targetValid=false;field_device::hitValid=false;
 if(ray.valid&&(!field_device::enabled||field_device::valid)){scene::Vec a{ray.origin[0],ray.origin[1],ray.origin[2]},b{a.x+ray.direction[0],a.y+ray.direction[1],a.z+ray.direction[2]};
  auto from=enclave_adapter::world(a),one=enclave_adapter::world(b);auto direction=one-from;float len=scene::distance(direction,{});
  if(len>1){direction=direction*(1/len);
   // The visible probe is authoritative once its anatomical mount is ready.
   if(field_device::valid){from=field_device::debugEmitter;direction=field_device::aimDirection;}
   // Trace the barrel for both live and parked previews. Its length stops at the
   // first visible surface; floor projection moves only the placement marker.
   const auto aim=from+direction*distance;
   auto visiblePoint=aim;scene::Vec surfaceNormal{0,0,1};Form* hitRef=nullptr;
   const bool hit=enclave_adapter::ray(from,visiblePoint,surfaceNormal,hitRef,player,preview);
   field_device::beamReach=hit?scene::distance(from,visiblePoint):distance;
   if(placing){
    if(follow||(!placement.initialized&&worldAim)){
     auto surface=visiblePoint;
     placement.normal=surfaceNormal;
     const float minimumUp=building?.82f:.5f;
     bool supported=hit&&placement.normal.z>=minimumUp;
     if(!supported){
      // At a wall, search on the near side for footing. The ground behind
      // the wall is hidden from the pointer and cannot support this placement.
      const auto foot=hit?visiblePoint-direction*3.f:aim;
      surface=foot+scene::Vec{0,0,-300};
      supported=enclave_adapter::ray(foot+scene::Vec{0,0,5},surface,placement.normal,hitRef,player,preview)
                && placement.normal.z>=minimumUp;
     }
     placement.point=supported?surface:visiblePoint;
     placement.valid=preview&&supported;
     placement.initialized=true;
    }
    if(placement.held&&!held)placement.released=placement.valid;
    if(held)placement.released=false;
    placement.held=held;
    target=placement.point;targetValid=placement.valid;
    if(building){
     if(!targetValid)enclave_adapter::supportReason="ray";
     else if(number(buildAllowed)!=1){targetValid=false;enclave_adapter::supportReason="native-red";}
     else{
      const bool committing=press[0]||press[5]||physicalAction==0||placement.retryUntil||confirmUntil;
      targetValid=checkFooting(preview,committing,now);
     }
    }
    field_device::hitNormal=placement.normal;
   }else{
    target=visiblePoint;targetRef=hitRef;targetValid=hit;
    if(targetValid)target=target+surfaceNormal*1.5f;field_device::hitNormal=surfaceNormal;
   }
   field_device::hit=target;field_device::hitValid=targetValid;
  }
 }else{placement.held=false;}
 // Release only freezes. A (or the physical PLACE button) is the explicit
 // commit, with native WF's second confirmation and material checks retained.
 const bool cyclePiece=building&&placing&&!reviewing&&!pending&&(press[2]!=press[3])&&!press[1]&&!field_menus::current.open&&field_screen::page==0;
 bool placePress=!cyclePiece&&!field_menus::current.open&&field_screen::page==0&&((field_device::hovered<0&&(press[0]||press[5]))||(physicalAction==0&&now<physicalUntil));
 bool canPlace=targetValid&&!held&&!press[1];
 // Queue an explicit click through the original one-second debounce. End
 // on the FIRST stage transition so one click cannot confirm twice.
 if(buildStage!=confirmStage||!canPlace)confirmUntil=0;
 if(!canPlace&&physicalAction==0){physicalAction=-1;physicalUntil=0;placePress=false;}
 if(cyclePiece||!canPlace||press[1]||field_menus::current.open||field_screen::page!=0||buildStage!=placement.retryStage||now>=placement.retryUntil)
  placement.retryUntil=0;
 const bool retry=placement.retryUntil&&now>=placement.retryAt;
 if(building&&placing&&canPlace&&!press[1]&&(placePress||retry)&&!confirmUntil){
  if(physicalAction==0){physicalAction=-1;physicalUntil=0;}
  const auto handled=freeCityPlace?call(freeCityPlace):Element{};
  if(handled.type==1&&handled.value.number==2){
   if(!placement.retryUntil){placement.retryStage=buildStage;placement.retryUntil=now+1800;}
   placement.retryAt=now+80;
  }else{
   placement.retryUntil=0;
   if(handled.type==2&&handled.value.form){placement.released=false;}
   else if(handled.type==1&&handled.value.number==1)placement.released=false;
   else{confirmStage=buildStage;confirmUntil=now+1800;}
  }
 }
 if(postingGuard){
  if(press[1])selectGuard(nullptr);
  else if(press[2]!=press[3]){nextGuard(press[2]);postNeedsGripUp=grip>.5f;}
  else if(canPlace&&placePress){
   auto bits=[](float value){unsigned raw;memcpy(&raw,&value,sizeof(raw));return raw;};
   Element accepted{};
   scripts->call(assignPost,nullptr,nullptr,&accepted,5,postingGuard,1,bits(target.x),bits(target.y),bits(target.z));
   if(accepted.type==1&&accepted.value.number==1){log("Company guard post committed");
    Element next{};scripts->call(assignPost,nullptr,nullptr,&next,5,postingGuard,5,0,0,0);
    selectGuard(next.type==2?next.value.form:nullptr);}
  }
  confirm=command=false;
  return;
 }
 if(marking&&canPlace&&placePress)markerConfirmUntil=now+800;
 if(!marking)markerConfirmUntil=0;
 if(field_screen::page==1&&field_device::hovered==311&&(trigger>.65f||value(1,2)>.55f)){physicalAction=11;physicalUntil=now+80;}
 // X and Y browse independently of locomotion and turning.
 if(cyclePiece){
  placement.released=false;
  const bool itemAxis=!categoryHeld;
  const int step=press[2]?-1:1;
  Element handled{};
  if(placing&&freeCityBrowse)
   scripts->call(freeCityBrowse,nullptr,nullptr,&handled,1,itemAxis?(previousPiece?step*25:step):step*2);
  if((handled.type!=1||handled.value.number==0)&&itemAxis&&placing&&browseCityPlan)
   scripts->call(browseCityPlan,nullptr,nullptr,&handled,1,step);
  if(handled.type!=1||handled.value.number==0){
   physicalAction=itemAxis?(step<0?4:5):(step<0?2:3);
   physicalUntil=now+100;
  }
 }
 if(action){if(physicalAction>=1)action(physicalAction,now<physicalUntil);else action(0,building&&now<confirmUntil);}
 confirm=marking&&canPlace&&now<markerConfirmUntil;
 command=!building&&field_device::hovered<0&&!marking&&targetValid&&trigger>.65f;
 if(field_menus::current.open&&!field_device::wristHost){
  static ULONGLONG nextScroll=0;if(std::abs(y)>.55f&&now>nextScroll){field_menus::current.selected=std::clamp(field_menus::current.selected+(y<0?1:-1),0,field_menus::current.count-1);nextScroll=now+250;}
  if((press[0]||press[5])&&field_device::hovered<0)field_menus::choose(field_menus::current.selected);
  if(press[1])field_menus::back();press[0]=press[1]=press[5]=false;confirm=command=false;
 }
 if(building&&press[1]&&field_screen::page){field_screen::page=0;press[1]=false;}
 if(building&&press[1]){confirmUntil=0;physicalAction=1;physicalUntil=now+1600;}
 if(!building&&press[1]){
  markerConfirmUntil=0;number(cancel);selected=false;confirm=command=false;wristRequest={};
  if(modIndex<255&&(field_menus::current.owner>>24)==modIndex)field_menus::reset();
  log("Command mode cancelled, native input restored");
 }
 else if(!building&&!field_device::wristHost&&!marking&&press[2])number(radio);
 else if(!building&&!field_device::wristHost&&!marking&&press[3])number(options);
 else if(!building&&!field_device::wristHost&&!marking&&press[4])number(markers);
 field_screen::pending=building?now<confirmUntil:now<markerConfirmUntil;
 field_screen::paint(building?1:2,city,distance,follow,placement.released,targetValid);
 char dir[MAX_PATH]{};if(GetEnvironmentVariableA("SEATED_TEST_DIR",dir,MAX_PATH)){
  static ULONGLONG diagnosticAt=0;if(now-diagnosticAt<100)return;diagnosticAt=now;
  std::ofstream f(std::string(dir)+"\\enclave-state.tmp");f<<"{\"stage\":"<<buildStage<<",\"builderQueries\":"<<builderQueries<<",\"markerQueries\":"<<markerQueries<<",\"screen\":"<<field_screen::live<<",\"screenReason\":"<<field_screen::reason<<",\"screenFormat\":"<<field_screen::format<<",\"deviceMenu\":"<<field_menus::current.open<<",\"message\":"<<field_menus::current.id<<",\"options\":"<<field_menus::current.count<<",\"held\":"<<placement.held<<",\"released\":"<<placement.released<<",\"available\":true,\"selected\":"<<int(selected.load())<<",\"marker\":"<<int(markerMode.load())<<",\"valid\":"<<targetValid<<",\"distance\":"<<distance<<",\"targetRef\":"<<(targetRef?targetRef->id:0)<<",\"point\":["<<target.x<<","<<target.y<<","<<target.z<<"]";
  auto tracking=[](scene::Vec pt){auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();scene::Vec out{};if(!b)return out;const bool v120=build_adapter::inventory120!=nullptr;auto manager=reinterpret_cast<void*(__cdecl*)()>(b+(v120?ttr_field::get().manager:0x141CDu))();if(manager)reinterpret_cast<scene::Vec*(__thiscall*)(void*,scene::Vec*,const scene::Vec*)>(b+(v120?ttr_field::get().trackingPoint:0x711040u))(manager,&out,&pt);return out;};
  auto vec=[&](scene::Vec v){f<<"["<<v.x<<","<<v.y<<","<<v.z<<"]";};
  if(building&&preview){
   f<<",\"supportReason\":\""<<enclave_adapter::supportReason<<"\",\"footMin\":";
   vec(enclave_adapter::footprint.lo);
   f<<",\"refPosition\":";vec(scene::field<scene::Vec>(preview,0x30));
   f<<",\"refAngles\":";vec(scene::field<scene::Vec>(preview,0x24));
   auto baseForm=scene::field<Form*>(preview,0x20);
   f<<",\"previewId\":"<<preview->id<<",\"previewBase\":"<<(baseForm?baseForm->id:0)<<",\"previewFlags\":"<<scene::field<unsigned>(preview,8);
   if(auto node=scene::root(preview)){f<<",\"markerPosition\":";vec(scene::world(node).p);}
  }
  f<<",\"hovered\":"<<field_device::hovered.load()<<",\"page\":"<<field_screen::page<<",\"emitter\":";vec(tracking(field_device::debugEmitter));
  f<<",\"screenCorners\":[";for(int i=0;i<3;i++){if(i)f<<",";vec(tracking(field_device::debugScreen[i]));}f<<"]";
  f<<",\"aimTracking\":";auto origin=tracking(field_device::debugEmitter);vec(tracking(field_device::debugEmitter+field_device::aimDirection*70)-origin);
  if(field_device::valid&&field_device::beamNode&&field_device::probeNode){
   const auto optical=scene::world(field_device::beamNode),gun=scene::world(field_device::muzzleNode?field_device::muzzleNode:field_device::probeNode);
   f<<",\"renderedBeamAxis\":";vec(field_device::unit(scene::rotate(optical,{0,0,1})));
   f<<",\"renderedBarrelAxis\":";vec(field_device::unit(scene::rotate(gun,{0,1,0})));
   f<<",\"muzzleGap\":"<<scene::distance(optical.p,field_device::debugEmitter);
  }
  f<<",\"rigAnchorIsActor\":"<<(field_device::scenePin.anchor==field_device::rig?1:0);
  f<<",\"rigAnchor\":\""<<scene::name(field_device::scenePin.anchor)<<"\"}";
  f.close();MoveFileExA((std::string(dir)+"\\enclave-state.tmp").c_str(),(std::string(dir)+"\\enclave-state.json").c_str(),MOVEFILE_REPLACE_EXISTING);
 }
}
unsigned featureMaster(const char* feature,const char* query){
 if(!fc_feature_client::enabled(feature))return 255;
 auto result=call(scripts->expression(query));
 return result.type==1&&result.value.number>=0&&result.value.number<255?unsigned(result.value.number):255;
}
void prepareCommand(){
 modIndex=featureMaster("Command","GetModIndex \"EnclaveCommanderNV.esm\"");
 if(modIndex==255)return;
 // Enclave Commander radio message 02A781 uses GetQuestVariable on
 // J3XVertibirdMarkerQuest variables 24 through 28, each equal to 1.
 destinationMask=scripts->expression(
     "(J3XVertibirdMarkerQuest.iMarkerRedInGame == 1) + "
     "2 * (J3XVertibirdMarkerQuest.iMarkerBlueInGame == 1) + "
     "4 * (J3XVertibirdMarkerQuest.iMarkerGreenInGame == 1) + "
     "8 * (J3XVertibirdMarkerQuest.iMarkerBlackInGame == 1) + "
     "16 * (J3XVertibirdMarkerQuest.iMarkerYellowInGame == 1)");
 getCommandMarker=scripts->expression("J3XVertibirdMarkerQuest.activemarker");
 getDistance=scripts->expression("J3XVertibirdMarkerQuest.distance");
 getState=scripts->compile("begin function {}\nSetFunctionValue ((J3XVertibirdMarkerQuest.activemarker != 0) + 2 * (GetQuestRunning J3XRadioMenu) + 4 * (GetQuestRunning J3XMarkerMoveMenu) + 8 * (GetQuestRunning J3XOPMenu))\nend");
 radio=scripts->compile("begin function {}\nResetQuest J3XRadioMenu\nStartQuest J3XRadioMenu\nend");
 options=scripts->compile("begin function {}\nResetQuest J3XOPMenu\nStartQuest J3XOPMenu\nend");
 markers=scripts->compile("begin function {}\nResetQuest J3XMarkerMoveMenu\nStartQuest J3XMarkerMoveMenu\nend");
 cancel=scripts->compile("ref marker\nbegin function {}\nStopQuest J3XRadioMenu\nStopQuest J3XMarkerMoveMenu\nStopQuest J3XOPMenu\nset J3XVertibirdAIQuest.iDisableKeyPress to 0\nlet marker := J3XVertibirdMarkerQuest.activemarker\nif marker\nmarker.Disable\nset J3XVertibirdMarkerQuest.activemarker to 0\nEnablePlayerControls 0 0 0 1\nendif\nset J3XVertibirdMarkerQuest.birdtype to 0\nset J3XSoldierCommandQuest.fix to 1\nend");
 if(!getCommandMarker||!getDistance||!getState||!radio||!options||!markers||!cancel){
  log("Enclave scripts unavailable; troop command inactive");modIndex=255;
 }
}
void prepareWorkshop(){
 fortIndex=featureMaster("Workshop","GetModIndex \"Wasteland Forts.esm\"");
 if(fortIndex==255)return;
 auto company=call(scripts->expression("GetFormFromMod \"Filthy Casual Faction Company.esp\" \"000810\""));
 if(company.type==2&&company.value.form){
  postName=scripts->compile("ref guard\nbegin function {guard}\nSetFunctionValue (guard.LNGetName)\nend");
  if(postName)assignPost=fc::nvse::loadFunction(*scripts,"Forts/GuardPost");
 }
 // Forts disables Fighting during its preview. Open only that control while
 // a physical grip is held, so TTR can accept a draw using its own holsters.
 restoreDrawDuringGrip=scripts->compile("begin function {}\nif GetPlayerControlsDisabled 0 0 1 0 0 0 0\nEnablePlayerControls 0 0 1 0 0 0 0\nendif\nend");
 getBuildMarker=scripts->expression("aaaObjectPlaceingQuest.Activemarker");
 buildAllowed=scripts->expression("aaaObjectPlaceingQuest.sDoonce == 0");
 previewCollision=scripts->compile("ref marker\nint enabled\nbegin function {marker,enabled}\nmarker.ToggleObjectCollision enabled\nend");
 setPreviewHeight=scripts->compile("ref marker\nfloat height\nbegin function {marker,height}\nmarker.SetPos Z height\nend");
 ensurePreview3D=scripts->compile("ref marker\nbegin function {marker}\nmarker.MoveTo player 0 180 0\nmarker.Update3D\nend");
 getBuildRange=scripts->expression("aaaObjectPlaceingQuest.Distance");
 setBuildRotation=scripts->compile("float value\nbegin function {value}\nset aaaObjectPlaceingQuest.activemarkerZAPFaceing to value\nend");
 getBuildRotation=scripts->expression("aaaObjectPlaceingQuest.activemarkerZAPFaceing");
 startWorkshop=fc::nvse::loadFunction(*scripts,"Forts/OpenCatalog");
 {
  const auto cityIndex=number(scripts->expression("GetModIndex \"Filthy City Plans.esp\""));
  if(cityIndex>=0&&cityIndex<255){
   browseCityPlan=fc::nvse::loadFunction(*scripts,"City/Browse");
   auto palette=call(scripts->expression("GetFormFromMod \"Filthy City Plans.esp\" \"000A10\""));
   if(palette.type==2&&palette.value.form){
    freeCityPlace=fc::nvse::loadFunction(*scripts,"City/FreePlace");
    freeCityBrowse=fc::nvse::loadFunction(*scripts,"City/FreeCatalog");
   }
  }
 }
 if(!getBuildMarker||!getBuildRange||!getBuildRotation||!setBuildRotation||!startWorkshop){
  log("Forts scripts unavailable; workshop pointer inactive");fortIndex=255;
 }
}
void message(Message* m){
 if(m->type==PreLoadGame||m->type==NewGame||m->type==ExitMenu||m->type==ExitGame)fort_messages::inbox={};
 if(m->type==DeferredInit){
 prepareCommand();prepareWorkshop();
 if(fortIndex==255&&modIndex==255)return;
 fort_messages::save::prepare(*scripts);
 getMenu=scripts->expression("MenuMode");getPlayer=scripts->expression("player");
 getYaw=scripts->expression("player.GetAngle Z");getPitch=scripts->expression("player.GetAngle X");
 getWeapon=scripts->expression("player.IsWeaponOut");
 available=getMenu&&getPlayer&&getYaw&&getPitch&&getWeapon&&field_device::init(scripts)&&install();
 log(available?"Native field tool ready":"REFUSED incomplete field tool contracts");
 }if(m->type==PostLoadGame||m->type==NewGame){reset();loaded=m->type==NewGame||m->data!=nullptr;}
 if(m->type==PostLoadGame&&loaded&&fort_messages::save::ready()&&!fort_messages::save::restore(*scripts,fort_messages::inbox,build_adapter::freeGameString))log("Mod message save data unavailable");
 if(m->type==SaveGame&&loaded&&fort_messages::save::ready()&&!fort_messages::save::store(*scripts,fort_messages::inbox))log("Mod message save failed");
 if(m->type==PreLoadGame||m->type==ExitMenu||m->type==ExitGame){loaded=false;reset();}
 if(m->type==MainLoop&&loaded&&available){tick();}}
unsigned __cdecl input(const char* name,int hand,int kind,float x,float y){if(hand<0||hand>1||!name)return 0;
 int c=!strcmp(name,"trigger")?0:!strcmp(name,"squeeze")?1:!strcmp(name,"primary_click")?2:!strcmp(name,"secondary_click")?3:!strcmp(name,"thumbstick")?4:!strcmp(name,"thumbstick_click")?5:-1;if(c<0)return 0;
 bool valid=(kind&8)!=0,down=valid&&(std::abs(x)>.15f||std::abs(y)>.15f);
 bool owns=available&&loaded&&gameplay&&!wristOwnsFieldInput()&&field_device::enabled&&((buildingMode||postInput)?((hand==0&&(c==1||c==0||c==2||c==3))||(hand==1&&(c==0||c==1||c==2||c==3||c==4))):selected&&((hand==1&&(c==0||c==1||c==2||c==3||c==4||(c==5&&!field_device::wristHost)))||(hand==0&&(c==1||c==2||c==3))));
 std::lock_guard<std::mutex> guard(mutex);inputAt[hand][c]=GetTickCount64();values[hand][c][0]=valid?x:0;values[hand][c][1]=valid?y:0;
 // Observe grip for aiming and reverse selection; let TTR receive the same
 // physical edge and release for its configured holsters.
 if(c==1&&(buildingMode||postInput)){drains[hand][c]=false;return 0;}
 if(hand==1&&c==4&&(buildingMode||postInput)&&value(1,1)<=.65f&&!listFocus.load())
  owns=false; // An adjustment in progress drains to neutral before turning resumes.
 bool consume=owns||drains[hand][c];drains[hand][c]=down&&consume;return consume?1:0;
}
void __cdecl aim(int hand,const fc_interaction::Ray* ray){if(hand<0||hand>1||!ray||ray->size!=sizeof(*ray))return;std::lock_guard<std::mutex> guard(mutex);poses[hand]=*ray;poseAt[hand]=GetTickCount64();}
}
extern "C" __declspec(dllexport) const fc_interaction::Provider* __cdecl FC_InteractionProviderV1(){static const fc_interaction::Provider p={sizeof(p),1,input,aim};return &p;}
extern "C" __declspec(dllexport) bool __cdecl FC_CompanyCurrentGuard(char* name,unsigned size){
 if(!postInput||!name||!size)return false;
 strncpy_s(name,size,guardCaption,_TRUNCATE);return true;
}
extern "C" __declspec(dllexport) int __cdecl FC_CompanyGuardPost(Form* resident,int action){
 if(!available||!loaded||!assignPost||fortIndex==255||!resident||action<0||action>2)return 0;
 Element result{};
 scripts->call(assignPost,nullptr,nullptr,&result,5,resident,action==2?2:0,0,0,0);
 const int status=result.type==1?static_cast<int>(result.value.number):0;
 if(action==1&&status){
  if(buildingMode||markerMode||selected||number(getWeapon)!=0)return 0;
  field_device::wristHost=true;postNeedsGripUp=false;selectGuard(resident);
 }
 return status;
}
extern "C" __declspec(dllexport) bool __cdecl FC_FieldHandContact(int hand){// The mount checked the actual weapon draw state. A holstered weapon must
 // not reopen the fingers while the loaded tool is still in that hand.
 return hand>=0&&hand<2&&field_device::enabled&&field_device::valid&&
        (!field_device::wristHost||hand==1)&&!vehicle_adapter::occupied(hand,false); }
extern "C" __declspec(dllexport) bool __cdecl FC_WristFieldMode(int action){
 if(!available||!loaded||action<0||action>7)return false;
 if(action==1||action==7){if(fortIndex==255)return false;}
 else if(modIndex==255)return false;
 if(action==0)return true;
 if(action==5)return markerMode.load();
 if(action==7)return (buildingMode.load()||postInput.load())&&field_device::wristHost;
 if(action==6){
  if(!field_menus::current.open)return true;
  return (field_menus::current.owner>>24)==modIndex&&field_menus::back();
 }
 field_device::wristHost=true;
 if(action==3||action==4){wristRequest.begin();selected=true;}
 if(action==3)number(radio);
 if(action==4)number(markers);
 return true;
}
extern "C" __declspec(dllexport) bool __cdecl FC_WristFieldMenu(unsigned offset,int choice,settlement_crew::Page* out,unsigned size){
 if(!out||size!=sizeof(*out)||!loaded||!available||!field_device::wristHost)return false;
 const auto& menu=field_menus::current;
 *out={};
 if(!menu.open)return true;
 if(choice>=0&&choice<menu.count){field_menus::choose(choice);return true;}
 out->total=menu.count;
 strncpy_s(out->note,menu.title,_TRUNCATE);
 for(unsigned i=offset;i<out->total&&out->count<settlement_crew::Rows;i++){
  auto& row=out->rows[out->count++];row.id=i;
  strncpy_s(row.name,menu.labels[i],_TRUNCATE);strcpy_s(row.role,"SELECT");
 }
 return true;
}
extern "C" __declspec(dllexport) unsigned __cdecl FC_FortMessages(int action,unsigned token,int choice,int textPage,int choicePage,fc_settings::View* out,unsigned size){
 using namespace fort_messages;
 if(!available||!loaded||fortIndex==255||!canReadFortMessages())return 0;
 if(action==Present)return 1;
 if(action==Count)return unsigned(inbox.messages.size());
 if(action==Choose)return inbox.choose(token,choice)?1u:0u;
 if(action!=Read||!out||size!=sizeof(*out)||inbox.messages.empty())return 0;
 auto& notice=inbox.messages.front();
 if(token&&token!=notice.token)return 0;
 render(notice,textPage,choicePage,*out);
 return notice.token;
}
extern "C" __declspec(dllexport) void __cdecl FC_EnclaveMode(bool enabled){if(available&&modIndex<255)selected=enabled;}
extern "C" __declspec(dllexport) const fc_provider::Provider* __cdecl FC_ControlsProviderV1(){
 static const fc_provider::Mode modes[]={
 {"enclave.command","ENCLAVE COMMANDER","Point with the right controller; trigger selects a command target. Open EC-Command Radio in Apparel to enter; B exits.",{nullptr,nullptr,"Command radio","Enclave options",nullptr,"Select command target",nullptr,nullptr,"Exit commander","Move markers","Filthy Casuals menu",nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,"Weapon wheel","Consumable wheel","Reload mode","Height / settings","Weapon tutorial"}},
 {"enclave.markers","ENCLAVE MARKERS","Point to aim. A or trigger confirms. B cancels. Grip + stick adjusts reach. Release grip to inspect.",{nullptr,nullptr,nullptr,nullptr,nullptr,"Click / confirm","Adjust / release to park","Confirm marker","Cancel placement",nullptr,"Filthy Casuals menu",nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,"Marker nearer","Marker farther",nullptr,nullptr,"Weapon wheel","Consumable wheel","Reload mode","Height / settings","Weapon tutorial"}},
 {"field.workshop","ROBCO WORKSHOP","Point to aim. A or trigger places. Confirm if prompted. B backs out. X/Y change item. LT + X/Y change category. Grip + stick adjusts the preview.",{ "Category modifier","Left grip","Previous item","Next item","Native left stick click","Click / confirm", "Adjust / release to park","Place / confirm","Back / exit","Native right stick click","Filthy Casuals menu","Walk left","Walk right","Walk back","Walk forward","Turn / grip rotates","Turn / grip rotates","Grip: nearer","Grip: farther","Left thumb rest","Right thumb rest","Weapon wheel","Consumable wheel","Reload mode","Height / settings","Weapon tutorial"}}};
 static const fc_provider::Provider p={sizeof(p),1,3,modes,+[]()->uint32_t{return available?((fortIndex<255?4u:0u)|(modIndex<255?3u:0u)):0u;},+[]()->int{return gameplay?(buildingMode?2:selected?(markerMode?1:0):-1):-1;}};return &p;
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Query(const NVSE* n,PluginInfo* i){i->infoVersion=1;i->name="FilthyCasualEnclave";i->version=1;return !n->isEditor&&n->runtime==0x040020D0;}
static bool setUp(const NVSE* n){
 if(!build_adapter::headsetLoaded())return true;
 logFile=_fsopen((std::string(n->runtimeDirectory())+"FilthyCasualEnclave.log").c_str(),"w",_SH_DENYNO);
 scripts=static_cast<Scripts*>(n->queryInterface(6));table=static_cast<Table*>(n->queryInterface(3));auto msgs=static_cast<Messaging*>(n->queryInterface(2));
 auto ttr=GetModuleHandleW(L"TTWVR.dll");
 const auto build=build_adapter::identifyTTWVR(ttr);
 if(build_adapter::fieldBuild(build)&&!build_adapter::enableInventory120(ttr))return false;
 if(!scripts||!table||!msgs||(build!=build_adapter::TtrBuild::V117&&!build_adapter::fieldBuild(build)))return false;
 fort_messages::save::serialization=static_cast<fort_messages::save::Serialization*>(n->queryInterface(0));
 fort_messages::save::arrays=static_cast<Arrays*>(n->queryInterface(5));
 return msgs->listen(n->getPluginHandle(),"NVSE",message);
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Load(const NVSE* n){setUp(n);return true;} // never refuse: see build_adapter.hpp

extern "C" __declspec(dllexport) bool __cdecl FC_NativePoseOwner(){return native_pose_dispatch::original!=nullptr;}
extern "C" __declspec(dllexport) bool __cdecl FC_NativePoseSubscribe(native_pose_dispatch::Callback before,native_pose_dispatch::Completed after){return native_pose_dispatch::local(before,after);}

extern "C" __declspec(dllexport) unsigned __cdecl FC_FeatureGateVersion(){return 1;}
