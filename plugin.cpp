#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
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
 InventoryRef*(__cdecl* inventoryRef)(u32)=nullptr;
 FILE* logfile=nullptr;std::mutex logMutex,inputMutex,displayMutex;
 std::string displayText;ULONGLONG displayUntil=0;
 std::atomic<bool> enabled{false},selectorOpen{false},heightMenu{false},showSelectorPopups{false};
 std::atomic<bool> weaponTransition{false};
 std::atomic<int> weaponHand{-1},aidHand{-1};std::atomic<float> heightOffset{0},physicalHeight{0};
 std::atomic<unsigned> uiEpoch{0};bool controlDrain[2][6]{};
 char settingsPath[MAX_PATH]{};float desiredHeight=1.65f;

 struct Hand {bool active=false,stick=false,primary=false,secondary=false;float grip=0,trigger=0,x=0,y=0;};
 struct Input {Hand h[2];scene::Vec head;bool headValid=false;ULONGLONG time=0;} input,previous;
 bool ready=false,loaded=false,waitingRelease=false;int openHand=-1,page=0,selected=-1;
 struct Settings {float forward=32,below=10,radius=14,reach=2.1f,size=16,capSize=8.4f,walkAway=85;} settings;
 ULONGLONG heldSince[2]{},lastLoop=0,lastAnnounce=0;
 constexpr int slots=6,capSlot=slots,previewCount=slots+1;constexpr float pi=3.14159265359f;
 using Vec=scene::Vec;
 Vec wheelHead, wheelRoot,wheelXRHead;bool wheelXRValid=false;scene::Transform wheelBasis{};void* wheelCell=nullptr;
 ULONGLONG openedAt=0,touchSince=0,chordSince=0,heightStepAt=0;int touchSlot=-1,touchHand=-1;bool chordLatch=false,triggerArmed=false;
 struct Item {Form* form=nullptr;u32 id=0;std::string name,model;int count=0;float scale=.25f;};
 std::vector<Item> items;Item heldAid;Form* selectedRef=nullptr;std::atomic<bool> aidGripLatch{false};
 bool pendingAid=false,aidDropPending=false;ULONGLONG aidDeadline=0;
 Item pendingWeapon;int pendingHand=-1,pendingStage=0;ULONGLONG pendingAt=0;
 u32 selectedWeaponID=0;ULONGLONG redrawAfter=0;
 Script *dialogueTarget=nullptr,*combatDisabled=nullptr,*playerDead=nullptr;
 struct Preview {std::string holder,attachment;bool inserted=false,attached=false;scene::WorldPin pin;std::vector<scene::Box> mesh;};
 Preview previews[previewCount];
 bool touchMustLeave[2][previewCount]{};
 Script* getCap=nullptr;
 Script *getPlayer=nullptr,*getMenu=nullptr,*getWeapons=nullptr,*getAid=nullptr,*getName=nullptr,*getModel=nullptr,*getCount=nullptr,*getDimension=nullptr,*rootScale=nullptr,*getEquipped=nullptr,*weaponOut=nullptr,*holster=nullptr,*draw=nullptr;
 Script *insert=nullptr,*removeNode=nullptr,*attach=nullptr,*detach=nullptr,*translate=nullptr,*scale=nullptr,*position=nullptr,*equip=nullptr,*notice=nullptr;
 Script *getInventoryRefs=nullptr,*moveRef=nullptr,*takeRef=nullptr;
 void log(const char* fmt,...){std::lock_guard<std::mutex> lock(logMutex);if(!logfile)return;fprintf(logfile,"[%llu] ",GetTickCount64());va_list ap;va_start(ap,fmt);vfprintf(logfile,fmt,ap);va_end(ap);fputc('\n',logfile);fflush(logfile);}
 void release(Element& e){if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);e={};}
 template<typename... Args> bool call(Script* s,Element& out,Args... args){if(!s)return false;return scripts->call(s,nullptr,nullptr,&out,sizeof...(args),args...);}
 template<typename... Args> double number(Script* s,Args... args){Element e;bool ok=call(s,e,args...);double value=ok&&e.type==1?e.value.number:0;release(e);return value;}
 template<typename... Args> std::string string(Script* s,Args... args){Element e;std::string value;if(call(s,e,args...)&&e.type==3&&e.value.string)value=e.value.string;release(e);return value;}
 u32 bits(float f){u32 b;memcpy(&b,&f,4);return b;}
 void tell(const std::string& s,bool height=false){
  if(!height&&!showSelectorPopups){std::lock_guard<std::mutex> lock(displayMutex);displayText.clear();log("UI (muted): %s",s.c_str());return;}
  {std::lock_guard<std::mutex> lock(displayMutex);
   displayText=openHand>=0?std::string(openHand==1?"WEAPONS":"CONSUMABLES")+"   "+std::to_string(page+1)+" / "+std::to_string(std::max(1,int((items.size()+slots-1)/slots)))+"\n"+s+"\nTouch to select | Center cap clears hand | B close":s;
   displayUntil=GetTickCount64()+2200;}
  if(notice){Element e;call(notice,e,s.c_str());release(e);}log("UI: %s",s.c_str());
 }
 void readSettings(){
  char path[MAX_PATH]{};GetModuleFileNameA(GetModuleHandleA("SeatedControls.dll"),path,MAX_PATH);
  auto dot=strrchr(path,'.');if(dot)strcpy_s(dot,5,".ini");strcpy_s(settingsPath,path);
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
  settings.forward=value("ForwardCm",45.7f,25,65)*.7f;settings.below=value("BelowEyesCm",14.3f,0,35)*.7f;
  settings.radius=value("RadiusCm",20,10,30)*.7f;settings.reach=value("TouchRadiusCm",3.f,1,8)*.7f;
  settings.size=value("PreviewSizeCm",22.9f,10,40)*.7f;
  settings.capSize=value("CenterCapSizeCm",12,6,16)*.7f;
  showSelectorPopups=GetPrivateProfileIntA("UI","ShowSelectorPopups",0,path)!=0;
  char tmp[40]{};GetPrivateProfileStringA("Seated","HeightOffsetCm","0",tmp,sizeof(tmp),path);heightOffset=std::clamp(float(atof(tmp))*.01f,-.5f,1.2f);
  GetPrivateProfileStringA("Seated","TargetEyeHeightCm","165",tmp,sizeof(tmp),path);desiredHeight=std::clamp(float(atof(tmp))*.01f,1.1f,2.1f);
 }
 bool enableInputLayer(){
  wchar_t path[MAX_PATH]{};if(!GetModuleFileNameW(GetModuleHandleW(L"SeatedControls.dll"),path,MAX_PATH))return false;
  auto slash=wcsrchr(path,L'\\');if(!slash)return false;*slash=0;
  std::wstring dir=std::wstring(path)+L"\\SeatedControls";
  if(GetFileAttributesW((dir+L"\\SeatedInput.json").c_str())==INVALID_FILE_ATTRIBUTES)return false;
  auto append=[](const wchar_t* name,const std::wstring& token){
   DWORD n=GetEnvironmentVariableW(name,nullptr,0);std::vector<wchar_t> old(n?n:1);
   if(n)GetEnvironmentVariableW(name,old.data(),n);std::wstring value=old.data();
   if((L";"+value+L";").find(L";"+token+L";")!=std::wstring::npos)return true;
   if(!value.empty())value+=L';';value+=token;return SetEnvironmentVariableW(name,value.c_str())!=0;
  };
  // xNVSE loads us before TTWVR creates its XR instance. Process-local discovery
  // makes an ordinary MO2 archive install sufficient; no registry changes.
  return append(L"XR_API_LAYER_PATH",dir)&&append(L"XR_ENABLE_API_LAYERS",L"XR_APILAYER_LOCAL_seated_controls");
 }
 Script* compile(const char* label,const char* text,bool expression=false){auto s=expression?scripts->expression(text):scripts->compile(text);log("compile %s: %s",label,s?"OK":"FAILED");if(!s)log("source: %s",text);return s;}
 bool init(){
  getPlayer=compile("player","player",true);getMenu=compile("menu","MenuMode",true);
  getCap=compile("center bottle cap","Caps001",true);
  rootScale=compile("tracked root scale","player.GetNifBlockScale \"Scene Root\" 1",true);
  getEquipped=compile("equipped","player.GetEquippedObject 5",true);
  weaponOut=compile("weapon out","player.IsWeaponOut",true);
  dialogueTarget=compile("dialogue target","GetDialogueTarget",true);
  combatDisabled=compile("combat controls disabled","GetPlayerControlsDisabled 0 1 0 0 0 0 0",true);
  playerDead=compile("player dead","player.GetDead",true);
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
  getInventoryRefs=compile("owned item instances","ref item\nbegin function {item}\nSetFunctionValue (player.GetInvRefsForItem item)\nend");
  moveRef=compile("position selected item","ref target\nfloat x\nfloat y\nfloat z\nbegin function {target,x,y,z}\ntarget.MoveTo player\ntarget.SetPos X x\ntarget.SetPos Y y\ntarget.SetPos Z z\nSetFunctionValue 1\nend");
  takeRef=compile("return selected item","ref target\nbegin function {target}\ntarget.Activate player\nSetFunctionValue 1\nend");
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
 void clearPreviews(){for(auto& p:previews){p.pin.restore();if(p.attached)number(detach,p.attachment.c_str());if(p.inserted)number(removeNode,p.holder.c_str());p={};}}
 void forgetHeldAid(){aidHand=-1;aidGripLatch=false;aidDropPending=false;selectedRef=nullptr;heldAid={};}
 void clearAid(){
  if(aidHand>=0){
   if(heldAid.id==0x15169)build_adapter::clearStim(playerForm());
   else if(selectedRef&&build_adapter::grabbedItem()==selectedRef)build_adapter::stowGrab(playerForm());
   else if(selectedRef&&aidDropPending)number(takeRef,selectedRef);
  }
  forgetHeldAid();
 }
 void close(){clearPreviews();selectorOpen=false;openHand=-1;selected=-1;items.clear();touchSlot=-1;touchHand=-1;touchSince=0;uiEpoch++;}
 InventoryRef* ownedInstance(Form* item){
  InventoryRef* result=nullptr;Element e;
  if(call(getInventoryRefs,e,item)&&e.type==4&&e.value.array){Element first,key;key.type=1;key.value.number=0;
   if(arrays->get(e.value.array,key,first)&&first.type==2&&first.value.form)result=inventoryRef(first.value.form->id);release(first);}
  release(e);return result&&result->type==item&&result->container==playerForm()?result:nullptr;
 }
 bool holdAid(const Item& item){
  heldAid=item;aidHand=1;aidGripLatch=true;
  if(item.id==0x15169){if(!build_adapter::selectStim(playerForm())){clearAid();return false;}log("NATIVE STIM selected right count=%.0f",number(getCount,item.form));return true;}
  auto instance=ownedInstance(item.form);if(!instance){clearAid();return false;}
  double count=number(getCount,item.form);selectedRef=static_cast<Form*>(build_adapter::dropOneAid(playerForm(),item.form,instance->extra));
  if(selectedRef){instance->removed=true;aidDropPending=true;}
  if(number(getCount,item.form)!=count-1){clearAid();return false;}
  if(!selectedRef){log("NATIVE AID drop could not resolve new reference; item remains in world");clearAid();return false;}
  auto palm=scene::palm(scene::root(playerForm()),1);number(moveRef,selectedRef,bits(palm.x),bits(palm.y),bits(palm.z));
  log("NATIVE AID dropped %08X ref=%08X for right hand",item.id,selectedRef->id);return true;
 }
 void selectItem(int index){
  constexpr int hand=1; // Either hand may touch; selected items always go right.
  if(index<0||index>=int(items.size()))return;Item chosen=items[index];bool weapon=openHand==1;close();
  if(number(getCount,chosen.form)<=0){tell("Item no longer in inventory");return;}
  clearAid();selectedWeaponID=0;Element e;u32 equippedID=0;if(call(getEquipped,e)&&e.type==2&&e.value.form)equippedID=e.value.form->id;release(e);
  build_adapter::clearStim(playerForm());build_adapter::stowGrab(playerForm());
  if(weapon&&equippedID==chosen.id&&number(weaponOut)){weaponHand=-1;number(holster);log("TOUCH HOLSTER %08X",chosen.id);tell("Holstered: "+chosen.name);return;}
  // Give TTWVR a native holster frame before replacing its held scene object.
  // Arming draw before EquipItemAlt can be cancelled by the original mod's
  // weapon-change cleanup, especially when switching hands at the same time.
  weaponHand=-1;number(holster);pendingWeapon=chosen;pendingAid=!weapon;pendingHand=hand;pendingStage=1;pendingAt=GetTickCount64()+100;weaponTransition=true;
 }
 void selectNone(){
  close();weaponTransition=false;pendingWeapon={};pendingAid=false;selectedWeaponID=0;
  clearAid();build_adapter::clearStim(playerForm());build_adapter::stowGrab(playerForm());
  weaponHand=-1;number(holster);log("TOUCH NEUTRAL: native holster/stow");tell("Hands empty");
 }
 bool buildPage(){
  clearPreviews();for(auto& hand:touchMustLeave)for(auto& slot:hand)slot=true;auto root=scene::root(playerForm());if(!root)return false;int displayed=0;
  Item cap;Element e;if(call(getCap,e)&&e.type==2&&e.value.form){cap.form=e.value.form;cap.id=cap.form->id;cap.model=string(getModel,cap.form);}release(e);
  for(int i=0;i<previewCount;i++){
   bool neutral=i==capSlot;int index=page*slots+i;if(!neutral&&index>=int(items.size()))continue;auto& item=neutral?cap:items[index];if(item.model.empty())continue;
   auto& p=previews[i];p.holder="SeatedPick"+std::to_string(i);p.attachment=p.holder+"|*SC"+std::to_string(i)+"*"+item.model;
   if(p.attachment.size()>=230)continue;p.inserted=number(insert,p.holder.c_str())!=0;if(!p.inserted)continue;
   p.attached=number(attach,p.attachment.c_str())!=0;if(!p.attached)continue;
   auto node=scene::find(root,p.holder.c_str());if(!node)continue;
   float angle=2*pi*float(i)/slots;auto desired=wheelBasis;
   desired.p=wheelHead+scene::rotate(wheelBasis,{settings.radius*std::sin(angle),settings.forward,0})+Vec{0,0,-settings.below+settings.radius*std::cos(angle)};
   if(neutral){
    desired.p=wheelHead+scene::rotate(wheelBasis,{0,settings.forward,0})+Vec{0,0,-settings.below};
    // The cap is authored flat on Z. Present its top toward the player (-Y).
    for(int r=0;r<3;r++){desired.r[r][1]=wheelBasis.r[r][2];desired.r[r][2]=-wheelBasis.r[r][1];}
   }
   desired.scale=neutral?1.f:item.scale;if(!scene::setWorld(node,desired))continue;scene::boxes(node,p.mesh);
   if(neutral&&!p.mesh.empty()){
    Vec extent;scene::boxCenter(p.mesh,&extent);float diameter=std::max({extent.x,extent.y,extent.z});
    if(diameter>.001f){desired.scale=settings.capSize/diameter;if(!scene::setWorld(node,desired))continue;}
   }
   if(!p.mesh.empty()){auto centered=desired;centered.p=centered.p+desired.p-scene::boxCenter(p.mesh);if(!scene::setWorld(node,centered))continue;}
   if(!p.pin.attach(node))continue;
   // Preview lifetime is retained explicitly, separate from the moving player.
   log("PIN %d %08X world=%.3f %.3f %.3f parent=%s",i,item.id,desired.p.x,desired.p.y,desired.p.z,scene::name(p.pin.anchor));displayed++;
  }
  selected=-1;touchSlot=-1;touchSince=0;openedAt=GetTickCount64();tell(openHand==1?"Touch to equip; center cap clears your hand":"Touch to hold; center cap returns held aid");return displayed>0;
 }
 void open(int hand){
  if(openHand>=0)close();items.clear();auto player=playerForm();auto root=scene::root(player);if(!root)return;
  Vec head;if(!pos("Bip01 Head",1,head))return;wheelHead=head;wheelRoot=scene::world(root).p;wheelBasis=scene::world(root);wheelBasis.scale=1;wheelCell=scene::cell(player);
  {std::lock_guard<std::mutex> lock(inputMutex);wheelXRHead=input.head;wheelXRValid=input.headValid;}
  Element e;if(!call(hand==1?getWeapons:getAid,e)||(e.type!=4&&!(e.type==1&&e.value.number==0))){release(e);tell("Inventory unavailable");return;}
  // JIP returns a null array (or numeric zero) for an empty category. The cap
  // remains usable without any outer items; no owned cap is required either.
  auto count=e.type==4&&e.value.array?arrays->size(e.value.array):0;if(count>4096){release(e);return;}std::vector<Element> values(count);
  if(count&&!arrays->elements(e.value.array,values.data(),nullptr)){release(e);return;}
  for(auto& v:values){if(v.type==2&&v.value.form){Item item;item.form=v.value.form;item.id=item.form->id;item.name=string(getName,item.form);item.model=string(getModel,item.form);item.count=int(number(getCount,item.form));
   if(item.count>0&&(hand==1||!(item.form->flags&0x400))){if(item.model.empty()){item.model=hand==1?"Weapons\\1HandPistol\\10mmPistol.NIF":"Clutter\\Chems\\Buffout01.NIF";item.name+=" (generic preview)";}
    float dim=float(number(getDimension,item.form));item.scale=dim>1?std::clamp(settings.size/dim,.04f,1.5f):.25f;items.push_back(std::move(item));}}
   release(v);
  }release(e);std::sort(items.begin(),items.end(),[](const Item&a,const Item&b){return a.name<b.name;});
  openHand=hand;page=0;uiEpoch++;selectorOpen=true;if(!buildPage())close();
 }
 void heightText(){char text[320];sprintf_s(text,"SEATED HEIGHT: %+d cm | Y: selector popups %s\nRight stick up/down adjusts | A calibrates to %d cm\nX resets | B saves and closes",int(std::round(heightOffset*100)),showSelectorPopups?"ON":"OFF",int(std::round(desiredHeight*100)));tell(text,true);}
 void saveHeight(){char value[32];sprintf_s(value,"%.1f",heightOffset*100);WritePrivateProfileStringA("Seated","HeightOffsetCm",value,settingsPath);log("HEIGHT saved offset=%s cm",value);}
 void tick(){
  if(!ready||!loaded){enabled=false;return;}auto now=GetTickCount64();if(now-lastLoop<10)return;lastLoop=now;
  Input current;{std::lock_guard<std::mutex> lock(inputMutex);current=input;}
  auto player=playerForm();auto root=scene::root(player);bool usable=root&&number(getMenu)==0&&now-current.time<500&&current.h[0].active&&current.h[1].active;
  enabled=usable;if(!usable){redrawAfter=now+250;if(selectorOpen)close();if(aidDropPending)forgetHeldAid();heightMenu=false;chordSince=0;weaponTransition=false;pendingWeapon={};previous=current;return;}
  if(weaponTransition){
   if(now>=pendingAt){
    if(pendingAid){
     if(pendingStage==1){
      if(!holdAid(pendingWeapon)){weaponTransition=false;tell("Item could not be placed in hand");}
      else if(pendingWeapon.id==0x15169){weaponTransition=false;tell("Stimpak ready in right hand");}
      else {pendingStage=3;pendingAt=now+150;aidDeadline=now+2000;}
     }else{
      Vec head;int result=0;if(pos("Bip01 Head",1,head))result=build_adapter::grabSelected(playerForm(),&head.x,selectedRef);
      if(build_adapter::grabbedItem()==selectedRef&&build_adapter::grabbedHand()==1){aidDropPending=false;weaponTransition=false;log("NATIVE AID handoff %08X result=%d",heldAid.id,result);tell(heldAid.name+" in right hand");}
      else if(now>=aidDeadline){clearAid();weaponTransition=false;tell("Item returned to inventory; native handoff unavailable");}
      else {pendingAt=now+100;auto palm=scene::palm(root,1);number(moveRef,selectedRef,bits(palm.x),bits(palm.y),bits(palm.z));}
     }
    }else if(pendingStage==1){double result=number(equip,pendingWeapon.form,0);number(holster);log("TOUCH EQUIP %08X hand=%d result=%.0f",pendingWeapon.id,pendingHand,result);
     if(!result){weaponTransition=false;tell("Weapon could not be equipped");}else{pendingStage=2;pendingAt=now+100;}
    }else{weaponHand=pendingHand;selectedWeaponID=pendingWeapon.id;redrawAfter=now+1000;log("Draw request: %s",build_adapter::requestHandDraw(pendingHand));number(draw);weaponTransition=false;tell("Equipped: "+pendingWeapon.name);pendingWeapon={};}
   }previous=current;return;
  }
  // Remember only selection intent, never an inventory copy or save record.
  // TTWVR may holster on dialogue/menu teardown after our forced grip stops.
  // Resume its native draw only for the same equipped weapon in live gameplay.
  if(selectedWeaponID&&weaponHand==1&&now>=redrawAfter&&dialogueTarget&&combatDisabled&&playerDead){
   Element equipped;u32 id=0;if(call(getEquipped,equipped)&&equipped.type==2&&equipped.value.form)id=equipped.value.form->id;release(equipped);
   if(id!=selectedWeaponID){selectedWeaponID=0;weaponHand=-1;}
   else if(!selectorOpen&&!heightMenu&&!number(weaponOut)){
    Element target;bool talking=call(dialogueTarget,target)&&target.type==2&&target.value.form;release(target);
    if(!talking&&!number(combatDisabled)&&!number(playerDead)){
     log("RESUME selected weapon %08X: %s",id,build_adapter::requestHandDraw(1));number(draw);redrawAfter=now+1000;
    }
   }
  }
  const auto& l=current.h[0];const auto& r=current.h[1];const auto& oldL=previous.h[0];const auto& oldR=previous.h[1];
  bool b=r.secondary&&!oldR.secondary,a=r.primary&&!oldR.primary,x=l.primary&&!oldL.primary,y=l.secondary&&!oldL.secondary;
  if(l.stick&&r.stick){if(!chordSince)chordSince=now;if(!chordLatch&&now-chordSince>=600){if(selectorOpen)close();heightMenu=true;chordLatch=true;uiEpoch++;heightText();}previous=current;return;}
  chordSince=0;if(!l.stick&&!r.stick)chordLatch=false;
  if(heightMenu){
   if(b){heightMenu=false;saveHeight();tell("Seated height saved",true);}
   else if(y){showSelectorPopups=!showSelectorPopups.load();WritePrivateProfileStringA("UI","ShowSelectorPopups",showSelectorPopups?"1":"0",settingsPath);heightText();}
   else if(a&&physicalHeight>.2f){heightOffset=std::clamp(desiredHeight-physicalHeight.load(),-.5f,1.2f);heightText();}
   else if(x){heightOffset=0;heightText();}
   else if(std::abs(r.y)>.65f&&(std::abs(oldR.y)<=.65f||now-heightStepAt>300)){heightOffset=std::clamp(heightOffset+(r.y>0?.05f:-.05f),-.5f,1.2f);heightStepAt=now;heightText();}
   previous=current;return;
  }
  if(b&&selectorOpen){close();tell("Selector closed");previous=current;return;}
  bool leftOpen=l.stick&&!oldL.stick,rightOpen=r.stick&&!oldR.stick;
  if(leftOpen||rightOpen){int hand=rightOpen?1:0;if(openHand==hand){close();tell("Selector closed");}else open(hand);previous=current;return;}
  if(selectorOpen){
   if(wheelXRValid&&current.headValid&&scene::distance(current.head,wheelXRHead)>1.2f){close();tell("Selector dismissed");previous=current;return;}
   if(l.x*l.x+l.y*l.y>.16f){close();tell("Selector dismissed");previous=current;return;}
   if(scene::cell(player)!=wheelCell||scene::distance(scene::world(root).p,wheelRoot)>settings.walkAway){close();tell("Selector dismissed");previous=current;return;}
   Vec head;if(!pos("Bip01 Head",1,head)||scene::distance(head,wheelHead)>settings.walkAway){close();tell("Selector dismissed");previous=current;return;}
   if(a||x){int pages=std::max(1,int((items.size()+slots-1)/slots));page=(page+(a?1:pages-1))%pages;if(!buildPage())close();previous=current;return;}
   int pick=-1,hand=-1;float nearest=settings.reach;
   for(int h=0;h<2;h++){Vec hp;if(!pos(h?"Bip01 R Hand":"Bip01 L Hand",1,hp))continue;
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
   if(!held)forgetHeldAid();
   else if(r.grip>.65f)aidGripLatch=false; // Real grip resumes normal release/backpack behavior.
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
   if(cmd=="sc_state"){
    std::ofstream state(std::string(dir)+"\\addon-state.json");auto rig=scene::root(playerForm());
    state<<"{\"pid\":"<<GetCurrentProcessId()<<",\"openHand\":"<<openHand<<",\"aidHand\":"<<aidHand.load()<<",\"weaponHand\":"<<weaponHand.load()<<",\"heightMenu\":"<<(heightMenu?"true":"false")<<",\"heightOffset\":"<<heightOffset.load()<<",\"physicalHeight\":"<<physicalHeight.load()<<",\"menu\":"<<number(getMenu)<<",\"uiEpoch\":"<<uiEpoch.load();
    auto grab=static_cast<Form*>(build_adapter::grabbedItem());auto grabRoot=scene::root(grab);
    state<<",\"nativeStimHand\":"<<build_adapter::stimHand()<<",\"nativeGrabHand\":"<<build_adapter::grabbedHand()<<",\"nativeGrabRef\":"<<(grab?grab->id:0)<<",\"nativeGrabScale\":"<<(grabRoot?scene::world(grabRoot).scale:0)<<",\"aidGripLatch\":"<<(aidGripLatch?"true":"false");
    auto vec=[&](Vec p){state<<"["<<p.x<<","<<p.y<<","<<p.z<<"]";};
    state<<",\"hands\":[";for(int h=0;h<2;h++){if(h)state<<",";auto wrist=scene::find(rig,h?"Bip01 R Hand":"Bip01 L Hand");vec(wrist?scene::world(wrist).p:Vec{});}state<<"],\"palms\":[";vec(scene::palm(rig,0));state<<",";vec(scene::palm(rig,1));
    state<<"],\"previews\":[";bool first=true;for(int i=0;i<previewCount;i++){auto& p=previews[i];if(!p.pin.node)continue;if(!first)state<<",";first=false;state<<"{\"slot\":"<<i<<",\"form\":"<<(i==capSlot?15:items[page*slots+i].id)<<",\"center\":";Vec extent;vec(p.mesh.empty()?scene::world(p.pin.node).p:scene::boxCenter(p.mesh,&extent));state<<",\"extent\":";vec(extent);state<<"}";}state<<"]";
    {std::lock_guard<std::mutex> lock(displayMutex);state<<",\"selectorPopups\":"<<(showSelectorPopups?"true":"false")<<",\"popupVisible\":"<<(!displayText.empty()&&(selectorOpen||heightMenu||GetTickCount64()<=displayUntil)?"true":"false");}
    state<<"}";log("TEST STATE captured");
   }
   else if(cmd.rfind("expr ",0)==0){auto s=compile("test expression",cmd.c_str()+5,true);Element e;bool ok=call(s,e);log("TEST EXPR %s => ok=%d type=%u number=%g form=%08X",cmd.c_str()+5,ok,e.type,e.type==1?e.value.number:0,e.type==2&&e.value.form?e.value.form->id:0);release(e);}
   else {bool ok=consoleApi&&consoleApi->run(cmd.c_str(),nullptr);log("TEST CMD %s => %d",cmd.c_str(),ok);}
  }
 }
 void __cdecl message(Message* m){
  static bool seen[64]{};if(m->type<64&&!seen[m->type]){seen[m->type]=true;log("NVSE message %u dataLen=%u",m->type,m->len);}
  if(m->type==DeferredInit){init();return;}
  // xNVSE Serialization.cpp sends the boolean value cast to void*, not a pointer.
  if(m->type==PostLoadGame){loaded=m->data!=nullptr;log("PostLoadGame loaded=%d",loaded);return;}
  if(m->type==NewGame){loaded=true;forgetHeldAid();log("NewGame");return;}
  // Native TTWVR owns held-item save/load and teardown. Only discard addon
  // pointers here; never activate/stow a native object during lifecycle events.
  if(m->type==PreLoadGame||m->type==ExitMenu||m->type==ExitGame){enabled=false;weaponHand=-1;selectedWeaponID=0;weaponTransition=false;pendingWeapon={};if(selectorOpen)close();forgetHeldAid();heightMenu=false;loaded=false;return;}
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
 bool modal=selectorOpen.load()||heightMenu.load()||weaponTransition.load();int heldHand=aidHand.load();
 int control=stick?0:!strcmp(name,"primary_click")?1:!strcmp(name,"secondary_click")?2:!strcmp(name,"squeeze")?3:!strcmp(name,"trigger")?4:!strcmp(name,"thumbstick")?5:-1;
 if(control<0)return 0;
 bool pressed=kind==2?(x*x+y*y>.09f):x>.15f;
 bool locomotion=selectorOpen.load()&&!heightMenu.load()&&hand==0&&control==5;
 bool owned=(modal&&!locomotion)||stick;
 bool suppress=owned;
 {std::lock_guard<std::mutex> lock(inputMutex);auto& drain=controlDrain[hand][control];
  if(owned&&pressed)drain=true;if(drain){suppress=true;if(!pressed)drain=false;}}
 if(active&&weaponHand.load()==hand&&control==3)return 2;
 if(active&&heldHand==hand&&aidGripLatch.load()&&control==3)return 2;
 return suppress?1:0;
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){info->infoVersion=1;info->name="SeatedControls";info->version=2;return !nvse->isEditor&&nvse->runtime==0x040020D0&&nvse->version>=6;}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Load(const NVSE* nvse){
 std::string path=std::string(nvse->runtimeDirectory())+"SeatedControls.log";logfile=_fsopen(path.c_str(),"w",_SH_DENYNO);
 scripts=static_cast<Scripts*>(nvse->queryInterface(6));arrays=static_cast<Arrays*>(nvse->queryInterface(5));consoleApi=static_cast<Console*>(nvse->queryInterface(1));auto messaging=static_cast<Messaging*>(nvse->queryInterface(2));
 if(auto data=static_cast<DataInterface*>(nvse->queryInterface(7)))inventoryRef=reinterpret_cast<InventoryRef*(__cdecl*)(u32)>(data->function(2));
 log("SeatedControls 1.2.1; runtime %08X; nvse %u",nvse->runtime,nvse->version);
 if(!scripts||!arrays||!messaging||!inventoryRef||!build_adapter::verifiedTTWVR(GetModuleHandleW(L"TTWVR.dll")))return false;
 if(!enableInputLayer()){log("Input layer missing; reinstall the complete addon archive");return false;}
 log("OpenXR input layer enabled for this process");
 readSettings();
 if(!messaging->listen(nvse->getPluginHandle(),"NVSE",message))return false;
 const char* reloadResult=build_adapter::disableManualReload();log("Automatic reload: %s",reloadResult);
 if(strncmp(reloadResult,"APPLIED:",8)){log("Unsupported TTWVR build; addon disabled");return false;}
 // No failure/unload path after publishing our process-lifetime default strings.
 log("Renderer isolation: %s",build_adapter::testDisableUpscaler());
 return true;
}
extern "C" __declspec(dllexport) u32 __cdecl SC_UI(char* text,u32 capacity){
 if(!text||capacity<2||!enabled.load())return 0;
 std::lock_guard<std::mutex> lock(displayMutex);
 if(displayText.empty()||(!selectorOpen.load()&&!heightMenu.load()&&GetTickCount64()>displayUntil))return 0;
 strncpy_s(text,capacity,displayText.c_str(),_TRUNCATE);return 1;
}

extern "C" __declspec(dllexport) float __cdecl SC_Height(float rawHeadHeight){if(rawHeadHeight>0)physicalHeight=rawHeadHeight;return heightOffset.load();}
extern "C" __declspec(dllexport) void __cdecl SC_Head(float x,float y,float z){std::lock_guard<std::mutex> lock(inputMutex);input.head={x,y,z};input.headValid=std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}
extern "C" __declspec(dllexport) unsigned __cdecl SC_UIState(){return (uiEpoch.load()<<2)|(selectorOpen.load()?1:0)|(heightMenu.load()?2:0);}
