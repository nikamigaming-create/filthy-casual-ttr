#pragma once
#include <algorithm>
#include <cmath>
namespace vehicle_drive {
struct Pedals {float gas=0,brake=0;bool reverse=false,changeGear=false;};
// Controller Y commands signed travel. Opposite input brakes to a stop before
// changing the dependency's gear. Triggers remain entirely available to TTR.
inline Pedals pedals(float y,bool live,bool reverse,float momentum){
 Pedals p{};p.reverse=reverse;
 if(!live||!std::isfinite(y)||!std::isfinite(momentum)){p.brake=1;return p;}
 if(std::abs(y)<=.15f){return p;}
 bool wantReverse=y<0;float amount=std::clamp((std::abs(y)-.15f)/.85f,0.f,1.f);
 if(wantReverse!=reverse&&momentum>.01f){p.brake=1;return p;}
 p.reverse=wantReverse;p.changeGear=wantReverse!=reverse;p.gas=amount;return p;
}
// Three native 8b chassis use a single low-speed animation band up to 50.
// Limit time spent coasting in that band during a deliberate brake. Never
// increase momentum or advance the chassis position outside its own script.
struct LowBandBrake {
 float limit=0;
 unsigned long long previous=0;
 float step(float momentum,unsigned long long now){
  if(!std::isfinite(momentum)||momentum<=0||momentum>=50){previous=0;return momentum;}
  if(!previous||now<previous)limit=momentum;
  else limit=std::min(momentum,std::max(0.f,limit-160.f*.001f*std::min(100ull,now-previous)));
  previous=now;
  return limit;
 }
};
// A single squeeze used to stop a bike must not become a reverse launch.
struct BikeBrake {
 int held=0;
 Pedals update(float demand,bool live,bool reverse,float momentum){
  auto p=pedals(demand,live,reverse,momentum);
  if(!live||!std::isfinite(momentum)||!std::isfinite(demand)){held=0;return p;}
  int sign=demand<-.15f?-1:demand>.15f?1:0;
  if(sign!=held)held=0;
  if(p.brake&&sign)held=sign;
  if(held)return {0,1,reverse,false};
  return p;
 }
};
}
