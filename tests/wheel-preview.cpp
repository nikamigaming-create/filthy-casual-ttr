#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cassert>
#include <cstdio>
#include "../wheel_preview.hpp"

int main(){
 using namespace scene;
 int seen=0;
 for(int heading=0;heading<360;heading++){
  float angle=heading*.01745329252f;
  float c=std::cos(angle),s=std::sin(angle);
  Transform basis{{{c,-s,0},{s,c,0},{0,0,1}},{200,215,233},1};
  for(Vec size:{Vec{22,2,13},Vec{14,62,1},Vec{7,6,27},Vec{8,63,14},
                Vec{34,9,1},Vec{2,7,10},Vec{4,4,4},Vec{8,7,1}}){
   Transform dst=basis;
   wheel_preview::broadside(dst,basis,size);
   Vec x=rotate(dst,{1,0,0}),y=rotate(dst,{0,1,0}),z=rotate(dst,{0,0,1});
   assert(distance(cross(x,y),z)<.0001f);
   auto delta=inverseRotate(basis,rotate(dst,size));
   auto depth=std::abs(delta.y);
   auto minSide=std::min({size.x,size.y,size.z});
   assert(depth<=1.15f*minSide+.0001f);
   assert(dst.scale==1&&distance(basis.p,dst.p)==0);
   if(size.z>=size.x&&size.z>=size.y)assert(z.z>.999f);
   ++seen;
  }
 }
 std::printf("Checked %d profiles at all headings\n",seen);
}
