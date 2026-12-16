#pragma once
#include <chrono>
#include "bottle_impact.hpp"

namespace heavy_throws {
enum class Family { Mini, Missile, Rocket, Small, Large };
struct Spec {
 const char *name,*master;
 unsigned base;
 const char *effects;
 unsigned effect;
 Family family;
};
constexpr const char *NV="FalloutNV.esm",*LR="LonesomeRoad.esm",*GRA="GunRunnersArsenal.esm";
constexpr Spec types[]={
#define FC_THROW(key, master, base, effects, effect, family) {#key, master, base, effects, effect, Family::family},
#include "heavy_throws.def"
#undef FC_THROW
};
constexpr unsigned count=sizeof(types)/sizeof(types[0]);
enum class Result { Wait, Cancel, Impact };
// A native hand release must be followed by continuous free flight and
// an actual collision. Gravity alone cannot turn a dropped object into a throw.
struct Flight {
 bottle_impact::Sample previous{};
 double released=-1,touch=-1;
 bottle_impact::Vec surface{};
 unsigned air=0;
 bool thrown=false,done=false;
 Result update(const bottle_impact::Sample& s,float distance,bool hard=false){
  if(done||!s.valid||!s.body||!std::isfinite(distance))return stop();
  if(s.held){
   if(released>=0)return stop();
   previous=s;
   return Result::Wait;
  }
  double dt=s.seconds-previous.seconds;
  if(s.body!=previous.body||!(dt>0&&dt<=.1))return stop();
  if(released<0)released=s.seconds;
  double age=s.seconds-released;
  if(age>5)return stop();
  // The solver can publish the contact before updating the body's velocity.
  // Compare against the last free-flight frame only within this contact window.
  if(s.contact||touch>=0){
   if(air<2||!thrown||distance<=24)return stop();
   if(touch<0){touch=s.seconds;surface=s.surfaceVelocity;}
   if(s.seconds-touch>.065)return stop();
   auto response=s;
   response.contact=true;
   response.surfaceVelocity=surface;
   auto hit=bottle_impact::judge(previous,response);
   if(hit.smash&&(!hard||hit.closingSpeed>=4.f)){
    done=true;
    return Result::Impact;
   }
   return Result::Wait;
  }
  if(age<=.1 && std::hypot(s.velocity.x,s.velocity.y)>=1.5f)thrown=true;
  if(age>.1&&!thrown)return stop();
  ++air;
  previous=s;
  return Result::Wait;
 }
 Result stop(){done=true;return Result::Cancel;}
};
}
