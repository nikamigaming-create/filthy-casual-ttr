#pragma once
#include "scene_adapter.hpp"
#include <algorithm>
#include <cmath>
#include <vector>

// Where a hand closes around a thing it picks up.
//
// Models stand on their own origin, so a bottle put at the palm by its origin
// sits on top of the fingers.
namespace held_middle {
// A thing this much taller than it is wide has a neck. People hold it lower.
constexpr float TallRatio=1.6f;
constexpr float TallGripHeight=.36f;
// Further than this from the origin, the mesh boxes are not to be trusted.
constexpr float FurthestOffset=16.f;

struct Bounds {
 scene::Vec lo{1e20f,1e20f,1e20f},hi{-1e20f,-1e20f,-1e20f};
 void add(scene::Vec p){
  lo={std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z)};
  hi={std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z)};
 }
};

// All mesh boxes under root, along root's own axes and in world units.
inline Bounds bounds(void* root,const std::vector<scene::Box>& boxes){
 const auto frame=scene::world(root);
 Bounds all;
 for(const auto& box:boxes){
  const auto node=scene::world(box.node);
  for(int corner=0;corner<8;corner++){
   const scene::Vec local{(corner&1)?box.hi.x:box.lo.x,(corner&2)?box.hi.y:box.lo.y,(corner&4)?box.hi.z:box.lo.z};
   const auto world=node.p+scene::rotate(node,local)*node.scale;
   all.add(scene::inverseRotate(frame,world-frame.p));
  }
 }
 return all;
}

inline scene::Vec grip(const Bounds& all){
 const auto size=all.hi-all.lo;
 auto middle=(all.lo+all.hi)*.5f;
 if(size.z>TallRatio*std::max(size.x,size.y))middle.z=all.lo.z+size.z*TallGripHeight;
 return middle;
}

// From root's origin to the grip, in world axes. Zero when the mesh says nothing useful.
inline scene::Vec offset(void* root){
 std::vector<scene::Box> boxes;
 scene::boxes(root,boxes);
 if(boxes.empty())return {};
 const auto middle=grip(bounds(root,boxes));
 const float distance=scene::distance(middle,{});
 if(!std::isfinite(distance)||distance>FurthestOffset)return {};
 return scene::rotate(scene::world(root),middle);
}
}
