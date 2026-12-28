#define NOMINMAX
#include <windows.h>
#include "../held_middle.hpp"
#include <cstdio>

using namespace held_middle;

static bool sameHeight(float a,float b){return std::fabs(a-b)<.001f;}

static Bounds standing(float width,float height){
 Bounds all;
 all.add({-width/2,-width/2,0});
 all.add({width/2,width/2,height});
 return all;
}

int main(){
 const float can=grip(standing(4,6)).z;
 const float bottle=grip(standing(4,20)).z;
 if(!sameHeight(can,3)){std::printf("FAIL a can is held at its middle, not %.2f\n",can);return 1;}
 if(!sameHeight(bottle,20*TallGripHeight)){std::printf("FAIL a bottle is held below its neck, not %.2f\n",bottle);return 1;}
 std::puts("PASS held middle: cans at the middle, bottles below the neck");
 return 0;
}
