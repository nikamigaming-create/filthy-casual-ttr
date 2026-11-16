#pragma once
#include <cstdint>
namespace fc_settings {
enum Page { Home, Height, Sprint, Light, LampPosition, WorldLighting };
enum Kind { Action, Toggle, Number, Unavailable };
struct Row { char label[64]{},value[64]{},detail[192]{}; int kind=Action; };
struct View { unsigned epoch=0,page=0,selected=0,count=0;char title[96]{},note[160]{};Row rows[7]{}; };
// Pointer hits are row*3: body, decrease, increase. Back is separate.
constexpr int Back=100;
struct Navigation {
 int selected=0;uint64_t next=0;bool axisHeld=false;
 int step(float x,float y,uint64_t now,int count){
  if(x*x+y*y<.25f){axisHeld=false;return 0;}
  if(axisHeld&&now<next)return 0;
  if(x*x+y*y<.4225f)return 0;
  next=now+(axisHeld?220:380);axisHeld=true;
  if(y*y>x*x){selected=(selected+(y>0?-1:1)+count)%count;return 0;}
  return x>0?1:-1;
 }
};
}
