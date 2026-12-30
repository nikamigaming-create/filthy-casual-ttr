#pragma once
#include <algorithm>
#include <cmath>

// Seconds of unpaused gameplay. Both endpoints rest on the ground long
// enough to see the toy. This is the only curve used by both controls.
namespace pony_motion {
constexpr float small=.16f, hold=.42f, travel=1.65f, duration=hold+travel;
inline float scale(float elapsed,bool folding){
 float t=std::clamp((folding?duration-elapsed:elapsed)-hold,0.f,travel)/travel;
 return small+(1-small)*t*t*(3-2*t);
}
struct Motion {
 float elapsed=0;
 bool folding=false;
 bool advance(float dt){
  if(std::isfinite(dt))elapsed=std::min(duration,elapsed+std::clamp(dt,0.f,.075f));
  return elapsed>=duration;
 }
 float size() const{return scale(elapsed,folding);}
};
}

