#include "robot_power.hpp"
#include <cassert>
#include <limits>

int main(){
 using namespace robot_power;
 Supply s{};
 s.add(0,0);s.add(1,-1);
 assert(!s.total&&s.next<0);
 s.add(1,6);s.add(2,39);s.add(15,2);
 assert(s.total==47&&s.next==1&&sources[s.next].hp==18);
 s.add(15,0x7fffffff);
 assert(s.total==0x7fffffff);
 for(int i=0;i<sourceCount;i++){
  assert(sources[i].hp>0&&sources[i].id>0);
  for(int j=0;j<i;j++)assert(sources[i].id!=sources[j].id);
 }
 Contact c;
 for(int n=1;n<50;n++)assert(c.step(100*n,.01f,0)==Contact::None);
 assert(c.step(5010,.22f,0)==Contact::None);
 assert(c.step(5020,.08f,0)==Contact::Connect);
 assert(c.step(5170,.125f,0)==Contact::None&&c.elapsed==150);
 assert(c.step(5300,.19f,0)==Contact::Interrupt&&c.elapsed==0);
 assert(c.step(5400,.09f,0)==Contact::Connect);
 assert(c.step(5800,.09f,0)==Contact::Interrupt); // missed tracking
 assert(c.step(5900,.09f,0)==Contact::None);
 c.step(6000,.25f,0);
 assert(c.step(6100,.09f,0)==Contact::Connect);
 assert(c.step(6200,.08f,-1)==Contact::Interrupt);
 assert(c.step(6300,.07f,0)==Contact::None);
 c.step(6400,.3f,0);
 assert(c.step(6500,.02f,0)==Contact::Connect);
 assert(c.step(6600,std::numeric_limits<float>::quiet_NaN(),0)==Contact::Interrupt);
 // Firing the last cell during a transfer must not spend a battery.
 c.step(6650,.2f,0);
 assert(c.step(6700,.06f,0)==Contact::Connect);
 assert(c.step(6800,.06f,15)==Contact::Interrupt);
 assert(c.step(6900,.06f,15)==Contact::None);
 assert(c.step(6950,.06f,sourceCount)==Contact::None);
 for(int n=0;n<2;++n){
  const int t=7000+n*4000;
  c.step(t,.20f,0);
  assert(c.step(t+1,.06f,0)==Contact::Connect);
  for(unsigned i=1;i<Contact::duration;i++){
   assert(c.step(t+1+i,.1f,0)==Contact::None);
   assert(c.elapsed==i);
  }
  assert(c.step(t+1+Contact::duration,.1f,0)==Contact::Commit&&c.latched);
  for(int j=800;j<4000;j+=100)assert(c.step(t+j,.08f,0)==Contact::None);
 }
}
