#pragma once
#include "knee_steering.hpp"

// Passenger animation must not drive the mount or the gameplay reference.
// Work below the actor root, on the final vehicle pose, in world units.
namespace passenger_ik {
using namespace knee_steering;
inline void solve(void* a,void* b,void* c,Vec goal,Vec pole){
 if(!a||!b||!c)return;
 auto base=scene::world(a),joint=scene::world(b),tip=scene::world(c);
 float u=scene::distance(base.p,joint.p),v=scene::distance(joint.p,tip.p);
 float distance=scene::distance(goal,base.p);
 if(!(u>3&&u<65&&v>3&&v<65&&distance>1&&distance<110))return;
 auto axis=unit(goal-base.p);
 auto bend=unit(pole-axis*dot(pole,axis));
 if(dot(bend,bend)<.9f)return;
 float d=std::clamp(distance,std::abs(u-v)+.1f,u+v-.1f);
 float along=(u*u+d*d-v*v)/(2*d);
 auto mid=base.p+axis*along+bend*std::sqrt(std::max(0.f,u*u-along*along));
 orient(a,mounted_frame::mul(align(joint.p-base.p,mid-base.p),rotation(base)));
 joint=scene::world(b);
 orient(b,mounted_frame::mul(align(scene::world(c).p-joint.p,base.p+axis*d-joint.p),rotation(joint)));
 orient(c,rotation(tip));
}
// The live player has separate spine and pelvis branches. Pin both bases
// after the animation pass. Preserve the HMD camera and reach back to the
// hands that were published this frame, including wheel contacts.
inline void rider(void* rig,const scene::Transform& frame,Vec target,bool saddle,unsigned vehicle,bool shoulders=false,const Vec* ridingDirection=nullptr){
 auto pelvis=scene::find(rig,"Bip01 Pelvis"),spine=scene::find(rig,"Bip01 Spine");
 if(!pelvis||!spine||scene::parent(pelvis)!=scene::parent(spine))return;
 auto h=scene::world(pelvis),s=scene::world(spine);
 if(!(h.scale>.3f&&h.scale<2.f&&scene::distance(h.p,target)<75.f&&scene::distance(s.p,target)<75.f))return;
 Vec palms[]={scene::palm(rig,0),scene::palm(rig,1)};
 auto joint=target+scene::rotate(frame,{0,1.608f,6.193f})*h.scale;
 if(!vehicle_body::verified())return;
 // Seat-space pivot plus one rigid transform for the trunk. The tracked
 // chest supplies the lean direction, never a scale or segment length.
 void* chain[]={spine,scene::find(rig,"Bip01 Spine1"),scene::find(rig,"Bip01 Spine2")};
 if(!chain[1]||!chain[2])return;
 scene::Transform before[]={s,scene::world(chain[1]),scene::world(chain[2])};
 auto span=before[2].p-s.p;
 // Keep the tracked lean independent of the carrier's animated seat travel.
 auto aim=ridingDirection?*ridingDirection:(shoulders?span:before[2].p-joint);
 if(!(scene::distance(span,{})>3.f))return;
 auto swing=mounted_frame::identity();
 if(dot(unit(aim),unit(span))>(ridingDirection?-.15f:.1f)){
  auto direction=unit(aim);
  auto source=unit(span);
  // A tracked look down should not fold the chest back on itself.
  if(!ridingDirection&&dot(source,direction)<.75f)direction=unit(source+direction);
  swing=align(source,direction);
 }
 scene::Transform rot{};memcpy(rot.r,swing.a,sizeof swing.a);
 h.p=target;
 vehicle_body::releaseWorldOverride(pelvis);
 if(!scene::setWorld(pelvis,h))return;
 for(int j=0;j<3;j++){
  vehicle_body::releaseWorldOverride(chain[j]);
  auto part=before[j];
  auto orientation=mounted_frame::mul(swing,rotation(part));
  memcpy(part.r,orientation.a,sizeof part.r);
  part.p=joint+scene::rotate(rot,before[j].p-s.p);
  if(!scene::setWorld(chain[j],part))return;
 }
 for(int i=0;i<2;i++){
  // Shoulder riders receive the same-frame grip poses in endPublication.
  if(!shoulders)saddle_reach::apply(rig,i,palms[i],true,true);
  if(saddle){
   auto thigh=scene::find(rig,i?"Bip01 R Thigh":"Bip01 L Thigh");
   auto calf=scene::find(rig,i?"Bip01 R Calf":"Bip01 L Calf");
   auto ankle=scene::find(rig,i?"Bip01 R Foot":"Bip01 L Foot");
   auto side=i?1.f:-1.f;
   solve(thigh,calf,ankle,target+scene::rotate(frame,{side*23.f,9,-44})*h.scale,
         scene::rotate(frame,{side*.68f,1,.45f}));
  }
 }
 if(!testDir.empty()){
  float stretch=0;
  for(int j=1;j<3;j++)stretch=std::max(stretch,std::abs(
   scene::distance(scene::world(chain[j]).p,scene::world(chain[j-1]).p)-
   scene::distance(before[j].p,before[j-1].p)));
  static std::ofstream trace(testDir+"\\driver-contact.csv");static unsigned frames=0;
  if(frames++<60000){
   trace<<GetTickCount64()<<','<<vehicle<<','<<saddle<<','<<scene::distance(scene::world(pelvis).p,target)<<','
        <<scene::distance(scene::world(spine).p,joint)<<','<<scene::distance(scene::palm(rig,0),palms[0])<<','
        <<scene::distance(scene::palm(rig,1),palms[1])<<','<<stretch<<'\n';
   if(frames%24==0)trace.flush();
  }
 }
}
// Keep only the solved local bone transforms. Never retain dereferenceable
// actor pointers between frames. Re-resolve nodes on the live skeleton.
struct SeatPose {
 unsigned id{},vehicle{};
 void* rig{};
 void* trunk{};
 Mat orientation{};
 float scale{};
 struct Joint {std::string name;scene::Transform local;};
 std::vector<Joint> joints;
 void capture(void* root){
  joints.clear();
  auto add=[&](std::string name){
   if(auto n=scene::find(root,name.c_str()))joints.push_back({name,scene::local(n)});
  };
  for(auto suffix:{"Pelvis","Spine","Spine1","Spine2","Neck","Neck1","Head"})
   add(std::string("Bip01 ")+suffix);
  for(auto side:{"Bip01 L ","Bip01 R "}){
   for(auto suffix:{"Clavicle","UpperArm","Forearm","Hand","Thigh","Calf","Foot","Toe0"})
    add(std::string(side)+suffix);
   for(int i=0;i<5;i++)for(auto digit:{"","1","2"})
    add(std::string(side)+"Finger"+char('0'+i)+digit);
  }
 }
};
inline SeatPose locked[4];
inline void clearSeats(){for(auto& p:locked)p={};}
inline void apply(void* rig,const scene::Transform& basis,Vec pivot,bool saddle,unsigned id,unsigned vehicle,int slot,float footDrop=16.f){
 auto pelvis=scene::find(rig,"Bip01 Pelvis"),trunk=scene::find(rig,"Bip01 NonAccum");
 auto head=scene::find(rig,"Bip01 Head");
 if(!pelvis||!trunk||!head||scene::parent(pelvis)!=trunk)return;
 auto hips=scene::world(pelvis),t=scene::world(trunk);
 if(!(scene::distance(hips.p,pivot)<128&&hips.scale>.5f&&hips.scale<1.6f))return;
 if(slot<0||slot>=4)return;
 auto& pose=locked[slot];
 if(pose.rig==rig&&pose.trunk==trunk&&pose.id==id&&pose.vehicle==vehicle&&std::abs(t.scale-pose.scale)<.001f){
  for(auto& j:pose.joints)
   if(auto n=scene::find(trunk,j.name.c_str()))scene::local(n)=j.local;
  auto r=mounted_frame::mul(rotation(basis),pose.orientation);
  memcpy(t.r,r.a,sizeof t.r);
  t.p=pivot-scene::rotate(t,scene::local(pelvis).p)*t.scale;
  if(!scene::setWorld(trunk,t))return;
 }else{
 auto vec=[&](Vec a){return scene::rotate(basis,a);};
 // Move the common spine/pelvis parent. The two branches are siblings.
 // Align the torso with the seat normal without inheriting a standing sway.
 auto swing=align(scene::world(head).p-hips.p,vec({0,saddle?5.f:0.f,58}));
 // A teammate can still face the pilot on the first seated frame. Remove
 // that yaw before capturing the pose, using the anatomical shoulder axis.
 auto left=scene::find(trunk,"Bip01 L UpperArm"),right=scene::find(trunk,"Bip01 R UpperArm");
 if(!left||!right)return;
 auto shoulders=scene::world(right).p-scene::world(left).p;
 scene::Transform swingBasis{};memcpy(swingBasis.r,swing.a,sizeof swingBasis.r);
 auto across=scene::inverseRotate(basis,scene::rotate(swingBasis,shoulders));
 if(std::hypot(across.x,across.y)<5)return;
 float yaw=-std::atan2(across.y,across.x);
 float c=std::cos(yaw),s=std::sin(yaw);
 Mat level={{{c,-s,0},{s,c,0},{0,0,1}}};
 auto frame=rotation(basis);
 auto face=mounted_frame::mul(frame,mounted_frame::mul(level,mounted_frame::transpose(frame)));
 auto r=mounted_frame::mul(face,mounted_frame::mul(swing,rotation(t)));
 memcpy(t.r,r.a,sizeof t.r);
 t.p=pivot-scene::rotate(t,scene::local(pelvis).p)*t.scale;
 if(!scene::setWorld(trunk,t))return;
 for(int i=0;i<2;i++){
  float side=i?1.f:-1.f;
  auto thigh=scene::find(rig,i?"Bip01 R Thigh":"Bip01 L Thigh");
  auto calf=scene::find(rig,i?"Bip01 R Calf":"Bip01 L Calf");
  auto ankle=scene::find(rig,i?"Bip01 R Foot":"Bip01 L Foot");
  auto shoulder=scene::find(rig,i?"Bip01 R UpperArm":"Bip01 L UpperArm");
  auto elbow=scene::find(rig,i?"Bip01 R Forearm":"Bip01 L Forearm");
  auto wrist=scene::find(rig,i?"Bip01 R Hand":"Bip01 L Hand");
  auto foot=saddle?Vec{side*23,9,-44}:Vec{side*10,32,-footDrop};
  auto hand=saddle?Vec{side*13,34,13}:Vec{side*12,20,11};
  solve(thigh,calf,ankle,pivot+vec(foot*hips.scale),vec({side*(saddle?.68f:.08f),1,.45f}));
  // Do not capture the pointed toe of a walking animation. Keep the
  // metatarsal forward with a shallow downward pitch in the footwell.
  if(ankle&&!saddle){
   auto toe=scene::find(ankle,i?"Bip01 R Toe0":"Bip01 L Toe0");
   auto footPose=scene::world(ankle);
   if(toe)orient(ankle,mounted_frame::mul(align(scene::world(toe).p-footPose.p,vec({side*.08f,1,-.42f})),rotation(footPose)));
  }
  solve(shoulder,elbow,wrist,pivot+vec(hand*hips.scale),vec({side*.35f,-1,-.7f}));
  if(wrist&&!saddle){
   auto knuckle=scene::find(wrist,i?"Bip01 R Finger2":"Bip01 L Finger2");
   auto palm=scene::world(wrist);
   if(knuckle)orient(wrist,mounted_frame::mul(align(scene::world(knuckle).p-palm.p,vec({-side*.25f,1,-.21f})),rotation(palm)));
  }
 }
 pose.capture(trunk);
 pose.rig=rig;pose.trunk=trunk;pose.id=id;pose.vehicle=vehicle;pose.scale=t.scale;
 pose.orientation=mounted_frame::mul(mounted_frame::transpose(rotation(basis)),r);
 }
 if(!testDir.empty()){
  static std::ofstream out(testDir+"\\passenger-pose.csv");static unsigned serial=0;
  if(serial++<50000){
   auto h=scene::inverseRotate(basis,scene::world(head).p-pivot);
   out<<GetTickCount64()<<','<<id<<','<<scene::distance(scene::world(pelvis).p,pivot)<<','<<h.x<<','<<h.y<<','<<h.z;
   for(auto name:{"Bip01 L Hand","Bip01 R Hand","Bip01 L Foot","Bip01 R Foot","Bip01 L UpperArm","Bip01 R UpperArm","Bip01 L Finger12","Bip01 R Finger12"}){
    auto joint=scene::find(trunk,name);
    auto v=joint?scene::inverseRotate(basis,scene::world(joint).p-pivot):Vec{};
    out<<','<<v.x<<','<<v.y<<','<<v.z;
   }
   out<<'\n';
   if(serial%24==0)out.flush();
  }
 }
}
}
