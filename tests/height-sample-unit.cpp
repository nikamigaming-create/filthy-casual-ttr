#include "height_sample.hpp"
#include <cassert>
#include <cstdio>
int main(){height_sample::Window s;int64_t t=1000000000;
 for(int i=0;i<40;i++){bool ready=s.sample(1.1f,t+i*10000000,true);assert(ready==(i>=35));}
 assert(!s.sample(1.1f,t+400000000,false));assert(!s.ready);
 assert(!s.sample(NAN,t+410000000,true));assert(!s.sample(.1f,t+420000000,true));
 for(int i=0;i<60;i++)assert(!s.sample(i%2?1.1f:1.25f,t+500000000+i*10000000,true));
 for(int i=0;i<40;i++)s.sample(1.1f,t+1200000000+i*10000000,true);assert(s.ready);
 assert(!s.sample(1.1f,t+2500000000,true));assert(!s.ready);
 puts("PASS calibration rejects tracking loss, invalid height, motion and stale intervals; accepts stable tracked height");}
