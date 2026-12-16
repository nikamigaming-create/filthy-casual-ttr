#pragma once
// The optional Jean craft has no locomotion clip of its own. Integrate
// horizontal travel in the game loop. The native pilot still owns vertical
// movement, heading, cell changes and landing. Never advance by wall time
// while paused, or through a missing terrain sample.
namespace jean_path {
struct Travel {
 bool ready{},blocked{};
 float clearance{};
 void advance(Form* craft,Form* pilot,void* carrier,float dt,float speed,Script* move){
  ready=blocked=false;
  if(!carrier||!move||!craft||!pilot||!(dt>0&&dt<=.05f))return;
  auto frame=scene::world(carrier);
  auto pos=scene::field<scene::Vec>(craft,0x30);
  auto nose=scene::rotate(frame,{0,1,0});nose.z=0;
  auto length=std::hypot(nose.x,nose.y);
  if(!(length>.5f&&length<1.5f&&frame.scale>.1f&&frame.scale<4))return;
  nose=nose*(1.f/length);
  auto step=nose*(std::clamp(speed,0.f,1.f)*1660.f*dt);
  scene::Vec ground{},normal{};
  auto center=frame.p+scene::rotate(frame,{0,55,500})*frame.scale;
  if(!road_contacts::landscape(center+step,30000,ground,normal))return;
  ready=true;
  clearance=center.z-ground.z;
  if(!(speed>.001f))return;
  // Probe the nose, wing roots and tips in the same carrier frame. Keep
  // each probe short and include the next step plus a small buffer.
  for(auto local:{scene::Vec{0,380,505},scene::Vec{0,204,442},scene::Vec{-190,190,493},
                  scene::Vec{190,190,493},scene::Vec{-510,184,502},scene::Vec{510,184,502}}){
   auto start=frame.p+scene::rotate(frame,local)*frame.scale;
   auto end=start+step+nose*12.f;
   Form* hit{};
   if(road_contacts::ray(start,end,normal,hit,craft,pilot)){blocked=true;return;}
  }
  auto next=pos+step;
  if(std::isfinite(next.x)&&std::isfinite(next.y)&&std::isfinite(next.z))
   callOn(move,craft,floatBits(next.x),floatBits(next.y),floatBits(next.z));
 }
};
}
