#pragma once
#include <cmath>
#include <algorithm>
namespace bottle_impact {
struct Vec {float x=0,y=0,z=0;Vec operator-(Vec b)const{return{x-b.x,y-b.y,z-b.z};}};
// A fall of about half a metre. Setting a bottle down or knocking it over is slower.
constexpr float BreakingSpeed=3;
inline float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float length(Vec a){return std::sqrt(dot(a,a));}
struct Sample {bool valid=false,held=false,contact=false;unsigned long long body=0;double seconds=0;Vec velocity{},surfaceVelocity{};};
struct Verdict {bool smash=false;float closingSpeed=0,velocityChange=0;double contactDelay=0;};
inline bool continuous(const Sample& before,const Sample& now){
 const double dt=now.seconds-before.seconds;
 return before.valid&&now.valid&&!before.held&&!now.held&&now.body&&now.body==before.body&&dt>0&&dt<=.1;
}
// Native Havok velocities converted to metres/second by the adapter. A fast
// airborne object never qualifies. A soft/glancing contact with little normal
// velocity change also survives. Invalid/stale/reacquired samples reset history.
inline Verdict judge(const Sample& before,const Sample& now){
 Verdict v;
 if(!now.contact||!continuous(before,now))return v;
 Vec relative=before.velocity-now.surfaceVelocity,change=before.velocity-now.velocity;
 v.velocityChange=length(change);if(!std::isfinite(v.velocityChange)||v.velocityChange<1.25f)return v;
 v.closingSpeed=dot(relative,change)/v.velocityChange;
 v.smash=std::isfinite(v.closingSpeed)&&v.closingSpeed>=BreakingSpeed;
 return v;
}

// The solver can publish the bounce before the contact constraint appears.
// Remember one abrupt velocity change in flight, for up to 50 ms. It still
// takes a live contact on this body and the original 100 ms impact test.
struct History {
 Sample previous{},approach{},rebound{};
 Verdict update(const Sample& now,Vec& change){
  change=now.velocity-previous.velocity;
  auto result=judge(previous,now);
  if(!continuous(previous,now)||previous.contact){
   rebound={};
  }else{
   if(rebound.valid&&(!(now.seconds-rebound.seconds<=.05)||
                      !(length(now.velocity-rebound.velocity)<.75f)))rebound={};
   if(now.contact){
    if(!result.smash&&rebound.valid){
     auto delayed=judge(approach,now);
     if(delayed.smash){
      delayed.contactDelay=now.seconds-rebound.seconds;
      change=now.velocity-approach.velocity;
      result=delayed;
     }
    }
    rebound={};
   }else if(length(change)>=1.25f){
    approach=previous;
    rebound=now;
   }
  }
  previous=now;
  return result;
 }
};
}
