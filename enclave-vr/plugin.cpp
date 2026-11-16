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
#include "../nvse_api.hpp"
#include "../scene_adapter.hpp"
#include "../build_adapter.hpp"
#include "../controls_provider.hpp"
#include "../interaction_provider.hpp"
#include "adapter.hpp"
#include "field_device.hpp"
#include "../settlement-vr/ui.hpp"
namespace {
Scripts* scripts{};FILE* logFile{};unsigned modIndex=255,fortIndex=255;
// One placement contract for native construction previews and command flags.
struct Placement {
 unsigned context=0;float radius=250;bool released=false,held=false,valid=false,initialized=false;
 scene::Vec point{},normal{0,0,1};
 void reset(){*this=Placement{};}
} placement;
unsigned builderQueries=0,markerQueries=0;bool placing=false;std::atomic<bool> movingPlacement{false};ULONGLONG confirmUntil=0;int confirmStage=0;
ULONGLONG markerConfirmUntil=0;
Script *getPX{},*getPY{},*getPZ{},*getBuildMarker{},*getCommandMarker{},*setBuildRotation{};
float buildRotation=0;
std::atomic<bool> buildingMode{false};int buildStage=0;float buildRange=300,playerYaw=0,playerPitch=0;
std::atomic<bool> available{false},loaded{false},selected{false},markerMode{false},gameplay{false};
std::mutex mutex;float values[2][6][2]{};ULONGLONG inputAt[2][6]{},poseAt[2]{};bool drains[2][6]{},previous[6]{};
fc_interaction::Ray poses[2]{};scene::Vec target{};Form* targetRef{};bool targetValid=false;
float distance=800;bool confirm=false,command=false;ULONGLONG polled=0,lastTick=0;
Script *getMod{},*getState{},*getDistance{},*getMenu{},*getPlayer{},*setDistance{},*radio{},*options{},*markers{},*cancel{},*getWeapon{},*startWorkshop{},*getBuildRange{},*getYaw{},*getPitch{};Form* player{};
ULONGLONG physicalUntil=0;int physicalAction=-1,pendingMode=0;
void log(const char* s){if(logFile){fprintf(logFile,"%s\n",s);fflush(logFile);}}
Element call(Script* s){Element e;if(s)scripts->call(s,nullptr,nullptr,&e,0);return e;}
double number(Script* s){auto e=call(s);double n=e.type==1?e.value.number:0;if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);return n;}
bool source(Script* s,unsigned id){auto f=reinterpret_cast<Form*>(s);return available&&loaded&&f&&(f->id>>24)==modIndex&&(f->id&0xFFFFFF)==id;}
float value(int h,int c,int axis=0){return GetTickCount64()-inputAt[h][c]<250?values[h][c][axis]:0;}
#define ARGS void* params,void* data,Form* object,Form* container,Script* script,void* events,double* result,unsigned* offset
#define PASS params,data,object,container,script,events,result,offset
using Exec=bool(__cdecl*)(ARGS);using Extract=bool(__cdecl*)(void*,void*,unsigned*,Script*,void*,...);
struct Command{const char*name,*shortName;unsigned opcode;const char*help;unsigned short parent,count;void*params;Exec execute;void*parse;void*eval;unsigned flags;};
struct Table{unsigned version;void*start,*end,*opcode;const Command*(__cdecl*byName)(const char*);};
static_assert(sizeof(Command)==0x28);Table* table{};Exec originals[7]{};
template<int I> bool __cdecl query(ARGS){unsigned start=*offset;
 auto scriptForm=reinterpret_cast<Form*>(script);
 const unsigned localScript=scriptForm?scriptForm->id&0xFFFFFF:0;
 const bool commandPage=scriptForm&&(scriptForm->id>>24)==modIndex&&(localScript==0x25C14||localScript==0x25C0D||localScript==0x25EF8||localScript==0x26BE4);
 const bool deviceScript=available&&loaded&&(commandPage||(field_device::enabled&&buildingMode&&scriptForm&&(scriptForm->id>>24)==fortIndex));
 if constexpr(I==5){if(deviceScript){Form* msg=nullptr;float arguments[9]{};log("Device ShowMessage intercepted");unsigned parsed=*offset;
  if(reinterpret_cast<Extract>(scripts->extract)(params,data,&parsed,script,events,&msg,&arguments[0],&arguments[1],&arguments[2],&arguments[3],&arguments[4],&arguments[5],&arguments[6],&arguments[7],&arguments[8])&&msg&&field_menus::capture(msg,script)){*offset=parsed;*result=1;if(commandPage)selected=true;return true;}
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
 if(I==2&&marker&&object==player&&targetValid){if(arg=='X')*result=target.x;else if(arg=='Y')*result=target.y-float(number(getDistance));else if(arg=='Z')*result=target.z-100;}
 if(I==3&&marker&&object==player&&targetValid)*result=0;
 if(I==2&&builder&&object==player&&targetValid){float yaw=playerYaw*.01745329252f,pitch=playerPitch*.01745329252f;if(arg=='X')*result=target.x-std::sin(yaw)*buildRange;else if(arg=='Y')*result=target.y-std::cos(yaw)*buildRange;else if(arg=='Z')*result=target.z+std::sin(pitch)*buildRange-75;}
 if(I==4&&soldier){*result=0;*reinterpret_cast<unsigned*>(result)=targetRef?targetRef->id:0;}
 return ok;
}
bool install(){const char* names[]={"IsKeyPressed","IsControlPressed","GetPos","GetAngle","GetCrosshairRef","ShowMessage","GetButtonPressed"};Exec repl[]={query<0>,query<1>,query<2>,query<3>,query<4>,query<5>,query<6>};Command* slots[7]{};DWORD old[7]{};
 for(int i=0;i<7;i++){slots[i]=const_cast<Command*>(table->byName(names[i]));if(!slots[i]||!slots[i]->execute)return false;}
 int n=0;for(;n<7;n++)if(!VirtualProtect(slots[n],sizeof(Command),PAGE_READWRITE,&old[n]))break;
 if(n<7){for(int i=0;i<n;i++){DWORD v;VirtualProtect(slots[i],sizeof(Command),old[i],&v);}return false;}
 for(int i=0;i<7;i++){originals[i]=slots[i]->execute;slots[i]->execute=repl[i];DWORD v;VirtualProtect(slots[i],sizeof(Command),old[i],&v);}return true;
}
void reset(){field_menus::reset();placement.reset();placing=false;confirmUntil=0;confirmStage=0;markerConfirmUntil=0;builderQueries=markerQueries=0;field_device::reset();physicalUntil=0;physicalAction=-1;pendingMode=0;selected=false;markerMode=false;gameplay=false;confirm=command=targetValid=false;targetRef=nullptr;player=nullptr;lastTick=0;
 std::lock_guard<std::mutex> guard(mutex);memset(values,0,sizeof(values));memset(inputAt,0,sizeof(inputAt));memset(poses,0,sizeof(poses));memset(previous,0,sizeof(previous));}
void tick(){auto now=GetTickCount64();if(now-polled<16)return;polled=now;
 auto e=call(getPlayer);player=e.type==2?e.value.form:nullptr;gameplay=player&&number(getMenu)==0;
 auto settlement=GetModuleHandleW(L"FilthyCasualSettlements.dll");
 auto read=settlement?reinterpret_cast<settlement_ui::Snapshot>(GetProcAddress(settlement,"FC_SettlementUI")):nullptr;
 auto action=settlement?reinterpret_cast<void(__cdecl*)(int,bool)>(GetProcAddress(settlement,"FC_SettlementAction")):nullptr;
 settlement_ui::State city;bool building=read&&read(&city,sizeof(city))&&city.mode==1;buildingMode=building;buildStage=city.stage;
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
 if(building)selected=false;
 if(number(getWeapon)!=0)selected=false;
 field_device::tick(player,building?1:(selected?2:0),gameplay,number(getWeapon)!=0);
 auto state=int(number(getState));bool marking=(state&1)!=0;markerMode=marking;if(state&14)selected=true;if(marking)selected=true;
 {static int old=-999;int diagnostic=state+100*int(gameplay.load())+1000*int(selected.load());if(old!=diagnostic){char msg[160];sprintf_s(msg,"state=%d gameplay=%d selected=%d player=%p",state,int(gameplay.load()),int(selected.load()),player);log(msg);old=diagnostic;}}
 if(!gameplay||(!selected&&!building)){placement.reset();placing=false;confirm=command=targetValid=false;targetRef=nullptr;lastTick=now;return;}
 float dt=lastTick?std::clamp(float(now-lastTick)*.001f,0.f,.05f):0;lastTick=now;
 fc_interaction::Ray ray{};float trigger=0,grip=0,x=0,y=0;bool press[6]{};
 {std::lock_guard<std::mutex> guard(mutex);if(now-poseAt[1]<250)ray=poses[1];trigger=value(1,0);grip=value(1,1);x=value(1,4);y=value(1,4,1);
  bool buttons[]={value(1,2)>.55f,value(1,3)>.55f,value(0,2)>.55f,value(0,3)>.55f,value(1,5)>.55f,value(1,0)>.65f};
  for(int i=0;i<6;i++){press[i]=buttons[i]&&!previous[i];previous[i]=buttons[i];}}
 field_device::triggerDown=trigger>.65f;
 if((press[5]||press[0])&&field_device::hovered>=0)field_device::event=field_device::hovered.load();
 buildRange=building?float(number(getBuildRange)):300;playerYaw=float(number(getYaw));playerPitch=float(number(getPitch));
 placing=marking||(building&&buildStage==2);
 unsigned context=0;
 if(placing){auto ref=call(building?getBuildMarker:getCommandMarker);if(ref.type==2&&ref.value.form)context=ref.value.form->id;}
 if(context!=placement.context){placement.reset();placement.context=context;confirmUntil=markerConfirmUntil=0;}
 bool held=grip>.65f&&(placement.held||field_device::hovered<0);
 bool moving=placing&&held&&!field_menus::current.open&&field_screen::page==0;movingPlacement=moving;
 if(placing&&moving&&std::abs(y)>.2f)placement.radius=std::clamp(placement.radius+y*std::max(220.f,placement.radius*.65f)*dt,35.f,8000.f);
 distance=placing?placement.radius:800.f;
 if(building&&moving&&std::abs(x)>.2f){buildRotation+=x*50*dt;Element result;unsigned bits;memcpy(&bits,&buildRotation,4);scripts->call(setBuildRotation,nullptr,nullptr,&result,1,bits);}
 targetRef=nullptr;
 if(ray.valid){scene::Vec a{ray.origin[0],ray.origin[1],ray.origin[2]},b{a.x+ray.direction[0],a.y+ray.direction[1],a.z+ray.direction[2]};
  auto from=enclave_adapter::world(a),one=enclave_adapter::world(b);auto direction=one-from;float len=scene::distance(direction,{});
  if(len>1){direction=direction*(1/len);
   // The visible probe is authoritative once its anatomical mount is ready.
   if(field_device::valid){from=field_device::debugEmitter;direction=field_device::aimDirection;}
   if(placing){
    if(moving||!placement.initialized){
     placement.point=from+direction*distance;
     placement.normal={0,0,1};
     placement.valid=true; // Original Forts confirmation still owns build validity/costs.
     placement.initialized=true;
    }
    if(placement.held&&!held)placement.released=true;
    if(held)placement.released=false;
    placement.held=held;
    target=placement.point;targetValid=placement.valid;
    field_device::hitNormal=placement.normal;
   }else{
    scene::Vec normal;target=from+direction*distance;
    targetValid=enclave_adapter::ray(from+direction*5,target,normal,targetRef,player);
    if(targetValid)target=target+normal*1.5f;field_device::hitNormal=normal;
   }
   field_device::hit=target;field_device::hitValid=targetValid;
  }
 }else{targetValid=false;placement.held=false;}
 // Release only freezes. A (or the physical PLACE button) is the explicit
 // commit, with native WF's second confirmation and material checks retained.
 bool placePress=!field_menus::current.open&&field_screen::page==0&&((field_device::hovered<0&&(press[0]||press[5]))||(physicalAction==0&&now<physicalUntil));
 bool canPlace=targetValid&&!held;
 // Queue an explicit click through the original one-second debounce. End
 // on the FIRST stage transition so one click cannot confirm twice.
 if(confirmUntil&&buildStage!=confirmStage)confirmUntil=0;
 if(building&&placePress&&(buildStage==5||canPlace)&&!confirmUntil){confirmStage=buildStage;confirmUntil=now+1800;}
 if(marking&&canPlace&&placePress)markerConfirmUntil=now+800;
 if(!marking)markerConfirmUntil=0;
 if(field_screen::page==1&&field_device::hovered==311&&(trigger>.65f||value(1,2)>.55f)){physicalAction=11;physicalUntil=now+80;}
 static ULONGLONG browseAt=0;static bool browseArmed=true;
 if(std::abs(x)<.2f&&std::abs(y)<.2f)browseArmed=true;
 if(grip>.65f||moving)browseArmed=false;
 if(building&&grip<=.65f&&!field_menus::current.open&&field_screen::page==0&&browseArmed&&now>=browseAt&&(std::abs(x)>.55f||std::abs(y)>.55f)){
  physicalAction=std::abs(y)>=std::abs(x)?(y>0?4:5):(x<0?2:3);physicalUntil=now+100;browseAt=now+350;
 }
 if(action){if(physicalAction>=1)action(physicalAction,now<physicalUntil);else action(0,building&&now<confirmUntil);}
 confirm=marking&&canPlace&&now<markerConfirmUntil;
 command=!building&&field_device::hovered<0&&!marking&&targetValid&&trigger>.65f;
 if(field_menus::current.open){
  static ULONGLONG nextScroll=0;if(std::abs(y)>.55f&&now>nextScroll){field_menus::current.selected=std::clamp(field_menus::current.selected+(y<0?1:-1),0,field_menus::current.count-1);nextScroll=now+250;}
  if((press[0]||press[5])&&field_device::hovered<0)field_menus::choose(field_menus::current.selected);
  if(press[1])field_menus::back();press[0]=press[1]=press[5]=false;confirm=command=false;
 }
 if(building&&press[1]&&field_screen::page){field_screen::page=0;press[1]=false;}
 if(building&&press[1]){confirmUntil=0;physicalAction=1;physicalUntil=now+1600;}
 if(!building&&press[1]){markerConfirmUntil=0;number(cancel);selected=false;confirm=command=false;log("Command mode cancelled; native input restored");}
 else if(!building&&!marking&&press[2])number(radio);
 else if(!building&&!marking&&press[3])number(options);
 else if(!building&&!marking&&press[4])number(markers);
 field_screen::pending=building?now<confirmUntil:now<markerConfirmUntil;
 field_screen::paint(building?1:2,city,distance,moving,placement.released,targetValid);
 if(building&&field_screen::live){auto pointer=reinterpret_cast<settlement_ui::Pointer>(GetProcAddress(settlement,"FC_SettlementPointer"));if(pointer)pointer(-1,-1,true);}
 char dir[MAX_PATH]{};if(GetEnvironmentVariableA("SEATED_TEST_DIR",dir,MAX_PATH)){
  static ULONGLONG diagnosticAt=0;if(now-diagnosticAt<100)return;diagnosticAt=now;
  std::ofstream f(std::string(dir)+"\\enclave-state.tmp");f<<"{\"stage\":"<<buildStage<<",\"builderQueries\":"<<builderQueries<<",\"markerQueries\":"<<markerQueries<<",\"screen\":"<<field_screen::live<<",\"screenReason\":"<<field_screen::reason<<",\"screenFormat\":"<<field_screen::format<<",\"deviceMenu\":"<<field_menus::current.open<<",\"message\":"<<field_menus::current.id<<",\"options\":"<<field_menus::current.count<<",\"held\":"<<placement.held<<",\"released\":"<<placement.released<<",\"available\":true,\"selected\":"<<int(selected.load())<<",\"marker\":"<<int(markerMode.load())<<",\"valid\":"<<targetValid<<",\"distance\":"<<distance<<",\"targetRef\":"<<(targetRef?targetRef->id:0)<<",\"point\":["<<target.x<<","<<target.y<<","<<target.z<<"]";
  auto tracking=[](scene::Vec pt){auto b=build_adapter::heldModule();scene::Vec out{};auto manager=reinterpret_cast<void*(__cdecl*)()>(b+0x141CD)();if(manager)reinterpret_cast<scene::Vec*(__thiscall*)(void*,scene::Vec*,const scene::Vec*)>(b+0x711040)(manager,&out,&pt);return out;};
  auto vec=[&](scene::Vec v){f<<"["<<v.x<<","<<v.y<<","<<v.z<<"]";};
  f<<",\"hovered\":"<<field_device::hovered.load()<<",\"page\":"<<field_screen::page<<",\"emitter\":";vec(tracking(field_device::debugEmitter));
  f<<",\"screenCorners\":[";for(int i=0;i<3;i++){if(i)f<<",";vec(tracking(field_device::debugScreen[i]));}f<<"]";
  f<<",\"aimTracking\":";auto origin=tracking(field_device::debugEmitter);vec(tracking(field_device::debugEmitter+field_device::aimDirection*70)-origin);
  f<<",\"rigAnchorIsActor\":"<<(field_device::scenePin.anchor==field_device::rig?1:0);
  f<<",\"rigAnchor\":\""<<scene::name(field_device::scenePin.anchor)<<"\"}";
  f.close();MoveFileExA((std::string(dir)+"\\enclave-state.tmp").c_str(),(std::string(dir)+"\\enclave-state.json").c_str(),MOVEFILE_REPLACE_EXISTING);
 }
}
void message(Message* m){
 if(!fc_feature_client::enabled("Command"))return;if(m->type==DeferredInit){
 getMod=scripts->expression("GetModIndex \"EnclaveCommanderNV.esm\"");auto index=number(getMod);if(index<0||index>=255){log("Original Enclave Commander absent; bridge inactive");return;}modIndex=unsigned(index);
 getState=scripts->compile("begin function {}\nSetFunctionValue ((J3XVertibirdMarkerQuest.activemarker != 0) + 2 * (GetQuestRunning J3XRadioMenu) + 4 * (GetQuestRunning J3XMarkerMoveMenu) + 8 * (GetQuestRunning J3XOPMenu))\nend");
 auto forts=number(scripts->expression("GetModIndex \"Wasteland Forts.esm\""));if(forts>=0&&forts<255)fortIndex=unsigned(forts);
 getPX=scripts->expression("player.GetPos X");getPY=scripts->expression("player.GetPos Y");getPZ=scripts->expression("player.GetPos Z");
 getBuildMarker=scripts->expression("aaaObjectPlaceingQuest.Activemarker");getCommandMarker=scripts->expression("J3XVertibirdMarkerQuest.activemarker");
 setBuildRotation=scripts->compile("float value\nbegin function {value}\nset aaaObjectPlaceingQuest.activemarkerZAPFaceing to value\nend");
 getBuildRange=scripts->expression("aaaObjectPlaceingQuest.Distance");getYaw=scripts->expression("player.GetAngle Z");getPitch=scripts->expression("player.GetAngle X");
 getWeapon=scripts->expression("player.IsWeaponOut");
 startWorkshop=scripts->compile("begin function {}\nSpawningMarker.MoveTo player 0 0 500\nset aaaWFBuildGround to 0\nSetFunctionValue (Call aaaWFBuildCatFN 0)\nend");
 getDistance=scripts->expression("J3XVertibirdMarkerQuest.distance");getMenu=scripts->expression("MenuMode");getPlayer=scripts->expression("player");
 setDistance=scripts->compile("float value\nbegin function {value}\nset J3XVertibirdMarkerQuest.distance to value\nend");
 radio=scripts->compile("begin function {}\nResetQuest J3XRadioMenu\nStartQuest J3XRadioMenu\nend");
 options=scripts->compile("begin function {}\nResetQuest J3XOPMenu\nStartQuest J3XOPMenu\nend");
 markers=scripts->compile("begin function {}\nResetQuest J3XMarkerMoveMenu\nStartQuest J3XMarkerMoveMenu\nend");
 cancel=scripts->compile("ref marker\nbegin function {}\nStopQuest J3XRadioMenu\nStopQuest J3XMarkerMoveMenu\nStopQuest J3XOPMenu\nset J3XVertibirdAIQuest.iDisableKeyPress to 0\nlet marker := J3XVertibirdMarkerQuest.activemarker\nif marker\nmarker.Disable\nset J3XVertibirdMarkerQuest.activemarker to 0\nEnablePlayerControls 0 0 0 1\nendif\nset J3XVertibirdMarkerQuest.birdtype to 0\nset J3XSoldierCommandQuest.fix to 1\nend");
 available=getState&&getDistance&&getMenu&&getPlayer&&setDistance&&radio&&options&&markers&&cancel&&field_device::init(scripts)&&install();log(available?"Enclave VR pointer/control bridge ready":"REFUSED incomplete script/command contracts");
 }if(m->type==PostLoadGame||m->type==NewGame){reset();loaded=m->type==NewGame||m->data!=nullptr;}
 if(m->type==PreLoadGame||m->type==ExitMenu||m->type==ExitGame){loaded=false;reset();}
 if(m->type==MainLoop&&loaded&&available)tick();}
unsigned __cdecl input(const char* name,int hand,int kind,float x,float y){if(hand<0||hand>1||!name)return 0;
 int c=!strcmp(name,"trigger")?0:!strcmp(name,"squeeze")?1:!strcmp(name,"primary_click")?2:!strcmp(name,"secondary_click")?3:!strcmp(name,"thumbstick")?4:!strcmp(name,"thumbstick_click")?5:-1;if(c<0)return 0;
 bool valid=(kind&8)!=0,down=valid&&(std::abs(x)>.15f||std::abs(y)>.15f);
 bool owns=available&&loaded&&gameplay&&field_device::enabled&&(buildingMode?((hand==0&&c==1)||(hand==1&&(c==0||c==1||c==2||c==3||c==4))):selected&&((hand==1&&(c==0||c==1||c==2||c==3||c==4||c==5))||(hand==0&&(c==1||c==2||c==3))));
 std::lock_guard<std::mutex> guard(mutex);inputAt[hand][c]=GetTickCount64();values[hand][c][0]=valid?x:0;values[hand][c][1]=valid?y:0;
 bool consume=owns||drains[hand][c];drains[hand][c]=down&&consume;return consume?1:0;
}
void __cdecl aim(int hand,const fc_interaction::Ray* ray){if(hand<0||hand>1||!ray||ray->size!=sizeof(*ray))return;std::lock_guard<std::mutex> guard(mutex);poses[hand]=*ray;poseAt[hand]=GetTickCount64();}
}
extern "C" __declspec(dllexport) const fc_interaction::Provider* __cdecl FC_InteractionProviderV1(){static const fc_interaction::Provider p={sizeof(p),1,input,aim};return &p;}
extern "C" __declspec(dllexport) bool __cdecl FC_FieldHandContact(int hand){return hand>=0&&hand<2&&field_device::enabled&&!vehicle_adapter::occupied(hand,true); }
extern "C" __declspec(dllexport) void __cdecl FC_EnclaveMode(bool enabled){if(available)selected=enabled;}
extern "C" __declspec(dllexport) const fc_provider::Provider* __cdecl FC_ControlsProviderV1(){
 static const fc_provider::Mode modes[]={
 {"enclave.command","ENCLAVE COMMANDER","Point with the right controller; trigger selects a command target. Open EC-Command Radio in Apparel to enter; B exits.",{nullptr,nullptr,"Command radio","Enclave options",nullptr,"Select command target",nullptr,nullptr,"Exit commander","Move markers","Filthy Casuals menu",nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,"Weapon wheel","Consumable wheel","Reload mode","Height / settings","Weapon tutorial"}},
 {"enclave.markers","ENCLAVE MARKERS","Hold grip and sweep to move around you. While held: stick up/down adjusts range. Release to inspect; A confirms; B cancels.",{nullptr,nullptr,nullptr,nullptr,nullptr,"Click / confirm","Move preview (hold)","Confirm marker","Cancel placement",nullptr,"Filthy Casuals menu",nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,"Marker nearer","Marker farther",nullptr,nullptr,"Weapon wheel","Consumable wheel","Reload mode","Height / settings","Weapon tutorial"}},
 {"field.workshop","ROBCO WORKSHOP","Hold probe grip to position. Held stick: up/down range, left/right rotate. Release freezes; A reviews/confirms; B backs out. Native Forts costs and saves.",{ "Rotate left","Previous category","Native builder X","Native builder Y","Native left stick click","Click / confirm", "Move preview (hold)","Place / confirm","Back / exit","Native right stick click","Filthy Casuals menu","Walk left","Walk right","Walk back","Walk forward","Browse / rotate left","Browse / rotate right","Browse / nearer","Browse / farther","Left thumb rest","Right thumb rest","Weapon wheel","Consumable wheel","Reload mode","Height / settings","Weapon tutorial"}}};
 static const fc_provider::Provider p={sizeof(p),1,3,modes,+[]()->uint32_t{return available?(fortIndex<255?7u:3u):0u;},+[]()->int{return gameplay?(buildingMode?2:selected?(markerMode?1:0):-1):-1;}};return &p;
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Query(const NVSE* n,PluginInfo* i){i->infoVersion=1;i->name="FilthyCasualEnclave";i->version=1;return !n->isEditor&&n->runtime==0x040020D0;}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Load(const NVSE* n){
 logFile=_fsopen((std::string(n->runtimeDirectory())+"FilthyCasualEnclave.log").c_str(),"w",_SH_DENYNO);
 scripts=static_cast<Scripts*>(n->queryInterface(6));table=static_cast<Table*>(n->queryInterface(3));auto msgs=static_cast<Messaging*>(n->queryInterface(2));
 if(!scripts||!table||!msgs||!build_adapter::verifiedTTWVR(GetModuleHandleW(L"TTWVR.dll")))return false;return msgs->listen(n->getPluginHandle(),"NVSE",message);
}

extern "C" __declspec(dllexport) bool __cdecl FC_NativePoseOwner(){return native_pose_dispatch::original!=nullptr;}
extern "C" __declspec(dllexport) bool __cdecl FC_NativePoseSubscribe(native_pose_dispatch::Callback before,native_pose_dispatch::Completed after){return native_pose_dispatch::local(before,after);}

extern "C" __declspec(dllexport) unsigned __cdecl FC_FeatureGateVersion(){return 1;}
