#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <string>
#include "../scene_adapter.hpp"
#include "../archery/geometry.hpp"
#include "../archery/sellers.hpp"
using namespace archery;
static unsigned checks=0;
static float worst=0;
#define CHECK(v) do {++checks;if(!(v)){printf("FAIL at line %d -> %s\n",__LINE__,#v);exit(1);}}while(false)
static void close(float a,float b,float eps=.01f){
 if(std::abs(a-b)>=eps)printf("expected %.5f got %.5f\n",b,a);
 CHECK(std::abs(a-b)<eps);
}
static void hinges(){
 for(auto& w:gear)for(float s:{1.f,-1.f}){
  Arm a;a.solve(w,s,w.rest());float rest=a.length;
  for(int j=0;j<=100;++j){
   float y=w.rest()+(w.full-w.rest())*j*.01f;
   a.solve(w,s,y);
   close(a.length,rest,.015f);
   for(int k=0;k<w.n-1;k++){
    float l=distance(point(w,s,w.points[k]),point(w,s,w.points[k+1]));
    auto& t=a.pieces[k];
    auto b=k==w.n-2?a.tip:a.pieces[k+1].p;
    close(distance(t.p+rotate(t,Z)*l,b),0);
    close(dot(cross(rotate(t,X),rotate(t,Y)),rotate(t,Z)),1);
   }
   close(distance(a.tip+rotate(a.cord,Z)*(rest*a.cord.scale),{0,y,w.shelf}),0);
  }
 }
}
static void gestures(){
 for(int i=0;i<5;++i)for(int h:{0,1})for(int a=0;a<5;++a){
  Rig g;
  const auto& w=gear[i];
  Launch shot;
  Sample s{};
  s.tracked=true;s.ammo=true;
  s.wrist[h]=basis({0,43,0},X,Y,Z);
  s.wrist[1-h]=basis({0,0,0},X,Y,Z);
  s.hip={18,10,-29};s.shoulder={18,-6,7};
  auto step=[&](Vec p,float grip,float trigger=0){
   s.pinch=p;s.wrist[1-h].p=p;s.grip=grip;s.trigger=trigger;
   return g.step(i,h,a,s,shot);
  };
  auto rest=socket(s.wrist[h],w.rest(),w.shelf);
  auto full=socket(s.wrist[h],w.full,w.shelf);
  CHECK(step(s.hip,1)==Quiet&&g.state==Wait);
  CHECK(step(s.hip,0)==Quiet&&g.state==Empty);
  if(!w.bolt()){
   CHECK(step(rest,1)==Quiet&&g.state==Empty);
   CHECK(step(rest,0)==Quiet);
   s.ammo=false;CHECK(step(s.hip,1)==Dry&&!g.visible());
   s.ammo=true;step(s.hip,0);
   CHECK(step(s.hip,1)==Pickup);
   CHECK(step(rest,1)==Nock);
   CHECK(step(rest,0)==Cancel&&shot.item<0);
   step(s.hip,1);step(rest,1);step(full,1);
   CHECK(step(full,1,1)==Cancel);
   step(rest,0);
   step(s.shoulder,1);step(rest,1);step(full,1);
   s.tracked=false;CHECK(step(full,0)==Quiet&&shot.item<0);
   s.tracked=true;CHECK(step(full,0)==Quiet);
   for(int j=0;j<2;++j){
    CHECK(step(s.hip,1)==Pickup);
    CHECK(step(rest,1)==Nock);
    auto anchor=j?full:rest+(full-rest)*.5f;
    step(anchor,1);CHECK(g.visible());
    CHECK(step(anchor,0)==Release);
    close(shot.power,j?1.f:.5f);
    if(!j)CHECK(shot.speed<w.speed*loads[a==4?0:a].speed);
   }
   CHECK(dot(shot.dir,Y)>.999f);
  }else{
   CHECK(step(s.hip,1)==Quiet);step(s.hip,0);
   CHECK(step(rest,1)==Pull);
   CHECK(step(rest,0)==Cancel);
   CHECK(step(rest,1)==Pull);
   CHECK(step(full,1)==Click);
   step(full,0);
   CHECK(step(s.hip,1,1)==Pickup);
   CHECK(step(full,1,1)==Seat);
   CHECK(step(full,0,1)==Quiet);
   step(full,0,0);
   CHECK(step(socket(s.wrist[h],17),1)==Support);
   CHECK(step(socket(s.wrist[h],17),1,1)==Release);
  }
  CHECK(shot.item==i&&shot.ammo==a);
  CHECK(shot.practice==(a==4));
  close(shot.speed,w.speed*loads[a==4?0:a].speed);
  close(shot.damage,a==4?0:w.damage*loads[a].damage);
  CHECK(g.state==Empty&&!g.visible());
  CHECK(step(full,0,1)!=Release&&shot.item<0);
 }
}
// Fingers take about 75 ms to open, and the hand is already flying back past the ear by the time
// they have. The shot belongs to the aim that was held, not to the hand on its way out.
static void letGo(){
 for(int i=0;i<5;++i)if(!gear[i].bolt())for(int h:{0,1})for(float fps:{90.f,72.f,36.f,20.f})for(float at:{0.f,.3f,.7f}){
  Rig g;const auto& w=gear[i];Launch shot;Sample s{};s.tracked=s.ammo=true;
  const auto held=basis({0,43,0},X,Y,Z);const float side=h?-1.f:1.f;
  s.wrist[h]=held;s.wrist[1-h]=basis({0,0,0},X,Y,Z);s.hip={18,10,-29};s.shoulder={18,-6,7};
  float ms=1000;
  auto step=[&](Vec p,float grip){s.pinch=p;s.wrist[1-h].p=p;s.grip=grip;s.ms=unsigned(ms);ms+=1000/fps;return g.step(i,h,0,s,shot);};
  auto rest=socket(held,w.rest(),w.shelf),full=socket(held,w.full,w.shelf);
  step(s.hip,0);CHECK(step(s.hip,1)==Pickup);CHECK(step(rest,1)==Nock);
  for(int k=0;k<12;++k)step(full,1);
  const float opened=ms-at*1000/fps;Event e=Quiet;
  for(int k=0;k<60&&e!=Release;++k){
   const float t=(ms-opened)*.001f,fly=sat((t-.035f)/.21f),b=fly*fly*fly*(10+fly*(-15+6*fly));
   s.wrist[h].p=held.p+Vec{-side*.9f,0,-.9f}*sat((t-.02f)/.17f);
   e=step(full+Vec{side*7.4f,-8.f,.8f}*b,1-sat(t/.075f));
   CHECK(e!=Cancel);
  }
  CHECK(e==Release);
  const float off=std::acos(std::min(1.f,dot(shot.dir,Y)))*57.2958f;
  if(off>worst)worst=off;
  CHECK(shot.power>.97f);
  // Easing the grip while still holding must follow the hand, not remember an old aim.
  g=Rig{};shot={};s.wrist[h]=held;step(s.hip,0);step(s.hip,1);step(rest,1);for(int k=0;k<8;++k)step(full,1);
  s.wrist[h].p=held.p+X*6;for(int k=0;k<int(fps*.5f);++k)step(full,.7f);
  CHECK(step(full,0)==Release);close(shot.dir.x,unit(s.wrist[h].p+Z*w.shelf-full).x,.02f);
 }
 printf("Letting go moves the aim at most %.3f degrees.\n",worst);
 CHECK(worst<.05f);
}
static void range(){
 for(int j=0;j<4;++j){
  for(int k=0;k<=200;++k){
   float t=k*.10f;
   auto p=face(j,t);
   for(int ring=0;ring<=5;++ring){
    auto a=p+X*(targets[j].radius*(ring*.2f+.1f));
    auto hit=intersect(a-Y*100,a+Y*150,t-.04f,t+.06f);
    CHECK(hit.score==10-ring*2);
    if(ring<5)CHECK(hit.lane==j);
    CHECK(intersect(a+Y*100,a-Y*100,t-.1f,t+.1f).lane<0);
    CHECK(intersect(a-Y*100,a-Y*1,t-.1f,t+.1f).lane<0);
    CHECK(intersect(a-Y*100,a+Y*100,t-.1f,t+.1f,15^(1<<j)).lane<0);
   }
  }
 }
 CHECK(rings(0)==10&&rings(.2f)==10&&rings(1)==2&&rings(1.001f)==0);
 Round r;
 Launch l{};l.item=0;
 for(int j=0;j<6;++j)CHECK(!r.record(l,{0,10}));
 CHECK(r.total==60&&r.best==60&&r.mask==1);
 CHECK(!r.record(l,{}));
 CHECK(r.count==1&&!r.last&&!r.total);
 for(int j=0;j<5;++j)CHECK(r.record(l,{j%4,10})==(j==4));
 r.clear();CHECK(!r.total&&r.best==60);
 CHECK(atLine(line)&&!atLine(line+Y*350));
}
int main(){
 hinges();gestures();letGo();range();
 for(auto& a:sellers){
  CHECK(a.arrows>0&&a.bolts>0&&!(a.rack&8));
  for(auto& b:sellers)if(&a!=&b)CHECK(strcmp(a.mod,b.mod)||strcmp(a.id,b.id));
 }
 printf("Archery PASS %u checks, %u vendors including optional regions.\n",checks,unsigned(std::size(sellers)));
}
