// Native field shots, and the nonlethal scored lane at the range.
Script* effects[12]{};
void prepareSounds(){
 constexpr const char* keys[]{"Pluck","Nock","Catch","Load","Loose","Cross","Strike","Bell","Prize","Scrape","Dry","Switch"};
 for(int i=0;i<12;++i){
  std::string q="begin function {}\nPlaySound FCASound"+std::string(keys[i])+"\nend";
  effects[i]=scripts->compile(q.c_str());
 }
 log("ARCHERY sound records %s",effects[0]?"available":"unresolved");
}
void sound(int i){if(i>=0&&i<12&&effects[i])number(effects[i]);}
Form* player=nullptr;
adapter::Dispatch dispatchShot=nullptr;
Launch latest{},awaiting{};
ULONGLONG queuedAt=0;
unsigned dispatched=0,created=0,impacts=0,refunded=0,released=0,draws=0,latches=0,loadsDone=0;
Vec previousOrigin{},impactPoint{},nativePoint{};
float impactDamage=0;
struct NativeShot {unsigned id{};Launch request{};Vec last{};unsigned samples{};};
NativeShot currentShot{};
void __cdecl createdEvent(Form* ref,void* args){
 if(!ref||!live||!player||!queuedAt||awaiting.item<0||awaiting.practice||!args)return;
 const auto& l=awaiting;auto b=adapter::base(ref);
 if(b!=missiles[l.item][l.ammo])return;
 auto src=static_cast<Form**>(args)[0];
 if(src!=player||adapter::source(ref)!=launchers[l.item][l.ammo]||adapter::shooter(ref)!=player){
  if(developer)log("ARCHERY native owner mismatch event=%p player=%p source=%p expected=%p shooter=%p",src,player,adapter::source(ref),launchers[l.item][l.ammo],adapter::shooter(ref));
  return;
 }
 previousOrigin=adapter::position(ref);
 if(!valid(l.point)||distance(l.point,adapter::position(player))>220)return;
 adapter::tune(ref,l);
 currentShot={ref->id,l,l.point,0};nativePoint=l.point;impactDamage=adapter::damage(ref);
 ++created;queuedAt=0;
 if(developer)log("ARCHERY native created %08X before=%.2f %.2f %.2f after=%.2f %.2f %.2f speed=%.1f damage=%.1f",
  ref->id,previousOrigin.x,previousOrigin.y,previousOrigin.z,l.point.x,l.point.y,l.point.z,l.speed,impactDamage);
}
void __cdecl impactedEvent(Form* ref,void*){
 if(!ref||!live||!currentShot.id||ref->id!=currentShot.id)return;
 if(!adapter::impact(ref,impactPoint))impactPoint=adapter::position(ref);
 nativePoint=impactPoint;impactDamage=adapter::damage(ref);++impacts;
 if(developer)log("ARCHERY native impact %08X at %.2f %.2f %.2f damage %.1f",ref->id,impactPoint.x,impactPoint.y,impactPoint.z,impactDamage);
 currentShot={};
}
void __cdecl destroyedEvent(Form* ref,void*){
 if(!ref||!currentShot.id||ref->id!=currentShot.id)return;
 nativePoint=adapter::position(ref);currentShot={};
}
void subscribe(){
 if(!live||!api)return;
 dispatchShot=adapter::dispatch();
 log("ARCHERY projectile entry %p",dispatchShot);
 bool a=api->subscribe("ShowOff:OnProjectileCreate",createdEvent);
 bool b=api->subscribe("ShowOff:OnProjectileImpact",impactedEvent);
 bool c=api->subscribe("ShowOff:OnProjectileDestroy",destroyedEvent);
 registered=dispatchShot&&(registered||a);
 log("ARCHERY projectile subscriptions %d/%d/%d",a,b,c);
}
void pollNative(ULONGLONG now){
 if(queuedAt&&now-queuedAt>=1350){
  queuedAt=0;
  number(restore,ammo[gear[awaiting.item].bolt()][awaiting.ammo]);++refunded;
  advise("Field shot was not confirmed. Shaft returned.");
 }
 if(!currentShot.id)return;
 auto ref=static_cast<Form*>(physical_reload_adapter::lookup(currentShot.id));
 auto& a=currentShot.request;
 if(!ref||adapter::base(ref)!=missiles[a.item][a.ammo]){currentShot={};return;}
 auto v=adapter::velocity(ref);nativePoint=adapter::position(ref);
 if(currentShot.samples++<6&&developer)log("ARCHERY flight %.2f %.2f %.2f v=%.2f %.2f %.2f dmg=%.1f",nativePoint.x,nativePoint.y,nativePoint.z,v.x,v.y,v.z,adapter::damage(ref));
}
Round series{};
bool dirty=true;
float seconds=0;
unsigned available=0;
bool around=false,onLine=false;
struct Practice {
 bool flying=false;
 Launch shot{};
 Vec p{},v{};
 float elapsed=0;
} test;
float flags[4]{};
int resultLane=-1;
void finish(const Contact& c){
 test.flying=false;dirty=true;resultLane=c.lane;
 int before=series.best;
 auto l=test.shot;l.dir=unit(test.v);
 bool won=series.record(l,c);
 if(series.best>before)number(saveBest,bits(float(series.best)));
 if(c.lane>=0){
  impactPoint=c.point;
  if(c.score==10)flags[c.lane]=seconds+1.18f;
  sound(6);if(c.score==10)sound(7);
  tap(gear[l.item].bolt()!=mirrored,82,19);
 }
 char result[132];
 int prize=won?int(number(award,weapons[3])):0;
 if(prize){
  sound(8);advise(prize==1?"All four lanes cleared. Nightjar added to Weapons.":"All four lanes cleared. Nightjar already owned.");
 }else{
  if(series.count==6)sprintf_s(result,"Coyote Run    %d / 60    Best %d    %s",series.total,series.best,won?"All lanes cleared":"New round on next shot");
  else sprintf_s(result,"%s   %d    /    Shot %d of 6    /    %d points",c.score==10?"Bullseye":c.score?"Hit":"Miss",c.score,series.count,series.total);
  advise(result);
 }
}
// The marked line uses blunted practice physics. Never give free inventory,
// spawn damaging ammo or compute a score from head direction. Paid shafts
// shot from here are still spent, with their selected speed and drag.
void fly(float dt){
 auto& f=test;
 if(!f.flying||dt<=0)return;
 float t=seconds-dt;
 while(dt>0&&f.flying){
  float h=std::min(dt,1.f/180.f);
  Vec next=f.p+f.v*h-Z*(343.f*h*h);
  auto c=intersect(f.p,next,t,t+h,available);
  Vec p{},normal{};void* node=nullptr;
  if(scene::traceSegment(f.p,next,p,normal,node)){
   // The painted disc sits very slightly ahead of the convex straw hull.
   // Accept the actual rounded lip only on the same board, never through a prop.
   auto lip=intersect(f.p,next+unit(f.v)*1.2f,t,t+h+1.2f/norm(f.v),available);
   if(lip.lane>=0&&distance(lip.point,p)<=1.3f)c=lip;
   else if(c.lane<0||distance(f.p,p)+.15f<distance(f.p,c.point)){
    f.p=p;impactPoint=p;finish({});break;
   }
  }
  if(c.lane>=0){f.p=c.point;finish(c);break;}
  f.p=next;f.v=f.v-Z*(686.f*h);
  f.elapsed+=h;t+=h;dt-=h;
  if(f.elapsed>1.4f||f.p.y>targets[2].face.y+80||f.p.z<line.z-35||!around){
   impactPoint=f.p;finish({});break;
  }
 }
}
void shoot(const Launch& l,ULONGLONG now){
 if(test.flying||queuedAt||l.item<0||l.item>=5||l.ammo<0||l.ammo>4||l.practice!=(l.ammo==4)||
    !valid(l.point)||!valid(l.dir)||!valid(l.up)||!player)return;
 if(distance(l.point,adapter::position(player))>220||std::abs(norm(l.dir)-1.f)>.01f)return;
 if(l.practice&&!onLine){advise("Practice shafts stay at the firing line.");return;}
 if(!onLine&&!registered){advise("Field shot unavailable. Check ShowOff NVSE.");return;}
 bool bolt=gear[l.item].bolt();
 Form* round=l.practice?nullptr:ammo[bolt][l.ammo];
 if(round&&!number(consume,round)){advise("Quiver empty. Tap X to switch.");return;}
 latest=l;++released;
 sound(bolt?5:4);tap(bolt!=mirrored,bolt?138:113,42);tap(bolt==mirrored,91,26);
 if(onLine){
  if(series.count>=6){series.clear();dirty=true;}
  test={true,l,l.point,l.dir*l.speed,0};
 }else{
  awaiting=l;queuedAt=now;
  auto spawned=adapter::launch(dispatchShot,missiles[l.item][l.ammo],player,launchers[l.item][l.ammo],l);
  if(spawned||!queuedAt)++dispatched;
  else{queuedAt=0;number(restore,round);++refunded;advise("Shot canceled. Shaft returned.");}
 }
}
