#include "../vehicle-vr/jean_motion.hpp"
#include <cassert>
#include <cstdio>

int main(){
 for(int hz:{30,60,90,120,144}){
  jean::Motion m;float dt=1.f/hz;
  for(int i=0;i<hz;i++)m.step(dt,0,1,1,1);
  assert(!m.airborne&&m.climb==0&&m.turn==0);
  for(int i=0;i<3*hz;i++)m.step(dt,.65f,0,.6f,0);
  assert(m.airborne&&m.speed>.64f&&m.climb>.59f);
  for(int i=0;i<hz;i++)m.step(dt,0,-.5f,0,0);
  assert(m.bank<-.49f&&m.turn<0&&m.speed>.57f&&m.climb==0);
  for(int i=0;i<hz;i++)m.step(dt,.62f,.5f,0,0);
  assert(m.bank>.49f&&m.turn>0);
  for(int i=0;i<3*hz;i++)m.step(dt,-1,0,0,0);
  assert(m.speed==0&&m.climb<-.4f&&m.turn==0);
  std::printf("motion %d Hz pass\n",hz);
 }
}
