#pragma once
#include <algorithm>
#include <cmath>

namespace jean {
struct Motion {
 float speed{}, bank{}, climb{}, turn{};
 bool airborne{};
 void step(float dt,float power,float roll,float pitch,float rudder){
  // Normalized forward command for the native flight script. A released
  // throttle coasts, never commands reverse or an instantaneous stop.
  dt=std::clamp(dt,0.f,.05f);
  auto approach=[dt](float from,float target,float rate){
   return from+std::clamp(target-from,-rate*dt,rate*dt);
  };
  float demand=std::clamp(power,0.f,1.f);
  float drag=power<-.18f?.27f:.045f+.055f*speed*speed;
  speed=approach(speed,demand,speed<demand?.24f:drag);
  if(speed>.36f&&pitch>.22f)airborne=true;
  float lift=std::clamp((speed-.22f)/.23f,0.f,1.f);
  float target=airborne?std::clamp(pitch,-1.f,1.f)*lift-(1.f-lift)*.72f:0.f;
  climb=approach(climb,std::clamp(target,-1.f,1.f),1.5f);
  bank=approach(bank,airborne?std::clamp(roll,-1.f,1.f)*lift:0.f,1.8f);
  turn=approach(turn,std::clamp(.34f*bank+.22f*rudder,-.55f,.55f)*std::min(1.f,speed*3),.72f);
 }
};
}
