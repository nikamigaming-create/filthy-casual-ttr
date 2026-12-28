#pragma once
// Rigid, root-space poses shared by the avatar's grips and each wheel.
// The skeleton's animated carrier basis does not define a wheel axle.
namespace bike_fit {
using V=scene::Vec;
using M=mounted_frame::Mat;
using mounted_frame::mul;
using mounted_frame::apply;
struct Model {int family;unsigned base,sibling;};
inline constexpr Model models[]={
#define FC_BIKE_BODY(kind,file,sha,a,b) {kind,a,b},
#include "bike_catalog.inl"
#undef FC_BIKE_BODY
};
inline int qualified(unsigned baseId){
 const unsigned local=baseId&0xffffff;
 if(!local)return 0;
 for(const auto& model:models)if(local==model.base||local==model.sibling)return model.family;
 return 0;
}
// Height in model units at the rider's cushion. The pelvis centre sits
// above that contact plane. Grip reach and foot position use the same root.
// The calibrated head stays in tracking space as the frame leans underneath.
struct Seat { V surface,eye,ankle; };
inline constexpr Seat seats[]={
 // The forward view must clear both collarbones and the near sleeve
 // through a two-hand sweep, including the tallest Classic seat.
 {{0,-12,58.9f},{0,21,111.5f},{22,5,29}},
 {{0,-13,67.3f},{0,11.5f,120},{17,16,27.8f}},
 {{0,-22,58.2f},{0,-5.5f,113.5f},{18,15,26}}
};
// Centres of full grip cross sections on the three 8b meshes, clear
// of the levers and the tapered ends. In the chassis bind frame.
inline constexpr V bars[3][2]={
 {{-26,45.67f,73.f},{26,43.87f,72.64f}},
 {{-31,26.83f,89.83f},{31,26.95f,90.16f}},
 {{-26,17.09f,98.80f},{26,19.25f,99.01f}}
};
// Reach budget from the tracked TTWVR skeleton. Measure both wrists in
// rider units relative to the lumbar joint. Incline the torso toward
// the farther bar on a turn, leaving the camera and arm lengths alone.
struct Posture { V direction; float radians,span; };
inline Posture posture(V left,V right){
 V targets[2]={left+V{-2.22f,-3.23f,3.44f},right+V{2.22f,-3.23f,3.44f}};
 const float side=std::clamp((right.y-left.y)/73.f,-.168f,.168f);
 const float length=std::sqrt(1.f-side*side);
 float lo=.085f,hi=1.065f;
 auto reach=[&](float a){
  const float sn=std::sin(a),cs=std::cos(a);
  const V mid{31.27f*side,31.27f*length*sn-3.18f*cs,31.27f*length*cs+3.18f*sn};
  return std::max(scene::distance(targets[0],mid+V{-3.02f,0,0}),
                  scene::distance(targets[1],mid+V{3.02f,0,0}));
 };
 // Clavicle + upper arm + forearm = 46.73. Leave room to bend.
 for(int n=0;n<10;n++){
  float a=(lo+hi)*.5f;
  if(reach(a)>43.5f)lo=a;else hi=a;
 }
 return {{side,length*std::sin(hi),length*std::cos(hi)},hi,reach(hi)};
}
struct Tyre { V centre,axis;float radius; };
struct Frame { V neck; Tyre front,rear; };
inline constexpr Frame fits[]={
 // Standard. The fork cuts off the upper sector of both tyres in the
 // donor. Use both ends of the hub, including the small axle angles.
 {{0,48,64},{{.100567f,65.23330f,26.63787f},{.99959103f,-.02802639f,-.00568282f},27.14663f},
             {{-.196064f,-46.47674f,27.21324f},{.99994845f,.00190338f,.00997410f},27.14663f}},
 {{0,42,72},{{.344696f,72.24299f,28.44909f},{1,0,0},28.87036f},
             {{.116758f,-51.01636f,28.65601f},{1,0,0},28.87036f}},
 {{0,38,74},{{.138618f,93.04595f,28.22319f},{1,0,0},28.44453f},
             {{.056732f,-52.04910f,27.87005f},{1,0,0},28.31110f}}
};
inline M spin(V axis,float a){
 float c=std::cos(a),s=std::sin(a),k=1-c;
 float x=axis.x,y=axis.y,z=axis.z;
 return {{{c+x*x*k,x*y*k-z*s,x*z*k+y*s},
          {y*x*k+z*s,c+y*y*k,y*z*k-x*s},
          {z*x*k-y*s,z*y*k+x*s,c+z*z*k}}};
}
struct Pose {
 M r;V t;
 V at(V p)const{return t+apply(r,p);}
 Pose wheel(Tyre w,float angle)const{
  auto next=mul(r,spin(w.axis,angle));
  return {next,at(w.centre)-apply(next,w.centre)};
 }
};
struct Assembly {Pose frame,fork;};
inline Assembly solve(const Frame& f,float yaw,float bank,float pitch){
 const auto lean=spin({0,1,0},bank);
 const auto load=spin({1,0,0},pitch);
 const auto turn=spin({0,0,-1},yaw);
 const V back=f.rear.centre,hub=f.front.centre;
 // Pitch about the rear axle. Slide the steered assembly along the fork
 // rake until the front hub has its unloaded height. Applying lean last
 // keeps the contact line as the roll axis. No independent tyre offsets.
 const V rearShift=back-apply(load,back);
 const M steered=mul(load,turn);
 const V head=rearShift+apply(load,f.neck);
 const V rake=apply(steered,hub-f.neck);
 const V travel=rake*((hub.z-head.z-rake.z)/rake.z);
 return {{mul(lean,load),apply(lean,rearShift)},
         {mul(lean,steered),apply(lean,head-apply(steered,f.neck)+travel)}};
}
}
