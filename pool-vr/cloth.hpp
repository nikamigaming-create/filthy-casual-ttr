#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
#include "units.hpp"

// The same stroke is integrated by the preview, the AI and the in-game UDF.
// Table coordinates run 0..1000 by 0..500. One unit is 2.54 mm on a 9 ft table.
// Spin is represented by the translational velocity required for no slip.
// This is a centre-ball model. No lateral English or jumping is simulated.
namespace poolplan {
struct V {double x=0,y=0;};
inline V operator+(V a,V b){return {a.x+b.x,a.y+b.y};}
inline V operator-(V a,V b){return {a.x-b.x,a.y-b.y};}
inline V operator*(V a,double s){return {a.x*s,a.y*s};}
inline double dot(V a,V b){return a.x*b.x+a.y*b.y;}
inline double square(V v){return dot(v,v);}
inline double length(V a){return std::sqrt(square(a));}

struct Ball {V p{},v{};bool live=false,stirred=true;V roll{};};
struct Table : std::array<Ball,16> {
 // A normalized 9 ft playfield is useful for benchmarks. Actual match,
 // opponent and planner all take the real scale of the table root.
 double unitsPerMetre=poolunits::nineFoot;
 void sizeForWorld(double scale){
  const double units=poolunits::perMetre(scale);
  if(units>0.)unitsPerMetre=units;
 }
};
struct Result {
 Table end{};
 std::array<std::vector<V>,16> paths;
 std::array<int,16> pockets{};
 int firstHit=-1,banks=0,banksBeforeHit=0;
 V contact{};
};
// Information for rules, sound and art. A step can contain multiple contacts.
struct Contacts {
 V spinDistance[16]{};
 bool rail[16]{},crossedHead=false,cushionSound=false,overflow=false;
 int impactSound=0,firstGroup=0;
};

namespace cloth {
constexpr double diameter=24., restitution=.98,railRestitution=.60;
constexpr double eps=1.e-10;
inline bool active(const Ball& b){return b.live&&(square(b.v)>eps || square(b.roll)>eps);}
inline void advance(Ball& b,double time,double unitsPerMetre,V* spinTravel=nullptr){
 const double gravity=9.81*unitsPerMetre;
 const double slide=.21*gravity,roll=.016*gravity;
 // Friction acts opposite the contact patch velocity. With I=2mR^2/5,
 // the patch decelerates at 7/2 times the translational deceleration.
 const V slip=b.v-b.roll;
 const double u2=square(slip);
 if(u2>eps){
  const double u=std::sqrt(u2);
  const double until=u/(3.5*slide);
  const double dt=std::min(until,time);
  const auto change=slip*(slide*dt/u);
  b.p=b.p+(b.v-change*.5)*dt;
  if(spinTravel)*spinTravel=*spinTravel+(b.roll+change*1.25)*dt;
  b.v=b.v-change;
  b.roll=dt>=until?b.v:b.roll+change*2.5;
  time-=dt;
  if(time<=eps)return;
 }
 const double v2=square(b.v);
 if(v2<=eps){b.v=b.roll={};return;}
 const double speed=std::sqrt(v2);
 const double dt=std::min(time,speed/roll);
 const double factor=std::max(0.,1.-dt*roll/speed);
 const auto move=b.v*(dt*.5*(1.+factor));
 if(spinTravel)*spinTravel=*spinTravel+move;
 b.p=b.p+move;
 b.roll=b.v=b.v*factor;
}

inline int mouth(V p){
 for(int k=0;k<6;++k){
  V d=p-V{double(k%3)*504.,k<3?-10.:502.};
  if(square(d)<841.)return k;
 }
 if(p.x<0.||p.y<0.||p.x>1000.||p.y>500.)
  return (p.y>250.?3:0)+(p.x>750.?2:p.x>250.?1:0);
 return -1;
}

struct Hit {
 double fraction=1.;
 int i=-1,j=-1; // j >= 0 for a ball, -1 for an end rail, -2 for a long rail.
 V normal{};
};
inline void railHit(int i,V start,V motion,Hit& hit){
 for(int axis=0;axis<2;++axis){
  double delta=axis?motion.y:motion.x;
  if(std::abs(delta)<eps)continue;
  double boundary=delta>0?(axis?488.:988.):12.;
  double t=(boundary-(axis?start.y:start.x))/delta;
  if(t>hit.fraction)continue;
  // A ball in the throat may already be beyond the cushion. Do not
  // bounce it off an imaginary rail when it passes through the opening.
  t=std::max(0.,t);
  auto at=start+motion*t;
  bool solid=axis?(at.x>27.&&at.x<973.&&std::abs(at.x-504.)>30.):(at.y>27.&&at.y<473.);
  if(!solid)continue;
  double sign=delta>0?-1.:1.;
  hit={t,i,-1-axis,axis?V{0,sign}:V{sign,0}};
 }
}
inline void ballHit(int i,int j,V separation,V delta,Hit& hit){
 // Continuous relative sweep. An endpoint-only overlap test skips thin
 // cuts when the chord traversed inside the target is shorter than a tick.
 if(std::abs(separation.x)>diameter+std::abs(delta.x)||
    std::abs(separation.y)>diameter+std::abs(delta.y))return;
 const double approach=-dot(separation,delta);
 const double c=square(separation)-diameter*diameter;
 double t=0.;
 if(c>0.){
  if(approach<=0.)return;
  const double disc=approach*approach-square(delta)*c;
  if(disc<0.)return;
  t=c/(approach+std::sqrt(disc));
  if(t>hit.fraction)return;
 }else if(c>=-1e-6&&approach<=0.)return;
 auto gap=separation+delta*t;
 const double distance=length(gap);
 hit={t,i,j,distance<eps?V{1.,0.}:gap*(1./distance)};
}
inline void collect(Table& balls,Result* result,Contacts* events){
 for(int i=0;i<16;++i){
  auto& b=balls[i];
  if(!b.live||!b.stirred)continue;
  if(i==0&&events&&b.p.x>=250.&&(!result||result->firstHit<0))events->crossedHead=true;
  if(b.p.x>30.&&b.p.x<970.&&b.p.y>31.&&b.p.y<469.)continue;
  const int pocket=mouth(b.p);
  if(pocket<0)continue;
  b.live=false;b.v=b.roll={};
  if(result)result->pockets[i]=pocket;
  if(events&&!events->firstGroup&&i!=0&&i!=8)events->firstGroup=i<8?1:2;
 }
}
} // cloth

// Refine the straight chord's time of impact against the accelerated motion.
inline double contactTime(const Table& balls,const cloth::Hit& hit,double dt,const V& travel){
 double t=dt*hit.fraction;
 if(hit.i<0||t<=cloth::eps||t>=dt)return t;
 const auto& a=balls[hit.i];
 for(int k=0;k<3;++k){
  Ball b=a;cloth::advance(b,t,balls.unitsPerMetre);
  double gap=dot(b.p-(a.p+travel*hit.fraction),hit.normal);
  double rate=dot(b.v,hit.normal);
  if(hit.j>=0){
   auto other=balls[hit.j];cloth::advance(other,t,balls.unitsPerMetre);
   gap=dot(other.p-b.p,hit.normal)-cloth::diameter;
   rate=dot(other.v-b.v,hit.normal);
  }
  if(std::abs(gap)<1.e-8||rate>=-cloth::eps)break;
  t=std::clamp(t-gap/rate,0.,dt);
 }
 return t;
}

inline bool step(Table& balls,double dt,Result* result=nullptr,Contacts* events=nullptr){
 using namespace cloth;
 if(!(dt>0.)||!std::isfinite(dt))return false;
 double remaining=dt;
 int passes=0;
 while(remaining>eps){
  Hit hit;
  std::array<V,16> movement{};
  for(int i=0;i<16;++i){
   auto& b=balls[i];if(!active(b))continue;
   b.stirred=true;
   Ball end=b;advance(end,remaining,balls.unitsPerMetre);
   movement[i]=end.p-b.p;
   railHit(i,b.p,movement[i],hit);
  }
  for(int i=0;i<15;++i){
   auto& a=balls[i];if(!a.live)continue;
   for(int j=i+1;j<16;++j){
    auto& b=balls[j];
    if(b.live&&(a.stirred||b.stirred))
     ballHit(i,j,b.p-a.p,movement[j]-movement[i],hit);
   }
  }
  // Bound pathological stacks of coincident balls without skipping
  // forward past an unresolved impact or blocking the game thread.
  if(++passes>96){
   if(events)events->overflow=true;
   break;
  }
  const double part=hit.i<0?remaining:contactTime(balls,hit,remaining,movement[hit.i]);
  if(part>0.){
   for(int i=0;i<16;++i)if(active(balls[i]))
    advance(balls[i],part,balls.unitsPerMetre,events?&events->spinDistance[i]:nullptr);
   remaining-=part;
  }
  collect(balls,result,events);
  if(hit.i<0)break;
  auto& a=balls[hit.i];if(!a.live)continue;
  if(hit.j<0){
   const double normal=dot(a.v,hit.normal);
   if(normal>=0.)break;
   if(hit.j==-1)a.p.x=hit.normal.x>0.?12.:988.;
   else a.p.y=hit.normal.y>0.?12.:488.;
   const bool sliding=square(a.v-a.roll)>eps;
   a.v=a.v-hit.normal*((1.+railRestitution)*normal);
   const double tangent=dot(a.v,V{-hit.normal.y,hit.normal.x});
   a.roll=sliding&&std::abs(tangent)<eps?V{}:a.v;
   if(result&&hit.i==0){++result->banks;if(result->firstHit<0)++result->banksBeforeHit;}
   if(events){
    if(normal< -70.)events->cushionSound=true;
    if(result&&result->firstHit>0)events->rail[hit.i]=true;
   }
  }else{
   auto& b=balls[hit.j];if(!b.live)continue;
   const double distance=length(b.p-a.p);
   const auto n=distance<eps?hit.normal:(b.p-a.p)*(1./distance);
   const double gap=std::max(0.,diameter-distance)*.5+1.e-7;
   a.p=a.p-n*gap;b.p=b.p+n*gap;
   a.stirred=b.stirred=true;
   const double closing=dot(a.v-b.v,n);
   if(closing<=eps)continue;
   const auto impulse=n*(closing*(1.+restitution)*.5);
   a.v=a.v-impulse;b.v=b.v+impulse;
   // Angular speed about the contact tangent is damped on impact.
   a.roll=a.roll-n*(.5*dot(a.roll,n));b.roll=b.roll-n*(.5*dot(b.roll,n));
   if(result&&hit.i==0&&result->firstHit<0){result->firstHit=hit.j;result->contact=a.p;}
   if(events&&closing>70.)events->impactSound=std::max(events->impactSound,closing>250.?2:1);
  }
 }
 bool moving=false;
 for(auto& b:balls){
  b.stirred=active(b);
  if(!b.stirred)b.v=b.roll={};
  moving|=b.stirred;
 }
 return moving;
}
} // poolplan
