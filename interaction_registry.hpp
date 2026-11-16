#pragma once
#include "interaction_provider.hpp"
#include <tlhelp32.h>
#include <vector>
#include <mutex>
namespace interaction_registry {
inline std::mutex mutex;inline uint64_t scanned=0;
inline std::vector<const fc_interaction::Provider*> providers;
inline void refresh(uint64_t now){std::lock_guard<std::mutex> lock(mutex);
 if(scanned&&now-scanned<1000)return;scanned=now;
 auto snapshot=CreateToolhelp32Snapshot(TH32CS_SNAPMODULE,GetCurrentProcessId());if(snapshot==INVALID_HANDLE_VALUE)return;
 MODULEENTRY32W entry{};entry.dwSize=sizeof(entry);
 if(Module32FirstW(snapshot,&entry))do{
  auto query=reinterpret_cast<fc_interaction::Query>(GetProcAddress(entry.hModule,"FC_InteractionProviderV1"));if(!query)continue;
  const auto* p=query();if(!p||p->size!=sizeof(*p)||p->abi!=fc_interaction::version||!p->input)continue;
  if(std::find(providers.begin(),providers.end(),p)==providers.end()&&providers.size()<32)providers.push_back(p);
 }while(Module32NextW(snapshot,&entry));CloseHandle(snapshot);
}
inline std::vector<const fc_interaction::Provider*> snapshot(){std::lock_guard<std::mutex> lock(mutex);return providers;}
inline unsigned input(const char* name,int hand,int kind,float x,float y){unsigned owned=0;
 for(auto p:snapshot()){unsigned next=p->input(name,hand,kind,owned?0:x,owned?0:y);if(!owned)owned=next;}return owned;
}
inline void aim(int hand,const fc_interaction::Ray& ray){for(auto p:snapshot())if(p->aim)p->aim(hand,&ray);}
}
