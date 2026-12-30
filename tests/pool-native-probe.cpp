// Private bounded test mailbox: no input, rendering, pose or game-state hooks.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstddef>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include <share.h>
#include "../nvse_api.hpp"
#include "../build_adapter.hpp"
namespace {Scripts* scripts{};Console* console{};FILE* logFile{};std::string directory;
void __cdecl message(Message* m){if(m->type!=MainLoop||GetModuleHandleW(L"SeatedControls.dll"))return;static ULONGLONG previous=0;if(GetTickCount64()-previous<200)return;previous=GetTickCount64();auto path=directory+"\\game-command.txt";std::ifstream f(path);if(!f)return;std::vector<std::string> lines;std::string text;while(std::getline(f,text)){if(!text.empty()&&text.back()=='\r')text.pop_back();if(!text.empty())lines.push_back(text);}f.close();if(!DeleteFileA(path.c_str()))return;for(auto& cmd:lines){if(cmd.rfind("expr ",0)==0){auto script=scripts->expression(cmd.c_str()+5);Element e;bool ok=script&&scripts->call(script,nullptr,nullptr,&e,0);fprintf(logFile,"TEST EXPR %s => ok=%d type=%u number=%g form=%08X\n",cmd.c_str()+5,ok,e.type,e.type==1?e.value.number:0,e.type==2&&e.value.form?e.value.form->id:0);if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);}else fprintf(logFile,"TEST CMD %s => %d\n",cmd.c_str(),console->run(cmd.c_str(),nullptr));fflush(logFile);}}
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Query(const NVSE* n,PluginInfo* i){i->infoVersion=1;i->name="PoolNativeProbe";i->version=1;return !n->isEditor&&n->runtime==0x040020D0;}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Load(const NVSE* n){char d[MAX_PATH]{};GetEnvironmentVariableA("SEATED_TEST_DIR",d,MAX_PATH);if(!d[0])return false;directory=d;logFile=_fsopen((directory+"\\pool-native-probe.log").c_str(),"w",_SH_DENYNO);scripts=static_cast<Scripts*>(n->queryInterface(6));console=static_cast<Console*>(n->queryInterface(1));auto m=static_cast<Messaging*>(n->queryInterface(2));return logFile&&scripts&&console&&m&&m->listen(n->getPluginHandle(),"NVSE",message);}
