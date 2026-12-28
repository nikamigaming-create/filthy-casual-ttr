// She plays her shot whether or not she is watched, once, and a watched miss stays a miss.
#include "../pool-vr/unseen_stroke.hpp"
#include <cstdio>
#include <initializer_list>
static float hit(float lookAway,float lookBack,float step){
 float still=0;for(float t=0;t<5.6f;t+=step){if(t<lookAway||t>=lookBack)still=t;if(pool_unseen::meets(t,still))return t;}return -1;
}
int main(){int bad=0;auto check=[&](bool ok,const char* what){if(!ok){++bad;printf("FAIL %s\n",what);}};
 for(float step:{1/120.f,1/90.f,1/45.f,1/20.f}){
  float t=hit(0,9,step);check(t>=4.63f&&t<4.70f,"never watched: on time");
  check(hit(9,9,step)<0,"always watched: her real hand decides");
  t=hit(4.4f,9,step);check(t>4.80f&&t<5.1f,"looked away just before the hit");
  check(hit(0,4.5f,step)<0,"looked back in time: her real hand decides");
  check(hit(4.75f,9,step)<0,"looked away after the hit: no second one");
 }
 printf(bad?"%d FAILED\n":"all fine\n",bad);return bad!=0;}
