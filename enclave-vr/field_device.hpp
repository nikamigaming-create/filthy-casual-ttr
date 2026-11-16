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
inline void *probeNode{},*beamNode{},*ringNode[2]{},*cableNode[64]{};
inline scene::Vec aimDirection{},hit{},hitNormal{0,0,1};inline bool hitValid=false;inline bool armed[6]{};inline scene::Transform mount{};inline bool valid=false;
inline constexpr float cm=.6999125f;
inline void hide(void* n,bool off,int depth=0){if(!n||depth>40)return;
 auto& flags=scene::field<unsigned>(n,0x30);if(off)flags|=1;else flags&=~1u;
 auto vt=scene::field<void**>(n,0);if(!reinterpret_cast<void*(__thiscall*)(void*)>(vt[3])(n))return;
 auto count=scene::field<unsigned short>(n,0xA6);auto children=scene::field<void**>(n,0xA0);if(children&&count<4096)for(unsigned i=0;i<count;i++)hide(children[i],off,depth+1);
}
inline void reset(){if(node)hide(node,true);scenePin.restore();field_screen::reset();player=nullptr;rig=node=nullptr;retry=0;valid=false;enabled=false;hovered=-1;triggerDown=false;mode=0;event=-1;memset(armed,0,sizeof armed);}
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
 if(!scene::setWorld(node,mount)){hide(node,true);return;}hide(node,false);valid=true;bool liveScreen=field_screen::upload(node);
 // The probe emitter, visible beam and command hit share the same endpoint.
 auto probe=probeNode;auto wrist=scene::find(root,"Bip01 R Hand");scene::Vec emitter{},socket{};
 if(probe&&wrist){
  auto pose=right;pose.p=pose.p-scene::rotate(pose,{0,0,-.8f*cm})*pose.scale;auto y=scene::Vec{pose.r[0][1],pose.r[1][1],pose.r[2][1]};
  aimDirection=y;
  scene::setWorld(probe,pose);emitter=pose.p+scene::rotate(pose,{0,9.3f*cm,5.7f*cm})*pose.scale;socket=pose.p+scene::rotate(pose,{0,0,-7*cm})*pose.scale;
  debugEmitter=emitter;
  const scene::Vec screenPoints[]={{-6.25f*1.3f,8.05f,1.8f},{6.25f*1.3f,8.05f,1.8f},{-6.25f*1.3f,-1.45f,1.8f}};
  for(int i=0;i<3;i++)debugScreen[i]=mount.p+scene::rotate(mount,screenPoints[i]*cm)*mount.scale;
  field_screen::noPointer();auto end=hitValid?hit:emitter+y*(5*69.99125f*mount.scale);hovered=-1;
  auto localOrigin=scene::inverseRotate(mount,emitter-mount.p)*(1/(mount.scale*cm));auto localDir=scene::inverseRotate(mount,y);
  if(localDir.z<-.1f){float t=(1.8f-localOrigin.z)/localDir.z;auto p=localOrigin+localDir*t;if(t>0){
   if(p.x>=-6.25f*1.3f&&p.x<=6.25f*1.3f&&p.y>=-1.45f&&p.y<=8.05f){hovered=field_screen::point(p.x,p.y,mode);end=mount.p+scene::rotate(mount,p*cm)*mount.scale;}
   for(int i=0;i<6;i++){float bx=i<3?-4.f+4*i:-4.3f+4.3f*(i-3),by=i<3?-4.f:-7.2f;float dx=p.x/1.3f-bx,dy=p.y-by;if(dx*dx+dy*dy<1.4f*1.4f){hovered=i;end=mount.p+scene::rotate(mount,p*cm)*mount.scale;break;}}
  }}
  segment(beamNode,emitter,end);
  auto ring=ringNode[hitValid||hovered>=0?0:1];hide(ringNode[hitValid||hovered>=0?1:0],true);
  if(ring){auto normal=hovered>=0?scene::Vec{mount.r[0][2],mount.r[1][2],mount.r[2][2]}:hitValid?hitNormal:y*(-1.f);scene::setWorld(ring,frame(end+normal*.12f,normal,mount.scale*(hovered>=0?.055f:1.f)));}
  auto start=mount.p+scene::rotate(mount,{7*cm*1.3f,-9*cm,-5.3f*cm})*mount.scale;auto delta=socket-start;float length=scene::distance(delta,{});auto d=unit(delta),a=unit(scene::cross(d,{0,0,1})),b=scene::cross(d,a);
  float radius=.5f*cm*mount.scale,sag=std::min(length*.13f,7.f*cm*mount.scale);scene::Vec last=start;
  for(int i=0;i<64;i++){float t=float(i+1)/64,phase=t*8*6.2831853f,envelope=std::sin(t*3.14159265f);auto next=start+delta*t+scene::Vec{0,0,-4*sag*t*(1-t)}+(a*std::cos(phase)+b*std::sin(phase))*(radius*envelope);char name[32];sprintf_s(name,"FC_Cable%02d",i);segment(cableNode[i],last,next);last=next;}
 }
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
 player=actor;mode=selected;enabled=gameplay&&selected&&actor&&!vehicle_adapter::occupied(0,weapon)&&!vehicle_adapter::occupied(1,weapon);
 if(!actor)return;auto root=scene::root(actor);if(root!=rig){if(node)hide(node,true);scenePin.restore();node=nullptr;rig=root;retry=0;}
 if(!enabled||!root){if(node)hide(node,true);return;}
 auto now=GetTickCount64();if(!node&&now>=retry){
  retry=now+1500;Element v;api->call(insert,nullptr,nullptr,&v,0);api->call(attach,nullptr,nullptr,&v,0);node=scene::find(root,"FCFieldMount");
  if(node){probeNode=scene::find(node,"FC_Probe");beamNode=scene::find(node,"FC_PointerBeam");ringNode[0]=scene::find(node,"FC_TargetValid");ringNode[1]=scene::find(node,"FC_TargetInvalid");for(int i=0;i<64;i++){char n[32];sprintf_s(n,"FC_Cable%02d",i);cableNode[i]=scene::find(node,n);}scenePin.attach(node);}
 }
}
}
