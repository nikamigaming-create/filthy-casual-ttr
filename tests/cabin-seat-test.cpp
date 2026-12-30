#include <algorithm>
#include <atomic>
#include <cassert>
#include <cmath>
#include <fstream>
#include <map>
#include <mutex>
#include <string>
namespace scene {struct Vec {float x,y,z;};}
using ULONGLONG=unsigned long long;
ULONGLONG clockMs=1000;
ULONGLONG GetTickCount64(){return clockMs;}
struct Vehicle {unsigned id;} *car;
struct Script {} storage;
Script* compile(const char*){return &storage;}
std::map<unsigned,int> positions;
struct Result {int type; struct {double number;} value;};
Result call(Script*,Vehicle* v,int packed=0){
 if(packed)positions[v->id]=packed;
 return {1,{double(positions[v->id])}};
}
struct Hand {
 bool valid=true,b{},x{},stick{},triggerClaim{},gripClaim{};
 float sx{},sy{},grip{},trigger{};
 ULONGLONG rimPressAt{},poseAt{};
} hands[2];
std::mutex lock;
std::string testDir;
bool nativeMenu=false;
void resetGrips(){}
#include "../vehicle-vr/cabin_seat.hpp"
void frame(){
 clockMs+=400;
 for(auto& h:hands)h.poseAt=clockMs;
 cabin_seat::tick();
}
int main(){
 using namespace cabin_seat;
 for(int i=1;i<=3300;i++)assert(Position::unpack(i).pack()==i);
 init();
 Vehicle a{11},b{12},jeep{13};
 for(auto* v:{&a,&b}){
  car=v;board("Vertibird");
  assert(offer&&current.pack()==Position{}.pack());
  frame();hands[0].x=true;frame();hands[0].x=false;frame();
  assert(editing&&armed);
  hands[0].sx=hands[0].sy=hands[1].sy=v==&a?1.f:-1.f;
  for(int i=0;i<20;i++)frame();
  hands[1].x=true;frame();assert(!editing);
 }
 car=&jeep;board("Jeep");assert(offer&&current.pack()==Position{}.pack());
 car=&a;board("Vertibird");assert(!offer&&current.x==5&&current.y==7&&current.z==12);
 pending=true;frame();hands[0].x=true;frame();assert(current.pack()==Position{}.pack());
 hands[0].x=false;hands[1].b=true;frame();assert(!editing&&current.z==12);
 car=&b;board("Vertibird");assert(!offer&&current.x==-5&&current.y==-4&&current.z==-12);
}
