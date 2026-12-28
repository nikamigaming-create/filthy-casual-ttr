#pragma once
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>

// Fallout has 4 GB in all. Other programs filling the graphics card push up to
// 1 GB of textures back into it, and the game goes down without a word.
namespace memory_notice {
constexpr unsigned LowMegabytes=420;
constexpr ULONGLONG CheckEveryMs=5000;
constexpr ULONGLONG RepeatAfterMs=180000;

inline unsigned freeMegabytes(){
 MEMORYSTATUSEX status{sizeof status};
 return GlobalMemoryStatusEx(&status)?unsigned(status.ullAvailVirtual>>20):~0u;
}

class Notice {
 ULONGLONG nextCheck=0;
public:
 // True when the player should be told now. Cheap enough to ask every frame.
 template<class FreeMegabytes>
 bool due(ULONGLONG now,FreeMegabytes free){
  if(now<nextCheck)return false;
  const bool low=free()<LowMegabytes;
  nextCheck=now+(low?RepeatAfterMs:CheckEveryMs);
  return low;
 }
};
}
