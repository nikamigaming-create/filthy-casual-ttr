// Headless player input only. Game owns the break, physics, opponent and award.
#include "../pool-vr/planner.hpp"
#include <iostream>
int main(){
 using namespace poolplan;
 Table t{};
 int target=0;
 for(int i=0;i<10;i++){
  auto& b=t[i];
  if(!(std::cin>>b.p.x>>b.p.y>>b.live))return 1;
  if(i&&!target&&b.live)target=i;
 }
 if(!target||!t[0].live)return 2;
 auto r=planTarget(t,target,750);
 if(!r.valid||r.prediction.pockets[target]<0){
  // Try thin cuts when the path to the object ball is partially blocked.
  auto d=t[target].p-t[0].p;
  double angle=std::atan2(d.y,d.x);
  double width=std::asin(std::min(.9999,24/length(d)));
  for(int i=-45;i<=45;i++){
   double a=angle+width*i/46;
   V v{std::cos(a),std::sin(a)};
   for(double power:{550.,800.,1100.,1400.}){
    auto p=predict(t,v,power);
    if(p.firstHit!=target||p.pockets[0]>=0)continue;
    double score=500.-power*.1;
    for(int j=1;j<=9;j++)if(p.pockets[j]>=0&&p.pockets[j]<6)
     score+=j==9?20000.:10000.;
    if(score>r.score){r.direction=v;r.speed=power;r.score=score;r.valid=true;}
   }
  }
 }
 if(!r.valid){r.direction=t[target].p-t[0].p;r.direction=r.direction*(1/length(r.direction));r.speed=780;}
 std::cout.precision(12);
 std::cout<<r.direction.x<<" "<<r.direction.y<<" "<<r.speed<<"\n";
}
