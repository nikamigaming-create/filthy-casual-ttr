#pragma once
// The moment between the animations and the picture, in FalloutNV 1.4.0.525. The game draws its world through one call,
// which passes three arguments. It goes through here instead, but only while every byte around it is the known one.
#include <windows.h>
#include <cstring>
#include "../nvse_api.hpp"

namespace frame_hook {
using Callback=void(*)();
using DrawWorld=void(__thiscall*)(void*,u32,u32,u32);

constexpr u32 Site=0x872191;                  // the arguments, then the call at Site+0x13
constexpr u32 Call=Site+0x13;
constexpr u32 Drawing=0x8706B0;
constexpr unsigned char SiteBytes[]={0x6A,0x00,0xB9,0x3C,0xED,0x1D,0x01,0xE8,0xB3,0x72,0xCE,0xFF,0x50,
 0x8B,0x8D,0xF0,0xFE,0xFF,0xFF,0xE8,0x07,0xE5,0xFF,0xFF};
constexpr unsigned char DrawingBytes[]={0x55,0x8B,0xEC,0x83,0xEC,0x08,0x89,0x4D,0xF8,0x6A,0x00,0xE8,0xC0,0x04,0xBE,0xFF};
constexpr size_t DrawingLength=0x200;         // where its end is looked for
constexpr unsigned char ThreeArguments[]={0x8B,0xE5,0x5D,0xC2,0x0C,0x00};

inline Callback before=nullptr;

inline void __fastcall draw(void* self,void*,u32 a,u32 b,u32 c){
 before();
 reinterpret_cast<DrawWorld>(Drawing)(self,a,b,c);
}

// The first return of the function has to take three arguments off the stack.
inline bool takesThree(){
 const auto code=reinterpret_cast<const unsigned char*>(Drawing);
 for(size_t i=0;i<DrawingLength;++i)
  if(!memcmp(code+i,ThreeArguments,4))return !memcmp(code+i,ThreeArguments,sizeof(ThreeArguments));
 return false;
}

inline bool known(){
 return !memcmp(reinterpret_cast<void*>(Site),SiteBytes,sizeof(SiteBytes))&&
  !memcmp(reinterpret_cast<void*>(Drawing),DrawingBytes,sizeof(DrawingBytes))&&takesThree();
}

inline bool install(Callback callback){
 if(!known())return false;
 const auto distance=reinterpret_cast<void*>(Call+1);
 DWORD access=0;
 if(!VirtualProtect(distance,4,PAGE_EXECUTE_READWRITE,&access))return false;
 before=callback;
 *static_cast<u32*>(distance)=reinterpret_cast<u32>(&draw)-(Call+5);
 VirtualProtect(distance,4,access,&access);
 FlushInstructionCache(GetCurrentProcess(),reinterpret_cast<void*>(Call),5);
 return true;
}
}
