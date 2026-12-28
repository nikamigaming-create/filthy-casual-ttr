// Friends and dogs as passengers in the flat game, on top of Uhmatt's Drivable Cars.
// Who gets in, where they sit and how they get out are the rules of the headset game.
// With the headset program loaded this part stays off and the vehicle plugin has them.
#include "../flat_script.hpp"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <vector>
#include "../scene_adapter.hpp"
#include "../vehicle-vr/adapter.hpp"
#include "../vehicle-vr/mounted_frame.hpp"
#include "../vehicle-vr/fleet_catalog.hpp"
#include "../vehicle-vr/cabin_geometry.hpp"
#include "../vehicle-vr/body_adapter.hpp"
#include "../vehicle-vr/saddle_reach.hpp"
#include "frame_hook.hpp"

namespace {
// The shared rules speak to the game through these names.
Scripts* scripts=nullptr;
Arrays* rideArrays=nullptr;
std::string testDir;      // the headset tests' trace folder, never set here
void log(const char* text){flat::log("%s",text);}
Script* compile(const char* text,bool expression=false){return flat::compile(text,text,expression);}
template<class... A> Element call(Script* script,A... args){
 Element result;
 if(script)scripts->call(script,nullptr,nullptr,&result,sizeof...(args),args...);
 return result;
}
template<class... A> Element callOn(Script* script,Form* object,A... args){
 Element result;
 if(script)scripts->call(script,object,nullptr,&result,sizeof...(args),args...);
 return result;
}
unsigned floatBits(float value){
 unsigned bits;
 memcpy(&bits,&value,sizeof bits);
 return bits;
}
#include "../vehicle-vr/companion_seating.hpp"
#include "../vehicle-vr/passenger_ik.hpp"

constexpr double AtTheWheel=3;   // the car script's own word for a player who drives
companion_seating::Manager seats;
const vehicle_fleet::Model* model=nullptr;
Form *car=nullptr,*player=nullptr;
Script *getPlayer=nullptr,*getMenu=nullptr,*getCar=nullptr,*getDriving=nullptr,*getModel=nullptr;

double numberOn(Script* script,Form* object){
 const auto result=callOn(script,object);
 return result.type==1?result.value.number:0;
}

// Each family of cars has a folder of its own. Colours are separate creatures in it.
const vehicle_fleet::Model* modelOf(Form* vehicle){
 auto base=scene::field<Form*>(vehicle,0x20);
 auto path=base?call(getModel,base):Element{};
 if(path.type!=3||!path.value.string)return nullptr;
 std::string folder=path.value.string;
 flat::release(path);
 folder.resize(std::min(folder.find_last_of("\\/"),folder.size()));
 for(const auto& family:vehicle_fleet::models)if(!_stricmp(family.directory,folder.c_str()))return &family;
 return nullptr;
}

Form* drivenCar(){
 const auto current=call(getCar);
 auto vehicle=vehicle_adapter::stillThere(current.type==2?current.value.form:nullptr,vehicle_adapter::seenCar);
 const bool gone=!vehicle||(vehicle->flags&0x820);
 return !gone&&numberOn(getDriving,vehicle)==AtTheWheel?vehicle:nullptr;
}

void leaveCar(){
 if(!car)return;
 passenger_ik::clearSeats();
 seats.dismountAll(vehicle_adapter::lookup(seats.vehicleId),flat::loaded?player:nullptr,false);
 car=nullptr;
 model=nullptr;
}

// Bends one human into the seat. The cushion and the floor come from the measured cabin.
void pose(const companion_seating::Rider& rider,void* root){
 auto actor=vehicle_adapter::lookup(rider.refId);
 auto rig=actor?scene::root(actor):nullptr;
 auto socket=scene::find(root,rider.nodeName.c_str());
 const auto cabin=model?cabin_geometry::find(model->form):nullptr;
 if(!rig||!socket||!cabin)return;
 const auto frame=scene::world(root);
 const float size=scene::world(rig).scale/frame.scale;
 if(!(frame.scale>.05f&&frame.scale<10.f&&size>.3f&&size<2.f))return;
 auto seat=scene::inverseRotate(frame,scene::world(socket).p-frame.p)*(1.f/frame.scale);
 constexpr float HipAboveCushion=7.f;
 seat.z=cabin->hip.z+HipAboveCushion*(size-1.f);
 const float footDrop=std::clamp((seat.z-cabin->floor)/size-12.f,10.f,26.f);
 passenger_ik::apply(rig,frame,frame.p+scene::rotate(frame,seat)*frame.scale,false,rider.refId,car->id,rider.slot,footDrop);
}

// After the animations and before the picture.
void beforeRender(){
 if(!flat::loaded||!car)return;
 auto root=scene::root(car);
 if(!root)return;
 for(const auto& rider:seats.riders)if(!rider.isDoggo&&!rider.hover)pose(rider,root);
}

void init(){
 vehicle_adapter::flatGame=true;
 flat::watchWorld();
 getPlayer=compile("player",true);
 getMenu=compile("MenuMode",true);
 getCar=compile("GetRefVariable \"CurrentCarRef\" (GetFormFromMod \"UmDrivingVIIIb.esp\" \"000ADE\")",true);
 getDriving=compile("GetVariable \"Driving\"",true);
 getModel=compile("ref item\nbegin function {item}\nSetFunctionValue (GetModelPath item)\nend");
 seats.init();
 if(seats.ready&&!frame_hook::install(beforeRender)){
  log("The picture of this game cannot be followed. Passengers stay outside.");
  seats.ready=false;
 }
}

void play(){
 const auto who=call(getPlayer),menu=call(getMenu);
 player=who.type==2?who.value.form:nullptr;
 const bool inMenu=menu.type!=1||menu.value.number!=0;
 seats.finishExit(player,inMenu);
 auto now=drivenCar();
 if(now!=car)leaveCar();
 if(!now)return;
 if(!car){
  car=now;
  model=modelOf(car);
 }
 seats.tick(car,player,model,false);
 seats.publish(car);
}

void __cdecl message(Message* m){
 static bool headset=false;
 if(m->type==DeferredInit){
  headset=flat::headsetLoaded();
  if(headset)log("The headset program is loaded. Passengers ride there.");
  else init();
 }
 if(headset||!seats.ready)return;
 if(flat::follow(m)==flat::Life::Ended||m->type==NewGame)leaveCar();
 if(m->type==MainLoop&&flat::loaded)play();
}
}

extern "C" bool __cdecl NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){
 info->infoVersion=1;
 info->name="FCPassengers";
 info->version=1;
 return flat::knownRuntime(nvse);
}
extern "C" bool __cdecl NVSEPlugin_Load(const NVSE* nvse){
 rideArrays=static_cast<Arrays*>(nvse->queryInterface(5));
 scripts=static_cast<Scripts*>(nvse->queryInterface(6));
 return rideArrays&&scripts&&flat::start(nvse,"FCPassengers",message);
}
