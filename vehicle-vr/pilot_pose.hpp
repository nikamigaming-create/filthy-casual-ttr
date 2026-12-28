#pragma once
#include "knee_steering.hpp"
#include "body_adapter.hpp"
#include "grip_attachment.hpp"

// TTR 1.2 can turn the standing spine around its long axis while following
// a moving aircraft. Use the seated pelvis, physical head, tracked wrists and
// the moving cabin instead. This runs after the native hand and seat solves.
namespace pilot_pose {
using knee_steering::Mat;
using knee_steering::Vec;
using knee_steering::dot;
using knee_steering::unit;
using knee_steering::rotation;
using mounted_frame::apply;
using mounted_frame::mul;

inline Mat axes(Vec x,Vec zHint){
 auto y=unit(scene::cross(zHint,x));
 auto z=scene::cross(x,y);
 return {{{x.x,y.x,z.x},{x.y,y.y,z.y},{x.z,y.z,z.z}}};
}
inline float length(Vec v){return scene::distance(v,{});}
inline bool valid(Vec p){return std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z);}
inline bool proper(Mat m){
 auto x=apply(m,{1,0,0}),y=apply(m,{0,1,0}),z=apply(m,{0,0,1});
 return std::abs(dot(scene::cross(x,y),z)-1)<.025f;
}
// A short time constant only on the torso. Never delay the wrist, HMD,
// input or control samples. Reset at a new rig, seat, or publication gap.
struct Posture {
 void* rig{};
 void* seat{};
 long long at{};
 Vec angles{};
 inline Vec update(void* actor,void* chair,Vec want){
  LARGE_INTEGER now,frequency;
  QueryPerformanceCounter(&now);QueryPerformanceFrequency(&frequency);
  float dt=float(now.QuadPart-at)/float(frequency.QuadPart);
  if(actor!=rig||chair!=seat||!at||dt<0||dt>.25f)angles=want;
  else {
   float w=1.f-std::exp(-std::min(dt,.035f)/.092f);
   angles=angles+(want-angles)*w;
  }
  rig=actor;seat=chair;at=now.QuadPart;return angles;
 }
};
inline Posture seated;

struct Segment {
 void* node{};
 scene::Transform old{};
 scene::Transform pose{};
 bool load(void* biped,const char* name){
  node=scene::find(biped,name);
  if(!node||!scene::parent(node))return false;
  old=pose=scene::world(node);
  return valid(old.p)&&old.scale>.3f&&old.scale<2.f;
 }
 bool set(Vec p,const Mat& m){
  if(!valid(p)||!proper(m))return false;
  pose.p=p;memcpy(pose.r,m.a,sizeof pose.r);return true;
 }
};

inline Mat roll(float radians){
 float c=std::cos(radians),s=std::sin(radians);
 return {{{1,0,0},{0,c,-s},{0,s,c}}};
}
struct Arm {
 Segment collar,upper,lower,wrist,sleeve,cuff;
 bool load(void* rig,int i){
  return collar.load(rig,i?"Bip01 R Clavicle":"Bip01 L Clavicle")&&
         upper.load(rig,i?"Bip01 R UpperArm":"Bip01 L UpperArm")&&
         lower.load(rig,i?"Bip01 R Forearm":"Bip01 L Forearm")&&
         wrist.load(rig,i?"Bip01 R Hand":"Bip01 L Hand")&&
         sleeve.load(rig,i?"Bip01 RUpArmTwistBone":"Bip01 LUpArmTwistBone")&&
         cuff.load(rig,i?"Bip01 R ForeTwist":"Bip01 L ForeTwist")&&
         scene::parent(upper.node)==collar.node&&scene::parent(sleeve.node)==upper.node&&
         scene::parent(cuff.node)==lower.node;
 }
 // Both twist branches carry skinned geometry, and the Pip-Boy rides the
 // left ForeTwist. They have their own world overrides. Attach them to the
 // solved limb with the installed 1.2 rig's rest roll and allow pronation
 // about the elbow-to-wrist axis. A wrist turn must never move the elbow.
 bool twists(float side){
  auto u=rotation(upper.pose),f=rotation(lower.pose);
  auto h=mul(mounted_frame::transpose(f),rotation(wrist.pose));
  float rest=side*2.08f;
  float spin=h.a[2][1]*std::cos(rest)-h.a[1][1]*std::sin(rest);
  float angle=side*.34f+.63f*std::clamp(spin,-1.f,1.f);
  auto shift=side<0?Vec{-.963f,.061f,-.073f}:Vec{};
  return sleeve.set(upper.pose.p+apply(u,shift)*upper.pose.scale,mul(u,roll(-side*.318f)))&&
         cuff.set(lower.pose.p,mul(f,roll(angle)));
 }
 bool solve(float side,Vec base,Vec endpoint,const Mat& cabin,const Mat& chest){
  float c=length(upper.old.p-collar.old.p);
  float u=length(lower.old.p-upper.old.p),v=length(wrist.old.p-lower.old.p);
  if(!(c>4&&c<24&&u>6&&u<35&&v>6&&v<35))return false;
  // Clavicle rotation is the only reach extension. Maintain all three
  // physical lengths, including when the goal lies beyond maximum reach.
  Vec across=unit(apply(chest,{side,-.10f,-.055f}));
  Vec ray=endpoint-base;
  float r=length(ray),limit=u+v-.12f;
  if(!(r>.1f&&r<130))return false;
  Vec toward=ray*(1/r);
  float facing=std::clamp(dot(across,toward),-1.f,1.f);
  float cosine=std::clamp((c*c+r*r-limit*limit)/(2*c*r),-1.f,1.f);
  float turn=std::clamp(std::acos(facing)-std::acos(cosine),0.f,1.03f);
  Vec tangent=unit(toward-across*facing);
  across=unit(across*std::cos(turn)+tangent*std::sin(turn));
  auto shoulder=base+across*c;
  auto axis=unit(endpoint-shoulder);
  float d=std::clamp(length(endpoint-shoulder),std::abs(u-v)+.1f,limit);
  float x=(u*u-v*v+d*d)/(2*d);
  Vec pole=apply(cabin,{.62f*side,-.21f,-1});
  auto bend=unit(pole-axis*dot(pole,axis));
  if(dot(bend,bend)<.9f)return false;
  auto elbow=shoulder+axis*x+bend*std::sqrt(std::max(0.f,u*u-x*x));
  auto hand=shoulder+axis*d;
  // Supply a stable roll reference as well as a bend. Simply aligning a
  // flipping native upper arm to a good elbow point leaves the skin spinning.
  auto lateral=apply(cabin,{-1,0,-.43f*side});
  return collar.set(base,axes(across,apply(chest,{0,-side*.5f,-side})))&&
         upper.set(shoulder,axes(unit(elbow-shoulder),lateral))&&
         lower.set(elbow,axes(unit(hand-elbow),lateral))&&
         wrist.set(hand,rotation(wrist.old))&&twists(side);
 }
};

// The bike's reach is determined by the moving fork and cushion. Its head
// never defines a steering target. Keep the same arm solver and rollback as
// the cockpit, replacing only the torso origin and orientation.
struct BikePosture {Vec pivot,axis;float scale;};
inline bool publish(void* rig,void* seat,const scene::Transform& frame,const bool held[2],
                    const Vec targets[2],const Vec* roadEye,const BikePosture* bike=nullptr){
 if(!rig||!seat||!vehicle_body::verified())return false;
 Segment back[4];Arm arms[2];
 auto head=scene::find(rig,"Bip01 Head"),neck=scene::find(rig,"Bip01 Neck1");
 if(!neck||!head||scene::parent(head)!=neck||
    !back[0].load(rig,"Bip01 Spine")||!back[1].load(rig,"Bip01 Spine1")||
    !back[2].load(rig,"Bip01 Spine2")||!back[3].load(rig,"Bip01 Neck")||
    scene::parent(neck)!=back[3].node||!arms[0].load(rig,0)||!arms[1].load(rig,1))return false;
 auto eyes=scene::world(head),neckPose=scene::world(neck);
 const auto cabin=rotation(frame);
 const auto root=bike?bike->pivot:back[0].old.p;
 // The second segment is stable even as the native VR body stretches
 // the lower spine to reach a standing head. Derive the seated scale from it.
 float scale=bike?bike->scale:length(back[2].old.p-back[1].old.p)/9.043f;
 if(!(scale>.55f&&scale<1.6f))return false;
 auto local=scene::inverseRotate(frame,eyes.p-root)*(1/scale);
 auto front=scene::inverseRotate(frame,{eyes.r[0][1],eyes.r[1][1],eyes.r[2][1]});
 if(!valid(local)||!valid(front)||local.z<6||local.z>96)return false;
 // Derive neutral shoulders from the fitted eye above each model's
 // cushion, independent of the user's head direction on entry.
 Vec neutral{0,16.8f,38.f};
 float chestLength=31.68f,fore=.52f;
 if(roadEye){
  neutral=scene::inverseRotate(frame,*roadEye-root)*(1/scale)+Vec{0,-9.1f,-5};
  if(!valid(neutral))return false;
  Vec collar{0,neutral.y-1.f,neutral.z-9.7f};
  chestLength=std::clamp(length(collar),19.f,33.f);
  fore=std::clamp(collar.y/std::max(18.f,collar.z),-.38f,.66f);
 }
 Vec tilt{};
 if(!bike)tilt=seated.update(rig,seat,{std::clamp((local.x-neutral.x)*.012f,-.18f,.18f),
                 fore+std::clamp((local.y-neutral.y)*.013f,-.20f,.25f),
                 std::clamp(.21f*std::atan2(front.x,front.y),-.34f,.34f)});
 else chestLength=31.27f;
 auto up=unit(bike?bike->axis:Vec{tilt.x,tilt.y,1});
 auto axis=axes(up,{-std::cos(tilt.z),std::sin(tilt.z),0});
 auto spine=mul(cabin,axis);
 auto chest=mul(spine,Mat{{{0,0,1},{0,1,0},{-1,0,0}}});
 const Vec longAxis=apply(spine,{1,0,0});
 if(!back[0].set(root,spine)||!back[1].set(root+longAxis*(7.48f*scale),spine)||
    !back[2].set(root+longAxis*(16.523f*scale),spine)||
    !back[3].set(root+longAxis*((chestLength+1.417f)*scale),spine))return false;
 for(int i=0;i<2;i++){
  auto& arm=arms[i];
  auto& goal=vehicle_grip::targets[i];
  auto wrist=arm.wrist.old.p;
  if(held[i]&&goal.active)wrist=wrist+(targets[i]-scene::palm(rig,i));
  float side=i?1.f:-1.f;
  auto base=root+apply(chest,{3.023f*side,bike?-3.18f:0.f,chestLength})*scale;
  if(!arm.solve(side,base,wrist,cabin,chest))return false;
 }
 // The native neck can also spin through 180 degrees inside the hidden
 // head. Keep its center and scales. Counter-rotate the head's local space
 // so the tracked head and its children retain their original world poses.
 // Do not divide by the tiny local scale used to hide the head in VR.
 auto headLocal=scene::local(head),adjusted=headLocal,neckNew=neckPose;
 Mat basis=axes(unit(longAxis+apply(rotation(eyes),{.66f,0,0})),
                apply(spine,{0,0,1})+apply(rotation(eyes),{0,0,.63f}));
 if(!proper(basis)||!proper(rotation(neckPose)))return false;
 auto counter=mul(mounted_frame::transpose(basis),rotation(neckPose));
 auto updated=mul(counter,rotation(headLocal));
 adjusted.p=apply(counter,headLocal.p);
 memcpy(adjusted.r,updated.a,sizeof adjusted.r);
 memcpy(neckNew.r,basis.a,sizeof neckNew.r);
 // Compute the entire pose before touching a node. Parent-first writes.
 auto& a=arms[0];auto& b=arms[1];
 Segment* order[]={back,back+1,back+2,back+3,&a.collar,&a.upper,&a.lower,&a.wrist,&a.sleeve,&a.cuff,
                   &b.collar,&b.upper,&b.lower,&b.wrist,&b.sleeve,&b.cuff};
 for(auto segment:order)vehicle_body::releaseWorldOverride(segment->node);
 vehicle_body::releaseWorldOverride(neck);
 auto commit=[&](bool restore){
  bool ok=true;
  for(auto item:order)ok=scene::setWorld(item->node,restore?item->old:item->pose)&&ok;
  scene::local(head)=restore?headLocal:adjusted;
  return scene::setWorld(neck,restore?neckPose:neckNew)&&ok;
 };
 if(!commit(false)||length(scene::world(head).p-eyes.p)>.16f){commit(true);return false;}
 return true;
}
}
