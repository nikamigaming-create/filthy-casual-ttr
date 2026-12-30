#define NOMINMAX
#include <cassert>
#include <cstdio>
#include "comfort_controls.hpp"
#include "comfort_pose.hpp"
int main(){using namespace fc_comfort;
 Config c;Grip g;for(float v:{0.f,.2f,.6f,1.f})assert(g.value(v,true,c)==v);
 c.grip=1;assert(g.value(.8f,true,c)==.8f);assert(g.value(.8f,true,c)==.8f);assert(g.value(0,true,c)==0);assert(g.value(.69f,true,c)==0);assert(g.value(.71f,true,c)==1);assert(g.value(.3f,true,c)==1);assert(g.value(.24f,true,c)==0);assert(g.value(.4f,true,c)==0);assert(g.value(.9f,true,c)==1);assert(g.value(.9f,false,c)==0);assert(g.value(.9f,true,c)==.9f);
 // Configuration changes while held cannot force release; off is exact passthrough.
 Grip hold;assert(hold.value(0,true,c)==0);assert(hold.value(.8f,true,c)==1);
 c.release=.5f;assert(hold.value(.3f,true,c)==1);assert(hold.value(.2f,true,c)==0);
 c.grip=0;assert(hold.value(.37f,true,c)==.37f);c.grip=1;c.release=.25f;
 // Addon deliberate-squeeze sees raw .3, even though native hysteresis holds 1.
 Grip routed;routed.value(0,true,c);routed.value(.8f,true,c);float raw=.3f;
 assert(routed.value(raw,true,c)==1);assert(raw<.65f);
 V straight[]={{0,0,0},{0,.01f,0},{0,.02f,0},{0,.03f,0},{0,.04f,0}};V fist[]={{0,0,0},{0,.01f,0},{0,.02f,0},{0,.02f,.01f},{0,.01f,.01f}};float open=9,closed=0;assert(fingerCurl(straight,5,open)&&open<.001f);assert(fingerCurl(fist,5,closed)&&closed>.8f);straight[2]=straight[1];assert(!fingerCurl(straight,5,open));
 Walker w;float x=.2f,y=.5f;w.apply(x,y,true,c);assert(x==.2f&&y==.5f);c.walking=c.autoWalk=c.gameplay=1;x=y=0;c.walkRequest++;w.apply(x,y,true,c);assert(w.active&&y>.20f&&y<.45f);x=y=0;w.apply(x,y,true,c);assert(w.active);x=.3f;y=0;w.apply(x,y,true,c);assert(!w.active);x=0;y=1;w.apply(x,y,true,c);assert(std::abs(y-1)<.0001f);x=y=.01f;w.apply(x,y,true,c);assert(x==0&&y==0);c.walkRequest++;w.apply(x,y,true,c);assert(w.active);c.gameplay=0;w.apply(x,y,true,c);assert(!w.active);c.gameplay=1;x=y=0;w.apply(x,y,true,c);assert(!w.active);
 c.autoWalk=0;
 Walker zones;
 auto shaped=[&](float raw){float a=0,b=raw;zones.apply(a,b,true,c);return b;};
 assert(shaped(.14f)==0);
 assert(shaped(.27f)>.20f&&shaped(.55f)<.45f);
 assert(shaped(.60f)>=.85f);
 assert(shaped(.59f)>=.85f);
 assert(shaped(.56f)<.45f);
 assert(shaped(.75f)>.85f&&shaped(.90f)<1);
 assert(shaped(.97f)==1&&shaped(1)==1);
 c.deadzone=.35f;c.runStart=.74f;c.sprintStart=.93f;sanitize(c);
 assert(shaped(.34f)==0&&shaped(.72f)<.45f&&shaped(.75f)>=.85f&&shaped(.94f)==1);
 c.runStart=1;sanitize(c);assert(c.runStart<=c.sprintStart-.12f);
 using namespace comfort_xr;Filter f;XrPosef p{{0,0,0,1},{0,0,0}};XrSpace base=(XrSpace)1;auto first=filtered(f,p,base,1000000000,12);assert(first.position.x==0);p.position.x=.01f;auto smooth=filtered(f,p,base,1010000000,12);assert(smooth.position.x>0&&smooth.position.x<.01f);XrPosef aim{{0,0,0,1},{.01f,0,-.1f}};auto corrected=transport(p,smooth,aim);assert(std::abs(corrected.position.x-smooth.position.x)<1e-6f&&std::abs(corrected.position.z+.1f)<1e-6f);auto same=filtered(f,p,base,1010000000,12);assert(same.position.x==smooth.position.x);p.position.x=2;assert(filtered(f,p,base,1020000000,12).position.x==2);p.position.x=1;assert(filtered(f,p,(XrSpace)2,1030000000,12).position.x==1);
 p.orientation={0,.70710678f,0,.70710678f};p.position.x=1.01f;
 auto twist=filtered(f,p,(XrSpace)2,1040000000,12);assert(twist.orientation.y==p.orientation.y&&twist.orientation.w==p.orientation.w);
 puts("PASS comfort: native-off passthrough, grip hysteresis/rearm/loss, independent curls, walking cancel/tip, same-frame grip/aim correction and reset");}
