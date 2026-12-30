#pragma once
#include <cmath>
#include <algorithm>
#include "dimensions.hpp"

// Game-space geometry. The handle is at the origin. Local +Y is the shaft's
// forward axis, +Z is the upper limb, so player view angles are never an aim.
namespace archery {
using scene::Vec;
using scene::Transform;
using scene::rotate;
using scene::distance;
using scene::cross;
inline constexpr Vec X{1,0,0},Y{0,1,0},Z{0,0,1};
inline float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float norm(Vec a){return std::sqrt(dot(a,a));}
inline Vec unit(Vec a,Vec fallback=Y){float n=norm(a);return n>.0001f&&std::isfinite(n)?a*(1/n):fallback;}
inline bool valid(Vec a){return std::isfinite(a.x)&&std::isfinite(a.y)&&std::isfinite(a.z);}
inline float sat(float n){return std::clamp(n,0.f,1.f);}
inline Transform basis(Vec p,Vec x,Vec y,Vec z,float s=1.f){
 return {{{x.x,y.x,z.x},{x.y,y.y,z.y},{x.z,y.z,z.z}},p,s};
}
inline Transform look(Vec p,Vec v,Vec up){
 auto f=unit(v);
 auto x=unit(cross(f,up),unit(cross(f,std::abs(f.z)>.95f?Y:Z),X));
 return basis(p,x,f,cross(x,f));
}
inline Vec socket(const Transform& b,float y,float z=0,float x=0){return b.p+rotate(b,{x,y,z});}
inline Vec point(const Profile& w,float sign,Station a){
 return w.bolt()?Vec{sign*a.span,a.forward,w.shelf}:Vec{0,a.forward,sign*a.span};
}
inline Transform segment(Vec p,Vec q,bool horizontal,float scale=1){
 auto z=unit(q-p);
 auto x=horizontal?Z:X;
 return basis(p,x,cross(z,x),z,scale);
}
// A finite chain of rigid laminations. Bending accumulates toward the tips.
// Solve the angle per arm instead of stretching a mesh through the hand.
inline Vec curve(const Profile& w,float sign,float flex,Transform* pieces=nullptr){
 auto p=point(w,sign,w.points[0]);
 for(int i=1;i<w.n;++i){
  float ds=w.points[i].span-w.points[i-1].span,dy=w.points[i].forward-w.points[i-1].forward;
  float t=flex*(.27f+.73f*float(i)/(w.n-1));
  auto q=p+point(w,sign,{ds*std::cos(t)+dy*std::sin(t),dy*std::cos(t)-ds*std::sin(t)})-(w.bolt()?Z*w.shelf:Vec{});
  if(pieces)pieces[i-1]=segment(p,q,w.bolt());
  p=q;
 }
 return p;
}
struct Arm {
 Transform pieces[7]{},cord{};
 Vec tip{};
 float length=0;
 void solve(const Profile& w,float sign,float y){
  auto end=Vec{0,y,w.shelf};
  const float rest=distance(point(w,sign,w.points[w.n-1]),{0,w.rest(),w.shelf});
  float a=0,b=1.85f;
  if(y>=w.rest()-.002f)b=0;
  else for(int n=0;n<12;n++){
   float k=(a+b)*.5f;
   if(distance(curve(w,sign,k),end)>rest)a=k;else b=k;
  }
  tip=curve(w,sign,(a+b)*.5f,pieces);
  length=distance(tip,end);
  cord=segment(tip,end,w.bolt(),length/rest);
 }
};
inline bool atLine(Vec p){return std::abs(p.x-line.x)<106&&p.y>=line.y-96&&p.y<=line.y+49&&std::abs(p.z-line.z)<48;}
inline bool nearRange(Vec p){return distance(p,line)<2600;}
enum Step { Wait, Empty, InHand, Drawing, Spanning, Caught, BoltInHand, Loaded };
inline constexpr const char* names[]{"neutral","ready","arrow","drawing","pulling","latched","bolt","loaded"};
enum Event { Quiet, Pickup, Nock, Pull, Click, Seat, Cancel, Release, Dry, Tension, Support };
struct Sample {
 Transform wrist[2]{};
 Vec hip{},shoulder{},pinch{};
 float grip=0,trigger=0;
 bool tracked=false,ammo=false;
 unsigned ms=0;
};
struct Launch {
 Vec point{},dir{},up{};
 float speed=0,damage=0,power=0;
 int item=-1,ammo=-1;
 bool practice=false;
};
struct Rig {
 Transform frame{},shaft{};
 // The aim while the fingers were still shut. By the time they have opened
 // far enough to count, the hand is already on its way past the ear.
 struct Aim {Transform shaft{};float charge=0,firm=0;unsigned at=0;bool set=false;} aim{};
 Step state=Wait;
 float string=0,charge=0;
 bool grip=false,trigger=false,brace=false;
 int index=-1;
 bool visible()const{return state==InHand||state==Drawing||state==BoltInHand||state==Loaded;}
 bool latched()const{return state==Caught||state==BoltInHand||state==Loaded;}
 void reset(int w=-1){
  *this=Rig{};
  index=w;
  if(index>=0)string=gear[index].rest();
 }
 static bool edge(float f,bool old){return f>(old?.32f:.60f);}
 void bowDraw(Vec pinch,const Profile& w){
  auto up=rotate(frame,Z);
  auto handForward=rotate(frame,Y);
  auto p=frame.p;
  auto drawDir=unit(p+up*w.shelf-pinch,handForward);
  float rawGap=distance(p+up*w.shelf,pinch);
  float rawCharge=sat((w.rest()-std::clamp(-rawGap,w.full,w.rest()))/(w.rest()-w.full));
  // Smoothly blend from the bow hand's natural aim into the two-hand draw line
  // over the first 22% of draw so nocking near the rest string never whips the bow.
  float t=sat(rawCharge/.22f);
  float blend=t*t*(3.f-2.f*t);
  auto f=unit(handForward*(1.f-blend)+drawDir*blend,handForward);
  // Re-evaluate the shelf after rolling the bow. It stays over the front
  // fist, with the serving resting between the two fingers of the rear hand.
  for(int i=0;i<3;++i){
   frame=look(p,f,up);
   drawDir=unit(socket(frame,0,w.shelf)-pinch,f);
   f=unit(handForward*(1.f-blend)+drawDir*blend,f);
  }
  float gap=distance(socket(frame,0,w.shelf),pinch);
  string=std::clamp(-gap,w.full,w.rest());
  charge=sat((w.rest()-string)/(w.rest()-w.full));
  shaft=frame;shaft.p=socket(frame,string,w.shelf);
 }
 void keepAim(const Sample& s){
  // An eased grip that stays put is the new normal. A hand that is opening is not.
  if(!aim.set||s.grip>=aim.firm*.92f||s.ms-aim.at>150)aim={shaft,charge,std::min(1.f,s.grip),s.ms,true};
 }
 Event shoot(Launch& l,int ammo){
  auto& w=gear[index];
  float d=w.bolt()?1:charge;
  auto& load=loads[ammo==4?0:ammo];
  l={socket(shaft,w.length),rotate(shaft,Y),rotate(shaft,Z),
      (ammo==4?1.f:load.speed)*w.speed*(.26f+.74f*std::sqrt(d)),
      ammo==4?0:w.damage*load.damage*(.17f+.83f*d),d,index,ammo,ammo==4};
  string=w.rest();charge=0;state=Empty;brace=false;
  return Release;
 }
 Event step(int wIndex,int hand,int ammo,const Sample& s,Launch& result){
  result={};
  if(wIndex!=index||!s.tracked||wIndex<0||ammo<0||ammo>4)reset(wIndex);
  if(index<0||!s.tracked||ammo<0||ammo>4)return Quiet;
  const auto& w=gear[index];
  frame=s.wrist[hand];
  auto& rear=s.wrist[1-hand];
  Vec p=s.pinch;
  bool grab=edge(s.grip,grip),fire=edge(s.trigger,trigger);
  bool down=grab&&!grip,loose=grip&&!grab,pressed=fire&&!trigger;
  grip=grab;trigger=fire;
  if(state==Wait){
   if(s.grip<.29f&&s.trigger<.29f)state=Empty;
   return Quiet;
  }
  auto rest=socket(frame,w.rest(),w.shelf);
  float toString=distance(p,rest);
  bool pick=distance(p,s.hip)<16.5f||distance(p,s.shoulder)<18.f;
  Event event=Quiet;
  if(visible()&&!s.ammo){
   state=w.bolt()?Caught:Empty;charge=w.bolt()?1.f:0.f;
   string=w.bolt()?w.full:w.rest();
   return Dry;
  }
  if(!w.bolt()){
   if(state==Empty&&down){
    if(pick){
     if(!s.ammo)return Dry;
     state=InHand;event=Pickup;
    }
   }
   if(state==InHand){
    shaft=look(p,rotate(rear,Y),rotate(rear,Z));
    if(loose){state=Empty;return Cancel;}
    if(toString<=10.f){state=Drawing;event=Nock;aim={};}
   }
   if(state==Drawing){
    float old=charge;
    bowDraw(p,w);
    if(pressed||distance(p,frame.p)>-w.full+24||
       dot(rotate(frame,Y),rotate(s.wrist[hand],Y))<-.20f){
     string=w.rest();charge=0;state=Empty;return Cancel;
    }
    if(loose){
     if(aim.set&&s.ms-aim.at<=400){shaft=aim.shaft;charge=aim.charge;}
     if(charge>=.16f)return shoot(result,ammo);
     string=w.rest();charge=0;state=Empty;return Cancel;
    }
    keepAim(s);
    if(old<.96f&&charge>=.96f)event=Tension;
   }
   return event;
  }
  if(state==Empty&&down&&toString<=11.f){
   state=Spanning;event=Pull;
  }
  if(state==Spanning){
   Vec local=scene::inverseRotate(frame,p-frame.p);
   if(std::abs(local.x)>15||std::abs(local.z-w.shelf)>15||local.y>w.rest()+14){
    charge=0;string=w.rest();state=Empty;return Cancel;
   }
   string=std::clamp(local.y,w.full,w.rest());
   charge=sat((w.rest()-string)/(w.rest()-w.full));
   if(string<w.full+3.f){
    string=w.full;charge=1;state=Caught;return Click;
   }
   if(loose){charge=0;string=w.rest();state=Empty;return Cancel;}
  }
  if(state==Caught&&down&&pick){
   if(!s.ammo)return Dry;
   state=BoltInHand;event=Pickup;
  }
  if(state==BoltInHand){
   shaft=look(p,rotate(rear,Y),rotate(rear,Z));
   if(distance(p,socket(frame,w.full+4,w.shelf))<10.7f){
    state=Loaded;event=Seat;
   }else if(loose){state=Caught;return Cancel;}
  }
  if(state==Loaded){
   if(!grip)brace=false;
   if(down&&distance(rear.p,socket(frame,17,w.shelf-5.4f))<11.4f){
    brace=true;event=Support;
   }
   if(brace){
    if(distance(frame.p,rear.p)>44||distance(frame.p,rear.p)<9)brace=false;
    else frame=look(frame.p,rear.p-frame.p+rotate(frame,Z)*(5.4f-w.shelf),rotate(frame,Z));
   }
   shaft=frame;shaft.p=socket(frame,w.full,w.shelf);
   if(pressed&&event!=Seat)return shoot(result,ammo);
  }else if(pressed&&event==Quiet)event=Dry;
  return event;
 }
};
struct Contact {
 int lane=-1,score=0;
 float t=2;
 Vec point{},offset{};
};
inline int rings(float fraction){
 if(!(fraction>=0&&fraction<=1))return 0;
 return fraction<=.2f?10:fraction<=.4f?8:fraction<=.6f?6:fraction<=.8f?4:2;
}
inline Vec face(int i,float time){
 Vec p=targets[i].face;
 if(targets[i].travel)p.x+=std::sin(time*1.15f)*targets[i].travel;
 return p;
}
// Swept front-face test. Interpolate target movement over this exact
// flight segment. Handles even a dropped frame that crosses several lanes.
inline Contact intersect(Vec a,Vec b,float begin,float end,unsigned available=15){
 Contact c{};
 if(!valid(a)||!valid(b)||b.y-a.y<.0001f)return c;
 for(int j=0;j<4;j++){
  if(!(available&(1u<<j)))continue;
  float t=(targets[j].face.y-a.y)/(b.y-a.y);
  if(!(t>=0&&t<=1)||t>=c.t)continue;
  auto p=a+(b-a)*t;
  auto d=p-face(j,begin+(end-begin)*t);
  auto r=std::sqrt(d.x*d.x+d.z*d.z);
  if(r<=targets[j].radius+2.42f)c={j,rings(r/targets[j].radius),t,p,d};
 }
 return c;
}
struct Round {
 int count=0,total=0,last=0,best=0,mask=0;
 struct Pin {int lane=-1;Vec offset{},direction{},up{};bool bolt=false;int load=0;} pins[6]{};
 void clear(){auto old=best;*this=Round{};best=old;}
 bool record(const Launch& l,Contact hit){
  if(count>=6)clear();
  int points=hit.lane>=0?hit.score:0;
  if(points)mask|=1<<hit.lane;
  pins[count++]={hit.lane,hit.offset,l.dir,l.up,gear[l.item].bolt(),l.ammo};
  last=points;total+=last;
  if(count==6)best=std::max(best,total);
  return count==6&&total>=48&&mask==15;
 }
};
inline constexpr int digits[10]{0x3f,0x06,0x5b,0x4f,0x66,0x6d,0x7d,0x07,0x7f,0x6f};
}
