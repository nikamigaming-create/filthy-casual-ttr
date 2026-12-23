#pragma once
#include "pony_motion.hpp"

// The WORLD row and the horse's Activate prompt share one game-thread
// transaction. _FCButtercup is the one reference owned by this save.
// Only a requested transition survives a save, never an actor pointer.
namespace pocket_horse {
enum Mode : unsigned { Pocket, Out, Growing, Folding, Parts, Terrain, Dismount, Unavailable };
inline Script *fetch{},*summon{},*disabled{},*interior{},*move{},*crosshair{},*finish{},*choice{},*prompt{},*marker{},*saved{},*status{};
inline unsigned owner=0;
inline std::atomic<unsigned> selected{0},publicMode{Pocket};
inline std::atomic<unsigned> buttons{0};
inline std::atomic<ULONGLONG> tapped{0};
inline void primary(int hand,bool down){
 auto bit=1u<<hand;
 if(!down)buttons.fetch_and(~bit);
 else if(!(buttons.fetch_or(bit)&bit)&&publicMode==Out)tapped=GetTickCount64();
}
inline float full=0;
inline scene::Vec landingPoint{};
inline float landingYaw=0;
inline unsigned settle=0;
inline bool enabled=false,asking=false,recover=false;
inline unsigned phase=Pocket;
inline ULONGLONG poll=0,previous=0,deadline=0,debounce=0;
inline pony_motion::Motion motion;

inline void __cdecl activate(Form*,void* data){
 if(!data||!enabled||!loaded||active||publicMode!=Out)return;
 auto args=static_cast<Form**>(data);
 if(args[0]&&args[1]&&args[1]->id==0x14&&args[0]->id==owner)selected=owner;
}
inline void init(){
 if(!ttr_field::h4())return;
 auto type=call(compile("GetFormFromMod \"Filthy Casual Buttercup.esp\" \"000800\"",true));
 if(type.type!=2||!type.value.form)return;
 fetch=compile(R"FC(ref horse
begin function {}
let horse := player.AuxVarGetRef "_FCButtercup"
if eval horse && (IsFormValid horse) && horse.GetBaseObject == (GetFormFromMod "Filthy Casual Buttercup.esp" "000800") && !horse.GetDead
 SetFunctionValue horse
endif
end)FC");
 summon=compile("int free\nbegin function {free}\nSetFunctionValue (Call (CompileScript \"FCButtercupCall.txt\") free)\nend");
 status=compile("player.AuxVarGetFlt \"_FCButtercupStatus\"",true);
 disabled=compile("GetDisabled",true);
 interior=compile("player.IsInInterior",true);
 move=compile(R"FC(float x
float y
float z
float yaw
float dx
float dy
float dz
begin function {x,y,z,yaw}
if GetDisabled
 let dx := x - (player.GetPos X)
 let dy := y - (player.GetPos Y)
 let dz := z - (player.GetPos Z)
 MoveTo player dx dy dz
 Enable
else
 SetPosEx x y z
endif
SetAngle Z yaw
SetRestrained 1
SetFunctionValue 1
end)FC");
 crosshair=compile("GetCrosshairRef",true);
 marker=compile(R"FC(int state
begin function {state}
player.AuxVarSetFlt "_FCButtercupMotion" state
end)FC");
 saved=compile("player.AuxVarGetFlt \"_FCButtercupMotion\"",true);
 finish=compile(R"FC(int pocket
begin function {pocket}
if pocket
 Disable
endif
player.AuxVarErase "_FCButtercupMotion"
end)FC");
 prompt=compile(R"FC(begin function {}
player.AuxVarErase "*_FCButtercupChoice"
MessageBoxExAlt ({int answer} => player.AuxVarSetFlt "*_FCButtercupChoice" (answer + 1)) "^Giddyup Buttercup^Fold her back into your pocket?|Collapse|Leave her here"
end)FC");
 choice=compile("player.AuxVarGetFlt \"*_FCButtercupChoice\"",true);
 enabled=fetch&&summon&&status&&disabled&&interior&&move&&crosshair&&finish&&marker&&saved&&prompt&&choice;
 if(enabled&&vehicle_glazing::events&&vehicle_glazing::events->subscribe("OnActivate",activate))
  log("Buttercup: pocket controls and Activate ready");
 else log("Buttercup: check pocket controls and Activate support");
}
inline Form* horse(){
 auto item=call(fetch);
 return item.type==2?item.value.form:nullptr;
}
inline bool isOut(Form* actor){
 if(!actor)return false;
 auto hidden=callOn(disabled,actor);
 return hidden.type==1&&hidden.value.number==0;
}
inline bool nearby(Form* actor){
 auto root=actor?scene::root(actor):nullptr;
 auto rider=player?scene::root(player):nullptr;
 return root&&rider&&scene::distance(scene::world(root).p,scene::world(rider).p)<=225.f;
}
inline void clearState(bool checkSave){
 recover=checkSave;phase=Pocket;owner=0;publicMode=Pocket;
 asking=false;selected=0;poll=previous=deadline=debounce=0;motion={};buttons=0;tapped=0;full=0;settle=0;
}
inline bool changing(unsigned id){
 return enabled&&id==owner&&(phase==Growing||phase==Folding);
}
inline void refresh(Form* actor){
 owner=actor?actor->id:0;
 phase=isOut(actor)?Out:Pocket;
 publicMode=phase;
}
// Fit the full animal before charging the player a single part. Use the
// actual walkable surface, including elevated roads. Avoid steep banks,
// ledges, overhangs, and walls between the player and the landing.
inline bool landing(Form* old,scene::Vec& place,float& yaw){
 auto inside=call(interior),angle=callOn(getAngleZ,player);
 if(inside.type!=1||inside.value.number||angle.type!=1)return false;
 auto origin=scene::world(scene::root(player)).p;
 if(!std::isfinite(angle.value.number))return false;
 // Use a non-null second ignore argument so terrain hits (ref == null)
 // are still recognized by the shared car contact ray.
 Form* ignore=old?old:player;
 scene::Vec normal{};Form* object=nullptr;
 auto clearLine=[&](scene::Vec a,scene::Vec b){
  return !road_contacts::ray(a,b,normal,object,player,ignore);
 };
 // Prefer the centre line. Both flanks must pass the very same LOS,
 // hoof support and headroom tests, and stay within the player's view.
 for(float offset:{0.f,22.f,-22.f,38.f,-38.f}){
  const float bearing=float(angle.value.number)+offset;
  const float radians=bearing*.01745329252f;
  scene::Vec ahead{std::sin(radians),std::cos(radians),0},side{ahead.y,-ahead.x,0};
  for(float distance:{162.f,191.f,220.f}){
   auto p=origin+ahead*distance;
   auto floor=[&](scene::Vec a,scene::Vec& hit){
    hit=a-scene::Vec{0,0,75};
    return road_contacts::ray(a+scene::Vec{0,0,56},hit,normal,object,player,ignore)&&normal.z>.87f;
   };
   if(!floor(p,place)||std::abs(place.z-origin.z)>42)continue;
   bool ok=clearLine(origin+scene::Vec{0,0,60},place+scene::Vec{0,0,60});
   for(float lateral:{-33.f,33.f})for(float depth:{-18.f,18.f}){
    auto foot=place+side*lateral+ahead*depth;
    scene::Vec hit{};
    ok=ok&&floor(foot,hit)&&std::abs(hit.z-place.z)<11&&
         clearLine(hit+scene::Vec{0,0,8},hit+scene::Vec{0,0,140});
   }
   for(float height:{38.f,88.f,132.f}){
    auto center=place+scene::Vec{0,0,height};
    ok=ok&&clearLine(center-side*66.f,center+side*77.f);
   }
   if(ok){
    place.z+=2.f;
    yaw=std::remainder(bearing+90.f,360.f);
    if(yaw<0)yaw+=360;
    if(!testDir.empty()){
     char line[128];
     sprintf_s(line,"Buttercup landing: offset %.1f range %.1f Z difference %.1f",offset,distance,place.z-origin.z);
     log(line);
    }
    return true;
   }
  }
 }
 return false;
}
inline void sound(Form* actor,unsigned bit){
 buttercup::pending=bit;buttercup::sound(actor);
}
// Actor.SetScale recreates the Havok capsule at a lateral offset on every
// call. Size only the custom rigid linkage, relative to its hoof origin.
// The native actor never moves, resizes or loses its ground support.
inline void display(Form* actor,float value){
 auto root=scene::root(actor);
 auto body=scene::find(root,"FCButterBody");
 if(!body)return;
 auto& mount=scene::local(body);
 if(full<=0)full=mount.scale;
 mount.scale=full*value;
 mount.p.z=54.62517f*mount.scale;
 scene::update(body);
 buttercup::pose(root,true,0.f,buttercup::lead,actor);
}
inline unsigned start(Form* actor,bool fold){
 owner=actor->id;phase=fold?Folding:Growing;publicMode=phase;
 motion={0,fold};previous=deadline=0;asking=false;
 full=0;
 if(!fold)display(actor,pony_motion::small);
 call(marker,phase);
 return phase;
}
inline unsigned command(unsigned request){
 if(!request)return publicMode.load();
 if(!enabled||!loaded||!player||!scene::root(player))return Unavailable;
 if(active)return Dismount;
 if(phase==Growing||phase==Folding)return phase;
 auto actor=horse();
 if(isOut(actor))return start(actor,true);
 scene::Vec p{};float yaw=0;
 if(!landing(actor,p,yaw)){
  if(!testDir.empty())log("Buttercup: no clear exterior landing");
  return Terrain;
 }
 // Never call the older fixed-offset recall script on a stowed horse.
 // Its delayed MoveTo would override the ground we actually selected.
 if(!actor){
  auto made=call(summon,request==2?1u:0u);
  if(made.type!=2||!made.value.form){
   auto code=call(status);return code.type==1&&code.value.number==2?Parts:Unavailable;
  }
  actor=horse();
  if(!actor||actor!=made.value.form)return Unavailable;
 }
 landingPoint=p;landingYaw=yaw;settle=2;
 callOn(move,actor,floatBits(p.x),floatBits(p.y),floatBits(p.z),floatBits(yaw));
 return start(actor,false);
}

inline void trace(Form* actor,float wanted){
 if(testDir.empty())return;
 static std::ofstream out(testDir+"\\pony-motion.csv");static unsigned rows=0;
 if(rows++>=5000)return;
 auto root=scene::root(actor);if(!root)return;
 auto t=scene::world(root);
 auto body=scene::find(root,"FCButterBody");
 out<<GetTickCount64()<<','<<owner<<','<<phase<<','<<motion.elapsed<<','<<wanted<<','<<(body&&full?scene::world(body).scale/full:0)<<','<<t.p.x<<','<<t.p.y<<','<<t.p.z;
 for(auto name:{"FCButterFrontLHoof","FCButterFrontRHoof","FCButterRearLHoof","FCButterRearRHoof"}){
  auto foot=scene::find(root,name);
  out<<','<<(foot?scene::world(foot).p.z-t.p.z:999);
 }
 out<<std::endl;
}
inline void tick(){
 if(!enabled||!player||!scene::root(player))return;
 auto now=GetTickCount64();
 // Restrained creatures can show the native prompt while the normal
 // activation path suppresses the event. Only accept a fresh primary
 // press on the actual crosshair target. Never consume the native button.
 auto press=tapped.exchange(0);
 if(owner&&!active&&phase==Out&&press&&now<=press+250&&!asking&&now>=debounce){
  auto menu=call(getMenu),target=call(crosshair);
  if(menu.type==1&&!menu.value.number&&target.type==2&&target.value.form&&target.value.form->id==owner)selected=owner;
 }
 if(!changing(owner)&&!asking&&!selected&&!recover&&now<poll)return;
 if(!changing(owner)){
  auto actor=horse();refresh(actor);poll=now+500;
  if(recover){
   recover=false;
   auto last=call(saved);
   if(actor&&last.type==1&&(last.value.number==Folding||last.value.number==Growing)){
    callOn(finish,actor,last.value.number==Folding?1u:0u);
    refresh(actor);
   }
  }
  auto request=selected.exchange(0);
  if(!active&&request&&request==owner&&phase==Out&&!asking&&now>=debounce&&nearby(actor)){
   asking=true;debounce=now+700;
   call(prompt);log("Buttercup: Activate opened pocket choice");
   return;
  }
  if(asking){
   auto answer=call(choice);
   if(answer.type==1&&answer.value.number>0){
    asking=false;
    if(answer.value.number==1&&phase==Out&&!active)start(actor,true);
   }else if(now>=debounce){
    auto menu=call(getMenu);
    if(menu.type==1&&!menu.value.number)asking=false;
   }
  }
  return;
 }
 auto menu=call(getMenu);
 auto actor=vehicle_adapter::lookup(owner);
 if(!actor||actor!=horse()){clearState(true);return;}
 if(menu.type!=1||menu.value.number){
  if(phase==Growing&&full<=0)display(actor,motion.size());
  previous=0;return;
 }
 if(!deadline){deadline=now+2800;sound(actor,motion.folding?32:16);}
 auto root=scene::root(actor);
 bool visible=root&&scene::find(root,"FCButterBody");
 if(!visible&&now<deadline){previous=0;return;}
 if(visible&&phase==Growing&&settle){
  // The capsule rebuild on Enable or PlaceAtMe can push the root sideways
  // one physics frame later. Re-anchor once while still at toy scale.
  if(!--settle){
   const auto p=landingPoint;
   callOn(move,actor,floatBits(p.x),floatBits(p.y),floatBits(p.z),floatBits(landingYaw));
  }
  display(actor,pony_motion::small);previous=0;return;
 }
 bool done=!visible||motion.advance(previous?float(now-previous)*.001f:0.f);
 previous=now;
 if(visible){
  float value=motion.size();
  display(actor,value);
  trace(actor,value);
 }
 if(done){
  bool fold=motion.folding;
  if(visible)sound(actor,fold?16:32);
  callOn(finish,actor,fold?1u:0u);
  if(fold&&scene::root(actor))display(actor,1.f);
  phase=fold?Pocket:Out;publicMode=phase;previous=deadline=0;poll=now+350;
  log(fold?"Buttercup: pocketed":"Buttercup: ready to ride");
 }
}
}

