#include "../pool-vr/cue.hpp"
#include "../pool-vr/visible_pose_contract.hpp"
#include <cassert>
#include <cstdio>
int main(){
 {using namespace pool_visible;Cursor c;Stamp p{1,1,1000,10,20,30,1};
 assert(c.take(p,1000,10000)==Step::First);p.sequence=2;p.qpc=1100;assert(c.take(p,1100,10000)==Step::Advance);assert(c.dt>.0099f&&c.dt<.0101f);
 assert(c.take(p,1150,10000)==Step::Duplicate);assert(c.previous.qpc==1100);
 p.sequence=4;p.qpc=1300;assert(c.take(p,1300,10000)==Step::Advance&&c.skipped==1);
 p.root=11;assert(c.take(p,1300,10000)==Step::First);p.epoch=2;assert(c.take(p,1300,10000)==Step::First);
 assert(c.take(p,2401,10000)==Step::Reset);p.qpc=2500;assert(c.take(p,2500,10000)==Step::First);
 p.sequence++;p.qpc=2499;assert(c.take(p,2500,10000)==Step::Reset);c.reset();assert(!c.previous.sequence);}
 using namespace poolcue;
 assert(stanceDistance(500,250,1,0)>150);
 assert(stanceDistance(500,250,0,1)<110);
 assert(stanceDistance(100,250,1,0)<75);
 assert(stanceDistance(100,250,-1,0)>230);const V axis{1,0,0},ball{};Stroke s;
 auto at=[&](float x,float dt=.016f,bool usable=true){return s.update({x,0,0},axis,ball,dt,usable);};
 assert(at(-.12f)==0);assert(at(-.10f)==0);assert(at(-.07f)==0);
 assert(at(-.03f)>0);assert(at(.01f)==0);assert(at(.02f)==0);
 s.reset();assert(at(-.02f)==0);assert(at(-.06f)==0);assert(at(-.12f)==0);
 // Tracking loss and reacquisition cannot turn a changed pose into a stroke.
 assert(at(-.12f,.016f,false)==0);assert(at(.01f)==0);
 s.reset();at(-.12f);at(-.1f);assert(at(.3f)==0);assert(at(.32f)==0);
 s.reset();at(-.12f);at(-.1f);assert(at(-.02f,.5f)==0);
 s.reset();at(-.12f);at(-.1f);assert(s.update({-.02f,.2f,0},axis,ball,.016f,true)==0);
 s.reset();at(-.12f);at(-.10f);
 for(float x=-.099f;x<.01f;x+=.001f)assert(at(x,.02f)==0);
 // Sample the forward capsule endcap center with the combined ball/cue
 // radius and only 1mm of contact tolerance.
 const float physicalRadius=(2.66666675f+1.235516603f)/70.f;
 const float contactRadius=physicalRadius+.001f;
 auto physical=[&](float x,float y=0.f){return s.update({x,y,0},axis,ball,.016f,true,contactRadius);};
 s.reset();physical(-.12f);physical(-.10f);physical(-.08f);
 assert(physical(-physicalRadius)>0);
 // Remaining at contact, including tiny forward advances, must not fire twice.
 assert(physical(-physicalRadius+.0001f)==0);
 assert(physical(-physicalRadius+.002f)==0);
 assert(physical(-physicalRadius+.004f)==0);
 // Withdrawal may rearm, but cannot itself trigger a shot.
 assert(physical(-.08f)==0);assert(physical(-.10f)==0);
 assert(physical(-physicalRadius)>0);
 s.reset();physical(-.12f);physical(-.10f);physical(-.08f);
 assert(physical(-(contactRadius+.002f))==0); // wider axial gap
 s.reset();physical(-.12f,contactRadius+.002f);physical(-.10f,contactRadius+.002f);
 assert(physical(.02f,contactRadius+.002f)==0); // swept lateral near miss
 // Stale tracking and a long jump still cannot hit with the enlarged envelope.
 s.reset();physical(-.12f);physical(-.10f);
 assert(s.update({-physicalRadius,0,0},axis,ball,.5f,true,contactRadius)==0);
 s.reset();physical(-.5f);physical(-.4f);assert(physical(-physicalRadius)==0);
 // The importer insets the forward capsule center behind the visual tip.
 // Consequently an aligned visual tip touches at the BALL radius, with no
 // extra cue-radius reach. Exercise that actual caller-space transformation.
 const float ballRadius=2.66666675f/70.f,cueRadius=1.235516603f/70.f;
 auto visualTip=[&](float x,float y=0.f){
  V endcap=V{x,y,0}-axis*cueRadius;
  return s.update(endcap,axis,ball,.016f,true,contactRadius);
 };
 s.reset();visualTip(-.12f);visualTip(-.10f);visualTip(-.08f);
 assert(visualTip(-(ballRadius+.003f))==0); // no early hit from double radius
 assert(visualTip(-ballRadius)>0);assert(visualTip(-ballRadius+.0001f)==0);
 s.reset();visualTip(-.12f,contactRadius+.002f);visualTip(-.10f,contactRadius+.002f);
 assert(visualTip(.02f,contactRadius+.002f)==0);
 puts("PASS cue: forward contact, physical collision envelope, one-shot, backswing, tracking loss, jump, stale frame, miss, slow contact");
}
