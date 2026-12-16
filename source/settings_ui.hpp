#pragma once
#include <cstdint>
#include <algorithm>
namespace fc_settings {
enum Page { Home, Height, Sprint, Light, LampPosition, Comfort = 6, Hands, Walking, WristHome, WristFeatures, WristControls, WristVoice, WristSettlement, WristPool, WristEquipment, WristHolsters, WristEyebot, TabQuick, TabLight, TabComfort, TabGear, TabControls, TabWorld };
enum Kind { Action, Toggle, Number, Unavailable };
struct Row { char label[64]{},value[64]{},detail[192]{}; int kind=Action; };
struct Tab { char label[20]{}; unsigned page=0; };
constexpr unsigned MaxRows=12;
constexpr unsigned MaxTabs=6;
struct View { unsigned epoch=0,page=0,selected=0,count=0; unsigned tabCount=0,activeTab=0; Tab tabs[MaxTabs]{}; char title[96]{},note[160]{};Row rows[MaxRows]{}; };
// Pointer hits are row*3: body, decrease, increase. Back is separate.
constexpr int Back=100;
enum DeviceCommand { DeviceOpen, DeviceClose, DeviceRead, DeviceSelect, DeviceAdjust, DeviceBack, DeviceMove, DevicePresent, DeviceTab, DeviceFocus };
using DeviceSettings = bool (__cdecl*)(unsigned, int, int, View*, unsigned);
constexpr int DeviceRows=7;
inline bool canFocus(const View& view,int row) {
 return row>=0 && unsigned(row)<std::min(view.count,MaxRows);
}
// On flat pages a click on a stepper must leave the same control under
// the pointer. Nested lists keep their centered selection.
inline int firstVisible(const View& view){
 const int count=int(std::min(view.count,MaxRows));
 const int row=std::clamp(int(view.selected),0,std::max(0,count-1));
 return view.tabCount ? row/DeviceRows*DeviceRows : std::clamp(row-3,0,std::max(0,count-DeviceRows));
}
inline int pageStep(const View& view,int direction){
 const int first=firstVisible(view);
 const int last=std::max(0,int(view.count)-1);
 return std::clamp((view.tabCount?first:int(view.selected))+direction*DeviceRows,0,last);
}
inline int moveRow(int row,int direction,int count){
 if(count<=0)return 0;
 return (std::clamp(row,0,count-1)+direction%count+count)%count;
}
enum EditorCommand { EditorOpen, EditorClose, EditorRead, EditorChoose, EditorBack };
using DeviceEditor = bool (__cdecl*)(unsigned, int, View*, unsigned);
struct Navigation {
 int selected=0;uint64_t next=0;bool axisHeld=false;
 int step(float x,float y,uint64_t now,int count){
  if(count<=0){selected=0;axisHeld=false;return 0;}
  if(x*x+y*y<.25f){axisHeld=false;return 0;}
  if(axisHeld&&now<next)return 0;
  if(x*x+y*y<.4225f)return 0;
  next=now+(axisHeld?220:380);axisHeld=true;
  if(y*y>x*x){selected=moveRow(selected,y>0?-1:1,count);return 0;}
  return x>0?1:-1;
 }
};
}
