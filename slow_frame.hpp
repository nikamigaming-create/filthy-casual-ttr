#pragma once
// Names the part of the add-on that held up a frame. At 90 Hz a whole frame has 11 ms, the game's own work included.
#include <chrono>

namespace slow_frame {

constexpr double TooLongMs=4;

// Put one at the top of a per-frame function: slow_frame::Watch watch("pool",log);
template<class Log>
class Watch {
 using Clock=std::chrono::steady_clock;
 const char* part;
 Log log;
 Clock::time_point began=Clock::now();
public:
 Watch(const char* part,Log log):part(part),log(log){}
 Watch(const Watch&)=delete;
 Watch& operator=(const Watch&)=delete;
 ~Watch(){
  const double ms=std::chrono::duration<double,std::milli>(Clock::now()-began).count();
  if(ms>TooLongMs)log("SLOW FRAME: %s took %.1f ms",part,ms);
 }
};

}
