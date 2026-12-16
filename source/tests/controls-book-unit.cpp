#include "../controls_book.hpp"
#include <cassert>
#include <cstdio>
int main(){
 controls_book::State s;s.open(1000);
 s.tick(1600,1,1,0);assert(s.page==0); // held input on entry never pages
 s.tick(1610,0,0,0);s.tick(1620,0,1,0);assert(s.page==1);
 s.tick(2100,0,1,0);assert(s.page==1); // no repeat on held trigger
 s.tick(2110,0,0,0);s.tick(2120,1,0,0);assert(s.page==0);
 s.tick(2600,0,0,0);s.tick(2610,1,1,0);assert(s.page==0); // opposing edges cancel
 s.tick(3100,0,0,0);s.tick(3110,0,0,1);assert(s.page==1);
 s.tick(3700,0,0,1);assert(s.page==1);
 s.tick(3710,0,0,0);s.tick(3720,0,0,-1);assert(s.page==0);
 s.close();s.tick(9000,0,1,0);assert(s.page==0&&!s.active);
 s.open(10000);s.page=5;s.tick(10600,0,0,0);s.tick(10610,0,1,0);assert(s.page==5);
 puts("PASS book trigger edges, animation lockout, bounds, neutral rearm, close");
}
