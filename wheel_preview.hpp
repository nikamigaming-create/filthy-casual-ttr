#pragma once
#include "scene_adapter.hpp"

namespace wheel_preview {
// Measure the renderable parts along the wheel axes. A world AABB can swap
// width and depth when the player turns or a vehicle changes heading.
inline scene::Vec extent(const std::vector<scene::Box>& mesh,const scene::Transform& basis){
 scene::Vec lo{1e20f,1e20f,1e20f},hi{-1e20f,-1e20f,-1e20f};
 for(auto& b:mesh){
  auto t=scene::world(b.node);
  for(int i=0;i<8;i++){
   scene::Vec v{(i&1)?b.hi.x:b.lo.x,(i&2)?b.hi.y:b.lo.y,(i&4)?b.hi.z:b.lo.z};
   const auto p=scene::inverseRotate(basis,t.p-basis.p+scene::rotate(t,v)*t.scale);
   lo={std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z)};
   hi={std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z)};
  }
 }
 return hi-lo;
}
inline void broadside(scene::Transform& item,const scene::Transform& basis,scene::Vec size){
 // Thin dimension faces the eye. Leave bottles, similar profiles, and
 // authored upright sights alone. Each permutation is a proper rotation.
 if(size.y<=1.15f*std::min(size.x,size.z))return;
 for(int i=0;i<3;i++){
  const auto& b=basis.r[i];
  auto& r=item.r[i];
  if(size.x<=size.z){
   r[0]=-b[1];r[1]=b[0];r[2]=b[2];
  }else if(size.y>size.x*1.15f){
   r[0]=-b[2];r[1]=b[0];r[2]=-b[1];
  }else{
   r[0]=b[0];r[1]=b[2];r[2]=-b[1];
  }
 }
}
}
