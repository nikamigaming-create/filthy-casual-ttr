#pragma once
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>

// The game thread reports accepted events. Only the OpenXR layer owns
// the session. Pack two single-use pulses in one word to drain on sync.
namespace pool_feedback {
constexpr unsigned lockPulse=(17u<<8)|43u; // milliseconds, then strength / 255
inline unsigned impact(float mps){
 if(!(mps>0.f)||!std::isfinite(mps))return 0;
 float t=std::min(1.f,mps/3.5f);
 return ((10u+unsigned(10*t))<<8)|(32u+unsigned(88*t));
}
struct Feedback {
 std::atomic<std::uint64_t> pulses[2]{};
 void set(unsigned hand,unsigned code,std::uint64_t now){
  if(hand<2&&code&&code<=0xffff)pulses[hand].store((now<<16)|code);
 }
 unsigned take(std::uint64_t now,bool eligible,unsigned busy=0,unsigned allowed=3){
  unsigned out=0;
  for(unsigned i=0;i<2;++i){
   auto value=pulses[i].load();
   if(!value)continue;
   const auto posted=value>>16;
   const bool ready=eligible&&(allowed&(1u<<i))&&posted<=now&&now-posted<=90;
   if(ready&&(busy&(1u<<i)))continue;
   // Do not clear a newer event published while looking at this one.
   if(pulses[i].compare_exchange_strong(value,0)&&ready)
    out|=unsigned(value&0xffff)<<(16*i);
  }
  return out;
 }
};
// Sleeve and end-cap events belong to field play. They cannot leak across
// a table boundary or masquerade as a successful shot.
inline Feedback pending,field;
inline unsigned drain(Feedback& table,Feedback& tool,std::uint64_t now,bool enabled,bool rack,unsigned busy,bool locked){
 const auto hit=table.take(now,enabled&&rack,busy,locked?3u:2u);
 return hit|tool.take(now,enabled&&!rack,busy,2u);
}
}
