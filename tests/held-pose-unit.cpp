#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../held_pose_adapter.hpp"
#include <cassert>
#include <limits>

int main(){
 using namespace held_pose_adapter;
 // The empty has a different model pivot. Its rigid body is turned 90
 // degrees, and the transform of the model relative to the body undoes it.
 scene::Transform body{{{0,-1,0},{1,0,0},{0,0,1}},{-3,-10,1},1};
 scene::Transform model{{{0,1,0},{-1,0,0},{0,0,1}},{9,1,-1},1};
 scene::Transform desired{{{1,0,0},{0,1,0},{0,0,1}},{-3,-1,.5f},1};
 scene::Vec out{};
 assert(replacementOrigin(desired,body,model,out));
 assert(scene::distance(out,{-2,-10,1.5f})<.0001f);
 assert(scene::distance(out+scene::rotate(body,model.p),desired.p)<.0001f);
 assert(scene::distance(pickupTarget(desired,body,model),desired.p)==0);
 auto settled=body;
 settled.p=out;
 settled.p.z+=.35f;
 assert(scene::distance(pickupTarget(desired,settled,model),desired.p+scene::Vec{0,0,.35f})<.0001f);
 // The corrected hand-local translation must also survive a wrist turn.
 scene::Transform grip=body;
 grip.p={1,7,-6};
 auto world=grip.p+scene::rotate(grip,out+scene::rotate(body,model.p));
 assert(scene::distance(scene::inverseRotate(grip,world-grip.p),desired.p)<.0001f);
 const auto valid=out;
 auto wrong=model;
 wrong.r[0][1]=0;
 assert(!replacementOrigin(desired,body,wrong,out));
 assert(!replacementOrigin({}, {}, {},out));
 wrong=model;wrong.p.x+=30;
 assert(!replacementOrigin(desired,body,wrong,out));
 wrong.p.x=std::numeric_limits<float>::quiet_NaN();
 assert(!replacementOrigin(desired,body,wrong,out));
 wrong=model;wrong.r[1][1]=std::numeric_limits<float>::infinity();
 assert(!replacementOrigin(desired,body,wrong,out));
 pending=true;
 assert(!align120(&body,out)); // No verified 1.2 inventory adapter.
 assert(scene::distance(out,valid)==0);
}
