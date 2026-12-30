#include "../pool-vr/cue.hpp"
#include "../pool-vr/cue_feedback.hpp"
#include "../pool-vr/visible_pose_contract.hpp"
#include "../pool-vr/shot_input.hpp"
#include <cassert>
#include <cstdio>
int main(){
 {using namespace pool_feedback;Feedback f;
  assert(!impact(-1)&&!impact(0)&&!impact(NAN)&&!impact(INFINITY));
  assert(impact(.1f)<impact(1.4f)&&impact(1.4f)<impact(4.f)&&impact(4.f)==impact(8.f));
  f.set(0,lockPulse,501);f.set(1,impact(.5f),503);
  assert(f.take(530,true)==(lockPulse|(impact(.5f)<<16)));
  assert(!f.take(540,true));
  f.set(1,impact(1.5f),560);assert(!f.take(651,true));
  f.set(0,lockPulse,710);assert(!f.take(711,false)&&!f.take(712,true));
  f.set(0,lockPulse,820);f.set(2,lockPulse,820);assert(!f.take(808,true));
  f.set(0,lockPulse,900);f.set(1,impact(.9f),900);
  assert(f.take(902,true,2)==lockPulse);
  assert(!f.take(929,true,2)&&f.take(942,true,0)==(impact(.9f)<<16));
  assert(!f.take(950,true,0));
  f.set(1,impact(1.f),961);assert(!f.take(981,true,2)&&!f.take(1052,true,0));
  f.set(1,impact(1.f),1100);assert(!f.take(1110,false,2)&&!f.take(1120,true));
  f.set(0,lockPulse,1200);assert(!f.take(1210,true,1,2)&&!f.take(1220,true));
  f.set(1,impact(1.f),1300);assert(!f.take(1310,true,2));
  f.set(1,impact(2.f),1320);assert(f.take(1330,true)==(impact(2.f)<<16));
  Feedback tool;constexpr auto latch=(26u<<8)|78u;
  f.set(1,impact(1.f),1400);tool.set(1,latch,1400);
  assert(!drain(f,tool,1409,true,false,2,false));
  assert(drain(f,tool,1429,true,false,0,false)==latch<<16);
  assert(!drain(f,tool,1430,true,true,0,true));
  tool.set(1,latch,1500);assert(!drain(f,tool,1510,true,true,0,false));
  assert(!drain(f,tool,1512,true,false,0,false));
  tool.set(1,latch,1600);assert(!drain(f,tool,1601,false,false,0,false));
  assert(!drain(f,tool,1610,true,false,0,false));
  tool.set(1,latch,1700);assert(!drain(f,tool,1791,true,false,0,false));
 }
 {using namespace pool_visible;Cursor c;Stamp p{1,1,1000,10,20,30,1};
 assert(c.take(p,1000,10000)==Step::First);p.sequence=2;p.qpc=1100;assert(c.take(p,1100,10000)==Step::Advance);assert(c.dt>.0099f&&c.dt<.0101f);
 assert(c.take(p,1150,10000)==Step::Duplicate);assert(c.previous.qpc==1100);
 p.sequence=4;p.qpc=1300;assert(c.take(p,1300,10000)==Step::Advance&&c.skipped==1);
 p.root=11;assert(c.take(p,1300,10000)==Step::First);p.epoch=2;assert(c.take(p,1300,10000)==Step::First);
 assert(c.take(p,2401,10000)==Step::Reset);p.qpc=2500;assert(c.take(p,2500,10000)==Step::First);
 p.sequence++;p.qpc=2499;assert(c.take(p,2500,10000)==Step::Reset);c.reset();assert(!c.previous.sequence);}
 using namespace poolcue;
 {
  constexpr V flat{1,0,0},pitch{.8f,0,-.6f};
  assert(contactPower(flat,{3,0,0},2.66f,1.f)==1.f);
  assert(contactPower(flat,{3,0,1},2.66f,1.f)==1.f);
  assert(std::abs(contactPower(pitch,pitch*3.f,2.66f,1.f)-.8f)<1e-5f);
  const auto left=contactPower(flat,{3,1.82f,0},2.66f,1.f);
  const auto right=contactPower(flat,{2,-1.82f,0},2.66f,1.f);
  const auto expected=(1.f+.1406f/.54f)/(1.f+.1406f/.54f+2.5f*.25f);
  assert(std::abs(left-expected)<1e-5f&&right==left);
  assert(contactPower(flat,{4,-3.64f,0},5.32f,2.f)==left);
  assert(contactPower(flat,{2,-2.75f,0},2.66f,1.f)<right);
  assert(!contactPower({},flat,2.f,1.f)&&!contactPower(flat,flat,0,1.f));
  assert(!contactPower({NAN,0,0},flat,2.f,1.f)&&!contactPower(flat,{0,INFINITY,0},2.f,1.f));
  assert(!contactPower({0,0,-1},flat,2.f,1.f)&&!contactPower(flat,flat,2.f,0));
  PlantPose old{};old.at=508;old.scale=1.f;old.point[1]={-18,19,1};
  old.forward[0]=old.forward[1]=flat;old.up[0]=old.up[1]={0,0,1};
  auto fresh=old;fresh.at+=5999;fresh.point[1].x+=.36f;
  assert(old.equivalent(fresh)&&!fresh.equivalent(old));
  fresh.at+=2;assert(!old.equivalent(fresh));
  fresh=old;fresh.scale=1.2f;assert(!old.equivalent(fresh));
  fresh=old;fresh.ball.z+=.24f;assert(!old.equivalent(fresh));
  for(auto i:{0,1}){
   fresh=old;fresh.point[i].x+=.43f;assert(!old.equivalent(fresh));
   fresh=old;fresh.forward[i].y+=.04f;assert(!old.equivalent(fresh));
   fresh=old;fresh.up[i].x+=.04f;assert(!old.equivalent(fresh));
  }
  assert(!PlantPose{}.equivalent(old));
 }
 // Measured short-rail address. A straight stroke stops on the wood
 // before the endcap reaches the white, unless the line is raised.
 const V whiteNearRail{-105.755f,1.551f,27.566667f};
 const V lowLine{.916884f,.159773f,-.365781f};
 assert(sightLine({-114.842f,.256f,28.996667f},lowLine,whiteNearRail,.51f,2.666667f,.07f)==Sight::Blocked);
 assert(sightLine(whiteNearRail-lowLine*10.f,lowLine,whiteNearRail,.51f,2.666667f,.07f)==Sight::Ready);
 assert(sightLine({-115.f,-5.f,31.f},lowLine,whiteNearRail,.51f,2.666667f,.07f)==Sight::Miss);
 FrontSqueeze front;
 assert(!front.sample(.55f,true) && front.sample(1.f,true));
 assert(!front.sample(.82f,true) && !front.sample(.99f,true)); // jitter while held
 assert(!front.sample(.60f,true) && front.sample(.88f,true)); // unlock and re-arm
 assert(!front.sample(0.f,false) && !front.sample(1.f,false)); // another menu owns the edge
 assert(!front.sample(1.f,true) && !front.sample(0.f,true) && front.sample(.96f,true));
 assert(keepLine(801,200,true,true));
 assert(keepLine(1100,200,true,true)&&!keepLine(1101,200,true,true));
 assert(!expiredPair(1100,200)&&expiredPair(1101,200)&&!expiredPair(200,201)&&!expiredPair(2400,0));
 assert(!keepLine(500,0,true,true)&&!keepLine(100,200,true,true));
 assert(!keepLine(510,210,false,true)&&!keepLine(510,210,true,false));
 EmptySlot handoff;
 assert(!handoff.steady(100,true)&&!handoff.steady(400,true));
 assert(!handoff.steady(600,false)&&!handoff.steady(900,true));
 assert(!handoff.steady(2000,true)); // No frames during the previous second.
 assert(!handoff.steady(2300,true)&&!handoff.steady(2600,true)&&handoff.steady(2900,true));
 handoff.reset();
 assert(!handoff.steady(2950,true));
 assert(bridgeDirectionSign(-3.f,4.f)==-1.f && bridgeDirectionSign(25.f,30.f)==1.f);
 assert(bridgeDirectionSign(-3.f,50.f)==1.f);      // Upright, leaning back.
 assert(bridgeAimWeight(3.23f)==0.f && bridgeAimWeight(21.f)==1.f);
 assert(bridgeAimWeight(14.f)==.5f);
 for(float along:{0.f,8.f,52.f,102.f})
  assert(touchingShaft({-along,1,0},{},{1,0,0},102,4.5f));
 assert(!touchingShaft({11,0,0},{},{1,0,0},102,4.5f));
 assert(!touchingShaft({-115,0,0},{},{1,0,0},102,4.5f));
 assert(!touchingShaft({-52,9,0},{},{1,0,0},102,4.5f));
 assert(onLockedLine({-20,2.66f,0},{1,0,0},1)); // 38 mm wobble
 assert(onLockedLine({20,0,0},{1,0,0},1));
 assert(!onLockedLine({-10,10.5f,0},{1,0,0},1));
 assert(!onLockedLine({20,0,-14},{1,0,0},1));
 assert(!onLockedLine({20,0,7},{1,0,0},.5f));
 assert(!onLockedLine({0,0,0},{1,0,0},0));
 assert(braced({-40,1,0},{-89,0,0},{},{1,0,0},102,1));
 assert(!braced({-90,0,0},{-89,0,0},{},{1,0,0},102,1));
 assert(braced({-40,3,0},{-89,0,0},{},{1,0,0},102,1));
 assert(!braced({-40,16,0},{-89,0,0},{},{1,0,0},102,1));
 assert(aboveCloth(34,20)&&!aboveCloth(34,-62));
 // The locked cue slides without tilting at the cloth or crossing either rail.
 assert(std::abs(slideClearance({0,0,27.7f},{.8f,0,-.6f},10.f)-3.33333f)<.001f);
 assert(std::abs(slideClearance({100,0,27.f},{1,0,0},20.f)-12.4445f)<.001f);
 assert(std::abs(slideClearance({-100,0,27.f},{-1,0,0},20.f)-9.7778f)<.001f);
 assert(std::abs(slideClearance({0,-50,27.f},{0,-1,0},20.f)-6.f)<.001f);
 assert(std::abs(slideClearance({0,50,27.f},{0,1,0},20.f)-5.1112f)<.001f);
 assert(slideClearance({0,0,25.7f},{.8f,0,.6f},12.f)==12.f);
 assert(slideClearance({0,0,29.f},{1,0,0},144.f)==144.f);
 assert(slideClearance({0,0,25.f},{1,0,0},3.f)==0.f);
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
 // Endcap reaches the sphere even when its centre is outside the grip's
 // travel. The guide and release must agree before and during a pull.
 for(float scale:{.75f,.92f,1.f,1.18f}){
  for(float back:{0.f,-6.16f,-8.f}){
   const V axis{1,0,0};
   auto plan=[&](float x,float off){
    return easyTravel({(x-back)*scale,off*scale,0},axis,2.5f*scale,back*scale,scale,scale);
   };
   assert(plan(8,0).reach==Reach::Ready&&std::abs(plan(8,0).end-8*scale)<.0001f);
   assert(plan(10.53f,.1f).reach==Reach::Ready&&plan(10.53f,.1f).end==10*scale);
   assert(plan(12.49f,0).reach==Reach::Ready&&plan(12.51f,0).reach==Reach::Short);
   assert(plan(12.1f,2.f).reach==Reach::Short&&plan(11.4f,2.f).reach==Reach::Ready);
   assert(plan(9,2.51f).reach==Reach::OffLine);
   FollowThrough live;
   const auto shot=plan(10.53f,.1f);
   live.begin(300,back*scale,shot.end,2.6f);
   bool hit=false;
   for(uint64_t t=300;t<510;t+=17){
    const V gap{10.53f*scale-live.offset(t),.1f*scale,0};
    hit=live.touches(gap,axis,2.5f*scale)||hit;
   }
   assert(hit);
  }
 }
 assert(easyTravel({6.f,0,0},{0,0,0},2.5f,0,1,1).reach==Reach::OffLine);
 assert(easyTravel({6.f,0,0},{1,0,0},2.5f,NAN,1,1).reach==Reach::OffLine);
 assert(easyTravel({INFINITY,0,0},{1,0,0},2.5f,0,1,1).reach==Reach::OffLine);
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
 // A native wrist collision correction cannot strike without a physical
 // push. A slow, deliberate stroke must still work at common controller sampling rates.
 auto coupled=[&](float x,float rear){
  V hand{rear,0,0};
  return s.update({x,0,0},axis,ball,.012f,true,.041f,&hand);
 };
 s.reset();coupled(-.13f,0);coupled(-.10f,0);
 assert(coupled(-.03f,0)==0);assert(coupled(-.02f,.02f)==0);
 s.reset();coupled(-.13f,0);coupled(-.10f,.03f);
 assert(coupled(-.03f,.1f)>0);
 s.reset();
 float gentle=0;int taps=0;
 for(int i=0;i<90;i++){
  const float x=-.12f+i*.0012f;
  const float measured=coupled(x,x-1.1f);
  if(measured){gentle=measured;++taps;}
 }
 assert(taps==1&&std::abs(gentle-.1f)<.001f);
  // Same accelerating swing, with a different amount of travel *after*
  // first contact. At impact the 45 ms window comprises 40 ms at 1 m/s
  // and 5 ms at 2 m/s. A late render must not add more high-speed travel.
  auto beforeImpact=[&](float last){
   Stroke shot;
   auto drive=[&](float x,float dt){
    V hand{x-1.1f,0,0};
    return shot.update({x,0,0},axis,ball,dt,true,.041f,&hand);
   };
   for(int i=0;i<=6;++i)assert(drive(-.111f+.01f*i,.01f)==0);
   const float measured=drive(-.051f+2.f*last,last);
   assert(drive(.04f,.016f)==0);
   return measured;
  };
  for(float late:{.0055f,.01f,.017f,.031f,.059f})
   assert(std::abs(beforeImpact(late)-.050f/.045f)<.0001f);
 // A fast correction followed by a long pause cannot power a small nudge.
 s.reset();at(-.18f);at(-.12f);at(-.045f);at(-.045f);
 assert(at(-.040f)==0);assert(at(-.016f)==0);
 // Tracking loss and reacquisition cannot turn a changed pose into a stroke.
 assert(at(-.12f,.016f,false)==0);assert(at(.01f)==0);
 s.reset();at(-.12f);at(-.1f);assert(at(.3f)==0);assert(at(.32f)==0);
 s.reset();at(-.12f);at(-.1f);assert(at(-.02f,.5f)==0);
 s.reset();at(-.12f);at(-.1f);assert(s.update({-.02f,.2f,0},axis,ball,.016f,true)==0);
 s.reset();at(-.12f);at(-.10f);
 for(float x=-.099f;x<.01f;x+=.001f)assert(at(x,.02f)==0);
 // The native endcap must not fire 0.65 mm early. A short final frame
 // in an otherwise consistent forward motion must not throttle the pace.
 auto equipped=[&](float gapMm,float ms){
  constexpr float r=.51f/70.f;
  return s.update({-gapMm*.001f-r,0,0},axis,ball,ms*.001f,true,r+2.66666675f/70.f);
 };
 s.reset();
 for(auto v:{equipped(154.86f,6.30f),equipped(133.30f,16.46f),equipped(111.60f,14.75f),
             equipped(107.06f,6.08f),equipped(91.93f,6.92f),equipped(65.45f,16.43f),
             equipped(43.28f,14.74f),equipped(38.75f,5.93f)})assert(v==0);
 const float fair=equipped(33.25f,6.4f);
 assert(fair>1.28f && fair<1.65f);
 assert(equipped(15.f,11.f)==0);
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
