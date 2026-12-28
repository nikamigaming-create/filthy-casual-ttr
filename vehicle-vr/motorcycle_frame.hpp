#pragma once
// Only the ground module's existing validated pose and velocity samples are
// used here. No new runtime addresses or native input hooks.
namespace motorcycles {
using Matrix=mounted_frame::Mat;
using Vector=scene::Vec;
using Transform=scene::Transform;
bool enabled=false;
bike_drive::Gearbox box{};
bike_drive::Suspension suspension{};
bike_drive::Output pedals{};
float twist=0,yaw=0;
float gaps[2]{},hipMiss=-1,footMiss[2]{-1,-1};
unsigned supports=0;
float chestPitch=0,wristReach=0;
bool riderLinked=false;
unsigned serial=0;
ULONGLONG sampled=0,showsUntil=0,nextReport=0;
struct Neutral { Matrix grip{};float y=0;bool held=false; };
Neutral neutral[2]{};
std::mutex messageLock;
std::string message;

inline int modelClass(const char* k){
 return !strcmp(k,"00ABE5")?1:!strcmp(k,"00B482")?2:!strcmp(k,"00D4D8")?3:0;
}
inline int family(){
 if(!enabled||!carModel||flying||riding)return 0;
 return modelClass(carModel->form);
}
inline Matrix rotation(const Transform& t){Matrix a;memcpy(a.a,t.r,sizeof t.r);return a;}
inline bike_fit::Assembly assembly(){
 return bike_fit::solve(bike_fit::fits[family()-1],yaw,suspension.bank.x,suspension.pitch.x);
}
struct Roll { unsigned id=0;Vector last{};float spin[2]{}; };
Roll wheels{};
void clear(){
 riderLinked=false;wheels={};suspension={};supports=0;chestPitch=wristReach=0;hipMiss=footMiss[0]=footMiss[1]=-1;
 if(!serial)return;
 serial=0;box.clear();pedals={};sampled=0;nextReport=0;twist=yaw=0;
 for(auto& n:neutral)n={};
 std::lock_guard<std::mutex> g(messageLock);message.clear();showsUntil=0;
}
void notify(const char* text,ULONGLONG duration){
 std::lock_guard<std::mutex> g(messageLock);message=text;showsUntil=GetTickCount64()+duration;
}
bool prompt(char* text,unsigned n){
 std::lock_guard<std::mutex> g(messageLock);
 if(!enabled||!text||!n||message.empty()||GetTickCount64()>=showsUntil)return false;
 strncpy_s(text,n,message.c_str(),_TRUNCATE);return true;
}
void board(){
 if(!family()||!car)return;
 serial=car->id;
 notify("AUTO    Twist right grip to accelerate\nTriggers brake   /   Hold left stick click at rest for modes",9500);
}
// Read relative twist about the bar, independent of shoulder tilt. Never
// drive from a post-IK position or the wheel's own presented transform.
void raw(int i,const Transform& chassis,const Transform& controller,Vector offset,float& motion){
 Transform pose=vehicle_grip::relative(chassis,controller);
 auto m=rotation(pose);
 float palmY=pose.p.y+mounted_frame::apply(m,offset).y/chassis.scale;
 Neutral& n=neutral[i];
 if(!grabbed[i]){n={};return;}
 if(!n.held)n={m,palmY,true};
 motion=palmY-n.y;
 if(i){
  auto d=mounted_frame::mul(m,mounted_frame::transpose(n.grip));
  float a=std::atan2(d.a[2][1]-d.a[1][2],d.a[1][1]+d.a[2][2])*57.29578f;
  twist=std::abs(a)<=68.f?a:0;
 }
}
float steer(float stick,float leftBar,float rightBar,float width,ULONGLONG at){
 if(!grabbed[1])twist=0;
 const float physical=bike_drive::barAngle(leftBar,rightBar,width,grabbed[0],grabbed[1]);
 float desired=std::abs(stick)>std::abs(physical)?stick:physical;
 float dt=sampled&&at>=sampled?std::clamp(float(at-sampled)*.001f,0.f,.07f):0;
 sampled=at;
 // The visible fork has a mechanical stop. Keep steering response bounded
 // even on an XR tracking reset or during a thumbstick handoff.
 yaw=arcade_drive::approach(yaw,desired*.23561945f,dt*1.58f);
 return yaw/.23561945f;
}
Transform presented(int i,Vector& socket,Vector offset,const Transform& chassis){
 const auto pose=assembly().fork;
 socket=pose.at(socket);
 Transform local{};local.scale=1;
 auto r=neutral[i].grip;
 if(i)r=mounted_frame::mul(bike_fit::spin({1,0,0},std::clamp(twist,-10.f,35.f)*.017453293f),r);
 r=mounted_frame::mul(pose.r,r);
 memcpy(local.r,r.a,sizeof local.r);
 local.p=socket-mounted_frame::apply(r,offset)*(1.f/chassis.scale);
 return local;
}
void input(const Hand (&h)[2],bool valid,float speed,ULONGLONG now){
 using namespace bike_drive;
 Sample s{};
 s.at=now;s.live=valid&&car&&car->id==serial&&sampled&&now-sampled<200&&
     !handOccupied[1]&&!handOccupied[0]&&!cabin_seat::editing&&h[0].bike.live(now,true)&&h[1].bike.live(now,false);
 s.speed=speed;s.onLeft=grabbed[0];s.onRight=grabbed[1];s.twist=twist;
 s.left=h[0].triggerClaim?h[0].trigger:0;s.right=h[1].triggerClaim?h[1].trigger:0;
 s.selector=h[0].sy;s.button=h[0].stick;
 auto prev=pedals;
 pedals=box.tick(s);
 if(prev.ready&&!s.live&&active&&!nativeMenu&&!cabin_seat::editing&&
    !handOccupied[0]&&!handOccupied[1]&&(!(h[0].bike.mask(now)&1)||!(h[1].bike.mask(now)&1)))
  notify("Grip lost    Open both hands, then grip the bars",2100);
 switch(pedals.signal){
 case Signal::ModeChanged:
  notify(box.mode==Mode::Automatic?"AUTO    Twist to ride   /   Triggers brake":
    box.mode==Mode::Manual?"MANUAL    Twist to ride   /   Right trigger brakes\nLeft trigger clutch   /   Left stick shifts":
    "TRIGGER    Right to ride   /   Left to brake",4500);
  break;
 case Signal::NeedClutch:notify("Hold the left clutch to shift",1800);break;
 case Signal::TooFast:notify("Too fast for that gear",1700);break;
 case Signal::WaitForStop:notify("Stop and release the throttle first",2200);break;
 default:
  if(prev.gear!=pedals.gear||pedals.signal==Signal::Ready){
    char line[78];
    sprintf_s(line,"%s    %s",label(box.mode),pedals.gear<0?"R":pedals.gear==0?"N":
         pedals.gear==1?"1":pedals.gear==2?"2":pedals.gear==3?"3":"4");
    notify(line,1700);
  }
 }
 if(!testDir.empty()&&now>=nextReport){
  nextReport=now+84;
  std::ofstream out(testDir+"\\motorcycle.json");
  out<<"{\"ref\":"<<serial<<",\"model\":"<<family()<<",\"clock\":"<<now<<",\"live\":"<<s.live
     <<",\"activeActions\":["<<h[0].bike.mask(now)<<","<<h[1].bike.mask(now)<<"]"
     <<",\"contact\":"<<supports<<",\"gap\":["<<gaps[0]<<","<<gaps[1]<<"]"
     <<",\"chestPitch\":"<<chestPitch<<",\"wristReach\":"<<wristReach
     <<",\"linked\":"<<riderLinked<<",\"hipError\":"<<hipMiss<<",\"ankleError\":["<<footMiss[0]<<","<<footMiss[1]<<"]"
     <<",\"mode\":"<<int(box.mode)<<",\"ready\":"<<pedals.ready<<",\"gear\":"<<pedals.gear
     <<",\"speed\":"<<s.speed<<",\"throttle\":"<<pedals.throttle<<",\"brake\":"<<pedals.brake
     <<",\"clutch\":"<<pedals.clutch<<",\"twist\":"<<twist<<",\"angle\":"<<yaw
     <<",\"held\":["<<grabbed[0]<<","<<grabbed[1]<<"],\"axles\":"<<wheelHits<<"}";
 }
}

// Calibrate the lower body against the cushion. Leave the native HMD,
// controller origin, saved seat offsets and actor collision independent.
void seatDriver(void* rig,void* root,const Transform& carrier,void* seatNode,bool freeArms){
 riderLinked=false;
 const int kind=family();
 if(!kind||!rig||!root||!car||serial!=car->id)return;
 const auto& seat=bike_fit::seats[kind-1];
 const auto pose=assembly().frame;
 const auto basis=scene::world(root);
 auto pelvis=scene::find(rig,"Bip01 Pelvis");
 if(!pelvis||!(basis.scale>.05f))return;
 auto toWorld=[&](Vector v){return basis.p+scene::rotate(basis,pose.at(v))*basis.scale;};
 const auto target=toWorld(seat.surface)+scene::rotate(carrier,cabin_seat::current.units())+
   scene::rotate(basis,mounted_frame::apply(pose.r,{0,0,7.4f}))*scene::world(pelvis).scale;
 const float scale=scene::world(pelvis).scale;
 if(!(scale>.3f&&scale<2.f))return;
 const auto pivot=target+scene::rotate(carrier,{0,1.608f,6.193f})*scale;
 const auto fork=assembly().fork;
 // The palm contact check uses the carrier, including steering and lean.
 // Compute the target and budget in that same frame.
 Vector goals[2];
 auto offset=[&](int i){
  goals[i]=carrier.p+scene::rotate(carrier,fork.at(bike_fit::bars[kind-1][i]))*carrier.scale;
  return scene::inverseRotate(carrier,goals[i]-pivot)*(1.f/scale);
 };
 const auto fit=bike_fit::posture(offset(0),offset(1));
 auto direction=scene::rotate(carrier,fit.direction);
 chestPitch=fit.radians*57.29578f;wristReach=fit.span;
 if(freeArms&&seatNode&&vehicle_body::verified()&&scene::distance(scene::world(pelvis).p,target)<75.f){
  // A native lock on Neck or Clavicle can leave the shoulders upright
  // even with a correctly inclined Spine2. Publish the full chain.
  pilot_pose::BikePosture posture{pivot,fit.direction,scale};
  auto hips=scene::world(pelvis);hips.p=target;
  vehicle_body::releaseWorldOverride(pelvis);
  if(scene::setWorld(pelvis,hips))
   riderLinked=pilot_pose::publish(rig,seatNode,carrier,grabbed,goals,nullptr,&posture);
 }
 if(!riderLinked)passenger_ik::rider(rig,carrier,target,false,car->id,false,&direction);
 hipMiss=scene::distance(scene::world(pelvis).p,target);
 if(!(hipMiss<1.f))return;
 for(int i=0;i<2;i++){
  auto thigh=scene::find(rig,i?"Bip01 R Thigh":"Bip01 L Thigh");
  auto calf=scene::find(rig,i?"Bip01 R Calf":"Bip01 L Calf");
  auto foot=scene::find(rig,i?"Bip01 R Foot":"Bip01 L Foot");
  auto toe=scene::find(rig,i?"Bip01 R Toe0":"Bip01 L Toe0");
  footMiss[i]=-1;
  if(!thigh||!calf||!foot)continue;
  const float side=i?1.f:-1.f;
  auto anchor=seat.ankle;anchor.x*=side;
  auto goal=toWorld(anchor);
  auto dir=[&](Vector v){return scene::rotate(basis,mounted_frame::apply(pose.r,v));};
  passenger_ik::solve(thigh,calf,foot,goal,dir({side*.59f,1,.42f}));
  footMiss[i]=scene::distance(goal,scene::world(foot).p);
  if(toe){
   auto boot=scene::world(foot);
   auto swing=knee_steering::align(scene::world(toe).p-boot.p,dir({side*.12f,1,-.31f}));
   knee_steering::orient(foot,mounted_frame::mul(swing,rotation(boot)));
  }
 }
}

// Each fitted local skin contains four separate, unanimated identity
// children of the original chassis joint. Work from their parent's bind pose
// every time. No changes to actor collision, the camera or the driver seat.
void articulate(void* root){
 if(!root||!serial||!family()||!car||car->id!=serial)return;
 auto fork=scene::find(root,"FCBikeFork"),front=scene::find(root,"FCBikeFront"),rear=scene::find(root,"FCBikeRear");
 auto chassis=scene::find(root,"FCBikeFrame");
 if(!fork||!front||!rear||!chassis)return;
 auto carrier=scene::parent(fork);
 if(!carrier||scene::parent(front)!=carrier||scene::parent(rear)!=carrier||scene::parent(chassis)!=carrier)return;
 const auto frame=scene::world(root),base=scene::world(carrier);
 if(!(frame.scale>.01f&&base.scale>.01f))return;
 auto m=rotation(frame),inv=mounted_frame::transpose(m);
 if(wheels.id!=serial){wheels={};wheels.id=serial;wheels.last=frame.p;}
 const auto delta=mounted_frame::apply(inv,frame.p-wheels.last)*(1.f/frame.scale);
 wheels.last=frame.p;
 int type=family();
 const auto& fit=bike_fit::fits[type-1];
 if(scene::distance(delta,{})<78.f){
  // The front follows a slightly longer arc in a turn. Updates can
  // repeat in a presentation frame. Only measured travel advances tyres.
  const float advance[2]={delta.y/(std::cos(yaw)*fit.front.radius),delta.y/fit.rear.radius};
  for(int i=0;i<2;i++)wheels.spin[i]=std::remainder(wheels.spin[i]-advance[i],6.28318531f);
 }
 const auto rig=assembly();
 const auto previous=mounted_frame::apply(inv,base.p-frame.p)*(1.f/frame.scale);
 auto pose=[&](void* part,const bike_fit::Pose& transform){
   const auto p=transform.at(previous);
   const auto& r=transform.r;
   Transform wanted=base;
   auto out=mounted_frame::mul(m,mounted_frame::mul(r,mounted_frame::mul(inv,rotation(base))));
   memcpy(wanted.r,out.a,sizeof wanted.r);
   wanted.p=frame.p+mounted_frame::apply(m,p)*frame.scale;
   return scene::setWorld(part,wanted);
 };
 const bool ok=pose(chassis,rig.frame)&&pose(fork,rig.fork)&&
   pose(front,rig.fork.wheel(fit.front,wheels.spin[0]))&&pose(rear,rig.frame.wheel(fit.rear,wheels.spin[1]));
 static ULONGLONG next=0;
 if(!testDir.empty()&&GetTickCount64()>=next){
  next=GetTickCount64()+124;
  std::ofstream(testDir+"\\bike-wheels.json")<<"{\"ref\":"<<serial<<",\"clock\":"<<GetTickCount64()
   <<",\"moved\":"<<ok<<",\"fork\":"<<yaw<<",\"bank\":"<<suspension.bank.x<<",\"pitch\":"<<suspension.pitch.x
   <<",\"front\":"<<wheels.spin[0]<<",\"rear\":"<<wheels.spin[1]<<"}";
 }
}
}
