#pragma once
#include <algorithm>
#include <cmath>
// The lamp on a head strap, wired to the Pip-Boy by a coiled cord that behaves
// like an old telephone lead: it hangs when there is slack, swings when the arm
// moves, and thins out into a straight line as it is pulled past its rest length.
// Pure geometry on scene::Vec, so tests can run it without the game.
namespace head_lamp {
using Vec=scene::Vec;
constexpr float cm=.6999125f;
constexpr float rest=48*cm;      // Unstretched coil, socket to ear.
constexpr int cordCount=46;      // Cable nodes used by the lead; the rest form the strap.
struct Frame {Vec p,forward,up,right;float scale=1;};
inline float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float length(Vec a){return std::sqrt(dot(a,a));}
inline Vec unit(Vec a){float n=length(a);return n>.0001f?a*(1/n):Vec{};}
// Forehead, a little left of centre: above the view, and the lead has the
// shortest run back over the left ear to the left wrist.
inline Vec brow(const Frame& h){return h.p+(h.up*(16*cm)+h.forward*(12.5f*cm)-h.right*(3.5f*cm))*h.scale;}
inline Vec ear(const Frame& h){return h.p+(h.up*(10*cm)-h.forward*(1*cm)-h.right*(10.5f*cm))*h.scale;}
inline Vec band(const Frame& h,float turn){
 return h.p+(h.up*(14.5f*cm)+h.forward*((1.5f+11*std::cos(turn))*cm)+h.right*(8.8f*std::sin(turn)*cm))*h.scale;
}
inline float stretch(float span){return std::max(1.f,span/rest);}
// Coils flatten as the wire is drawn out, and never vanish completely.
inline float coil(float span){return .42f/(1+2.6f*(stretch(span)-1));}
// Depth of a hanging lead of the rest length between two points `span` apart.
inline float sag(float span){
 float slack=std::max(0.f,rest-span);
 return std::min(std::sqrt(.375f*std::max(span,6*cm)*slack),17*cm);
}
struct Swing {
 Vec offset{},velocity{},last{};bool ready=false;
 // One light bob in the middle of the lead. `rate` stiffens under tension.
 Vec step(Vec middle,float dt,float tension){
  if(!ready||!(length(middle-last)<60*cm)||!(dt>=0)||dt>.25f){offset=velocity={};last=middle;ready=true;return middle;}
  auto moved=middle-last;last=middle;
  offset=offset-moved;                       // The bob stays behind when the arm moves.
  const float rate=9+14*(tension-1),damp=.42f;
  const int steps=std::max(1,int(std::ceil(dt/.006f)));
  const float h=dt/steps;
  for(int i=0;i<steps;i++){
   velocity=velocity-(offset*(rate*rate)+velocity*(2*damp*rate))*h;
   offset=offset+velocity*h;
  }
  const float limit=9*cm/tension,n=length(offset);
  if(n>limit){offset=offset*(limit/n);velocity=velocity*.5f;}
  return middle+offset;
 }
};
// Keep the lead outside the neck, the shoulders and the head it hangs from.
// It always passes on one side: a wire that could choose would flip across.
inline Vec clear(Vec p,Vec low,Vec high,float radius,Vec side){
 auto axis=high-low;float n=dot(axis,axis);if(n<.01f||radius<=0)return p;
 auto on=low+axis*std::clamp(dot(p-low,axis)/n,0.f,1.f);auto d=p-on;float r=length(d);
 if(r>=radius)return p;
 auto a=unit(axis);side=unit(side-a*dot(side,a));
 // Slide out along the chosen side until the surface; continuous everywhere.
 const float along=dot(d,side),rest2=std::max(0.f,r*r-along*along);
 return p+side*(std::sqrt(std::max(0.f,radius*radius-rest2))-along);
}
// Centre line from the socket to the ear. points[0] and points[count-1] are exact.
inline void route(Vec start,Vec exit,const Frame& head,Vec bob,Vec chest,Vec* points,int count){
 const auto end=ear(head);
 const float span=length(end-start),lead=std::min(span*.3f,7*cm);
 const auto a=start+exit*lead;
 // Leave the ear backward and down, behind the shoulder, not across the cheek.
 const auto down=unit(chest-head.p);
 const auto b=end+(down*.8f-head.forward*.45f-head.right*.35f)*std::min(span*.34f,11*cm);
 // Pass on the side both ends share. A hand reaching across to the right
 // draws the lead around the chest, never through it and never behind.
 const auto spine=unit(head.p-chest);
 const auto level=[&](Vec v){return unit(v-spine*dot(v,spine));};
 const auto side=unit(level(head.right*-1.f)+level(start-chest)+level(head.forward)*.45f);
 const float k=cm*head.scale;
 auto free=[&](Vec p,float t){
  const float ease=std::min(1.f,std::min(t,1-t)*7);
  p=clear(p,chest,head.p,11.5f*k*ease,side);
  return clear(p,head.p+head.up*(6*k),head.p+head.up*(13*k),10.8f*k*ease,side);
 };
 for(int i=0;i<count;i++){
  float t=float(i)/(count-1),u=1-t,hang=4*t*u;
  points[i]=start*(u*u*u)+a*(3*u*u*t)+b*(3*u*t*t)+end*(t*t*t)+bob*hang;
  if(i&&i<count-1)points[i]=free(points[i],t);
 }
 // Relax the corners a real wire could not hold, then clear it once more.
 for(int pass=0;pass<10;pass++){
  auto previous=points[0];
  for(int i=1;i<count-1;i++){
   auto current=points[i];
   points[i]=free((previous+current*2.f+points[i+1])*.25f,float(i)/(count-1));
   previous=current;
  }
 }
}
}
