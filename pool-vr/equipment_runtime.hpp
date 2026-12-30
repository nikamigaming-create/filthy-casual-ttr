// Included inside plugin.cpp's game-thread namespace after its array helpers.
struct EquipmentBall {
 bool released=false; unsigned owners=0; scene::Vec last{}; float still=0;
};
EquipmentBall equipmentBalls[16];
unsigned equipmentPlacements=0,equipmentGrabs=0;
void setIndex(void* a,int i,double value){if(!a)return;Element e;e.type=1;e.value.number=value;reinterpret_cast<void(__cdecl*)(void*,const Element&,const Element&)>(arrays->set)(a,idx(i),e);}
Form* formIndex(void* a,int i){auto e=get(a,idx(i));return e.type==2?e.value.form:nullptr;}
void* arrayIndex(void* a,int i){auto e=get(a,idx(i));return e.type==4?e.value.array:nullptr;}
void resetEquipment(){for(auto& b:equipmentBalls)b={};}
void __cdecl equipmentCheck(Form*,void* params){
 auto a=state(params);if(!a)return;auto ss=pool_equipment::snapshot();auto refs=arr(a,"ballRefs"),skip=arr(a,"equipmentSkip");
 bool safe=ss.available&&equipmentCueBase&&equipmentRackBase&&equipmentChalkBase;
 for(int i=0;i<16;i++){
  auto ref=formIndex(refs,i);bool owned=!ref||pool_equipment::nativeOwnsOrUnknown(ss,ref);
  setIndex(skip,i,owned?1:0);safe=safe&&!owned;
 }
 set(a,"equipmentCanStart",safe?1:0);
 if(safe&&!num(a,"equipmentInitializing"))resetEquipment();
 log("Equipment start check available=%d safe=%d",ss.available,safe);
}
bool validBallPlacement(void* balls,int index,float x,float y){
 if(x<14||x>986||y<14||y>486)return false;
 if((y<38||y>462)&&(x<38||x>962||std::abs(x-504)<38))return false;
 for(int j=0;j<16;j++)if(j!=index){auto b=arrayIndex(balls,j);if(b&&at(b,4)){float dx=x-float(at(b,0)),dy=y-float(at(b,1));if(dx*dx+dy*dy<625)return false;}}
 return true;
}
void updateEquipment(void* a,const pool_equipment::Snapshot& ss,const scene::Transform& t,float yaw,const Hand (&input)[2],unsigned bridgeOwned){
 auto refs=arr(a,"ballRefs"),skip=arr(a,"equipmentSkip"),balls=arr(a,"balls");
 bool paused=!ss.available||!skip||!refs;
 float dt=std::clamp(float(num(a,"dt")),0.f,.067f),cs=std::cos(yaw),sn=std::sin(yaw);
 int direct[2]={-1,-1};float closest[2]={10.f,10.f};
 pool_equipment::Candidate prePickup[2];
 for(unsigned hand=0;hand<2;hand++)if(!(bridgeOwned&(1u<<hand))&&ss.available&&input[hand].active&&input[hand].grip>.15f&&input[hand].poseValid&&GetTickCount64()-input[hand].poseTime<200&&GetTickCount64()-input[hand].time<200&&!pool_equipment::forHand(ss,hand)&&!ss.pulls[hand].active){
  // Native's published candidate excludes our keyframed balls. Only an actual
  // native collision hit under a fresh, gripping, empty hand may request yield.
  prePickup[hand]=pool_equipment::prePickupTarget(hand);
  auto palm=scene::palm(scene::root(player),hand);
  for(int i=0;i<16;i++){auto item=pool_equipment::readReference(formIndex(refs,i));if(item.poseValid){float d=scene::distance(palm,item.pose.p);if(d<closest[hand]){closest[hand]=d;direct[hand]=i;}}}
 }
 bool pendingCue=false;
 for(int i=0;i<16;i++){
  auto ref=formIndex(refs,i);auto ball=arrayIndex(balls,i);auto& status=equipmentBalls[i];
  unsigned owners=pool_equipment::heldMask(ss,ref)|pool_equipment::pullingMask(ss,ref);
  // A squeeze reserved for the cue bridge must never prepare a ball pickup.
  // Actual held/pulled owners above remain authoritative, even during a drain.
  unsigned target=pool_equipment::targetedMask(ss,ref)&~bridgeOwned;
  auto object=pool_equipment::readReference(ref);
  for(unsigned hand=0;hand<2;hand++){
   if(bridgeOwned&(1u<<hand))continue;
   auto& candidate=ss.candidates[hand];
   if(candidate.distance>500||candidate.forwardDistance<0)target&=~(1u<<hand);
   // Native direct grab may have no glove candidate. Release physics before
   // an empty tracked palm reaches a ball, without moving the ref or hand.
   if(object.poseValid&&direct[hand]==i)target|=1u<<hand;
   const auto& ray=prePickup[hand];
   if(object.poseValid&&ray.verified&&ray.reference==ref&&ray.root==object.root)target|=1u<<hand;
  }
  if(!ss.available||!ref||!ball){setIndex(skip,i,1);paused=true;continue;}
  if(target&&!owners){
   // Stop table writes FIRST, then release physics for the native selector.
   // A failed/missing UDF must not claim successful release; leave the writer
   // paused this frame and retry while the exact native target remains valid.
   setIndex(skip,i,1);paused=true;
   auto fn=reinterpret_cast<Script*>(form(a,"equipmentMotion"));
   Element result{};
   bool succeeded=fn&&scripts->call(fn,nullptr,nullptr,&result,2,ref,2);
   if(succeeded&&result.type==1&&result.value.number==1){status.released=true;status.still=0;status.owners=0;}
   release(result);continue;
  }
  if(owners){
   if(!status.owners){++equipmentGrabs;log("Equipment native pickup ball=%d ref=%08X",i,ref->id);}
   status.released=true;status.still=0;status.owners=owners;setIndex(skip,i,1);paused=true;continue;
  }
  status.owners=0;
  if(!status.released){setIndex(skip,i,0);continue;}
  setIndex(skip,i,1);
  // A pocketed numbered ball stays out of the rules even when handled.
  if(!at(ball,4)&&!(i==0&&num(a,"inhand")))continue;
  paused=true;
  auto item=pool_equipment::readReference(ref);if(!item.poseValid)continue;
  auto p=item.pose.p;
  if(scene::distance(p,status.last)<.3f)status.still+=dt;else status.still=0;
  status.last=p;
  if(status.still<.25f)continue;
  auto d=(p-t.p)*(1/t.scale);
  float x=(d.x*cs-d.y*sn+109.777778f)*4.5f,y=(55.111111f-d.x*sn-d.y*cs)*4.5f;
  if(std::abs(d.z-27.566667f)>4.f)continue;
  bool placement=(num(a,"mode")==1||num(a,"mode")==3)||(i==0&&num(a,"inhand")&&
                 (!num(a,"linkSeat")||num(a,"linkCanAct")==1));
  if(placement&&!validBallPlacement(balls,i,x,y))continue;
  // During a live match, return a disturbed numbered ball to its original
  // spot. Picking it up cannot change group membership or create a legal pot.
  if(!placement&&std::hypot(x-float(at(ball,0)),y-float(at(ball,1)))>36.f)continue;
  if(placement){
   if(i==0&&num(a,"inhand")){pendingCue=true;set(a,"vrBallX",x);set(a,"vrBallY",y);setIndex(skip,i,0);continue;}
   else{setIndex(ball,0,x);setIndex(ball,1,y);setIndex(ball,2,0);setIndex(ball,3,0);}
  }
  status={};setIndex(skip,i,0);++equipmentPlacements;log("Equipment table return ball=%d x=%.2f y=%.2f placement=%d",i,x,y,placement);
 }
 // Recalculate after transitions so a valid cue-ball placement may complete
 // this tick, but cannot unpause while another live ball is still held.
 paused=!ss.available||!skip||!refs;
 for(int i=0;i<16;i++){
  auto b=arrayIndex(balls,i);if(!b||!formIndex(refs,i)){paused=true;continue;}
  if(at(skip,i)&&(at(b,4)||equipmentBalls[i].owners||(i==0&&num(a,"inhand"))))paused=true;
 }
 if(pendingCue){
  if(paused){setIndex(skip,0,1);set(a,"vrPlace",0);}
  else{set(a,"vrPlace",1);equipmentBalls[0]={};++equipmentPlacements;}
 }
 set(a,"equipmentPause",paused?1:0);
}
void equipmentDiagnostics(){
 if(testDir.empty())return;
 {auto root=scene::root(cueStorageRef);std::vector<scene::Box> boxes;if(root)scene::boxes(root,boxes);
  std::ofstream out(testDir+"\\pool-storage.json");out<<"{\"ref\":"<<(cueStorageRef?cueStorageRef->id:0)<<",\"root\":"<<reinterpret_cast<uintptr_t>(root)<<",\"meshes\":"<<boxes.size();
  if(root){auto t=scene::world(root);out<<",\"world\":["<<t.p.x<<','<<t.p.y<<','<<t.p.z<<"],\"scale\":"<<t.scale<<",\"flags\":"<<scene::field<unsigned>(root,0x30);}
  out<<",\"nodes\":[";bool comma=false;for(auto& b:boxes){if(comma)out<<',';comma=true;auto t=scene::world(b.node);out<<"{\"name\":\""<<scene::name(b.node)<<"\",\"world\":["<<t.p.x<<','<<t.p.y<<','<<t.p.z<<"],\"scale\":"<<t.scale<<",\"flags\":"<<scene::field<unsigned>(b.node,0x30)<<'}';}out<<"]}";
 }

 auto ss=pool_equipment::snapshot();
 // Copy anatomical wrists and palms together on this game-thread invocation.
 // These are observations of the native rig, never controller/pose overrides.
 scene::Transform wrists[2]{};scene::Vec palms[2]{};bool wristValid[2]{};
 scene::Vec armWorld[2][3]{},armTracking[2][3]{},gripTracking[2]{};bool armValid[2]{};pool_equipment::GripPoint grips[2]{};
 scene::Vec fingerWorld[2][5]{},fingerTracking[2][5]{};bool fingerValid[2][5]{};
 const char* fingerNodes[2][5]={{"Bip01 L Finger1","Bip01 L Finger12","Bip01 L Thumb1","Bip01 L Thumb12","Bip01 L Finger4"},{"Bip01 R Finger1","Bip01 R Finger12","Bip01 R Thumb1","Bip01 R Thumb12","Bip01 R Finger4"}};
 auto rig=loaded&&player?scene::root(player):nullptr;
 LARGE_INTEGER handPoseQpc{};QueryPerformanceCounter(&handPoseQpc);
 for(int h=0;rig&&h<2;h++){
  const char* names[2][3]={{"Bip01 L UpperArm","Bip01 L Forearm","Bip01 L Hand"},{"Bip01 R UpperArm","Bip01 R Forearm","Bip01 R Hand"}};
  armValid[h]=true;
  for(int j=0;j<3;j++){
   auto bone=scene::find(rig,names[h][j]);if(!bone){armValid[h]=false;continue;}
   auto t=scene::world(bone);if(!pool_equipment::validPose(t)){armValid[h]=false;continue;}
   auto q=pooladapter::tracking(t.p);if(!std::isfinite(q.x)||!std::isfinite(q.y)||!std::isfinite(q.z)){armValid[h]=false;continue;}
   armWorld[h][j]=t.p;armTracking[h][j]=q;
  }
  for(int j=0;j<5;j++){
   auto bone=scene::find(rig,fingerNodes[h][j]);if(!bone)continue;
   auto t=scene::world(bone);if(!pool_equipment::validPose(t))continue;
   auto q=pooladapter::tracking(t.p);if(!std::isfinite(q.x)||!std::isfinite(q.y)||!std::isfinite(q.z))continue;
   fingerWorld[h][j]=t.p;fingerTracking[h][j]=q;fingerValid[h][j]=true;
  }
  grips[h]=pool_equipment::gripPoint(h);
  if(grips[h].valid){gripTracking[h]=pooladapter::tracking(grips[h].world);auto q=gripTracking[h];if(!std::isfinite(q.x)||!std::isfinite(q.y)||!std::isfinite(q.z)){grips[h]={};gripTracking[h]={};}}
  auto node=scene::find(rig,h?"Bip01 R Hand":"Bip01 L Hand");if(!node)continue;
  auto t=scene::world(node);auto p=scene::palm(rig,h);
  bool valid=std::isfinite(t.p.x)&&std::isfinite(t.p.y)&&std::isfinite(t.p.z)&&std::isfinite(t.scale)&&t.scale>0;
  for(int r=0;r<3;r++)for(int c=0;c<3;c++)valid=valid&&std::isfinite(t.r[r][c]);
  valid=valid&&std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z);
  if(valid){auto track=pooladapter::tracking(p);valid=std::isfinite(track.x)&&std::isfinite(track.y)&&std::isfinite(track.z);if(valid){wrists[h]=t;palms[h]=track;wristValid[h]=true;}}
 }
 {
  auto equipped=call(equippedWeapon);auto drawn=call(weaponDrawn);
  build_adapter::PouchDiagnostics wp;build_adapter::readPouchDiagnostics(wp);
  void* leaf=rig?scene::find(rig,"PoolCue:0"):nullptr;
  if(!leaf&&wp.weaponRoot)leaf=scene::find(wp.weaponRoot,"PoolCue:0");
  std::ofstream diag(testDir+"\\pool-weapon.json");
  diag<<"{\"equipped\":"<<(equipped.type==2&&equipped.value.form?equipped.value.form->id:0)<<",\"drawn\":"<<(drawn.type==1?drawn.value.number:0)<<",\"weaponRoot\":"<<reinterpret_cast<uintptr_t>(wp.weaponRoot)<<",\"leaf\":"<<reinterpret_cast<uintptr_t>(leaf);
  diag<<",\"guarded\":"<<int(cue_power::guarded)<<",\"gripPinned\":"<<int(cue_power::holdRight.load())<<",\"powerMesh\":"<<cue_power::geometry<<",\"powered\":"<<int(cue_power::hot)<<",\"pulse\":"<<int(cue_power::pulse)<<",\"tableGuide\":"<<int(cue_power::guide);
  diag<<",\"telescope\":"<<int(cue_power::telescope)<<",\"travel\":"<<cue_power::stage.fraction
      <<",\"ms\":"<<cue_power::slide.ms<<",\"locks\":"<<cue_power::stage.locks
      <<",\"fold\":"<<int(cue_power::slide.closing)<<",\"lights\":"<<cue_power::latchMask
      <<",\"contactReady\":"<<int(cueEligible)<<",\"capGap\":"<<cue_power::capGap<<",\"atCap\":"<<int(cue_power::capNear.load())
      <<",\"capPress\":"<<int(cue_power::capDown.load()!=0)
      <<",\"cap\":["<<cue_power::capLocation.x<<","<<cue_power::capLocation.y<<","<<cue_power::capLocation.z<<"]";
  if(leaf){pool_visible::Sample completed;const bool paired=pool_player_pose::read(completed);auto t=paired?completed.pose:scene::world(leaf);auto p=pooladapter::tracking(t.p);auto tip=t.p+scene::rotate(t,{0,-50.66993332f,0})*t.scale;auto q=pooladapter::tracking(tip);auto end=pooladapter::tracking(tip+scene::rotate(t,{0,-70,0}));
   diag<<",\"poseState\":\""<<pool_player_pose::poseState<<"\",\"bridgeTableLocal\":";auto loc=pool_player_pose::bridgeTableLocal;diag<<"["<<loc.x<<","<<loc.y<<","<<loc.z<<"]";
   diag<<",\"pairedSequence\":"<<pool_player_pose::sample.stamp.sequence<<",\"pairedQpc\":"<<pool_player_pose::sample.stamp.qpc<<",\"bridgeLatched\":"<<(pool_player_pose::latched?"true":"false")<<",\"stancePhase\":"<<pool_player_pose::phase.load()<<",\"heldLateFrames\":"<<pool_player_pose::heldLateFrames<<",\"stanceReady\":"<<(pool_player_pose::stanceReady.load()?"true":"false")<<",\"bridgeDistance\":"<<pool_player_pose::bridgeDistance<<",\"bridgeAngle\":"<<pool_player_pose::angleDegrees;
  auto pv=[&](const char* label,scene::Vec world){auto v=pooladapter::tracking(world);diag<<",\""<<label<<"\":["<<v.x<<","<<v.y<<","<<v.z<<"]";};
  pv("rearSocket",pool_player_pose::rear);pv("bridgeSocket",pool_player_pose::bridge);
  if(paired&&pool_player_pose::trackedRearValid){
   pv("trackedBridge",pool_player_pose::trackedBridge);
   pv("trackedRear",pool_player_pose::trackedRear);
  }
  diag<<",\"contactApplications\":"<<pool_player_pose::contactApplications<<",\"contactRefusals\":"<<pool_player_pose::contactRefusals;
  diag<<",\"ballContactYields\":"<<pool_player_pose::ballContactYields;
  diag<<",\"contactRoot\":\""<<pool_player_pose::contactRootName<<"\",\"contactPointCount\":"<<pool_player_pose::contactPointCount;
  auto lo=pool_player_pose::contactLocalLo,hi=pool_player_pose::contactLocalHi;
  diag<<",\"contactLocalBounds\":[["<<lo.x<<','<<lo.y<<','<<lo.z<<"],["<<hi.x<<','<<hi.y<<','<<hi.z<<"]]";
  diag<<",\"gripTargets\":[";
  for(int kind=0;kind<2;kind++)for(int hand=0;hand<2;hand++){
   if(kind||hand)diag<<',';auto& g=pool_player_pose::gripTargets[kind][hand];
   diag<<"{\"valid\":"<<(pool_player_pose::gripValid[kind][hand]?"true":"false")<<",\"rotation\":[";
   for(int j=0;j<9;j++){if(j)diag<<',';diag<<g.r[j/3][j%3];}diag<<"],\"position\":["<<g.p.x<<','<<g.p.y<<','<<g.p.z<<"]}";
  }diag<<']';
  diag<<",\"finalWristRotations\":[";
  for(int hand=0;hand<2;hand++){if(hand)diag<<',';diag<<'[';for(int j=0;j<9;j++){if(j)diag<<',';diag<<pool_player_pose::finalWrists[hand].r[j/3][j%3];}diag<<']';}diag<<']';
  diag<<",\"scale\":"<<t.scale<<",\"flags\":"<<scene::field<unsigned>(leaf,0x30)<<",\"tip\":["<<q.x<<","<<q.y<<","<<q.z<<"],\"origin\":["<<p.x<<","<<p.y<<","<<p.z<<"],\"axis\":["<<end.x-q.x<<","<<end.y-q.y<<","<<end.z-q.z<<"]";
  }diag<<"}";
 }
 std::ofstream out(testDir+"\\pool-equipment.json");
 // Publish the native table basis with the same equipment snapshot. This
 // remains usable even on the last ball, when fitting a plane is impossible.
 auto emitPoint=[&](scene::Vec p){out<<'['<<p.x<<','<<p.y<<','<<p.z<<']';};
 const auto& tableFrame=stanceTable;
 const float csTable=std::cos(stanceYaw),snTable=std::sin(stanceYaw);
 const auto center=tableFrame.p+scene::Vec{0,0,27.566667f*tableFrame.scale};
 const auto longAxis=scene::Vec{csTable,-snTable,0}*tableFrame.scale;
 const auto shortAxis=scene::Vec{snTable,csTable,0}*tableFrame.scale;
 const auto originTrack=pooladapter::tracking(center);
 out<<"{\"tableWorld\":[";
 emitPoint(longAxis);out<<',';emitPoint(shortAxis);out<<',';emitPoint(center);
 out<<"],\"tableTracking\":[";
 emitPoint((pooladapter::tracking(center+longAxis*70.f)-originTrack)*(1.f/70));
 out<<',';emitPoint((pooladapter::tracking(center+shortAxis*70.f)-originTrack)*(1.f/70));
 out<<',';emitPoint(originTrack);
 out<<"],\"available\":"<<(ss.available?"true":"false")<<",\"grabs\":"<<equipmentGrabs<<",\"placements\":"<<equipmentPlacements<<",\"items\":[";
 for(unsigned i=0;i<24;i++){
  auto ref=(i>=8&&tour::away)?tour::travelling[i-8]:equipmentRefs[i];auto item=pool_equipment::readReference(ref);
  pool_visible::Sample publication;bool published=false;
  if(i<4&&pool_equipment::heldMask(ss,ref)){
   const pool_equipment::Slot* chosen=nullptr;for(const auto& slot:ss.slots)if(slot.active&&slot.reference==ref&&(!chosen||slot.hand==1))chosen=&slot;
   published=chosen&&pool_visible::read(*chosen,publication);item.poseValid=published;if(published)item.pose=publication.pose;
  }
  auto p=item.pose.p;auto tr=item.poseValid?pooladapter::tracking(p):scene::Vec{};
  if(i)out<<',';
  out<<"{\"ref\":"<<(ref?ref->id:0)<<",\"valid\":"<<(item.poseValid?"true":"false")<<",\"held\":"<<pool_equipment::heldMask(ss,ref)<<",\"pull\":"<<pool_equipment::pullingMask(ss,ref)<<",\"world\":["<<p.x<<','<<p.y<<','<<p.z<<"],\"tracking\":["<<tr.x<<','<<tr.y<<','<<tr.z<<"],\"rotation\":[";
  for(int r=0;r<3;r++)for(int c=0;c<3;c++){if(r||c)out<<',';out<<item.pose.r[r][c];}
  out<<"],\"scale\":"<<item.pose.scale<<",\"candidate\":"<<pool_equipment::candidateMask(ss,ref)
   <<",\"publication\":"<<(published?"true":"false")<<",\"poseSequence\":"<<publication.stamp.sequence<<",\"poseQpc\":"<<publication.stamp.qpc
   <<",\"poseEpoch\":"<<publication.stamp.epoch<<",\"poseSkipped\":"<<visibleCursor.skipped<<",\"poseForeignThread\":"<<pool_visible::foreignThread.load();
  if(i<4&&item.poseValid){
   auto tip=p+scene::rotate(item.pose,poolmotion::SourceTip)*item.pose.scale;
   auto axis=scene::rotate(item.pose,{poolmotion::SourceToAxis[0][0],poolmotion::SourceToAxis[0][1],poolmotion::SourceToAxis[0][2]});
   auto tt=pooladapter::tracking(tip),ta=pooladapter::tracking(tip+axis*70)-tt;
   out<<",\"tip\":["<<tt.x<<','<<tt.y<<','<<tt.z<<"],\"axis\":["<<ta.x<<','<<ta.y<<','<<ta.z<<']';
  }
  out<<'}';
 }
 out<<"],\"handPoseQpc\":"<<handPoseQpc.QuadPart<<",\"palms\":[";
 for(int h=0;h<2;h++){auto p=palms[h];if(h)out<<',';out<<'['<<p.x<<','<<p.y<<','<<p.z<<']';}
 out<<"],\"wrists\":[";
 for(int h=0;h<2;h++){
  if(h)out<<',';const auto& t=wrists[h];
  out<<"{\"valid\":"<<(wristValid[h]?"true":"false")<<",\"world\":{\"position\":["<<t.p.x<<','<<t.p.y<<','<<t.p.z<<"],\"rotation\":[";
  for(int r=0;r<3;r++)for(int c=0;c<3;c++){if(r||c)out<<',';out<<t.r[r][c];}
  out<<"],\"scale\":"<<t.scale<<"}}";
 }
 out<<"],\"arms\":[";
 auto vectorJson=[&](scene::Vec p){out<<'['<<p.x<<','<<p.y<<','<<p.z<<']';};
 const char* armLabels[]={"upperArm","forearm","hand"};
 for(int h=0;h<2;h++){
  if(h)out<<',';out<<"{\"valid\":"<<(armValid[h]?"true":"false");
  for(int j=0;j<3;j++){out<<",\""<<armLabels[j]<<"\":{\"world\":";vectorJson(armWorld[h][j]);out<<",\"tracking\":";vectorJson(armTracking[h][j]);out<<'}';}
  out<<'}';
 }
 out<<"],\"fingers\":[";
 const char* fingerLabels[]={"indexBase","indexTip","thumbBase","thumbTip","pinkyBase"};
 for(int h=0;h<2;h++){
  if(h)out<<',';out<<'{';
  for(int j=0;j<5;j++){
   if(j)out<<',';out<<'\"'<<fingerLabels[j]<<"\":{\"valid\":"<<(fingerValid[h][j]?"true":"false")<<",\"node\":\""<<fingerNodes[h][j]<<"\",\"world\":";
   vectorJson(fingerWorld[h][j]);out<<",\"tracking\":";vectorJson(fingerTracking[h][j]);out<<'}';
  }
  out<<'}';
 }
 out<<"],\"nativeGrips\":[";
 for(int h=0;h<2;h++){if(h)out<<',';out<<"{\"valid\":"<<(grips[h].valid?"true":"false")<<",\"world\":";vectorJson(grips[h].world);out<<",\"tracking\":";vectorJson(gripTracking[h]);out<<'}';}
 out<<"],\"gloves\":[";
 for(unsigned hand=0;hand<2;hand++){
  if(hand)out<<',';auto ray=pool_equipment::gloveRay(hand);scene::Vec origin{},forward{};
  bool valid=ray.valid;
  if(valid){
   origin=pooladapter::tracking(ray.origin);forward=pooladapter::tracking(ray.origin+ray.forward*70.f)-origin;
   float length=scene::distance(forward,{});
   valid=std::isfinite(origin.x)&&std::isfinite(origin.y)&&std::isfinite(origin.z)&&std::isfinite(length)&&length>1e-5f;
   if(valid)forward=forward*(1.f/length);else origin=forward={};
  }
  auto candidate=ss.available&&ss.candidates[hand].active?pool_equipment::readReference(ss.candidates[hand].reference):pool_equipment::Reference{};
  out<<"{\"valid\":"<<(valid?"true":"false")<<",\"origin\":["<<origin.x<<','<<origin.y<<','<<origin.z<<"],\"forward\":["<<forward.x<<','<<forward.y<<','<<forward.z<<"],\"candidate\":"<<candidate.refID<<'}';
 }
 out<<"]}";
}
void matchDiagnostics(void* a){
 if(testDir.empty())return;auto balls=arr(a,"balls");
 std::ofstream out(testDir+"\\pool-match-state.json");out<<'{';
 for(const char* key:{"mode","rules","linkSeat","linkRack","linkSite","linkReady","linkCanAct","linkSerial","linkAck","linkPlay","linkSilent","linkLast","linkWait","linkFinishing","lowest","ballOn","pointsA","pointsB","generation","frames","turn","shots","moving","finished","winner","playerGroup","opponentGroup","inhand","shotsLeft","breakShot","equipmentPause","shotPending","actorStarted","actorAimTime","actorFollow"})out<<'"'<<key<<"\":"<<num(a,key)<<',';
 out<<"\"balls\":[";
 for(int i=0;i<16;i++){if(i)out<<',';auto b=arrayIndex(balls,i);out<<'[';for(int j=0;j<5;j++){if(j)out<<',';out<<at(b,j);}out<<']';}out<<"]}";
}
