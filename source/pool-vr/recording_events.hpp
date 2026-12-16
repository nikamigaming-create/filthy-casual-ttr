#pragma once
#include <windows.h>
#include <cstdint>
namespace pool_recording {
// Export events only while a local recorder has explicitly attached. No frame
// capture, file I/O, encoder, or external process on the game thread.
struct alignas(8) State {
 volatile LONG sequence;
 uint32_t magic, pid, match, mode, status, shots, turn, pocketed, winner;
 int64_t qpc;
};
static_assert(sizeof(State)==48);
inline HANDLE mapping=nullptr;
inline State* shared=nullptr;
inline ULONGLONG retry=0;
inline uint32_t match=0,lastMode=0;
inline bool running=false;
inline void publish(unsigned mode,unsigned status,unsigned shots,unsigned turn,unsigned pocketed,unsigned winner=0) {
 if(!shared){
  auto now=GetTickCount64();if(now<retry)return;retry=now+1000;
  wchar_t name[80]{};swprintf_s(name,L"Local\\FC_Pool_Recorder_%lu",GetCurrentProcessId());
  mapping=OpenFileMappingW(FILE_MAP_WRITE,FALSE,name);if(!mapping)return;
  shared=static_cast<State*>(MapViewOfFile(mapping,FILE_MAP_WRITE,0,0,sizeof(State)));
  if(!shared){CloseHandle(mapping);mapping=nullptr;return;}
 }
 if(shared->magic==0x46435052&&shared->pid==GetCurrentProcessId()&&shared->match==match&&
    shared->mode==mode&&shared->status==status&&shared->shots==shots&&shared->turn==turn&&
    shared->pocketed==pocketed&&shared->winner==winner)return;
 LARGE_INTEGER time{};QueryPerformanceCounter(&time);
 InterlockedIncrement(&shared->sequence);
 shared->magic=0x46435052;shared->pid=GetCurrentProcessId();shared->match=match;shared->mode=mode;
 shared->status=status;shared->shots=shots;shared->turn=turn;shared->pocketed=pocketed;
 shared->winner=winner;shared->qpc=time.QuadPart;
 InterlockedIncrement(&shared->sequence);
}
inline void frame(unsigned mode,unsigned shots,unsigned turn,unsigned pocketed){
 if(!running){running=true;++match;}lastMode=mode;
 publish(mode,1,shots,turn,pocketed);
}
inline void end(unsigned shots,unsigned turn,unsigned pocketed,bool finished,unsigned winner){
 if(!running)return;
 publish(lastMode,finished?3u:2u,shots,turn,pocketed,winner);running=false;
}
}
