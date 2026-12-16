#include "chalkboard.hpp"
#include <cassert>
#include <cstdio>
int main(){
 chalkboard::P hit{};
 const chalkboard::TipPoint before{{2,5},-6}, after{{8,5},12};
 if(!chalkboard::contact(after,&before,1.8f,hit)||std::abs(hit.x-4)>0.01f)return 21;
 if(chalkboard::contact(before,&after,1.8f,hit))return 22;
 const chalkboard::TipPoint jump{{8,5},30};
 if(chalkboard::contact(jump,&before,1.8f,hit))return 23;

 chalkboard::Board b;
 for(unsigned i=0;i<5;i++)assert(b.score(0));
 assert(b.score(1));
 assert(b.total[0]==5&&b.total[1]==1);
 for(int i=0;i<4;i++)assert(b.marks[i].visible&&b.marks[i].b.y-b.marks[i].a.y>10);
 assert(b.marks[4].visible&&b.marks[4].b.x-b.marks[4].a.x>15);
 assert(b.erase(b.marks[4].a,.5f));
 assert(!b.marks[4].visible&&b.total[0]==5&&b.marks[30].visible);
 assert(b.score(0));
 assert(!b.marks[4].visible&&b.marks[5].visible&&b.total[0]==6);
 float spacing=chalkboard::BrushStep;
 b.dab({5,5});b.trace({5,5},{9,10},spacing);
 assert(b.manual>=5 && b.erase({7,7},1.5f) && b.manual>0);
 assert(!b.dab({59,0})&&!b.erase({0,0},100));
 chalkboard::Board fast,slow;float fastStep=chalkboard::BrushStep,slowStep=fastStep;
 fast.trace({0,0},{18,0},fastStep);
 for(int i=0;i<180;i++)slow.trace({i*.1f,0},{(i+1)*.1f,0},slowStep);
 assert(fast.manual==slow.manual&&fast.manual>10);
 for(unsigned i=60;i<60+fast.manual;++i)
  assert(chalkboard::distance(fast.marks[i].a,slow.marks[i].a)<.001f);
 const auto count=fast.manual;fast.trace({18,0},{-40,0},fastStep);assert(fast.manual==count);
 while(b.score(1)){}
 assert(b.total[1]==30&&!b.score(2));
 std::puts("PASS tally groups, opponent isolation, durable manual edits, drawing, eraser and cap");
}
