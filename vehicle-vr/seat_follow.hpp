#pragma once
#include <algorithm>
#include <cmath>

namespace seat_follow {
// The h4 camera only clears its own attachment on a native transition.
// Borrow a free flag for one published pose. Never clear a flag that
// was already set by the game, or write through a retired manager.
struct CameraAttachment {
 unsigned char* owned=nullptr;
 void publish(unsigned char& flag){
  if(!flag){owned=&flag;flag=1;}
 }
 void release(unsigned char* live){
  if(live&&live==owned&&*live==1)*live=0;
  owned=nullptr;
 }
};

// The aircraft updates its seat before its native attachment. A slow
// frame can move it >32 units while the actor still occupies exactly the
// last seat. Never treat proximity to an arbitrary new point as proof.
inline bool attached(bool locked,unsigned long long age,float gap,float previous){
 if(!std::isfinite(gap)||gap<0)return false;
 if(gap<=4.f)return true;
 if(!locked||age>100)return false;
 if(gap<=32.f)return true;
 // Require a match to the last confirmed seat and cap displacement at a
 // short aircraft step. Windows clock granularity can consume 16 ms.
 float limit=std::min(96.f,1.65f*float(age+16));
 return previous>=0&&previous<1.f&&gap<=limit;
}
}
