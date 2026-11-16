#include "../pool-vr/planner.hpp"
#include <cassert>
#include <cstdio>
int main(){using namespace poolplan;
 Gate g;assert(!g.update(0,true,true,true,false,false));assert(g.phase==Gate::Holding);
 assert(!g.update(449,true,true,true,false,false));assert(g.phase==Gate::Holding);
 assert(!g.update(450,true,true,true,true,false));assert(g.phase==Gate::Preview);
 assert(!g.update(500,true,true,true,true,false)); // A held during opening cannot confirm.
 assert(!g.update(550,true,true,true,false,false));assert(g.update(600,true,true,true,true,false));
 assert(!g.update(650,true,true,true,true,false));assert(!g.update(700,true,true,true,false,false));assert(!g.update(750,true,true,true,true,false));
 for(int cancellation=0;cancellation<3;cancellation++){
  g={};g.update(0,true,true,true,false,false);g.update(500,true,true,true,false,false);
  assert(!g.update(600,cancellation!=0,true,cancellation!=1,true,cancellation==2));
 }
 g={};g.update(0,true,true,true,false,false);g.cancel();assert(!g.update(1000,true,true,true,true,false));
 assert(!g.update(1100,true,false,false,false,false));assert(g.phase==Gate::Idle);
 g={};assert(!g.update(0,false,true,true,false,false));assert(g.phase==Gate::ReleaseRequired);
 assert(!g.update(1000,true,true,true,false,false));assert(g.phase==Gate::ReleaseRequired);
 Table t{};t[0]={{200,250},{},true};t[1]={{400,250},{},true};t[2]={{600,250},{},true};auto copy=t;auto r=predict(t,{1,0},650);
 assert(r.firstHit==1);assert(r.paths[2].size()>1);assert(length(t[0].p-copy[0].p)==0);assert(length(t[1].p-copy[1].p)==0);
 t={};t[0]={{400,250},{},true};r=predict(t,{0,1},600);assert(r.banks>0&&r.pockets[0]==-1);
 t[0].p={504,250};r=predict(t,{0,1},600);assert(r.pockets[0]==4&&!r.end[0].live);
 t[0].p={300,250};r=predict(t,{1,0},30);assert(r.banks==0&&r.end[0].p.x>300&&r.end[0].p.x<305);
 t={};t[0]={{250,250},{},true};t[1]={{650,250},{},true};auto route=planTarget(t,1,950);assert(route.valid&&route.prediction.pockets[0]<0);assert(route.prediction.firstHit==1||route.prediction.pockets[1]>=0);
 puts("PASS planner: hold delay, explicit fresh confirmation, cancellation precedence, one-shot, unchanged source, combination, bank, scratch, slow roll");
}
