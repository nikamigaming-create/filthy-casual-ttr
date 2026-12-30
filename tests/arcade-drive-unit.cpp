#include "../vehicle-vr/arcade_drive.hpp"
#include "../vehicle-vr/rim_pause.hpp"
#include "../vehicle-vr/fleet_catalog.hpp"
#include "../vehicle-vr/flight_gimbal.hpp"
#include "../vehicle-vr/wheel_handoff.hpp"
#include <cassert>
#include <cstdio>
using namespace arcade_drive;
int main(int argc,char** argv){Config c;State a,b;
 static_assert(rim_pause::carried(true,true,false,true,.82f,.54f));
 static_assert(!rim_pause::carried(false,true,false,true,1,1));
 static_assert(!rim_pause::carried(true,false,false,true,1,1));
 static_assert(!rim_pause::carried(true,true,true,true,1,1));
 static_assert(!rim_pause::carried(true,true,false,false,1,1));
 static_assert(!rim_pause::carried(true,true,false,true,0,1));
 static_assert(!rim_pause::carried(true,true,false,true,1,.31f));
 static_assert(rim_pause::attached(true,true,true,6,1));
 static_assert(!rim_pause::attached(true,true,true,13,1));
 static_assert(!rim_pause::attached(true,false,true,0,1));
 static_assert(!rim_pause::attached(true,true,false,1,1));
 if(argc==2&&!strcmp(argv[1],"--axles")){
  for(const auto& model:vehicle_fleet::models){
   printf("%s|%s|%s",model.form,model.name,model.directory);
   for(auto name:vehicle_fleet::stockAxles(model).nodes)printf("|%s",name?name:"");
   puts("");
  }
  return 0;
 }
 int counts[5]{};
 for(const auto& model:vehicle_fleet::models){
  auto axles=vehicle_fleet::stockAxles(model);
  assert(axles.nodes[0]&&axles.nodes[2]);
  int count=0;
  for(int i=0;i<4;i++)if(axles.nodes[i]){
   ++count;
   for(int j=0;j<i;j++)assert(!axles.nodes[j]||strcmp(axles.nodes[i],axles.nodes[j]));
  }
  ++counts[count];
 }
 assert(counts[2]==3&&counts[3]==3&&counts[4]==22);
 State coasting{11.6f,0};
 assert(step(coasting,c,0,axis(.21f),1,.02f,true).yawRate>0);
 assert(step(coasting,c,0,axis(.13f),1,.02f,true).yawRate>0);
 assert(step(coasting,c,0,axis(.11f),1,.02f,true).yawRate==0);
 WheelHandoff wheel;
 assert(wheel.follow(false,true,0,.4f,1)==.4f);
 assert(wheel.follow(true,true,.4f,.9f,10)==.9f);
 assert(wheel.follow(false,true,.9f,-.9f,30)==.9f);
 assert(std::abs(wheel.follow(false,true,.9f,-.9f,140))<.0001f);
 assert(wheel.follow(false,true,0,-.9f,250)==-.9f);
 assert(wheel.follow(true,true,-.9f,.6f,260)==.6f);
 assert(wheel.follow(false,true,.6f,0,265)==.6f);
 assert(wheel.follow(true,true,.6f,.4f,275)==.4f);
 assert(wheel.follow(false,false,.4f,0,280)==0);
 assert(wheel.follow(false,true,0,-.5f,290)==-.5f);
 for(int i=0;i<120;i++)step(a,c,1,.5f,1,1.f/60,true);
 for(int i=0;i<180;i++)step(b,c,1,.5f,1,1.f/90,true);
 assert(std::abs(a.speed-b.speed)<.02f&&std::abs(a.speed-c.topSpeed)<.02f);
 auto turn=step(a,c,1,.5f,1,1.f/60,true);assert(turn.yawRate>0&&turn.yawRate<=85);
 float old=a.speed;step(a,c,-1,0,1,.05f,true);assert(a.speed>0&&a.speed<old);
 for(int i=0;i<180;i++)step(a,c,-1,0,1,1.f/60,true);
 assert(a.speed==0);
 step(a,c,0,0,1,.02f,true);
 for(int i=0;i<180;i++)step(a,c,-1,0,1,1.f/60,true);
 assert(std::abs(a.speed+c.reverseSpeed)<.02f);assert(step(a,c,-1,1,1,.01f,true).yawRate<0);
 for(int i=0;i<180;i++)step(a,c,1,0,1,1.f/60,true);
 assert(a.speed==0);
 step(a,c,0,0,1,.02f,true);
 step(a,c,1,0,1,.02f,true);
 assert(a.speed>0);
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
 for(float hz:{60.f,90.f,120.f}){
  Crest ramp,flat,slow;
  for(int i=0;i<int(hz/2);++i){
   assert(ramp.sample(1/hz,20,4,.20f,true)==0);
   assert(flat.sample(1/hz,20,4,0,true)==0);
   assert(slow.sample(1/hz,3,4,.20f,true)==0);
  }
  Crest prolongedSingleSupport=ramp;
  for(int i=0;i<int(hz/2);++i)prolongedSingleSupport.sample(1/hz,20,1,.20f,true);
  assert(prolongedSingleSupport.sample(1/hz,20,0,0,true)==0);
  assert(ramp.sample(1/hz,20,1,.20f,true)==0);
  auto lift=ramp.sample(1/hz,20,0,0,true);assert(lift>3.9f&&lift<4.1f);
  assert(ramp.sample(1/hz,20,0,0,true)==0);
  assert(flat.sample(1/hz,20,0,0,true)==0&&slow.sample(1/hz,3,0,0,true)==0);
 }
 State reverse{-4,0};for(int i=0;i<60;i++)step(reverse,c,0,0,1,1.f/60,true);assert(reverse.speed< -3);
 using namespace flight_gimbal;
 assert(fromLever(0,0,20).x==0&&fromLever(0,0,20).y==0);
 auto edge=fromLever(20*std::tan(.34906585f),0,20);assert(std::abs(edge.x-1)<.00001f);
 auto diagonal=fromLever(20,20,20);assert(std::abs(std::hypot(diagonal.x,diagonal.y)-1)<.00001f);
 assert(fromLever(0,0,0).x==0&&fromLever(NAN,0,20).x==0);
 auto fwd=angles({0,1});assert(fwd.x<0&&fwd.y==0); // top travels forward around its base
 puts("PASS: acceleration, partial throttle, coasting/drag at 60/90/120 Hz, eventual rest, braking/reverse, airborne drag, focus loss and gimbal limits");
}
