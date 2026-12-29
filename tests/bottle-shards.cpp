#define NOMINMAX
#include <windows.h>
#include "../bottle_shards.hpp"
#include <cassert>
#include <cstdio>
using namespace bottle_shards;

static Piece shard(Vec at,Vec half){
 Piece p;
 p.pose.r[0][0]=p.pose.r[1][1]=p.pose.r[2][2]=p.pose.scale=1;
 p.pose.p=at;p.half=half;
 return p;
}
// A floor at height 0 and a wall at x=100, seen from below 100.
static bool room(Vec from,Vec to,Vec& point,Vec& normal){
 float nearest=2;
 if(from.z>=0&&to.z<0){nearest=from.z/(from.z-to.z);normal={0,0,1};}
 if(from.x<=100&&to.x>100){const float t=(100-from.x)/(to.x-from.x);if(t<nearest){nearest=t;normal={-1,0,0};}}
 if(nearest>1)return false;
 point=from+(to-from)*nearest;
 return true;
}
static std::vector<Piece> bottleAt(Vec at){
 std::vector<Piece> out;
 for(int i=0;i<24;i++)out.push_back(shard(at+Vec{float(i%3)-1,float(i%5)-2,float(i)},{i<12?3.f:.6f,i<12?2.f:.4f,.4f}));
 return out;
}
struct Result {float farthest=0,highest=0,lastRest=0;int clinks=0;};
static Result play(std::vector<Piece>& pieces,float frame){
 Result r;
 const Vec start=pieces[0].pose.p;
 for(float t=0;t<6;t+=frame)for(auto& p:pieces){
  const bool before=p.resting;
  if(advance(p,frame,room)>.9f*Metre)++r.clinks;
  if(!before&&p.resting)r.lastRest=std::max(r.lastRest,t);
  r.highest=std::max(r.highest,p.pose.p.z);
  assert(std::isfinite(length(p.pose.p))&&p.pose.p.z>-.01f&&p.pose.p.x<100.01f);
 }
 for(auto& p:pieces){
  assert(p.resting);
  assert(std::abs(p.pose.p.z-p.half.z)<.05f);       // on the floor, not in it or above it
  assert(std::abs(p.pose.r[2][2])>.995f);           // and flat
  Vec across=p.pose.p-start;across.z=0;
  r.farthest=std::max(r.farthest,length(across));
 }
 return r;
}

int main(){
 setvbuf(stdout,nullptr,_IONBF,0);
 for(float frame:{1/90.f,1/72.f,1/30.f})for(uint32_t seed=1;seed<200;seed++){
  auto dropped=bottleAt({0,0,1});
  burst(dropped,{{0,0,0},{0,0,1},{0,0,-4*Metre}},seed);
  auto floor=play(dropped,frame);
  assert(floor.farthest>.2f*Metre&&floor.farthest<3*Metre&&floor.highest<1.6f*Metre&&floor.lastRest<4.6f&&floor.clinks>3);

  auto thrown=bottleAt({95,0,90});
  burst(thrown,{{100,0,95},{-1,0,0},{8*Metre,0,-1*Metre}},seed);
  for(auto& p:thrown)assert(p.speed.x<0);           // nothing goes through the wall
  auto wall=play(thrown,frame);
  assert(wall.farthest<4.5f*Metre&&wall.lastRest<4.6f);
  if(seed==1)printf("frame %.4f drop: spread %.2f m, highest %.2f m, still after %.1f s. throw: spread %.2f m, still after %.1f s\n",
                    frame,floor.farthest/Metre,floor.highest/Metre,floor.lastRest,wall.farthest/Metre,wall.lastRest);
 }
 puts("PASS: every piece leaves the surface, bounces, and ends flat on the floor at three frame rates.");
}
