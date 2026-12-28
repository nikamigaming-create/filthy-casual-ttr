#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

// Handlebar and clutch input for the three qualified 8b frames only. This
// controller requests native drive effort. It never writes a transform.
namespace bike_drive {
using Clock=std::uint64_t;
enum class Mode : int {Automatic=0,Manual=1,Trigger=2};
inline const char* label(Mode m) {
 return m==Mode::Manual?"MANUAL":m==Mode::Trigger?"TRIGGER":"AUTO";
}
inline float lever(float v){return std::clamp((v-.09f)/.86f,0.f,1.f);}
inline float barAngle(float leftForward,float rightForward,float width,bool left,bool right){
 if(!std::isfinite(width)||width<20.f||!std::isfinite(leftForward)||!std::isfinite(rightForward))return 0;
 const float d=left&&right?(leftForward-rightForward):left?2*leftForward:right?-2*rightForward:0;
 const float r=std::atan2(d,width);
 return std::copysign(std::clamp((std::abs(r)-.035f)/.278f,0.f,1.f),r);
}
// Sprung mass only. Keep the eyes level, and never add tilt to the collision
// controller. Limit the visual bank so the outside grip remains in reach.
// Analytic critical damping keeps the response consistent between XR rates.
struct Spring {
 float x=0,v=0;
 void step(float goal,float w,float dt){
  const float error=x-goal,b=v+w*error,decay=std::exp(-w*dt);
  x=goal+(error+b*dt)*decay;
  v=(v-w*b*dt)*decay;
 }
};
struct Suspension {
 Spring bank{},pitch{};
 float oldSpeed=0;
 bool first=true;
 void step(float speed,float yawDps,float support,float dt,bool live){
  if(!std::isfinite(dt)||!std::isfinite(speed)||!std::isfinite(support)||!std::isfinite(yawDps)||
     dt<0||dt>.126f){*this={};return;}
  if(!live||dt==0){first=true;return;}
  const float load=std::clamp(support,0.f,1.f);
  const float acceleration=first?0.f:(speed-oldSpeed)/std::max(.001f,dt);
  first=false;oldSpeed=speed;
  const float lateral=speed*yawDps*.01745329252f;
  // Shift weight into the bend and load the fork under braking. The
  // unloaded wheels stay on the measured road as the frame pitches.
  bank.step(load*std::clamp(.34f*std::atan2(lateral,9.81f),-.098f,.098f),10.5f,dt);
  pitch.step(load*std::clamp(acceleration*.0021f,-.032f,.018f),17.f,dt);
 }
};
// A tracked pose or a new squeeze cannot refresh an old trigger. After
// an inactive, late or failed action read, observe active neutral on that
// same action before accepting a held value. Called under the input lock.
struct Action {
 Clock stamp=0;
 bool released=false;
 bool read(Clock now)const{return released&&stamp&&now>=stamp&&now-stamp<200;}
 void update(Clock now,bool valid,bool down){
  if(!valid){*this={};return;}
  released=!down||read(now);
  stamp=now;
 }
};
struct Inputs {
 Action squeeze,trigger,stick,click;
 void update(Clock now,int id,bool active,float x,float y){
  bool ok=active&&std::isfinite(x)&&std::isfinite(y);
  switch(id){
   case 0:squeeze.update(now,ok,x>=.35f);break;
   case 1:trigger.update(now,ok,x>=.09f);break;
   case 4:stick.update(now,ok,std::abs(x)>.27f||std::abs(y)>.27f);break;
   case 5:click.update(now,ok,x>.5f);break;
  }
 }
 unsigned mask(Clock now)const{
  return unsigned(squeeze.read(now))|(unsigned(trigger.read(now))<<1)|
         (unsigned(stick.read(now))<<2)|(unsigned(click.read(now))<<3);
 }
 bool live(Clock now,bool left)const{
  const unsigned required=left?15u:3u;
  return (mask(now)&required)==required;
 }
};
struct Sample{
 Clock at=0;
 float speed=0;             // signed metres per second
 float twist=0;             // degrees from the grasp frame about the right bar
 float left=0,right=0;      // each trigger is a separate, claimed lever
 float selector=0;          // left stick Y
 bool live=false,onLeft=false,onRight=false,button=false;
};
enum class Signal {None,ModeChanged,Shift,NeedClutch,TooFast,WaitForStop,Ready};
struct Output{
 float throttle=0,brake=0,clutch=0,effort=0,limit=0,torque=1;
 int gear=1;
 bool ready=false;
 Signal signal=Signal::None;
};
inline float ceiling(int gear){
 constexpr float forward[5]={0,4.1f,6.7f,9.4f,12.f};
 return gear<0?1.8f:forward[std::clamp(gear,0,4)];
}
struct Gearbox{
 Mode mode=Mode::Automatic;
 int gear=1;
 Clock hold=0,last=0;
 bool armed=false,buttonReleased=false,shiftReleased=false;
 void clear(){*this={};}
 Output tick(const Sample& s){
  const bool ok=s.live&&std::isfinite(s.speed)&&std::isfinite(s.twist)&&std::isfinite(s.left)&&
    std::isfinite(s.right)&&std::isfinite(s.selector)&&s.at&&(!last||(s.at>=last&&s.at-last<=450));
  last=s.at;
  Output o;o.gear=gear;o.limit=ceiling(gear);
  const bool grips=s.onLeft&&s.onRight;
  if(!ok){
   hold=0;armed=buttonReleased=shiftReleased=false;
   return o;
  }
  // Dropping the throttle disarms propulsion, including in Trigger mode.
  // A tracked trigger is still a brake after grip release. Keep processing
  // reverse-stop logic and the common signed brake output below.
  const bool driveHold=s.onRight&&(mode!=Mode::Manual||grips);
  if(!driveHold){hold=0;armed=buttonReleased=shiftReleased=false;}
  const float v=std::abs(s.speed);
  const float twist=std::clamp((s.twist-4.f)/27.f,0.f,1.f);
  const bool manual=mode==Mode::Manual;
  const float gas=mode==Mode::Trigger?lever(s.right):twist;
  o.brake=mode==Mode::Trigger?lever(s.left):manual?lever(s.right):std::max(lever(s.left),lever(s.right));
  o.clutch=manual?(s.onLeft?lever(s.left):1.f):0.f;
  const bool centered=std::abs(s.selector)<.27f;
  const bool idle=gas<.02f&&s.left<.09f&&s.right<.09f&&twist<.02f;
  if(!s.button&&driveHold){hold=0;buttonReleased=true;}
  if(s.button&&buttonReleased){
   if(!grips||!idle||!centered||v>.065f){
    hold=0;buttonReleased=false;o.signal=Signal::WaitForStop;
   }else if(!hold)hold=s.at;
   else if(s.at-hold>=850){
    mode=Mode((int(mode)+1)%3);gear=1;armed=buttonReleased=shiftReleased=false;hold=0;
    o.signal=Signal::ModeChanged;o.gear=gear;o.limit=ceiling(gear);return o;
   }
  }
  // Losing tracking or entering a menu requires a new neutral input. A held
  // game trigger, gear lever or click can never restart a stationary bike.
  if(driveHold&&!armed&&idle&&!s.button&&centered){armed=true;o.signal=Signal::Ready;}
  if(driveHold&&centered)shiftReleased=true;
  if(armed&&manual&&shiftReleased&&std::abs(s.selector)>.69f){
   shiftReleased=false;
   int next=std::clamp(gear+(s.selector>0?1:-1),-1,4);
   if(!grips||o.clutch<.78f)o.signal=Signal::NeedClutch;
   else if(next==gear){}
   else if((next<=0||gear<0)&&v>.18f)o.signal=Signal::WaitForStop;
   else if(next>0&&v>ceiling(next)+.30f)o.signal=Signal::TooFast;
   else{gear=next;o.signal=Signal::Shift;}
  }
  if(!manual){
   // Reverse is a deliberate stationary selection. Releasing the stick
   // while rolling backwards brakes first, even with the throttle held.
   if(v<=.06f){
    if(centered&&gear<0){gear=1;armed=false;}
    if(armed&&s.selector<-.76f&&gas<.04f&&shiftReleased){gear=-1;shiftReleased=false;}
   }
   if(gear<0&&(!driveHold||s.selector>-.35f))o.brake=1;
   if(gear>0){
    if(gear<4&&v>.91f*ceiling(gear))++gear;
    else if(gear>1&&v<.74f*ceiling(gear-1))--gear;
   }
  }
  o.ready=armed;o.gear=gear;o.limit=ceiling(gear);
  o.torque=gear<0?.41f:1.04f-.075f*(gear-1);
  if(o.brake>0){
   // The arcade actuator has a signed axis. Never command opposite travel
   // at rest just because someone keeps a brake lever squeezed.
   if(v>.001f)o.effort=-std::copysign(.12f+.88f*o.brake,s.speed);
  }else if(armed&&gear&&v<o.limit&&(!manual||grips)){
   o.throttle=std::clamp(gas*(1.f-o.clutch),0.f,1.f);
   if(o.throttle>0)o.effort=std::copysign(.12f+.88f*o.throttle,float(gear));
  }
  return o;
 }
};
}
