#pragma once

// A recruited Capital mutant keeps the game's combat controller. We only
// borrow its travel decisions while the rider is driving. Never nominate a
// target, start combat, change equipment, or synthesize a shot.
namespace shoulder_combat {
inline Script *getMask{}, *setMask{}, *setMovement{}, *drive{}, *seat{}, *weapon{};
inline bool enabled=false,active=false;
inline unsigned original=0,movement=0;
inline ULONGLONG poll=0,finished=0;
inline float facing=0;

inline void init(){
 if(!ttr_field::h4())return;
 getMask=compile("GetExcludedCombatActions",true);
 weapon=compile("IsWeaponOut",true);
 setMask=compile("int mask\nbegin function {mask}\nSetExcludedCombatActions mask\nend");
 setMovement=compile("int mode\nbegin function {mode}\nSetFunctionValue (SetActorMovementFlags mode)\nend");
 // The input layer consumes the two sticks. Disabling movement a second
 // time in the engine also disables native A/X dialogue and shooting.
 seat=compile("ref animal\nbegin function {animal}\nplayer.SyncPos animal 0 0 \"FCRideSeat\"\nend");
 drive=compile("float vx\nfloat vy\nfloat bearing\nfloat steering\nbegin function {vx,vy,bearing,steering}\nSetActorVelocity X vx\nSetActorVelocity Y vy\nSetAngle Z bearing\nplayer.SetAngle Z steering\nend");
}
inline void begin(bool eligible){
 enabled=eligible&&getMask&&setMask&&setMovement&&rideTeammate&&drive&&rideTarget;
 active=false;movement=0;poll=finished=0;
}
inline void releaseMovement(Form* actor){
 if(actor&&setMovement)callOn(setMovement,actor,0u);
}
inline bool readMask(Form* actor,unsigned& out){
 auto value=callOn(getMask,actor);
 if(value.type!=1||!(value.value.number>=0&&value.value.number<=0x7ffffff))return false;
 out=static_cast<unsigned>(value.value.number);
 return true;
}
inline void restore(Form* actor){
 if(actor&&active){
  if(movement)releaseMovement(actor);
  // An independent quest or mod may have replaced the temporary policy.
  unsigned current;
  if(readMask(actor,current)&&current==(original|shoulder_seat::travelActions)&&current!=original)
   callOn(setMask,actor,original);
 }
 movement=0;active=false;facing=0;
}
inline void end(Form* actor){
 restore(actor);enabled=false;
}
inline bool step(Form* actor,ULONGLONG now,float speed,float heading,float dt){
 if(!enabled)return true;
 if(now>=poll){
  poll=now+100;
  auto team=callOn(rideTeammate,actor);
  if(team.type!=1||team.value.number!=1)return false;
  if(active&&vehicle_adapter::restrained(actor)){
   // A scripted restraint set while he was free is not ours to lift.
   rideOwnedRestraint=false;
   return false;
  }
  auto rider=callOn(rideCombat,player),mount=callOn(rideCombat,actor);
  if(rider.type!=1||mount.type!=1)return false;
  bool fight=rider.value.number||mount.value.number;
  if(fight)finished=0;
  if(fight&&!active){
   if(!vehicle_adapter::restrained(actor)||!readMask(actor,original))return false;
   active=true;
   unsigned mask=original|shoulder_seat::travelActions,seen;
   callOn(setMask,actor,mask);
   if(!readMask(actor,seen)||seen!=mask)return false;
   callOn(rideUnrestrict,actor);
   log("Shoulder ride: native companion combat started");
  }else if(!fight&&active){
   // The native weapon-lowering animation also returns the head to the
   // idle pose. Reapplying the restraint too early freezes the firing pose.
   if(!finished)finished=now;
   auto drawn=callOn(weapon,actor);
   if(now-finished>=1200&&(!(drawn.type==1&&drawn.value.number)||now-finished>=3000)){
    restore(actor);
    callOn(rideRestrict,actor);
    rideGait=-1;
    log("Shoulder ride: native companion combat ended");
   }
  }
 }
 if(active){
  // Let the game's selected enemy turn the companion's firing stance.
  // The viewpoint and travel heading stay under the rider's control.
  auto target=callOn(rideTarget,actor);
  auto enemy=target.type==2?target.value.form:nullptr;
  float offset=0;
  if(enemy&&enemy!=player&&enemy!=actor&&scene::root(enemy)){
   auto delta=scene::world(scene::root(enemy)).p-scene::world(scene::root(actor)).p;
   if(std::hypot(delta.x,delta.y)>1.f)offset=std::atan2(delta.x,delta.y)*57.2957795f-heading;
  }
  facing=shoulder_seat::aimOffset(facing,offset,dt);
  auto next=shoulder_seat::combatMovement(speed,facing);
  if(next!=movement){
   auto ok=callOn(setMovement,actor,next);
   if(ok.type!=1||ok.value.number!=1)return false;
   movement=next;
  }
 }
 return true;
}
}
