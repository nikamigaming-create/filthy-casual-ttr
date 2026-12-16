#pragma once
#include <cstdint>
// Avoid a steering step on the frame ownership leaves the physical rim.
struct WheelHandoff {
 std::uint64_t released=0;
 float from=0;
 bool manual=false;
 float follow(bool held,bool live,float previous,float requested,std::uint64_t now){
  if(!live||held){released=0;manual=live&&held;return requested;}
  if(manual){manual=false;released=now;from=previous;}
  if(!released||now-released>=220){released=0;return requested;}
  float t=float(now-released)/220.f;
  return from+(requested-from)*(t*t*(3.f-2.f*t));
 }
};
