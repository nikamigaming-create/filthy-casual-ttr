#include "../vehicle-vr/arcade_drive.hpp"
#include "../vehicle-vr/flight_gimbal.hpp"
#include <cassert>
#include <cstdio>
using namespace arcade_drive;
int main(){Config c;State a,b;
 for(int i=0;i<120;i++)step(a,c,1,.5f,1,1.f/60,true);
 for(int i=0;i<180;i++)step(b,c,1,.5f,1,1.f/90,true);
 assert(std::abs(a.speed-b.speed)<.02f&&std::abs(a.speed-c.topSpeed)<.02f);
 auto turn=step(a,c,1,.5f,1,1.f/60,true);assert(turn.yawRate>0&&turn.yawRate<=85);
 float old=a.speed;step(a,c,-1,0,1,.05f,true);assert(a.speed>0&&a.speed<old);
 for(int i=0;i<180;i++)step(a,c,-1,0,1,1.f/60,true);
 assert(std::abs(a.speed+c.reverseSpeed)<.02f);assert(step(a,c,-1,1,1,.01f,true).yawRate<0);
 State airborne;for(int i=0;i<180;i++)step(airborne,c,1,1,0,1.f/60,true);assert(airborne.speed==0);
 for(int i=0;i<180;i++)step(b,c,1,1,1,1.f/60,false);assert(b.speed==0);
 assert(axis(.1f)==0&&axis(1)==1&&axis(-1)==-1);
 State coast60{16,0},coast90=coast60,coast120=coast60;
 for(int i=0;i<600;i++)step(coast60,c,0,0,1,1.f/60,true);
 for(int i=0;i<900;i++)step(coast90,c,0,0,1,1.f/90,true);
 for(int i=0;i<1200;i++)step(coast120,c,0,0,1,1.f/120,true);
 assert(coast60.speed>9 && coast60.speed<16);
 assert(std::abs(coast60.speed-coast90.speed)<.002f&&std::abs(coast60.speed-coast120.speed)<.002f);
 float last=coast60.speed;
 for(int i=0;i<6000;i++){step(coast60,c,0,0,1,1.f/60,true);assert(coast60.speed<=last&&coast60.speed>=0);last=coast60.speed;}
 assert(coast60.speed==0);
 State air{16,0},road=air;for(int i=0;i<60;i++){step(air,c,0,0,0,1.f/60,true);step(road,c,0,0,1,1.f/60,true);}assert(air.speed>road.speed);
 State partial{12,0};step(partial,c,.3f,0,1,.05f,true);assert(partial.speed>12);
 State reverse{-4,0};for(int i=0;i<60;i++)step(reverse,c,0,0,1,1.f/60,true);assert(reverse.speed< -3);
 using namespace flight_gimbal;
 assert(fromLever(0,0,20).x==0&&fromLever(0,0,20).y==0);
 auto edge=fromLever(20*std::tan(.34906585f),0,20);assert(std::abs(edge.x-1)<.00001f);
 auto diagonal=fromLever(20,20,20);assert(std::abs(std::hypot(diagonal.x,diagonal.y)-1)<.00001f);
 assert(fromLever(0,0,0).x==0&&fromLever(NAN,0,20).x==0);
 auto fwd=angles({0,1});assert(fwd.x<0&&fwd.y==0); // top travels forward around its base
 puts("PASS: acceleration, partial throttle, coasting/drag at 60/90/120 Hz, eventual rest, braking/reverse, airborne drag, focus loss and gimbal limits");
}
