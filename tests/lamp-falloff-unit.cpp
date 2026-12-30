#include "lamp_falloff.hpp"
#include <cassert>
#include <cstdio>
int main(){
 assert(lamp_falloff::fade(0,2450)==1);assert(lamp_falloff::fade(2450,2450)==0);
 assert(lamp_falloff::fade(3000,2450)==0);assert(lamp_falloff::fade(20,0)==0);
 float previous=1;for(int d=0;d<=2500;d++){float f=lamp_falloff::fade(float(d),2450);assert(f>=0&&f<=previous);previous=f;}
 assert(lamp_falloff::fade(1750,2450)>.5f);assert(lamp_falloff::fade(2449,2450)<.001f);
 puts("PASS finite range, monotonic attenuation, smooth endpoint and invalid range");
}
