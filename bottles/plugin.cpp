// Empty bottles and breaking glass in the flat game: a drink leaves its bottle, and a
// bottle that is picked up and thrown breaks on what it hits. The headset game has both
// from the field inventory plugin, so this part stays off there.
#include "../flat_script.hpp"
#include <algorithm>
#include <chrono>
#include <vector>
#include "../bottle_impact_adapter.hpp"
#include "../bottle_shard_visual.hpp"
#include "../empty_bottles.hpp"
#include "../feature_store.hpp"
#include "../glass_decal_adapter.hpp"
#include "../scene_adapter.hpp"
#include "../workshop-native-adapter.hpp"

namespace {
using namespace flat;
using Vec=scene::Vec;
Arrays* arrays=nullptr;
Script *getMenu=nullptr,*getModel=nullptr,*grabbedNow=nullptr;
Script* emptyEventFlag=nullptr;
bool emptyFlagDirty=true;
uint32_t chosen=fc_features::bit(fc_features::Bottles)|fc_features::bit(fc_features::Glass);

namespace bottle_host {
 bool empties(){return (chosen&fc_features::bit(fc_features::Bottles))!=0;}
 bool glass(){return (chosen&fc_features::bit(fc_features::Glass))!=0;}
 Form* lookup(unsigned id){return workshop_native::lookup(id);}
 bool handedOver(unsigned){return false;}
 void trace(Form*,bool){}
 Form* held(){
  Element grabbed;
  auto ref=call(grabbedNow,grabbed)&&grabbed.type==2?grabbed.value.form:nullptr;
  release(grabbed);
  return ref;
 }
}
#include "../fragile_bottles.inl"
#include "../empty_drinks.inl"

void init(){
 getMenu=compile("menu","MenuMode",true);
 getModel=compile("model","ref item\nbegin function {item}\nSetFunctionValue (GetModelPath item)\nend");
 grabbedNow=compile("grabbed item","GetPlayerGrabbedRef",true);
 watchWorld();
 initEmptyEvents();
 log("Flat bottles ready. Empty bottles %d, breaking glass %d.",bottle_host::empties(),bottle_host::glass());
}

void __cdecl message(Message* m){
 static bool headset=false;
 if(m->type==DeferredInit){
  headset=headsetLoaded();
  if(headset)log("The headset program is loaded. The bottles are played there.");
  else init();
 }
 if(headset)return;
 if(follow(m)==Life::Ended||m->type==NewGame)clearBottleImpacts();
 if(m->type!=MainLoop||!loaded)return;
 tickEmptyEvents();
 tickBottleImpacts(number(getMenu)==0);
}
}

extern "C" bool __cdecl NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){
 info->infoVersion=1;
 info->name="FCBottles";
 info->version=1;
 return knownRuntime(nvse);
}
extern "C" bool __cdecl NVSEPlugin_Load(const NVSE* nvse){
 arrays=static_cast<Arrays*>(nvse->queryInterface(5));
 // The headset game keeps its feature choices here. Without them both features are on.
 fc_features::read(std::string(nvse->runtimeDirectory())+"Data\\NVSE\\Plugins\\SeatedControls.ini.features.ini",chosen);
 return arrays&&start(nvse,"FCBottles",message);
}
