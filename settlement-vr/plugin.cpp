#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../feature_client.hpp"
#include <algorithm>
#include <windows.h>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <string>
#include <atomic>
#include <mutex>
#include <share.h>
#include "../nvse_function.hpp"
#include "../build_adapter.hpp"
#include "../controls_provider.hpp"
#include "ui.hpp"
#include "crew.hpp"
#include <array>
namespace {
Scripts* scripts{};FILE* logFile{};
std::atomic<int> mode{0};std::atomic<bool> available{false};std::atomic<bool> loaded{false};unsigned modIndex=255;
Script *getMode{},*getMod{},*initJobs{},*openBuild{},*openPeople{},*gameMenu{};
Script *freeCaption{};
ULONGLONG polled=0,deskDeadline=0;
int deskRequest=0;
std::mutex uiLock;settlement_ui::State ui;
Script *uiFields[14]{},*getSelected{},*getStage{},*uiBindings[settlement_ui::actions]{},*hideHud{},*showHud{};
ULONGLONG uiPolled=0;std::atomic<ULONGLONG> uiHeartbeat{0},pointerAt{0};
std::atomic<int> pointed{-1},pointerHand{-1};std::atomic<unsigned> virtualButtons[2]{};bool hudHidden=false;
std::atomic<unsigned> deviceButtons{0};std::atomic<ULONGLONG> deviceAt{0};
bool pointerTrigger[2]{},pointerRelease[2]{};
void release(Element& e){if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);e={};}
std::mutex inputLock;
struct Input {float values[6][2]{};ULONGLONG at[6]{};bool drain[6]{};};Input inputs[2];
void log(const char* message){if(logFile){fprintf(logFile,"%s\n",message);fflush(logFile);}}
Element call(Script* fn){Element e;if(fn)scripts->call(fn,nullptr,nullptr,&e,0);return e;}
bool ours(Script* script){return loaded&&available&&script&&((reinterpret_cast<Form*>(script)->id>>24)==modIndex);}
float value(int hand,int control,int axis=0){auto& v=inputs[hand];return GetTickCount64()-v.at[control]<250?v.values[control][axis]:0.f;}
unsigned buttons(){
 if(mode==1&&GetTickCount64()-uiHeartbeat.load()<500)
  return GetTickCount64()-deviceAt.load()<250?deviceButtons.load():0;
 unsigned b=(GetTickCount64()-deviceAt.load()<250?deviceButtons.load():0)|virtualButtons[0].load()|virtualButtons[1].load();for(int h=0;h<2;h++){
 if(value(h,0)>.65f)b|=h?512:256;
 if(value(h,1)>.5f)b|=h?131072:65536;
 if(value(h,2)>.5f)b|=h?4096:16384;
 if(value(h,3)>.5f)b|=h?8192:32768;
 if(value(h,5)>.5f)b|=h?128:64;
 }if(mode==1)return b;
 float x=value(1,4),y=value(1,4,1);
 if(x<-.55f)b|=4;if(x>.55f)b|=8;if(y>.55f)b|=1;if(y<-.55f)b|=2;return b;
}
#define ARGS void* params,void* data,Form* object,Form* container,Script* script,void* events,double* result,unsigned* offset
#define PASS params,data,object,container,script,events,result,offset
using Exec=bool(__cdecl*)(ARGS);
struct Command {const char*name,*shortName;unsigned opcode;const char*help;unsigned short parent,count;void*params;Exec execute;void*parse;void*eval;unsigned flags;};
static_assert(sizeof(Command)==0x28&&offsetof(Command,execute)==0x18);
struct Table {unsigned version;void*start,*end,*opcode;const Command*(__cdecl*byName)(const char*);};
Table* table{};Exec previous[7]{};
template<int I> bool __cdecl query(ARGS){unsigned start=*offset;bool ok=previous[I](PASS);if(!ours(script)||!ok)return ok;
 if constexpr(I==6){
  // Forts re-enables its HUD when a category/item changes. Intercept that
  // write in the same native script transaction, before it can be rendered.
  if(GetTickCount64()-uiHeartbeat.load()<500){char path[512]{};float value=0;
   using Extract=bool(__cdecl*)(void*,void*,unsigned*,Script*,void*,...);
   if(reinterpret_cast<Extract>(scripts->extract)(params,data,&start,script,events,path,&value)&&!_stricmp(path,"HUDMainMenu/WFBuild/_on")&&value!=0){auto e=call(hideHud);release(e);}
  }return ok;
 }
 if(I==0){*result=1;return ok;}if(!mode)return ok;
 std::lock_guard<std::mutex> guard(inputLock);
 if(I==1)*result=buttons();if(I==2)*result=value(0,1);if(I==3)*result=value(1,1);
 if(I==4)*result=value(0,4);if(I==5)*result=value(0,4,1);return ok;
}
void prepareUi(){
 const char* fields[]={"_i1","_iname","_i2","_i3","_pg","_n0","_n1","_n2","_n3","_n4","_n5","_n6","_n7","_n8"};
 for(int i=0;i<14;i++)uiFields[i]=scripts->expression((std::string("GetUIString \"HUDMainMenu/WFBuild/")+fields[i]+"\"").c_str());
 getSelected=scripts->expression("GetUIFloat \"HUDMainMenu/WFBuild/_sel\"");getStage=scripts->expression("aaaObjectPlaceingQuest.Stage");
 for(unsigned i=0;i<settlement_ui::actions;i++)uiBindings[i]=scripts->expression((std::string("aaaWFBtn")+settlement_ui::actionsNames[i]).c_str());
 hideHud=scripts->compile("begin function {}\nSetUIFloat \"HUDMainMenu/WFBuild/_on\" 0\nend");
 showHud=scripts->compile("begin function {}\nSetUIFloat \"HUDMainMenu/WFBuild/_on\" 1\nend");
}
void updateUi(int state){
 auto now=GetTickCount64();bool visible=state==1&&now-uiHeartbeat.load()<500;
 if(visible||visible!=hudHidden){auto e=call(visible?hideHud:(state==1?showHud:hideHud));release(e);hudHidden=visible;}
 if(now-uiPolled<100)return;uiPolled=now;
 settlement_ui::State next;{std::lock_guard<std::mutex> guard(uiLock);next.epoch=ui.epoch+(ui.mode!=state);}
 next.mode=state;next.updated=now;
 if(state==1){
  auto e=call(getStage);if(e.type==1)next.stage=int(e.value.number);release(e);
  e=call(getSelected);if(e.type==1)next.selected=int(e.value.number);release(e);
  char* dest[]={next.category,next.item,next.cost,next.supplies,next.page,next.items[0],next.items[1],next.items[2],next.items[3],next.items[4],next.items[5],next.items[6],next.items[7],next.items[8]};
  size_t cap[]={96,160,256,256,64,128,128,128,128,128,128,128,128,128};
  for(int i=0;i<14;i++){e=call(uiFields[i]);if(e.type==3&&e.value.string)strncpy_s(dest[i],cap[i],e.value.string,_TRUNCATE);release(e);}
  if(freeCaption){
   e=call(freeCaption);
   if(e.type==3&&e.value.string){
    const char* caption=e.value.string;
    if(auto split=strchr(caption,'|')){
     strncpy_s(next.category,caption,std::min<size_t>(split-caption,sizeof(next.category)-1));
     strncpy_s(next.item,split+1,_TRUNCATE);
     strcpy_s(next.cost,"Free building");
    }
   }
   release(e);
  }
  for(unsigned i=0;i<settlement_ui::actions;i++){e=call(uiBindings[i]);if(e.type==1)next.bindings[i]=unsigned(e.value.number);release(e);}
 }
 std::lock_guard<std::mutex> guard(uiLock);ui=next;
}
bool install(){const char*names[]={"GetController","GetPressedButtons","GetLeftTrigger","GetRightTrigger","GetLeftStickX","GetLeftStickY","SetUIFloat"};Exec replacements[]={query<0>,query<1>,query<2>,query<3>,query<4>,query<5>,query<6>};Command* slots[7]{};DWORD protections[7]{};
 for(int i=0;i<7;i++){slots[i]=const_cast<Command*>(table->byName(names[i]));if(!slots[i]||!slots[i]->execute){log(names[i]);return false;}}
 int prepared=0;for(;prepared<7;prepared++)if(!VirtualProtect(slots[prepared],sizeof(Command),PAGE_READWRITE,&protections[prepared]))break;
 if(prepared<7){for(int i=prepared-1;i>=0;i--){DWORD p;VirtualProtect(slots[i],sizeof(Command),protections[i],&p);}return false;}
 for(int i=0;i<7;i++){previous[i]=slots[i]->execute;slots[i]->execute=replacements[i];}
 for(int i=6;i>=0;i--){DWORD p;VirtualProtect(slots[i],sizeof(Command),protections[i],&p);}return true;
}
#include "company.hpp"
#include "native_crew.hpp"
Script* cityBoot{};
void message(Message* m){
 const bool workshop=fc_feature_client::enabled("Workshop");
 if(m->type==DeferredInit){
  auto city=call(scripts->expression("GetModIndex \"Filthy City Plans.esp\""));
  if(city.type==1&&city.value.number<255){
   cityBoot=fc::nvse::loadFunction(*scripts,"City/Boot");
   auto palette=call(scripts->expression("GetFormFromMod \"Filthy City Plans.esp\" \"000A10\""));
   if(palette.type==2&&palette.value.form){
    freeMode=fc::nvse::loadFunction(*scripts,"City/FreeMode");
    freeCatalog=fc::nvse::loadFunction(*scripts,"City/FreeCatalog");
    freeCaption=fc::nvse::loadFunction(*scripts,"City/FreeCaption");
   }
  }
 }
 if(cityBoot&&(m->type==NewGame||(m->type==PostLoadGame&&m->data))){
  Element result;scripts->call(cityBoot,nullptr,nullptr,&result,1,int(workshop&&available));
  log(result.type==1&&result.value.number==1?"City plans synchronized":"City plans setup failed");
  release(result);
 }
 if(!workshop)return;
 if(m->type==DeferredInit){
  getMod=scripts->expression("GetModIndex \"Wasteland Forts.esm\"");auto index=call(getMod);if(index.type!=1||index.value.number>=255){log("Wasteland Forts absent; bridge inactive");return;}modIndex=unsigned(index.value.number);
  // Resolve by editor IDs through xNVSE: no private engine offsets or copied scripts.
  getMode=scripts->compile("begin function {}\nif aaaWFAtomicShop.wfOpen || aaaWFDwellers.wfOpen\nSetFunctionValue 2\nelseif aaaObjectPlaceingQuest.Stage != 0 && MenuMode == 0\nSetFunctionValue 1\nelse\nSetFunctionValue 0\nendif\nend");
  if(!getMode){log("Builder mode script failed to compile; inactive");return;}
  auto catalog=call(scripts->expression("GetFormFromMod \"Wasteland Forts.esm\" \"0264F5\""));
  initJobs=catalog.type==2?reinterpret_cast<Script*>(catalog.value.form):nullptr;

  gameMenu=scripts->expression("GetActiveMenuMode");
  openBuild=fc::nvse::loadFunction(*scripts,"Forts/OpenCatalog");
  const auto companyIndex=call(scripts->expression("GetModIndex \"Filthy Casual Faction Company.esp\""));
  if(companyIndex.type==1&&companyIndex.value.number<255)
   companyScript=fc::nvse::loadFunction(*scripts,"Forts/Company");
  openPeople=scripts->compile("begin function {}\nset aaaWFDwellers.wfOpen to 1\nSetFunctionValue 1\nend");
  prepareUi();prepareCrew();available=initJobs&&openBuild&&openPeople&&install();log(available?"Settlement VR command bridge ready":"Settlement bridge refused incomplete command table");
 }
 if(m->type==PostLoadGame||m->type==NewGame){loaded=m->type==NewGame||m->data!=nullptr;mode=0;polled=0;if(loaded&&available){auto e=call(initJobs);release(e);log("Settler job catalog initialized before post-load quest ticks");}}
 if(m->type==PreLoadGame||m->type==ExitGame||m->type==ExitMenu){loaded=false;mode=0;deskRequest=0;virtualButtons[0]=virtualButtons[1]=0;uiHeartbeat=0;updateUi(0);std::lock_guard<std::mutex> guard(inputLock);for(auto& h:inputs)h=Input{};}
 if(m->type==MainLoop&&loaded&&available&&GetTickCount64()-polled>=16){polled=GetTickCount64();
  if(deskRequest&&deskDeadline<=polled)deskRequest=0;
  if(deskRequest){const auto menu=call(gameMenu);if(menu.type==1&&menu.value.number==0){
   const int action=deskRequest;deskRequest=0;
   auto outcome=call(action==1?openBuild:openPeople);release(outcome);
  }}
  auto e=call(getMode);int next=e.type==1?int(e.value.number):0;
  if(auto vehicle=GetModuleHandleW(L"FilthyCasualVehicles.dll"))if(auto mounted=reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(vehicle,"FC_VehicleActive")))if(mounted())next=0;
  updateUi(next);if(next!=1||GetTickCount64()-pointerAt.load()>250)virtualButtons[0]=virtualButtons[1]=0;
  int before=mode.exchange(next);if(before!=next){char text[100];sprintf_s(text,"Builder mode %d -> %d",before,next);log(text);std::lock_guard<std::mutex> guard(inputLock);virtualButtons[0]=virtualButtons[1]=0;for(int h=0;h<2;h++){pointerTrigger[h]=false;pointerRelease[h]=true;}for(auto& h:inputs)for(int c=0;c<6;c++){h.values[c][0]=h.values[c][1]=0;h.at[c]=0;}}
 }
}
}
extern "C" __declspec(dllexport) bool __cdecl FC_SettlementDesk(int action){
 if(!loaded||!available||!gameMenu||!openBuild||!openPeople||!fc_feature_client::enabled("Workshop"))return false;
 if(action==0)return true;
 if(action<1||action>2||mode!=0)return false;
 deskRequest=action;deskDeadline=GetTickCount64()+15000;return true;
}
extern "C" __declspec(dllexport) bool __cdecl FC_SettlementCrew(int action,uint32_t id,unsigned index,settlement_crew::Page* out,unsigned size){
 return out&&size==sizeof(*out)&&crewAccess(action,id,index,*out);
}
extern "C" __declspec(dllexport) unsigned __cdecl FC_SettlementInput(const char* name,int hand,int kind,float x,float y){
 if(!name||hand<0||hand>1)return 0;
 int c=!strcmp(name,"squeeze")?0:!strcmp(name,"trigger")?1:!strcmp(name,"primary_click")?2:!strcmp(name,"secondary_click")?3:!strcmp(name,"thumbstick")?4:!strcmp(name,"thumbstick_click")?5:-1;
 if(c<0)return 0;bool valid=(kind&8)!=0;bool down=valid&&(std::abs(x)>.15f||std::abs(y)>.15f);int state=mode;
 bool owns=state!=0&&!(state==1&&(c==0||(hand==0&&c==4)));
 std::lock_guard<std::mutex> guard(inputLock);auto& h=inputs[hand];
 if(c==1){
  const bool over=state==1&&GetTickCount64()-pointerAt.load()<150&&pointerHand==hand&&pointed>=0;
  if(!down){pointerTrigger[hand]=false;pointerRelease[hand]=false;virtualButtons[hand]=0;}
  else if(!pointerRelease[hand]&&over){pointerTrigger[hand]=true;unsigned mask=0;{std::lock_guard<std::mutex> uiGuard(uiLock);int a=pointed;if(a>=0&&a<int(settlement_ui::actions))mask=ui.bindings[a];}virtualButtons[hand]=mask;}
  else if(pointerTrigger[hand]){pointerTrigger[hand]=false;pointerRelease[hand]=true;virtualButtons[hand]=0;}
  if(over||pointerTrigger[hand]||pointerRelease[hand]){x=y=0;h.drain[c]=down;}
 }h.at[c]=GetTickCount64();h.values[c][0]=valid?x:0;h.values[c][1]=valid?y:0;
 if(state==1&&(c==0||c==4)){h.drain[c]=false;return 0;}
 if(owns&&down)h.drain[c]=true;bool consume=owns||h.drain[c];if(!down)h.drain[c]=false;return consume?1:0;
}
extern "C" __declspec(dllexport) void __cdecl FC_SettlementAction(int action,bool down){
 unsigned mask=0;if(down&&mode==1&&action>=0&&action<int(settlement_ui::actions)){std::lock_guard<std::mutex> guard(uiLock);mask=ui.bindings[action];}
 deviceAt=GetTickCount64();deviceButtons=mask;
}
extern "C" __declspec(dllexport) bool __cdecl FC_SettlementUI(settlement_ui::State* out,unsigned capacity){
 if(!out||capacity!=sizeof(settlement_ui::State))return false;std::lock_guard<std::mutex> guard(uiLock);*out=ui;return available&&loaded;
}
extern "C" __declspec(dllexport) void __cdecl FC_SettlementPointer(int action,int hand,bool visible){
 auto now=GetTickCount64();if(visible)uiHeartbeat=now;pointed=action;pointerHand=hand;pointerAt=now;if(!visible)virtualButtons[0]=virtualButtons[1]=0;
}
extern "C" __declspec(dllexport) const fc_provider::Provider* __cdecl FC_ControlsProviderV1(){
 static const fc_provider::Mode modes[]={{"settlements.building","SETTLEMENT BUILDER","X/Y change item. Hold left trigger with X/Y for categories. Right stick turns. Grip + stick adjusts the preview.",
 {"Category modifier","Left grip","Previous item","Next item","Builder left stick click","Builder RT / rotate","Builder RB","Builder A / place","Builder B / back","Builder right stick click","Filthy Casuals menu","Walk left","Walk right","Walk back","Walk forward","Turn left","Turn right","Grip: nearer","Grip: farther","Left thumb rest","Right thumb rest","Weapon wheel","Consumable wheel","Reload mode","Height / settings","Weapon tutorial"}}};
 static const fc_provider::Provider provider={sizeof(fc_provider::Provider),1,1,modes,+[]()->uint32_t{return available?1u:0u;},+[]()->int{return mode?0:-1;}};return &provider;
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Query(const NVSE* n,PluginInfo* i){i->infoVersion=1;i->name="FilthyCasualSettlements";i->version=1;return !n->isEditor&&n->runtime==0x040020D0;}
static bool setUp(const NVSE* n){
 if(!build_adapter::headsetLoaded())return true;
 logFile=_fsopen((std::string(n->runtimeDirectory())+"FilthyCasualSettlements.log").c_str(),"w",_SH_DENYNO);
 crewArrays=static_cast<Arrays*>(n->queryInterface(5));
 scripts=static_cast<Scripts*>(n->queryInterface(6));table=static_cast<Table*>(n->queryInterface(3));auto messaging=static_cast<Messaging*>(n->queryInterface(2));
 const auto build=build_adapter::identifyTTWVR(GetModuleHandleW(L"TTWVR.dll"));
 if(!scripts||!table||!messaging||(build!=build_adapter::TtrBuild::V117&&!build_adapter::fieldBuild(build)))return false;
 return messaging->listen(n->getPluginHandle(),"NVSE",message);
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Load(const NVSE* n){setUp(n);return true;} // never refuse: see build_adapter.hpp

extern "C" __declspec(dllexport) unsigned __cdecl FC_FeatureGateVersion(){return 1;}
