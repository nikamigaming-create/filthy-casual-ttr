#include "../bottle_impact.hpp"
#include <cassert>
#include <cstdio>
#include <limits>
using namespace bottle_impact;
static void delayedContact(){
 // Native drop, frame-by-frame. The first constraint arrived 35.841 ms
 // after a velocity reversal, two frames after the solver responded.
 const Sample fall{true,false,false,7,1.000000,{0,0,-7.404f},{}};
 const Sample bounce{true,false,false,7,1.010022,{1.469f,3.976f,-.018f},{}};
 const Sample travel{true,false,false,7,1.028698,{1.467f,3.969f,-.175f},{}};
 const Sample hit{true,false,true,7,1.045863,{1.464f,3.963f,-.331f},{}};
 Vec change{};
 History h;
 assert(!h.update(fall,change).smash);
 assert(!h.update(bounce,change).smash);
 assert(!h.update(travel,change).smash);
 assert(!judge(travel,hit).smash);
 auto result=h.update(hit,change);
 assert(result.smash&&std::abs(result.contactDelay-.035841)<1e-7);
 assert(std::abs(change.z-7.073f)<1e-5f&&std::abs(length(change)-result.velocityChange)<1e-5f);
 Sample settle=hit;settle.seconds+=.016;
 assert(!h.update(settle,change).smash);
 h={};h.update(fall,change);
 result=h.update(hit,change);
 assert(result.smash&&result.contactDelay==0);
 auto replay=[&](Sample first,Sample second,Sample third,Sample last){
  History trial;
  assert(!trial.update(first,change).smash);
  assert(!trial.update(second,change).smash);
  assert(!trial.update(third,change).smash);
  return trial.update(last,change).smash;
 };
 auto interrupted=travel;
 interrupted.held=true;assert(!replay(fall,bounce,interrupted,hit));
 interrupted=travel;interrupted.valid=false;assert(!replay(fall,bounce,interrupted,hit));
 interrupted=travel;interrupted.body++;assert(!replay(fall,bounce,interrupted,hit));
 interrupted=travel;interrupted.seconds=bounce.seconds;assert(!replay(fall,bounce,interrupted,hit));
 interrupted=travel;interrupted.seconds=std::numeric_limits<double>::quiet_NaN();
 assert(!replay(fall,bounce,interrupted,hit));
 interrupted=travel;interrupted.velocity.x+=.8f;assert(!replay(fall,bounce,interrupted,hit));
 auto end=hit;
 end.seconds=bounce.seconds+.0501;assert(!replay(fall,bounce,travel,end));
 end=hit;end.held=true;assert(!replay(fall,bounce,travel,end));
 end=hit;end.surfaceVelocity=fall.velocity;assert(!replay(fall,bounce,travel,end));
 end=hit;end.contact=false;assert(!replay(fall,bounce,travel,end));
 auto start=fall;
 start.seconds-=.06;assert(!replay(start,bounce,travel,hit)); // total over 100 ms
 start=fall;start.contact=true;assert(!replay(start,bounce,travel,hit));
 start=fall;start.velocity={0,0,-.5f};assert(!replay(start,bounce,travel,hit));
}
int main(){
 delayedContact();
 Sample a{true,false,false,1,1,{0,0,-4},{}},b{true,false,true,1,1.016,{0,0,.2f},{}};
 assert(judge(a,b).smash);
 b.seconds=1.00085;assert(judge(a,b).smash); // distinct samples within a coarse timer tick
 b.seconds=1.0;assert(!judge(a,b).smash);
 b.seconds=1.016;
 b.contact=false;assert(!judge(a,b).smash); // fast flight/gesture is not an impact
 b.contact=true;a.velocity={0,0,-.5f};b.velocity={};assert(!judge(a,b).smash);
 a.velocity={8,0,-.2f};b.velocity={7.9f,0,.1f};assert(!judge(a,b).smash); // glancing slide
 a.velocity={20,0,0};b.velocity={18,0,0};b.surfaceVelocity={20,0,0};assert(!judge(a,b).smash); // riding a moving surface
 a.velocity={0,0,-4};b.velocity={};b.surfaceVelocity={};a.held=true;assert(!judge(a,b).smash);
 a.held=false;b.held=true;assert(!judge(a,b).smash);b.held=false;b.body=2;assert(!judge(a,b).smash);
 b.body=1;b.seconds=2;assert(!judge(a,b).smash);b.seconds=1;assert(!judge(a,b).smash);
 puts("PASS: immediate and delayed hard contact break once. Flight, soft drops, glancing slides, co-moving surfaces, catches, changed bodies and stale samples survive.");
}
