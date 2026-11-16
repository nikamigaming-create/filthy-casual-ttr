// Included inside the game-thread namespace; the worker only sees copied numbers.
poolplan::Table plannerTable{};poolplan::Result plannerResult{};poolplan::V plannerDirection{};double plannerSpeed=0;
uintptr_t plannerTableRoot=0,plannerCueRoot=0;double plannerGeneration=0,plannerShots=0;
bool plannerDisplayed=false,plannerRouteReady=false,plannerNeedsSearch=false,plannerLeftWas=false,plannerCycleWas=false;
int plannerTarget=-1,plannerHover=-1,plannerJobTarget=-1;unsigned plannerEpoch=1,plannerJobEpoch=0;ULONGLONG plannerAt=0;
std::future<poolplan::Route> plannerJob;
void cancelPlanner(const char* reason){
 if(plannerGate.phase==poolplan::Gate::Holding||plannerGate.phase==poolplan::Gate::Preview)log("Pool VATS cancelled: %s gameplay=%d ui=%d live=%lld",reason,poolGameplay.load(),casualUI(),(long long)liveUntil.load()-(long long)GetTickCount64());
 if(plannerVisible.load())call(vatsExit);
 plannerGate.cancel();plannerVisible=false;plannerMayStart=false;plannerDisplayed=false;plannerTarget=-1;plannerRouteReady=false;plannerNeedsSearch=false;++plannerEpoch;poolplan_visual::hide();
}
bool plannerSame(const poolplan::Table& a,const poolplan::Table& b){
 for(int i=0;i<16;i++)if(a[i].live!=b[i].live||poolplan::length(a[i].p-b[i].p)>.001||poolplan::length(a[i].v-b[i].v)>.001)return false;return true;
}
bool updatePlanner(void* a,void* tableRoot,const scene::Transform& table,float yaw,void* rig,void* cue,const Hand (&h)[2],bool fresh,bool ownTurn,bool owned,bool confirmOwned,bool selectOwned,bool cycleOwned){
 bool eligible=num(a,"mode")==3&&!form(a,"opponentRef")&&ownTurn&&!num(a,"shotPending")&&!num(a,"inhand")&&fresh&&cue&&poolGameplay.load()&&!casualUI();
 auto source=arr(a,"balls");poolplan::Table current{};
 for(int i=0;i<16;i++){auto b=arrayIndex(source,i);if(!b){eligible=false;continue;}current[i]={{at(b,0),at(b,1)},{at(b,2),at(b,3)},at(b,4)!=0};if(!std::isfinite(current[i].p.x)||!std::isfinite(current[i].p.y))eligible=false;}
 if(!current[0].live)eligible=false;
 const bool trigger=h[1].trigger>.15f,leftTrigger=h[0].trigger>.15f;
 bool selectEdge=selectOwned&&leftTrigger&&!plannerLeftWas,cycleEdge=cycleOwned&&h[0].a&&!plannerCycleWas;plannerLeftWas=leftTrigger;plannerCycleWas=h[0].a;
 if(plannerDisplayed&&(plannerTableRoot!=reinterpret_cast<uintptr_t>(tableRoot)||!cue||plannerCueRoot!=reinterpret_cast<uintptr_t>(cue)||plannerGeneration!=num(a,"generation")||plannerShots!=num(a,"shots")||!plannerSame(current,plannerTable)))cancelPlanner("table, ball or cue changed");
 // Warm the owned model outside a trigger hold, then require another fresh
 // frame before arming. Model IO must not invalidate an already-open plan.
 if(eligible&&!trigger&&(poolplan_visual::anchor!=tableRoot||!poolplan_visual::root)){
  plannerMayStart=false;auto started=GetTickCount64();
  bool loadedVisual=poolplan_visual::bind(tableRoot);poolplan_visual::hide();
  if(!testDir.empty())log("Pool VATS warm visual ready=%d ms=%llu",loadedVisual,GetTickCount64()-started);
  return false;
 }
 eligible=eligible&&poolplan_visual::anchor==tableRoot&&poolplan_visual::root;
 plannerMayStart=eligible;
 auto priorPhase=plannerGate.phase;
 bool fire=plannerGate.update(GetTickCount64(),eligible,owned,trigger,h[1].a,plannerBDrain||h[1].b,plannerRouteReady&&plannerDisplayed&&!selectEdge&&!cycleEdge);
 if(!testDir.empty()&&priorPhase!=plannerGate.phase&&trigger)log("Pool VATS gate %d -> %d eligible=%d owned=%d trigger=%d b=%d drain=%d",priorPhase,plannerGate.phase,eligible,owned,trigger,h[1].b,plannerBDrain);
 bool suppress=owned&&trigger;
 if(!eligible||!trigger||plannerGate.phase==poolplan::Gate::ReleaseRequired){
  if(fire&&confirmOwned&&plannerRouteReady&&plannerDisplayed&&GetTickCount64()-plannerAt<250){
   set(a,"vrNX",plannerDirection.x);set(a,"vrNY",plannerDirection.y);set(a,"vrShot",plannerSpeed);call(vatsReady);
   log("Solo Pool VATS confirmed target=%d speed=%.1f direction=(%.5f,%.5f)",plannerTarget,plannerSpeed,plannerDirection.x,plannerDirection.y);
  }else if(plannerVisible.load())call(vatsExit);
  plannerVisible=false;poolplan_visual::hide();plannerDisplayed=false;plannerTarget=-1;plannerRouteReady=false;plannerNeedsSearch=false;++plannerEpoch;
 }else if(plannerGate.phase==poolplan::Gate::Preview){
  auto now=GetTickCount64();plannerHover=-1;
  auto ray=pool_equipment::gloveRay(0);float nearest=600;
  if(ray.valid)for(int i=1;i<16;i++)if(current[i].live){
   auto p=tableToWorld(table,yaw,float(current[i].p.x),float(current[i].p.y));auto delta=p-ray.origin;
   float along=pool_player_pose::dot(delta,ray.forward),side=scene::distance(delta,ray.forward*along);
   if(along>0&&along<nearest&&side<std::max(3.5f*table.scale,along*.025f)){nearest=along;plannerHover=i;}
  }
  int selected=-1;
  if(selectEdge)selected=plannerHover;
  if(cycleEdge)for(int step=1;step<16;step++){int n=(std::max(plannerTarget,0)+step-1)%15+1;if(current[n].live){selected=n;break;}}
  if(selected>0){
   plannerTarget=selected;plannerRouteReady=false;plannerNeedsSearch=true;plannerResult={};plannerResult.pockets.fill(-1);++plannerEpoch;plannerGate.confirmReleased=false;call(vatsSelect);
  }
  if(plannerJob.valid()&&plannerJob.wait_for(std::chrono::milliseconds(0))==std::future_status::ready){
   auto route=plannerJob.get();
   if(plannerJobEpoch==plannerEpoch&&plannerJobTarget==plannerTarget){
    plannerRouteReady=route.valid;plannerResult=std::move(route.prediction);plannerDirection=route.direction;plannerSpeed=route.speed;
    plannerPower=int(std::lround(plannerSpeed/13.5));plannerGate.confirmReleased=false;plannerAt=0;
   }
  }
  if(plannerNeedsSearch&&!plannerJob.valid()){
   plannerNeedsSearch=false;plannerJobEpoch=plannerEpoch;plannerJobTarget=plannerTarget;auto target=plannerTarget;double power=250.+std::clamp((double(h[1].trigger)-.15)/.85,0.,1.)*1100.;
   plannerJob=std::async(std::launch::async,[current,target,power](){return poolplan::planTarget(current,target,power);});
  }
  if(!plannerDisplayed||now-plannerAt>=60){
   auto head=scene::find(rig,"Bip01 Head");auto eye=head?scene::world(head).p:scene::world(rig).p+scene::Vec{0,0,70};
   int state=plannerTarget<0?0:plannerRouteReady?1:plannerNeedsSearch||plannerJob.valid()?3:2;
   if(plannerTarget<0){plannerResult={};plannerResult.pockets.fill(-1);}
   bool wasVisible=plannerVisible.load();plannerDisplayed=poolplan_visual::draw(tableRoot,table,yaw,plannerResult,eye,current,plannerTarget>0?plannerTarget:plannerHover,state);
   if(!plannerDisplayed){log("Pool VATS visual failure: %s",poolplan_visual::failure);plannerGate.cancel();plannerVisible=false;return true;}
   if(!wasVisible)call(vatsEnter);
   plannerTable=current;plannerTableRoot=reinterpret_cast<uintptr_t>(tableRoot);plannerCueRoot=reinterpret_cast<uintptr_t>(cue);plannerGeneration=num(a,"generation");plannerShots=num(a,"shots");plannerAt=now;plannerVisible=true;
  }
 }
 if(!testDir.empty()){
  static ULONGLONG last=0;auto now=GetTickCount64();if(now-last>=100){last=now;std::ofstream o(testDir+"\\pool-planner.json");o<<"{\"pid\":"<<GetCurrentProcessId()<<",\"mode\":"<<num(a,"mode")<<",\"eligible\":"<<eligible<<",\"phase\":"<<plannerGate.phase<<",\"visible\":"<<plannerVisible.load()<<",\"shown\":"<<poolplan_visual::shown<<",\"target\":"<<plannerTarget<<",\"hover\":"<<plannerHover<<",\"routeReady\":"<<plannerRouteReady<<",\"power\":"<<plannerPower.load()<<",\"speed\":"<<plannerSpeed<<",\"direction\":["<<plannerDirection.x<<','<<plannerDirection.y<<"],\"firstHit\":"<<plannerResult.firstHit<<",\"banks\":"<<plannerResult.banks<<",\"scratch\":"<<(plannerResult.pockets[0]>=0)<<",\"expected\":[";for(int i=0;i<16;i++){if(i)o<<',';auto b=plannerResult.end[i];o<<'['<<b.p.x<<','<<b.p.y<<','<<b.live<<']';}o<<"]}";}
 }
 return suppress;
}
