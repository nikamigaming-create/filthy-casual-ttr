#pragma once
#include <array>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
#include "cloth.hpp"
namespace poolplan {
inline void simplify(const std::vector<V>& source,size_t first,size_t last,std::vector<V>& out){
 if(last<=first+1){out.push_back(source[last]);return;}V d=source[last]-source[first];double dd=dot(d,d),largest=.6*.6;size_t split=0;
 for(size_t i=first+1;i<last;i++){double t=dd>0?std::clamp(dot(source[i]-source[first],d)/dd,0.,1.):0;V e=source[i]-(source[first]+d*t);double v=dot(e,e);if(v>largest){largest=v;split=i;}}
 if(split){simplify(source,first,split,out);simplify(source,split,last,out);}else out.push_back(source[last]);
}
// Plays a shot until every ball rests, or until `goOn(balls,result)` has seen enough.
template<class GoOn>
Result play(Table balls,V direction,double speed,GoOn goOn){
 Result r;r.pockets.fill(-1);
 const double n=length(direction);
 if(!balls[0].live||!std::isfinite(n)||n<.001||!std::isfinite(speed)||speed<=0)return r;
 for(auto& ball:balls){ball.v=ball.roll={};ball.stirred=true;}
 balls[0].v=direction*(std::clamp(speed,30.,1600.)/n);
 for(int tick=0;tick<1500;tick++){
  const bool moving=step(balls,1./120.,&r);
  if(!goOn(balls,r)||!moving)break;
 }
 r.end=balls;
 return r;
}
// The whole shot, with the path of every ball for drawing.
inline Result predict(const Table& balls,V direction,double speed){
 std::array<std::vector<V>,16> paths;
 for(int i=0;i<16;i++)if(balls[i].live)paths[i].push_back(balls[i].p);
 auto r=play(balls,direction,speed,[&](const Table& now,const Result&){
  for(int i=0;i<16;i++)if(!paths[i].empty()&&length(now[i].p-paths[i].back())>.05)paths[i].push_back(now[i].p);
  return true;
 });
 for(auto& path:paths)if(path.size()>2){
  std::vector<V> reduced{path.front()};
  simplify(path,0,path.size()-1,reduced);
  path=std::move(reduced);
 }
 r.paths=std::move(paths);
 return r;
}

struct Route {bool valid=false;V direction{};double speed=0,score=-1e30;int chance=0;Result prediction{};int target=-1;};
inline Route planTarget(const Table& balls,int target,double preferredSpeed){
 Route best;best.target=target;if(target<1||target>=16||!balls[target].live||!balls[0].live)return best;
 auto tryDirection=[&](V direction){
  double len=length(direction);if(len<1e-5)return;direction=direction*(1/len);
  for(double speed:{520.,750.,980.,1250.}){
   // Not worth finishing once the wrong ball is hit first or the white is down.
   auto r=play(balls,direction,speed,[target](const Table&,const Result& so){
    return (so.firstHit<0||so.firstHit==target)&&so.pockets[0]<0;
   });
   bool pot=r.pockets[target]>=0&&r.pockets[target]<6;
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
