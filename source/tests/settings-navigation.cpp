#include "../settings_ui.hpp"
#include <cassert>
#include <cstdio>
int main(){
 fc_settings::Navigation n;
 assert(n.step(0,-1,0,6)==0&&n.selected==1);
 n.step(0,-1,100,6);assert(n.selected==1);
 n.step(0,-1,380,6);assert(n.selected==2);
 n.step(0,0,390,6);n.step(0,1,400,6);assert(n.selected==1);
 assert(n.step(1,0,410,6)==0); // held axis does not double-fire when changing direction
 n.step(0,0,420,6);assert(n.step(1,0,430,6)==1&&n.selected==1);
 n.step(0,0,440,6);assert(n.step(-1,0,450,6)==-1);
 n.selected=0;n.step(0,0,460,6);n.step(0,1,470,6);assert(n.selected==5); // Back is stick-accessible
 n.step(0,0,480,6);n.step(0,-1,490,6);assert(n.selected==0);
 n.step(.3f,.3f,500,6);assert(n.selected==0);
 assert(n.step(0,-1,550,0)==0&&n.selected==0);
 assert(fc_settings::moveRow(0,-1,12)==11&&fc_settings::moveRow(6,1,7)==0);
 puts("PASS settings navigation: selection, adjustment, repeat delay, neutral rearm, Back, deadzone");
}
