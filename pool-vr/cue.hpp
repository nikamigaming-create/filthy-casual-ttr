#pragma once
#include <algorithm>
#include <cmath>
namespace poolcue {
constexpr float MaxStanceReach=175.f; // matches plugin.cpp 180u reach limit so Sunny keeps real pot shots

struct V {float x=0,y=0,z=0;};
inline V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
inline V operator-(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline V operator*(V a,float s){return {a.x*s,a.y*s,a.z*s};}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float len(V a){return std::sqrt(dot(a,a));}
// A cue has a fixed tip even when the bridge hand catches the butt.
// Choose the direction nearest the already displayed shaft each sample.
inline float bridgeDirectionSign(float along){return along<0.f?-1.f:1.f;}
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
 bool valid=false,armed=false; V previous{};
 void reset(){valid=armed=false;}
 // Metres, sampled from the same native game frame. The sampled tip may be
 // the physical forward endcap center when contactRadius includes its radius.
 float update(V tip,V axis,V ball,float dt,bool usable,float contactRadius=.041f){
  if(!usable||!std::isfinite(dt)||dt<.001f||dt>.10f||!std::isfinite(contactRadius)||contactRadius<=0||contactRadius>.10f){reset();return 0;}
  if(!valid){previous=tip;valid=true;return 0;}
  V step=tip-previous; float distance=len(step);
  if(distance>.25f){previous=tip;armed=false;return 0;}
  float behind=dot(ball-tip,axis);
  // Keep a withdrawal gap beyond contact so a larger physical envelope cannot
  // rearm every frame while the cue remains against the ball.
  if(behind>std::max(.055f,contactRadius+.014f)&&behind<.45f)armed=true;
  V start=previous;previous=tip;
  float speed=dot(step,axis)/dt;
  float t=distance>.00001f?std::clamp(dot(ball-start,step)/(distance*distance),0.f,1.f):0;
  bool hit=len(start+step*t-ball)<contactRadius;
  if(armed&&speed>.08f&&hit&&dot(ball-start,axis)>0){armed=false;return std::min(speed,4.f);}
  return 0;
 }
};
}
