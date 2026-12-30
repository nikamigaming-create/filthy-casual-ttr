#pragma once
// What Sunny does when there is nowhere to stand for the shot she wanted.
// Furniture, walls and other people can take every spot behind the white.
// She looks for another shot, and passes the turn when there is none.
#include "cue.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>

namespace pool_other {

struct Ball {float x=0,y=0;bool live=false;};
struct Shot {float nx=0,ny=0,speed=0;int target=0;};
using Table=std::array<Ball,16>;      // The white first.

constexpr float BallWidth=24.6f;
constexpr float NearCushion=12.3f,FarCushionX=987.7f,FarCushionY=487.7f;      // Where a rolling ball's middle turns back.
constexpr float StraightSpeed=750,KickSpeed=900,TapSpeed=350;
constexpr size_t StraightTries=4,KickTries=2;

// Can the white roll to (x,y) without touching anything but the target?
inline bool inSight(const Table& balls,float x,float y,int target){
 const auto& white=balls[0];
 const float dx=x-white.x,dy=y-white.y,length=std::hypot(dx,dy);
 if(length<1)return false;
 for(int i=1;i<16;i++){
  if(i==target||!balls[i].live)continue;
  const float bx=balls[i].x-white.x,by=balls[i].y-white.y;
  const float along=(bx*dx+by*dy)/length,beside=std::abs(bx*dy-by*dx)/length;
  if(along>0&&along<length&&beside<BallWidth)return false;
 }
 return true;
}

template<class Legal>
std::vector<int> nearestFirst(const Table& balls,Legal legal){
 std::vector<int> found;
 for(int i=1;i<16;i++)if(balls[i].live&&legal(i))found.push_back(i);
 const auto away=[&](int i){return std::hypot(balls[i].x-balls[0].x,balls[i].y-balls[0].y);};
 std::sort(found.begin(),found.end(),[&](int a,int b){return away(a)<away(b);});
 return found;
}

// The white against each cushion, the shortest roll first. Legal, always possible, and gives nothing away.
inline void addTaps(std::vector<Shot>& shots,const Ball& white){
 struct Side{float x,y,roll;};
 std::array<Side,4> sides{{{1,0,white.x},{-1,0,1000-white.x},{0,1,white.y},{0,-1,500-white.y}}};
 std::sort(sides.begin(),sides.end(),[](const Side& a,const Side& b){return a.roll<b.roll;});
 for(const auto& side:sides)shots.push_back({side.x,side.y,TapSpeed,0});
}

// Best first: straight at a ball that counts, off a cushion at one, then a tap.
template<class Legal>
std::vector<Shot> list(const Table& balls,Legal legal,float reach=poolcue::MaxStanceReach){
 const auto& white=balls[0];
 const auto targets=nearestFirst(balls,legal);
 std::vector<Shot> shots;
 const auto addToward=[&](float x,float y,float speed,int target){
  const float dx=x-white.x,dy=y-white.y,length=std::hypot(dx,dy);
  if(length>15&&poolcue::stanceDistance(white.x,white.y,dx/length,dy/length)<=reach)
   shots.push_back({dx/length,dy/length,speed,target});
 };
 for(size_t n=0;n<std::min(targets.size(),StraightTries);n++){
  const auto& ball=balls[targets[n]];
  if(inSight(balls,ball.x,ball.y,targets[n]))addToward(ball.x,ball.y,StraightSpeed,targets[n]);
 }
 for(size_t n=0;n<std::min(targets.size(),KickTries);n++){
  // Aiming at the ball's reflection in a cushion sends the white off that cushion into it.
  const auto& ball=balls[targets[n]];
  addToward(ball.x,2*NearCushion-ball.y,KickSpeed,targets[n]);
  addToward(ball.x,2*FarCushionY-ball.y,KickSpeed,targets[n]);
  addToward(2*NearCushion-ball.x,ball.y,KickSpeed,targets[n]);
  addToward(2*FarCushionX-ball.x,ball.y,KickSpeed,targets[n]);
 }
 addTaps(shots,white);
 return shots;
}

}
