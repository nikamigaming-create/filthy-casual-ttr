// Loads each headset plugin the way xNVSE does, without the game.
//   headset-parts-flat.exe <plugin.dll>... with an empty TTWVR.dll beside the program
// Without the headset program a plugin has to load and leave everything alone. With one that it does not know, it has to
// refuse. xNVSE 6.4.9 miscounts its plugins after a refusal, and JIP LN and JohnnyGuitar then stop a flat start.
#define NOMINMAX
#include <windows.h>
#include <cstddef>
#include <cstdio>
#include <string>
#include "../nvse_api.hpp"

int listeners=0;
std::string home;
void nothing(){}
bool __cdecl listen(u32,const char*,void(__cdecl*)(Message*)){++listeners;return true;}
void* __cdecl dataFunction(u32){return reinterpret_cast<void*>(nothing);}
void* __cdecl queryInterface(u32 id){
 static void* anyInterface[64];
 static Messaging messaging{1,listen,nullptr};
 static DataInterface data{1,dataFunction,dataFunction};
 for(auto& entry:anyInterface)entry=reinterpret_cast<void*>(nothing);
 if(id==2)return &messaging;
 if(id==7)return &data;
 return anyInterface;
}
u32 __cdecl pluginHandle(){return 1;}
const char* __cdecl runtimeDirectory(){return home.c_str();}

int main(int count,char** names){
 char here[MAX_PATH]{};
 GetModuleFileNameA(nullptr,here,MAX_PATH);
 home=here;
 home.resize(home.rfind('\\')+1);
 NVSE nvse{};
 nvse.version=6;
 nvse.runtime=0x040020D0;
 nvse.queryInterface=queryInterface;
 nvse.getPluginHandle=pluginHandle;
 nvse.runtimeDirectory=runtimeDirectory;

 int faults=0;
 const auto check=[&](const char* name,const char* host,bool expected){
  const auto plugin=LoadLibraryExA(name,nullptr,LOAD_WITH_ALTERED_SEARCH_PATH);
  const auto query=reinterpret_cast<bool(__cdecl*)(const NVSE*,PluginInfo*)>(GetProcAddress(plugin,"NVSEPlugin_Query"));
  const auto load=reinterpret_cast<bool(__cdecl*)(const NVSE*)>(GetProcAddress(plugin,"NVSEPlugin_Load"));
  PluginInfo info{};
  listeners=0;
  const bool right=query&&load&&query(&nvse,&info)&&load(&nvse)==expected&&!listeners;
  printf("%s %s, %s\n",right?"PASS":"FAIL",info.name?info.name:name,host);
  faults+=!right;
 };
 for(int i=1;i<count;++i)check(names[i],"flat: loads and stays quiet",true);
 if(!LoadLibraryA((home+"TTWVR.dll").c_str())){
  puts("FAIL no TTWVR.dll beside this program");
  return 1;
 }
 for(int i=1;i<count;++i)check(names[i],"unknown headset program: refuses",false);
 return faults!=0;
}
