#include "../sprint_controls.hpp"
#include <cassert>
#include <cstdio>
#include <limits>
using namespace sprint_controls;
int main(){
 Config c;State s;assert(c.enabled&&c.multiplier==2.f);
 auto neutral=[&](){for(int i=0;i<7;i++)s.update(c,true,0,0,100,.02f);};
 assert(s.update(c,true,0,.96f,100,.02f)==0&&!s.active);
 assert(s.update(c,true,0,.98f,100,.02f)>.29f&&s.active);
 for(int i=0;i<50;i++){s.update(c,true,.4f,.915f,100,.02f);assert(s.active);s.update(c,true,0,.93f,100,.02f);assert(s.active);}
 s.update(c,true,0,.89f,100,.02f);assert(!s.active);
 s.update(c,true,.6f,.8f,100,.02f);assert(s.active); // circular rim, forward diagonal
 s.update(c,true,1,0,100,.02f);assert(!s.active);
 s.update(c,true,0,-1,100,.02f);assert(!s.active);
 s.update(c,true,0,1,0,.02f);assert(!s.active&&s.exhausted);
 for(int i=0;i<50;i++){s.update(c,true,0,.89f,50,.02f);s.update(c,true,0,1,50,.02f);assert(!s.active);}
 neutral();s.update(c,true,0,1,50,.02f);assert(s.active);
 s.update(c,false,0,1,50,.02f);assert(!s.active);
 s.update(c,true,0,1,50,.02f);assert(!s.active&&s.awaitNeutral);
 neutral();s.update(c,true,0,1,50,.02f);assert(s.active);
 assert(std::abs(s.update(c,true,0,1,.1f,.02f)-.1f)<.0001f);assert(!s.active&&s.exhausted);
 s.update(c,true,0,1,.2f,.02f);assert(!s.active);
 s.suspend();s.update(c,true,0,1,100,.02f);assert(!s.active);
 neutral();s.update(c,true,0,1,100,.02f);assert(s.active);
 for(int hz:{30,60,90,144}){s.reset();float sum=0;for(int i=0;i<hz;i++)sum+=s.update(c,true,0,1,100,1.f/hz);assert(std::abs(sum-15)<.001f);}
 c.apPerSecond=30;s.reset();assert(std::abs(s.update(c,true,0,1,100,.1f)-3)<.0001f);
 c.apPerSecond=0;s.reset();assert(s.update(c,true,0,1,0,.1f)==0&&s.active);
 c.enabled=false;s.update(c,true,0,1,100,.1f);assert(!s.active);
 c.enabled=true;s.update(c,true,1,.1f,100,.1f);assert(!s.active);
 s.update(c,true,0,std::numeric_limits<float>::quiet_NaN(),100,.1f);assert(!s.active);
 c.start=.8f;c.stop=.99f;c.multiplier=999;c.apPerSecond=-50;c.sanitize();assert(c.stop<c.start&&c.multiplier==2.5f&&c.apPerSecond==0);
 puts("PASS sprint: radial forward rim, jitter hysteresis, sideways/backwards, true-release exhaustion latch, death rearm, 2x default and AP integration");
}
