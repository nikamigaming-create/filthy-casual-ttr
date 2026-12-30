#undef NDEBUG
#include "../pool-vr/sunny_plan.hpp"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <future>

using sunny_plan::ballsThatCount;
using sunny_plan::choose;
constexpr int EightBall=0,NineBall=1,Solids=1,Stripes=2,Undecided=0,Rookie=0,Regular=1;

poolplan::Table spread(){
 constexpr double at[16][2]={{250,250},{420,120},{610,330},{780,90},{150,400},{880,410},{520,210},{700,240},
                             {330,330},{90,130},{640,60},{460,430},{950,250},{240,70},{820,300},{560,450}};
 poolplan::Table table{};
 for(int i=0;i<16;i++)table[i]={{at[i][0],at[i][1]},{},true};
 return table;
}

int main(){
 auto table=spread();
 assert(ballsThatCount(table,EightBall,0,Undecided).size()==14);
 assert((ballsThatCount(table,EightBall,0,Solids)==std::vector<int>{1,2,3,4,5,6,7}));
 assert((ballsThatCount(table,NineBall,3,Undecided)==std::vector<int>{3}));
 auto cleared=table;
 for(int ball=9;ball<16;ball++)cleared[ball].live=false;
 assert((ballsThatCount(cleared,EightBall,0,Stripes)==std::vector<int>{8}));

 // She pots one of her own, keeps the white up, and thinks on another thread to the same answer.
 const auto solids=ballsThatCount(table,EightBall,0,Solids);
 const auto began=std::chrono::steady_clock::now();
 const auto here=choose(table,solids,Regular);
 const auto took=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-began).count();
 assert(here.ball>=1&&here.ball<=7&&here.route.prediction.firstHit==here.ball&&here.route.prediction.pockets[0]<0);
 const auto there=std::async(std::launch::async,[&]{return choose(table,solids,Regular);}).get();
 assert(there.ball==here.ball&&there.route.direction.x==here.route.direction.x&&there.route.speed==here.route.speed);

 const auto rookie=choose(table,solids,Rookie);
 assert(!rookie.ball||rookie.route.prediction.banks==0);
 assert(!choose(table,{},Regular).ball);
 printf("PASS Sunny's plan: her own balls, the eight last, no cushions for a rookie, same on any thread (%lld ms)\n",took);
}
