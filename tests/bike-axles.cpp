#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <cassert>
#include <cstdio>
#include "../vehicle-vr/mounted_frame.hpp"
#include "../vehicle-vr/bike_geometry.hpp"
int main(int argc,char**){
 using namespace bike_fit;
 unsigned samples=0;
 unsigned bases=0;
 for(const auto& m:models){
  assert(qualified(0x34000000u|m.base)==m.family);
  ++bases;
  if(m.sibling){assert(qualified(0x34000000u|m.sibling)==m.family);++bases;}
 }
 assert(bases==32&&qualified(0)==0&&qualified(0x000d4e8)==0&&qualified(0x12ffffff)==0);
 float worst=0;
 for(auto& f:fits){
  if(argc>1){
   for(const auto& t:{f.front,f.rear})
    printf("%.7f %.7f %.7f %.7f %.7f %.7f %.7f\n",t.centre.x,t.centre.y,t.centre.z,
       t.axis.x,t.axis.y,t.axis.z,t.radius);
   continue;
  }
  for(float turn:{-.23561945f,0.f,.23561945f})
  for(float bank:{-.098f,0.f,.098f})
  for(float pitch:{-.032f,0.f,.018f}){
   auto rig=solve(f,turn,bank,pitch);
   auto k=&f-fits;
   auto pivot=rig.frame.at(seats[k].surface)+V{0,1.608f,13.593f};
   auto pos=posture(rig.fork.at(bars[k][0])-pivot,rig.fork.at(bars[k][1])-pivot);
   assert(pos.radians>0&&pos.radians<=1.065f&&std::abs(scene::distance(pos.direction,{})-1)<.001f);
   assert(pos.span>10.f&&pos.span<46.73f);
   auto unbank=spin({0,1,0},-bank);
   assert(scene::distance(apply(unbank,rig.frame.at(f.rear.centre)),f.rear.centre)<.0001f);
   auto front=apply(unbank,rig.fork.at(f.front.centre));
   assert(std::abs(front.z-f.front.centre.z)<.0001f);
   auto line=rig.fork.at(f.front.centre)-rig.fork.at(f.neck);
   auto slip=rig.fork.at(f.neck)-rig.frame.at(f.neck);
   assert(scene::distance(scene::cross(line,slip),{})<.002f);
   for(int j=0;j<2;j++){
    auto w=j?f.rear:f.front;
    auto parent=j?rig.frame:rig.fork;
    assert(std::abs(scene::distance(w.axis,{})-1)<.00001f);
    for(int step=-180;step<=180;++step){
     auto tyre=parent.wheel(w,float(step)*.01745329252f);
     for(float x:{-9.f,0.f,9.f}){
      auto p=w.centre+w.axis*x;
      float error=scene::distance(tyre.at(p),parent.at(p));
      assert(error<.0001f);
      worst=std::max(worst,error);
     }
     auto pt=w.centre+V{0,0,-w.radius};
     assert(std::abs(scene::distance(tyre.at(pt),parent.at(w.centre))-w.radius)<.0001f);
     ++samples;
    }
   }
  }
 }
 if(argc==1)printf("All six axles, %u rotations, max drift %.7f units\n",samples,worst);
}
