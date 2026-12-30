#pragma once
#include "fort_messages.hpp"
#include "radio_navigation.hpp"
// Native message choices are presented on the original device's screen.
// Their original scripts receive the original button index and execute orders.
namespace field_menus {
struct Menu {unsigned owner=0,id=0;char title[256]{};char labels[12][160]{};int count=0,selected=0,pending=-1,original[12]{};bool open=false;};
inline Menu current;inline int reason=0;
inline void reset(){current={};current.pending=-1;}
inline bool decode(Form* message,Script* script,Menu& next,std::string* fullBody=nullptr,int destinations=-1){
 reason=1;if(!message||!script)return false;
 struct Link {void* button;Link* next;};
 next.owner=reinterpret_cast<Form*>(script)->id;next.id=message->id;next.pending=-1;
 // BGSMessage layout: fullName18, description24, embedded button list30.
 auto description=reinterpret_cast<char*>(message)+0x24;
 auto vt=*reinterpret_cast<void***>(description);
 const char* body=reinterpret_cast<const char*(__thiscall*)(void*,Form*,unsigned)>(vt[4])(description,message,0x43534544);
 if(body)strncpy_s(next.title,body,_TRUNCATE);
 if(fullBody&&body)*fullBody=body;
 // Parameterized status lines belong to the original script; the screen's
 // heading uses the first non-format line, avoiding invented troop counts.
 if(auto percent=strchr(next.title,'%'))*percent=0;
 int originalIndex=0;for(auto n=reinterpret_cast<Link*>(reinterpret_cast<char*>(message)+0x30);n&&next.count<12&&originalIndex<32;n=n->next,++originalIndex){
  if(!n->button)continue;
  // Preserve native eligibility and original indices for hidden choices.
  // The original command script consumes indexes 0..4 for destinations
  // and 5 for cancel, even if only a single colour is active. Evaluate its
  // exact quest conditions with the live script variables when available.
  if(destinations>=0&&originalIndex<5){
   if(!(destinations&(1<<originalIndex)))continue;
  }else if(scene::field<void*>(n->button,8)){
   bool allowed=false;auto player=*reinterpret_cast<Form**>(0x11DEA3C);
   if(!reinterpret_cast<bool(__thiscall*)(void*,Form*,Form*,bool*,bool)>(0x680C60)(reinterpret_cast<char*>(n->button)+8,player,nullptr,&allowed,false)||!allowed)continue;
  }
  auto label=scene::field<const char*>(n->button,0);if(!label){reason=3;return false;}
  next.original[next.count]=originalIndex;strncpy_s(next.labels[next.count++],label,_TRUNCATE);
 }
 next.open=true;reason=0;return true;
}
inline bool capture(Form* message,Script* script,int destinations=-1){
 Menu next;if(!decode(message,script,next,nullptr,destinations)||!next.count)return false;
 current=next;return true;
}
inline unsigned ownerObject(Form* object){return object&&!(object->flags&0x4000)?object->id:0;}
inline bool formatNumbers(const std::string& source,const float* values,std::string& output){
 int arg=0;
 for(size_t i=0;i<source.size();){
  if(source[i]!='%'){output+=source[i++];continue;}
  if(i+1<source.size()&&source[i+1]=='%'){output+='%';i+=2;continue;}
  const auto start=i++;while(i<source.size()&&strchr("0123456789.-+ ",source[i]))++i;
  if(i>=source.size()||!strchr("fFeEgG",source[i])||arg>=9||i-start>8)return false;
  char formatted[96]{};const auto spec=source.substr(start,++i-start);
  if(_snprintf_s(formatted,sizeof(formatted),_TRUNCATE,spec.c_str(),double(values[arg++]))<0)return false;
  output+=formatted;
 }
 return true;
}
inline bool captureFort(Form* message,Script* script,Form* object,const float* arguments){
 Menu native;std::string body;
 if(!decode(message,script,native,&body))return false;
 fort_messages::Message notice;notice.script=reinterpret_cast<Form*>(script)->id;notice.object=ownerObject(object);
 notice.interactive=(scene::field<unsigned char>(message,0x38)&1)!=0;
 if(!formatNumbers(body,arguments,notice.body))return false;
 if(notice.interactive)for(int i=0;i<native.count;++i)notice.buttons.push_back({native.original[i],native.labels[i]});
 if(notice.buttons.empty())notice.buttons.push_back({0,notice.interactive?"OK":"Continue"});
 return fort_messages::inbox.push(std::move(notice));
}
inline bool captureFortBox(char* formatted,Script* script,Form* object){
 fort_messages::Message notice;notice.script=reinterpret_cast<Form*>(script)->id;notice.object=ownerObject(object);
 notice.interactive=true;
 char* next=strchr(formatted,'|');if(next)*next++=0;notice.body=formatted;
 while(next&&notice.buttons.size()<10){
  char* label=next;next=strchr(label,'|');if(next)*next++=0;
  notice.buttons.push_back({int(notice.buttons.size()),label});
 }
 if(notice.buttons.empty())notice.buttons.push_back({0,"OK"});
 return fort_messages::inbox.push(std::move(notice));
}
inline void choose(int index){if(current.open&&index>=0&&index<current.count){current.pending=current.original[index];current.open=false;}}
inline bool back(){if(!current.open)return false;for(int i=0;i<current.count;i++){
 if(field_radio::dismisses(current.labels[i])){choose(i);return true;}}
 return false;
}
}
