#pragma once
#include "controls_book.hpp"
#include <atomic>
#include "scene_adapter.hpp"
namespace controls_book {
inline void show(void* p,bool yes){if(p){auto& flags=scene::field<unsigned>(p,0x30);if(yes)flags&=~1u;else flags|=1u;}}
inline void rotateY(void* p,float a){if(!p)return;auto& t=scene::local(p);float c=std::cos(a),s=std::sin(a);float r[3][3]={{c,0,s},{0,1,0},{-s,0,c}};memcpy(t.r,r,sizeof r);scene::update(p);}
// FC_ControlsBook local space, dimensions from build-controls-book.py.
// X spans the spread, Y runs up the page, Z points out of the paper.
// The rotating left cover and the moving leaf sweep toward positive Z.
struct ContactStats {
 std::atomic<unsigned> frames{},turns{},missing{},overlap[2]{},initial[2]{};
 std::atomic<float> lift{};
};
inline ContactStats contacts;
struct Probe { scene::Vec p; float radius; };
// Corrections are in book space. A small yaw pivots around the grip so the
// far cover can clear a thumb without pulling the spine out of the palm.
struct GripFit {
 float pivot=0,slide=0,lift=0,c=1,s=0,rise=0;
 scene::Vec local(scene::Vec p)const{
  float x=p.x-pivot;
  return {pivot+c*x-s*p.z-slide,p.y-rise,s*x+c*p.z-lift};
 }
 void apply(scene::Transform& book)const{
  auto offset=scene::Vec{pivot+c*(slide-pivot)+s*lift,rise,-s*(slide-pivot)+c*lift};
  book.p=book.p+scene::rotate(book,offset)*book.scale;
  for(auto& row:book.r){
   float x=row[0],z=row[2];
   row[0]=c*x-s*z;row[2]=s*x+c*z;
  }
 }
};
struct Pages {
 float coverC,coverS,leafC,leafS;
 bool turning;
 Pages(float opening,float turn,bool moving):coverC(std::cos(opening)),coverS(std::sin(opening)),
  leafC(std::cos(turn)),leafS(std::sin(turn)),turning(moving){}
};
struct HandShape {
 Probe probes[64]{};
 int count=0,joints=0;
 void build(void* rig,int side,const scene::Transform& book){
  auto wrist=scene::find(rig,side?"Bip01 R Hand":"Bip01 L Hand");
  if(!wrist)return;
  auto point=[&](scene::Vec v){return scene::inverseRotate(book,v-book.p)*(1/book.scale);};
  auto origin=point(scene::world(wrist).p);
  probes[count++]={origin,1.42f};
  for(int f=0;f<5;f++){
   scene::Vec prev=origin,last{};
   for(int j=0;j<3;j++){
    char name[40];sprintf_s(name,"Bip01 %c %s%s",side?'R':'L',
     f==0?"Thumb1":f==1?"Finger1":f==2?"Finger2":f==3?"Finger3":"Finger4",j==0?"":j==1?"1":"2");
    auto bone=scene::find(wrist,name);if(!bone)break;
    auto p=point(scene::world(bone).p);
    ++joints;last=p-prev;
    probes[count++]={prev+last*.5f,j==0?1.25f:.73f};
    probes[count++]={p,f==0?.92f:.74f};
    if(j==2)probes[count++]={p+last*.74f,.66f};
    prev=p;
   }
  }
 }
 float support(const GripFit& fit)const{
  float lift=0;
  for(int i=0;i<count;i++){
   auto [p,r]=probes[i];
   p=fit.local(p);
   if(std::abs(p.x)>12.5f+r||p.y<-.5f-r||p.y>16.5f+r)continue;
   lift=std::max(lift,p.z+fit.lift+r+1.27f);
  }
  return lift;
 }
 bool intersects(const GripFit& fit,const Pages& paper)const{
  for(int i=0;i<count;i++){
   auto [p,r]=probes[i];p=fit.local(p);
   if(p.y<-.5f-r||p.y>16.5f+r)continue;
   auto slab=[&](float c,float s,float lo,float hi,float bottom,float top){
    float x=c*p.x-s*p.z,z=s*p.x+c*p.z;
    return scene::distance({x,p.y,z},{std::clamp(x,lo,hi),std::clamp(p.y,-.5f,16.5f),std::clamp(z,bottom,top)})<r;
   };
   if(slab(1,0,0,12.5f,-1.22f,.05f)||slab(paper.coverC,paper.coverS,-12.5f,0,-1.22f,.05f)||
      (paper.turning&&slab(paper.leafC,paper.leafS,.15f,12.f,.06f,.08f)))return true;
  }
  return false;
 }
};
inline GripFit fitBook(const HandShape& grip,const HandShape& freeHand,float pivot,const Pages& paper){
 // A support height for a flat spread alone cannot certify clearance of
 // the angled cover or a moving leaf. Check both hands at the final pose.
 auto clear=[&](GripFit& fit){
  fit.lift=std::min(7.f,grip.support(fit));
  if(freeHand.intersects(fit,paper)){
   float other=freeHand.support(fit);
   if(other<=fit.lift||other>fit.lift+1.5f||other>7.f)return false;
   fit.lift=other;
   if(freeHand.intersects(fit,paper))return false;
  }
  return !grip.intersects(fit,paper);
 };
 GripFit rest{};
 if(clear(rest))return rest;
 // Order by the displacement of the far edge. Keep the grip still when
 // possible. Never chase an unreachable hand through the middle of a page.
 for(int step=1;step<=16;step++){
  float angle=.01f*step;
  float c=std::cos(angle),s=std::sin(angle);
  for(float side:{s,-s}){
   GripFit tilt{pivot,0,0,c,side};
   if(clear(tilt))return tilt;
  }
  GripFit shift{0,std::copysign(.25f*step,pivot)};
  if(clear(shift))return shift;
 }
 // A curling thumb can cross the bottom corner while other fingers straddle
 // the cover. Keep the palm against the spread and let the edge rise along
 // the fingers. Search from small corrections outward. Neither axis alone
 // clears every angled approach, particularly during a turn.
 for(int step=1;step<=8;step++){
  float angle=.02f*step;
  float c=std::cos(angle),s=std::sin(angle);
  float x=std::copysign(.5f*step,pivot),y=.25f*step;
  for(float height:{y,0.f,-y}){
   GripFit corner{pivot,0,0,1,0,height};
   if(height!=0&&clear(corner))return corner;
   corner.slide=x;
   if(height!=0&&clear(corner))return corner;
   for(float side:{s,-s}){
    GripFit swivel{pivot,x,0,c,side,height};
    if(clear(swivel))return swivel;
    swivel.slide=x*.5f;
    if(clear(swivel))return swivel;
    swivel.slide=0;
    if(height!=0&&clear(swivel))return swivel;
   }
  }
 }
 return {0,0,std::min(7.f,grip.support({}))};
}
inline bool publish(void* root,void* rig,const State& state,uint64_t now){
 auto book=scene::find(root,"FC_ControlsBook");if(!book)return false;
 auto hand=scene::find(rig,state.hand?"Bip01 R Hand":"Bip01 L Hand");if(!hand)return false;
 // Same completed native pose as the visible hand. The palm's authored +Y
 // faces the pages, +X follows the fingers, and +Z runs across the book.
 auto h=scene::world(hand);scene::Transform held{};held.scale=h.scale;
 // Both native palms face +Y. Only their radial/pinky layout is mirrored;
 // flipping the right palm normal put the cover behind/through the fingers.
 for(int row=0;row<3;row++){held.r[row][0]=h.r[row][2];held.r[row][1]=h.r[row][0];held.r[row][2]=h.r[row][1];}
 // Right thumb sits on the radial edge, outside the printed page. Matching
 // the left offset numerically buried it through the right-hand page surface.
 float across=state.hand?-9.f:5.f;
 held.p=scene::palm(rig,state.hand)+scene::rotate(held,{across,-6,1.6f})*h.scale;

 auto left=scene::find(book,"FCBook_LeftCover");
 float opening=std::clamp(float(now-state.opened)/500.f,0.f,1.f);opening=opening*opening*(3-2*opening);
 if(!(h.scale>.001f))return false;
 const float angle=3.14159265f*(1-opening)+.24f*opening;
 float progress=state.progress(now);progress=progress*progress*(3-2*progress);
 const float turn=(-3.14159265f+.24f)*(state.direction>0?progress:1-progress);
 HandShape hands[2];
 for(int i=0;i<2;i++)hands[i].build(rig,i,held);
 const Pages paper(angle,turn,state.direction!=0);
 const auto fit=fitBook(hands[state.hand],hands[1-state.hand],-across,paper);
 fit.apply(held);
 if(!scene::setWorld(book,held))return false;
 contacts.lift=fit.lift;
 for(int i=0;i<2;i++){
  if(hands[i].joints!=15)++contacts.missing;
  if(hands[i].intersects({},paper))++contacts.initial[i];
  if(hands[i].intersects(fit,paper))++contacts.overlap[i];
 }
 ++contacts.frames;if(state.direction)++contacts.turns;
 rotateY(left,angle);
 int l=state.page*2,r=l+1;
 if(state.direction>0)l=state.from*2;
 if(state.direction<0)r=state.from*2+1;
 for(int i=0;i<12;i++){char n[32];sprintf_s(n,"FCBook_Page%d",i);show(scene::find(book,n),i==l||i==r);}
 for(int i=0;i<5;i++){
  char n[32];sprintf_s(n,"FCBook_Turn%d",i);auto leaf=scene::find(book,n);
  bool visible=state.direction&&i==std::min(state.page,state.from);show(leaf,visible);
  if(visible)rotateY(leaf,turn);
 }
 scene::update(book);return true;
}
}
