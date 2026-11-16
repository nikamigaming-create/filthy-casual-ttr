#include "../world_lighting_settings.hpp"
#include <cassert>
#include <cstdio>
#include <string>

int main(){using namespace world_lighting;
 static_assert(!settingsVisible,"Rejected world-lighting settings must stay hidden");
 for(unsigned wanted=0;wanted<4;++wanted)assert(releaseFlags(wanted)==0);
 // All four choices and all four capability combinations must stay independent.
 for(int wanted=0;wanted<4;++wanted)for(int support=0;support<4;++support){
  auto active=effective({bool(wanted&1),bool(wanted&2)},{bool(support&1),bool(support&2)});
  assert(active.shadows==bool(wanted&support&1));
  assert(active.volumetrics==bool(wanted&support&2));
 }
 auto blocked=effective({true,true},{});assert(!blocked.shadows&&!blocked.volumetrics);
 bool value=false;assert(!change(value,false,1,true)&&!value);
 assert(change(value,true,0,true)&&value);assert(change(value,true,-1,false)&&!value);
 assert(change(value,true,1,false)&&value);assert(!change(value,true,0,false)&&value);
 char temporary[MAX_PATH];GetTempPathA(MAX_PATH,temporary);
 auto file=std::string(temporary)+"fc-world-lighting-"+std::to_string(GetCurrentProcessId())+".ini";
 auto p=read(file.c_str());assert(!p.shadows&&!p.volumetrics);
 assert(WritePrivateProfileStringA("WristLight","Enabled","1",file.c_str()));
 assert(save(file.c_str(),true,true));p=read(file.c_str());assert(p.shadows&&!p.volumetrics);
 assert(save(file.c_str(),false,true));p=read(file.c_str());assert(p.shadows&&p.volumetrics);
 assert(save(file.c_str(),true,false));p=read(file.c_str());assert(!p.shadows&&p.volumetrics);
 assert(GetPrivateProfileIntA("WristLight","Enabled",0,file.c_str())==1);
 assert(!save((file+"/missing/file.ini").c_str(),false,false));
 p=read(file.c_str());assert(!p.shadows&&p.volumetrics);
 assert(DeleteFileA(file.c_str()));
 puts("PASS world lighting: independent preferences, off defaults, capability gate, input, persistence, failed writes and lamp isolation");
}
