#pragma once
#include <array>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
// Independent, side-effect-free preview of the installed v4 table contract.
// Coordinates are the table's 1000x500 plane; fixed120Hz, equal-mass spheres.
namespace poolplan {
struct V {double x=0,y=0;};
inline V operator+(V a,V b){return {a.x+b.x,a.y+b.y};}
inline V operator-(V a,V b){return {a.x-b.x,a.y-b.y};}
inline V operator*(V a,double s){return {a.x*s,a.y*s};}
inline double dot(V a,V b){return a.x*b.x+a.y*b.y;}
inline double length(V a){return std::sqrt(dot(a,a));}
struct Ball {V p{},v{};bool live=false;};
using Table=std::array<Ball,16>;
struct Result {Table end{};std::array<std::vector<V>,16> paths;std::array<int,16> pockets{};int firstHit=-1,banks=0,banksBeforeHit=0;V contact{};};
inline bool step(Table& balls,double dt,Result* result=nullptr){
 for(int i=0;i<16;i++){
  auto& b=balls[i];if(!b.live)continue;
  b.p=b.p+b.v*dt;double speed=length(b.v);if(speed>0)b.v=b.v*(std::max(0.,speed-150.*dt)/speed);
  int pocket=-1;for(int k=0;k<6;k++){V d=b.p-V{double(k%3)*504.,k<3?-10.:502.};if(dot(d,d)<29.*29.)pocket=k;}
  // Rounded pocket-jaw knuckles prevent balls grazing a corner/side mouth from tunneling OOB.
  if(pocket<0){
   static constexpr V jaws[12]={{0,27},{27,0},{474,0},{534,0},{973,0},{1000,27},{0,473},{27,500},{474,500},{534,500},{973,500},{1000,473}};
   for(const auto& jaw:jaws){
    V dj=b.p-jaw;double d2=dot(dj,dj);
    if(d2<12.*12.&&d2>1e-6){
     double d=std::sqrt(d2);V n=dj*(1./d);
     b.p=jaw+n*12.01;
     double vn=dot(b.v,n);if(vn<0)b.v=b.v-n*(1.84*vn);
    }
   }
  }
  if(pocket<0&&(b.p.x<0||b.p.x>1000||b.p.y<0||b.p.y>500)){
   double bestD=1e18;for(int k=0;k<6;k++){V d=b.p-V{double(k%3)*504.,k<3?-10.:502.};double dd=dot(d,d);if(dd<bestD){bestD=dd;pocket=k;}}
  }
  if(pocket>=0){b.live=false;b.v={};if(result)result->pockets[i]=pocket;continue;}
  bool bank=false;
  if(b.p.y>27&&b.p.y<473){if(b.p.x<12){b.p.x=12;b.v.x=std::abs(b.v.x)*.84;bank=true;}else if(b.p.x>988){b.p.x=988;b.v.x=-std::abs(b.v.x)*.84;bank=true;}}
  if(b.p.x>27&&b.p.x<973&&std::abs(b.p.x-504)>30){if(b.p.y<12){b.p.y=12;b.v.y=std::abs(b.v.y)*.84;bank=true;}else if(b.p.y>488){b.p.y=488;b.v.y=-std::abs(b.v.y)*.84;bank=true;}}
  if(bank&&result&&i==0){++result->banks;if(result->firstHit<0)++result->banksBeforeHit;}
 }
 for(int i=0;i<15;i++)if(balls[i].live)for(int j=i+1;j<16;j++)if(balls[j].live){
  auto& a=balls[i];auto& b=balls[j];V delta=b.p-a.p;double d2=dot(delta,delta);if(d2>=24.*24.)continue;
  if(d2<1e-6){delta={.001,0};d2=1e-6;}double d=std::sqrt(d2);V normal=delta*(1./d);
  double penetration=(24.-d)*.5+.001;a.p=a.p-normal*penetration;b.p=b.p+normal*penetration;
  double closing=dot(b.v-a.v,normal);if(closing<0){double impulse=-.97*closing;a.v=a.v-normal*impulse;b.v=b.v+normal*impulse;if(result&&i==0&&result->firstHit<0){result->firstHit=j;result->contact=a.p;}}
 }
 bool moving=false;for(auto& b:balls)if(b.live){if(dot(b.v,b.v)<9)b.v={};else moving=true;}return moving;
}
inline void simplify(const std::vector<V>& source,size_t first,size_t last,std::vector<V>& out){
 if(last<=first+1){out.push_back(source[last]);return;}V d=source[last]-source[first];double dd=dot(d,d),largest=.6*.6;size_t split=0;
 for(size_t i=first+1;i<last;i++){double t=dd>0?std::clamp(dot(source[i]-source[first],d)/dd,0.,1.):0;V e=source[i]-(source[first]+d*t);double v=dot(e,e);if(v>largest){largest=v;split=i;}}
 if(split){simplify(source,first,split,out);simplify(source,split,last,out);}else out.push_back(source[last]);
}
inline Result predict(Table balls,V direction,double speed){
 Result r;r.pockets.fill(-1);double n=length(direction);if(!balls[0].live||!std::isfinite(n)||n<.001||!std::isfinite(speed)||speed<=0)return r;
 for(int i=0;i<16;i++){balls[i].v={};if(balls[i].live)r.paths[i].push_back(balls[i].p);}balls[0].v=direction*(std::clamp(speed,30.,1600.)/n);
 for(int tick=0;tick<1500;tick++){
  bool moving=step(balls,1./120.,&r);
  for(int i=0;i<16;i++)if(!r.paths[i].empty()&&length(balls[i].p-r.paths[i].back())>.05)r.paths[i].push_back(balls[i].p);
  if(!moving)break;
 }
 r.end=balls;
 for(auto& path:r.paths)if(path.size()>2){std::vector<V> reduced{path.front()};simplify(path,0,path.size()-1,reduced);path=std::move(reduced);}
 return r;
}

struct Route {bool valid=false;V direction{};double speed=0,score=-1e30;int chance=0;Result prediction{};int target=-1;};
inline Route planTarget(const Table& balls,int target,double preferredSpeed){
 Route best;best.target=target;if(target<1||target>=16||!balls[target].live||!balls[0].live)return best;
 auto tryDirection=[&](V direction){
  double len=length(direction);if(len<1e-5)return;direction=direction*(1/len);
  for(double speed:{520.,750.,980.,1250.}){
   auto r=predict(balls,direction,speed);bool pot=r.pockets[target]>=0&&r.pockets[target]<6;
   // A combination that drops this ball after touching a different
   // number first is a foul in rotation games.
   if(r.firstHit!=target||r.pockets[0]>=0)continue;
   // Estimate VATS hit-chance % from pot margin, bank count, and distance (5..95%).
   double dist=length(balls[target].p-balls[0].p);
   int chance=pot?std::clamp(int(std::lround(95.-r.banks*14.-dist*.025)),25,95)
                 :std::clamp(int(std::lround(60.-r.banks*12.-dist*.03)),10,65);
   double score=(pot?10000.:0.)+-r.banksBeforeHit*150.+(r.firstHit==target?100.:0.)+chance*5.-std::abs(speed-preferredSpeed)*.1;
   if(score>best.score){best.valid=true;best.score=score;best.chance=chance;best.direction=direction;best.speed=speed;best.prediction=std::move(r);}
  }
 };
 auto rotated=[&](V d,double deg){double a=deg*.0174532925199433,c=std::cos(a),s=std::sin(a);return V{d.x*c-d.y*s,d.x*s+d.y*c};};
 // Direct/contact fallback, direct cut, 1-rail object bank, and 1-rail cue kick routes.
 tryDirection(balls[target].p-balls[0].p);
 for(int pocket=0;pocket<6;pocket++){
  V p{double(pocket%3)*504.,pocket<3?-10.:502.};V normal=p-balls[target].p;double n=length(normal);if(n<1)continue;
  V ghost=balls[target].p-normal*(24./n),q=balls[0].p;
  tryDirection(ghost-q);
  // 1-rail object-ball bank shots: reflect target pocket across each cushion.
  for(int side=0;side<4;side++){
   V mirror=side==0?V{24.-p.x,p.y}:side==1?V{1976.-p.x,p.y}:side==2?V{p.x,24.-p.y}:V{p.x,976.-p.y};
   V bnorm=mirror-balls[target].p;double bn=length(bnorm);if(bn<1)continue;
   V bghost=balls[target].p-bnorm*(24./bn);
   for(double adj:{-1.,0.,1.})tryDirection(rotated(bghost-q,adj));
  }
  for(int side=0;side<4;side++){
   bool vertical=side<2;double rail=side==0?12.:side==1?988.:side==2?12.:488.;
   double qx=vertical?q.x:q.y,qy=vertical?q.y:q.x,gx=vertical?ghost.x:ghost.y,gy=vertical?ghost.y:ghost.x;
   double dx=rail-qx,denominator=dx-(gx-rail)/.84;if(std::abs(denominator)<1||std::abs(dx)<1)continue;
   double slope=(gy-qy)/denominator,atRail=qy+slope*dx;
   if(vertical?(atRail<=28||atRail>=472):(atRail<=28||atRail>=972||std::abs(atRail-504)<=31))continue;
   V direction=vertical?V{dx,atRail-qy}:V{atRail-qy,dx};
   for(double adjustment:{-1.5,-.75,0.,.75,1.5})tryDirection(rotated(direction,adjustment));
  }
 }
 return best;
}
}
