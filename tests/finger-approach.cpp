#include "../finger_approach.hpp"
#include <cassert>
#include <limits>
#include <cstdio>
int main(){
 using finger_approach::freeWeight;
 assert(freeWeight(0)==0 && freeWeight(-1)==0);
 assert(freeWeight(1)==1 && freeWeight(2)==1);
 assert(freeWeight(std::numeric_limits<float>::quiet_NaN())==0);
 assert(freeWeight(std::numeric_limits<float>::infinity())==0);
 float previous=0;
 for(int i=0;i<=1000;i++){
  float distance=i/1000.f,native=distance*distance*(3-2*distance),weight=freeWeight(native);
  assert(weight>=previous && weight>=0 && weight<=1);
  if(distance>=.25f)assert(weight==1);
  if(distance>0 && distance<.25f)assert(weight>0 && weight<1);
  previous=weight;
 }
 assert(freeWeight(.5f)==1); // old half-faded thumbs-up is fully free now
 assert(freeWeight(.15624f)>.9999f);
 assert(freeWeight(.00001f)<.00001f);
 puts("PASS: native contact endpoint, late continuous blend, full free approach, invalid input fallback");
}
