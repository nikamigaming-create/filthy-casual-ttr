#undef NDEBUG
#include "../pool-vr/other_shot.hpp"
#include <cassert>
#include <cstdio>
int main(){
 pool_other::Table b{};
 b[0]={500,250,true};b[4]={700,250,true};b[7]={600,250,true};
 auto four=[](int i){return i==4;};
 auto s=pool_other::list(b,four,1000);
 // The seven is in the way, so nothing goes straight at the four.
 for(const auto& x:s)assert(std::abs(std::hypot(x.nx,x.ny)-1)<.001f&&!(x.target==4&&x.speed==750));
 assert(s.size()==8&&s[0].target==4&&s[0].speed==900);
 // The first kick really comes off the low cushion and reaches the four.
 const float t=(pool_other::NearCushion-250)/s[0].ny;assert(t>0);
 const float x=500+s[0].nx*t,left=(250-pool_other::NearCushion)/-s[0].ny;assert(std::abs(x+s[0].nx*left-700)<1);
 b[7].live=false;s=pool_other::list(b,four,1000);assert(s[0].speed==750&&s[0].nx>.999f&&s.size()==9);
 // Every list ends with a tap from each rail, nearest first, even with nothing legal left.
 b[0]={60,250,true};s=pool_other::list(b,[](int){return false;});
 assert(s.size()==4&&s[0].nx==1&&s[0].target==0);
 // A stance out of reach is never offered.
 b[0]={500,250,true};for(const auto& k:pool_other::list(b,four))assert(!k.target||poolcue::stanceDistance(500,250,k.nx,k.ny)<=poolcue::MaxStanceReach);
 puts("PASS other shots when there is nowhere to stand");
}
