#pragma once
#include "jean_motion.hpp"
#include "jean_motor.hpp"

namespace stock_vertibird_cabin {
struct Rig {
 void* root{};
 void* carrier{};
 void* seat{};
 void* originalSeatParent{};
 scene::Transform originalSeat{};
 void* body[2]{};
 unsigned bodyFlags[2]{};

 bool mount(void* tree){
  auto frame=scene::find(tree,"FCCockpitCarrier");
  auto cabin=scene::find(frame,"FCStockCabin");
  auto anchor=scene::find(frame,"FCStockPilotAnchor");
  auto eye=scene::find(frame,"FCPilotEye");
  auto nativeSeat=scene::find(tree,"PlayerPos");
  auto hull=scene::find(tree,"BodyMain");
  auto tail=scene::find(tree,"BodyTail");
  if(!cabin||!anchor||!eye||!nativeSeat||!hull||!tail)return false;
  if(!scene::find(cabin,"VertibirdHull01:0")||!scene::find(cabin,"VertibirdHull01:1")||
     !scene::find(cabin,"VertibirdConsole01:0"))return false;
  if(!scene::find(frame,"FCFlightGripR")||!scene::find(frame,"FCFlightGripL"))return false;
  auto skin=scene::field<void*>(hull,0xBC);if(!skin)return false;
  auto skinData=scene::field<void*>(skin,8);
  auto bones=scene::field<void**>(skin,0x14);
  auto bind=skinData?scene::field<scene::Transform*>(skinData,0x40):nullptr;
  if(!bind||!bones||scene::field<unsigned>(skinData,0x44)!=1||
     !bones[0]||scene::parent(frame)!=bones[0]||!std::isfinite(bind->scale)||std::abs(bind->scale-1.f)>.01f)return false;

  root=tree;scene::retain(root);carrier=frame;
  seat=nativeSeat;originalSeatParent=scene::parent(seat);originalSeat=scene::local(seat);
  body[0]=hull;body[1]=tail;
  for(int i=0;i<2;++i)bodyFlags[i]=scene::field<unsigned>(body[i],0x30)&1u;
  scene::local(frame)=*bind;
  scene::local(cabin)={{{-1,0,0},{0,-1,0},{0,0,1}},{0,90,582},.75f};
  scene::local(anchor).p={26,268,489};
  scene::local(eye).p={26,153,543};
  scene::moveParent(seat,anchor);
  scene::local(seat)={{{1,0,0},{0,1,0},{0,0,1}},{0,-128,0},1};
  if(auto windowCaps=scene::find(cabin,"VertibirdHull01:2"))scene::field<unsigned>(windowCaps,0x30)|=1u;
  for(auto node:body)scene::field<unsigned>(node,0x30)|=1u;
  scene::update(frame);
  return true;
 }

 // Optional model loaded by the game from its normal mesh search path.
 // Leave the underlying pilot, seat, collision and control scripts intact.
 void* propeller{};
 float phase{};
 jean::Motion motion{};
 struct Visibility {void* mesh; unsigned hidden;};
 Visibility changed[24]{};
 unsigned count{};
 void hide(void* mesh){
  if(!mesh||count>=24)return;
  auto& flags=scene::field<unsigned>(mesh,0x30);
  scene::retain(mesh);
  changed[count++]={mesh,flags&1u};
  flags|=1u;
 }
 struct Joint {
  void* node{};
  scene::Transform rest{};
  void move(float a,int axis=0){
   auto& t=scene::local(node);
   int i=(axis+1)%3,j=(axis+2)%3;
   float c=std::cos(a),s=std::sin(a);
   for(int k=0;k<3;k++){
    t.r[k][i]=rest.r[k][i]*c+rest.r[k][j]*s;
    t.r[k][j]=rest.r[k][j]*c-rest.r[k][i]*s;
   }
   scene::update(node);
  }
 } controls[7]{},needles[6]{};
 float flaps{};
 void fitJean(){
  auto frame=scene::find(carrier,"FCJeanShell");
  auto hub=scene::find(carrier,"FCJeanProp");
  if(!frame||!hub||!scene::find(frame,"NVSmallPropPlane01:0"))return;
  unsigned i=0;
  for(auto name:{"FCJeanFlapL","FCJeanFlapR","FCJeanAileronL","FCJeanAileronR",
                 "FCJeanElevatorL","FCJeanElevatorR","FCJeanRudder"}){
   auto node=scene::find(carrier,name);
   if(!node){hide(frame);hide(scene::find(carrier,"FCJeanKit"));return;}
   controls[i++]={node,scene::local(node)};
  }
  scene::local(frame)={{{-1,0,0},{0,-1,0},{0,0,1}},{0,50,397},1};
  for(int j=0;j<6;j++){
   char name[]="FCNeedle0";name[8]+=char(j);
   if(auto gauge=scene::find(carrier,name))needles[j]={gauge,scene::local(gauge)};
  }
  propeller=hub;
  hide(scene::find(carrier,"FCTransportChair"));
  hide(scene::find(carrier,"FCStockCabin"));
  for(auto name:{"Mech001","Props","PropHub","TailWings","ArmsLower","Wheels",
                 "GuardFrontRight","WingMech","Wheels001","Wings","ArmFrontHidden",
                 "GuardLeftRear001","ArmsUpper","GuardLeftRear","Mech","GuardsSub"})
   hide(scene::find(root,name));
  scene::update(carrier);
 }
 void turnProp(float dt,float power){
  if(!propeller)return;
  if(needles[0].node)needles[0].move(4.4f*flaps/.49f-2.2f,1);
  if(needles[1].node)needles[1].move(4.4f*power-2.2f,1);
  float signals[]={motion.turn*3.5f,motion.bank*1.5f,motion.climb*1.8f,motion.speed*4.4f-2.2f};
  for(int j=0;j<4;j++)if(needles[j+2].node)needles[j+2].move(signals[j],1);
  float flapTarget=std::clamp((.53f-power)*2.4f,0.f,.49f);
  flaps+=std::clamp(flapTarget-flaps,-dt*.42f,dt*.42f);
  controls[0].move(flaps);controls[1].move(flaps);
  controls[2].move(.39f*motion.bank);controls[3].move(-.39f*motion.bank);
  controls[4].move(-.38f*motion.climb);controls[5].move(-.38f*motion.climb);
  controls[6].move(-.8f*motion.turn,2);
  float rpm=850.f+1550.f*std::abs(power);
  jean::motor.drive(rpm);
  phase=std::fmod(phase+dt*rpm*(6.2831853f/60.f),6.2831853f);
  float c=std::cos(phase),s=std::sin(phase);
  auto& t=scene::local(propeller);
  t.r[0][0]=t.r[2][2]=c;t.r[0][2]=s;t.r[2][0]=-s;
  scene::update(propeller);
 }
 void restore(){
  if(propeller)jean::motor.stop();
  for(unsigned i=0;i<count;++i){
   auto& flags=scene::field<unsigned>(changed[i].mesh,0x30);
   flags=(flags&~1u)|changed[i].hidden;
   scene::release(changed[i].mesh);
  }
  if(root){
   if(seat&&scene::parent(seat)==scene::find(carrier,"FCStockPilotAnchor")){
    scene::moveParent(seat,originalSeatParent);scene::local(seat)=originalSeat;scene::update(seat);
   }
   for(int i=0;i<2;++i)scene::field<unsigned>(body[i],0x30)=(scene::field<unsigned>(body[i],0x30)&~1u)|bodyFlags[i];
   if(scene::parent(carrier))scene::moveParent(carrier,nullptr);
   scene::release(root);
  }
  *this={};
 }
};
}
