#include "hold_controls.hpp"
#include <cassert>
#include <cstdio>
using namespace hold_controls;
int main(){
 // Exercise the physical modifier, including inactive/stale controller data.
 assert(!waitModifier(true,1,true,0));assert(!waitModifier(true,0,true,1));
 assert(!waitModifier(false,1,true,1));assert(!waitModifier(true,1,false,1));
 assert(!waitModifier(true,.65f,true,1));assert(waitModifier(true,.66f,true,.66f));
 for(int hand=0;hand<2;hand++){
  State s;unsigned modifier=waitModifier(true,hand?0.f:1.f,true,hand?1.f:0.f)?32:0;
  s.update(modifier,0,true,true);s.update(modifier|4,100,true,true);assert(!s.nativeWait);
  s.update(modifier,200,true,true);assert(s.update(modifier,651,true,true)==Reload);
 }

 {State s;s.update(0,0,true,true);s.update(4,100,true,true);s.update(0,200,true,true);assert(s.update(0,651,true,true)==Reload);assert(s.update(0,900,true,true)==None);}
 {State s;s.update(0,0,true,true);s.update(4,100,true,true);s.update(0,200,true,true);s.update(4,300,true,true);assert(s.update(0,400,true,true)==Tutorial);assert(s.update(0,900,true,true)==None);}
 {State s;s.update(0,0,true,true);s.update(4,100,true,true);assert(s.update(4,1099,true,true)==None);assert(s.update(4,1100,true,true)==Settings);assert(s.update(4,3000,true,true)==None);assert(s.update(0,3100,true,true)==None);assert(s.update(0,4000,true,true)==None);}
 {State s;s.update(32,0,true,true);s.update(36,100,true,true);assert(s.nativeWait);assert(!s.menuOwned);s.update(4,200,true,true);assert(s.nativeWait);assert(s.update(4,3000,true,true)==None);assert(!s.nativeWait);s.update(0,3100,true,true);assert(s.update(0,4000,true,true)==None);}
 {State s;s.update(0,0,true,true);s.update(4,100,true,true);s.update(36,200,true,true);assert(!s.nativeWait);assert(s.update(36,1100,true,true)==Settings);}
 {State s;s.update(0,0,true,true);s.update(4,100,true,true);s.update(0,200,true,true);s.update(0,300,false,false);assert(s.update(0,900,true,true)==None);}
 {State s;s.update(0,0,true,true);s.update(4,100,true,true);s.update(0,110,true,true);assert(s.update(0,900,true,true)==None);}
 puts("PASS: left-stick single reload, double tutorial, held settings; latched BOTH-grip Wait pulse; no Console hold or shorter-prefix leakage; focus/bounce cancellation");
}
