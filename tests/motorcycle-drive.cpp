#include "../vehicle-vr/motorcycle_drive.hpp"
#include "../vehicle-vr/arcade_drive.hpp"
#include <cassert>
#include <cstdio>
#include <limits>
using namespace bike_drive;
int main(){
 struct Test{
  Gearbox g{};Sample s{};Output o{};
  Test(){s.onLeft=s.onRight=s.live=true;s.at=10;}
  Output run(int steps=1){while(steps--){s.at+=20;o=g.tick(s);}return o;}
  void change(){s.button=false;run();s.button=true;run(45);s.button=false;run();}
 } t;
 assert(t.run().ready&&t.g.mode==Mode::Automatic);
 t.s.twist=3;assert(!t.run().effort);
 t.s.twist=17.5f;assert(std::abs(t.run().throttle-.5f)<.0001f);
 t.s.twist=36;assert(t.run().effort==1);
 t.s.speed=4;assert(t.run().gear==2);
 t.s.speed=6.4f;assert(t.run().gear==3);
 t.s.speed=9;assert(t.run().gear==4);
 t.s.right=1;assert(t.run().effort==-1);
 t.s.speed=0;assert(t.run(8).effort==0&&t.o.gear==1);
 t.s.twist=t.s.right=0;t.s.selector=-.85f;assert(t.run().gear==-1);
 t.s.twist=31;assert(t.run().effort==-1);
 t.s.selector=0;t.s.speed=-1;assert(t.run().effort==1&&t.o.brake==1);
 t.s.speed=0;assert(!t.run(50).effort);
 t.s.twist=0;t.change();assert(t.g.mode==Mode::Manual);
 t.s.selector=1;assert(t.run().signal==Signal::NeedClutch);
 t.s.left=1;t.s.twist=31;assert(t.run(100).gear==1&&!t.o.effort);
 t.s.selector=0;t.run();t.s.selector=1;assert(t.run(100).gear==2);
 t.s.left=0;assert(t.run().throttle==1);
 t.s.left=1;t.s.speed=5;t.s.selector=0;t.run();t.s.selector=-1;
 assert(t.run().signal==Signal::TooFast&&t.g.gear==2);
 t.s.speed=2;assert(t.run().gear==2);
 t.s.selector=0;t.run();t.s.selector=-1;assert(t.run().gear==1);
 t.s.selector=0;t.run();t.s.selector=-1;assert(t.run().signal==Signal::WaitForStop);
 t.s.speed=0;t.s.selector=0;t.run();t.s.selector=-1;assert(t.run().gear==0);
 t.s.left=0;assert(!t.run().throttle);
 t.s.selector=t.s.twist=0;t.change();assert(t.g.mode==Mode::Trigger);
 t.s.right=.99f;assert(t.run().effort==1);
 t.s.live=false;assert(!t.run().effort);
 t.s.live=true;assert(!t.run(80).effort);
 t.s.right=0;t.run();t.s.right=.99f;assert(t.run().effort==1);
 t.s.at+=1000;assert(!t.run().effort);t.s.right=0;t.run();
 t.s.speed=1;t.change();assert(t.g.mode==Mode::Trigger);
 t.s.speed=0;t.change();assert(t.g.mode==Mode::Automatic);
 t.s.twist=26;t.s.onRight=false;assert(!t.run().effort);
 t.s.onRight=true;assert(!t.run(10).effort);
 t.s.twist=0;t.run();t.s.twist=std::numeric_limits<float>::quiet_NaN();
 assert(!t.run().effort);
 // Prove the action bridge gate with fresh pose and squeeze updates but
 // a missing, inactive or held trigger. Stick and click have their own ages.
 for(int missing:{0,1,4,5}){
  Inputs signals;
  for(int id:{0,1,4,5})signals.update(20,id,true,0,0);
  assert(signals.live(20,true));
  for(int id:{0,1,4,5})if(id!=missing)signals.update(225,id,true,0,0);
  assert(!signals.live(225,true));
  signals.update(230,missing,true,1,1);assert(!signals.live(230,true));
  signals.update(232,missing,true,0,0);assert(signals.live(232,true));
  signals.update(234,missing,true,1,1);assert(signals.live(234,true));
  signals.update(236,missing,false,0,0);assert(!signals.live(236,true));
  signals.update(238,missing,true,1,1);assert(!signals.live(238,true));
  signals.update(240,missing,true,0,0);assert(signals.live(240,true));
  signals.update(242,missing,true,std::numeric_limits<float>::quiet_NaN(),0);
  assert(!signals.live(242,true));
 }
 // An open grip is not tracking loss. Brakes work without rearming.
 for(int mode=0;mode<3;mode++){
  Test release;release.g.mode=Mode(mode);assert(release.run().ready);
  release.s.speed=2;release.s.onRight=false;
  if(mode==2)release.s.left=.5f;else release.s.right=.5f;
  const auto brake=release.run();
  assert(!brake.ready&&brake.brake>0&&brake.throttle==0);
  assert(std::abs(brake.effort+.12f+.88f*brake.brake)<.00001f);
  release.s.speed=-2;assert(release.run().effort>0);
  release.s.speed=0;assert(release.run().effort==0);
  release.s.left=0;release.s.right=mode==2?1.f:0.f;release.s.twist=18;
  assert(!release.run(5).effort);
  release.s.onRight=true;assert(!release.run(10).effort);
  release.s.twist=release.s.right=0;assert(release.run().ready);
  release.s.speed=1;release.s.live=false;release.s.left=release.s.right=1;
  assert(!release.run().effort);
 }
 for(int mode:{0,2}){
  Test back;back.g.mode=Mode(mode);back.run();
  back.s.selector=-.85f;assert(back.run().gear==-1);
  back.s.speed=-1;back.s.selector=0;back.s.onRight=false;
  assert(back.run().effort==1&&back.o.brake==1&&!back.o.ready);
  back.s.speed=0;assert(!back.run().effort&&back.o.gear==1&&!back.o.ready);
 }
 assert(barAngle(0,0,56,true,true)==0&&barAngle(8,-8,56,true,true)>.8f);
 assert(barAngle(-8,0,56,true,false)<-.8f&&barAngle(0,8,56,false,true)<-.8f);
 assert(!barAngle(4,4,56,true,true)&&!barAngle(4,6,56,false,false));
 for(int hz:{30,60,90,120,144}){
  const float dt=1.f/hz;
  Suspension frame;
  for(int i=0;i<hz;i++)frame.step(5,30,1,dt,true);
  assert(frame.bank.x>.087f&&frame.bank.x<.091f&&frame.pitch.x==0);
  const float bank=frame.bank.x;
  frame.step(0,0,0,dt,false);
  assert(frame.bank.x==bank);
  for(int i=0;i<hz;i++)frame.step(5-i*dt*5,-24,1,dt,true);
  assert(frame.pitch.x<-.009f&&frame.bank.x<0);
  for(int i=0;i<hz;i++)frame.step(0,0,1,dt,true);
  assert(std::abs(frame.pitch.x)<.0001f&&std::abs(frame.bank.x)<.0001f);
  for(int i=0;i<hz;i++)frame.step(12,85,1,dt,true);
  assert(frame.bank.x>.097f&&frame.bank.x<=.0981f);
  frame.step(1,std::numeric_limits<float>::quiet_NaN(),1,dt,true);
  assert(frame.first&&!frame.bank.x&&!frame.pitch.x);
  arcade_drive::Config config;
  config.topSpeed=12;config.acceleration=6;config.braking=20;
  arcade_drive::State car;
  Test trial;trial.run();
  for(int i=0;i<8*hz;i++){
   trial.s.at+=1000/hz;
   trial.s.twist=31;trial.s.right=i<4*hz?0.f:1.f;trial.s.speed=car.speed;
   const auto r=trial.g.tick(trial.s);
   auto band=config;band.topSpeed=r.limit;band.acceleration*=r.torque;
   arcade_drive::step(car,band,r.effort,0,1,1.f/hz,true);
   assert(car.speed>=0&&car.speed<=12.001f);
   if(i==4*hz-1)assert(car.speed>11.5f&&r.gear==4);
  }
  assert(car.speed==0);
 }
 puts("PASS motorcycle steering, neutral latch, braking, mode, clutch, gears, reverse, invalid data, lean, fork load and 30-144 Hz");
}
