#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <fstream>
#include "../nvse_api.hpp"
#include "../build_adapter.hpp"
#include "../native_pose_dispatch.hpp"
#include "cord.hpp"
#include "skin_batches.hpp"
#include "../pool-vr/adapter.hpp"
#include <share.h>
#include "../vehicle-vr/mounted_frame.hpp"
#include "../vehicle-vr/adapter.hpp"
// Dead Ringers: two pilots in bolted-down power armour, two people on the sand with somebody else's arms.
namespace ringers {
constexpr const char* Esp="FCDeadRingers.esp";
constexpr float RigY=-215,RigZ=126;
constexpr Vec CordRoof{-50,16,172};  // where a cord leaves a cage, from the middle of its rig, in the pilot's own directions
Scripts* scripts=nullptr;FILE* file=nullptr;std::string testDir;bool active=false,inGame=false;DWORD owner=0;
void log(const char* f,...){if(!file)return;va_list a;va_start(a,f);vfprintf(file,f,a);va_end(a);fputc('\n',file);fflush(file);}
Form* lookup(unsigned id){
 // TESForm map of 1.4.0.525: buckets at +4 and +8, chain entries {next,key,value}.
 auto map=*reinterpret_cast<char**>(0x11C54C0);if(!map||!id)return nullptr;auto n=scene::field<unsigned>(map,4);auto buckets=scene::field<void***>(map,8);if(!n||!buckets)return nullptr;
 for(auto e=reinterpret_cast<void**>(buckets[id%n]);e;e=reinterpret_cast<void**>(e[0]))if(reinterpret_cast<unsigned>(e[1])==id)return static_cast<Form*>(e[2]);return nullptr;
}
Form* player(){return lookup(0x14);}
template<class... A> Element call(Script* s,A... a){Element e{};if(s)scripts->call(s,nullptr,nullptr,&e,sizeof...(a),a...);return e;}
u32 bits(float f){u32 u;memcpy(&u,&f,4);return u;}
Form* formOf(const Element& e){return e.type==2?e.value.form:nullptr;}
Script* make(const char* name,const char* text){auto s=scripts->compile(text);if(!s)log("BAD SCRIPT %s",name);return s;}
Form* locate(const char* mod,unsigned id){char q[160];sprintf_s(q,"GetFormFromMod \"%s\" \"%06X\"",mod,id);return formOf(call(scripts->expression(q)));}
enum Noise {FleshS,BigS,GuardS,TearS,CheerS,GroanS,BellS,GateS,ZapS,Noises};
Script *spawn=nullptr,*calm=nullptr,*place=nullptr,*sever=nullptr,*finish=nullptr,*burst=nullptr,*noise=nullptr,*say=nullptr,*clear=nullptr,*dress=nullptr,*undress=nullptr,*speed=nullptr,*seat=nullptr,*asked=nullptr,*suit=nullptr,*watch=nullptr,*act=nullptr,*away=nullptr,*resize=nullptr,*strip=nullptr;
Form *cords[2]{},*bursts[3]{};
Form *spot[6]{},*cell=nullptr,*spray=nullptr,*sounds[Noises]{},*armour[2]{},*helmet[2]{},*latch=nullptr;
enum Spots {PilotAt,RivalAt,MineAt,TheirsAt,EntryAt,MiddleAt};
enum class Stage {Away,Foyer,Rig,Fight,Over} stage=Stage::Away;
struct Side {Cord cord;int who=0;bool fitted=false,mended=false;unsigned id=0;ULONGLONG born=0;Puppet puppet;Fighter body;Shape shape;bool ready=false;bool down=false;ULONGLONG synced=0,popUntil=0;float pop=0,popSpeed=0;Blow last;} sides[2];
struct Fan {unsigned id=0;ULONGLONG next=0;} fans[12];Form *seats[12]{},*cheering[3]{};ULONGLONG nextFan=0;int fanCount=0;float hype=0;
unsigned rival=0,shell=0;Puppet grip;Pilot pilot;Bot bot;Bot practice;float showTimer=0;
struct Event {int kind;int side;Blow blow;};std::vector<Event> events;
ULONGLONG last=0,padUntil=0,overAt=0,slowUntil=0,lastLoop=0,raised=0;Vec handBefore[2]{};float swing[2]{};int punches=0,cheers=0;Blow lastBlow{};bool autoPilot=false,alwaysPop=false,hooked=false;
Vec ground{};       // the middle of the pit in the world
void* rootOf(unsigned id){auto f=lookup(id);return f?scene::root(f):nullptr;}
ULONGLONG now(){return GetTickCount64();}
void tell(const char* f,...){char b[200];va_list a;va_start(a,f);vsprintf_s(b,f,a);va_end(a);log("SAY %s",b);call(say,b);}
void sound(Noise n,Vec at){if(sounds[n])call(noise,sounds[n],spot[MiddleAt],bits(at.x),bits(at.y),bits(at.z));}
void compileAll(){
 spawn=make("spawn","ref base\nref at\nref made\nbegin function {base at}\nlet made := at.PlaceAtMe base 1\nif eval IsFormValid made\nmade.SetRestrained 1\nmade.SetAV Aggression 0\nmade.SetAV Confidence 4\nmade.SetAV Assistance 0\nmade.SetWeaponOut 0\nmade.SetAV Health 9000\nSetFunctionValue made\nendif\nend");
 calm=make("calm","ref who\nbegin function {who}\nwho.SetRestrained 1\nwho.StopCombat\nwho.SetWeaponOut 0\nSetFunctionValue 1\nend");
 place=make("place","ref who\nfloat x\nfloat y\nfloat z\nfloat yaw\nbegin function {who x y z yaw}\nwho.SetPos x x\nwho.SetPos y y\nwho.SetPos z z\nwho.SetAngle z yaw\nend");
 sever=make("sever","ref who\nint part\nint burst\nbegin function {who part burst}\nwho.DismemberLimb part burst\nSetFunctionValue 1\nend");
 finish=make("finish","ref who\nref by\nfloat push\nbegin function {who by push}\nwho.SetRestrained 0\nwho.KillActor\nby.PushActorAway who push\nend");
 burst=make("burst","ref what\nref mark\nfloat x\nfloat y\nfloat z\nbegin function {what mark x y z}\nmark.SetPos x x\nmark.SetPos y y\nmark.SetPos z z\nmark.PlaceAtMe what 1\nend");
 noise=make("noise","ref what\nref mark\nfloat x\nfloat y\nfloat z\nbegin function {what mark x y z}\nmark.SetPos x x\nmark.SetPos y y\nmark.SetPos z z\nmark.PlaySound3D what\nend");
 say=make("say","string_var s\nbegin function {s}\nMessageExAlt 3 \"%z\" s\nsv_destruct s\nend");
 clear=make("clear","ref who\nbegin function {who}\nif eval IsFormValid who\nwho.Disable\nendif\nend");
 suit=make("suit","ref who\nref a\nref b\nbegin function {who a b}\nwho.RemoveAllItems\nwho.AddItem a 1 1\nwho.EquipItem a 1 1\nwho.AddItem b 1 1\nwho.EquipItem b 1 1\nend");
 dress=make("dress","ref a\nref b\nref at\nbegin function {a b at}\nplayer.MoveTo at\nplayer.AuxVarSetFlt \"*_FCDRArmor\" (player.GetItemCount a)\nplayer.AuxVarSetFlt \"*_FCDRHelm\" (player.GetItemCount b)\nplayer.AuxVarSetRef \"*_FCDRWore\" (player.GetEquippedObject 2)\nplayer.SetWeaponOut 0\nplayer.AddItem a 1 1\nplayer.EquipItem a 1 1\nplayer.AddItem b 1 1\nplayer.EquipItem b 1 1\nend");
 undress=make("undress","ref a\nref b\nref at\nref old\nbegin function {a b at}\nplayer.UnequipItem a 0 1\nplayer.UnequipItem b 0 1\nplayer.RemoveItem a 1 1\nplayer.RemoveItem b 1 1\nlet old := player.AuxVarGetRef \"*_FCDRWore\"\nif eval IsFormValid old && player.GetItemCount old\nplayer.EquipItem old 0 1\nendif\nplayer.MoveTo at\nend");
 speed=make("speed","float s\nbegin function {s}\nSetGlobalTimeMultiplier s\nend");
 strip=make("strip","ref who\nbegin function {who}\nwho.RemoveAllItems\nend");
 resize=make("resize","ref who\nfloat s\nbegin function {who s}\nwho.SetScale s\nend");
 away=make("away","ref who\nbegin function {who}\nif eval IsFormValid who\nwho.MarkForDelete\nendif\nend");
 act=make("act","ref who\nref idle\nbegin function {who idle}\nwho.PlayIdle idle\nend");
 watch=make("watch","ref thing\nref handler\nbegin function {thing}\nlet handler := (begin function {ref what, ref who}\nif eval who == player\nplayer.AuxVarSetFlt \"*_FCDRDo\" 1\nendif\nend)\nSetEventHandler \"OnActivate\" handler \"first\"::thing\nend");
 asked=make("asked","begin function {}\nSetFunctionValue (player.AuxVarGetFlt \"*_FCDRDo\")\nplayer.AuxVarSetFlt \"*_FCDRDo\" 0\nend");
}
bool load(){
 cell=locate(Esp,0x800);if(!cell){log("the pit is not installed");return false;}
 // Persistent markers were written in this order by arena.py; it prints them as it goes.
 const unsigned first=0x900;for(int i=0;i<6;i++)if(!(spot[i]=locate(Esp,first+i))){log("no marker %d",i);return false;}
 latch=locate(Esp,0x908);for(int i=0;i<12;i++)seats[i]=locate(Esp,0x910+i);for(int i=0;i<3;i++)cheering[i]=locate("FalloutNV.esm",0x033CDB+i);
 const unsigned s[]={0x033305,0x0789BD,0x07DCAF,0x075329,0,0,0x05A23A,0x1742E3,0x07BEF9};for(int i=0;i<int(std::size(s));i++)if(s[i])sounds[i]=locate("FalloutNV.esm",s[i]);
 sounds[CheerS]=locate("ThePitt.esm",0);sounds[CheerS]=locate("FalloutNV.esm",0x092646);sounds[GroanS]=locate("FalloutNV.esm",0x09265A);
 for(int i=0;i<2;i++)cords[i]=locate(Esp,0x909+i);
 const unsigned heads[]={0x01540D,0x0B67B9,0x0BB636};for(int i=0;i<3;i++)bursts[i]=locate("FalloutNV.esm",heads[i]);   // the game's own, by Flesh
 spray=locate(Esp,0x830);for(int i=0;i<2;i++){armour[i]=locate(Esp,0x831+2*i);helmet[i]=locate(Esp,0x832+2*i);}      // blue, red
 compileAll();return spawn&&calm&&place&&sever&&finish&&burst&&noise&&say&&clear&&dress&&undress&&speed&&asked&&suit&&resize&&strip&&armour[1]&&helmet[1];
}
Facing north(){return {0,1};}
// Where the headset looks, in degrees clockwise from north. Only asks TTWVR; changes nothing in it.
bool looking(float& yaw){
 auto manager=vehicle_adapter::manager();if(!manager||!build_adapter::inventory120)return false;mounted_frame::Mat m;
 reinterpret_cast<mounted_frame::Rotation>(build_adapter::inventory120+ttr_field::get().worldRotation)(manager,&m,static_cast<unsigned char*>(manager)+vehicle_adapter::headRotation());
 float x=m.a[0][1],y=m.a[1][1];if(!std::isfinite(x+y)||std::hypot(x,y)<.2f)return false;yaw=std::atan2(x,y)*57.29578f;return true;
}
// Moving somebody to the rig brings their old heading along, so they are turned to the ring once they stand there.
ULONGLONG alignAt=0;int aligned=0;
void align(ULONGLONG now){
 if(!alignAt||now<alignAt)return;float yaw=0;alignAt=now+300;if(!looking(yaw)){if(++aligned>12)alignAt=0;return;}
 log("FACING %.1f",yaw);if(std::abs(yaw)<4||++aligned>8){alignAt=0;pilot.set=false;return;}// The view's heading is TTWVR's own number. The player's angle in the game does not move it.
 auto& native=scene::field<float>(vehicle_adapter::manager(),ttr_field::get().yaw);if(std::isfinite(native))native=std::remainder(native-yaw*.01745329f,6.2831853f);
}
// Out of sight at once, deleted only when the pit is left. The game's own workers may still be busy with the fallen.
std::vector<unsigned> gone;
void remove(unsigned& id){if(auto f=lookup(id)){call(clear,f);gone.push_back(id);}id=0;}
ULONGLONG buryAt=0;
void bury(ULONGLONG now){if(stage!=Stage::Away||gone.empty()){buryAt=0;return;}if(!buryAt)buryAt=now+5000;if(now<buryAt)return;for(auto id:gone)if(auto f=lookup(id))call(away,f);gone.clear();buryAt=0;}
void bring(int s,int who){
 auto& q=sides[s];remove(q.id);{auto cord=q.cord;q={};q.cord=cord;}q.who=(who%Everybody+Everybody)%Everybody;
 for(int tries=0;tries<Everybody;tries++){
  auto base=locate(Roster[q.who].file,Roster[q.who].id);auto made=base?formOf(call(spawn,base,spot[s?TheirsAt:MineAt])):nullptr;
  if(made){q.id=made->id;if(Roster[q.who].body->gloves)call(strip,made);break;}
  log("could not bring %s",Roster[q.who].text);q.who=(q.who+1)%Everybody;
 }
 q.born=GetTickCount64();q.body.corner=s?1.f:-1.f;q.body.pos=ground+Ring.out({0,q.body.corner*50,0});q.body.look={-Ring.x*q.body.corner,-Ring.y*q.body.corner};
 tell(s?"Theirs: %s":"Yours: %s",Roster[q.who].text);
}
void board(){
 ground=scene::field<Vec>(spot[MiddleAt],0x30);ground.z-=60;remove(shell);call(dress,armour[0],helmet[0],spot[PilotAt]);pilot={};pilot.look=north();stage=Stage::Rig;alignAt=GetTickCount64()+700;aligned=0;
 if(!sides[0].id)bring(0,0);if(!sides[1].id)bring(1,1);padUntil=GetTickCount64()+1800;sound(GateS,ground+Vec{0,RigY,RigZ+80});log("STAGE rig");
}
// The game hardly lights whoever the player is, so the rigs' suits shine a little by themselves. The game shares a model's
// materials between everybody who wears it: they are put back when the pit is left.
struct Shine {void* material;Vec was;};std::vector<Shine> shining;ULONGLONG shineAt=0;
void shine(void* n,Vec colour){
 static const char* const Suit[]={"UpperBody","PipboyOff","PipboyOn","Arms02","Helmet","Neckpiece"};
 for(auto part:Suit)if(!strncmp(scene::name(n),part,strlen(part))&&!reinterpret_cast<void*(__thiscall*)(void*)>(scene::field<void**>(n,0)[3])(n)){
  auto material=scene::field<void*>(n,0xA4);if(!material||std::any_of(shining.begin(),shining.end(),[&](auto& s){return s.material==material;}))continue;
  scene::retain(material);auto& glow=scene::field<Vec>(material,0x28);shining.push_back({material,glow});glow=colour;
 }
 eachChild(n,[&](void* c){shine(c,colour);});
}
void shine(ULONGLONG now){if(now<shineAt)return;shineAt=now+500;if(auto me=rootOf(player()->id))shine(me,{.03f,.08f,.17f});}
void dull(){for(auto& s:shining){scene::field<Vec>(s.material,0x28)=s.was;scene::release(s.material);}shining.clear();}
void leave(){dull();call(undress,armour[0],helmet[0],spot[EntryAt]);call(speed,bits(1.f));stage=Stage::Foyer;log("STAGE foyer");}
void start(){
 if(!sides[0].ready||!sides[1].ready)return;for(auto& s:sides){auto p=s.body.pos;auto l=s.body.look;s.body=Fighter{};s.body.pos=p;s.body.look=l;s.puppet.fit(s.body);}
 pilot.set=false;bot=Bot{};bot.seed=GetTickCount();bot.wait=1.6f;bot.style=Roster[sides[1].who].body->style;practice=Bot{};practice.style=Roster[sides[0].who].body->style;practice.seed=bot.seed*7+1;practice.skill=.85f;punches=0;stage=Stage::Fight;tell("%s  against  %s. FIGHT!",Roster[sides[0].who].text,Roster[sides[1].who].text);sound(BellS,ground+Vec{0,0,90});sound(CheerS,ground+Vec{0,0,220});log("STAGE fight");
}
// Once, in a long session, the fighters stood still while the bout went on. If it happens again, say what was missing.
struct Frames {int asked,broken,headless,posed;};Frames frames{};
void watchFrames(ULONGLONG now){
 static ULONGLONG next=0;if(now<next)return;next=now+2000;
 if(stage==Stage::Fight&&!frames.posed)log("STILL asked=%d broken=%d headless=%d",frames.asked,frames.broken,frames.headless);frames={};
}
// One completed frame of the game's own animation has just been written. Ours goes on top.
void published(bool completed){
 ++frames.asked;frames.broken+=!completed;
 if(!completed||!active||!inGame||GetCurrentThreadId()!=owner||stage<Stage::Rig)return;
 auto me=player();auto rig=me?scene::root(me):nullptr;if(!rig)return;
 LARGE_INTEGER f,n;QueryPerformanceFrequency(&f);QueryPerformanceCounter(&n);auto us=ULONGLONG(n.QuadPart*1000000/f.QuadPart);float dt=last?float(us-last)*1e-6f:.011f;
 // The game can write one frame's pose more than once. Time and blows move on once; the pose goes on every time.
 const bool fresh=dt>=.004f;if(fresh)last=us;dt=std::min(std::max(dt,.0001f),.05f);const float real=dt,time=float(us%1000000000ull)*1e-6f;if(slowUntil>GetTickCount64())dt*=.3f;
 void* hands[2]={scene::find(rig,"Bip01 L Hand"),scene::find(rig,"Bip01 R Hand")};auto head=scene::find(rig,"Bip01 Head");if(!hands[0]||!hands[1]||!head){++frames.headless;return;}
 Vec eye=scene::world(head).p,at[2]={scene::world(hands[0]).p,scene::world(hands[1]).p};
 if(fresh)for(int h=0;h<2;h++){float v=handBefore[h].z?distance(at[h],handBefore[h])/dt:0;swing[h]=std::max(v,swing[h]*std::exp(-dt*9));handBefore[h]=at[h];}
 auto &a=sides[0],&b=sides[1];bool both=a.ready&&b.ready;
 if(both&&fresh){
  bool fight=stage==Stage::Fight;
  if(!a.body.out){if(autoPilot&&stage==Stage::Over)celebrate(a.body,a.puppet.arm,showTimer+=dt,dt);else if(autoPilot)practice.think(a.body,b.body,a.puppet.arm,dt);else pilot.read(a.body,eye,at,a.puppet.arm,dt);}
  if(!b.body.out){if(fight)bot.think(b.body,a.body,b.puppet.arm,dt);else{Bot& q=bot;q.sway+=dt;if(stage==Stage::Over&&a.body.out)celebrate(b.body,b.puppet.arm,q.sway,dt);else{const float k=b.puppet.arm/40;b.body.hop=0;for(int h=0;h<2;h++)b.body.hand[h]=mix(b.body.hand[h],Vec{h?9.f:-9.f,12.f,-9+std::sin(q.sway*2+h)*1.5f}*k,1-std::exp(-dt*5));b.body.walk={};}}}
  if(!fight)a.body.walk={};
  for(auto s:{&a,&b})if(s->popUntil&&!s->down){
   // A spring, and arms that have been let go of.
   s->popSpeed+=((15-s->pop)*250-s->popSpeed*7)*real;s->pop=std::max(0.f,s->pop+s->popSpeed*real);s->body.walk={};
   for(int h=0;h<2;h++)s->body.hand[h]=mix(s->body.hand[h],Vec{h?13.f:-13.f,5.f,-33.f}*(s->puppet.arm/40),1-std::exp(-real*7));
  }
  Fighter was=a.body;
  // Positions are kept from the middle of the pit.
  for(auto s:{&a,&b}){s->body.pos=s->body.pos-ground;for(auto& k:s->body.foot){k.on.z=k.on.z;}}
  walk(a.body,b.body,dt);walk(b.body,a.body,dt);
  for(auto s:{&a,&b}){s->body.pos=s->body.pos+ground;}
 }
 if(grip.ready)for(int h=0;h<2;h++)grip.fist(hands[h],h);
 for(int i=0;i<2;i++){
  auto& s=sides[i];if(!s.ready||s.down)continue;auto root=rootOf(s.id);if(!root||root!=s.puppet.rig){s.ready=false;s.puppet.forget();continue;}
  Fighter shown=s.body;for(auto& k:shown.foot){k.on.x+=ground.x;k.on.y+=ground.y;}
  if(s.puppet.pose(root,shown,s.shape,i==0&&!autoPilot&&!s.popUntil?hands:nullptr,pilot.look,time,s.pop)&&fresh){++frames.posed;remember(s.body,s.shape.knuckles(0),s.shape.knuckles(1),s.shape);}
 }
 // Each pilot is wired to a fighter. A cord comes out when its fighter goes down.
 if(fresh)for(int i=0;i<2;i++)if(auto model=cords[i]?scene::root(cords[i]):nullptr){
  auto& s=sides[i];const bool worn=s.ready&&!s.down;const Vec from=ground+Vec{i?-CordRoof.x:CordRoof.x,(RigY+CordRoof.y)*(i?-1.f:1.f),RigZ+CordRoof.z},plug=worn?Puppet::plug(s.shape,s.body.look):Vec{};
  if(worn&&stage==Stage::Fight)for(int h=0;h<2;h++)if(distance(s.body.fist[h],s.body.before[h])>dt*260)s.cord.punch();
  s.cord.hang(model,from,worn?&plug:nullptr,ground.z,!worn?.25f:stage==Stage::Fight?.8f:.4f,real);
 }
 if(both&&fresh&&stage==Stage::Fight)for(int i=0;i<2;i++)for(int h=0;h<2;h++){
  auto r=strike(sides[i].body,sides[1-i].body,sides[1-i].shape,h,dt);if(r.hit==Hit::None)continue;
  lastBlow=r;++punches;if(alwaysPop&&r.finish&&r.part==Head)r.pop=true;
  if(r.pop)sides[1-i].popUntil=GetTickCount64()+1700;
  events.push_back({r.finish?2:0,1-i,r});
  if(r.finish){stage=Stage::Over;overAt=GetTickCount64()+(r.pop?8700:7000);}
 }
}
void fall(int side){
 // Dead first, then in pieces, as the game does it. The other way round it lost track of the body once.
 auto& s=sides[side];auto who=lookup(s.id);if(!who||s.down)return;auto& r=s.last;auto p=s.body.pos;Vec top=s.shape.head;
 call(place,who,bits(p.x),bits(p.y),bits(p.z+2),bits(std::atan2(s.body.look.x,s.body.look.y)*57.29578f));s.down=true;call(finish,who,lookup(sides[1-side].id),bits(r.speed>500?9.f:5.f));
 if(r.part==Head){sound(TearS,top);if(Roster[s.who].body->severs){call(sever,who,1,0);if(Roster[s.who].body->head[1])call(sever,who,2,0);}else if(s.puppet.head[0]>=0)scene::local(s.puppet.node[s.puppet.head[0]]).scale=.01f;const auto popping=bursts[int(Roster[s.who].body->flesh)];if(popping)call(burst,popping,spot[MiddleAt],bits(top.x),bits(top.y),bits(top.z));tell("%s lost their head!",Roster[s.who].text);}
 sound(BellS,ground+Vec{0,0,90});sound(side?CheerS:GroanS,ground+Vec{0,0,220});tell(side?"YOU WIN":"THEY WIN");log("STAGE over winner=%d punches=%d",1-side,punches);
}
// Strapped to a living body while the game runs. Puppet finds these by name and holds them in place.
// Straight onto the skeleton. The script extension's AttachModel keeps a list of its own that the game's loading thread
// reads, and with fighters coming and going that thread fell over it.
void wear(const Side& s,const char* bone,const char* model){
 char path[64];sprintf_s(path,"FCDeadRingers\\%s.nif",model);const auto hand=scene::find(rootOf(s.id),bone);const auto thing=hand?pooladapter::loadOwnVisual(path):nullptr;
 if(!thing){log("could not wear %s: %s",model,hand?pooladapter::ownVisualFailure:"no such bone");return;}
 scene::moveParent(thing,hand);scene::update(thing);
}
void outfit(Side& s,const char* colour){
 const auto& b=*Roster[s.who].body;const auto& p=s.puppet;char model[32];
 for(int i=0;i<2;i++){
  const char* side=i?"r":"l";const char* hand=p.arms[i]?p.joints[p.arms[i].joint[p.arms[i].count-1]].name:b.pivot;
  if(b.gloves){sprintf_s(model,"glove_%s_%s",colour,side);wear(s,hand,model);if(!p.arms[i]){sprintf_s(model,"spring_%s",side);wear(s,hand,model);}continue;}
  char bone[24];sprintf_s(bone,"Bip01 %c UpperArm",i?'R':'L');sprintf_s(model,"arm_%s",colour);wear(s,bone,model);sprintf_s(bone,"Bip01 %c Forearm",i?'R':'L');sprintf_s(model,"wrist_%s",colour);wear(s,bone,model);
 }
 for(int i=0;i<2;i++)if(p.arms[i]){sprintf_s(model,"pad_%s_%s",colour,i?"r":"l");wear(s,p.joints[p.arms[i].joint[0]].name,model);}
 sprintf_s(model,"pack_%s",colour);wear(s,b.pivot,model);
}
void answer(const Event& e){
 auto& s=sides[e.side];auto who=lookup(s.id);auto& r=e.blow;static const char* names[]={"head","body","left arm","right arm"};
 log("BLOW on=%d part=%s hit=%d speed=%.0f damage=%.1f left=%.0f pop=%d finish=%d",e.side,names[r.part],int(r.hit),r.speed,r.damage,s.body.health[r.part],r.pop,r.finish);
 sound(r.hit==Hit::Blocked?FleshS:r.speed>420?BigS:FleshS,r.at);if(r.hit==Hit::Clean&&Roster[s.who].body->flesh==Flesh::Metal)sound(ZapS,r.at);else if(r.hit==Hit::Clean&&spray&&r.speed>230)call(burst,spray,spot[MiddleAt],bits(r.at.x),bits(r.at.y),bits(r.at.z));
 hype=std::min(1.6f,hype+(r.finish?1.2f:r.hit==Hit::Clean?.16f:.04f));if(r.finish)for(auto& f:fans)f.next=now()+GetTickCount64()%7*90;
 if(!who)return;
 if(!r.finish)return;
 s.last=r;slowUntil=now()+(r.pop?2600:1500);call(speed,bits(.3f));
 if(r.pop){wear(s,Roster[s.who].body->neck?Roster[s.who].body->neck:Roster[s.who].body->pivot,"spine");sound(TearS,r.at);sound(CheerS,ground+Vec{0,0,220});tell("%s blows their top!",Roster[s.who].text);log("POP %s",Roster[s.who].text);}
 else fall(e.side);
}
void pads(ULONGLONG now){
 if(now<padUntil||stage!=Stage::Rig)return;Vec base=ground+Vec{0,RigY,RigZ};
 for(int h=0;h<2;h++)for(int p=0;p<2;p++)if(distance(handBefore[h],base+Vec{p?50.f:-50.f,31,86})<24&&swing[h]>30){padUntil=now+1300;bring(p,sides[p].who+1);sound(BigS,base+Vec{0,30,86});return;}
 if(distance(handBefore[0],handBefore[1])<11&&swing[0]+swing[1]>90){padUntil=now+1500;start();return;}
}
void state(ULONGLONG now){
 static ULONGLONG next=0;if(testDir.empty()||now<next)return;next=now+100;auto rig=player()?scene::root(player()):nullptr;auto head=rig?scene::find(rig,"Bip01 Head"):nullptr;Vec e=head?scene::world(head).p:Vec{};
 std::string tmp=testDir+"\\dead-ringers.tmp",out=testDir+"\\dead-ringers.json";{std::ofstream o(tmp,std::ios::trunc);o<<"{\"facing\":"<<(alignAt?0:1)<<",\"swing\":["<<swing[0]<<","<<swing[1]<<"],\"stage\":"<<int(stage)<<",\"punches\":"<<punches<<",\"ground\":["<<ground.x<<","<<ground.y<<","<<ground.z<<"],\"eye\":["<<e.x<<","<<e.y<<","<<e.z<<"],\"hands\":[["<<handBefore[0].x<<","<<handBefore[0].y<<","<<handBefore[0].z<<"],["<<handBefore[1].x<<","<<handBefore[1].y<<","<<handBefore[1].z<<"]],\"sides\":[";
  for(int i=0;i<2;i++){auto& s=sides[i];o<<(i?",":"")<<"{\"who\":\""<<Roster[s.who].text<<"\",\"id\":"<<s.id<<",\"ready\":"<<(s.ready?"true":"false")<<",\"down\":"<<(s.down?"true":"false")<<",\"arm\":"<<s.puppet.arm<<",\"hip\":"<<s.puppet.hip<<",\"pos\":["<<s.body.pos.x<<","<<s.body.pos.y<<","<<s.body.pos.z<<"],\"health\":["<<s.body.health[0]<<","<<s.body.health[1]<<","<<s.body.health[2]<<","<<s.body.health[3]<<"],\"wrists\":[["<<s.shape.wrist[0].x<<","<<s.shape.wrist[0].y<<","<<s.shape.wrist[0].z<<"],["<<s.shape.wrist[1].x<<","<<s.shape.wrist[1].y<<","<<s.shape.wrist[1].z<<"]],\"head\":["<<s.shape.head.x<<","<<s.shape.head.y<<","<<s.shape.head.z<<"]}";}
  o<<"]}";}MoveFileExA(tmp.c_str(),out.c_str(),MOVEFILE_REPLACE_EXISTING);
}
void loop(){
 auto now=GetTickCount64();auto me=player();if(!me)return;watchFrames(now);bury(now);const bool here=scene::cell(me)==cell;
 if(!here){if(stage!=Stage::Away){for(auto& s:sides){remove(s.id);s={};}for(auto& f:fans){remove(f.id);f={};}fanCount=0;remove(shell);remove(rival);dull();stage=Stage::Away;call(speed,bits(1.f));log("STAGE away");}return;}
 if(stage==Stage::Away){
  if(!scene::root(me))return;
  // Join the shared pose hook late. Whoever comes first owns it, and that has to be one the others know to ask.
  if(!hooked&&!(hooked=native_pose_dispatch::subscribe(nullptr,published))){active=false;log("no room in the pose hook");return;}
  if(latch)call(watch,latch);ground=scene::field<Vec>(spot[MiddleAt],0x30);ground.z-=60;stage=Stage::Foyer;auto base=locate("FalloutNV.esm",0x018248);
  for(auto s:{std::pair<unsigned*,Form*>{&shell,spot[PilotAt]},{&rival,spot[RivalAt]}})if(auto f=formOf(call(spawn,base,s.second))){*s.first=f->id;{const int team=s.first==&rival;call(suit,f,armour[team],helmet[team]);}}
  bring(0,0);bring(1,1);log("STAGE foyer");
 }
 if(now-lastLoop>120){
  lastLoop=now;int ask=int(call(asked).value.number);if(ask)log("ASKED %d",ask);if(ask==1&&stage==Stage::Foyer)board();else if(ask==2)bring(0,sides[0].who+1);else if(ask==3)bring(1,sides[1].who+1);else if(ask==4&&stage==Stage::Rig)start();else if(ask==5)leave();else if(ask==6)autoPilot=!autoPilot;else if(ask==8)alwaysPop=!alwaysPop;else if(ask>=100&&ask<300&&stage>=Stage::Rig){stage=Stage::Rig;for(auto& s:sides)if(s.down||s.body.out)s.popUntil=0;bring(ask/100-1,ask%100);}else if(ask==7)for(auto& s:sides)s.body.health[Head]=14;
  
 }
 // The crowd comes in one by one, and gets louder with every hit.
 if(fanCount<12&&now>nextFan&&stage>=Stage::Foyer){nextFan=now+260;int i=fanCount++;auto& r=Roster[FirstPerson+(i*7+5)%People];auto base=locate(r.file,r.id);if(seats[i]&&base)if(auto f=formOf(call(spawn,base,seats[i])))fans[i]={f->id,now+2000+i*330};}
 hype=std::max(0.f,hype-.0035f);
 for(int i=0;i<12;i++)if(auto& f=fans[i];f.id&&now>f.next){f.next=now+ULONGLONG((7500-5200*std::min(1.f,hype))*(.6f+.09f*((i*5+punches)%9)));if(auto w=lookup(f.id);w&&(hype>.12f||stage==Stage::Fight))call(act,w,cheering[(i+punches)%3]);}
 if(!grip.ready&&rival)if(auto root=rootOf(rival))grip.capture(root,scene::world(root).p.z,Person);      // how a hand rests, for the pilot's own
 for(auto& s:sides)if(s.id&&!s.mended&&now-s.born>1100)if(auto root=rootOf(s.id))s.mended=skin_batches::mend(root)==skin_batches::Mend::Done;
 for(auto& s:sides)if(s.id&&!s.ready&&!s.down&&now-s.born>1100){
  auto root=rootOf(s.id);if(!root)continue;const auto& c=Roster[s.who];
  if(!s.puppet.capture(root,scene::world(root).p.z,*c.body)){if(now-s.born>9000){log("no usable skeleton: %s",c.text);bring(int(&s-sides),s.who+1);}continue;}
  // Everybody is brought to a size that makes a match of it, and measured again once they are.
  const float fit=c.tall?c.tall/s.puppet.high:1;
  if(!s.fitted&&std::abs(fit-1)>.04f){s.fitted=true;log("FIT %s %.2f",c.text,fit);call(resize,lookup(s.id),bits(fit));s.puppet.forget();s.born=now-600;continue;}
  s.ready=true;s.puppet.fit(s.body);outfit(s,&s==sides?"blue":"red");
  log("READY %s arm=%.1f hip=%.1f high=%.1f size=%.2f legs=%d joints=%d",c.text,s.puppet.arm,s.puppet.hip,s.puppet.high,s.puppet.size,s.puppet.legCount,s.puppet.count);
 }
 // Their real bodies follow what is seen, slowly, so that nobody pops out of view and a fall starts in the right place.
 for(auto& s:sides)if(s.ready&&!s.down&&now-s.synced>300){s.synced=now;if(auto w=lookup(s.id)){auto p=scene::field<Vec>(w,0x30);if(distance({p.x,p.y,0},{s.body.pos.x,s.body.pos.y,0})>14)call(place,w,bits(s.body.pos.x),bits(s.body.pos.y),bits(ground.z+2),bits(std::atan2(s.body.look.x,s.body.look.y)*57.29578f));static int k=0;if(++k%7==0)call(calm,w);}}
 auto work=std::move(events);events.clear();for(auto& e:work)answer(e);
 for(int i=0;i<2;i++)if(sides[i].popUntil&&!sides[i].down&&now>sides[i].popUntil)fall(i);
 if(slowUntil&&now>slowUntil){slowUntil=0;call(speed,bits(1.f));}
 if(stage==Stage::Rig)align(now);if(stage>=Stage::Rig)shine(now);
 if(!alignAt)pads(now);
 if(stage==Stage::Over&&now>overAt){int a=sides[0].who,b=sides[1].who;bool lost=sides[0].down;stage=Stage::Rig;padUntil=now+1500;pilot.set=false;bring(0,lost?a+1:a);bring(1,b+1);log("STAGE rig");}
 state(now);
}
void __cdecl message(Message* m){
 if(m->type==DeferredInit){
  owner=GetCurrentThreadId();active=build_adapter::inventory120&&load();
  log("init %d",active);
 }
 if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)){dull();inGame=false;stage=Stage::Away;for(auto& s:sides)s={};grip.forget();for(auto& f:fans)f={};fanCount=0;shell=rival=0;events.clear();gone.clear();last=0;}
 if(m->type==PostLoadGame||m->type==NewGame)inGame=m->type==NewGame||m->data!=nullptr;
 if(active&&inGame&&m->type==MainLoop)loop();
}
}
extern "C" bool __cdecl NVSEPlugin_Query(const NVSE* n,PluginInfo* i){*i={1,"FC Dead Ringers",1};return !n->isEditor&&n->runtime==0x040020D0&&n->version>=6;}
static bool setUp(const NVSE* n){
 using namespace ringers;scripts=static_cast<Scripts*>(n->queryInterface(6));auto msgs=static_cast<Messaging*>(n->queryInterface(2));if(!scripts||!msgs)return false;
 std::string dir=n->runtimeDirectory();file=_fsopen((dir+"Data\\NVSE\\Plugins\\FCDeadRingers.log").c_str(),"w",_SH_DENYWR);char t[MAX_PATH]{};auto k=GetEnvironmentVariableA("SEATED_TEST_DIR",t,MAX_PATH);if(k&&k<MAX_PATH)testDir=t;
 // Only the exact TTWVR builds the pose hook was verified on.
 auto host=GetModuleHandleW(L"TTWVR.dll");if(!host||!build_adapter::enableInventory120(host)){log("unknown TTWVR build");return false;}
 return msgs->listen(n->getPluginHandle(),"NVSE",message);
}
extern "C" bool __cdecl NVSEPlugin_Load(const NVSE* n){setUp(n);return true;} // never refuse: see build_adapter.hpp
