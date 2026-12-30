// Playable races in the flat game. The rules are the ones of the headset game; this
// part gives them what they need there: a clock, messages, a key and an MCM page.
// With the headset program loaded it stays off, and the field inventory plugin has them.
#include "../flat_script.hpp"
#include <algorithm>
#include <cmath>
#include "../biped_model_adapter.hpp"
#include "../robot_power.hpp"
#include "../workshop-native-adapter.hpp"

namespace {
using namespace flat;
std::string settingsFile;

u32 bits(float f){
 u32 b;
 memcpy(&b,&f,4);
 return b;
}

Script *notice=nullptr,*getMenu=nullptr,*getCount=nullptr;
void tell(const std::string& text){
 number(notice,text.c_str());
 log("UI: %s",text.c_str());
}

// The rules can follow a tracked stick through the race list. A flat player has none.
struct Hand {float x=0,y=0;};
struct Input {Hand h[2];};

namespace race_host {
 constexpr bool headset=false;
 bool present(){return true;}
 bool supported(){return true;}   // xNVSE has checked the game itself: see NVSEPlugin_Query
 Form* lookup(unsigned id){return workshop_native::lookup(id);}
}
#include "../playable_races.inl"
#include "../robot_repair_rules.inl"
namespace robot_repair {void sound(int tone){number(effects,tone);}}

constexpr int DefaultKey=65;   // F7, unused by the game
int menuKey=DefaultKey;
bool keyWasDown=false,robotBefore=false,greeted=false;
Script *inStartMenu=nullptr,*keyDown=nullptr,*ask=nullptr,*takeAnswer=nullptr,*takeRepair=nullptr,
       *greetOnce=nullptr,*markFlat=nullptr,*joinMcm=nullptr,*mcmPage=nullptr;
std::string status;

namespace choice {
enum Choice {MutantSize,MutantKit,Repair};
}
using choice::Choice;

std::string act(Choice wanted){
 using namespace playable_races;
 if(number(isChild)&&wanted!=choice::Repair)return "Finish childhood first.";
 switch(wanted){
 case choice::MutantSize:
  fullSize=!fullSize;
  sizeAt=0;
  WritePrivateProfileStringA("Races","FullSizeMutant",fullSize?"1":"0",settingsFile.c_str());
  return fullSize?"You stand at full mutant height.":"You stand at human height.";
 case choice::MutantKit:
  if(current!=2)return "Only a super mutant can wear that armor.";
  if(number(claimed))return "Kit claimed. Loot mutants for more armor.";
  if(!number(claim))return "Kit unavailable.";
  hasKit=true;
  return "Kit added. Equip it in Items > Apparel.";
 case choice::Repair:
  return robot_repair::repair();
 }
 return {};
}

// The menu that needs no other mod: a box with the choices this race has.
// Humans and ghouls have none.
constexpr int MostChoices=2;
Choice offered[MostChoices]{};
int offeredCount=0;
void openMenu(){
 using namespace playable_races;
 offeredCount=0;
 std::string text="^Playable Races^What do you want to do?";
 auto offer=[&](Choice what,const std::string& words){
  offered[offeredCount++]=what;
  text+="|"+words;
 };
 if(current==2){
  offer(choice::MutantSize,fullSize?"Stand at human height":"Stand at full mutant height");
  if(!hasKit)offer(choice::MutantKit,"Take the mutant starter armor");
 }
 if(current==3){
  robot_repair::scan();
  offer(choice::Repair,"Repair chassis ("+std::to_string(robot_repair::stock.total)+" power cells)");
 }
 if(!offeredCount)return;
 text+="|Close";
 number(ask,text.c_str());
}

void readAnswer(){
 const int button=int(number(takeAnswer))-1;
 if(button<0||button>=offeredCount)return;
 tell(act(offered[button]));
}

void readMcm(){
 using namespace playable_races;
 if(!mcmPage)return;
 robot_repair::scan(GetTickCount64());
 const int asked=int(number(mcmPage,current,int(fullSize),int(hasKit),robot_repair::stock.total,menuKey,status.c_str()));
 const int option=asked/1000,value=asked%1000;
 if(option==1&&value>0){
  menuKey=value;
  WritePrivateProfileStringA("Races","FlatMenuKey",std::to_string(menuKey).c_str(),settingsFile.c_str());
 }
 if(option==2)status=act(choice::MutantSize);
 if(option==3)status=act(current==3?choice::Repair:choice::MutantKit);
}
void readSettings(){
 playable_races::fullSize=GetPrivateProfileIntA("Races","FullSizeMutant",1,settingsFile.c_str())!=0;
 menuKey=GetPrivateProfileIntA("Races","FlatMenuKey",DefaultKey,settingsFile.c_str());
}

void init(){
 getMenu=compile("menu","MenuMode",true);
 inStartMenu=compile("pause menu","MenuMode 1013",true);
 getCount=compile("count","ref item\nbegin function {item}\nSetFunctionValue (player.GetItemCount item)\nend");
 notice=compile("notice","string_var text\nbegin function {text}\nMessageExAlt 4 \"%z\" text\nSetFunctionValue 1\nend");
 playable_races::init();
 if(!playable_races::available){
  log("The races are not available. They need FCPlayableRaces.esp, xNVSE 6.4 and JIP LN NVSE.");
  return;
 }
 readSettings();
 watchWorld();
 robot_repair::initRules();
 keyDown=compile("key","int key\nbegin function {key}\nSetFunctionValue (IsKeyPressed key)\nend");
 ask=compile("race choices",R"FC(string_var text
begin function {text}
 MessageBoxExAlt ({int button} => player.AuxVarSetFlt "*_FCRaceAnswer" (button + 1)) "%z" text
end)FC");
 takeAnswer=compile("take race answer",R"FC(begin function {}
 SetFunctionValue (player.AuxVarGetFlt "*_FCRaceAnswer")
 player.AuxVarSetFlt "*_FCRaceAnswer" 0
end)FC");
 // The inventory handler asks for a repair when a robot uses a Stimpak.
 takeRepair=compile("take repair wish",R"FC(begin function {}
 SetFunctionValue (player.AuxVarGetFlt "*_FCRepairAsked")
 player.AuxVarSetFlt "*_FCRepairAsked" 0
end)FC");
 markFlat=compile("mark flat game","begin function {}\nplayer.AuxVarSetFlt \"*_FCFlatRaces\" 1\nend");
 greetOnce=compile("first greeting",R"FC(int key
begin function {key}
 if player.AuxVarGetFlt "_FCRaceGreeting"
  return
 endif
 player.AuxVarSetFlt "_FCRaceGreeting" 1
 MessageExAlt 6 "Press %k for what your body can do." key
end)FC");
 // MCM lists the items of a form list of its own. Ours only carries the name.
 joinMcm=compile("join MCM",R"FC(begin function {}
 ref mods
 ref ours
 if IsModLoaded "The Mod Configuration Menu.esp"
  let mods := GetFormFromMod "The Mod Configuration Menu.esp" "000AE6"
  let ours := GetFormFromMod "FCPlayableRaces.esp" "000A09"
  if eval mods && ours
   if (ListGetFormIndex mods ours) < 0
    ListAddForm mods ours
   endif
   SetFunctionValue 1
  endif
 endif
end)FC");
 log("Flat races ready. Key %d.",menuKey);
}

void begin(){
 number(markFlat);
 if(number(joinMcm)&&!mcmPage)mcmPage=fc::nvse::loadFunction(*scripts,"Races/McmPage");
 log("Game loaded. MCM page %s.",mcmPage?"added":"absent");
}

void leave(bool exiting){
 keyWasDown=greeted=false;
 status.clear();
 if(robotBefore)robot_repair::pauseInjector(false,exiting);
 robotBefore=false;
 playable_races::reset();
}

void play(){
 const auto now=GetTickCount64();
 const bool inMenu=number(getMenu)!=0;
 playable_races::tick(now,inMenu,Input{},false,true);
 if(inMenu){
  if(number(inStartMenu))readMcm();
  return;
 }
 status.clear();
 readAnswer();
 const bool robot=robot_repair::active();
 if(robot!=robotBefore)robot_repair::pauseInjector(robot,false);
 robotBefore=robot;
 if(robot&&number(takeRepair))tell(robot_repair::repair());
 const bool down=number(keyDown,menuKey)!=0;
 if(down&&!keyWasDown&&!number(playable_races::isChild))openMenu();
 keyWasDown=down;
 if(!greeted&&playable_races::current>=2&&!number(playable_races::isChild)){
  greeted=true;
  number(greetOnce,menuKey);
 }
}

void __cdecl message(Message* m){
 static bool headset=false;
 if(m->type==DeferredInit){
  headset=headsetLoaded();
  if(headset)log("The headset program is loaded. The races are played there.");
  else init();
 }
 if(headset||!playable_races::available)return;
 const auto life=follow(m);
 if(life==Life::Ended||m->type==NewGame)leave(exitToDesktop(m->type));
 if(life==Life::Began)begin();
 if(m->type==MainLoop&&loaded)play();
}
}

extern "C" bool __cdecl NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){
 info->infoVersion=1;
 info->name="FCPlayableRaces";
 info->version=1;
 return knownRuntime(nvse);
}
extern "C" bool __cdecl NVSEPlugin_Load(const NVSE* nvse){
 // The headset game keeps its choices there too.
 settingsFile=std::string(nvse->runtimeDirectory())+"Data\\NVSE\\Plugins\\SeatedControls.ini";
 return start(nvse,"FCPlayableRaces",message);
}
