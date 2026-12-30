#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <cstring>
#include "../dead-ringers/fight.hpp"
using namespace ringers;
static int bad=0;
static void check(bool ok,const char* what){if(!ok){++bad;printf("FAIL %s\n",what);}}
// A stick figure with the game's own proportions, posed the way the add-on poses one.
static Shape shape(const Fighter& f){
 Shape s;Vec hips=f.pos+Vec{0,0,66+f.lean.z*.7f}+f.look.out(f.body.at*.2f);s.hips=hips;
 Vec l=f.look.out({f.lean.x+f.body.at.x,f.lean.y+f.body.at.y,0});s.neck=hips+Vec{0,0,40}+l;s.head=s.neck+Vec{0,0,8}+f.look.out(f.head.at*.14f);
 for(int h=0;h<2;h++){s.shoulder[h]=s.neck+f.look.out({h?11.f:-11.f,0,-4});Vec goal=(s.shoulder[0]*(h?0.f:1.f)+s.shoulder[1]*(h?1.f:0.f));goal=s.neck+Vec{0,0,-4}+f.look.out(f.hand[h]);Vec d=goal-s.shoulder[h];float n=length(d);if(n>40)goal=s.shoulder[h]+d*(40/n);s.wrist[h]=goal;s.elbow[h]=mix(s.shoulder[h],goal,.5f)+Vec{0,0,-9};}
 return s;
}
struct Bout {Fighter a,b;Bot p,q;float time=0;int clean=0,blocked=0,heads=0,pops=0,winner=-1;float worst=0,deepest=1e9f;
 void run(float sa,float sb,unsigned seed,float dt){
  a.pos=Ring.out({0,-40,0});b.pos=Ring.out({0,40,0});p.skill=sa;q.skill=sb;p.seed=seed*2654435u+1;q.seed=seed*40503u+99;
  while(time<240&&winner<0){
   p.think(a,b,40,dt);q.think(b,a,40,dt);walk(a,b,dt);walk(b,a,dt);check(Ring.in(a.pos).y<0&&Ring.in(b.pos).y>0,"nobody crosses over");auto x=shape(a),y=shape(b);remember(a,x.wrist[0],x.wrist[1],x);remember(b,y.wrist[0],y.wrist[1],y);
   for(int h=0;h<2;h++){for(auto r:{strike(a,b,y,h,dt),strike(b,a,x,h,dt)}){if(r.hit==Hit::Clean)++clean;if(r.hit==Hit::Blocked)++blocked;if(r.finish){heads+=r.part==Head;pops+=r.pop;check(r.part==Head||r.part==Torso,"nobody loses an arm");}}}
   worst=std::max(worst,std::max(length(a.head.at),length(b.head.at)));deepest=std::min(deepest,distance(a.pos,b.pos));time+=dt;
   if(a.out||b.out)winner=a.out?1:0;
   check(std::isfinite(a.pos.x+b.pos.y+a.head.at.x+b.body.at.y),"finite");
  }
 }};
int main(){
 Facing f{.6f,.8f};Vec v{3,-4,5};check(distance(f.in(f.out(v)),v)<.001f,"directions undo each other");check(distance(f.out({0,1,0}),{.6f,.8f,0})<.001f,"forward");
 Facing north;check(distance(north.out({1,0,0}),{1,0,0})<.001f,"right is right");
 // One thrown fist: at the chin, at a raised arm, too slow, and pulled back.
 auto one=[&](Vec from,Vec to,bool guard,float dt,float open=0){Fighter a,b;b.open=open;a.pos={0,-40,0};b.pos={0,40,0};b.look={0,-1};b.seen=a.seen=true;b.hand[0]=guard?Vec{-3,20,11}:Vec{-14,0,-34};b.hand[1]=guard?Vec{3,20,11}:Vec{14,0,-34};auto s=shape(b);a.before[1]=from;a.fist[1]=to;return strike(a,b,s,1,dt);};
 auto s=shape([]{Fighter b;b.pos={0,40,0};b.look={0,-1};return b;}());
 auto r=one(s.head+Vec{0,-14,0},s.head+Vec{0,-2,0},false,1/90.f);check(r.hit==Hit::None||r.hit==Hit::Clean,"chin path");
 r=one(s.head+Vec{0,-16,0},s.head+Vec{0,-8,0},false,1/45.f);check(r.hit==Hit::Clean&&r.part==Head&&r.damage>5,"a straight right to the head lands");
 r=one(s.neck+Vec{0,-34,2},s.neck+Vec{0,-8,2},true,1/20.f);check(r.hit==Hit::Blocked,"a raised guard stops it");
 r=one(s.neck+Vec{0,-34,2},s.neck+Vec{0,-8,2},true,1/20.f,1);check(r.hit==Hit::Clean,"arms that are worn out stop nothing");
 r=one(s.head+Vec{0,-14,0},s.head+Vec{0,-13,0},false,1/45.f);check(r.hit==Hit::None,"a slow touch is nothing");
 r=one(s.head+Vec{0,-8,0},s.head+Vec{0,-20,0},false,1/45.f);check(r.hit==Hit::None,"pulling back is nothing");
 // The pilot's own arms arrive as their fighter's, at the fighter's size.
 {Fighter m;Pilot p;p.look={0,1};Vec eye{0,0,100};Vec hands[2]={{-10,40,86.5f},{0,50,86.5f}};p.read(m,eye,hands,44,.011f);check(std::abs(m.hand[0].y-44)<1&&length(m.hand[1])<45.f,"arm for arm");for(int i=0;i<60;i++)p.read(m,eye+Vec{0,14,0},hands,44,.011f);check(m.walk.y>40&&m.lean.y>12,"leaning in walks in");p.read(m,eye+Vec{0,2,0},hands,44,.011f);check(m.walk.y==0,"standing still stands still");}
 int wins=0,total=0;float seconds=0;int clean=0,blocked=0,heads=0,pops=0,draws=0;float shortest=1e9f,longest=0,snap=0;
 for(unsigned i=1;i<=300;i++){Bout b;b.run(.8f,.25f,i,1/90.f);if(b.winner<0)++draws;wins+=b.winner==0;++total;seconds+=b.time;clean+=b.clean;blocked+=b.blocked;heads+=b.heads;pops+=b.pops;shortest=std::min(shortest,b.time);longest=std::max(longest,b.time);snap=std::max(snap,b.worst);check(b.deepest>30,"they do not walk through each other");}
 printf("300 bouts: good bot wins %.0f%%, %.0f s on average (%.0f to %.0f), %.1f clean, %.1f blocked, %d heads off, %d of them up first, %d never ended, biggest head snap %.1f\n",wins*100.f/total,seconds/total,shortest,longest,float(clean)/total,float(blocked)/total,heads,pops,draws,snap);
 check(wins>total*.6f,"skill matters");check(snap>14&&snap<75,"heads snap back, and stay on until they are knocked off");check(draws==0,"every bout ends");check(heads>total*.5f&&heads<total,"most bouts end on a head");check(pops>total*.08f,"some of them pop");check(seconds/total>18&&seconds/total<120,"a bout lasts long enough to enjoy");
 // The same bout at 45 and 120 frames a second should be about the same fight.
 float t45=0,t120=0;for(unsigned i=1;i<=150;i++){Bout x,y;x.run(.5f,.5f,i,1/45.f);y.run(.5f,.5f,i,1/120.f);t45+=x.time;t120+=y.time;}printf("45 fps %.0f s, 120 fps %.0f s\n",t45/150,t120/150);check(std::abs(t45-t120)<.3f*t120,"frame rate does not decide");
 printf(bad?"%d FAILED\n":"all fine\n",bad);return bad!=0;
}
