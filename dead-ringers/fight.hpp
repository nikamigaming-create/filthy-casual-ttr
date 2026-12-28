#pragma once
#include <cmath>
#include <algorithm>
#include "../scene_adapter.hpp"
// The rules of a pit fight, in game units (70 to a metre) and seconds. No game
// calls in here: tests/dead-ringers.cpp plays whole bouts without the game.
namespace ringers {
using scene::Vec;using scene::distance;using scene::cross;
inline float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float length(Vec a){return distance(a,{});}
inline Vec unit(Vec a,Vec other={0,1,0}){float n=length(a);return n>.0001f?a*(1/n):other;}
inline Vec mix(Vec a,Vec b,float t){return a+(b-a)*t;}
inline float ease(float t){t=std::clamp(t,0.f,1.f);return t*t*(3-2*t);}
// Right, forward and up for somebody who looks along (x,y).
struct Facing {
 float x=0,y=1;
 Vec out(Vec v)const{return {y*v.x+x*v.y,-x*v.x+y*v.y,v.z};}
 Vec in(Vec v)const{return {y*v.x-x*v.y,x*v.x+y*v.y,v.z};}
};
enum Part {Head,Torso,ArmL,ArmR,Parts};
enum class Hit {None,Clean,Blocked};
constexpr float Toughness[Parts]={104,240,100,100};
// Fighters keep to their own end of the ring, like the tin toys: from side to side, a short step in, and always facing
// the other end. Nobody circles, so nobody's cord gets crossed.
constexpr float Track=78,Step=24,Turn=.55f;
// The line they fight along is turned from the line between the cages, so that a pilot looks past the shoulder of their
// own fighter at the other one. In this frame x is the side to side of the tracks and y runs from south to north.
constexpr Facing Ring{.573576f,.819152f};
struct Spring {
 Vec at{},speed{};
 void step(float dt,float stiff=120,float damp=13){
  // Small steps, so that a slow frame cannot make it ring.
  for(int n=std::max(1,int(std::ceil(dt/.008f))),i=0;i<n;i++){float h=dt/n;speed=speed+(at*-stiff-speed*damp)*h;at=at+speed*h;}
 }
};
struct Foot {Vec on{},from{},to{};float t=1;};
struct Fighter {
 Vec pos{};Facing look{};
 float health[Parts]={Toughness[0],Toughness[1],Toughness[2],Toughness[3]};
 bool out=false;
 Vec hand[2]={{-8,18,2},{8,14,2}};  // from the middle of the shoulders, in the fighter's own directions
 Vec lean{};                        // how far the shoulders are off the hips: right, forward, up
 Vec walk{};                        // wanted speed: right, forward
 float stun=0,heat=0,open=0;            // open: for how long the arms are too tired to stop anything
 Spring head,body;                  // what a punch does to them, own directions: degrees, and units at the shoulders
 float corner=0;                    // which end of the ring is theirs: -1 the south, 1 the north
 Vec stance[2]={{-10,12,0},{11,-11,0}};Foot foot[2];
 float reach=40;                    // from shoulder to fist
 float room=26;                     // how much of the ring a body takes up in front of its feet
 float weight=1;                    // behind this punch: a hundred slaps do not make a hook
 float whirl=0,hop=0;               // a body spun round at the waist, in degrees, and jumping for joy
 Vec chest{},chin{};                // in the world, as last seen
 Vec fist[2]{},before[2]{};bool seen=false;float rest[2]={};
 float age=0;int thrown=0,landed=0;
};
// Where the parts are in the world, as posed this frame.
struct Shape {
 Vec head,neck,hips,shoulder[2],elbow[2],wrist[2];
 float size=1,face=1,guard=6.2f;    // 1 is a person; a brahmin has more face to hit than most, and gloves hide more of it
 Vec knuckles(int h)const{return wrist[h]+unit(wrist[h]-elbow[h])*(6*size);}
 Vec chest()const{return (shoulder[0]+shoulder[1])*.5f;}
};

inline float nearSegment(Vec a,Vec b,Vec c,Vec d,float* along=nullptr){
 // Shortest way between a fist's path and a bone.
 Vec u=b-a,v=d-c,w=a-c;float A=dot(u,u),B=dot(u,v),C=dot(v,v),D=dot(u,w),E=dot(v,w),den=A*C-B*B,s=0,t=0;
 if(A>1e-6f&&den>1e-6f)s=std::clamp((B*E-C*D)/den,0.f,1.f);
 t=C>1e-6f?std::clamp((B*s+E)/C,0.f,1.f):0;
 if(A>1e-6f)s=std::clamp((B*t-D)/A,0.f,1.f);
 if(along)*along=s;
 return distance(a+u*s,c+v*t);
}
struct Blow {Hit hit=Hit::None;Part part=Torso;float speed=0,damage=0;Vec at{},way{};int hand=0;bool pop=false,finish=false;};
// The first thing a fist meets on its way. A forearm that is up stops it.
inline Blow strike(Fighter& a,Fighter& b,const Shape& to,int h,float dt){
 Blow r;r.hand=h;a.rest[h]=std::max(0.f,a.rest[h]-dt);
 if(!a.seen||a.out||b.out||dt<=0)return r;
 // Long arms move faster for the same punch, so speed counts by the arm.
 Vec from=a.before[h],now=a.fist[h],move=now-from;r.speed=length(move)/dt*(40/a.reach);
 if(r.speed>2600||r.speed<95||a.rest[h]>0)return r;
 Vec at=unit(b.pos-a.pos);if(dot(unit(move),at)<.05f&&move.z<=0)return r;   // pulling back does not count
 float best=2,s=0;
 if(b.open<=0)for(int k=0;k<2;k++)if(to.wrist[k].z>to.hips.z+9*to.size&&nearSegment(from,now,to.elbow[k],to.knuckles(k),&s)<to.guard*to.size&&s<best){best=s;r.hit=Hit::Blocked;r.part=k?ArmR:ArmL;}
 if(nearSegment(from,now,to.neck,to.head+Vec{0,0,3},&s)<11.5f*to.size*to.face&&s<best-.02f){best=s;r.hit=Hit::Clean;r.part=Head;}
 if(nearSegment(from,now,to.hips,to.neck-Vec{0,0,6},&s)<14.f*to.size&&s<best-.02f){best=s;r.hit=Hit::Clean;r.part=Torso;}
 if(r.hit==Hit::None)return r;
 r.at=from+move*best;r.way=unit(move);
 float force=std::min(r.speed,560.f)/300;   // 1 is a solid four metres a second
 r.damage=(r.part==Head?9.5f:8.5f)*a.weight*std::pow(force,1.35f)*(r.hit==Hit::Blocked?.55f:1.f)*(b.stun>0?1.35f:1.f)*(1+std::max(0.f,b.age-45)/30);   // Late in a bout everything tells.
 bool rising=r.way.z>.55f;if(rising&&r.part==Head)r.damage*=1.45f;
 a.rest[h]=.22f;a.landed++;
 // Arms stay on. What a guard stops still tells on whoever is behind it, but it never finishes anybody.
 if(r.hit==Hit::Blocked){b.heat+=r.damage;if(b.heat>7){b.heat=0;b.open=1.1f;b.stun=std::max(b.stun,b.open);}}      // Tired arms drop, and stop nothing.
 if(r.hit==Hit::Blocked)b.health[Torso]=std::max(1.f,b.health[Torso]-r.damage*.12f);else b.health[r.part]-=r.damage;
 Vec own=b.look.in(r.way)*force;
 if(r.hit==Hit::Clean){
  if(r.part==Head){b.head.speed=b.head.speed+own*210;b.body.speed=b.body.speed+own*40;}
  else b.body.speed=b.body.speed+own*85;
  if(force>1.25f)b.stun=std::max(b.stun,.24f*force);
 }else b.body.speed=b.body.speed+own*16;
 // A hard straight takes the head clean off. Anything else sends it up first.
 if(b.health[r.part]<=0){b.out=r.finish=true;r.pop=r.part==Head&&(r.way.z>.16f||r.speed<520);}
 return r;
}
// Feet stay where they stand until the body has left them behind, then they step.
inline void walk(Fighter& f,const Fighter& other,float dt){
 const Vec way=Ring.in(other.pos-f.pos);if(!f.corner)f.corner=way.y>0?-1.f:1.f;
 if(!f.out){const float a=std::clamp(std::atan2(way.x,std::max(1.f,-f.corner*way.y)),-Turn,Turn);const Vec look=Ring.out({std::sin(a),-f.corner*std::cos(a),0});f.look={look.x,look.y};}
 float slow=f.stun>0?.25f:1.f;f.age+=dt;f.stun=std::max(0.f,f.stun-dt);f.heat=std::max(0.f,f.heat-dt*1.4f);f.open=std::max(0.f,f.open-dt);
 Vec go=f.look.out({f.walk.x,f.walk.y,0})*slow;
 if(!f.out){
  // Nobody can back out of the other one's reach for good: as far as one steps back, the other may step up.
  const float line=(f.room+other.room)*.5f,front=std::max(8.f,std::min(line,2*line-std::abs(Ring.in(other.pos).y)));Vec at=Ring.in(f.pos+go*dt);
  at.x=std::clamp(at.x,-Track,Track);at.y=f.corner*std::clamp(f.corner*at.y,front,line+Step);f.pos=Ring.out(at);
 }
 f.head.step(dt);f.body.step(dt,90,12);
 for(int i=0;i<2;i++){
  auto& q=f.foot[i];Vec home=f.pos+f.look.out(f.stance[i])+go*.10f,away=f.pos+f.look.out(f.stance[1-i])+go*.10f;
  if(!f.seen){q.on=home;q.t=1;}
  else if(q.t<1){q.t=std::min(1.f,q.t+dt/.17f);q.to=mix(q.to,home,.25f);q.on=mix(q.from,q.to,ease(q.t));q.on.z=5.f*std::sin(3.14159f*q.t);if(q.t>=1)q.on.z=0;}
  else if(f.foot[1-i].t>=1&&distance(q.on,home)>8.5f&&distance(q.on,home)>=distance(f.foot[1-i].on,away)-1){q.from=q.on;q.to=home;q.t=0;}
 }
}
inline void remember(Fighter& f,Vec left,Vec right,const Shape& s){
 f.chest=s.chest();f.chin=s.head;
 f.before[0]=f.seen?f.fist[0]:left;f.before[1]=f.seen?f.fist[1]:right;f.fist[0]=left;f.fist[1]=right;f.seen=true;
}
// What a body does best, and nobody taught it to.
enum class Style {Boxer,Windmill,Spin,Slam,Flurry};
inline float showWeight(Style s){switch(s){case Style::Windmill:return .30f;case Style::Spin:return .6f;case Style::Flurry:return .22f;default:return 1;}}
inline float showTime(Style s){switch(s){case Style::Windmill:return 1.9f;case Style::Spin:return 1.5f;case Style::Slam:return 1.05f;default:return 1.5f;}}
// Where hand h is, u of the way through. Every show begins and ends in the guard.
inline Vec show(Style style,int h,float u,Vec guard,float reach){
 constexpr float Round=6.2831853f;const float s=h?1.f:-1.f;Vec v=guard;
 switch(style){
  case Style::Windmill:{float a=-Round*4*u+h*Round*.5f;v={s*reach*.14f,reach*(.46f+.5f*std::cos(a)),reach*(.16f+.62f*std::sin(a))};break;}
  case Style::Spin:{float a=Round*2*ease(u);v={s*reach*.97f*std::cos(a),s*reach*.97f*std::sin(a),reach*.10f};break;}
  case Style::Slam:{float k=std::clamp((u-.45f)/.18f,0.f,1.f);v=mix({s*reach*.16f,reach*.05f,reach*.96f},{s*reach*.08f,reach*.90f,reach*-.10f},k*k);break;}
  case Style::Flurry:v={s*reach*.08f,reach*(.62f+.37f*std::sin(Round*7*u+h*Round*.5f)),reach*.10f};break;
  default:break;
 }
 return mix(guard,v,ease(std::min(u,1-u)/.12f));
}
// Won it. Both arms up and jump about.
inline void celebrate(Fighter& f,float reach,float time,float dt){
 f.walk={};f.hop=reach*.22f*std::abs(std::sin(time*6.5f));f.lean=mix(f.lean,{std::sin(time*3.2f)*7,-3,0},1-std::exp(-dt*7));
 for(int h=0;h<2;h++)f.hand[h]=mix(f.hand[h],Vec{(h?1.f:-1.f)*reach*.45f,reach*.10f,reach*(.70f+.22f*std::sin(time*13+h*3))},1-std::exp(-dt*9));
}
// The other pilot. A blow is a path for one hand; everything else is guard, distance and nerve.
struct Bot {
 enum Move {Guard,Jab,Cross,Hook,Uppercut,Body,Haymaker,Show};
 Style style=Style::Boxer;Move move=Guard;int hand=0;float t=0,wait=1.2f,skill=.5f,sway=0,side=1,turn=0;unsigned seed=7;
 float roll(){seed=seed*1664525u+1013904223u;return float(seed>>8)/16777216.f;}
 float time(Move m)const{switch(m){case Jab:return .36f;case Cross:return .46f;case Hook:return .56f;case Uppercut:return .62f;case Body:return .52f;case Haymaker:return .98f;case Show:return showTime(style);default:return 1;}}
 // Out, through and back. u runs from 0 to 1, landing at about .5.
 static Vec path(Move m,int h,float u,Vec guard,float reach){
  float s=h?1.f:-1.f;auto p=[&](float x,float y,float z){return Vec{s*x*reach,y*reach,z*reach};};
  Vec load=guard,hit=guard;float cock=.18f;
  switch(m){
   case Jab:hit=p(-.02f,.99f,.10f);load=guard+Vec{0,-2,0};cock=.08f;break;
   case Cross:hit=p(-.08f,1.0f,.10f);load=guard+Vec{s*2,-7,-1};break;
   case Hook:hit=p(-.22f,.78f,.12f);load=p(.62f,.28f,.02f);cock=.32f;break;
   case Uppercut:hit=p(-.10f,.68f,.34f);load=p(.12f,.30f,-.62f);cock=.36f;break;
   case Body:hit=p(-.10f,.86f,-.44f);load=guard+Vec{s*3,-5,-9};cock=.24f;break;
   case Haymaker:hit=p(-.26f,.84f,.12f);load=p(.80f,-.34f,.26f);cock=.46f;break;
   default:return guard;
  }
  if(u<cock)return mix(guard,load,ease(u/cock));
  float strike=(u-cock)/std::max(.05f,.60f-cock);
  if(strike<1){float k=strike*strike*(1.6f-.6f*strike);Vec v=mix(load,hit,k);if(m==Hook||m==Haymaker)v.x+=s*reach*.34f*std::sin(3.14159f*strike);return v;}
  return mix(hit,guard,ease((u-.60f)/.40f));
 }
 void think(Fighter& me,const Fighter& you,float reach,float dt){
  sway+=dt;turn-=dt;if(turn<=0){turn=1.4f+roll()*2;side=roll()<.5f?-1.f:1.f;}
  // From my shoulders to your chin is what a punch has to cover, however either of us is built.
  const float k=reach/40;const Vec from=me.seen?me.chest:me.pos,to=you.seen?you.chin:you.pos;
  const float across=Ring.in(me.pos-you.pos).x*me.corner;      // how far the other one is to my right
  float gap=distance({from.x,from.y,0},{to.x,to.y,0});const float higher=me.seen&&you.seen?to.z-from.z-11:0,above=std::clamp(higher,-.9f*reach,.9f*reach);
  const float level=std::sqrt(reach*reach-above*above);         // an arm that goes up or down does not go as far ahead
  bool danger=false;for(int h=0;h<2;h++)if(you.seen&&distance(you.fist[h],you.before[h])>dt*230)danger=true;
  Vec up[2]={Vec{-6.5f,15.f,4.f+std::sin(sway*3.1f)}*k,Vec{6.5f,12.5f,3.f+std::sin(sway*3.1f+1)}*k};
  if(danger&&skill>.35f&&move==Guard){up[0]=up[0]+Vec{2,-2,4}*k;up[1]=up[1]+Vec{-2,0,4}*k;}
  if(me.stun>0){up[0]=up[0]+Vec{-5,-5,-9}*k;up[1]=up[1]+Vec{5,-3,-11}*k;if(move!=Guard&&t<.3f){move=Guard;wait=.3f;}}
  if(move==Guard){
   wait-=dt;
   if(wait<=0&&me.stun<=0&&gap<reach+24&&std::abs(across)<16&&!you.out){
    float r=roll();if(you.health[Head]<34&&roll()<.6f)r=.85f;move=r<.34f?Jab:r<.54f?Cross:r<.70f?Hook:r<.82f?Body:r<.93f?Uppercut:Haymaker;
    if(style!=Style::Boxer&&roll()<.34f)move=Show;
    hand=move==Jab?0:move==Cross||move==Haymaker?1:roll()<.5f;t=0;me.thrown++;
   }
  }else{t+=dt/time(move)*(.82f+.35f*skill);if(t>=1){move=Guard;wait=(1-skill)*.75f+roll()*.55f;if(roll()<.45f*skill)wait=.05f;}}
  me.weight=move==Show?showWeight(style):1;me.whirl=move==Show&&style==Style::Spin?720*ease(t):0;
  for(int h=0;h<2;h++){
   const bool busy=move==Show||(move!=Guard&&h==hand);Vec want=move==Show?show(style,h,t,up[h],reach):busy?path(move,h,t,up[h],reach):up[h];
   if(busy)want.z+=above*std::clamp(want.y/reach,0.f,1.f);
   me.hand[h]=mix(me.hand[h],want,busy?1.f:1-std::exp(-dt*14));
  }
  float in=move!=Guard?std::sin(3.14159f*std::min(1.f,t*1.2f)):0;
  Vec lean{std::sin(sway*1.7f)*3+(danger?side*5*skill:0),3+in*7,-2+std::sin(sway*3.4f)*1.2f-(move==Body||move==Uppercut?in*7:0)-std::clamp(-higher-.4f*reach,0.f,20.f)};     // down to the small ones
  me.lean=mix(me.lean,lean,1-std::exp(-dt*9));
  float best=level+(move==Show?0.f:6.f),push=std::clamp((gap-best)*2.6f,-60.f,75.f);
  // Side to side on guard, and in line for a punch.
  me.walk=mix(me.walk,{(move==Guard?side*46.f*(.4f+skill):0.f)+std::clamp(across*4.5f,-85.f,85.f),push,0},1-std::exp(-dt*9));
 }
};
// The player's own body, turned into what their fighter does.
struct Pilot {
 Vec neutral{};bool set=false;Facing look{};float size=1;
 void read(Fighter& me,Vec eye,const Vec hands[2],float reach,float dt,float strideX=0,float strideY=0){
  if(!set){neutral=eye;set=true;}
  Vec off=look.in(eye-neutral);Vec chest=eye-Vec{0,0,13.5f*size};
  for(int h=0;h<2;h++){Vec d=look.in(hands[h]-chest)*(reach/(40.f*size));float n=length(d);if(n>reach*1.02f)d=d*(reach*1.02f/n);me.hand[h]=d;}
  me.lean=mix(me.lean,{std::clamp(off.x,-20.f,20.f),std::clamp(off.y,-16.f,20.f),std::clamp(off.z,-26.f,4.f)},1-std::exp(-dt*24));
  // Lean in and your fighter walks in. The first eight centimetres are yours.
  auto past=[](float v,float dead){return std::abs(v)>dead?v-(v>0?dead:-dead):0.f;};
  me.walk={std::clamp(past(off.x,6.5f)*8+strideX*85,-85.f,85.f),std::clamp(past(off.y,5.5f)*9+strideY*95,-90.f,95.f),0};
 }
};
}
