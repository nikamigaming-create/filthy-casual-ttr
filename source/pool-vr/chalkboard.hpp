#pragma once
#include <algorithm>
#include <array>
#include <cmath>
namespace chalkboard {
struct P {float x=0,y=0;};
struct Mark {P a{},b{};bool visible=false;unsigned group=0;};
struct TipPoint {P point{};float depth=0;};
inline bool contact(TipPoint now, const TipPoint* previous, float tolerance, P& onSlate) {
 if(std::abs(now.depth)<=tolerance){onSlate=now.point;return true;}
 // A tracked prop can move across the slate between two physics samples.
 // Use the actual contact along that motion, only from the front.
 if(!previous||previous->depth>=0||now.depth<=0)return false;
 const float step=now.depth-previous->depth;
 const float dx=now.point.x-previous->point.x,dy=now.point.y-previous->point.y;
 if(step*step+dx*dx+dy*dy>24.f*24.f)return false;
 const float t=-previous->depth/step;
 onSlate={previous->point.x+dx*t,previous->point.y+dy*t};return true;
}
constexpr unsigned Players=2, Limit=30, ManualLimit=512;
constexpr float Width=116,Height=72, BrushRadius=.95f, BrushStep=1.15f;
inline float distance(P a,P b){return std::hypot(a.x-b.x,a.y-b.y);}
inline float pointSegment(P p,Mark m){float x=m.b.x-m.a.x,y=m.b.y-m.a.y,len=x*x+y*y;
 if(len<.0001f)return distance(p,m.a);
 float t=std::clamp(((p.x-m.a.x)*x+(p.y-m.a.y)*y)/len,0.f,1.f);return distance(p,{m.a.x+x*t,m.a.y+y*t});}
struct Board {
 std::array<Mark,Players*Limit+ManualLimit> marks{};
 std::array<unsigned,Players> total{};
 unsigned serial=1,manual=0;
 bool score(unsigned player){
  if(player>=Players||total[player]>=Limit)return false;
  const unsigned n=total[player]++,g=n/5,i=n%5;
  const float x=-49.f+57.f*player+24.f*(g%2),y=7.f-14.f*(g/2);
  auto& m=marks[player*Limit+n];m.visible=true;m.group=1+player*(Limit/5)+g;
  if(i==4){m.a={x-2.f,y-3.f};m.b={x+16.f,y+5.f};}
  else{const float dx=4.f*i;m.a={x+dx,y-6.f+.24f*(i%2)};m.b={x+dx+.4f,y+6.f-.30f*(i%3)};}
  ++serial;return true;
 }
 bool dab(P center){
  if(!(std::abs(center.x)<Width*.5f-3.f && center.y>-Height*.5f+4.f && center.y<Height*.5f-5.f) || manual==ManualLimit)return false;
  for(unsigned checked=0;checked<ManualLimit;++checked){
   unsigned slot=nextDab;
   nextDab=(nextDab+1)%ManualLimit;
   auto& mark=marks[Players*Limit+slot];
   if(mark.visible)continue;
   mark={center,center,true,0};++manual;++serial;return true;
  }
  return false;
 }
 unsigned nextDab=0;
 // Carry unused path length between samples so stroke width and ink density
 // are independent of controller polling frequency. A jump starts a new stroke.
 void trace(P a,P b,float& untilNext){
  float length=distance(a,b);
  if(!std::isfinite(length)||length>24.f){untilNext=BrushStep;return;}
  if(length<=.00001f)return;
  while(untilNext<=length){
   float t=untilNext/length;
   dab({a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t});
   untilNext+=BrushStep;
  }
  untilNext-=length;
 }
 bool erase(P p,float radius){
  if(!std::isfinite(p.x)||!std::isfinite(p.y)||!(radius>0.f&&radius<12.f))return false;
  bool changed=false;
  for(unsigned i=0;i<marks.size();i++){
   auto& m=marks[i];if(m.visible&&pointSegment(p,m)<=radius){m.visible=false;
    if(i>=Players*Limit)--manual;changed=true;
   }
  }
  if(changed)++serial;
  return changed;
 }
};
}
