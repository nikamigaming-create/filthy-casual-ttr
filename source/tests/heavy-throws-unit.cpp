#include "heavy_throws.hpp"
#include <cassert>
#include <cstring>
#include <cstdio>
using namespace heavy_throws;
using bottle_impact::Sample;

int main(){
 static_assert(count==21);
 for(unsigned i=0;i<count;i++){
  assert(types[i].base&&types[i].effect);
  for(unsigned j=0;j<i;j++){
   assert(strcmp(types[i].name,types[j].name));
   assert(types[i].base!=types[j].base||strcmp(types[i].master,types[j].master));
  }
 }
 const Sample grip{true,true,false,42,1},release{true,false,false,42,1.01,{5,0,0}};
 const Sample air{true,false,false,42,1.05,{5,0,-1}},contact{true,false,true,42,1.08};
 auto ready=[&](){
  Flight f;
  assert(f.update(grip,0)==Result::Wait);
  assert(f.update(release,2)==Result::Wait);
  assert(f.update(air,18)==Result::Wait);
  return f;
 };
 auto f=ready();
 assert(f.update(contact,31)==Result::Impact);
 assert(f.update(contact,31)==Result::Cancel);
 assert(ready().update(contact,1)==Result::Cancel);
 Sample s=contact;
 s.velocity={4.8f,0,0};
 auto brush=ready();
 assert(brush.update(s,31)==Result::Wait);
 auto late=s;late.seconds+=.08;
 assert(brush.update(late,33)==Result::Cancel);
 auto delayed=ready();
 assert(delayed.update(s,31)==Result::Wait);
 auto rebound=contact;rebound.contact=false;rebound.seconds+=.016;
 assert(delayed.update(rebound,32)==Result::Impact);
 s=contact;s.contact=false;
 assert(ready().update(s,31)==Result::Wait);
 s=contact;s.body=43;
 assert(ready().update(s,31)==Result::Cancel);
 s=contact;s.seconds+=.3;
 assert(ready().update(s,31)==Result::Cancel);
 s=contact;s.held=true;
 assert(ready().update(s,31)==Result::Cancel);
 s=contact;s.valid=false;
 assert(ready().update(s,31)==Result::Cancel);
 Flight mild;
 mild.update(grip,0);
 s=release;s.velocity={3,0,0};mild.update(s,2);
 s=air;s.velocity={3,0,-1};mild.update(s,18);
 auto hard=mild;
 assert(mild.update(contact,31)==Result::Impact);
 assert(hard.update(contact,31,true)==Result::Wait);
 assert(ready().update(contact,31,true)==Result::Impact);
 Flight drop;
 drop.update(grip,0);
 s=release;s.velocity={0,0,-2};drop.update(s,2);
 s=air;s.velocity={0,0,-6};drop.update(s,7);
 assert(drop.update(contact,55)==Result::Cancel);
 auto surface=contact;surface.surfaceVelocity={5,0,-1};
 auto coMoving=ready();
 assert(coMoving.update(surface,35)==Result::Wait);
 surface.seconds+=.08;
 assert(coMoving.update(surface,36)==Result::Cancel);
 assert(ready().update(contact,NAN)==Result::Cancel);
 Flight held;
 assert(held.update(grip,0)==Result::Wait);
 assert(held.update(release,0)==Result::Wait);
 assert(held.update(contact,50)==Result::Cancel);
 auto stale=ready();
 auto stillFlying=air;
 for(int i=0;i<100;++i){
  stillFlying.seconds+=.05;
  stale.update(stillFlying,80);
 }
 assert(stale.done);
 Flight noGrip;
 assert(noGrip.update(release,2)==Result::Cancel);
 puts("Heavy props: 21 unique records, single impact, drop and stale-contact checks passed");
}
