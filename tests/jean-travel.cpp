#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include "../scene_adapter.hpp"
struct Form{char pad[0x30];scene::Vec p;};
struct Script{};
static bool terrain=true;
static int obstruction=0,rays=0,writes=0;
namespace road_contacts {
 bool landscape(scene::Vec,float,scene::Vec& p,scene::Vec&,bool unused=false){p={0,0,100};return terrain;}
 bool ray(scene::Vec,scene::Vec&,scene::Vec&,Form*&,Form*,Form*){return ++rays==obstruction;}
}
static float floatBits(float n){return n;}
static void callOn(Script*,Form* actor,float x,float y,float z){actor->p={x,y,z};++writes;}
#include "../vehicle-vr/jean_travel.hpp"
int main(){
 Form actor{},pilot{}; Script move;
 struct Carrier{char pad[0x68];scene::Transform pose;} root{};
 root.pose={{{1,0,0},{0,1,0},{0,0,1}},{},1};
 jean_path::Travel path;
 for(int hz:{30,60,90,120,144}){
  actor.p={0,0,300};
  for(int n=0;n<hz;n++)path.advance(&actor,&pilot,&root,1.f/hz,.5f,&move);
  assert(std::abs(actor.p.y-830)<.01f&&actor.p.z==300&&actor.p.x==0);
 }
 writes=0;
 for(int hit=1;hit<=6;++hit){
  obstruction=hit;rays=0;
  path.advance(&actor,&pilot,&root,.02f,.5f,&move);
  assert(path.ready&&path.blocked&&!writes);
 }
 terrain=false;
 path.advance(&actor,&pilot,&root,.02f,1,&move);
 assert(!path.ready&&!writes);
 terrain=true;
 for(float dt:{0.f,-1.f,.25f})path.advance(&actor,&pilot,&root,dt,1,&move);
 assert(!writes);
 root.pose.r[0][1]=1;root.pose.r[1][1]=0;
 root.pose.r[0][0]=0;root.pose.r[1][0]=-1;
 path.advance(&actor,&pilot,&root,.02f,1,&move);
 assert(writes==1&&std::abs(actor.p.x-33.2f)<.01f);
 puts("PASS Jean integration, six obstruction rays, timing gaps and missing terrain");
}
