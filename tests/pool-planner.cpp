#include "../pool-vr/planner.hpp"
#include <cassert>
#include <cstdio>
int main(){using namespace poolplan;
 Table t{};t[0]={{200,250},{},true};t[1]={{400,250},{},true};t[2]={{600,250},{},true};auto copy=t;auto r=predict(t,{1,0},650);
 auto soft=predict(t,{1,0},75);
 auto angled=predict(t,{0,1},650);
 assert(soft.firstHit==-1&&soft.end[0].p.x<376);
 assert(angled.paths[0][1].y>250&&r.paths[0][1].y==250);
 assert(t[0].v.x==0&&t[0].v.y==0&&t[1].v.x==0);
 assert(r.firstHit==1);assert(r.paths[2].size()>1);assert(length(t[0].p-copy[0].p)==0);assert(length(t[1].p-copy[1].p)==0);
 t={};t[0]={{400,250},{},true};r=predict(t,{0,1},600);assert(r.banks>0&&r.pockets[0]==-1);
 t[0].p={504,250};r=predict(t,{0,1},600);assert(r.pockets[0]==4&&!r.end[0].live);
 t[0].p={300,250};r=predict(t,{1,0},30);assert(r.banks==0&&r.end[0].p.x>300&&r.end[0].p.x<305);
 t={};t[0]={{250,250},{},true};t[1]={{650,250},{},true};auto route=planTarget(t,1,950);assert(route.valid&&route.prediction.pockets[0]<0);assert(route.prediction.firstHit==1);
 t[2]={{530,250},{},true};
 route=planTarget(t,1,750);
 assert(!route.valid||route.prediction.firstHit==1);
 puts("PASS planner: direction and speed sensitivity, unchanged source, combination, bank, scratch, slow roll");
}
