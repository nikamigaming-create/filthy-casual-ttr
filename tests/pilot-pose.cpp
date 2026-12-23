#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <limits>
#include "../vehicle-vr/grip_attachment.hpp"
#include "../vehicle-vr/pilot_pose.hpp"

// Replay a pair of fixed cockpit controls through wide torso turns, at
// different actor heights and aircraft attitudes. No game or XR hooks.
int main(){
 using namespace pilot_pose;
 int count=0;
 for(float scale:{.68f,.89f,1.f,1.27f,1.48f}){
  for(float bank:{-.8f,0.f,.8f}){
   Mat cabin=axes({std::cos(bank),0,std::sin(bank)},{0,0,1});
   Vec origin{1580,-2148,320};
   auto toWorld=[&](Vec v){return origin+apply(cabin,v)*scale;};
   for(float side:{-1.f,1.f}){
    Arm arm{};
    arm.upper.pose.scale=scale;
    arm.collar.old.p=toWorld({0,0,0});
    arm.upper.old.p=toWorld({11.24f*side,0,0});
    arm.lower.old.p=toWorld({11.24f*side,17.364f,0});
    arm.wrist.old.p=toWorld({11.24f*side,35.492f,0});
    Mat id=mounted_frame::identity();memcpy(arm.wrist.old.r,id.a,sizeof id.a);
    Vec lastShoulder{},lastElbow{};
    Mat lastRoll{},lastCuff{};
    for(int i=-340;i<=340;i++){
     float angle=i*.001f;
     Vec up=unit({.09f*std::sin(angle),.52f,1.f});
     Mat spine=axes(up,{-std::cos(angle),std::sin(angle),0});
     Mat chest=mul(mul(cabin,spine),Mat{{{0,0,1},{0,1,0},{-1,0,0}}});
     Vec base=origin+apply(chest,{3.023f*side,0,31.68f})*scale;
     Vec goal=toWorld({side<0?-18.24f:14.24f,side<0?43.4f:45.4f,21.76f});
     if(!arm.solve(side,base,goal,cabin,chest))return 1;
     Vec a=arm.upper.pose.p,b=arm.lower.pose.p,c=arm.wrist.pose.p;
     if(length(c-goal)>.005f)return 2;
     if(std::abs(length(a-base)-11.24f*scale)>.002f||
        std::abs(length(b-a)-17.364f*scale)>.002f||
        std::abs(length(c-b)-18.128f*scale)>.002f)return 3;
     Mat roll=rotation(arm.upper.pose);
     Mat cuff=rotation(arm.cuff.pose);
     if(length(arm.cuff.pose.p-b)>.001f||length(arm.sleeve.pose.p-a)>scale||
        dot(apply(cuff,{1,0,0}),unit(c-b))<.9998f)return 8;
     if(i!=-340&&(length(a-lastShoulder)>.12f||length(b-lastElbow)>.5f||
           dot(apply(roll,{0,0,1}),apply(lastRoll,{0,0,1}))<.998f||
           dot(apply(cuff,{0,0,1}),apply(lastCuff,{0,0,1}))<.998f))return 4;
     lastShoulder=a;lastElbow=b;lastRoll=roll;lastCuff=cuff;
     ++count;
    }
    if(arm.solve(side,origin,origin,cabin,cabin))return 5;
    if(arm.solve(side,origin,{0,std::numeric_limits<float>::quiet_NaN(),0},cabin,cabin))return 6;
    if(!arm.solve(side,origin,toWorld({side*14,66,18}),cabin,cabin)||
       length(arm.wrist.pose.p-origin)>46.74f*scale)return 7;
   }
  }
 }
 std::printf("Passed %d seated reach, rotation and bone length checks.\n",count);
 return 0;
}
