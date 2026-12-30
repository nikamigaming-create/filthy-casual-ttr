#include "../vehicle-vr/seat_follow.hpp"
#include <limits>

int main(){
 using seat_follow::attached;
 auto invalid=std::numeric_limits<float>::quiet_NaN();
 if(!attached(false,120,3.f,80.f))return 1;
 if(attached(false,15,32.0081f,.01f))return 2;
 if(!attached(true,15,32.0081f,.01f))return 3;
 if(!attached(true,47,49.3027f,.015f))return 4;
 if(attached(true,15,32.0081f,3.f))return 5;
 if(attached(true,101,12.f,.02f))return 6;
 if(attached(true,25,invalid,.02f)||attached(true,25,40.f,invalid))return 7;
 if(attached(true,80,120.f,.01f)||attached(true,1,44.f,.02f))return 8;
 for(int age=0;age<250;age++){
  if(attached(true,age,32.f,3.f)!=(age<=100))return 9;
  for(int travel=33;travel<155;travel++){
   if(attached(false,age,float(travel),0)||attached(true,age,float(travel),2))return 10;
  }
 }
 return 0;
}
