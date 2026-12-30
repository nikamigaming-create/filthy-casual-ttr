#include "../shadow_visibility.hpp"
#include <cassert>
#include <cstdio>
int main(){
 float axes[9]={1,0,0,0,1,0,0,0,1};
 shadow_visibility::Bounds bounds;
 bounds.sphere(axes,-250000,-500,9000,1800);
 bounds.sphere(axes,310000,74000,-2500,2900);
 bounds.sphere(axes,0,0,80,90);
 auto coverage=shadow_visibility::Coverage::fit(bounds);
 assert(coverage.contains(bounds,16));
 auto oldCoverage=coverage;
 // An actor moving within the scene must not resize the entire sun map.
 bounds.sphere(axes,60,70,100,90);assert(oldCoverage.contains(bounds,16));
 bounds.sphere(axes,2000000,0,0,500);
 assert(!oldCoverage.contains(bounds));
 assert(shadow_visibility::Coverage::fit(bounds).contains(bounds,16));
 shadow_visibility::Bounds invalid;assert(!shadow_visibility::Coverage::fit(invalid).contains(invalid));
 float identity[16]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
 shadow_visibility::Frustum f(identity);
 assert(f.intersects(0,0,.5f,.1f));
 assert(!f.intersects(2,0,.5f,.1f));assert(!f.intersects(0,-2,.5f,.1f));
 assert(!f.intersects(0,0,-1,.1f));assert(!f.intersects(0,0,2,.1f));
 assert(f.intersects(1.05f,0,.5f,.1f));
 float perspective[16]={1,0,0,0,0,1,0,0,0,0,1.1f,-1.1f,0,0,1,0};
 shadow_visibility::Frustum p(perspective);
 assert(p.intersects(0,0,5,.1f));assert(!p.intersects(8,0,5,.1f));
 assert(!p.intersects(0,0,-5,.1f));assert(!p.intersects(0,0,12,.1f));
 float shifted[16];shadow_visibility::rebase(shifted,perspective,70,-3,11);
 float old[4]={73,1,15,1},now[4]={3,4,4,1};
 for(int r=0;r<4;r++){float a=0,b=0;for(int c=0;c<4;c++){a+=perspective[r*4+c]*old[c];b+=shifted[r*4+c]*now[c];}assert(std::abs(a-b)<.0001f);}
 puts("PASS light-frustum rejection, boundary preservation and cached-map world-origin rebasing");
}
