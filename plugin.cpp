#define WIN32_LEAN_AND_MEAN
#include <windows.h>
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
#include <unordered_map>
#include <algorithm>
#include "nvse_api.hpp"
#include "build_adapter.hpp"
#include "scene_adapter.hpp"
namespace {
 Scripts* scripts=nullptr;Arrays* arrays=nullptr;Console* consoleApi=nullptr;
 FILE* logfile=nullptr;std::mutex logMutex,inputMutex,displayMutex;
 std::string displayText;ULONGLONG displayUntil=0;
 std::atomic<bool> enabled{false},selectorOpen{false},heightMenu{false};
 std::atomic<int> weaponHand{-1},aidHand{-1};std::atomic<float> heightOffset{0},physicalHeight{0};
 std::atomic<unsigned> uiEpoch{0};bool controlDrain[2][6]{};
 char settingsPath[MAX_PATH]{};float desiredHeight=1.65f;

 struct Hand {bool active=false,stick=false,primary=false,secondary=false;float grip=0,trigger=0,x=0,y=0;};
 struct Input {Hand h[2];ULONGLONG time=0;} input,previous;
 bool ready=false,loaded=false,waitingRelease=false;int openHand=-1,page=0,selected=-1;
 struct Settings {int holdMs=220;float forward=32,below=10,radius=14,reach=5.5f,size=16,walkAway=85;} settings;
 ULONGLONG heldSince[2]{},lastLoop=0,lastAnnounce=0;
 constexpr int slots=6;constexpr float pi=3.14159265359f;
 using Vec=scene::Vec;
 Vec wheelHead, wheelRoot;scene::Transform wheelBasis{};void* wheelCell=nullptr;
 ULONGLONG openedAt=0,touchSince=0,chordSince=0,heightStepAt=0;int touchSlot=-1,touchHand=-1;bool chordLatch=false,triggerArmed=false;
 struct Item {Form* form=nullptr;u32 id=0;std::string name,model;int count=0;float scale=.25f;};
 std::vector<Item> items;Item heldAid;std::string aidInsert,aidAttach;
 struct Preview {std::string holder,attachment;bool inserted=false,attached=false;scene::WorldPin pin;};
 Preview previews[slots];
 Script *getPlayer=nullptr,*getMenu=nullptr,*getWeapons=nullptr,*getAid=nullptr,*getName=nullptr,*getModel=nullptr,*getCount=nullptr,*getDimension=nullptr,*rootScale=nullptr,*getEquipped=nullptr,*weaponOut=nullptr,*holster=nullptr,*draw=nullptr;
 Script *insert=nullptr,*removeNode=nullptr,*attach=nullptr,*detach=nullptr,*translate=nullptr,*scale=nullptr,*position=nullptr,*equip=nullptr,*notice=nullptr;
 void log(const char* fmt,...){std::lock_guard<std::mutex> lock(logMutex);if(!logfile)return;fprintf(logfile,"[%llu] ",GetTickCount64());va_list ap;va_start(ap,fmt);vfprintf(logfile,fmt,ap);va_end(ap);fputc('\n',logfile);fflush(logfile);}
 void release(Element& e){if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);e={};}
 template<typename... Args> bool call(Script* s,Element& out,Args... args){if(!s)return false;return scripts->call(s,nullptr,nullptr,&out,sizeof...(args),args...);}
 template<typename... Args> double number(Script* s,Args... args){Element e;bool ok=call(s,e,args...);double value=ok&&e.type==1?e.value.number:0;release(e);return value;}
 template<typename... Args> std::string string(Script* s,Args... args){Element e;std::string value;if(call(s,e,args...)&&e.type==3&&e.value.string)value=e.value.string;release(e);return value;}
 u32 bits(float f){u32 b;memcpy(&b,&f,4);return b;}
 void tell(const std::string& s){
  {std::lock_guard<std::mutex> lock(displayMutex);
   displayText=openHand>=0?std::string(openHand==1?"WEAPONS":"CONSUMABLES")+"   "+std::to_string(page+1)+" / "+std::to_string((items.size()+slots-1)/slots)+"\n"+s+"\nTouch to select | A / X pages | B close":s;
   displayUntil=GetTickCount64()+2200;}
  if(notice){Element e;call(notice,e,s.c_str());release(e);}log("UI: %s",s.c_str());
 }
 void readSettings(){
  char path[MAX_PATH]{};GetModuleFileNameA(GetModuleHandleA("SeatedControls.dll"),path,MAX_PATH);
  auto dot=strrchr(path,'.');if(dot)strcpy_s(dot,5,".ini");strcpy_s(settingsPath,path);
  auto value=[&](const char* key,float def,float lo,float hi){char tmp[40],fallback[40];sprintf_s(fallback,"%.2f",def);GetPrivateProfileStringA("Selector",key,fallback,tmp,sizeof(tmp),path);float v=float(atof(tmp));return std::isfinite(v)?std::clamp(v,lo,hi):def;};
  settings.holdMs=int(value("HoldMilliseconds",220,150,1000));
  settings.forward=value("ForwardCm",45.7f,25,65)*.7f;settings.below=value("BelowEyesCm",14.3f,0,35)*.7f;
  settings.radius=value("RadiusCm",20,10,30)*.7f;settings.reach=value("TouchRadiusCm",7.9f,3,12)*.7f;
  settings.size=value("PreviewSizeCm",22.9f,10,40)*.7f;
  char tmp[40]{};GetPrivateProfileStringA("Seated","HeightOffsetCm","0",tmp,sizeof(tmp),path);heightOffset=std::clamp(float(atof(tmp))*.01f,-.5f,1.2f);
  GetPrivateProfileStringA("Seated","TargetEyeHeightCm","165",tmp,sizeof(tmp),path);desiredHeight=std::clamp(float(atof(tmp))*.01f,1.1f,2.1f);
 }
 Script* compile(const char* label,const char* text,bool expression=false){auto s=expression?scripts->expression(text):scripts->compile(text);log("compile %s: %s",label,s?"OK":"FAILED");if(!s)log("source: %s",text);return s;}
 bool init(){
  getPlayer=compile("player","player",true);getMenu=compile("menu","MenuMode",true);
  rootScale=compile("tracked root scale","player.GetNifBlockScale \"Scene Root\" 1",true);
  getEquipped=compile("equipped","player.GetEquippedObject 5",true);
  weaponOut=compile("weapon out","player.IsWeaponOut",true);
  holster=compile("holster","begin function {}\nplayer.SetWeaponOut 0\nSetFunctionValue 1\nend");
  draw=compile("draw","begin function {}\nplayer.SetWeaponOut 1\nSetFunctionValue 1\nend");
  getWeapons=compile("weapons","player.GetAllItems 40 1",true);getAid=compile("aid","player.GetAllItems 47 1",true);
  getName=compile("name","ref item\nbegin function {item}\nSetFunctionValue (GetName item)\nend");
  getModel=compile("model","ref item\nbegin function {item}\nSetFunctionValue (GetModelPath item)\nend");
  getCount=compile("count","ref item\nbegin function {item}\nSetFunctionValue (player.GetItemCount item)\nend");
  getDimension=compile("dimensions","ref item\nbegin function {item}\nSetFunctionValue (GetObjectDimensions X item + GetObjectDimensions Y item + GetObjectDimensions Z item)\nend");
  insert=compile("insert","string_var n\nbegin function {n}\nSetFunctionValue (InsertNode player 3 \"%z\" n)\nend");
  removeNode=compile("remove node","string_var n\nbegin function {n}\nSetFunctionValue (InsertNode player 2 \"%z\" n)\nend");
  attach=compile("attach","string_var n\nbegin function {n}\nSetFunctionValue (AttachModel player 3 \"%z\" n)\nend");
  detach=compile("detach","string_var n\nbegin function {n}\nSetFunctionValue (AttachModel player 2 \"%z\" n)\nend");
  equip=compile("equip or consume","ref item\nint weapon\nbegin function {item,weapon}\nif player.GetItemCount item > 0\nplayer.EquipItemAlt item 0 1\nif weapon\nplayer.SetWeaponOut 1\nendif\nSetFunctionValue 1\nelse\nSetFunctionValue 0\nendif\nend");
  notice=compile("notice","string_var text\nbegin function {text}\nMessageExAlt 2 \"%z\" text\nSetFunctionValue 1\nend");
  ready=getPlayer&&getMenu&&getWeapons&&getAid&&getName&&getModel&&getCount&&insert&&removeNode&&attach&&detach&&equip&&notice&&rootScale&&weaponOut&&holster&&draw;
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
 void clearPreviews(){for(auto& p:previews){p.pin.restore();if(p.attached)number(detach,p.attachment.c_str());if(p.inserted)number(removeNode,p.holder.c_str());p={};}}
 void clearAid(){
  aidHand=-1;if(!aidAttach.empty())number(detach,aidAttach.c_str());if(!aidInsert.empty())number(removeNode,aidInsert.c_str());aidAttach.clear();aidInsert.clear();heldAid={};triggerArmed=false;
 }
 void close(){clearPreviews();selectorOpen=false;openHand=-1;selected=-1;items.clear();touchSlot=-1;touchHand=-1;touchSince=0;uiEpoch++;}
 void holdAid(const Item& item,int hand){
  clearAid();if(weaponHand==hand){weaponHand=-1;number(holster);}
  aidInsert=std::string(hand?"Bip01 R Hand":"Bip01 L Hand")+"|SeatedHeldAid";
  aidAttach="SeatedHeldAid|*SCAid*"+item.model;
  if(!number(insert,aidInsert.c_str())||!number(attach,aidAttach.c_str())){clearAid();tell("This item's model could not be held");return;}
  auto root=scene::root(playerForm());auto node=scene::find(root,"SeatedHeldAid");
  if(!node){clearAid();tell("Tracked hand unavailable");return;}
  auto& local=scene::field<scene::Transform>(node,0x34);local.scale=std::clamp(item.scale*.65f,.06f,1.0f);local.p={0,2,0};scene::update(node);
  heldAid=item;aidHand=hand;triggerArmed=false;log("HELD AID %08X hand=%d count=%d (not consumed)",item.id,hand,item.count);
  tell(item.name+" in hand\nRelease, then press that hand's trigger to use\nB puts it away unused");
 }
 void selectItem(int index,int hand){
  if(index<0||index>=int(items.size()))return;Item chosen=items[index];bool weapon=openHand==1;close();
  if(number(getCount,chosen.form)<=0){tell("Item no longer in inventory");return;}
  if(!weapon){holdAid(chosen,hand);return;}
  clearAid();Element e;u32 equippedID=0;if(call(getEquipped,e)&&e.type==2&&e.value.form)equippedID=e.value.form->id;release(e);
  if(equippedID==chosen.id&&number(weaponOut)){weaponHand=-1;number(holster);log("TOUCH HOLSTER %08X",chosen.id);tell("Holstered: "+chosen.name);return;}
  weaponHand=hand;log("Draw request: %s",build_adapter::requestHandDraw(hand));double result=number(equip,chosen.form,1);
  log("TOUCH EQUIP %08X hand=%d result=%.0f",chosen.id,hand,result);tell(result?"Equipped: "+chosen.name:"Weapon could not be equipped");
 }
 bool buildPage(){
  clearPreviews();auto root=scene::root(playerForm());if(!root)return false;int displayed=0;
  for(int i=0;i<slots;i++){
   int index=page*slots+i;if(index>=int(items.size()))break;auto& item=items[index];auto& p=previews[i];p.holder="SeatedPick"+std::to_string(i);p.attachment=p.holder+"|*SC"+std::to_string(i)+"*"+item.model;
   if(p.attachment.size()>=230)continue;p.inserted=number(insert,p.holder.c_str())!=0;if(!p.inserted)continue;
   p.attached=number(attach,p.attachment.c_str())!=0;if(!p.attached)continue;
   auto node=scene::find(root,p.holder.c_str());if(!node)continue;
   float angle=2*pi*float(i)/slots;auto desired=wheelBasis;
   desired.p=wheelHead+scene::rotate(wheelBasis,{settings.radius*std::sin(angle),settings.forward,0})+Vec{0,0,-settings.below+settings.radius*std::cos(angle)};
   desired.scale=item.scale;if(!scene::setWorld(node,desired)||!p.pin.attach(node))continue;
   // Preview lifetime is retained explicitly, separate from the moving player.
   log("PIN %d %08X world=%.3f %.3f %.3f parent=%s",i,item.id,desired.p.x,desired.p.y,desired.p.z,scene::name(p.pin.anchor));displayed++;
  }
  selected=-1;touchSlot=-1;touchSince=0;openedAt=GetTickCount64();uiEpoch++;tell("Touch an item; touch your current weapon to holster");return displayed>0;
 }
 void open(int hand){
  if(openHand>=0)close();items.clear();auto player=playerForm();auto root=scene::root(player);if(!root)return;
  Vec head;if(!pos("Bip01 Head",1,head))return;wheelHead=head;wheelRoot=scene::world(root).p;wheelBasis=scene::world(root);wheelBasis.scale=1;wheelCell=scene::field<void*>(player,0x40);
  Element e;if(!call(hand==1?getWeapons:getAid,e)||e.type!=4||!e.value.array){release(e);tell(hand==1?"No weapons in inventory":"No consumables in inventory");return;}
  auto count=arrays->size(e.value.array);if(!count||count>4096){release(e);return;}std::vector<Element> values(count);
  if(!arrays->elements(e.value.array,values.data(),nullptr)){release(e);return;}
  for(auto& v:values){if(v.type==2&&v.value.form){Item item;item.form=v.value.form;item.id=item.form->id;item.name=string(getName,item.form);item.model=string(getModel,item.form);item.count=int(number(getCount,item.form));
   if(item.count>0){if(item.model.empty()){item.model=hand==1?"Weapons\\1HandPistol\\10mmPistol.NIF":"Clutter\\Chems\\Buffout01.NIF";item.name+=" (generic preview)";}
    float dim=float(number(getDimension,item.form));item.scale=dim>1?std::clamp(settings.size/dim,.04f,1.5f):.25f;items.push_back(std::move(item));}}
   release(v);
  }release(e);std::sort(items.begin(),items.end(),[](const Item&a,const Item&b){return a.name<b.name;});
  if(items.empty()){tell("No selectable items");return;}openHand=hand;page=0;selectorOpen=true;if(!buildPage())close();
 }
 void heightText(){char text[256];sprintf_s(text,"SEATED HEIGHT: %+d cm\nRight stick up/down adjusts | A calibrates to %d cm\nX resets | B saves and closes",int(std::round(heightOffset*100)),int(std::round(desiredHeight*100)));tell(text);}
 void saveHeight(){char value[32];sprintf_s(value,"%.1f",heightOffset*100);WritePrivateProfileStringA("Seated","HeightOffsetCm",value,settingsPath);log("HEIGHT saved offset=%s cm",value);}
 void tick(){
  if(!ready||!loaded){enabled=false;return;}auto now=GetTickCount64();if(now-lastLoop<10)return;lastLoop=now;
  Input current;{std::lock_guard<std::mutex> lock(inputMutex);current=input;}
  auto player=playerForm();auto root=scene::root(player);bool usable=root&&number(getMenu)==0&&now-current.time<500&&current.h[0].active&&current.h[1].active;
  enabled=usable;if(!usable){if(selectorOpen)close();if(aidHand>=0)clearAid();heightMenu=false;chordSince=0;previous=current;return;}
  const auto& l=current.h[0];const auto& r=current.h[1];const auto& oldL=previous.h[0];const auto& oldR=previous.h[1];
  bool b=r.secondary&&!oldR.secondary,a=r.primary&&!oldR.primary,x=l.primary&&!oldL.primary;
  if(l.stick&&r.stick){if(!chordSince)chordSince=now;if(!chordLatch&&now-chordSince>=600){if(selectorOpen)close();clearAid();heightMenu=true;chordLatch=true;uiEpoch++;heightText();}previous=current;return;}
  chordSince=0;if(!l.stick&&!r.stick)chordLatch=false;
  if(heightMenu){
   if(b){heightMenu=false;saveHeight();tell("Seated height saved");}
   else if(a&&physicalHeight>.2f){heightOffset=std::clamp(desiredHeight-physicalHeight.load(),-.5f,1.2f);heightText();}
   else if(x){heightOffset=0;heightText();}
   else if(std::abs(r.y)>.65f&&(std::abs(oldR.y)<=.65f||now-heightStepAt>300)){heightOffset=std::clamp(heightOffset+(r.y>0?.05f:-.05f),-.5f,1.2f);heightStepAt=now;heightText();}
   previous=current;return;
  }
  if(b){if(selectorOpen){close();tell("Selector closed");}else if(aidHand>=0){clearAid();tell("Item put away unused");}previous=current;return;}
  bool leftOpen=l.stick&&!oldL.stick,rightOpen=r.stick&&!oldR.stick;
  if(leftOpen||rightOpen){int hand=rightOpen?1:0;if(openHand==hand){close();tell("Selector closed");}else open(hand);previous=current;return;}
  if(selectorOpen){
   if(scene::field<void*>(player,0x40)!=wheelCell||scene::distance(scene::world(root).p,wheelRoot)>settings.walkAway){close();tell("Selector dismissed");previous=current;return;}
   Vec head;if(!pos("Bip01 Head",1,head)||scene::distance(head,wheelHead)>settings.walkAway){close();tell("Selector dismissed");previous=current;return;}
   if(a||x){int pages=int((items.size()+slots-1)/slots);page=(page+(a?1:pages-1))%pages;if(!buildPage())close();previous=current;return;}
   int pick=-1,hand=-1;float nearest=settings.reach;
   for(int h=0;h<2;h++){Vec hp;if(!pos(h?"Bip01 R Hand":"Bip01 L Hand",1,hp))continue;
    for(int i=0;i<slots;i++){auto node=previews[i].pin.node;if(!node)continue;float distance=scene::distance(hp,scene::world(node).p);if(distance<nearest){nearest=distance;pick=i;hand=h;}}}
   if(pick!=selected){selected=pick;if(pick>=0){auto& item=items[page*slots+pick];tell(item.name+" x"+std::to_string(item.count));}else tell("Touch an item");}
   if(pick!=touchSlot||hand!=touchHand){touchSlot=pick;touchHand=hand;touchSince=now;}
   // Short contact debounce rejects a one-frame sweep. No grip press required.
   if(pick>=0&&now-openedAt>180&&now-touchSince>=70)selectItem(page*slots+pick,hand);
  }else if(aidHand>=0){
   int hand=aidHand;auto trigger=current.h[hand].trigger;if(trigger<.15f)triggerArmed=true;
   if(triggerArmed&&trigger>.65f&&previous.h[hand].trigger<=.65f){auto item=heldAid;clearAid();double result=number(equip,item.form,0);log("USE AID %08X result=%.0f remaining=%.0f",item.id,result,number(getCount,item.form));tell(result?"Used: "+item.name:"Item unavailable");}
  }
  previous=current;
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
   if(cmd.rfind("expr ",0)==0){auto s=compile("test expression",cmd.c_str()+5,true);Element e;bool ok=call(s,e);log("TEST EXPR %s => ok=%d type=%u number=%g form=%08X",cmd.c_str()+5,ok,e.type,e.type==1?e.value.number:0,e.type==2&&e.value.form?e.value.form->id:0);release(e);}
   else {bool ok=consoleApi&&consoleApi->run(cmd.c_str(),nullptr);log("TEST CMD %s => %d",cmd.c_str(),ok);}
  }
 }
 void __cdecl message(Message* m){
  static bool seen[64]{};if(m->type<64&&!seen[m->type]){seen[m->type]=true;log("NVSE message %u dataLen=%u",m->type,m->len);}
  if(m->type==DeferredInit){init();return;}
  // xNVSE Serialization.cpp sends the boolean value cast to void*, not a pointer.
  if(m->type==PostLoadGame){loaded=m->data!=nullptr;log("PostLoadGame loaded=%d",loaded);return;}
  if(m->type==NewGame){loaded=true;log("NewGame");return;}
  if(m->type==PreLoadGame||m->type==ExitMenu||m->type==ExitGame){enabled=false;weaponHand=-1;if(selectorOpen)close();clearAid();heightMenu=false;loaded=false;return;}
  if(m->type==SaveGame){if(selectorOpen)close();clearAid();return;}
  if(m->type==MainLoop){testMailbox();tick();}
 }
}
extern "C" __declspec(dllexport) u32 __cdecl SC_Input(const char* name,int hand,int kind,float x,float y){
 if(hand<0||hand>1||!name)return 0;
 static std::atomic<bool> announced{false};if(!announced.exchange(true))log("OpenXR input bridge connected");
 bool active=(kind&8)!=0;kind&=7;
 bool stick=!strcmp(name,"thumbstick_click");
 {std::lock_guard<std::mutex> lock(inputMutex);input.time=GetTickCount64();auto& h=input.h[hand];
  if(stick){h.stick=x>.5f;h.active=active;}else if(!strcmp(name,"primary_click"))h.primary=x>.5f;else if(!strcmp(name,"secondary_click"))h.secondary=x>.5f;else if(!strcmp(name,"squeeze"))h.grip=x;else if(!strcmp(name,"trigger"))h.trigger=x;else if(!strcmp(name,"thumbstick")){h.x=x;h.y=y;}
 }
 if(!enabled.load())return 0;
 bool modal=selectorOpen.load()||heightMenu.load();int heldHand=aidHand.load();
 int control=stick?0:!strcmp(name,"primary_click")?1:!strcmp(name,"secondary_click")?2:!strcmp(name,"squeeze")?3:!strcmp(name,"trigger")?4:!strcmp(name,"thumbstick")?5:-1;
 if(control<0)return 0;
 bool pressed=kind==2?(x*x+y*y>.09f):x>.15f;
 bool owned=modal||stick||(heldHand==hand&&(control==3||control==4))||(heldHand>=0&&hand==1&&control==2);
 bool suppress=owned;
 {std::lock_guard<std::mutex> lock(inputMutex);auto& drain=controlDrain[hand][control];
  if(owned&&pressed)drain=true;if(drain){suppress=true;if(!pressed)drain=false;}}
 if(active&&weaponHand.load()==hand&&control==3)return 2;
 return suppress?1:0;
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){info->infoVersion=1;info->name="SeatedControls";info->version=1;return !nvse->isEditor&&nvse->runtime==0x040020D0&&nvse->version>=6;}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Load(const NVSE* nvse){
 std::string path=std::string(nvse->runtimeDirectory())+"SeatedControls.log";logfile=_fsopen(path.c_str(),"w",_SH_DENYNO);
 scripts=static_cast<Scripts*>(nvse->queryInterface(6));arrays=static_cast<Arrays*>(nvse->queryInterface(5));consoleApi=static_cast<Console*>(nvse->queryInterface(1));auto messaging=static_cast<Messaging*>(nvse->queryInterface(2));
 log("SeatedControls 1.1; runtime %08X; nvse %u",nvse->runtime,nvse->version);
 const char* reloadResult=build_adapter::disableManualReload();log("Automatic reload: %s",reloadResult);
 if(strncmp(reloadResult,"APPLIED:",8)){log("Unsupported TTWVR build; addon disabled");return false;}
 readSettings();
 log("Renderer isolation: %s",build_adapter::testDisableUpscaler());
 if(!scripts||!arrays||!messaging)return false;
 return messaging->listen(nvse->getPluginHandle(),"NVSE",message);
}
extern "C" __declspec(dllexport) u32 __cdecl SC_UI(char* text,u32 capacity){
 if(!text||capacity<2||!enabled.load())return 0;
 std::lock_guard<std::mutex> lock(displayMutex);
 if(displayText.empty()||(!selectorOpen.load()&&!heightMenu.load()&&GetTickCount64()>displayUntil))return 0;
 strncpy_s(text,capacity,displayText.c_str(),_TRUNCATE);return 1;
}

extern "C" __declspec(dllexport) float __cdecl SC_Height(float rawHeadHeight){if(rawHeadHeight>0)physicalHeight=rawHeadHeight;return heightOffset.load();}
extern "C" __declspec(dllexport) unsigned __cdecl SC_UIState(){return (uiEpoch.load()<<2)|(selectorOpen.load()?1:0)|(heightMenu.load()?2:0);}
