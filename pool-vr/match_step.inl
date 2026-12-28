// Included after the existing xNVSE array accessors in plugin.cpp.
// The match owns all persistent state. No cached array pointers survive
// a step, a new rack, a loaded save or a second call in the same frame.
namespace pool_match {
inline void write(void* target,int i,double value){
 Element e;e.type=1;e.value.number=value;
 reinterpret_cast<void(__cdecl*)(void*,const Element&,const Element&)>(arrays->set)(target,idx(i),e);
}
inline void orient(void* row,poolplan::V roll){
 const double distance=poolplan::length(roll);
 if(distance<1.e-10)return;
 const double half=distance/24.,s=std::sin(half)/distance;
 const double c=std::cos(half),x=roll.y*s,y=roll.x*s;
 const double w0=at(row,5),x0=at(row,6),y0=at(row,7),z0=at(row,8);
 const double q[]={c*w0-x*x0-y*y0,c*x0+x*w0+y*z0,c*y0-x*z0+y*w0,c*z0+x*y0-y*x0};
 double norm=0.;for(double a:q)norm+=a*a;
 if(!(norm>0.)||!std::isfinite(norm))return;
 norm=1./std::sqrt(norm);
 for(int j=0;j<4;++j)write(row,j+5,q[j]*norm);
}
struct Keys {char x[16]{},y[16]{};};
inline void __cdecl solve(Form*,void* params){
 if(!params||!arrays)return;
 auto match=arrays->lookup(reinterpret_cast<u32>(*static_cast<void**>(params)));
 if(!match||num(match,"fcSolver")!=5.)return;
 auto list=arr(match,"balls");
 if(!list||arrays->size(list)!=16)return;
 const double dt=num(match,"fcDt");
 if(!std::isfinite(dt)||std::abs(dt-1./120.)>.00001)return;
 const bool track=num(match,"mode")==2||num(match,"mode")==4||num(match,"rules")>0;
 void* rails=track?arr(match,"rails"):nullptr;
 void* pots=track?arr(match,"pots"):nullptr;
 if(track&&(!rails||!pots))return;
 static const auto keys=[]{
  std::array<Keys,16> names{};
  for(int i=0;i<16;++i){sprintf_s(names[i].x,"fcRollX%d",i);sprintf_s(names[i].y,"fcRollY%d",i);}
  return names;
 }();
 poolplan::Table table{};
 table.sizeForWorld(num(match,"fcTableScale"));
 void* rows[16]{};
 // Check all records before making any writes. Accept the original nine
 // fields without changing the upstream script's ar_Size contract.
 for(int i=0;i<16;++i){
  const auto ref=get(list,idx(i));
  if(ref.type!=4||!ref.value.array||arrays->size(ref.value.array)<9)return;
  auto row=ref.value.array;
  if(!at(row,4))continue;
  rows[i]=row;
  auto& b=table[i];
  b.live=true;
  b.p={at(row,0),at(row,1)};b.v={at(row,2),at(row,3)};
  b.roll={num(match,keys[i].x),num(match,keys[i].y)};
  if(!std::isfinite(poolplan::square(b.p)+poolplan::square(b.v)+poolplan::square(b.roll)))return;
 }
 poolplan::Result result;
 result.pockets.fill(-1);
 const double hit=track?num(match,"firstHit"):0;
 if(hit>0&&hit<16)result.firstHit=int(hit);
 poolplan::Contacts events{};
 const bool moving=poolplan::step(table,dt,&result,&events);
 if(events.overflow)return;
 int fallen=0;
 if(track){
  if(events.crossedHead)set(match,"crossedHead",1);
  if(result.firstHit>0&&hit==0)set(match,"firstHit",result.firstHit);
  if(events.firstGroup&&num(match,"firstPotGroup")==0)set(match,"firstPotGroup",events.firstGroup);
 }
 for(int i=0;i<16;++i){
  auto row=rows[i];if(!row)continue;
  auto& b=table[i];
  write(row,0,b.p.x);write(row,1,b.p.y);write(row,2,b.v.x);write(row,3,b.v.y);
  set(match,keys[i].x,b.roll.x);set(match,keys[i].y,b.roll.y);
  orient(row,events.spinDistance[i]);
  if(track&&events.rail[i]){set(match,"railAfter",1);write(rails,i,1);}
  if(!b.live){
   write(row,4,0);
   if(track)write(pots,i,result.pockets[i]);
   if(i)++fallen;
   set(match,"pocketSound",1);
  }
 }
 if(events.impactSound>num(match,"impactSound"))set(match,"impactSound",events.impactSound);
 if(events.cushionSound)set(match,"cushionSound",1);
 if(fallen){
  set(match,"potted",num(match,"potted")+fallen);
  if(track)set(match,"shotPots",num(match,"shotPots")+fallen);
 }
 set(match,"fcPots",fallen);
 set(match,"fcWhite",result.pockets[0]>=0?1:0);
 set(match,"moving",moving?1:0);
 set(match,"fcSolved",1);
}
}
