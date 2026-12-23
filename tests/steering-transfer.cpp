#include "../vehicle-vr/arcade_drive.hpp"
#include <limits>
#include <cstdio>

int main(){
 using namespace arcade_drive;
 int checked=0;
 for(int hz:{24,30,60,72,80,90,120,144}){
  const float dt=1.f/hz;
  for(int direction:{1,-1}){
   for(int i=-1000;i<=1000;++i){
    const float steering=i*.001f;
    State s{direction*6.f,steering};
    Result r=step(s,Config{},0,steering,1.f,dt,true);
    float input=scriptAxis(steering);
    float scale=scriptRate(steering,r,dt);
    float heading=std::abs(input)>.1f?scale*input*(r.reverse?-.33f:1.f):0;
    if(!std::isfinite(heading)||std::abs(heading-dt*r.yawRate)>.00001f)return 1;
    if(steering==0&&(input!=0||scale!=0))return 2;
    if(steering*input<0||std::abs(input)>1)return 3;
    ++checked;
   }
  }
 }
 if(scriptAxis(1e-6f)||scriptAxis(std::numeric_limits<float>::quiet_NaN()))return 4;
 if(scriptRate(-.12f,Result{10,0,false},.015f))return 5;
 if(scriptRate(.3f,Result{12,0,true},.04f))return 6;
 std::printf("Passed %d steering transfers through the 8b turn gate.\n",checked);
 return 0;
}
