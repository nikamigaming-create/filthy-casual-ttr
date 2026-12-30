#pragma once
#include "pool_grip_data.hpp"
#include "visible_pose_adapter.hpp"
#include "../native_pose_dispatch.hpp"
// Exact native completed-pose observer. All writes are temporary local
// presentation transforms, restored before the next native pass. Inventory,
// controller wrists, arm IK and weapon ownership stay native.
namespace pool_player_pose {
struct Context {void* actor=nullptr;void* contactBall=nullptr;void* balls[16]{};bool enabled=false,leftFree=false,diagnostics=false,heldMiscCue=false,poolActive=false;bool shotReady=false,delayed=false;scene::Transform table{};float tableYaw=0;scene::Vec cueBallPos{};bool hasCueBall=false;};
using Query=Context(*)();
inline Query query=nullptr;
inline void (*firstDraw)()=nullptr;
struct Saved {void* node=nullptr;scene::Transform local{};};
inline Saved saved[31];inline unsigned savedCount=0;inline void* retainedRig=nullptr;
inline scene::Vec trackedRear{},trackedBridge{},solvedRear{},solvedBridge{};
inline bool trackedRearValid=false;
inline pool_visible::Sample sample{};inline uint64_t sequence=0,generation=1;
inline int64_t frequency=0;inline bool latched=false;
enum Phase : int { Free, Aim, Locked };
inline std::atomic<int> phase{Free};
inline std::atomic<bool> bridgeHeld{false};
inline std::atomic<bool> stanceReady{false},captureSqueeze{false},waitForRelease{false},lockClick{false};
inline std::atomic<bool> shaftSupported{false};
inline bool shotFinished=false;
inline poolcue::FollowThrough follow;
inline float drawOffset=0;
inline scene::Vec lockRear{},lockTrackedRear{},lockBridge{},lockAxis{},lockUp{};
inline void changePhase(Phase next){latched=next!=Free;phase=next;}
inline void leaveStance(){follow.reset();drawOffset=0;shotFinished=false;shaftSupported=false;changePhase(Free);stanceReady=false;lockClick=false;captureSqueeze=false;}
inline bool back(){
 const int mode=phase.load();
 if(mode==Free)return false;
 lockClick=false;
 if(mode==Locked){shotFinished=false;changePhase(Aim);}else {waitForRelease=true;leaveStance();}
 return true;
}
inline scene::Transform wristInGrip[2]{};inline void* calibratedRig=nullptr;inline void* calibratedLeaf=nullptr;inline ULONGLONG calibratedAt=0;
inline bool contactFrame=false,contactApplied=false;
inline ULONGLONG lastContactAt=0;
inline poolcue::PlantPose lastPlant{};
inline void finishStroke(){shotFinished=true;lastPlant={};}
inline const char* poseState="initial";
inline unsigned heldLateFrames=0;
// An over-budget game frame may expire eligibility, and the contact pass
// refuses any previous wrist calibration older than 150 ms. Suppress the
// sample and the swing until both hands are paired to a fresh contact.
inline bool pauseBridge(ULONGLONG now){
 if(phase.load()==Free||!poolcue::keepLine(now,lastContactAt,bridgeHeld.load(),!shotFinished))return false;
 sample={};shaftSupported=false;stanceReady=false;captureSqueeze=false;
 poseState=phase.load()==Locked?"lock-wait":"bridge-wait";++heldLateFrames;
 return true;
}
inline scene::Vec bridgeTableLocal{};
inline unsigned contactApplications=0,contactRefusals=0,contactPointCount=0,ballContactYields=0;inline char contactRootName[96]{};inline scene::Vec contactLocalLo{},contactLocalHi{};
inline scene::Transform finalWrists[2]{},gripTargets[2][2]{};inline bool gripValid[2][2]{};
inline scene::Vec rear{},bridge{},forward{};inline float bridgeDistance=0,angleDegrees=0;
inline scene::Vec vec(pool_grip_data::Vector v){return {v.x,v.y,v.z};}
inline float dot(scene::Vec a,scene::Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline scene::Vec unit(scene::Vec a){float n=scene::distance(a,{});return n>.00001f?a*(1/n):scene::Vec{};}
struct GripLine {scene::Vec rear,bridge,axis,up;float blend;};
// Socket and orientation in the solved right wrist of the authored underhand grip.
constexpr float cueTipY=-50.66993332f;
constexpr float cueLength=102.83071332f;
constexpr float strokeGripY=cueTipY+cueLength*pool_grip_data::RearGripFractionFromTip;
inline ULONGLONG cradleStart=0;
inline float cradleBlend(){
 if(phase.load()==Free)return 0.f;
 const float t=std::min(1.f,float(GetTickCount64()-cradleStart)/260.f);
 return t*t*(3.f-2.f*t);
}
inline GripLine freeLine(const scene::Transform& rw,const scene::Transform& lw){
 const float blend=cradleBlend();
 const auto up=unit(scene::rotate(rw,vec(pool_grip_data::RearUpAxis)));
 const auto straight=unit(scene::rotate(rw,vec(pool_grip_data::RearForwardAxis)));
 // Raise the tip six degrees in the relaxed carry. Both points follow the wrist.
 const auto axis=unit(straight+up*(0.10510424f*(1.f-blend)));
 return {rw.p+scene::rotate(rw,vec(pool_grip_data::RearGripPoint))*rw.scale,
         lw.p+scene::rotate(lw,vec(pool_grip_data::BridgeChannelPoint))*lw.scale+scene::Vec{0,0,1.1f*lw.scale},
         axis,up,blend};
}
inline bool supported(const Context& c,const GripLine& g,const scene::Transform&,float scale,bool active){
 if(!c.leftFree||!c.poolActive||scale<=.01f)return false;
 // Arcade "smoke-and-mirrors" bridge catch: during your turn, placing your left
 // palm anywhere at natural two-hand rifle distance (10..95 game units) from your
 // rear cue hand lets Left Trigger magnetically snap the cue into your bridge!
 const float span=scene::distance(g.bridge,g.rear);
 if(span>=10.f*scale&&span<=95.f*scale){
  if(active)return true;
  if(c.table.scale>.01f){
   const auto local=(g.bridge-c.table.p)*(1.f/c.table.scale);
   const float cs=std::cos(c.tableYaw),sn=std::sin(c.tableYaw);
   const float tx=local.x*cs-local.y*sn,ty=local.x*sn+local.y*cs;
   // Preserve a 40-unit arm reach beyond either rail, along the same
   // long X / short Y axes as the cloth and opponent stance calculations.
   if(std::abs(tx)<155.f&&std::abs(ty)<102.f&&local.z>-20.f&&local.z<75.f)return true;
  }
 }
 const auto axis=active&&dot(forward,forward)>.9f?forward:g.axis;
 const auto tip=g.rear+axis*((strokeGripY-cueTipY)*scale);
 return poolcue::braced({g.bridge.x,g.bridge.y,g.bridge.z},{g.rear.x,g.rear.y,g.rear.z},
                        {tip.x,tip.y,tip.z},{axis.x,axis.y,axis.z},cueLength,scale);
}
inline scene::Transform trackedWrist(const scene::Transform& grip,int hand){
 const auto& k=wristInGrip[hand];
 scene::Transform w{};w.scale=k.scale;w.p=grip.p+scene::rotate(grip,k.p);
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int n=0;n<3;n++)w.r[i][j]+=grip.r[i][n]*k.r[n][j];
 return w;
}
inline bool staysLocked(const GripLine& g,float scale){
 const auto d=g.rear-lockTrackedRear;
 const auto bridgeTravel=g.bridge-lockBridge;
 const poolcue::V axis{lockAxis.x,lockAxis.y,lockAxis.z};
 return poolcue::onLockedLine({bridgeTravel.x,bridgeTravel.y,bridgeTravel.z},axis,scale)&&
        poolcue::onLockedLine({d.x,d.y,d.z},axis,scale);
}
inline scene::Vec transverseUp(scene::Vec axis,scene::Vec up){
 auto projected=up-axis*dot(axis,up);
 if(dot(projected,projected)<.0001f){
  const scene::Vec fallback=std::abs(axis.z)<.9f?scene::Vec{0,0,1}:scene::Vec{0,1,0};
  projected=fallback-axis*dot(axis,fallback);
 }
 return unit(projected);
}
inline GripLine resolvedLine(GripLine g,int mode){
 if(mode==Locked){
  const float travel=std::clamp(dot(g.rear-lockTrackedRear,lockAxis),-28.f,36.f);
  g.rear=lockRear+lockAxis*travel;g.axis=lockAxis;g.up=lockUp;
 }
 else if(mode==Aim){
  const auto reach=g.bridge-g.rear;
  const float distance=scene::distance(reach,{});
  if(distance>0.001f){
   const auto previous=dot(forward,forward)>.9f?forward:g.axis;
   const auto towardBridge=reach*(poolcue::bridgeDirectionSign(dot(reach,previous),distance)/distance);
   // Adjacent hands provide no useful aiming baseline. Preserve the tip
   // direction they caught and gain steering gradually as they separate.
   const float spread=poolcue::bridgeAimWeight(distance);
   const auto initial=(spread<1.f && dot(forward,forward)>.9f)?forward:g.axis;
   const float cosine=std::clamp(dot(initial,towardBridge),-1.f,1.f);
   const auto normal=towardBridge-initial*cosine;
   const auto tangent=dot(normal,normal)>0.000001f?unit(normal):transverseUp(initial,g.up);
   const float angle=std::acos(cosine)*spread*g.blend;
   g.axis=unit(initial*std::cos(angle)+tangent*std::sin(angle));
  }
 }
 if(mode!=Free)g.rear=g.rear+g.axis*(follow.start?follow.offset(GetTickCount64()):drawOffset);
 return g;
}
inline GripLine clearCloth(GripLine g,const Context& c,int mode,float scale){
 if(c.table.scale<=.01f||scale<=.01f)return g;
 const float toTip=(strokeGripY-cueTipY)*scale;
 const float cs=std::cos(c.tableYaw),sn=std::sin(c.tableYaw);
 auto toTable=[&](scene::Vec p){
  const auto loc=(p-c.table.p)*(1.f/c.table.scale);
  return scene::Vec{loc.x*cs-loc.y*sn,loc.x*sn+loc.y*cs,loc.z};
 };
 if(mode==Locked){
  const float travel=dot(g.rear-lockRear,lockAxis);
  const float sign=travel>=0.f?1.f:-1.f;
  const float station=travel>=0.f?toTip:toTip-cueLength*scale;
  const auto point=toTable(lockRear+lockAxis*station);
  const poolcue::V along{lockAxis.x*cs-lockAxis.y*sn,lockAxis.x*sn+lockAxis.y*cs,lockAxis.z};
  const float advance=poolcue::slideClearance({point.x,point.y,point.z},along*sign,std::abs(travel)/c.table.scale);
  g.rear=lockRear+lockAxis*(sign*advance*c.table.scale);
  g.axis=lockAxis;
  return g;
 }
 // Table coordinates describe the ball centers. Cloth is one radius lower.
 const float feltZ=c.table.p.z+(27.566667f-2.666667f)*c.table.scale;
 const float railTopZ=feltZ+3.2f*c.table.scale;
 float liftZ=0.f;
 // Sample 5 stations along the shaft so neither tip nor mid-shaft can clip the felt OR outer wooden rails.
 for(float frac:{0.25f,0.45f,0.65f,0.85f,1.0f}){
  const auto pt=g.rear+g.axis*(toTip*frac);
  const auto loc=toTable(pt);
  if(!poolcue::overTableFrame(loc.x,loc.y))continue;
  const bool onFelt=poolcue::aboveCloth(loc.x,loc.y);
  const float minZ=(frac>=0.95f&&onFelt)?(feltZ+0.8f*c.table.scale):railTopZ;
  if(pt.z<minZ)liftZ=std::max(liftZ,(minZ-pt.z)/std::max(0.25f,frac));
 }
 if(liftZ<=0.f)return g;
 // Gently pitch the cue up above the felt/rails so the stick can never pass through the pool table.
 const float z=std::clamp(g.axis.z+liftZ/std::max(1.f,toTip),-1.f,1.f);
 const auto horizontal=unit({g.axis.x,g.axis.y,0});
 g.axis=horizontal*std::sqrt(std::max(0.f,1.f-z*z));g.axis.z=z;
 return g;
}
inline GripLine presentedLine(const GripLine& raw,const GripLine& tracked,const Context& c,int mode,float scale){
 // Contact uses the two calibrated grips. Use those same grips for the
 // visible shaft while aiming, too. Late wrist collision corrections can
 // otherwise push a stationary tip across the white by more than 20 cm.
 // The solved hands still decide whether the shaft is supported.
 return clearCloth(resolvedLine(mode==Free?raw:tracked,mode),c,mode,scale);
}
inline bool holdsLine(const GripLine& hands,const GripLine& line,float scale){
 const auto tip=line.rear+line.axis*((strokeGripY-cueTipY)*scale);
 return poolcue::braced({hands.bridge.x,hands.bridge.y,hands.bridge.z},{hands.rear.x,hands.rear.y,hands.rear.z},
     {tip.x,tip.y,tip.z},{line.axis.x,line.axis.y,line.axis.z},cueLength,scale);
}
inline void restore(){
 for(unsigned i=0;i<savedCount;i++)scene::local(saved[i].node)=saved[i].local;
 if(retainedRig)scene::update(retainedRig);
 for(unsigned i=0;i<savedCount;i++)scene::release(saved[i].node);
 savedCount=0;scene::release(retainedRig);retainedRig=nullptr;
}
inline void reset(){if(pool_equipment::onOwnerThread())restore();sample={};leaveStance();captureSqueeze=false;calibratedRig=calibratedLeaf=nullptr;calibratedAt=0;lastPlant={};lastContactAt=0;++generation;}
inline void save(void* node){scene::retain(node);saved[savedCount++]={node,scene::local(node)};}
inline void before(){if(pool_equipment::onOwnerThread()){restore();contactFrame=true;contactApplied=false;}}
inline bool fingers(void* wrist,int hand,void** nodes){
 const bool v120=pool_equipment::is120;
 auto table=pool_equipment::module+(hand?(ttr_field::is130()?ttr_field::revision(0x823948u,0x829948u,0x853be8u):v120?0xC55358u:0xAA9FF0u):(ttr_field::is130()?ttr_field::revision(0x823DF8u,0x829df8u,0x854098u):v120?0xC55808u:0xAAA4A0u));
 for(int i=0;i<15;i++)if(!(nodes[i]=scene::find(wrist,*reinterpret_cast<const char**>(table+i*80))))return false;
 return true;
}
inline void poseFingers(void* wrist,int hand,void** nodes){
 const bool v120=pool_equipment::is120;
 auto table=pool_equipment::module+(hand?(ttr_field::is130()?ttr_field::revision(0x823948u,0x829948u,0x853be8u):v120?0xC55358u:0xAA9FF0u):(ttr_field::is130()?ttr_field::revision(0x823DF8u,0x829df8u,0x854098u):v120?0xC55808u:0xAAA4A0u));
 for(int i=0;i<15;i++){
  save(nodes[i]);auto& t=scene::local(nodes[i]);auto base=reinterpret_cast<const scene::Transform*>(table+i*80+4);
  const auto& delta=pool_grip_data::FingerDelta[hand][i];
  for(int r=0;r<3;r++)for(int c=0;c<3;c++){t.r[r][c]=0;for(int k=0;k<3;k++)t.r[r][c]+=base->r[r][k]*delta.r[k][c];}
 }
 scene::update(wrist);
}
inline void after(bool completed){
 contactFrame=false;
 if(!pool_equipment::onOwnerThread())return;
 captureSqueeze=false;
 if(!completed){sample={};poseState="no-native-pass";leaveStance();return;}
 if(firstDraw)firstDraw();
 sample={};
 const auto c=query?query():Context{};
 // A late frame can also resume directly in a fully paired pass. Do
 // this before overwriting lastContactAt or attempting a fresh plant.
 if(phase.load()!=Free&&bridgeHeld&&!shotFinished&&poolcue::expiredPair(GetTickCount64(),lastContactAt)){
  waitForRelease=true;leaveStance();lastPlant={};
 }
 if(c.delayed&&pauseBridge(GetTickCount64()))return;
 auto rig=c.enabled?scene::root(c.actor):nullptr;
 auto leaf=rig?scene::find(rig,"PoolCue:0"):nullptr;
 if(!leaf){poseState=c.enabled?"no-cue-leaf":"no-cue-context";leaveStance();return;}
 for(auto n=leaf;n;n=scene::parent(n))if(scene::field<unsigned>(n,0x30)&1){leaveStance();return;}
 auto right=scene::find(rig,"Bip01 R Hand"),left=scene::find(rig,"Bip01 L Hand");
 void *joints[2][15]{};
 if(!right||!left||!fingers(right,1,joints[1])||!fingers(left,0,joints[0])){leaveStance();return;}
 auto rw=scene::world(right),lw=scene::world(left),oldLeaf=scene::world(leaf);
 finalWrists[0]=lw;finalWrists[1]=rw;
 {
  auto b=pool_equipment::module;const bool v120=pool_equipment::is120;
  auto manager=reinterpret_cast<void*(__cdecl*)()>(b+(v120?ttr_field::get().manager:0x141CDu))();
  for(int kind=0;kind<2;kind++)for(int hand=0;hand<2;hand++){
   auto& t=gripTargets[kind][hand];t={};t.scale=1;
   gripValid[kind][hand]=manager&&reinterpret_cast<bool(__thiscall*)(void*,bool,bool,scene::Vec*,float*)>(b+(kind?(v120?ttr_field::get().grip:0x70ACB0u):(v120?ttr_field::get().rawGrip:0x70AFC0u)))(manager,hand!=0,false,&t.p,&t.r[0][0]);
  }
 }
 if(!pool_equipment::validPose(rw)||!pool_equipment::validPose(lw)||!pool_equipment::validPose(oldLeaf)){leaveStance();return;}
 const bool calibrated=gripValid[0][0]&&gripValid[0][1]&&pool_equipment::validPose(gripTargets[0][0])&&pool_equipment::validPose(gripTargets[0][1]);
 const auto now=GetTickCount64();
 poolcue::PlantPose plant{};
 if(calibrated&&c.poolActive&&c.shotReady&&c.hasCueBall&&!shotFinished){
  const auto vec3=[](scene::Vec v){return poolcue::V{v.x,v.y,v.z};};
  plant.ball=vec3(c.cueBallPos);plant.at=now;plant.scale=oldLeaf.scale;
  for(int h=0;h<2;h++){
   const auto& g=gripTargets[0][h];
   plant.point[h]=vec3(g.p);
   plant.forward[h]=vec3(scene::rotate(g,{0,1,0}));
   plant.up[h]=vec3(scene::rotate(g,{0,0,1}));
  }
 }else if(!c.poolActive||!c.shotReady||!c.hasCueBall||shotFinished)lastPlant={};
 if(calibrated){
  // The first frame of an equip can still be the shoulder or wheel pose.
  // Sample the solved sockets again when starting a new stance. Replanting
  // in place can push a wrist into the rail. Do not feed that displacement
  // back into calibration. Live hands, clearance and support still gate play.
  const bool newCue=calibratedRig!=rig||calibratedLeaf!=leaf;
  if(newCue){leaveStance();lastPlant={};}
  const bool planting=phase.load()==Free&&bridgeHeld&&!waitForRelease&&c.shotReady&&
      supported(c,freeLine(rw,lw),lw,rw.scale,false);
  const bool same=planting&&!newCue&&plant.at&&lastPlant.equivalent(plant)&&
      scene::distance(trackedWrist(gripTargets[0][0],0).p,lw.p)<=2.24f*plant.scale&&
      scene::distance(trackedWrist(gripTargets[0][1],1).p,rw.p)<=2.24f*plant.scale;
  if(newCue||(planting&&!same)){
   lastPlant={};
   for(int h=0;h<2;h++){
    auto& g=gripTargets[0][h];auto& w=finalWrists[h];auto& k=wristInGrip[h];k={};k.scale=w.scale;
    k.p=scene::inverseRotate(g,w.p-g.p);
    for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int n=0;n<3;n++)k.r[i][j]+=g.r[n][i]*w.r[n][j];
   }
  }
  calibratedRig=rig;calibratedLeaf=leaf;calibratedAt=GetTickCount64();
 }
 if(!pool_equipment::validPose(rw)||!pool_equipment::validPose(lw)||!pool_equipment::validPose(oldLeaf)){leaveStance();return;}
 if(phase.load()!=Free&&!contactApplied&&bridgeHeld){
  poseState="no-cue-contact";stanceReady=false;shaftSupported=false;
  if(c.poolActive&&c.leftFree&&c.shotReady&&calibrated&&pauseBridge(now))return;
  if(!c.poolActive||!lastContactAt||now-lastContactAt>220)leaveStance();
  else captureSqueeze=phase.load()!=Free;
  return;
 }
 lastContactAt=now;poseState="paired";
 auto raw=freeLine(rw,lw);
 rear=raw.rear;bridge=raw.bridge;
 if(c.diagnostics&&c.table.scale>.01f){
  const auto d=(bridge-c.table.p)*(1.f/c.table.scale);
  const float cs=std::cos(c.tableYaw),sn=std::sin(c.tableYaw);
  bridgeTableLocal={d.x*cs-d.y*sn,d.x*sn+d.y*cs,d.z};
 }
 // Native collision may slow the solved wrists at the rail or on the
 // player mesh. Use the same tracked stroke reference in both passes.
 const bool trackedOK=calibratedRig==rig&&calibrated;
 const auto tracked=trackedOK?freeLine(trackedWrist(gripTargets[0][1],1),trackedWrist(gripTargets[0][0],0)):raw;
 const auto reach=bridge-rear;const float along=dot(reach,raw.axis);
 bridgeDistance=scene::distance(reach,raw.axis*along);
 angleDegrees=std::acos(std::clamp(dot(unit(reach),raw.axis),-1.f,1.f))*57.2957795f;
 int mode=phase.load();
 const bool ready=c.shotReady&&supported(c,raw,lw,rw.scale,false);
 if(mode!=Free&&(!bridgeHeld||(!c.shotReady&&!shotFinished&&!follow.hit)))leaveStance();
 else if(mode==Aim&&(!trackedOK||!supported(c,raw,lw,rw.scale,true)||!supported(c,tracked,lw,rw.scale,true)))leaveStance();
 else if(mode==Locked&&(!trackedOK||!c.leftFree))leaveStance();
 else if(mode==Locked&&!staysLocked(tracked,rw.scale)){
  // A detached hand cannot immediately acquire a free stroke while the
  // same trigger squeeze is still in progress.
  waitForRelease=true;leaveStance();
 }
 else if(mode==Locked&&!holdsLine(raw,presentedLine(raw,tracked,c,Locked,oldLeaf.scale),oldLeaf.scale))leaveStance();
 if(phase.load()==Free&&ready&&trackedOK&&bridgeHeld&&!waitForRelease&&supported(c,tracked,lw,rw.scale,true)){
  cradleStart=now;forward=raw.axis;changePhase(Aim);
 }
 if(lockClick&&phase.load()==Aim&&raw.blend>=1.f&&c.shotReady&&trackedOK){
  lockClick=false;
  auto aim=presentedLine(raw,tracked,c,Aim,oldLeaf.scale);
  lockRear=aim.rear;lockTrackedRear=tracked.rear;lockBridge=tracked.bridge;lockAxis=aim.axis;lockUp=aim.up;
  changePhase(Locked);
  if(pool_options::values[pool_options::Feedback])
   pool_feedback::pending.set(0,pool_feedback::lockPulse,GetTickCount64());
 }
 mode=phase.load();
 stanceReady=ready;
 captureSqueeze=mode!=Free;
 auto line=presentedLine(raw,tracked,c,mode,oldLeaf.scale);
 rear=line.rear;forward=line.axis;auto up=line.up;
 up=transverseUp(forward,up);auto x=unit(scene::cross(forward,up));
 // Vanilla mesh: thin tip is -Y; +Z is the transverse roll reference.
 // x = (-forward) cross up gives a proper right-handed mesh basis.
 x=x*(-1);scene::Vec axes[]{x,forward*(-1),up};
 scene::Transform wanted{};wanted.scale=oldLeaf.scale;
 for(int col=0;col<3;col++){wanted.r[0][col]=axes[col].x;wanted.r[1][col]=axes[col].y;wanted.r[2][col]=axes[col].z;}
 wanted.p=rear-scene::rotate(wanted,{0,strokeGripY,0})*wanted.scale;
 auto weapon=scene::parent(leaf);
 if(!weapon||(strcmp(scene::name(weapon),"PoolCue")&&strcmp(scene::name(weapon),"FC_PrizeFrame")))weapon=leaf;
 // Move the real weapon hierarchy as one rigid body; derive its correction
 // from the actual leaf/root frames instead of assuming an identity NIF root.
 auto oldRoot=scene::world(weapon);scene::Transform correction{},newRoot{};
 correction.scale=1;
 for(int r=0;r<3;r++)for(int col=0;col<3;col++)for(int k=0;k<3;k++)correction.r[r][col]+=wanted.r[r][k]*oldLeaf.r[col][k];
 newRoot.p=wanted.p+scene::rotate(correction,oldRoot.p-oldLeaf.p);newRoot.scale=oldRoot.scale;
 for(int r=0;r<3;r++)for(int col=0;col<3;col++)for(int k=0;k<3;k++)newRoot.r[r][col]+=correction.r[r][k]*oldRoot.r[k][col];
 retainedRig=rig;scene::retain(rig);
 poseFingers(right,1,joints[1]);
 if(latched)poseFingers(left,0,joints[0]);
 save(weapon);
 if(!scene::setWorld(weapon,newRoot)){restore();leaveStance();return;}
 sample.pose=sample.leafPose=scene::world(leaf);sample.leaf=reinterpret_cast<uintptr_t>(leaf);
 trackedRear=tracked.rear;trackedBridge=tracked.bridge;trackedRearValid=trackedOK;
 solvedRear=raw.rear;solvedBridge=raw.bridge;
 // Observe both solved hands separately from the controller transforms.
 // A collision-displaced wrist cannot shoot a cue that it no longer holds.
 const auto tip=line.rear+line.axis*((strokeGripY-cueTipY)*sample.pose.scale);
 shaftSupported=holdsLine(raw,line,sample.pose.scale)&&poolcue::touchingShaft(
   {raw.rear.x,raw.rear.y,raw.rear.z},{tip.x,tip.y,tip.z},{line.axis.x,line.axis.y,line.axis.z},
   cueLength*sample.pose.scale,8.4f*sample.pose.scale);
 if(mode==Aim&&shaftSupported&&plant.at&&raw.blend>=1.f)lastPlant=plant;
 else if(mode==Locked&&shaftSupported&&lastPlant.equivalent(plant)){
  // A player may hold a line while sighting. Refresh the time only when
  // both measured grips still match the original, without moving the anchor.
  lastPlant.at=now;
 }
 sample.stamp={generation,++sequence,pool_visible::clock(),sample.leaf,0,0x4346,1};
}
// The native contact solver must consume the SAME pool grip as presentation.
// 119A085A: 16A356 -> 16BB50 consumes cached local geometry through root+68,
// publishing both world points and their frame for the active object-history slot.
// Only that borrowed transform is replaced for the original call; native world
// collision/hand IK still solve.
using ContactPoints=void(__cdecl*)(const scene::Vec*);
inline ContactPoints originalPoints=nullptr;
inline unsigned char* activeObjectSlot(unsigned char* b){
 const bool v120=pool_equipment::is120;
 int slot=scene::field<int>(b,ttr_field::is130()?ttr_field::revision(0x14DA9F8u,0x14e04b8u,0x17aab68u):v120?0x15F3808u:0x12FFEB0u);
 return slot>=0&&slot<=1?b+(ttr_field::is130()?ttr_field::revision(0x14CEE48u,0x14d4908u,0x179efb8u):v120?0x15E7C90u:0x12F4348u)+slot*(ttr_field::is130()?0x5710u:v120?0x5708u:0x5700u):nullptr;
}
inline bool contactPose(void*& root,scene::Transform& wanted){
 if(!contactFrame||!pool_equipment::onOwnerThread()||!calibratedAt||GetTickCount64()-calibratedAt>150)return false;
 const auto c=query?query():Context{};auto rig=c.enabled?scene::root(c.actor):nullptr;
 if(!rig||rig!=calibratedRig)return false;
 auto leaf=scene::find(rig,"PoolCue:0");if(!leaf||leaf!=calibratedLeaf)return false;
 for(auto n=leaf;n;n=scene::parent(n))if(scene::field<unsigned>(n,0x30)&1)return false;
 auto b=pool_equipment::module;const bool v120=pool_equipment::is120;
 if(scene::field<int>(b,ttr_field::is130()?ttr_field::revision(0x14DA9F8u,0x14e04b8u,0x17aab68u):v120?0x15F3808u:0x12FFEB0u)!=0||(!v120&&scene::field<int>(b,0x1035984)!=1))return false;
 auto slot=activeObjectSlot(b);if(!slot)return false;
 root=scene::field<void*>(slot,0);
 // Cached point cloud must belong to this exact cue subtree, never the actor.
 bool ancestor=false;for(auto n=leaf;n&&n!=rig;n=scene::parent(n))if(n==root){ancestor=true;break;}
 if(!ancestor||!pool_equipment::readable(root,0x9C))return false;
 auto manager=reinterpret_cast<void*(__cdecl*)()>(b+(v120?ttr_field::get().manager:0x141CDu))();if(!manager)return false;
 scene::Transform w[2]{};
 for(int h=0;h<2;h++){
  scene::Transform g{};g.scale=1;
  if(!reinterpret_cast<bool(__thiscall*)(void*,bool,bool,scene::Vec*,float*)>(b+(v120?ttr_field::get().rawGrip:0x70AFC0u))(manager,h!=0,false,&g.p,&g.r[0][0])||!pool_equipment::validPose(g))return false;
  w[h]=trackedWrist(g,h);
 }
 auto raw=freeLine(w[1],w[0]);
 int mode=phase.load();
 if(!bridgeHeld||(!c.shotReady&&!shotFinished&&!follow.hit))mode=Free;
 if(mode==Aim&&!supported(c,raw,w[0],w[1].scale,true))mode=Free;
 if(mode==Locked&&(!c.leftFree||!staysLocked(raw,w[1].scale)))mode=Free;
 auto line=presentedLine(raw,raw,c,mode,scene::world(leaf).scale);
 auto rearPoint=line.rear,axis=line.axis,up=line.up;up=transverseUp(axis,up);
 scene::Vec axes[]{unit(scene::cross(axis,up))*(-1),axis*(-1),up};
 auto oldLeaf=scene::world(leaf),oldRoot=scene::world(root);if(!pool_equipment::validPose(oldLeaf)||!pool_equipment::validPose(oldRoot))return false;
 scene::Transform target{},delta{};target.scale=oldLeaf.scale;
 for(int j=0;j<3;j++){target.r[0][j]=axes[j].x;target.r[1][j]=axes[j].y;target.r[2][j]=axes[j].z;}
 target.p=rearPoint-scene::rotate(target,{0,strokeGripY,0})*target.scale;
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int n=0;n<3;n++)delta.r[i][j]+=target.r[i][n]*oldLeaf.r[j][n];
 wanted={};wanted.scale=oldRoot.scale;wanted.p=target.p+scene::rotate(delta,oldRoot.p-oldLeaf.p);
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int n=0;n<3;n++)wanted.r[i][j]+=delta.r[i][n]*oldRoot.r[n][j];
 return pool_equipment::validPose(wanted);
}
inline void __cdecl points(const scene::Vec* anchor){
 void* root=nullptr;scene::Transform wanted{},old{};bool changed=contactPose(root,wanted);
 if(changed){
  contactApplied=true;
  if(query&&query().diagnostics){
   strncpy_s(contactRootName,scene::name(root),_TRUNCATE);auto slot=activeObjectSlot(pool_equipment::module);
   auto begin=slot?scene::field<scene::Vec*>(slot,0x28):nullptr,end=slot?scene::field<scene::Vec*>(slot,0x2C):nullptr;
   auto count=(reinterpret_cast<uintptr_t>(end)-reinterpret_cast<uintptr_t>(begin))/sizeof(scene::Vec);
   contactPointCount=0;
   if(end>=begin&&count>0&&count<=4096&&pool_equipment::readable(begin,count*sizeof(scene::Vec))){
    contactPointCount=unsigned(count);contactLocalLo=contactLocalHi=begin[0];
    for(unsigned i=1;i<count;i++)for(int k=0;k<3;k++){(&contactLocalLo.x)[k]=std::min((&contactLocalLo.x)[k],(&begin[i].x)[k]);(&contactLocalHi.x)[k]=std::max((&contactLocalHi.x)[k],(&begin[i].x)[k]);}
   }
  }
  old=scene::world(root);scene::field<scene::Transform>(root,0x68)=wanted;++contactApplications;}else ++contactRefusals;
 __try{originalPoints(anchor);}__finally{if(changed)scene::field<scene::Transform>(root,0x68)=old;}
}
// The active table ball is keyframed under the pool rules. Its actual tip
// sweep must own cue strikes; native weapon avoidance must not repel the cue
// before that contact. This existing per-object flag excludes ONLY primary
// weapon samples. Both hands, other balls, and table/world collision stay native.
using Solve=void(__cdecl*)(void*,bool,float,unsigned,unsigned);
inline Solve originalSolve=nullptr;
struct BallFlag {void* candidate=nullptr;unsigned offset=0;unsigned char value=0;};
inline unsigned yieldBall(void* actor,bool right,BallFlag* savedFlags){
 if(!right||!bridgeHeld||!pool_equipment::onOwnerThread())return 0;
 auto b=pool_equipment::module;
 const auto c=query?query():Context{};
 if((!c.enabled&&!c.heldMiscCue)||c.actor!=actor||!c.contactBall)return 0;
 if(!c.heldMiscCue){
  if(phase.load()==Free||!contactFrame||!contactApplied||!calibratedAt||GetTickCount64()-calibratedAt>150||(!pool_equipment::is120&&scene::field<int>(b,0x1035984)!=1)||scene::root(actor)!=calibratedRig)return 0;
  auto leaf=scene::find(calibratedRig,"PoolCue:0");if(!leaf||leaf!=calibratedLeaf)return 0;
  for(auto n=leaf;n;n=scene::parent(n))if(scene::field<unsigned>(n,0x30)&1)return 0;
 }
 pool_equipment::Reference ballRefs[16]{};unsigned validBalls=0;
 for(int i=0;i<16;i++){
  void* ref=c.balls[i]?c.balls[i]:(i==0?c.contactBall:nullptr);
  if(!ref)continue;
  auto r=pool_equipment::readReference(ref);
  if(r.poseValid&&r.misc)ballRefs[validBalls++]=r;
 }
 if(!validBalls)return 0;
 const bool v120=pool_equipment::is120;
 auto begin=scene::field<void**>(b,ttr_field::is130()?ttr_field::revision(0x14D9C68u,0x14df728u,0x17a9dd8u):v120?0x15F2AA0u:0x12FF148u),end=scene::field<void**>(b,ttr_field::is130()?ttr_field::revision(0x14D9C6Cu,0x14df72cu,0x17a9ddcu):v120?0x15F2AA4u:0x12FF14Cu);
 const auto first=reinterpret_cast<uintptr_t>(begin),last=reinterpret_cast<uintptr_t>(end);
 if(last<first||(last-first)%sizeof(void*)||(last-first)/sizeof(void*)>4096||!pool_equipment::readable(begin,last-first))return 0;
 unsigned count=0;
 for(auto it=begin;it!=end&&count<64;it++){
  auto candidate=*it;if(!pool_equipment::readable(candidate,0x204))continue;
  auto candRef=scene::field<void*>(candidate,0),candRoot=scene::field<void*>(candidate,4);
  bool match=false;
  for(unsigned j=0;j<validBalls;j++)if(candRef==ballRefs[j].reference&&candRoot==ballRefs[j].root){match=true;break;}
  if(!match)continue;
  for(unsigned off:{0x1FDu,0x1FEu,0x1FFu,0x200u}){
   if(count>=64)break;
   auto& enabled=scene::field<unsigned char>(candidate,off);
   if(enabled){savedFlags[count++]={candidate,off,enabled};enabled=0;}
  }
 }
 return count;
}
inline void __cdecl solve(void* actor,bool right,float dt,unsigned opaque4,unsigned opaque5){
 BallFlag flags[64]{};unsigned count=yieldBall(actor,right,flags);ballContactYields+=count;
 __try{originalSolve(actor,right,dt,opaque4,opaque5);}
 __finally{for(unsigned i=0;i<count;i++)scene::field<unsigned char>(flags[i].candidate,flags[i].offset)=flags[i].value;}
}
using HeightOffsetFn=float(__thiscall*)(void*);
inline HeightOffsetFn originalHeightOffset=nullptr;
inline float __fastcall steadyPoolHeightOffset(void* manager,void*){
 if(!originalHeightOffset)return 0.f;
 const auto c=query?query():Context{};
 if(!c.poolActive)return originalHeightOffset(manager);
 using HeightBridge=float(__cdecl*)(float);
 static HeightBridge seatedHeight=[]()->HeightBridge{
  auto m=GetModuleHandleW(L"SeatedControls.dll");
  return m?reinterpret_cast<HeightBridge>(GetProcAddress(m,"SC_Height")):nullptr;
 }();
 const float scOffset=seatedHeight?seatedHeight(0.f):0.f;
 if(scOffset>0.25f)return 0.22f;
 auto b=pool_equipment::module;
 auto settings=reinterpret_cast<unsigned char*(__cdecl*)()>(b+(pool_equipment::is120?ttr_field::get().settings:0xA0B70u))();
 if(!settings)return originalHeightOffset(manager);
 // Both field INI loaders and both native height getters use +C0.
 const float calibratedHead=scene::field<float>(settings,pool_equipment::is120?0xC0:0xB0);
 if(calibratedHead<=0.30f)return 0.f;
 return std::max(0.f,1.42f-calibratedHead);
}
inline bool installContact130(unsigned char* b){
 // The two contact callbacks remain cdecl (one and five arguments).
 // The height query lost its import thunk. Redirect only the three
 // checked body callers, preserving its original ECX receiver and ST0.
 const unsigned point=ttr_field::revision(0xcef5b,0xcefab,0xd04cb),solver=ttr_field::revision(0xcf3c8,0xcf418,0xd0938),height=ttr_field::revision(0x5e7e10,0x5ecee0,0x614b20);
 const unsigned pointTarget=ttr_field::revision(0xcff80,0xcffd0,0xd1500),solveTarget=ttr_field::revision(0xc43e0,0xc4430,0xc5900);
 const unsigned char stride[]={0x69,0xce,0x10,0x57,0,0,0x83,0xc4,4,0x81,0xc1};
 const unsigned char clean[]={0x8b,0x4c,0x24,0x54,0x83,0xc4,0x14};
 const unsigned char prologue[]={0x83,0xec,0x0c,0x53,0x56,0x8b,0xf1};
 const unsigned char heightSample[]={0xf3,0x0f,0x10,0x80,0xc0,0,0,0};
 if(memcmp(b+point+5,stride,sizeof stride)||memcmp(b+solver+5,clean,sizeof clean)||
    *reinterpret_cast<unsigned char**>(b+point+16)!=b+ttr_field::revision(0x14cee48,0x14d4908,0x179efb8)||
    *reinterpret_cast<unsigned char**>(b+pointTarget+14)!=b+ttr_field::revision(0x14da9f8,0x14e04b8,0x17aab68)||
    memcmp(b+height+5,prologue,sizeof prologue)||memcmp(b+height+25,heightSample,sizeof heightSample))return false;
 struct Site{unsigned rva,original;void* handler;DWORD old=0;};
 Site sites[]={{point,pointTarget,reinterpret_cast<void*>(&points)},
               {solver,solveTarget,reinterpret_cast<void*>(&solve)},
               {ttr_field::revision(0x291da,0x2920a,0x2944a),height,reinterpret_cast<void*>(&steadyPoolHeightOffset)},
               {ttr_field::revision(0x2b3bf,0x2b3df,0x2b61f),height,reinterpret_cast<void*>(&steadyPoolHeightOffset)},
               {ttr_field::revision(0x2b5de,0x2b5fe,0x2b83e),height,reinterpret_cast<void*>(&steadyPoolHeightOffset)}};
 for(auto& s:sites)if(b[s.rva]!=0xe8||b+s.rva+5+*reinterpret_cast<int*>(b+s.rva+1)!=b+s.original)return false;
 unsigned ready=0;
 for(auto& s:sites){
  if(!VirtualProtect(b+s.rva,5,PAGE_EXECUTE_READWRITE,&s.old))break;
  ++ready;
 }
 const bool all=ready==sizeof(sites)/sizeof(sites[0]);
 if(all){
  originalPoints=reinterpret_cast<ContactPoints>(b+pointTarget);
  originalSolve=reinterpret_cast<Solve>(b+solveTarget);
  originalHeightOffset=reinterpret_cast<HeightOffsetFn>(b+height);
  for(auto& s:sites){
   const int d=int(static_cast<unsigned char*>(s.handler)-(b+s.rva+5));
   memcpy(b+s.rva+1,&d,4);FlushInstructionCache(GetCurrentProcess(),b+s.rva,5);
  }
 }
 while(ready){auto& s=sites[--ready];DWORD ignored;VirtualProtect(b+s.rva,5,s.old,&ignored);}
 return all;
}
inline bool installContact(){
 if(originalPoints&&originalSolve&&originalHeightOffset)return true;auto b=pool_equipment::module;if(!b)return false;
 const bool v120=pool_equipment::is120;
 if(ttr_field::is130())return installContact130(b);
 const unsigned pointRva=v120?0x17DC57u:0x16A356u,solveRva=v120?0x17E001u:0x16A701u,solveTailRva=v120?0x17E00Cu:0x16A70Cu;
 const unsigned heightThunkRva=v120?0x1834Au:0x1516Du,heightEntryRva=v120?0x894380u:0x702A60u;
 const unsigned pointTarget=v120?0x17F4B0u:0x16BB50u,solveTarget=v120?0x172910u:0x15F2A0u;
 const unsigned char pointCall117[]={0xE8,0xF5,0x17,0,0,0x69,0xCF,0,0x57,0,0,0x83,0xC4,0x04};
 const unsigned char pointCall120[]={0xE8,0x54,0x18,0,0,0x69,0xCF,8,0x57,0,0,0x83,0xC4,0x04};
 const unsigned char solveCall117[]={0xE8,0x9A,0x4B,0xFF,0xFF};
 const unsigned char solveCall120[]={0xE8,0x0A,0x49,0xFF,0xFF};
 const unsigned char solveTail[]={0x83,0xC4,0x14};
 const unsigned char heightThunk117[]={0xE9,0xEE,0xD8,0x6E,0x00};
 const unsigned char heightThunk120[]={0xE9,0x31,0xC0,0x87,0x00};
 const unsigned char heightEntry[]={0x83,0xEC,0x0C,0x53,0x56,0x8B,0xF1};
 if(memcmp(b+pointRva,v120?pointCall120:pointCall117,14)||memcmp(b+solveRva,v120?solveCall120:solveCall117,5)||memcmp(b+solveTailRva,solveTail,sizeof solveTail)||memcmp(b+heightThunkRva,v120?heightThunk120:heightThunk117,5)||memcmp(b+heightEntryRva,heightEntry,sizeof heightEntry))return false;
 DWORD oldPoint=0,oldSolve=0,oldHeight=0;
 if(!VirtualProtect(b+pointRva,5,PAGE_EXECUTE_READWRITE,&oldPoint))return false;
 if(!VirtualProtect(b+solveRva,5,PAGE_EXECUTE_READWRITE,&oldSolve)){DWORD ignored;VirtualProtect(b+pointRva,5,oldPoint,&ignored);return false;}
 if(!VirtualProtect(b+heightThunkRva,5,PAGE_EXECUTE_READWRITE,&oldHeight)){DWORD ignored;VirtualProtect(b+solveRva,5,oldSolve,&ignored);VirtualProtect(b+pointRva,5,oldPoint,&ignored);return false;}
 originalPoints=reinterpret_cast<ContactPoints>(b+pointTarget);originalSolve=reinterpret_cast<Solve>(b+solveTarget);originalHeightOffset=reinterpret_cast<HeightOffsetFn>(b+heightEntryRva);
 *reinterpret_cast<int*>(b+pointRva+1)=int(reinterpret_cast<unsigned char*>(&points)-(b+pointRva+5));
 *reinterpret_cast<int*>(b+solveRva+1)=int(reinterpret_cast<unsigned char*>(&solve)-(b+solveRva+5));
 *reinterpret_cast<int*>(b+heightThunkRva+1)=int(reinterpret_cast<unsigned char*>(&steadyPoolHeightOffset)-(b+heightThunkRva+5));
 FlushInstructionCache(GetCurrentProcess(),b+pointRva,5);FlushInstructionCache(GetCurrentProcess(),b+solveRva,5);FlushInstructionCache(GetCurrentProcess(),b+heightThunkRva,5);
 DWORD ignored;VirtualProtect(b+heightThunkRva,5,oldHeight,&ignored);VirtualProtect(b+solveRva,5,oldSolve,&ignored);VirtualProtect(b+pointRva,5,oldPoint,&ignored);return true;
}
inline bool install(Query fn){
 if(!pool_equipment::onOwnerThread())return false;
 LARGE_INTEGER f{};if(!QueryPerformanceFrequency(&f)||f.QuadPart<=0)return false;frequency=f.QuadPart;
 auto b=pool_equipment::module;const bool v120=pool_equipment::is120;
 for(int h=0;h<2;h++)for(int i=0;i<15;i++){
  char expected[40];int finger=i/3,joint=i%3;
  if(!finger)sprintf_s(expected,"Bip01 %c Thumb1%s",h?'R':'L',joint==0?"":joint==1?"1":"2");
  else if(joint)sprintf_s(expected,"Bip01 %c Finger%d%d",h?'R':'L',finger,joint);
  else sprintf_s(expected,"Bip01 %c Finger%d",h?'R':'L',finger);
  auto row=b+(h?(ttr_field::is130()?ttr_field::revision(0x823948u,0x829948u,0x853be8u):v120?0xC55358u:0xAA9FF0u):(ttr_field::is130()?ttr_field::revision(0x823DF8u,0x829df8u,0x854098u):v120?0xC55808u:0xAAA4A0u))+i*80;
  if(strcmp(*reinterpret_cast<const char**>(row),expected)||*reinterpret_cast<int*>(row+72)!=finger||*reinterpret_cast<int*>(row+76)!=joint)return false;
 }
 if(!installContact())return false;
 query=fn;return native_pose_dispatch::subscribe(before,after);
}
inline bool read(pool_visible::Sample& out){
 out=sample;return pool_equipment::onOwnerThread()&&out.stamp.epoch==generation&&pool_visible::fresh(out.stamp,pool_visible::clock(),frequency)&&pool_equipment::validPose(out.pose);
}
}
