#include "../vehicle-vr/road_fit_math.hpp"
#include <cassert>
using namespace road_fit;
int main(){
 Pose p;V centers[]={{-50,100,35},{50,100,35},{-50,-100,35},{50,-100,35}};float radii[]={25,25,25,25};V ground[]={{-50,100,0},{50,100,0},{-50,-100,0},{50,-100,0}};Pose out;
 assert(solve(p,centers,radii,ground,out));assert(std::abs(out.position.z+9)<.001f);
 for(int i=0;i<4;i++)assert(std::abs((out.position+rotate(out,centers[i])).z-radii[i]-ground[i].z-1)<.001f);
 for(auto& h:ground)h.z=.1f*h.y;
 assert(solve(p,centers,radii,ground,out));assert(out.up.y<-.09f);
 for(int i=0;i<4;i++)assert((out.position+rotate(out,centers[i])).z-radii[i]-ground[i].z>=.99f);
 for(auto& h:ground)h.z=-100;assert(!solve(p,centers,radii,ground,out));
 for(auto& h:ground)h.z=h.y;assert(!solve(p,centers,radii,ground,out));
 for(auto& h:ground)h={};assert(!solve(p,centers,radii,ground,out));
}
