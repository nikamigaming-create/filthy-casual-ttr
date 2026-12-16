#pragma once
#include "../native_pose_dispatch.hpp"
#include "../vehicle-vr/adapter.hpp"
#include "field_screen.hpp"
// Authored centimetre-space device. All contact and display transforms are
// sampled after the same native hand publication; no independent XR timer pose.
namespace field_device {
inline Scripts* api{};inline Script *insert{},*attach{};
inline scene::WorldPin scenePin;
inline Form* player{};inline void *rig{},*node{};inline ULONGLONG retry=0;
inline std::atomic<int> mode{0},event{-1};inline std::atomic<bool> enabled{false};
inline std::atomic<int> hovered{-1};inline std::atomic<bool> triggerDown{false};
inline scene::Vec debugEmitter{},debugScreen[3]{};
// Collision supplies a length only. A parked placement marker may be anywhere.
inline std::atomic<float> beamReach{250.f};
inline void *probeNode{},*muzzleNode{},*plugNode{},*jackNode{},*beamNode{},*ringNode[2]{},*cableNode[64]{};
inline void *greenBeam{},*redBeam{};
inline scene::Vec aimDirection{},hit{},hitNormal{0,0,1};inline bool hitValid=false;inline bool armed[6]{};inline scene::Transform mount{};inline std::atomic<bool> valid{false};
inline bool wristHost=false, cableFrame=false;
inline scene::Vec cableAcross{};
inline constexpr float cm=.6999125f;
inline void hide(void* n,bool off,int depth=0){if(!n||depth>40)return;
 auto& flags=scene::field<unsigned>(n,0x30);if(off)flags|=1;else flags&=~1u;
 auto vt=scene::field<void**>(n,0);if(!reinterpret_cast<void*(__thiscall*)(void*)>(vt[3])(n))return;
 auto count=scene::field<unsigned short>(n,0xA6);auto children=scene::field<void**>(n,0xA0);if(children&&count<4096)for(unsigned i=0;i<count;i++)hide(children[i],off,depth+1);
}
inline void reset(){if(node)hide(node,true);scenePin.restore();field_screen::reset();player=nullptr;rig=node=nullptr;retry=0;valid=false;enabled=false;hovered=-1;triggerDown=false;mode=0;event=-1;wristHost=cableFrame=false;memset(armed,0,sizeof armed);}
inline scene::Vec unit(scene::Vec p){float n=scene::distance(p,{});return n>.0001f?p*(1/n):scene::Vec{};}
inline scene::Transform frame(scene::Vec pos,scene::Vec z,float scale){
 scene::Vec x=unit(scene::cross(std::abs(z.z)>.9f?scene::Vec{0,1,0}:scene::Vec{0,0,1},z)),y=scene::cross(z,x);scene::Transform t{};t.p=pos;t.scale=scale;
 scene::Vec axes[]={x,y,z};for(int j=0;j<3;j++){t.r[0][j]=axes[j].x;t.r[1][j]=axes[j].y;t.r[2][j]=axes[j].z;}return t;
}
inline void segment(void* n,scene::Vec a,scene::Vec b){if(!n)return;auto delta=b-a;float len=scene::distance(delta,{});if(len<.001f){hide(n,true);return;}hide(n,false);scene::setWorld(n,frame(a,delta*(1/len),len/cm));}
// The bases of the index and little finger define the grip axis. Their
// midpoint and wrist define forward. No animated distal joints steer a prop.
inline bool gripFrame(void* root,int h,scene::Transform& out){
 auto wrist=scene::find(root,h?"Bip01 R Hand":"Bip01 L Hand");
 auto index=scene::find(wrist,h?"Bip01 R Finger1":"Bip01 L Finger1");
 auto pinky=scene::find(wrist,h?"Bip01 R Finger4":"Bip01 L Finger4");
 if(!wrist||!index||!pinky)return false;
 auto w=scene::world(wrist).p,a=scene::world(index).p,b=scene::world(pinky).p;
 auto z=unit(a-b),forward=(a+b)*.5f-w;
 auto y=unit(forward-z*(forward.x*z.x+forward.y*z.y+forward.z*z.z));
 auto x=unit(scene::cross(y,z));y=scene::cross(z,x);
 if(scene::distance(x,{})<.99f||scene::distance(z,{})<.99f)return false;
 out={};scene::Vec axes[]={x,y,z};for(int j=0;j<3;j++){out.r[0][j]=axes[j].x;out.r[1][j]=axes[j].y;out.r[2][j]=axes[j].z;}
 out.p=scene::palm(root,h);out.scale=vehicle_adapter::unitsPerMetre()/69.99125f;
 return std::isfinite(out.scale)&&out.scale>.01f;
}
inline void expose(void* child){
 if(!child)return;
 hide(child,false);
 for(auto p=scene::parent(child);p;p=scene::parent(p)){
  scene::field<unsigned>(p,0x30)&=~1u;if(p==node)break;
 }
}
inline void coiledLead(scene::Vec start,scene::Vec end,scene::Vec up,scene::Vec leftHand,scene::Vec rightHand,float scale){
 const auto delta=end-start;const float span=scene::distance(delta,{});
 if(span<.1f){for(auto n:cableNode)hide(n,true);cableFrame=false;return;}
 auto dot=[](scene::Vec a,scene::Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;};
 const auto axis=delta*(1/span);
 auto across=(cableFrame?cableAcross:up);across=across-axis*dot(across,axis);
 if(scene::distance(across,{})<.05f)across=scene::cross(axis,std::abs(axis.z)<.9f?scene::Vec{0,0,1}:scene::Vec{1,0,0});
 across=unit(across);cableAcross=across;cableFrame=true;
 const auto around=scene::cross(axis,across);
 const auto bow=up*(5.f*cm*scale)+scene::Vec{0,0,-std::clamp(span*.16f,3.f,9.f)*scale};
 auto keepClear=[&](scene::Vec point,scene::Vec centre,float radius){
  const auto direction=point-centre;const auto distance=scene::distance(direction,{});
  return distance<radius?centre+(distance>.01f?direction*(radius/distance):up*radius):point;
 };
 auto last=start;
 for(int i=0;i<64;i++){
  const float t=float(i+1)/64.f,envelope=std::sin(t*3.14159265f),phase=t*6*6.2831853f;
  auto next=start+delta*t+bow*envelope+(across*std::cos(phase)+around*std::sin(phase))*(std::min(1.1f*cm*scale,span/19.f)*envelope);
  if(i>2&&i<60){next=keepClear(next,leftHand,5.f*cm*scale);next=keepClear(next,rightHand,4.f*cm*scale);}
  if(i==63)next=end;
  segment(cableNode[i],last,next);last=next;
 }
}
inline void publish(bool completed){
 valid=false;if(!completed||!player||!node||!enabled){if(node)hide(node,true);return;}
 auto root=scene::root(player);if(root!=rig){hide(node,true);scenePin.restore();field_screen::reset();node=rig=nullptr;return;}
 auto hand=scene::find(root,"Bip01 L Hand"),finger=scene::find(root,"Bip01 R Finger12");
 if(!hand||!finger){hide(node,true);return;}
 // Anatomical sockets: both handles follow the published hand bones, not
 // a controller/aim basis that can disagree with the visible fingers.
 scene::Transform left{},right{};
 if(!gripFrame(root,0,left)||!gripFrame(root,1,right)){hide(node,true);return;}
 mount=left;mount.scale*=1.2f; // larger terminal; authored grip centre remains anchored
 // Terminal +Y runs along its handle toward the index knuckle; +Z faces
 // back toward the wrist. Probe +Z uses that same handle axis, +Y forward.
 for(int row=0;row<3;row++){mount.r[row][1]=left.r[row][2];mount.r[row][2]=-left.r[row][1];}
 mount.p=left.p-scene::rotate(mount,{-4.2f*1.3f*cm,0,-4.8f*cm})*mount.scale;
 if(!scene::setWorld(node,mount)){hide(node,true);return;}hide(node,wristHost);bool liveScreen=!wristHost&&field_screen::upload(node);
 if(wristHost){expose(probeNode);expose(beamNode);for(auto n:ringNode)expose(n);for(auto n:cableNode)expose(n);}
 // Publish the ray from the final world transform of the visible probe.
 auto probe=probeNode;auto wrist=scene::find(root,"Bip01 R Hand");scene::Vec emitter{},socket{};
 if(probe&&wrist){
  auto pose=right;pose.p=pose.p-scene::rotate(pose,{0,0,-.8f*cm})*pose.scale;if(!scene::setWorld(probe,pose)){hide(node,true);return;}
  const auto mounted=scene::world(muzzleNode?muzzleNode:probe);
  const auto y=unit(scene::rotate(mounted,{0,1,0}));
  aimDirection=y;
  emitter=muzzleNode?scene::world(muzzleNode).p:pose.p+scene::rotate(pose,{0,9.3f*cm,5.7f*cm})*pose.scale;socket=plugNode?scene::world(plugNode).p:pose.p+scene::rotate(pose,{0,0,-7*cm})*pose.scale;
  debugEmitter=emitter;valid=true;
  const scene::Vec screenPoints[]={{-6.25f*1.3f,8.05f,1.8f},{6.25f*1.3f,8.05f,1.8f},{-6.25f*1.3f,-1.45f,1.8f}};
  for(int i=0;i<3;i++)debugScreen[i]=mount.p+scene::rotate(mount,screenPoints[i]*cm)*mount.scale;
  field_screen::noPointer();auto end=emitter+y*beamReach.load();hovered=-1;
  auto localOrigin=scene::inverseRotate(mount,emitter-mount.p)*(1/(mount.scale*cm));auto localDir=scene::inverseRotate(mount,y);
  if(!wristHost&&localDir.z<-.1f){float t=(1.8f-localOrigin.z)/localDir.z;auto p=localOrigin+localDir*t;if(t>0){
   if(p.x>=-6.25f*1.3f&&p.x<=6.25f*1.3f&&p.y>=-1.45f&&p.y<=8.05f){hovered=field_screen::point(p.x,p.y,mode);end=mount.p+scene::rotate(mount,p*cm)*mount.scale;}
   for(int i=0;i<6;i++){float bx=i<3?-4.f+4*i:-4.3f+4.3f*(i-3),by=i<3?-4.f:-7.2f;float dx=p.x/1.3f-bx,dy=p.y-by;if(dx*dx+dy*dy<1.4f*1.4f){hovered=i;end=mount.p+scene::rotate(mount,p*cm)*mount.scale;break;}}
  }}
  segment(beamNode,emitter,end);
  const int hoveredControl=hovered.load();
  const bool green=hitValid||(hoveredControl>=0&&hoveredControl!=3);
  hide(greenBeam,!green);
  hide(redBeam,green);
  auto ring=ringNode[green?0:1];hide(ringNode[green?1:0],true);
  hide(ring,false);
  if(ring){auto normal=hovered>=0?scene::Vec{mount.r[0][2],mount.r[1][2],mount.r[2][2]}:hitValid?hitNormal:y*(-1.f);const auto contact=hovered<0&&hitValid?hit:end;scene::setWorld(ring,frame(contact+normal*.12f,normal,mount.scale*(hovered>=0?.055f:1.f)));}
  if(wristHost){
   auto search=root;while(scene::parent(search))search=scene::parent(search);
   auto body=scene::find(search,"PipBoyArm:0");
   auto device=body?scene::parent(body):scene::find(search,"PipBoyArm");
   if(!device){body=scene::find(search,"PipBoyArmFemale:0");if(body)device=scene::parent(body);}
   if(device){
    const auto p=scene::world(device);
    const auto button=scene::find(device,"PipBoyButton03");
    // The second port sits beside the lamp jack, embedded into the same wall
    // of the case. The ferrule lip starts inside the casing at each arm size.
    const auto at=button?scene::local(button).p+scene::Vec{-.6f,-.70f,-1.20f}:scene::Vec{11.27f,-2.38f,3.11f};
    const auto outward=unit(scene::rotate(p,{-.04f,-1.f,.14f}));
    const auto seat=p.p+scene::rotate(p,at)*p.scale;
    if(jackNode){expose(jackNode);scene::setWorld(jackNode,frame(seat,outward,p.scale));}
    coiledLead(seat+outward*(jackNode?.9f*p.scale:0.f),socket,outward,left.p,right.p,right.scale);
   }else{hide(jackNode,true);for(auto n:cableNode)hide(n,true);}
  }else{
   auto start=mount.p+scene::rotate(mount,{7*cm*1.3f,-9*cm,-5.3f*cm})*mount.scale;
   const auto outward=unit(scene::rotate(mount,{1,0,0}));
   if(jackNode){expose(jackNode);scene::setWorld(jackNode,frame(start,outward,mount.scale));}
   coiledLead(start+outward*(jackNode?.9f*mount.scale:0.f),socket,outward,left.p,right.p,right.scale);
  }
 }
 if(wristHost)return;
 int current=mode;hide(scene::find(node,"FC_DisplayCommand"),liveScreen||current!=2);hide(scene::find(node,"FC_DisplayWorkshop"),liveScreen||current!=1);hide(scene::find(node,"FC_DisplayOff"),liveScreen||current!=0);
 auto lever=scene::find(node,"FC_ModeSwitch_Press");if(lever){scene::local(lever).p.x=(current-2)*4*cm*1.3f;scene::update(lever);}
 auto tip=scene::inverseRotate(mount,scene::world(finger).p-mount.p)*(1/(mount.scale*cm));
 for(int i=0;i<6;i++){
  float x=i<3?-4.f+4*i:-4.3f+4.3f*(i-3),y=i<3?-4.f:-7.2f,z=i<3?2.5f:1.7f;
  float dx=tip.x/1.3f-x,dy=tip.y-y,depth=z-tip.z;bool radial=dx*dx+dy*dy<1.1f*1.1f;
  if(!radial||tip.z>z+.6f)armed[i]=true;
  if(radial&&depth>=.12f&&depth<1.f&&armed[i]){int idle=-1;if(event.compare_exchange_strong(idle,i))armed[i]=false;}
  if(i>=3){const char*names[]={"FC_Place_Press","FC_Radio_Press","FC_Back_Press"};auto p=scene::find(node,names[i-3]);if(p){scene::local(p).p.z=-std::clamp(hovered==i&&triggerDown?.22f:radial?depth:0.f,0.f,.22f)*cm;scene::update(p);}}
 }
}
inline bool init(Scripts* s){api=s;
 insert=s->compile("begin function {}\nSetFunctionValue (InsertNode player 3 \"FCFieldMount\")\nend");
 attach=s->compile("begin function {}\nSetFunctionValue (AttachModel player 3 \"FCFieldMount|FilthyCasual\\field-controller.nif\")\nend");
 return insert&&attach&&vehicle_adapter::heldPolicyVerified()&&native_pose_dispatch::subscribe(nullptr,publish);
}
inline void tick(Form* actor,int selected,bool gameplay,bool weapon){
 player=actor;mode=selected;enabled=gameplay&&selected&&actor&&(wristHost||!vehicle_adapter::occupied(0,weapon))&&!vehicle_adapter::occupied(1,weapon);
 if(!actor)return;auto root=scene::root(actor);if(root!=rig){if(node)hide(node,true);scenePin.restore();node=nullptr;rig=root;retry=0;}
 if(!enabled||!root){if(node)hide(node,true);return;}
 auto now=GetTickCount64();if(!node&&now>=retry){
  retry=now+1500;Element v;api->call(insert,nullptr,nullptr,&v,0);api->call(attach,nullptr,nullptr,&v,0);node=scene::find(root,"FCFieldMount");
  if(node){probeNode=scene::find(node,"FC_Probe");muzzleNode=scene::find(probeNode,"FC_ProbeMuzzle");plugNode=scene::find(probeNode,"FC_ProbeSocket");jackNode=scene::find(node,"FC_WristJack");beamNode=scene::find(node,"FC_PointerBeam");ringNode[0]=scene::find(node,"FC_TargetValid");ringNode[1]=scene::find(node,"FC_TargetInvalid");for(int i=0;i<64;i++){char n[32];sprintf_s(n,"FC_Cable%02d",i);cableNode[i]=scene::find(node,n);}scenePin.attach(node);}
  greenBeam=node?scene::find(beamNode,"FC_PointerBeam_Fixed_green"):nullptr;
  redBeam=node?scene::find(beamNode,"FC_PointerBeam_Fixed_red"):nullptr;
 }
}
}
