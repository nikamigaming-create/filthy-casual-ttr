#pragma once
// Which ball Sunny goes for, and how. She plays hundreds of imagined shots first,
// so this runs on a thread of its own and touches nothing that belongs to the game.
#include "planner.hpp"
#include "cue.hpp"
#include "sunny_rules.hpp"
#include <vector>

namespace sunny_plan {

struct Choice {int ball=0;poolplan::Route route;};

constexpr double PreferredSpeed[]{820,960,1080};      // Rookie, regular, shark.

inline std::vector<int> ballsThatCount(const poolplan::Table& table,int rules,int lowest,int group){
 std::vector<int> balls;
 for(int i=1;i<16;i++)if(table[i].live&&sunny_rules::target(rules,i,lowest,group))balls.push_back(i);
 const bool onlyTheEightLeft=rules==0&&balls.empty()&&table[8].live;
 if(onlyTheEightLeft)balls.push_back(8);
 return balls;
}

// Few cushions and a short walk. A rookie does not try cushions at all.
inline Choice choose(const poolplan::Table& table,const std::vector<int>& balls,int skill){
 Choice best;
 double bestScore=-1e9;
 const auto white=table[0].p;
 for(int ball:balls){
  auto route=poolplan::planTarget(table,ball,PreferredSpeed[skill]);
  const int cushions=route.prediction.banks;
  if(!route.valid||(skill==0&&cushions>0))continue;
  const float walk=poolcue::stanceDistance(float(white.x),float(white.y),float(route.direction.x),float(route.direction.y));
  if(walk>poolcue::MaxStanceReach)continue;
  const double score=100-cushions*28.-walk*.15;
  if(score>bestScore){bestScore=score;best={ball,std::move(route)};}
 }
 return best;
}

}
