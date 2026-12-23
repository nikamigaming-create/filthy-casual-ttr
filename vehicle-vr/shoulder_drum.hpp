#pragma once
#include "../scene_adapter.hpp"
#include <array>
#include <cstdint>

namespace shoulder_drum {
using scene::Vec;
// Sphere fitted to the upper head skin of the Capital Vault mutant in
// Bip01 Head space. The centre turns with his skull. A strike must enter
// the upper cap from above. The palm estimate includes the glove.
inline constexpr Vec centre{8.f,-1.f,0.f};
inline constexpr float radius=9.5f, touch=radius+.85f;
inline float capHeight(Vec p){
 const float r2=p.x*p.x+p.y*p.y;
 return r2<=8.f*8.f?std::sqrt(touch*touch-r2):0.f;
}
inline bool enters(Vec a,Vec b){
 auto dot=[](Vec u,Vec v){return u.x*v.x+u.y*v.y+u.z*v.z;};
 auto v=b-a;
 float aa=dot(v,v),bb=dot(a,v),cc=dot(a,a)-touch*touch;
 float disc=bb*bb-aa*cc;
 if(!(v.z<0&&aa>0&&cc>0&&bb<0&&disc>=0))return false;
 float t=cc/(-bb+std::sqrt(disc));
 return t>=0&&t<=1&&a.z+t*v.z>=6.5f;
}
inline bool finite(Vec v){
 return std::isfinite(v.x)&&std::isfinite(v.y)&&std::isfinite(v.z);
}

inline bool freeHand(bool live,std::uint64_t age,bool held,bool occupied,float grip,float trigger){
 return live&&age<120&&!held&&!occupied&&grip>=0&&grip<.35f&&trigger>=0&&trigger<.15f;
}

// Sample the two hands independently after the final arm solve. The palm
// travels relative to the moving skull (+Z up, game units). Only the real
// controller in tracking space (+Y up, metres) can supply striking speed.
struct Stroke {
 Vec lastPalm{},lastGrip{};
 double at=0,hitAt=-1;
 float raised=0,down=0,low=0;
 bool valid=false,armed=false,contact=false;
 float update(double now,Vec palm,Vec grip){
  if(!finite(palm)||!finite(grip)||!std::isfinite(now)){*this={};return 0;}
  const float dt=float(now-at);
  if(!valid||dt<=0.f||dt>.10f||scene::distance(grip,lastGrip)>.04f+8.f*dt){
   *this={};
   valid=true;
   armed=palm.z>touch+4.f;
   low=raised=grip.y;
   lastPalm=palm;lastGrip=grip;at=now;
   return 0;
  }
  auto from=lastPalm;
  float dy=lastGrip.y-grip.y;
  lastGrip=grip;lastPalm=palm;at=now;
  down+=(dy/dt-down)*std::min(dt/.035f,1.f);
  low=std::min(low,grip.y);
  if(contact&&(palm.z>touch+2.f||palm.z< -3.f||!capHeight(palm)))contact=false;
  if(!armed&&palm.z>touch+4.f&&grip.y-low>=.065f){
   armed=true;raised=grip.y;
  }
  if(!armed)return 0;
  raised=std::max(raised,grip.y);
  const bool reached=enters(from,palm);
  if(!reached&&palm.z>6.5f)return 0;
  armed=false;low=grip.y;
  if(!reached||now-hitAt<.085||raised-grip.y<.05f||down<.30f||dy<=0)return 0;
  hitAt=now;
  contact=true;
  return std::clamp(.18f+.82f*(down-.30f)/2.1f,.18f,1.f);
 }
};

inline constexpr int sampleRate=48000, sampleCount=sampleRate*3/10;
using Note=std::array<short,sampleCount>;
// Original short hand-drum samples. The membrane relaxes after impact,
// the higher partials die first, and a filtered slap sits above the tone.
inline void synth(Note& out,int hand){
 const float hz=hand?318.f:211.f;
 const float ring=hand?1.22f:1.f;
 std::uint32_t noise=hand?71837:50659;
 float smooth=0,air=0;
 for(int i=0;i<sampleCount;i++){
  float t=float(i)/sampleRate,u=t*ring;
  float phase=6.28318531f*hz*(t+.0016f*(1.f-std::exp(-87.f*t)));
  noise=1664525u*noise+1013904223u;
  float random=float(noise>>8)/8388608.f-1.f;
  smooth+=.57f*(random-smooth);air+=.13f*(smooth-air);
  float body=.64f*std::sin(phase)*std::exp(-17.f*u)
            +.31f*std::sin(1.59f*phase+.25f)*std::exp(-29.f*u)
            +.19f*std::sin(2.16f*phase+.59f)*std::exp(-36.f*u)
            +.14f*std::sin(2.67f*phase)*std::exp(-47.f*u)
            +.12f*std::sin(3.5f*phase)*std::exp(-79.f*u);
  float slap=(smooth-air)*(.68f*std::exp(-195.f*t)+.19f*std::exp(-53.f*t));
  float edge=std::min({1.f,i/26.f,(sampleCount-1-i)/450.f});
  out[i]=short(30500.f*edge*std::tanh((body+slap)*1.18f));
 }
}
}
