#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace robot_power {
struct Source { unsigned id; int hp; const char* code; };
// The first twelve are from the base game. GRA uses its own load index.
// Turret, hologram, NPC and drained ammunition are deliberately absent.
constexpr Source sources[]={
 {0x020772,12,"EC"}, {0x004485,18,"MFC"}, {0x06b53e,8,"ECP"},
 {0x158313,12,"EC"}, {0x158312,18,"MFC"}, {0x158311,8,"ECP"},
 {0x1582df,15,"EC"}, {0x15830b,23,"MFC"}, {0x15830d,10,"ECP"},
 {0x1582e0,18,"EC"}, {0x15830c,27,"MFC"}, {0x15830e,12,"ECP"},
 {0x872,16,"EC"}, {0x873,24,"MFC"}, {0x874,11,"ECP"},
 {0x033bc6,50,"BAT"}
};
constexpr int sourceCount=sizeof(sources)/sizeof(sources[0]);
struct Supply {
 int total=0,next=-1;
 void add(int index,int quantity){
  if(quantity<=0)return;
  if(next<0)next=index;
  total+=std::min(quantity,0x7fffffff-total);
 }
};
// No stock reservation. Commit on the game thread after one uninterrupted
// contact. Require separation on pickup, after a gap and after each pulse.
struct Contact {
 enum Event { None, Connect, Interrupt, Commit };
 static constexpr unsigned duration=760;
 static constexpr float enter=.112f,leave=.158f;
 uint64_t start=0,last=0;
 bool armed=false,latched=false;
 unsigned elapsed=0;
 int source=-1;
 Event step(uint64_t now,float metres,int next){
  bool interrupted=start!=0;
  const bool powered=next>=0&&next<sourceCount;
  if(!std::isfinite(metres)||metres<0||!powered||metres>leave||
     (interrupted&&source!=next)||
     (last&&(now<last||now-last>220))){
   *this={};
   armed=std::isfinite(metres)&&metres>leave&&powered;
   return interrupted?Interrupt:None;
  }
  last=now;
  if(!armed||latched)return None;
  if(!start){
   if(metres>enter)return None;
   source=next;start=now;
   return Connect;
  }
  elapsed=unsigned(std::min<uint64_t>(duration,now-start));
  if(elapsed<duration)return None;
  start=0;latched=true;
  return Commit;
 }
};
}
