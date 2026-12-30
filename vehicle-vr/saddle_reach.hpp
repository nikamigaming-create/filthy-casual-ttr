#pragma once
#include "knee_steering.hpp"
#include "body_adapter.hpp"

// When the native torso is still turning from a side approach the far arm
// can run out of reach. Rotate the shoulder girdle and re-bend the elbow.
// Use the native wrist orientation, hand pose and current segment lengths.
namespace saddle_reach {
using scene::Vec;
using knee_steering::align;
using knee_steering::orient;
using knee_steering::rotation;
using knee_steering::unit;
using knee_steering::dot;

inline bool apply(void* rig,int h,Vec target,bool contact=false,bool boarding=false,bool shoulderHand=false){
 auto upper=scene::find(rig,h?"Bip01 R UpperArm":"Bip01 L UpperArm");
 auto lower=scene::find(upper,h?"Bip01 R Forearm":"Bip01 L Forearm");
 auto hand=scene::find(lower,h?"Bip01 R Hand":"Bip01 L Hand");
 if(!hand||!upper||!lower)return false;
 auto collar=scene::parent(upper);
 if(!hand||!collar||!scene::parent(collar)||!strstr(scene::name(collar),"Clavicle"))return false;
 auto diff=target-scene::palm(rig,h);
 float miss=scene::distance(diff,{});
 // Allow the natural palm-to-grip offset. Reject stale or unreachable jumps.
 if(!(miss>(contact?.4f:1.65f))||!std::isfinite(miss))return false;
 const bool large=miss>=((contact||boarding)?26.f:18.f);
 if(large&&!shoulderHand)return false;
 auto c=scene::world(collar),a=scene::world(upper),b=scene::world(lower),w=scene::world(hand);
 auto goal=w.p+diff*(contact?1.f:1.f-1.45f/miss);
 float u=scene::distance(a.p,b.p),v=scene::distance(b.p,w.p);
 if(!(u>5&&u<40&&v>5&&v<40))return false;
 // The rider's chest trails the controller frame for a few poses on
 // entering a sprint. Include the shoulder swing used by the solver
 // below in the maximum possible reach. A rotation through 1.05 radians
 // can displace the upper-arm joint by one clavicle length.
 if(large){
  float collarLength=scene::distance(c.p,a.p);
  if(!(collarLength>1.f&&collarLength<30.f&&scene::distance(a.p,goal)<u+v+collarLength))return false;
 }
 if(!vehicle_body::verified())return false;
 // Undo only this overextended arm's native world locks. Preserve the
 // current world transforms as local transforms before changing rotations.
 for(auto node:{collar,upper,lower,hand})vehicle_body::releaseWorldOverride(node);
 scene::setWorld(collar,c);scene::setWorld(upper,a);scene::setWorld(lower,b);scene::setWorld(hand,w);
 float reach=u+v-.05f;
 if(scene::distance(goal,a.p)>reach){
  auto arm=a.p-c.p,ray=goal-c.p;
  float l=scene::distance(arm,{}),r=scene::distance(ray,{});
  if(!(l>1&&r>1))return false;
  float angle=std::acos(std::clamp(dot(unit(arm),unit(ray)),-1.f,1.f));
  float limit=std::acos(std::clamp((l*l+r*r-reach*reach)/(2*l*r),-1.f,1.f));
  float shift=std::clamp(angle-limit,0.f,1.05f);
  auto tangent=unit(ray-unit(arm)*dot(ray,unit(arm)));
  auto dir=unit(arm)*std::cos(shift)+tangent*std::sin(shift);
  orient(collar,mounted_frame::mul(align(arm,dir),rotation(c)));
 }
 auto shoulder=scene::world(upper).p;
 Vec line=goal-shoulder;
 float d=std::clamp(scene::distance(line,{}),std::abs(u-v)+.05f,reach);
 auto axis=unit(line);
 float x=(d*d+u*u-v*v)/(2*d);
 auto elbow=b.p-a.p;
 auto bend=unit(elbow-axis*dot(axis,elbow));
 if(scene::distance(bend,{})<.5f)bend=unit(scene::cross(axis,{1,0,0}));
 auto mid=shoulder+axis*x+bend*std::sqrt(std::max(0.f,u*u-x*x));
 orient(upper,mounted_frame::mul(align(b.p-a.p,mid-shoulder),rotation(a)));
 orient(lower,mounted_frame::mul(align(w.p-b.p,shoulder+axis*d-mid),rotation(b)));
 orient(hand,rotation(w));
 float after=scene::distance(scene::palm(rig,h),target);
 if(after<miss)return true;
 orient(collar,rotation(c));orient(upper,rotation(a));orient(lower,rotation(b));orient(hand,rotation(w));
 return false;
}
// Filter only the elbow pole in the moving vehicle frame. The wrist
// endpoint and orientation remain the current native pose on every frame.
struct BendEstimate {
 void* rig=nullptr;
 void* support=nullptr;
 ULONGLONG at=0;
 Vec pole{};
 float variance=1;
};
inline BendEstimate estimates[2];
inline void stabilize(void* rig,int h,void* support){
 if(!rig||!support||!vehicle_body::verified())return;
 auto upper=scene::find(rig,h?"Bip01 R UpperArm":"Bip01 L UpperArm");
 auto lower=scene::find(upper,h?"Bip01 R Forearm":"Bip01 L Forearm");
 auto hand=scene::find(lower,h?"Bip01 R Hand":"Bip01 L Hand");
 if(!upper||!lower||!hand)return;
 auto frame=scene::world(support),a=scene::world(upper),b=scene::world(lower),w=scene::world(hand);
 auto axis=unit(w.p-a.p);
 float u=scene::distance(a.p,b.p),v=scene::distance(b.p,w.p),d=scene::distance(w.p,a.p);
 if(!(u>5&&u<40&&v>5&&v<40&&d>std::abs(u-v)+.1f&&d<u+v-.01f))return;
 float along=(d*d+u*u-v*v)/(2*d);
 float radius=std::sqrt(std::max(0.f,u*u-along*along));
 auto project=[&](Vec p){return p-axis*dot(axis,p);};
 auto down=unit(project(scene::rotate(frame,{h?.58f:-.58f,-.33f,-1})));
 auto observed=unit(project(b.p-a.p));
 if(dot(observed,down)<.1f||radius<1.f)observed=down;
 auto measure=scene::inverseRotate(frame,unit(down*.55f+observed*.45f));
 auto& s=estimates[h];
 auto now=GetTickCount64();
 if(s.rig!=rig||s.support!=support||now-s.at>160)s={rig,support,now,measure,1};
 // Random walk Kalman update. A nearly extended arm gives very little
 // evidence for twist, so rely more on the last usable bending plane.
 float prediction=s.variance+.12f*(now-s.at)*.001f;
 float noise=.025f+1.f/(radius*radius+1.f);
 float gain=prediction/(prediction+noise);
 s.pole=unit(s.pole+(measure-s.pole)*gain);
 s.variance=(1-gain)*prediction;s.at=now;
 auto bend=unit(project(scene::rotate(frame,s.pole)));
 if(dot(bend,bend)<.9f)return;
 auto mid=a.p+axis*along+bend*radius;
 if(scene::distance(mid,b.p)<.05f)return;
 auto before=scene::palm(rig,h);
 for(auto n:{upper,lower,hand})vehicle_body::releaseWorldOverride(n);
 scene::setWorld(upper,a);scene::setWorld(lower,b);scene::setWorld(hand,w);
 orient(upper,mounted_frame::mul(align(b.p-a.p,mid-a.p),rotation(a)));
 orient(lower,mounted_frame::mul(align(w.p-b.p,w.p-mid),rotation(b)));
 orient(hand,rotation(w));
 if(scene::distance(before,scene::palm(rig,h))>.12f||scene::distance(scene::world(hand).p,w.p)>.12f){
  scene::setWorld(upper,a);scene::setWorld(lower,b);scene::setWorld(hand,w);
 }
}
}
