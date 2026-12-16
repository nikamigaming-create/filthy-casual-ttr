#pragma once
#include "ride_challenge.hpp"
#include "bighorner_tack.hpp"
#include "creature_catalog.hpp"
#include "buttercup.hpp"
// Optional FO3 + FNV creature riding (Bighorner, Brahmin/Caravan Pack Brahmin,
// Yao Guai, Nightstalker, Giant Radscorpion, Deathclaw). Uses retail skeleton
// and animation and the existing mounted publication transaction.
creature_ride::Challenge rideChallenge;std::atomic<unsigned> ridePulse{0};bool rideOwnedRestraint=false;
bool rideCandidateDeathclaw=false;
const creature_catalog::Species* rideCandidateSpecies=nullptr;
const creature_catalog::Species* ridingSpecies=nullptr;
bool rideRestorePending=false;unsigned rideHostileRef=0;ULONGLONG rideHostileAt=0,rideHostileUntil=0;
Script *rideLeaseStore{},*rideLeaseRef{},*rideLeaseFlags{},*rideLeaseVersion{},*rideLeaseErase{},*rideResolve{};
bool rideWasHostile=false;
Script *rideTarget{},*rideSneak{},*rideDetected{},*rideCombat{},*rideHostile{};
Script *rideRestrict{},*rideUnrestrict{},*rideNotice{};
Script *rideActors{},*rideModel{},*rideDead{},*rideInsert{},*rideRemove{},*rideMount{},*rideRefresh{},*rideExit{},*rideMove{},*rideBuck{},*rideWalk{},*rideRun{},*rideIdle{};
unsigned rideCandidateID=0,rideCarrierID=0;ULONGLONG rideScan=0,rideHold=0,rideStarted=0,rideLast=0,rideAnimAt=0;
scene::Vec rideHome{};unsigned char rideMoveFlag=0;float rideHeading=0;bool rideBuckPhase=false;float rideSpeed=0;int rideGait=-1;
void initRide(){

 rideLeaseStore=compile("ref animal\nint flags\nbegin function {animal,flags}\nplayer.AuxVarSetRef \"_FC_CreatureRide\" animal 0\nplayer.AuxVarSetFlt \"_FC_CreatureRide\" flags 1\nplayer.AuxVarSetFlt \"_FC_CreatureRide\" 1 2\nend");
 rideLeaseRef=compile("player.AuxVarGetRef \"_FC_CreatureRide\" 0",true);
 rideLeaseFlags=compile("player.AuxVarGetFlt \"_FC_CreatureRide\" 1",true);
 rideLeaseVersion=compile("player.AuxVarGetFlt \"_FC_CreatureRide\" 2",true);
 rideLeaseErase=compile("begin function {}\nplayer.AuxVarErase \"_FC_CreatureRide\"\nend");
 rideResolve=compile("string_var id\nbegin function {id}\nSetFunctionValue (StringToRef \"$id\")\nend");
 rideSneak=compile("player.IsSneaking",true);
 rideDetected=compile("GetDetected player",true);
 rideTarget=compile("GetCombatTarget",true);
 rideCombat=compile("IsInCombat",true);
 rideHostile=compile("begin function {}\nStartCombat player\nend");
 rideRestrict=compile("begin function {}\nSetRestrained 1\nend");
 rideUnrestrict=compile("begin function {}\nSetRestrained 0\nend");
 rideNotice=compile("string_var text\nbegin function {text}\nMessageExAlt 1 \"%z\" text\nend");
 rideActors=compile("GetActorsByProcessingLevel 0",true);
 rideModel=compile("GetSkeletonModel (GetBaseObject)",true);
 rideDead=compile("GetDead",true);
 rideInsert=compile("ref animal\nstring_var name\nbegin function {animal,name}\nSetFunctionValue (InsertNode animal 3 \"%z\" name)\nend");
 rideRemove=compile("ref animal\nstring_var name\nbegin function {animal,name}\nInsertNode animal 2 \"%z\" name\nend");
 rideMount=compile("ref animal\nbegin function {animal}\nplayer.SyncPos animal 0 0 \"FCRideSeat\"\nDisablePlayerControls 1 0 0 0 0 0 0\nend");
 rideRefresh=compile("begin function {}\nplayer.SetPosEx (player.GetPos X) (player.GetPos Y) (player.GetPos Z)\nend");
 rideExit=compile("float x\nfloat y\nfloat z\nfloat bottom\nfloat range\nbegin function {x,y,z}\nplayer.SyncPos\nlet bottom := z - 300\nlet z += 200\nlet range := GetP2PRayCastRange x y z x y bottom 6\nif range > 0\nlet z := bottom + range + 3\nplayer.SetPosEx x y z\nendif\nend");
 // SyncPos only carries position. The body solver also needs the rider's
 // heading to turn with the animal, independently of physical head yaw.
 rideMove=compile("float vx\nfloat vy\nfloat heading\nbegin function {vx,vy,heading}\nSetActorVelocity X vx\nSetActorVelocity Y vy\nSetAngle Z heading\nplayer.SetAngle Z heading\nend");
 rideBuck=compile("begin function {}\nPlayGroup AttackPower 1\nend");
 rideWalk=compile("begin function {}\nPlayGroup Forward 1\nend");
 rideRun=compile("begin function {}\nPlayGroup FastForward 1\nend");
 rideIdle=compile("begin function {}\nPlayGroup Idle 1\nend");
 rideEnabled=rideEnabled&&rideLeaseStore&&rideLeaseRef&&rideLeaseFlags&&rideLeaseVersion&&rideLeaseErase&&rideResolve&&rideSneak&&rideDetected&&rideCombat&&rideHostile&&rideRestrict&&rideUnrestrict&&rideNotice&&rideArrays&&rideActors&&rideModel&&rideDead&&rideInsert&&rideRemove&&rideMount&&rideRefresh&&rideExit&&rideMove&&rideBuck&&rideWalk&&rideRun&&rideIdle;
 log(rideEnabled?"Optional creature ride modes ready":"Creature ride modes unavailable");
}
unsigned floatBits(float v){unsigned n;memcpy(&n,&v,4);return n;}
void restoreRideLease(){
 if(!rideRestorePending||!player)return;rideRestorePending=false;
 auto version=call(rideLeaseVersion);if(version.type!=1||version.value.number!=1)return;
 auto stored=call(rideLeaseRef),f=call(rideLeaseFlags);unsigned flags=f.type==1?unsigned(f.value.number):0;
 auto animal=stored.type==2?stored.value.form:nullptr;
 if(animal&&(flags&2)&&vehicle_adapter::restrained(animal))callOn(rideUnrestrict,animal);
 auto p=scene::field<scene::Vec>(player,0x30);
 if(animal&&scene::root(animal)){auto t=scene::world(scene::root(animal));p=t.p+scene::rotate(t,{115,0,0});}
 call(rideExit,floatBits(p.x),floatBits(p.y),floatBits(p.z));
 auto& move=scene::field<unsigned char>(player,0x680);move=(move&~1u)|(flags&1u);
 if(animal&&(flags&4)){rideHostileRef=animal->id;rideHostileAt=GetTickCount64()+100;rideHostileUntil=rideHostileAt+3000;}
 call(rideLeaseErase);log("Saved ride temporary AI/movement lease restored; challenge reset");
}
void tickRideHostility(){
 if(!rideHostileRef||!player)return;auto now=GetTickCount64();if(now<rideHostileAt)return;
 if(now>rideHostileUntil){rideHostileRef=0;return;}rideHostileAt=now+250;
 auto animal=vehicle_adapter::lookup(rideHostileRef);
 if(!animal||!scene::root(animal)){rideHostileRef=0;return;}
 auto dead=callOn(rideDead,animal);if(dead.type!=1||dead.value.number){rideHostileRef=0;return;}
 auto combat=callOn(rideCombat,animal);if(combat.type==1&&combat.value.number){rideHostileRef=0;log("Dismounted creature native combat confirmed");return;}
 callOn(rideHostile,animal);
}
// Isolated film blocking only. Actors follow ground-projected marks
// beside the live player. This does not exercise companion navigation.
void spreadRideLegs(Form* guest=nullptr,Form* horse=nullptr);
inline unsigned partyMount=0;
inline void seatPartyRider(){
 if(testDir.empty()||!partyMount)return;
 auto mount=vehicle_adapter::lookup(partyMount),guest=vehicle_adapter::lookup(0x104E85);
 if(!mount||!guest)return;
 auto rig=scene::root(guest),shell=scene::find(scene::root(mount),"FCButterBody");
 auto pelvis=scene::find(rig,"Bip01 Pelvis");
 if(!rig||!pelvis||!shell)return;
 // The toy mesh uses a quarter-turn bind. Use the mount's travel frame for
 // anatomical left/right and take only the moving saddle origin from the mesh.
 auto frame=scene::world(scene::root(mount));
 passenger_ik::apply(rig,frame,scene::world(shell).p+scene::rotate(frame,{0,-4,31}),true,guest->id,mount->id,3);
}
inline void buttercupParty(float pace){
 if(testDir.empty())return;
 static unsigned mountId=0,botId=0;
 static buttercup::Motion partner;
 if(!mountId){
  std::ifstream file(testDir+"\\buttercup-party.txt");
  unsigned ref,bot;if(!(file>>ref>>bot))return;
  mountId=ref;partyMount=ref;botId=bot;
 }
 auto sunny=vehicle_adapter::lookup(0x104E85);
 auto mount=vehicle_adapter::lookup(mountId);
 auto rex=vehicle_adapter::lookup(0x10D8DF);
 auto victor=vehicle_adapter::lookup(botId);
 if(!sunny||!mount||!rex||!victor||!scene::root(mount)||!scene::root(sunny))return;
 static auto sit=compile("float x\nfloat y\nfloat z\nbegin function {x,y,z}\nSetPosEx x y z\nSetAngle Z 0\nend");
 auto origin=scene::world(scene::root(car)).p;
 Form* team[]={mount,rex,victor};
 scene::Vec slot[]={{-98,-154,0},{84,117,0},{48,-287,0}};
 static int old[3]={-1,-1,-1};
 static ULONGLONG report=0;
 auto now=GetTickCount64();
 scene::Vec pos[3]{};
 for(int i=0;i<3;i++){
  if(!scene::root(team[i]))return;
  auto mark=origin+slot[i],end=mark-scene::Vec{0,0,100};
  scene::Vec normal{};
  if(!road_contacts::landscape(mark+scene::Vec{0,0,80},180,end,normal)||normal.z<.55f)return;
  int move=pace>6.5f?2:pace>.2f?1:0;
  if(old[i]!=move){callOn(move==2?rideRun:move?rideWalk:rideIdle,team[i]);old[i]=move;}
  callOn(sit,team[i],floatBits(mark.x),floatBits(mark.y),floatBits(end.z+3.f));
  pos[i]=scene::world(scene::root(team[i])).p;
 }
 buttercup::pose(scene::root(mount),false,pace,partner,mount);
 callOn(sit,sunny,floatBits(pos[0].x),floatBits(pos[0].y),floatBits(pos[0].z+49.f));

 if(now-report>80){
  report=now;
  std::ofstream o(testDir+"\\buttercup-party.json");
  o<<"[";
  for(int i=0;i<3;i++){
   auto delta=pos[i]-origin;
   if(i)o<<",";
   o<<"["<<delta.x<<","<<delta.y<<","<<partner.feet[i].slip<<","<<delta.z<<","<<partner.feet[i].strikes<<"]";
  }
  auto offset=scene::world(scene::root(sunny)).p-pos[0];
  o<<",["<<offset.x<<","<<offset.y<<","<<offset.z<<"],["<<partner.feet[3].slip<<"]]";
 }
}
void updateRideNodes(){
 if(!riding||!car)return;auto root=scene::root(car);if(!root)return;
 auto sp=ridingSpecies?ridingSpecies:&creature_catalog::species[0];
 auto spine=scene::find(root,sp->spineBack);if(!spine)spine=scene::find(root,"Bip01 Spine");if(!spine)spine=root;
 auto carrier=scene::find(root,"FCRideCarrier");
 auto seat=scene::find(root,"FCRideSeat"),eye=scene::find(root,"FCRideEye");if(!carrier||!seat||!eye)return;
 // The creature's root is the authoritative movement frame. Do not make
 // the HMD inherit spine animation (headbutts/idle breathing are not tracking).
 // Hands, seated body and UI use this same frame, with no camera-only filter.
 auto base=scene::world(root);auto t=base;float yaw=std::atan2(base.r[0][1],base.r[1][1]),co=std::cos(yaw),si=std::sin(yaw);
 t.r[0][0]=co;t.r[0][1]=si;t.r[0][2]=0;t.r[1][0]=-si;t.r[1][1]=co;t.r[1][2]=0;t.r[2][0]=t.r[2][1]=0;t.r[2][2]=1;
 t.p=base.p+scene::rotate(t,{0,sp->carrierY,sp->carrierZ})*base.scale;
 const bool horse=buttercup::isHorse(sp);
 if(horse){
  auto shell=scene::find(root,"FCButterBody");
  if(!shell)return;
  // The shell owns the saddle's travel and heave. Retain the level
  // heading so the headset never inherits the toy's quarter-turn bind.
  t.p=scene::world(shell).p+scene::rotate(base,{0,-4,31});
 }
 scene::setWorld(carrier,t);
 scene::Transform s{};s.r[0][0]=s.r[1][1]=s.r[2][2]=1;s.scale=1;s.p={0,0,horse?-32.f:sp->seatZ};scene::local(seat)=s;scene::update(seat);
 s.p=horse?scene::Vec{0,4,52}:scene::Vec{0,0,sp->eyeZ};scene::local(eye)=s;scene::update(eye);
}
void stopRide(bool restore){
 if(!riding)return;
 auto animal=vehicle_adapter::lookup(rideCarrierID);
 if(restore&&animal&&buttercup::isHorse(ridingSpecies))buttercup::pose(scene::root(animal),true);
 rideCarrierID=0;bool hostile=rideWasHostile;rideWasHostile=false;riding=false;ridingDeathclaw=false;ridingSpecies=nullptr;rideHold=rideStarted=0;
 if(restore&&player&&!animal){call(rideExit,floatBits(rideHome.x),floatBits(rideHome.y),floatBits(rideHome.z));auto& flags=scene::field<unsigned char>(player,0x680);flags=(flags&~1u)|rideMoveFlag;call(rideLeaseErase);}
 if(restore&&player&&animal){
  if(rideOwnedRestraint&&vehicle_adapter::restrained(animal))callOn(rideUnrestrict,animal);
  auto root=scene::root(animal);auto t=root?scene::world(root):scene::Transform{};auto p=root?t.p+scene::rotate(t,{115,0,0}):rideHome;
  callOn(rideMove,animal,floatBits(0),floatBits(0),floatBits(rideHeading));
  call(rideExit,floatBits(p.x),floatBits(p.y),floatBits(p.z));
  auto& flags=scene::field<unsigned char>(player,0x680);flags=(flags&~1u)|rideMoveFlag;
  for(auto n:{"FCRideEye","FCRideSeat","FCRideCarrier"})call(rideRemove,animal,n);
  auto dead=callOn(rideDead,animal);if(hostile&&dead.type==1&&!dead.value.number){rideHostileRef=animal->id;rideHostileAt=GetTickCount64()+100;rideHostileUntil=rideHostileAt+3000;}
  call(rideLeaseErase);
 }
 if(!testDir.empty()){std::ofstream o(testDir+"\\bighorner-state.json");o<<"{\"active\":false,\"dismounted\":true}";}
 rideChallenge.reset(ridingDeathclaw?deathclawChallengeSeconds:bighornerChallengeSeconds);rideOwnedRestraint=false;rideCandidateID=0;rideScan=GetTickCount64()+700;log(hostile?"Creature dismounted - prior aggression queued":"Creature dismounted");
}
void spreadRideLegs(Form* guest,Form* horse){
 if(!player||!car)return;auto root=scene::root(guest?guest:player),carrier=horse?scene::root(horse):scene::find(scene::root(car),"FCRideCarrier");if(!root||!carrier)return;auto frame=scene::world(carrier);
 const char* names[2][3]={{"Bip01 L Thigh","Bip01 L Calf","Bip01 L Foot"},{"Bip01 R Thigh","Bip01 R Calf","Bip01 R Foot"}};
 for(int h=0;h<2;h++){
  auto thigh=scene::find(root,names[h][0]),calf=scene::find(root,names[h][1]),foot=scene::find(root,names[h][2]);if(!thigh||!calf||!foot)continue;
  auto hip=scene::world(thigh),knee=scene::world(calf),ankle=scene::world(foot);float sign=h?1.f:-1.f;
  // A Bighorner saddle's side flares out as it drops toward the stirrup.
  // Bring the thigh across the upper skirt first, then drape the shin
  // outward over the fender. Keep the authored pelvis and bone lengths.
  auto sp=ridingSpecies?ridingSpecies:&creature_catalog::species[0];
  auto desired=ridingDeathclaw?frame.p+scene::rotate(frame,{sign*28,16,-18})*frame.scale
     :hip.p+scene::rotate(frame,{sign*sp->legFlare,.34f,-.28f});
  knee_steering::orient(thigh,mounted_frame::mul(knee_steering::align(knee.p-hip.p,desired-hip.p),knee_steering::rotation(hip)));
  auto newKnee=scene::world(calf),newAnkle=scene::world(foot);
  auto down=scene::rotate(frame,ridingDeathclaw?scene::Vec{sign*2,-8,-24}:scene::Vec{sign*.34f,-.34f,-.88f});
  knee_steering::orient(calf,mounted_frame::mul(knee_steering::align(newAnkle.p-newKnee.p,down),knee_steering::rotation(newKnee)));
  knee_steering::orient(foot,knee_steering::rotation(ankle));
 }
}
// Anchor to the nearer back segment. The neck dives forward during a buck
// and can carry a nominal grip well outside the rider's actual arm span.
// Keep the HMD on the shared level carrier.
scene::Transform rideContactFrame(void* root){
 auto c=scene::world(scene::find(root,"FCRideCarrier"));
 if(ridingDeathclaw){auto bone=scene::find(root,"Bip01 Spine1");if(bone)c.p=scene::world(bone).p;}
 return c;
}
scene::Vec rideSocket(const scene::Transform& c,int hand){
 auto sp=ridingSpecies?ridingSpecies:&creature_catalog::species[0];
 auto local=scene::Vec{hand?sp->handSocket.x:-sp->handSocket.x,sp->handSocket.y,sp->handSocket.z};
 if(buttercup::isHorse(sp))local={hand?12.f:-12.f,24.f,-6.f};
 return c.p+scene::rotate(c,local)*c.scale;
}
bool rideSurface(void* root,scene::Vec worldPoint,float tolerance=8,bool deathclaw=false,const creature_catalog::Species* sp=nullptr){
 if(!root)return false;auto t=scene::world(root);if(t.scale<.1f)return false;
 auto shellDistance=[](scene::Vec p,scene::Vec radii){
  float n=std::sqrt(p.x*p.x/(radii.x*radii.x)+p.y*p.y/(radii.y*radii.y)+p.z*p.z/(radii.z*radii.z));
  return n>.1f?scene::distance(p,p*(1/n)):10000.f;
 };
 if(deathclaw||(sp&&sp->sneakRearOnly)){
  for(auto name:{"Bip01 Spine1","Bip01 Spine2"}){auto bone=scene::find(root,name);if(!bone)continue;
   auto p=scene::inverseRotate(t,worldPoint-scene::world(bone).p)*(1/t.scale);
   if(shellDistance(p,{40,36,30})<=tolerance)return true;
  }return false;
 }
 auto center=sp?sp->shellCenter:scene::Vec{0,4,68};
 auto radii=sp?sp->shellRadii:scene::Vec{26,42,24};
 auto p=scene::inverseRotate(t,worldPoint-t.p)*(1/t.scale)-center;
 return shellDistance(p,radii)<=tolerance;
}
bool tickRide(){
 rideMountReady=false;
 auto now=GetTickCount64();auto rideCandidate=vehicle_adapter::lookup(rideCandidateID);Hand h[2];{std::lock_guard<std::mutex> g(lock);h[0]=hands[0];h[1]=hands[1];}
 auto menu=call(getMenu);nativeMenu=menu.type!=1||menu.value.number!=0;
 unsigned bagClick=bighorner_tack::bagPress(h);
 bool live=!nativeMenu;for(auto& v:h)live=live&&v.valid&&now-v.poseAt<450;
 if(riding){
  if(!car||vehicle_adapter::lookup(rideCarrierID)!=car){clear();return true;}auto playerDead=callOn(rideDead,player);if(playerDead.type==1&&playerDead.value.number){clear();return true;}
  auto dead=callOn(rideDead,car);
  if(!car||!scene::root(car)||scene::distance(scene::field<scene::Vec>(car,0x30),scene::field<scene::Vec>(player,0x30))>600||dead.type!=1||dead.value.number){log("Bighorner attachment invalid/dead/distant");clear();return true;}
  if(live&&h[1].b&&!exitWas){clear();return true;}exitWas=h[1].b;
  ensureSeatedPose();
  auto weapon=call(getWeaponOut);
  weaponVisible=weapon.type!=1||weapon.value.number!=0;
  for(int hnd=0;hnd<2;hnd++)handOccupied[hnd]=vehicle_adapter::occupied(hnd,weaponVisible);
  if(!live)return true;
  auto delta=call(getDelta);float dt=delta.type==1?std::clamp(float(delta.value.number),0.f,.1f):0;
  auto cue=rideChallenge.cue;rideChallenge.update(dt,live,grabbed[0]||grabbed[1]);
  if(cue!=rideChallenge.cue){++ridePulse;call(rideNotice,rideChallenge.controlled?"YOUR RIDE - STICKS TO STEER":"HOLD ON");}
  if(rideChallenge.thrown){call(rideNotice,"BUCKED OFF");clear();return true;}
  float elapsed=rideChallenge.elapsed;bool buck=rideChallenge.bucking;
  float heading=rideHeading+20.f*std::sin(elapsed*.3f),speed=buck?2.f:7.f;
  if(buck&&ridingDeathclaw)speed=creature_ride::lurchSpeed(elapsed);
  if(rideChallenge.controlled){
   float y=h[0].sy;float demand=std::abs(y)>.15f?std::copysign((std::min(std::abs(y),1.f)-.15f)/.85f,y):0;
   float maxSpd=ridingSpecies?ridingSpecies->maxSpeed:18.f;
   float target=demand*(demand<0?5.f:maxSpd);rideSpeed+=std::clamp(target-rideSpeed,-22.f*dt,12.f*dt);speed=rideSpeed;
   float turn=std::abs(h[1].sx)>.15f?h[1].sx:0;rideHeading+=turn*60.f*dt;heading=rideHeading;
  }else rideSpeed=speed;
  float radians=heading*.01745329252f;
  if(now!=rideLast){callOn(rideMove,car,floatBits(std::sin(radians)*speed),floatBits(std::cos(radians)*speed),floatBits(heading));rideLast=now;}
  int gait=buck?3:std::abs(speed)<.2f?0:speed>7.f?2:1;
  // Changing from walk to FastForward on a braking Deathclaw pulls the
  // spine out from under both hands. Keep its actual walking cycle through
  // the two checks. Other mounts retain their own buck animation.
  auto animation=[&](int g){return g==3?(ridingDeathclaw?rideWalk:rideBuck):g==2?rideRun:g==1?rideWalk:rideIdle;};
  if(rideGait<0||animation(gait)!=animation(rideGait)||now-rideAnimAt>6000){
   callOn(animation(gait),car);
   rideAnimAt=now;
  }
  rideGait=gait;
  rideBuckPhase=buck;
  if(buttercup::isHorse(ridingSpecies)&&!buttercup::pose(scene::root(car),false,speed)){log("Buttercup rig incomplete");clear();return true;}
  if(buttercup::isHorse(ridingSpecies)){buttercup::sound(car);buttercupParty(speed);}
  updateRideNodes();
 }else{
  if(active||!player||!live||weaponVisible){rideHold=0;return false;}
  if(now>=rideScan){
   rideScan=now+250;rideCandidate=nullptr;rideCandidateID=0;float nearest=420;auto list=call(rideActors);
   if(list.type==4&&list.value.array){auto n=rideArrays->size(list.value.array);if(n<=1024){std::vector<Element> values(n);if(n&&rideArrays->elements(list.value.array,values.data(),nullptr))for(auto& e:values){
    auto ref=e.type==2?e.value.form:nullptr;if(!ref||ref==player||!scene::root(ref))continue;
    auto distance=scene::distance(scene::field<scene::Vec>(ref,0x30),scene::field<scene::Vec>(player,0x30));if(distance>nearest)continue;
    if(distance>150&&!scene::find(scene::root(ref),"FCButterBody"))continue;
    auto model=callOn(rideModel,ref);
    float rScale=scene::world(scene::root(ref)).scale;
    const creature_catalog::Species* sp=(model.type==3&&model.value.string)?creature_catalog::matchSkeleton(model.value.string,rScale,bighornerEnabled,deathclawEnabled):nullptr;
    if(!testDir.empty()&&model.type==3&&model.value.string){static unsigned lastLoggedId=0;if(ref->id!=lastLoggedId){lastLoggedId=ref->id;char dm[192];sprintf_s(dm,"Ride scan ref=%08X dist=%.1f scale=%.2f skel=%s match=%s",ref->id,distance,rScale,model.value.string,sp?sp->label:"none");log(dm);}}
    if(model.type==3&&model.value.string)build_adapter::freeGameString(model.value.string);
    if(sp){auto dead=callOn(rideDead,ref);if(dead.type==1&&!dead.value.number){rideCandidate=ref;rideCandidateID=ref->id;rideCandidateSpecies=sp;rideCandidateDeathclaw=sp->sneakRearOnly;nearest=distance;}}
   }}}
  }
  if(!rideCandidate||!scene::root(rideCandidate)||!rideCandidateSpecies){rideHold=0;return false;}
  auto root=scene::root(rideCandidate);
  if(buttercup::isHorse(rideCandidateSpecies)){
   // A loose horse can also be moved by the engine. Drive the same linkages
   // by actual displacement, without taking ownership of travel or steering.
   // Isolated XR fixture requests a brief broadside pass. The native
   // character controller owns movement, just as it does with the rider.
   if(!testDir.empty()){
    static Script* trot=compile("float speed\nbegin function {speed}\nSetActorVelocity Y speed\nend");
    static ULONGLONG until=0;static unsigned selected=0;
    if(!until){
     unsigned ref=0;
     if(std::ifstream(testDir+"\\buttercup-trot.txt")>>ref&&ref==rideCandidateID){
      selected=ref;until=now+4200;callOn(rideWalk,rideCandidate);
     }
    }
    if(until&&selected==rideCandidateID){
     callOn(trot,rideCandidate,floatBits(now<until?6.f:0.f));
     if(now>=until){callOn(rideIdle,rideCandidate);selected=0;}
    }
   }
   static unsigned id=0;
   if(!buttercup::pose(root,id!=rideCandidateID)){rideHold=0;return false;}
   buttercup::sound(rideCandidate);
   id=rideCandidateID;
  }
  auto spine=scene::find(root,rideCandidateSpecies->spineBack);if(!spine)spine=scene::find(root,"Bip01 Spine");if(!spine)spine=root;
  auto front=scene::find(root,rideCandidateSpecies->spineFront);if(!front)front=spine;
  auto a=scene::world(spine).p,b=scene::world(front).p;auto manager=vehicle_adapter::manager();
  if(rideCandidateSpecies->supportsTack&&bighorner_tack::tryBags(rideCandidate,manager,bagClick)){rideHold=0;return false;}
  bool closeEnough=true;for(int i=0;i<2;i++){scene::Vec p{};bool ok=vehicle_adapter::gripPoint(manager,i,p);closeEnough=closeEnough&&ok&&!vehicle_adapter::occupied(i,weaponVisible)&&rideSurface(root,p,30,rideCandidateDeathclaw,rideCandidateSpecies);}
  if(!testDir.empty()){static ULONGLONG traceAt=0;if(now-traceAt>250){traceAt=now;std::ofstream o(testDir+"\\bighorner-contact.json");o<<"{\"hands\":[";for(int i=0;i<2;i++){scene::Vec p{};auto ok=vehicle_adapter::gripPoint(manager,i,p);if(i)o<<",";o<<"{\"grip\":"<<h[i].grip<<",\"valid\":"<<ok<<",\"distance\":"<<std::min(scene::distance(p,a),scene::distance(p,b))<<",\"occupied\":"<<vehicle_adapter::occupied(i,weaponVisible)<<",\"surface\":"<<rideSurface(root,p)<<"}";}o<<"]}";}}
  if(rideCandidateDeathclaw){
   auto sneak=call(rideSneak),detected=callOn(rideDetected,rideCandidate),combat=callOn(rideCombat,rideCandidate);
   auto t=scene::world(root);auto local=scene::inverseRotate(t,scene::field<scene::Vec>(player,0x30)-t.p);
   float horizontal=std::sqrt(local.x*local.x+local.y*local.y);
   bool eligible=sneak.type==1&&sneak.value.number!=0&&detected.type==1&&!detected.value.number&&combat.type==1&&!combat.value.number&&horizontal>1&&local.y/horizontal<-.45f;
   if(!testDir.empty()){std::ofstream o(testDir+"\\deathclaw-eligibility.json");o<<"{\"sneaking\":"<<(sneak.type==1?sneak.value.number:-1)<<",\"detected\":"<<(detected.type==1?detected.value.number:-1)<<",\"combat\":"<<(combat.type==1?combat.value.number:-1)<<",\"behind\":"<<(horizontal>1?local.y/horizontal:0)<<",\"eligible\":"<<(eligible?"true":"false")<<"}";}
   if(!testDir.empty()&&!eligible){
    auto rear=t.p-scene::rotate(t,{0,100,0});
    std::ofstream(testDir+"\\deathclaw-approach.txt")<<rideCandidate->id<<" "<<rear.x<<" "<<rear.y<<" "<<t.p.z;
   }
   closeEnough=closeEnough&&eligible;
  }
  rideMountReady=closeEnough;
  closeEnough=closeEnough&&h[0].grip>.75f&&h[1].grip>.75f;
  if(!closeEnough){rideHold=0;}else if(!rideHold){rideHold=now;}else if(now-rideHold>100){
   Form* target=rideCandidate;auto sp=rideCandidateSpecies;bool dc=sp->sneakRearOnly;clear();car=target;rideCarrierID=target->id;flying=false;ridingDeathclaw=dc;ridingSpecies=sp;
   for(auto n:{"FCRideCarrier","FCRideSeat","FCRideEye"})call(rideInsert,car,n);
   auto carrier=scene::find(root,"FCRideCarrier"),seat=scene::find(root,"FCRideSeat"),eye=scene::find(root,"FCRideEye");
   if(!carrier||!seat||!eye){car=nullptr;ridingSpecies=nullptr;return false;}scene::moveParent(seat,carrier);scene::moveParent(eye,carrier);
   rideHome=scene::field<scene::Vec>(player,0x30);rideMoveFlag=scene::field<unsigned char>(player,0x680)&1u;
   auto angle=callOn(getAngleZ,car);rideHeading=angle.type==1?float(angle.value.number):0;riding=true;active=true;
   bool saddled=sp->supportsTack&&bighorner_tack::equipForRide(car);
   float challengeSec=saddled?0.f:(dc?deathclawChallengeSeconds:sp->challengeSeconds);
   rideChallenge.reset(challengeSec);rideOwnedRestraint=!vehicle_adapter::restrained(car);
   // Preserve an actual attack on the player, never conscript a friendly
   // animal or redirect an unrelated fight. Native AI handles later aggro.
   auto priorTarget=rideTarget?callOn(rideTarget,car):Element{};
   rideWasHostile=priorTarget.type==2&&priorTarget.value.form==player;
   unsigned leaseFlags=rideMoveFlag|(rideOwnedRestraint?2u:0u)|(rideWasHostile?4u:0u);call(rideLeaseStore,car,leaseFlags);
   auto lease=call(rideLeaseRef);if(lease.type!=2||lease.value.form!=car){log("Ride refused: temporary state lease unavailable");clear();return false;}
   callOn(rideRestrict,car);
   updateRideNodes();call(rideMount,car);ensureSeatedPose();rideStarted=now;rideLast=rideAnimAt=0;rideBuckPhase=challengeSec>0.f;rideSpeed=0;rideGait=-1;exitWas=h[1].b;
   {char msg[128];sprintf_s(msg,"%s mounted with both grips (%s)",sp->label,saddled?"saddled":"bareback");log(msg);}
  }
 }
 if(!testDir.empty()&&(riding||rideCandidate)){
  static ULONGLONG at=0;if(now-at>(ridingDeathclaw?30u:100u)){at=now;auto target=riding?car:rideCandidate;auto root=scene::root(target);auto sp=riding?ridingSpecies:rideCandidateSpecies;
   auto back=scene::find(root,sp?sp->spineBack:"Bip01 Spine1"),front=scene::find(root,sp?sp->spineFront:"Bip01 Spine3");
   if(!back)back=scene::find(root,"Bip01 Spine");
   if(!back)back=root;
   auto p=back?vehicle_adapter::tracking(scene::world(back).p):scene::Vec{},q=front?vehicle_adapter::tracking(scene::world(front).p):scene::Vec{};
   std::ofstream o(testDir+"\\bighorner-state.json");o<<"{\"active\":"<<(riding?"true":"false")<<",\"deathclaw\":"<<((riding?ridingDeathclaw.load():rideCandidateDeathclaw)?"true":"false")<<",\"ref\":"<<target->id<<",\"back\":["<<p.x<<","<<p.y<<","<<p.z<<"],\"front\":["<<q.x<<","<<q.y<<","<<q.z<<"],\"held\":["<<grabbed[0]<<","<<grabbed[1]<<"],\"buck\":"<<rideBuckPhase<<",\"speed\":"<<rideSpeed<<",\"gait\":"<<rideGait<<",\"seconds\":"<<rideChallenge.elapsed<<",\"controlled\":"<<(rideChallenge.controlled?"true":"false")<<",\"warning\":"<<rideChallenge.warning;
   o<<",\"species\":\""<<(sp?sp->id:"unknown")<<"\",\"input\":["<<h[0].sy<<","<<h[1].sx<<"],\"heading\":"<<rideHeading<<",\"menu\":"<<nativeMenu.load();
   auto ap=scene::field<scene::Vec>(target,0x30),pp=scene::field<scene::Vec>(player,0x30);o<<",\"animalPosition\":["<<ap.x<<","<<ap.y<<","<<ap.z<<"],\"playerPosition\":["<<pp.x<<","<<pp.y<<","<<pp.z<<"],\"restrained\":"<<vehicle_adapter::restrained(target);
   if(buttercup::isHorse(sp)){
    auto hoof=scene::find(root,"FCButterFrontLHoof");
    auto body=scene::find(root,"FCButterBody");
    if(hoof&&body){auto pt=scene::inverseRotate(scene::world(body),scene::world(hoof).p-scene::world(body).p);
     o<<",\"sounds\":["<<buttercup::played<<","<<buttercup::failed<<","<<buttercup::servo<<","<<buttercup::clack<<"],\"crank\":"<<buttercup::phase<<",\"hoof\":"<<pt.x<<",\"trot\":"<<buttercup::trot<<",\"energy\":"<<buttercup::energy<<",\"gallop\":"<<buttercup::gallop<<",\"support\":[";
     int j=0;for(auto& f:buttercup::feet){if(j++)o<<",";o<<"["<<f.supported<<","<<f.missing<<","<<f.vertical<<"]";}o<<"]"<<",\"feet\":[";
     int n=0;for(auto& f:buttercup::feet){if(n++)o<<",";o<<"["<<f.strikes<<","<<f.samples<<","<<f.slip<<","<<int(f.down)<<"]";}o<<"]";}
   }
   if(riding){auto c=rideContactFrame(root);auto position=scene::field<scene::Vec>(car,0x30);o<<",\"position\":["<<position.x<<","<<position.y<<","<<position.z<<"],\"sockets\":[";for(int h=0;h<2;h++){if(h)o<<",";auto pt=vehicle_adapter::tracking(grabbed[h]?vehicle_grip::world(c,gripLocal[h]).p:rideSocket(c,h));o<<"["<<pt.x<<","<<pt.y<<","<<pt.z<<"]";}o<<"]";}o<<"}";
  }
 }
 return riding;
}
void rideContacts(void* manager){
 auto carrier=scene::find(scene::root(car),"FCRideCarrier");if(!carrier){resetGrips();return;}auto c=rideContactFrame(scene::root(car));
 Hand h[2];{std::lock_guard<std::mutex> g(lock);h[0]=hands[0];h[1]=hands[1];}auto now=GetTickCount64();
 for(int i=0;i<2;i++){
  scene::Transform raw{};bool valid=vehicle_grip::raw(manager,i,raw)&&h[i].valid&&now-h[i].poseAt<450;
  bool closeEnough=valid&&rideSurface(scene::root(car),raw.p,8,ridingDeathclaw,ridingSpecies);
  if(closeEnough&&ridingDeathclaw){
   // A mounted re-grip belongs on the upper back. A hand slipping past
   // the flank must not attach to the underside on the very next frame.
   // Retain the player's real contact point and normal release distance.
   const auto delta=scene::inverseRotate(c,raw.p-rideSocket(c,i))*(1/c.scale);
   closeEnough=std::abs(delta.x)<=12.f&&std::abs(delta.y)<=10.f&&std::abs(delta.z)<=7.f;
  }
  controlNear[i]=closeEnough&&!nativeMenu&&!handOccupied[i];
  bool wasHeld=grabbed[i];
  if(!valid||h[i].grip<.35f||nativeMenu||handOccupied[i])grabbed[i]=false;
  else if(!grabbed[i]&&closeEnough&&h[i].gripClaim&&h[i].grip>.65f){grabbed[i]=true;gripLocal[i]=vehicle_grip::relative(c,raw);}
  auto target=vehicle_grip::world(c,gripLocal[i]);if(grabbed[i]&&scene::distance(raw.p,target.p)>18)grabbed[i]=false;
  if(wasHeld&&!grabbed[i]&&file){fprintf(file,"RIDE GRIP LOST hand=%d valid=%d age=%llu inputAge=%llu grip=%.3f menu=%d occupied=%d distance=%.2f near=%d\n",i,valid,now-h[i].poseAt,now-h[i].time,h[i].grip,nativeMenu.load(),handOccupied[i].load(),scene::distance(raw.p,target.p),closeEnough);fflush(file);}
  controlHeld[i]=grabbed[i];vehicle_grip::targets[i]={grabbed[i],manager,target};
 }
}
