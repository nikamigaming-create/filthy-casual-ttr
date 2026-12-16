#include "../pool-vr/cue.hpp"
#include "../pool-vr/visible_pose_contract.hpp"
#include "../pool-vr/shot_input.hpp"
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
 assert(bridgeDirectionSign(-3.f)==-1.f && bridgeDirectionSign(25.f)==1.f);
 assert(bridgeAimWeight(3.23f)==0.f && bridgeAimWeight(21.f)==1.f);
 assert(bridgeAimWeight(14.f)==.5f);
 for(float along:{0.f,8.f,52.f,102.f})
  assert(touchingShaft({-along,1,0},{},{1,0,0},102,4.5f));
 assert(!touchingShaft({11,0,0},{},{1,0,0},102,4.5f));
 assert(!touchingShaft({-115,0,0},{},{1,0,0},102,4.5f));
 assert(!touchingShaft({-52,9,0},{},{1,0,0},102,4.5f));
 assert(braced({-40,1,0},{-89,0,0},{},{1,0,0},102,1));
 assert(!braced({-90,0,0},{-89,0,0},{},{1,0,0},102,1));
 assert(braced({-40,3,0},{-89,0,0},{},{1,0,0},102,1));
 assert(!braced({-40,16,0},{-89,0,0},{},{1,0,0},102,1));
 assert(aboveCloth(34,20)&&!aboveCloth(34,-62));
 assert(clothDepth(27.566667f,0,1)==0&&clothDepth(24.f,0,1)>1.4f);
 assert(blockedAdvance(1,-.25f,12)==4 && blockedAdvance(20,-.03f,12)==12);
 assert(blockedAdvance(3,-.2f,-8)==0&&blockedAdvance(2,0,10)==0);
 auto pull=[](unsigned interval,float peak){
  SqueezeShot shot; uint64_t t=1000;
  shot.sample(0,t,true);
  for(int i=1;i<=8;++i){t+=interval;assert(shot.sample(peak*i/8,t,true)==0);}
  const float pace=shot.sample(0,t+12,true);
  assert(shot.sample(0,t+22,true)==0); return pace;
 };
 assert(pull(100,.55f)>0 && pull(100,.55f)<pull(100,1.f));
 assert(pull(100,1.f)<pull(10,1.f));
 assert(pull(10,.18f)==0);
 FollowThrough swing;swing.begin(1000,-8,10,1.f);
 assert(swing.offset(1000)==-8&&swing.offset(1080)>-8);
 assert(swing.offset(1320)>9&&swing.offset(1700)==0&&swing.done(1700));
 swing.hit=true;assert(swing.offset(1700)==10&&!swing.done(1700));
 swing.begin(1800,-8,5,1.f,false);
 assert(!swing.canStrike && swing.offset(1930)>-8);
 assert(bridgeAlong(70,70)==1&&bridgeAlong(0,0)==0&&bridgeAlong(6,-6)>0);
 SqueezeShot cancelled;
 cancelled.sample(0,100,true);cancelled.sample(.7f,120,true);
 assert(cancelled.sample(0,130,false)==0 && cancelled.sample(0,140,true)==0);
 cancelled.sample(.8f,160,true);assert(cancelled.sample(0,500,true)==0);
 puts("PASS analog cue pace, depth, speed, single release and tracking interruption");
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
