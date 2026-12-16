// Read-only guide. Only the physical stroke handler may commit the player's shot.
void cancelPlanner(const char* reason){
 if(!plannerVisible.exchange(false))return;
 poolplan_visual::hide();
 if(!testDir.empty())std::ofstream(testDir+"\\pool-planner.json")<<"{\"visible\":0,\"reason\":\""<<reason<<"\"}";
}
void updatePlanner(void* a,void* root,const scene::Transform& t,float yaw,void* rig,
                   const pool_visible::Sample& sample,scene::Vec ballWorld){
 auto head=scene::find(rig,"Bip01 Head");
 auto cue=scene::find(rig,"PoolCue:0");
 if(!head||!cue||!(t.scale>0))return cancelPlanner("missing rig");
 for(auto n=cue;n;n=scene::parent(n))if(scene::field<unsigned>(n,0x30)&1)return cancelPlanner("hidden");
 auto pose=sample.pose;
 auto axis=poolplan_visual::unit(scene::rotate(pose,{0,-1,0}));
 auto tip=pose.p+axis*(50.66993332f*pose.scale);
 auto delta=ballWorld-tip;
 float along=pool_player_pose::dot(delta,axis);
 if(!(along>.5f*t.scale&&along<34.f*t.scale&&scene::distance(delta,axis*along)<4.f*t.scale&&
      std::abs(axis.z)<.55f&&pool_player_pose::dot(ballWorld-scene::world(head).p,axis)>0))
  return cancelPlanner("alignment");
 static ULONGLONG last=0;
 auto now=GetTickCount64();
 if(plannerVisible.load()&&now-last<33)return;
 last=now;
 auto source=arr(a,"balls");
 poolplan::Table current{};
 for(int i=0;i<16;i++){
  auto b=arrayIndex(source,i);
  if(!b)return cancelPlanner("missing ball");
  current[i]={{at(b,0),at(b,1)},{at(b,2),at(b,3)},at(b,4)!=0};
  if(!std::isfinite(current[i].p.x)||!std::isfinite(current[i].p.y))return cancelPlanner("invalid ball");
 }
 if(!current[0].live)return cancelPlanner("cue ball");
 float cs=std::cos(yaw),sn=std::sin(yaw);
 poolplan::V dir{axis.x*cs-axis.y*sn,-axis.x*sn-axis.y*cs};
 dir=dir*(1./poolplan::length(dir));
 constexpr double speed=750.;
 auto result=poolplan::predict(current,dir,speed);
 if(!poolplan_visual::draw(root,t,yaw,result)){
  poolplan_visual::hide();
  return cancelPlanner("unavailable");
 }
 plannerVisible=true;
 if(!testDir.empty()){
  std::ofstream o(testDir+"\\pool-planner.json");
  o<<"{\"visible\":1,\"shown\":"<<poolplan_visual::shown<<",\"speed\":"<<speed
   <<",\"direction\":["<<dir.x<<','<<dir.y<<"],\"firstHit\":"<<result.firstHit
   <<",\"contact\":["<<result.contact.x<<','<<result.contact.y<<"]}";
 }
}
