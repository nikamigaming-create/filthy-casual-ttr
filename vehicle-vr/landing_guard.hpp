#pragma once
// The game picks a footstep or landing sound from the cell under the actor
// (0x8391B0). Every read of that cell is guarded except one, so an actor who
// lands on the frame after a jump between worlds, before the new cell exists,
// crashes at 0x425FDA. Leaving a tall mount and then travelling hits it often.
// With no cell, answer "interior": the game then skips the terrain lookup.
#include <windows.h>
#include <cstring>
namespace landing_guard {
inline volatile long saves=0;
__declspec(naked) inline void isInterior(){
 __asm {
  test ecx, ecx
  jz none
  push 0x425FD0
  ret
 none:
  lock inc saves
  mov eax, 1
  ret
 }
}
inline bool install(){
 auto site=reinterpret_cast<unsigned char*>(0x83930F);
 const unsigned char before[]={0x8B,0x4D,0xC4};                                // mov ecx,[ebp-3Ch]
 const unsigned char after[]={0x0F,0xB6,0xC0,0x85,0xC0,0x0F,0x85};             // movzx eax,al; test; jne
 const unsigned char target[]={0x55,0x8B,0xEC,0x51,0x89,0x4D,0xFC,0x8B,0x45,0xFC,0x0F,0xB6,0x48,0x24};
 int distance;memcpy(&distance,site+1,4);
 if(site[0]!=0xE8||site+5+distance!=reinterpret_cast<unsigned char*>(0x425FD0)||memcmp(site-3,before,sizeof before)||
    memcmp(site+5,after,sizeof after)||memcmp(reinterpret_cast<void*>(0x425FD0),target,sizeof target))return false;
 DWORD old;if(!VirtualProtect(site,5,PAGE_EXECUTE_READWRITE,&old))return false;
 distance=int(reinterpret_cast<unsigned char*>(&isInterior)-(site+5));memcpy(site+1,&distance,4);
 FlushInstructionCache(GetCurrentProcess(),site,5);DWORD ignored;VirtualProtect(site,5,old,&ignored);return true;
}
}
