#pragma once
#include "pool_grip_data.hpp"
#include "visible_pose_adapter.hpp"
#include "../native_pose_dispatch.hpp"
// Exact native completed-pose observer. All writes are temporary local
// presentation transforms, restored before the next native pass. Inventory,
// controller wrists, arm IK and weapon ownership stay native.
namespace pool_player_pose {
struct Context {void* actor=nullptr;void* contactBall=nullptr;bool enabled=false,leftFree=false,diagnostics=false;float leftGrip=0;};
using Query=Context(*)();
inline Query query=nullptr;
struct Saved {void* node=nullptr;scene::Transform local{};};
inline Saved saved[31];inline unsigned savedCount=0;inline void* retainedRig=nullptr;
inline pool_visible::Sample sample{};inline uint64_t sequence=0,generation=1;
inline int64_t frequency=0;inline bool latched=false;
inline std::atomic<bool> captureSqueeze{false};
inline scene::Transform wristInGrip[2]{};inline void* calibratedRig=nullptr;inline void* calibratedLeaf=nullptr;inline ULONGLONG calibratedAt=0;
inline bool contactFrame=false,contactApplied=false;
inline unsigned contactApplications=0,contactRefusals=0,contactPointCount=0,ballContactYields=0;inline char contactRootName[96]{};inline scene::Vec contactLocalLo{},contactLocalHi{};
inline scene::Transform finalWrists[2]{},gripTargets[2][2]{};inline bool gripValid[2][2]{};
inline scene::Vec rear{},bridge{},forward{};inline float bridgeDistance=0,angleDegrees=0;
inline scene::Vec vec(pool_grip_data::Vector v){return {v.x,v.y,v.z};}
inline float dot(scene::Vec a,scene::Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline scene::Vec unit(scene::Vec a){float n=scene::distance(a,{});return n>.00001f?a*(1/n):scene::Vec{};}
inline void restore(){
 for(unsigned i=0;i<savedCount;i++)scene::local(saved[i].node)=saved[i].local;
 if(retainedRig)scene::update(retainedRig);
 for(unsigned i=0;i<savedCount;i++)scene::release(saved[i].node);
 savedCount=0;scene::release(retainedRig);retainedRig=nullptr;
}
inline void reset(){if(pool_equipment::onOwnerThread())restore();sample={};latched=false;captureSqueeze=false;calibratedRig=calibratedLeaf=nullptr;calibratedAt=0;++generation;}
inline void save(void* node){scene::retain(node);saved[savedCount++]={node,scene::local(node)};}
inline void before(){if(pool_equipment::onOwnerThread()){restore();contactFrame=true;contactApplied=false;}}
inline bool fingers(void* wrist,int hand,void** nodes){
 auto table=pool_equipment::module+(hand?0xA2CFB0:0xA2D460);
 for(int i=0;i<15;i++)if(!(nodes[i]=scene::find(wrist,*reinterpret_cast<const char**>(table+i*80))))return false;
 return true;
}
inline void poseFingers(void* wrist,int hand,void** nodes){
 auto table=pool_equipment::module+(hand?0xA2CFB0:0xA2D460);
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
 if(!completed){sample={};latched=false;return;}
 const auto previous=sample;sample={};
 const auto c=query?query():Context{};
 auto rig=c.enabled?scene::root(c.actor):nullptr;
 auto leaf=rig?scene::find(rig,"PoolCue:0"):nullptr;
 if(!leaf){latched=false;return;}
 for(auto n=leaf;n;n=scene::parent(n))if(scene::field<unsigned>(n,0x30)&1){latched=false;return;}
 auto right=scene::find(rig,"Bip01 R Hand"),left=scene::find(rig,"Bip01 L Hand");
 void *joints[2][15]{};
 if(!right||!left||!fingers(right,1,joints[1])||!fingers(left,0,joints[0])){latched=false;return;}
 auto rw=scene::world(right),lw=scene::world(left),oldLeaf=scene::world(leaf);
 finalWrists[0]=lw;finalWrists[1]=rw;
 {
  auto b=pool_equipment::module;auto manager=reinterpret_cast<void*(__cdecl*)()>(b+0x13903)();
  for(int kind=0;kind<2;kind++)for(int hand=0;hand<2;hand++){
   auto& t=gripTargets[kind][hand];t={};t.scale=1;
   gripValid[kind][hand]=manager&&reinterpret_cast<bool(__thiscall*)(void*,bool,bool,scene::Vec*,float*)>(b+(kind?0x6949C0:0x694CD0))(manager,hand!=0,false,&t.p,&t.r[0][0]);
  }
 }
 if(!pool_equipment::validPose(rw)||!pool_equipment::validPose(lw)||!pool_equipment::validPose(oldLeaf)){latched=false;return;}
 if(gripValid[1][0]&&gripValid[1][1]&&pool_equipment::validPose(gripTargets[1][0])&&pool_equipment::validPose(gripTargets[1][1])){
  for(int h=0;h<2;h++){
   auto& g=gripTargets[1][h];auto& w=finalWrists[h];auto& k=wristInGrip[h];k={};k.scale=w.scale;
   k.p=scene::inverseRotate(g,w.p-g.p);
   for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int n=0;n<3;n++)k.r[i][j]+=g.r[n][i]*w.r[n][j];
  }
  calibratedRig=rig;calibratedLeaf=leaf;calibratedAt=GetTickCount64();
 }
 if(!pool_equipment::validPose(rw)||!pool_equipment::validPose(lw)||!pool_equipment::validPose(oldLeaf)){latched=false;return;}
 if(!contactApplied){latched=false;return;}
 if(previous.stamp.root!=reinterpret_cast<uintptr_t>(leaf))latched=false;
 rear=rw.p+scene::rotate(rw,vec(pool_grip_data::RearGripPoint))*rw.scale;
 bridge=lw.p+scene::rotate(lw,vec(pool_grip_data::BridgeChannelPoint))*lw.scale;
 auto nativeForward=unit(scene::rotate(rw,vec(pool_grip_data::RearForwardAxis)));
 auto reach=bridge-rear;float along=dot(reach,nativeForward);
 bridgeDistance=scene::distance(reach,nativeForward*along);
 auto candidate=unit(reach);float cosine=std::clamp(dot(candidate,nativeForward),-1.f,1.f);
 angleDegrees=std::acos(cosine)*57.2957795f;
 // A nearby squeeze engages the bridge; the rear hand still owns the axial
 // position. No distant snapping or stretching either tracked wrist.
 auto leftAxis=unit(scene::rotate(lw,vec(pool_grip_data::ShaftAxis[0])));
 auto leftNormal=unit(scene::rotate(lw,vec(pool_grip_data::BridgePlaneNormal)));
 auto rearUp=unit(scene::rotate(rw,vec(pool_grip_data::RearUpAxis)));
 bool aligned=dot(leftAxis,nativeForward)>(latched?.8660254f:.9396926f)&&dot(leftNormal,rearUp)>.7071068f;
 bool canBridge=c.leftFree&&aligned&&along>18*rw.scale&&along<80*rw.scale&&cosine>.990268f;
 // A near bridge owns only this squeeze until release; native two-hand melee
 // support must not simultaneously lock the wrist/shaft. All other grabs pass.
 // Reserve a nearby bridge squeeze even while the hand is rotating into
 // place. Otherwise native melee support can seize that same press first.
 captureSqueeze=c.leftFree&&along>18*rw.scale&&along<80*rw.scale&&bridgeDistance<7.f*rw.scale;
 if(latched){if(!canBridge||c.leftGrip<.2f||bridgeDistance>6*rw.scale)latched=false;}
 else if(canBridge&&c.leftGrip>.45f&&bridgeDistance<3*rw.scale)latched=true;
 forward=latched?candidate:nativeForward;
 auto up=scene::rotate(rw,vec(pool_grip_data::RearUpAxis));
 up=unit(up-forward*dot(up,forward));auto x=unit(scene::cross(forward,up));
 // Vanilla mesh: thin tip is -Y; +Z is the transverse roll reference.
 // x = (-forward) cross up gives a proper right-handed mesh basis.
 x=x*(-1);scene::Vec axes[]{x,forward*(-1),up};
 scene::Transform wanted{};wanted.scale=oldLeaf.scale;
 for(int col=0;col<3;col++){wanted.r[0][col]=axes[col].x;wanted.r[1][col]=axes[col].y;wanted.r[2][col]=axes[col].z;}
 constexpr float tipY=-50.66993332f,buttY=52.16078f;
 constexpr float gripY=tipY+(buttY-tipY)*pool_grip_data::RearGripFractionFromTip;
 wanted.p=rear-scene::rotate(wanted,{0,gripY,0})*wanted.scale;
 auto weapon=scene::parent(leaf);
 if(!weapon||strcmp(scene::name(weapon),"PoolCue"))weapon=leaf;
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
 if(!scene::setWorld(weapon,newRoot)){restore();latched=false;return;}
 sample.pose=sample.leafPose=scene::world(leaf);sample.leaf=reinterpret_cast<uintptr_t>(leaf);
 sample.stamp={generation,++sequence,pool_visible::clock(),sample.leaf,0,0x4346,1};
}
// The native contact solver must consume the SAME pool grip as presentation.
// 7EB72860: 160F3A ->162550 consumes cached local geometry through root+68,
// publishing both world points and their frame. Only that borrowed transform
// is replaced for the original call; native world collision/hand IK still solve.
using ContactPoints=void(__cdecl*)(const scene::Vec*);
inline ContactPoints originalPoints=nullptr;
inline bool contactPose(void*& root,scene::Transform& wanted){
 if(!contactFrame||!pool_equipment::onOwnerThread()||!calibratedAt||GetTickCount64()-calibratedAt>150)return false;
 const auto c=query?query():Context{};auto rig=c.enabled?scene::root(c.actor):nullptr;
 if(!rig||rig!=calibratedRig)return false;
 auto leaf=scene::find(rig,"PoolCue:0");if(!leaf||leaf!=calibratedLeaf)return false;
 for(auto n=leaf;n;n=scene::parent(n))if(scene::field<unsigned>(n,0x30)&1)return false;
 auto b=pool_equipment::module;root=scene::field<void*>(b,0x12277E0);
 // Cached point cloud must belong to this exact cue subtree, never the actor.
 bool ancestor=false;for(auto n=leaf;n&&n!=rig;n=scene::parent(n))if(n==root){ancestor=true;break;}
 if(!ancestor||!pool_equipment::readable(root,0x9C))return false;
 auto manager=reinterpret_cast<void*(__cdecl*)()>(b+0x13903)();if(!manager)return false;
 scene::Transform w[2]{};
 for(int h=0;h<2;h++){
  scene::Transform g{};g.scale=1;
  if(!reinterpret_cast<bool(__thiscall*)(void*,bool,bool,scene::Vec*,float*)>(b+0x694CD0)(manager,h!=0,false,&g.p,&g.r[0][0])||!pool_equipment::validPose(g))return false;
  auto& k=wristInGrip[h];w[h].scale=k.scale;w[h].p=g.p+scene::rotate(g,k.p);
  for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int n=0;n<3;n++)w[h].r[i][j]+=g.r[i][n]*k.r[n][j];
 }
 auto rearPoint=w[1].p+scene::rotate(w[1],vec(pool_grip_data::RearGripPoint))*w[1].scale;
 auto axis=unit(scene::rotate(w[1],vec(pool_grip_data::RearForwardAxis)));
 if(latched&&c.leftFree&&c.leftGrip>.2f){
  auto bridgePoint=w[0].p+scene::rotate(w[0],vec(pool_grip_data::BridgeChannelPoint))*w[0].scale;
  auto reach=bridgePoint-rearPoint;float along=dot(reach,axis);auto candidate=unit(reach);
  auto leftAxis=unit(scene::rotate(w[0],vec(pool_grip_data::ShaftAxis[0])));
  auto leftNormal=unit(scene::rotate(w[0],vec(pool_grip_data::BridgePlaneNormal)));
  auto rightUp=unit(scene::rotate(w[1],vec(pool_grip_data::RearUpAxis)));
  bool aligned=dot(leftAxis,axis)>.8660254f&&dot(leftNormal,rightUp)>.7071068f;
  if(aligned&&along>18*w[1].scale&&along<80*w[1].scale&&dot(candidate,axis)>.990268f&&scene::distance(reach,axis*along)<6*w[1].scale)axis=candidate;
 }
 auto up=scene::rotate(w[1],vec(pool_grip_data::RearUpAxis));up=unit(up-axis*dot(up,axis));
 scene::Vec axes[]{unit(scene::cross(axis,up))*(-1),axis*(-1),up};
 auto oldLeaf=scene::world(leaf),oldRoot=scene::world(root);if(!pool_equipment::validPose(oldLeaf)||!pool_equipment::validPose(oldRoot))return false;
 scene::Transform target{},delta{};target.scale=oldLeaf.scale;
 for(int j=0;j<3;j++){target.r[0][j]=axes[j].x;target.r[1][j]=axes[j].y;target.r[2][j]=axes[j].z;}
 constexpr float gripY=-50.66993332f+(52.16078f+50.66993332f)*pool_grip_data::RearGripFractionFromTip;
 target.p=rearPoint-scene::rotate(target,{0,gripY,0})*target.scale;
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
   strncpy_s(contactRootName,scene::name(root),_TRUNCATE);auto b=pool_equipment::module;
   auto begin=scene::field<scene::Vec*>(b,0x1227808),end=scene::field<scene::Vec*>(b,0x122780C);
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
struct BallFlag {void* candidate=nullptr;unsigned char value=0;};
inline unsigned yieldBall(void* actor,bool right,BallFlag* savedFlags){
 if(!contactFrame||!contactApplied||!right||!pool_equipment::onOwnerThread()||!calibratedAt||GetTickCount64()-calibratedAt>150)return 0;
 auto b=pool_equipment::module;if(scene::field<int>(b,0xF6B258)!=1)return 0;
 const auto c=query?query():Context{};
 if(!c.enabled||c.actor!=actor||!c.contactBall||scene::root(actor)!=calibratedRig)return 0;
 auto leaf=scene::find(calibratedRig,"PoolCue:0");if(!leaf||leaf!=calibratedLeaf)return 0;
 for(auto n=leaf;n;n=scene::parent(n))if(scene::field<unsigned>(n,0x30)&1)return 0;
 auto ball=pool_equipment::readReference(c.contactBall);if(!ball.poseValid||!ball.misc)return 0;
 auto begin=scene::field<void**>(b,0x122A29C),end=scene::field<void**>(b,0x122A2A0);
 const auto first=reinterpret_cast<uintptr_t>(begin),last=reinterpret_cast<uintptr_t>(end);
 if(last<first||(last-first)%sizeof(void*)||(last-first)/sizeof(void*)>4096||!pool_equipment::readable(begin,last-first))return 0;
 unsigned count=0;
 for(auto it=begin;it!=end&&count<16;it++){
  auto candidate=*it;if(!pool_equipment::readable(candidate,0x200))continue;
  if(scene::field<void*>(candidate,0)!=ball.reference||scene::field<void*>(candidate,4)!=ball.root)continue;
  auto& enabled=scene::field<unsigned char>(candidate,0x1FD);
  if(enabled){savedFlags[count++]={candidate,enabled};enabled=0;}
 }
 return count;
}
inline void __cdecl solve(void* actor,bool right,float dt,unsigned opaque4,unsigned opaque5){
 BallFlag flags[16]{};unsigned count=yieldBall(actor,right,flags);ballContactYields+=count;
 __try{originalSolve(actor,right,dt,opaque4,opaque5);}
 __finally{for(unsigned i=0;i<count;i++)scene::field<unsigned char>(flags[i].candidate,0x1FD)=flags[i].value;}
}
inline bool installContact(){
 if(originalPoints&&originalSolve)return true;auto b=pool_equipment::module;
 const unsigned char pointCall[]={0xE8,0x11,0x16,0,0,0x83,0xC4,0x04};
 const unsigned char solveCall[]={0xE8,0x6B,0x52,0xFF,0xFF,0x83,0xC4,0x14};
 if(!b||memcmp(b+0x160F3A,pointCall,sizeof pointCall)||memcmp(b+0x161280,solveCall,sizeof solveCall))return false;
 DWORD oldPoint=0,oldSolve=0;
 if(!VirtualProtect(b+0x160F3A,5,PAGE_EXECUTE_READWRITE,&oldPoint))return false;
 if(!VirtualProtect(b+0x161280,5,PAGE_EXECUTE_READWRITE,&oldSolve)){DWORD ignored;VirtualProtect(b+0x160F3A,5,oldPoint,&ignored);return false;}
 originalPoints=reinterpret_cast<ContactPoints>(b+0x162550);originalSolve=reinterpret_cast<Solve>(b+0x1564F0);
 *reinterpret_cast<int*>(b+0x160F3B)=int(reinterpret_cast<unsigned char*>(&points)-(b+0x160F3F));
 *reinterpret_cast<int*>(b+0x161281)=int(reinterpret_cast<unsigned char*>(&solve)-(b+0x161285));
 FlushInstructionCache(GetCurrentProcess(),b+0x160F3A,5);FlushInstructionCache(GetCurrentProcess(),b+0x161280,5);
 DWORD ignored;VirtualProtect(b+0x161280,5,oldSolve,&ignored);VirtualProtect(b+0x160F3A,5,oldPoint,&ignored);return true;
}
inline bool install(Query fn){
 if(!pool_equipment::onOwnerThread())return false;
 LARGE_INTEGER f{};if(!QueryPerformanceFrequency(&f)||f.QuadPart<=0)return false;frequency=f.QuadPart;
 auto b=pool_equipment::module;
 for(int h=0;h<2;h++)for(int i=0;i<15;i++){
  char expected[40];int finger=i/3,joint=i%3;
  if(!finger)sprintf_s(expected,"Bip01 %c Thumb1%s",h?'R':'L',joint==0?"":joint==1?"1":"2");
  else if(joint)sprintf_s(expected,"Bip01 %c Finger%d%d",h?'R':'L',finger,joint);
  else sprintf_s(expected,"Bip01 %c Finger%d",h?'R':'L',finger);
  auto row=b+(h?0xA2CFB0:0xA2D460)+i*80;
  if(strcmp(*reinterpret_cast<const char**>(row),expected)||*reinterpret_cast<int*>(row+72)!=finger||*reinterpret_cast<int*>(row+76)!=joint)return false;
 }
 if(!installContact())return false;
 query=fn;return native_pose_dispatch::subscribe(before,after);
}
inline bool read(pool_visible::Sample& out){
 out=sample;return pool_equipment::onOwnerThread()&&out.stamp.epoch==generation&&pool_visible::fresh(out.stamp,pool_visible::clock(),frequency)&&pool_equipment::validPose(out.pose);
}
}
