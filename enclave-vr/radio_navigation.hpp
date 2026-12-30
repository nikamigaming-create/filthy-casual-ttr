#pragma once
#include <cctype>
#include <string>
namespace field_radio {
inline bool dismisses(std::string s){
 // Back to the base! is a real squad order, not a navigation command.
 const auto start=s.find_first_not_of(" \t\r\n");
 if(start==s.npos)return false;
 const auto end=s.find_last_not_of(" \t\r\n.!?");
 if(end==s.npos)return false;
 s=s.substr(start,end+1-start);
 for(char& c:s)c=static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
 return s=="exit"||s=="cancel"||s=="back"||s=="close"||s=="never mind"||s=="nevermind";
}
// Only a request originating on the wrist can auto-stow the field tool.
// A standalone radio or an active marker keeps its regular controls.
struct WristRequest {
 bool pending=false;
 void begin(){pending=true;}
 bool ended(int state){
  if(!pending||state!=0)return false;
  pending=false;return true;
 }
};
}
