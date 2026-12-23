#pragma once
#include "../scene_adapter.hpp"

namespace shoulder_seat {
// JIP LN CombatActions in nvse/GameProcess.h. The rider supplies travel.
// Leave attacks, drawing, weapon changes and combat items to the companion.
constexpr unsigned travelActions =
 (0x1fu<<9) |   // Move, MoveAndSwitchToMelee, three MoveAndAttack actions
 (0xfu<<16) |   // AvoidThreat, Search, Investigate, Dodge
 (1u<<21) |     // Flee
 (7u<<24);      // AcquireLineOfSight, Hide, ApproachTarget

// JohnnyGuitar SetActorMovementFlags overrides only the movement mode.
// Clear it with 0 on exit. Walking in place is distinct from relinquishing it.
inline unsigned combatMovement(float speed,float facing=0){
 if(std::abs(speed)<=.2f)return 0x100;
 unsigned mode=speed>7.f?0x200:0x100;
 mode|=speed<0?2:1;
 if(std::abs(facing)>22.5f)mode|=(facing>0)==(speed>0)?4:8;
 return mode;
}
inline float aimOffset(float current,float requested,float dt){
 requested=std::clamp(std::remainder(requested,360.f),-55.f,55.f);
 float limit=std::clamp(dt,0.f,.1f)*135.f;
 return current+std::clamp(requested-current,-limit,limit);
}

// Carrier-local game units, +X right, +Y forward, +Z up. The eye and
// controllers retain a level heading. Only the mesh follows the stride.
// The line from the upper spine to the base of the neck tilts forward
// when the mutant runs. Its rear normal points out of the Vault collar.
inline bool contact(scene::Vec spine,scene::Vec neck,scene::Vec& pelvis){
 auto torso=neck-spine;
 auto n=std::hypot(torso.y,torso.z);
 if(!(n>10.f&&n<40.f&&torso.z>1.f))return false;
 auto rear=scene::Vec{0,-torso.z/n,torso.y/n};
 auto p=neck+rear*17.5f;
 if(!(scene::distance(p,{})<48.f))return false;
 pelvis=p;
 return true;
}
inline scene::Vec neutral(){return {0,-8.f,-3.f};}
inline scene::Vec ankle(float side){return {side*16.f,33.f,-23.f};}
// The run bends the entire upper back forward by roughly 20 units. Move
// the shared tracking origin into the new stance while accelerating. Keep
// stride roll and vertical bounce out of the eyes. The collar also sets a
// near limit while the native animation is blending between gait cycles.
struct Stance {
 float blend=0;
 void advance(bool run,float dt){
  blend=std::clamp(blend+std::clamp(dt,0.f,.1f)*(run?5.f:-3.f),0.f,1.f);
 }
 float forward(float hipY) const{
  float level=10.f+21.f*blend*blend*(3.f-2.f*blend);
  return std::max(level,std::clamp(hipY+14.f,10.f,32.f));
 }
};
}
