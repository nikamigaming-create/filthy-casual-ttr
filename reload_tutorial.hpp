#pragma once
#include "tutorial_data.hpp"
namespace reload_tutorial {
enum class Step {Hidden,ChooseWeapon,Unmapped,Automatic,Ready,RemoveMagazine,FetchAmmo,InsertMagazine,CycleAction,LoadRounds,MovingPart};
enum class Mechanism {Generic,Magazine,Cell,Charger,Slide,Bolt,ChargingHandle,Cylinder,Gate,BreakAction,Pump,Lever};
struct State {int weaponType=-1,reloadAnimation=-1;bool visible=false,weapon=false,manual=false,chamberKnown=false,chambered=false;int rounds=0,capacity=0,installed=-1,installedRounds=0,held=0;};
// Newer hosts own the magazine and expose no insertion diagnostics here.
// Follow a deliberate eject and the game's round count. No weapon writes,
// stale addresses or claims about slide position from a lone chambered shot.
// 1.3.1 does not expose magazine ownership. A squeeze is a plausible
// pickup gesture only when it starts in reach below the eyes. Use live
// tracking space so this also follows seated height and recentering.
inline bool supplyReach(float dx,float below,float dz){
 return below>=.11f&&below<=1.f&&dx*dx+dz*dz<=.7f*.7f;
}
struct ManualGuide {
 unsigned weapon=0;
 int last=-1;
 unsigned long long request=0,refill=0;
 int remaining=0;
 bool primary=false,empty=false,gripping=false,fromSupply=false;
 Step observe(Step original,const State& s,Mechanism kind,unsigned id,unsigned long long now,
              bool eject,bool shooting,bool offGrip,bool reach=true,bool tracked=true){
  const bool removable=kind==Mechanism::Magazine||kind==Mechanism::Slide||
      kind==Mechanism::Bolt||kind==Mechanism::ChargingHandle||kind==Mechanism::Cell;
  if(!id||!removable||!s.visible||!s.weapon||!s.manual||s.installed>=0||
     s.capacity<=1||s.rounds<0||original==Step::Unmapped){
   *this={};return original;
  }
  if(weapon!=id){*this={};weapon=id;last=s.rounds;primary=eject;}
  if(!offGrip||!tracked)fromSupply=false;
  else if(!gripping)fromSupply=reach;
  gripping=offGrip;
  if(eject&&!primary&&!shooting)request=now;
  primary=eject;
  if(shooting||now<request||now-request>700)request=0;
  // During an eject, TTWVR may briefly publish nominal capacity again.
  // Keep the chamber count until the new value survives the transition.
  if(empty){
   if(s.rounds<=remaining){remaining=s.rounds;refill=0;}
   else if(!refill||now<refill)refill=now;
   else if(now-refill>=340){empty=false;refill=0;}
  }
  // An ignored eject can leave a single chambered round unchanged.
  // Only the already-dry path needs the timed hint with no count change.
  if(s.rounds<=1&&request&&(last>s.rounds||(last==0&&s.rounds==0&&now-request>=160))){
   empty=true;request=refill=0;remaining=s.rounds;
  }
  // Removing a loaded magazine by hand can leave one in the chamber.
  // Single shots and the usual one-round decrement never imply ejection.
  if(!empty&&s.rounds<=1&&last-s.rounds>1&&!shooting&&offGrip&&tracked){
   empty=true;remaining=s.rounds;refill=0;fromSupply=true;
  }
  last=s.rounds;
  return empty?(fromSupply?Step::InsertMagazine:Step::FetchAmmo):original;
 }
};
inline Mechanism mechanism(const tutorial_data::Weapon* w,const State& s){
 if(!w){
  // Generalize to every firearm by FNV weaponType (3..8) and reloadAnimation.
  if(s.reloadAnimation==20&&s.weaponType==3)return Mechanism::Gate;
  if((s.reloadAnimation==8||s.reloadAnimation==9)&&s.weaponType==5)return Mechanism::BreakAction;
  if(s.reloadAnimation==21&&s.weaponType==5)return Mechanism::Pump;
  if(s.weaponType==4||s.weaponType==6)return Mechanism::Cell;
  if(s.weaponType>=3&&s.weaponType<=8)return Mechanism::Magazine;
  return Mechanism::Generic;
 }
 if(w->charger.present)return Mechanism::Charger;
 if(w->loader.present)return Mechanism::Cylinder;
 auto handle=tutorial_data::key(w->handle.node),mag=tutorial_data::key(w->mag.node);
 // Several ordinary charging handles are named "Lever" in TTR meshes.
 // Classify only the observed lever-action families, not a substring match.
 if(handle=="##bblever"||handle=="##leverbolt"||handle=="##lashlever"||handle=="##breachslide")return Mechanism::Lever;
 // These animation IDs are observed with their corresponding live TTR parts.
 if(w->hasRounds&&!w->mag.present){
  if(s.reloadAnimation==20&&s.weaponType==3)return Mechanism::Gate;
  if((s.reloadAnimation==8||s.reloadAnimation==9)&&s.weaponType==5)return Mechanism::BreakAction;
  if(s.reloadAnimation==21&&s.weaponType==5&&w->handle.present)return Mechanism::Pump;
 }
 if(w->mag.present){
  if(mag.find("cell")!=std::string::npos||mag.find("battery")!=std::string::npos)return Mechanism::Cell;
  if(handle.find("bolt")!=std::string::npos||handle=="##turnlever")return Mechanism::Bolt;
  if(handle.find("charging")!=std::string::npos)return Mechanism::ChargingHandle;
  if(handle.find("slide")!=std::string::npos)return Mechanism::Slide;
  return Mechanism::Magazine;
 }
 return Mechanism::Generic;
}
inline Step choose(const tutorial_data::Weapon* w,const State& s){
 if(!s.visible)return Step::Hidden;
 if(!s.weapon)return Step::ChooseWeapon;
 if(!s.manual)return Step::Automatic;
 if(!w||s.installed<0){
  // Works for any firearm (and on TTR 1.2 without 1.1.7 mag-part hooks).
  if(s.weaponType<3||s.weaponType>8)return Step::Unmapped;
  const auto m=mechanism(w,s);
  if(m==Mechanism::Gate||m==Mechanism::BreakAction||m==Mechanism::Pump||m==Mechanism::Cylinder){
   return s.rounds<s.capacity?Step::LoadRounds:Step::Ready;
  }
  return s.rounds<=0?Step::RemoveMagazine:Step::Ready;
 }
 // Chargers feed an internal magazine. Their native installed mode remains0;
 // A/X does not remove a detachable magazine. Held clip takes precedence over
 // the internal round count, which can fill while the clip is still in hand.
 if(w->charger.present){
  if(s.held)return Step::InsertMagazine;
  if(s.installedRounds<=0)return Step::LoadRounds;
  if(s.chamberKnown&&!s.chambered&&w->handle.present)return Step::CycleAction;
  return Step::Ready;
 }
 if(w->mag.present){
  if(s.installed==4)return s.held?Step::InsertMagazine:Step::FetchAmmo;
  // Native pouch pickup enters the installed-part insertion state directly.
  if(s.installed==2)return Step::InsertMagazine;
  if(s.installed!=0)return Step::MovingPart;
  if(s.chamberKnown&&!s.chambered&&s.installedRounds>0&&w->handle.present)return Step::CycleAction;
  if(s.installedRounds<=0)return Step::RemoveMagazine;
  return Step::Ready;
 }
 if(w->hasRounds||w->loader.present){
  // A loaded but unchambered pump/bolt must be cycled before optional topping up.
  if(s.rounds>0&&s.chamberKnown&&!s.chambered&&w->handle.present)return Step::CycleAction;
  if(s.rounds<s.capacity)return Step::LoadRounds;
  if(s.chamberKnown&&!s.chambered&&w->handle.present)return Step::CycleAction;
  return Step::Ready;
 }
 if(mechanism(w,s)==Mechanism::Lever)return s.chamberKnown&&!s.chambered?Step::CycleAction:Step::Ready;
 return Step::Unmapped;
}
// Native chamber state can become true while a slide/bolt is still held.
// Keep the demonstrated cycle instruction until its controls are released.
// This presentation-only hold must never override native menus, mode or weapon.
inline Step settle(Step previous,Step observed,bool cyclingControls){
 if(previous==Step::CycleAction&&cyclingControls&&(observed==Step::Ready||observed==Step::LoadRounds))return Step::CycleAction;
 return observed;
}
inline const char* name(Step step){
 switch(step){
 case Step::Hidden:return "hidden";case Step::ChooseWeapon:return "choose-weapon";
 case Step::Unmapped:return "unmapped";case Step::Automatic:return "automatic";
 case Step::Ready:return "ready";case Step::RemoveMagazine:return "remove-magazine";
 case Step::FetchAmmo:return "fetch-ammo";case Step::InsertMagazine:return "insert-magazine";
 case Step::CycleAction:return "cycle-action";case Step::LoadRounds:return "load-rounds";
 case Step::MovingPart:return "moving-part";default:return "hidden";
 }
}
inline const char* card(Step step,Mechanism m){
 if(m==Mechanism::Charger){
  if(step==Step::LoadRounds)return "charger-guide";
  if(step==Step::InsertMagazine)return "insert-charger";
  if(step==Step::CycleAction)return "cycle-action";
  if(step==Step::Ready)return "charger-ready";
 }

 if(step==Step::Ready||step==Step::LoadRounds){
  if(m==Mechanism::Cylinder)return "cylinder-guide";
  if(m==Mechanism::Gate)return "gate-guide";
  if(m==Mechanism::BreakAction)return "break-guide";
  if(m==Mechanism::Pump)return step==Step::Ready?"pump-ready":"load-tube";
  if(m==Mechanism::Lever)return "lever-guide";
 }
 if(step==Step::CycleAction){
  if(m==Mechanism::Pump)return "pump-guide";
  if(m==Mechanism::Lever)return "lever-guide";
  if(m==Mechanism::Bolt)return "bolt-guide";
  if(m==Mechanism::ChargingHandle)return "charging-guide";
 }
 if(m==Mechanism::Cell){
  if(step==Step::RemoveMagazine)return "remove-cell";
  if(step==Step::InsertMagazine)return "insert-cell";
 }
 return name(step);
}
inline constexpr const char* cardNames[]={"pump-ready","charger-guide","insert-charger","charger-ready","choose-weapon","unmapped","automatic","ready","remove-magazine","fetch-ammo","insert-magazine","cycle-action","load-rounds","moving-part","cylinder-guide","gate-guide","break-guide","pump-guide","load-tube","lever-guide","bolt-guide","charging-guide","remove-cell","insert-cell"};

}
