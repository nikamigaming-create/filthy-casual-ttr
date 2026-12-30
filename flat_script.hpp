#pragma once
// What the flat parts share: a log and calls into the game's script engine.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <share.h>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <string>
#include "nvse_api.hpp"
#include "nvse_function.hpp"
#include "build_adapter.hpp"
namespace flat {
inline Scripts* scripts=nullptr;
inline FILE* logfile=nullptr;

// The headset program brings its own plugins. A flat part leaves the game to them.
using build_adapter::headsetLoaded;

inline void log(const char* format,...){
 if(!logfile)return;
 va_list args;
 va_start(args,format);
 vfprintf(logfile,format,args);
 va_end(args);
 fputc('\n',logfile);
 fflush(logfile);
}
inline Script* compile(const char* label,const char* text,bool expression=false){
 auto script=expression?scripts->expression(text):scripts->compile(text);
 if(!script)log("compile %s: FAILED",label);
 return script;
}
inline void release(Element& e){
 if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);
 e={};
}
template<typename... Args> bool call(Script* script,Element& out,Args... args){
 return script&&scripts->call(script,nullptr,nullptr,&out,sizeof...(args),args...);
}
template<typename... Args> double number(Script* script,Args... args){
 Element e;
 const double value=call(script,e,args...)&&e.type==1?e.value.number:0;
 release(e);
 return value;
}
template<typename... Args> std::string string(Script* script,Args... args){
 Element e;
 std::string value;
 if(call(script,e,args...)&&e.type==3&&e.value.string)value=e.value.string;
 release(e);
 return value;
}

// Whether a player is in the world. A new game and a load say so themselves. The console
// can also bring a player there straight from the main menu, and nobody is told.
inline bool loaded=false;
inline bool loading=false;
inline Script* inWorld=nullptr;
inline void watchWorld(){
 inWorld=compile("player in the world",R"FC(begin function {}
 if MenuMode 1013 || MenuMode 1007
  ; The main or pause menu, and the loading screen.
  return
 endif
 if eval player.GetParentCell
  SetFunctionValue 1
 endif
end)FC");
}
enum class Life {Same,Ended,Began};
inline Life follow(const Message* m){
 switch(m->type){
 case PreLoadGame: case ExitMenu: case ExitGame: case ExitGameConsole:
  loading=m->type==PreLoadGame;
  loaded=false;
  return Life::Ended;
 case PostLoadGame:
  loading=false;
  loaded=m->data!=nullptr;
  return loaded?Life::Began:Life::Same;
 case NewGame:
  loaded=true;
  return Life::Began;
 case MainLoop:
  if(loaded||loading||!number(inWorld))return Life::Same;
  loaded=true;
  return Life::Began;
 }
 return Life::Same;
}

inline bool knownRuntime(const NVSE* nvse){
 return !nvse->isEditor&&nvse->runtime==0x040020D0&&nvse->version>=6;
}
using Handler=void(__cdecl*)(Message*);
inline bool start(const NVSE* nvse,const char* name,Handler handler){
 logfile=_fsopen((std::string(nvse->runtimeDirectory())+name+".log").c_str(),"w",_SH_DENYNO);
 scripts=static_cast<Scripts*>(nvse->queryInterface(6));
 auto messages=static_cast<Messaging*>(nvse->queryInterface(2));
 return scripts&&messages&&messages->listen(nvse->getPluginHandle(),"NVSE",handler);
}
}
