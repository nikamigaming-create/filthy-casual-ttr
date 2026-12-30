#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include "units.hpp"
namespace poolcue {
#define POOLCUE_PHYSICAL_SPEED 1
// 70 game units/m, 4.5 table units/game unit. A central elastic strike using
// a 540 g cue and a 140.6 g ball. Invalid scales must not become hard shots.
inline float ballSpeed(float tipMetresPerSec,float tableScale){
 if(!(tableScale>.01f)||!(tipMetresPerSec>0.f)||!std::isfinite(tipMetresPerSec)||!std::isfinite(tableScale))return 0.f;
 constexpr float transfer=2.f/(1.f+.1406f/.54f);
 return std::min(1600.f,tipMetresPerSec*float(poolunits::perMetre(tableScale))*transfer);
}
// Consume the deep squeeze once, even if another menu or Easy Shot owns it.
// B must unlock without the still-held trigger immediately locking again.
struct FrontSqueeze {
 bool deep=false;
 bool sample(float pressure,bool allowed){
  if(!std::isfinite(pressure)||pressure<=.60f){deep=false;return false;}
  if(deep||pressure<.88f)return false;
  deep=true;
  return allowed;
 }
};
// A wheel handoff may briefly report a drawn weapon with an empty slot.
// Only treat it as raised fists after consecutive, uninterrupted reads.
struct EmptySlot {
 uint64_t since=0,last=0;
 void reset(){since=last=0;}
 bool steady(uint64_t now,bool empty){
  if(!empty){reset();return false;}
  if(!since||now<last||now-last>400)since=now;
  last=now;
  return now-since>=900;
 }
};
// Retain the bridge or chosen direction across a short late frame. Never grant
// permission to strike. A real trigger release or tracking loss cancels it.
constexpr uint64_t MaxPairGap=900;
inline bool expiredPair(uint64_t now,uint64_t lastPair){
 return lastPair&&now>=lastPair&&now-lastPair>MaxPairGap;
}
inline bool keepLine(uint64_t now,uint64_t lastPair,bool bridge,bool freshIdentity){
 return bridge&&freshIdentity&&lastPair&&now>=lastPair&&now-lastPair<=MaxPairGap;
}
constexpr float MaxStanceReach=175.f; // matches plugin.cpp 180u reach limit so Sunny keeps real pot shots

struct V {float x=0,y=0,z=0;};
inline V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
inline V operator-(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline V operator*(V a,float s){return {a.x*s,a.y*s,a.z*s};}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float len(V a){return std::sqrt(dot(a,a));}
// PoolVR uses a 7 mm radius. At 70 units per metre that fits within the
// native cue's .51-unit rounded cap, whose swept collision stays unchanged.
// Only the horizontal component can drive a ball on the cloth. For a
// glancing hit the impulse also spins a solid sphere about its centre.
// I=2/5*m*R^2, so the effective inverse mass grows with 5/2*(arm/R)^2.
// Work in game units throughout. This is a power correction, not a second
// contact detector. The swept tip, forward motion and grip gates still own
// eligibility. Do not let one long frame change the effective lever arm.
inline float contactPower(V axis,V toBall,float ballRadius,float cueScale){
 const float norm=len(axis);
 if(!(norm>.001f&&std::isfinite(norm)&&ballRadius>.001f&&std::isfinite(ballRadius)&&
      cueScale>.001f&&std::isfinite(cueScale)&&std::isfinite(dot(toBall,toBall))))return 0;
 axis=axis*(1.f/norm);
 const float horizontal=std::hypot(axis.x,axis.y);
 if(horizontal<=.25f)return 0;
 const auto off=toBall-axis*dot(toBall,axis);
 const float radius=len(off);
 const float face=.49f*cueScale;
 if(radius<=face)return horizontal;
 const float side=(off.x*axis.y-off.y*axis.x)/horizontal;
 const float arm=std::clamp(side*(1.f-face/radius)/ballRadius,-1.f,1.f);
 constexpr float reduced=1.f+.1406f/.54f;
 return horizontal*reduced/(reduced+2.5f*arm*arm);
}

// Releasing the trigger still releases the lock. A fresh squeeze in
// the same pose may reuse a wrist-to-grip calibration, never the old pose
// or a previous input. Coordinates are expressed in game units.
struct PlantPose {
 V point[2]{},forward[2]{},up[2]{},ball{};
 float scale=0;
 uint64_t at=0;
 bool equivalent(const PlantPose& next)const{
  if(!at||next.at<at||next.at-at>6000||!(scale>.01f&&std::isfinite(scale))||
     !(std::abs(next.scale-scale)<.001f&&len(next.ball-ball)<.21f*scale))return false;
  for(unsigned h=0;h<2;h++){
   if(!(len(next.point[h]-point[h])<.42f*scale&&len(next.forward[h]-forward[h])<.035f&&
        len(next.up[h]-up[h])<.035f))return false;
  }
  return true;
 }
};
// A cue has a fixed tip even when the bridge hand catches the butt.
// It stays that way round only while the shaft clearly points away from that hand.
// A cue held upright, leaning back a little, goes tip first into the bridge.
inline float bridgeDirectionSign(float along,float separation){return along<-.5f*separation?-1.f:1.f;}
inline float bridgeAimWeight(float separation){
 return std::clamp((separation-7.f)/14.f,0.f,1.f);
}
// The finite shaft includes both ends. All inputs use the same world frame.
inline bool touchingShaft(V hand,V tip,V axis,float length,float tolerance){
 if(!(length>0 && tolerance>0))return false;
 const float along=std::clamp(dot(tip-hand,axis),0.f,length);
 const V gap=hand-(tip-axis*along);
 return dot(gap,gap)<=tolerance*tolerance;
}
// A deliberate sideways movement larger than a palm must free the
// locked cue. Along the shaft the rear grip remains free to stroke.
inline bool onLockedLine(V offset,V axis,float scale){
 const auto lateral=offset-axis*dot(offset,axis);
 return scale>.01f && len(lateral)<=8.4f*scale; // 12 cm at player scale
}
// Two distinct supports are required: the bridge channel catches the shaft
// magnetically ahead of the rear hand (generous ~20cm catch like a VR rifle foregrip).
inline bool braced(V bridge,V rear,V tip,V axis,float length,float scale){
 return scale>0.f && dot(bridge-rear,axis)>=4.f*scale &&
        touchingShaft(bridge,tip,axis,length*scale,14.f*scale);
}
// Coordinates from the native 1000 x 500 table solver, in local model units.
inline bool aboveCloth(float x,float y){return x>=-109.7778f&&x<=112.4445f&&y>=-56.f&&y<=55.1112f;}
// Full table footprint including the outer wooden rails so leaning over the table never clips the shaft.
inline bool overTableFrame(float x,float y){return x>=-122.f&&x<=124.f&&y>=-66.f&&y<=66.f;}
// A locked stroke translates on its original line. Only the new segment
// beyond the tip (or the butt on a backswing) can enter the table. Clip
// travel at first contact with felt or wood, without steering the cue.
inline float slideClearance(V end,V axis,float travel){
 if(!(travel>0.f)||!std::isfinite(travel))return 0.f;
 auto box=[&](float x0,float x1,float y0,float y1,float top){
  float nearTime=0.f,farTime=travel;
  auto slab=[&](float start,float velocity,float low,float high){
   if(std::abs(velocity)<.000001f)return low<start&&start<high;
   float a=(low-start)/velocity,b=(high-start)/velocity;
   nearTime=std::max(nearTime,std::min(a,b));
   farTime=std::min(farTime,std::max(a,b));
   return nearTime<farTime;
  };
  if(!slab(end.x,axis.x,x0,x1)||!slab(end.y,axis.y,y0,y1))return;
  if(axis.z>=0.f&&nearTime==0.f&&end.z>=top-.001f)return;
  if(!slab(end.z,axis.z,-1.e5f,top))return;
  // At a tight starting clearance the rounded pose can be fractionally
  // below the surface. Motion back out must still work.
  if(nearTime==0.f&&axis.z>0.f)return;
  travel=nearTime;
 };
 constexpr float left=-109.7778f,right=112.4445f,lower=-56.f,upper=55.1112f;
 constexpr float felt=27.566667f-2.666667f,wood=felt+3.2f;
 box(left,right,lower,upper,felt+.8f);
 box(-122.f,left,-66.f,66.f,wood);
 box(right,124.f,-66.f,66.f,wood);
 box(left,right,-66.f,lower,wood);
 box(left,right,upper,66.f,wood);
 return travel;
}
// A guide must not promise a shot that the straight stroke cannot reach.
// Use table-local coordinates and the same rounded endcap as contact.
enum class Sight { Ready, Miss, Blocked };
inline Sight sightLine(V tip,V axis,V ball,float endRadius,float ballRadius,float tolerance){
 const V delta=ball-tip;
 const float along=dot(delta,axis);
 const V off=delta-axis*along;
 const float radius=endRadius+ballRadius+tolerance;
 const float squared=radius*radius-dot(off,off);
 if(!(along>0.f&&squared>0.f&&endRadius>0.f&&ballRadius>0.f&&tolerance>=0.f))return Sight::Miss;
 const float toContact=along+endRadius-std::sqrt(squared);
 if(toContact>0.f&&slideClearance(tip,axis,toContact)+.001f<toContact)return Sight::Blocked;
 return Sight::Ready;
}
inline float clothDepth(float tipZ,float tableZ,float scale){
 return std::max(0.f,tableZ+(27.566667f-2.666667f+.51f)*scale-tipZ);
}
inline float blockedAdvance(float penetration,float vertical,float advance){
 if(vertical>=-.02f||penetration<=0.f)return 0.f;
 return std::clamp(penetration/-vertical,0.f,std::max(0.f,advance));
}
// Distance from cue ball back to the rail plus room for a standing actor.
// Coordinates are the upstream 1000x500 physics plane; result is game units.
inline float stanceDistance(float x,float y,float nx,float ny){
 float bx=-109.777778f+x/4.5f,by=55.111111f-y/4.5f,dx=-nx,dy=ny,exit=1e6f;
 if(std::abs(dx)>.0001f)exit=std::min(exit,((dx>0?115.f:-115.f)-bx)/dx);
 if(std::abs(dy)>.0001f)exit=std::min(exit,((dy>0?62.f:-62.f)-by)/dy);
 return std::max(0.f,exit)+42.f;
}
struct Stroke {
 bool valid=false,armed=false;
 V previous{},previousDrive{};
 struct Motion {float advance,seconds;};
 Motion recent[12]{};
 unsigned count=0;
 float run=0;
 void interrupt(){count=0;run=0;}
 void reset(){valid=armed=false;interrupt();}
 void push(float travel,float dt){
  // The hand can move regularly while completed frames arrive unevenly.
  // Measure displacement over at most 45 ms of uninterrupted forward motion.
  // Do not delay the actual contact frame or blend across a direction change.
  count=std::min(12u,count+1);
  for(unsigned i=count-1;i>0;--i)recent[i]=recent[i-1];
  recent[0]={travel,dt};
  run+=travel;
 }
 // End the speed window at contact, even when the last sampled pose
 // is already beyond the ball. A fraction of the last linear segment
 // contributes, with the same fraction applied to distance and time.
 float pace(float window=.045f,float after=0.f) const {
  float advance=0,span=0;
  for(unsigned i=0;i<count&&span<window;i++){
   const float available=std::max(0.f,recent[i].seconds-(i?0.f:after));
   const float take=std::min(window-span,available);
   advance+=recent[i].advance*(take/recent[i].seconds);
   span+=take;
  }
  return span>0?advance/span:0;
 }
 // Metres, sampled from the same native game frame. The tip is the centre
 // of the cue endcap. A native two-hand hit also needs a push from the
 // tracked rear grip. Wrist collision correction alone cannot make a shot.
 float update(V tip,V axis,V ball,float dt,bool usable,float contactRadius=.041f,const V* driver=nullptr){
  if(!usable||!std::isfinite(dt)||dt<.001f||dt>.10f||!std::isfinite(contactRadius)||contactRadius<=0||contactRadius>.10f){reset();return 0;}
  const auto hand=driver?*driver:tip;
  if(!valid){previous=tip;previousDrive=hand;valid=true;return 0;}
  const V start=previous,step=tip-start,drive=hand-previousDrive;
  previous=tip;previousDrive=hand;
  const float distance=len(step),handDistance=len(drive);
  if(!(distance<=.25f&&handDistance<=.25f)){armed=false;interrupt();return 0;}
  const float behind=dot(ball-tip,axis);
  // Leave air between the endcap and the ball before rearming.
  if(behind>std::max(.055f,contactRadius+.014f)&&behind<.45f)armed=true;
  const float forward=dot(step,axis),pushAlong=dot(drive,axis);
  if(forward>.04f*dt&&forward>=.80f*distance&&pushAlong>.03f*dt&&pushAlong>=.66f*handDistance)
   push(std::min(forward,pushAlong),dt);
  else interrupt();
  const float t=distance>.00001f?std::clamp(dot(ball-start,step)/(distance*distance),0.f,1.f):0;
  if(len(start+step*t-ball)>=contactRadius)return 0;
  // Require 12 mm of forward travel including the contact frame. Sweeping
  // sideways, settling onto the bridge or nudging an overlapping tip must
  // clear the ball before another attempt, even if speed later increases.
  // Keep the instantaneous forward gate, but bound pace using the last
  // 60 Hz interval. One short render interval can understate hand speed.
  const float instant=forward/dt;
  float speed=0.f;
  if(armed&&instant>.08f&&run>=.012f&&dot(ball-start,axis)>0&&len(start-ball)>=contactRadius){
   float after=0.f;
   if(driver){
    // Re-use the swept rounded cap that admitted the shot. Solve for
    // first entry, not closest approach. The stable form remains accurate
    // when the ball was almost touching at the previous sample.
    const V gap=ball-start;
    const float approach=dot(gap,step);
    const float c=std::max(0.f,dot(gap,gap)-contactRadius*contactRadius);
    const float root=std::sqrt(std::max(0.f,approach*approach-dot(step,step)*c));
    if(approach+root>0.f)after=dt*(1.f-std::clamp(c/(approach+root),0.f,1.f));
   }
   speed=std::min({pace(.045f,after),pace(.016667f,after)*1.5f,4.f});
  }
  armed=false;interrupt();
  return speed>.08f?speed:0.f;
 }
};
}
