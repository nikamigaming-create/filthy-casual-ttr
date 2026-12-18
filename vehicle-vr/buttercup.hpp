#pragma once
// Local X points aft. All gait lengths are in the unscaled horse mesh.
namespace buttercup {
inline bool isHorse(const creature_catalog::Species* sp){return sp&&!strcmp(sp->id,"buttercup");}
struct Foot {
 scene::Vec anchor{};
 bool down=false;
 float recovery=0;
 scene::Vec start{};
 unsigned strikes=0,samples=0;
 float slip=0,vertical=0;
 unsigned supported=0,missing=0;
};
struct Motion {
 Foot feet[4]{};
 float phase=0,energy=0,trot=0,gallop=0,velocity=0;
 scene::Vec last{},facing{};
 bool primed=false;
 ULONGLONG prev=0,moved=0;
 void* owner=nullptr;
 unsigned pending=0,played=0,failed=0,servo=0,clack=0;
};
inline Motion lead;
inline auto& feet=lead.feet;
inline float &phase=lead.phase,&trot=lead.trot,&gallop=lead.gallop,&energy=lead.energy;
inline unsigned &pending=lead.pending,&played=lead.played,&failed=lead.failed,&servo=lead.servo,&clack=lead.clack;
// The pose may run again during publication. Only consume queued contacts
// from the native game loop, never call scripts from render publication.

inline void sound(Form* horse){
 if(!pending)return;
 static Script* fx[]={
  compile("begin function {}\nPlaySound NPCBrahminFootL\nSetFunctionValue 1\nend"),
  compile("begin function {}\nPlaySound NPCBrahminFootR\nSetFunctionValue 1\nend"),
  compile("begin function {}\nPlaySound NPCBigHornerWalkFootL\nSetFunctionValue 1\nend"),
  compile("begin function {}\nPlaySound NPCBigHornerWalkFootR\nSetFunctionValue 1\nend")};
 static Script* mechanical[]={
  compile("ref effect\nbegin function {}\nlet effect := GetFormFromMod \"Filthy Casual Buttercup.esp\" \"000801\"\nif eval effect\nPlaySound effect\nSetFunctionValue 1\nendif\nend"),
  compile("ref effect\nbegin function {}\nlet effect := GetFormFromMod \"Filthy Casual Buttercup.esp\" \"000802\"\nif eval effect\nPlaySound effect\nSetFunctionValue 1\nendif\nend")};
 unsigned mask=pending;pending=0;
 if(!testDir.empty()){
  static std::ofstream out(testDir+"\\buttercup-audio.csv");
  static unsigned rows=0;
  LARGE_INTEGER q,f;QueryPerformanceCounter(&q);QueryPerformanceFrequency(&f);
  if(rows++<1200)out<<q.QuadPart<<","<<f.QuadPart<<","<<mask<<std::endl;
 }
 for(int k=0;k<2;k++)if(mask&(16u<<k)){
  if(!mechanical[k]){++failed;continue;}
  auto result=callOn(mechanical[k],horse);
  if(result.type==1&&result.value.number==1)++(k?clack:servo);else ++failed;
 }
 for(unsigned i=0;i<4;i++)if(mask&(1u<<i)){
  if(!fx[i]){++failed;continue;}
  auto result=callOn(fx[i],horse);
  if(result.type==1&&result.value.number==1)++played;else ++failed;
 }
}
inline float smooth(float u){
 u=std::clamp(u,0.f,1.f);return u*u*(3-2*u);
}
// Rx(roll) Ry(pitch), optionally inverted for the ankle.
inline void joint(void* node,float pitch,float roll=0,bool inverse=false){
 auto& t=scene::local(node);
 float c=std::cos(pitch),s=std::sin(pitch),a=std::cos(roll),b=std::sin(roll);
 float m[3][3]={{c,0,s},{b*s,a,-b*c},{-a*s,b,a*c}};
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)t.r[i][j]=inverse?m[j][i]:m[i][j];
}
inline void solve(void* upper,void* shin,void* hoof,scene::Vec v,bool front,float toe){
 auto a=scene::local(shin).p,b=scene::local(hoof).p;
 float l=std::hypot(a.x,a.z),r=std::hypot(b.x,b.z);
 float yz=std::hypot(v.y,v.z),roll=std::atan2(v.y,-v.z);
 float cosK=(v.x*v.x+yz*yz-l*l-r*r)/(2*l*r);
 float knee=(front?-1.f:1.f)*std::acos(std::clamp(cosK,-1.f,1.f));
 float thigh=std::atan2(-v.x,yz)-std::atan2(r*std::sin(knee),l+r*std::cos(knee));
 float hip=thigh-std::atan2(-a.x,-a.z);
 float shank=thigh+knee-std::atan2(-b.x,-b.z);
 joint(upper,hip,roll);
 joint(shin,shank-hip);
 joint(hoof,shank-toe,roll,true);
}
inline bool pose(void* root,bool reset=false,float pace=-100.f,Motion& state=lead,Form* actor=nullptr){
 auto body=scene::find(root,"FCButterBody");if(!body)return false;
 auto& [feet,phase,energy,trot,gallop,velocity,last,facing,primed,prev,moved,owner,pending,played,failed,servo,clack]=state;
 auto now=GetTickCount64();
 auto frame=scene::world(root);
 auto p=frame.p,delta=p-last;

 auto heading=scene::rotate(frame,{0,1,0});
 float turning=scene::distance(heading,facing)*34.f;
 float distance=std::hypot(delta.x,delta.y);
 bool fresh=reset||!primed||owner!=root||now-prev>250||distance>45||turning>28;
 distance=std::hypot(distance,turning);
 float dt=fresh?0.f:float(now-prev)*.001f;
 // The restrained native actor jitters a few hundredths of a unit.
 // Accumulate real slow travel from the last accepted pose, ignoring noise.
 if(fresh||distance>.18f){last=p;facing=heading;}
 else distance=0;
 prev=now;owner=root;primed=!reset;
 if(fresh){
  phase=energy=trot=gallop=velocity=0;
  pending=played=failed=servo=clack=0;
  for(auto& foot:feet)foot={};
  distance=0;moved=0;
 }
 auto base=scene::world(body);
 if(base.scale<.01f)return false;
 constexpr float tau=6.2831853f,strideWalk=70.f;
 if(distance>.005f)moved=now;
 velocity=velocity*std::exp(-dt*8.f)+distance*8.f;
 // Do not keep swinging a leg at rest from controller creep on a slope.
 bool moving=now-moved<95&&(pace!=0.f||velocity>10.f);
 energy+=std::clamp((moving?1.f:0.f)-energy,-dt*3.8f,dt*7.f);
 // The controller can cap speed downhill. Select the requested gait once
 // movement is established, keeping every footfall tied to real travel.
 float run=pace==-100.f?smooth((velocity-105.f)/65.f):smooth((pace-6.2f)/2.f)*smooth((velocity-48.f)/46.f);
 trot+=std::clamp(run-trot,-dt*2.f,dt*2.f);
 // Extend the stride at speed. The gallop leads with the right fore,
 // after two hind beats and the left fore, then has a suspension phase.
 gallop+=std::clamp(smooth((pace-11.f)/1.8f)*run-gallop,-dt*2.5f,dt*2.5f);
 float stride=strideWalk+14.f*trot+36.f*gallop;
 if(distance>.005f){
  float forward=-scene::inverseRotate(base,delta).x;
  phase+=std::copysign(distance/(stride*base.scale),turning>std::abs(forward)?1.f:forward)*tau;
  phase-=tau*std::floor(phase/tau);
 }
 float t=float(now%3600000)*.001f;
 auto pulse=[](float a){float u=std::max(0.f,std::cos(a));return u*u*u*u*u*u;};
 float idle=1-energy;
 // Raise the withers as the load moves over a supporting leg. Respect
 // the shortest leg's reach even when a turn lengthens the outside step.
 float bob=energy*(2.1f-.7f*std::cos(phase*2.f-.55f))+idle*(5.3f+.16f*std::sin(t*2.1f));
 bob+=gallop*(1.1f+2.2f*std::cos(phase+.7f));
 auto& mount=scene::local(body);
 // Rebuild the unbobbled frame, including native slope pitch, before
 // transforming any world anchors. Bob is added along local Z below.
 mount.p.z=54.62517f*mount.scale;
 scene::update(body);
 base=scene::world(body);

 const char* legs[][3]={{"FCButterFrontLUpper","FCButterFrontLShin","FCButterFrontLHoof"},
                         {"FCButterFrontRUpper","FCButterFrontRShin","FCButterFrontRHoof"},
                         {"FCButterRearLUpper","FCButterRearLShin","FCButterRearLHoof"},
                         {"FCButterRearRUpper","FCButterRearRShin","FCButterRearRHoof"}};
 void* ends[4]{},*uppers[4]{},*shins[4]{};
 scene::Vec targets[4]{};
 float toes[4]{};
 bool settling=false;for(auto& f:feet)settling|=f.recovery>0;
 for(int i=0;i<4;i++){
  auto upper=scene::find(body,legs[i][0]),shin=scene::find(body,legs[i][1]),hoof=scene::find(body,legs[i][2]);
  if(!upper||!shin||!hoof)return false;
  ends[i]=hoof;uppers[i]=upper;shins[i]=shin;
  // LH, LF, RH, RF at walk. Bring the forefeet into diagonal pairs at trot.
  float offsets[]={.75f-.25f*trot,.25f-.25f*trot,0,.5f};
  float running[]={.66f,-.47f,0.f,.87f};
  float u=phase/tau+offsets[i]+(running[i]-offsets[i])*gallop;u-=std::floor(u);
  float stance=.59f-.12f*trot-.155f*gallop;
  float swing=std::max(0.f,(u-stance)/(1-stance));
  float arch=std::sin(.5f*tau*swing);
  float lift=arch*arch*energy;
  bool front=i<2;
  // Cubic swing in world space with zero speed at lift-off and landing.
  float x=(front?-1.f:3.f)+stride*(u-.5f*stance-smooth(swing))*energy;
  scene::Vec v{x,0,-50.f+lift*((front?12.f:9.f)+3*trot)};
  auto& foot=feet[i];
  auto origin=base.p+scene::rotate(base,scene::local(upper).p)*base.scale;
  auto locked=scene::inverseRotate(base,foot.anchor-origin)*(1.f/base.scale);
  bool down=swing==0||energy==0;
  // A turn or a stop can leave one leg stretched. Instead of snapping
  // back, lift it and take a short corrective step under the body.
  float reach=std::hypot(locked.x,locked.y);
  if(foot.down&&down&&(reach>22.8f||(energy==0&&!settling&&reach>9.f))){
   foot.start=locked;foot.recovery=1;settling=true;
  }
  if(foot.recovery>0){
   foot.recovery=std::max(0.f,foot.recovery-std::max(dt*(energy==0?5.2f:3.6f),distance/(22.f*base.scale)));
   auto w=smooth(foot.recovery);
   v.x+=(foot.start.x-v.x)*w;v.y=foot.start.y*w;
   float hop=std::sin(.5f*tau*foot.recovery);
   v.z+=6.f*hop*hop;
   if(foot.recovery>0)down=false;
  }
  if(down&&!foot.down){
   foot.anchor=origin+scene::rotate(base,v)*base.scale;
   ++foot.strikes;
  }else if(down){
   v.x=locked.x;v.y=locked.y;
  }
  // Sample the supporting surface at the actual contact, including
  // the leading and trailing hooves on opposite sides of a crest.
  auto ground=down?foot.anchor:origin+scene::rotate(base,v)*base.scale;
  ground.z=p.z;
  auto hit=ground;hit.z-=42.f;
  scene::Vec normal{};Form* object=nullptr;
  bool supported=road_contacts::ray(ground+scene::Vec{0,0,36},hit,normal,object,actor?actor:car,player)
                 &&normal.z>.5f&&std::abs(hit.z-p.z)<29.f;
  if(!supported)supported=road_contacts::landscape(ground,26,hit,normal);
  // Project the pivot to the terrain in world space, then solve all
  // three local axes together. Local Z is tilted on a grade.
  float height=(supported?hit.z:p.z)+7.62517f*base.scale;
  ground.z=height+(down?0.f:(v.z+50.f)*base.scale);
  v=scene::inverseRotate(base,ground-origin)*(1.f/base.scale);
  if(down){
   if(!foot.down&&foot.strikes>1&&supported&&!fresh){
    pending|=1u<<i;
    if(front)pending|=32u;
   }
   foot.anchor.z=height;
   if(supported)++foot.supported;else ++foot.missing;
  }
  // One quiet linkage sound per cycle, restricted to a genuine lift.
  if(i==0&&foot.strikes%3==0&&foot.down&&!down&&energy>.75f&&moving)pending|=16u;
  foot.down=down;
  targets[i]=v;
  toes[i]=-lift*(front?.79f:.45f)*(1.55f-swing);
  float limit=front?55.94f:59.4f;
  bob=std::min(bob,v.z+std::sqrt(std::max(0.f,limit*limit-v.x*v.x-v.y*v.y)));
 }
 mount.p.z=(54.62517f+bob)*mount.scale;
 for(int i=0;i<4;i++){
  targets[i].z-=bob;
  solve(uppers[i],shins[i],ends[i],targets[i],i<2,toes[i]);
 }
 auto neck=scene::find(body,"FCButterNeck"),head=scene::find(body,"FCButterHead"),tail=scene::find(body,"FCButterTail");
 auto left=scene::find(body,"FCButterEarL"),right=scene::find(body,"FCButterEarR");
 if(!neck||!head||!tail||!left||!right)return false;
 float look=idle*(pulse(.76f*t)-pulse(.76f*t+2.5f));
 float nod=energy*(.102f-.058f*trot)*std::sin(phase*2-.65f)+idle*(.022f*std::sin(t*2.1f)-.13f*pulse(t*.91f));
 nod+=gallop*(-.14f+.115f*std::sin(phase));
 joint(neck,nod,.12f*look+.028f*energy*std::sin(phase));
 joint(head,-.58f*nod+.04f*std::sin(2*phase)*energy+.07f*look,-.1f*look);
 joint(left,.5f*pulse(t*2.3f)+nod,.2f*look);
 joint(right,.44f*pulse(t*1.72f+1.f)+nod,-.17f*look);
 joint(tail,-.32f*gallop-.14f*energy+.1f*energy*std::cos(2*phase-.8f),.24f*energy*std::sin(phase-.7f)+.56f*pulse(t*.86f)*std::sin(t*6.f));
 scene::update(body);
 if(!testDir.empty())for(int i=0;i<4;i++){
  auto& f=feet[i];if(!f.down)continue;
  auto err=scene::world(ends[i]).p-f.anchor;
  f.vertical=std::max(f.vertical,std::abs(err.z));
  f.slip=std::max(f.slip,std::hypot(err.x,err.y));++f.samples;
 }
 return true;
}
}
