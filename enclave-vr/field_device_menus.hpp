#pragma once
// Native message choices are presented on the original device's screen.
// Their original scripts receive the original button index and execute orders.
namespace field_menus {
struct Menu {unsigned owner=0,id=0;char title[256]{};char labels[12][160]{};int count=0,selected=0,pending=-1,original[12]{};bool open=false;};
inline Menu current;inline int reason=0;
inline void reset(){current={};current.pending=-1;}
inline bool capture(Form* message,Script* script){
 reason=1;if(!message||!script)return false;
 struct Link {void* button;Link* next;};
 Menu next;next.owner=reinterpret_cast<Form*>(script)->id;next.id=message->id;next.pending=-1;
 // BGSMessage layout: fullName18, description24, embedded button list30.
 auto description=reinterpret_cast<char*>(message)+0x24;
 auto vt=*reinterpret_cast<void***>(description);
 const char* body=reinterpret_cast<const char*(__thiscall*)(void*,Form*,unsigned)>(vt[4])(description,message,0x43534544);
 if(body)strncpy_s(next.title,body,_TRUNCATE);
 // Parameterized status lines belong to the original script; the screen's
 // heading uses the first non-format line, avoiding invented troop counts.
 if(auto percent=strchr(next.title,'%'))*percent=0;
 int originalIndex=0;for(auto n=reinterpret_cast<Link*>(reinterpret_cast<char*>(message)+0x30);n&&next.count<12&&originalIndex<32;n=n->next,++originalIndex){
  if(!n->button)continue;
  // Preserve native eligibility and original indices for hidden choices.
  if(scene::field<void*>(n->button,8)){
   bool allowed=false;auto player=*reinterpret_cast<Form**>(0x11DEA3C);
   if(!reinterpret_cast<bool(__thiscall*)(void*,Form*,Form*,bool*,bool)>(0x680C60)(reinterpret_cast<char*>(n->button)+8,player,nullptr,&allowed,false)||!allowed)continue;
  }
  auto label=scene::field<const char*>(n->button,0);if(!label){reason=3;return false;}
  next.original[next.count]=originalIndex;strncpy_s(next.labels[next.count++],label,_TRUNCATE);
 }
 if(!next.count){reason=4;return false;}next.open=true;current=next;reason=0;return true;
}
inline void choose(int index){if(current.open&&index>=0&&index<current.count){current.pending=current.original[index];current.open=false;}}
inline bool back(){if(!current.open)return false;for(int i=0;i<current.count;i++){
 std::string s=current.labels[i];std::transform(s.begin(),s.end(),s.begin(),[](unsigned char c){return char(tolower(c));});
 if(s.find("cancel")!=s.npos||s.find("back")!=s.npos||s.find("exit")!=s.npos||s.find("close")!=s.npos||s.find("never mind")!=s.npos){choose(i);return true;}}
 return false;
}
}
