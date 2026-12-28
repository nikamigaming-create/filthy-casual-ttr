// Compiled only in the 1.3 opt-in build. Runs inside the field layer so there
// is one owner of grip suppression and one completed native pose callback.
namespace bowplay {
using namespace archery;
using scene::find;
using scene::local;
using scene::world;
using adapter::show;
constexpr int practice=4;
struct Events {
 void* registerEvent;void* dispatch;void* dispatchAlt;
 bool(__cdecl* subscribe)(const char*,void(__cdecl*)(Form*,void*));
 void* unsubscribe;
};
Events* api=nullptr;
bool installed=false,live=false,registered=false,mirrored=false,kit=false,developer=false,aimArc=true;
std::string diagnostic,configPath;
DWORD owner=0;
std::atomic<int> held{-1};
std::atomic<bool> inHands{false};
std::atomic<unsigned> taps[2]{};
std::mutex trackingLock;
struct Tracking {fc_archery::Axes axes{};ULONGLONG at=0;};
Tracking received[2]{};
std::atomic<unsigned> lost{0};
unsigned previousLost=0;
unsigned track(int hand,const fc_archery::Axes* pose){
 if(hand<0||hand>1||!installed)return 0;
 std::lock_guard<std::mutex> lock(trackingLock);
 auto& t=received[hand];
 if(pose){t={*pose,GetTickCount64()};}
 else{if(t.at)++lost;t={};}
 return taps[hand].exchange(0);
}
void tap(int hand,unsigned value,unsigned ms){if(hand>=0&&hand<=1)taps[hand]=(ms<<8)|value;}
Form *weapons[5]{},*ammo[2][4]{},*launchers[5][4]{},*missiles[5][4]{};
Form *traders[std::size(sellers)]{},*seal=nullptr;
unsigned boards[4]{},panel=0;
Script *putAway=nullptr,*stockOne=nullptr,*due=nullptr,*stamp=nullptr,*giveKit=nullptr,*consume=nullptr,*restore=nullptr;
Script *getBest=nullptr,*saveBest=nullptr,*award=nullptr,*location=nullptr,*grantAll=nullptr;
Form* form(Script* s){
 Element e{};Form* f=call(s,e)&&e.type==2?e.value.form:nullptr;
 release(e);return f;
}
Form* locate(const char* file,const char* id){
 char q[160];sprintf_s(q,"GetFormFromMod \"%s\" \"%s\"",file,id);
 return form(scripts->expression(q));
}
Form* own(unsigned code){
 char id[9];sprintf_s(id,"%06X",code);return locate("FCArchery.esp",id);
}
void advise(const std::string& s){
 if(notice){Element e;call(notice,e,s.c_str());release(e);}
 log("ARCHERY %s",s.c_str());
}
int shelves=0,stores=0,restocked=0;
size_t shop=0;
ULONGLONG nextSeller=0;
void resupply(ULONGLONG now){
 if(now<nextSeller)return;
 // At most one chest per game tick. Refill only the deficit, never delete
 // trade-ins, and store the cooldown on this save's individual vendor.
 while(shop<std::size(sellers)){
  auto i=shop++;
  auto vendor=traders[i];if(!vendor)continue;
  if(!number(due,vendor,seal))return;
  auto& r=sellers[i];
  bool okay=true;
  auto up=[&](Form* what,int n){
   if(n&&number(stockOne,vendor,what,bits(float(n)))!=1)okay=false;
  };
  for(int b=0;b<2;b++){
   up(ammo[b][0],b?r.bolts:r.arrows);
   up(ammo[b][1],r.fire);up(ammo[b][2],r.pulse);up(ammo[b][3],r.swift);
  }
  for(int k=0;k<5;k++)if(r.rack&(1<<k))up(weapons[k],1);
  if(okay)up(seal,1);
  if(okay&&number(stamp,vendor))++restocked;
  else log("ARCHERY stock failed %s",r.key);
  return;
 }
 if(!shelves||restocked)log("ARCHERY trade cycle %d containers, %d replenished",stores,restocked);
 shelves=stores;shop=0;restocked=0;nextSeller=now+20000;
}
void init(){
 if(!installed)return;
 configPath=gameDirectory+"Data\\NVSE\\Plugins\\FilthyField\\Archery.ini";
 mirrored=GetPrivateProfileIntA("Archery","LeftHanded",0,configPath.c_str())!=0;
 kit=GetPrivateProfileIntA("Archery","TestKit",0,configPath.c_str())!=0;
 aimArc=GetPrivateProfileIntA("Archery","AimArc",1,configPath.c_str())!=0;
 char folder[MAX_PATH]{};auto n=GetEnvironmentVariableA("SEATED_TEST_DIR",folder,MAX_PATH);
 developer=n&&n<MAX_PATH&&GetEnvironmentVariableA("BVR_XRSIM_DIR",nullptr,0);
 if(developer)diagnostic=std::string(folder)+"\\archery.json";
 seal=own(0x818);
 bool ok=seal!=nullptr;
 for(int i=0;i<5;i++){
  weapons[i]=own(0x800+i);ok=ok&&weapons[i];
  for(int j=0;j<4;++j){
   launchers[i][j]=own(0x850+i*4+j);
   missiles[i][j]=own(0x870+i*4+j);
   ok=ok&&launchers[i][j]&&missiles[i][j];
  }
 }
 for(int j=0;j<4;j++){
  for(int b=0;b<2;b++){ammo[b][j]=own(0x810+j*2+b);ok=ok&&ammo[b][j];}
  if(auto board=own(0x844+j))boards[j]=board->id;else ok=false;
 }
 if(auto counter=own(0x848))panel=counter->id;else ok=false;
 if(!ok){log("ARCHERY missing or inactive content. Input unchanged.");return;}
 auto waste=number(scripts->expression("IsModLoaded \"FCTheLongHaul.esp\""));
 for(size_t i=0;i<std::size(sellers);++i){
  auto& s=sellers[i];if(!waste&&!strcmp(s.mod,"FCTheLongHaul.esp"))continue;
  traders[i]=locate(s.mod,s.id);if(traders[i])++stores;else log("ARCHERY no merchant %s",s.key);
 }
 location=compile("archery location","player.GetInWorldspace WastelandNV",true);
 stockOne=compile("archery restock",R"FC(ref shelf
ref piece
float targetCount
int need
begin function {shelf piece targetCount}
let need := targetCount - shelf.GetItemCount piece
if need > 0
 shelf.AddItem piece need 1
endif
if eval (shelf.GetItemCount piece) >= targetCount
 SetFunctionValue 1
endif
end)FC");
 due=compile("archery due",R"FC(ref shelf
ref sealToken
float old
begin function {shelf sealToken}
let old := shelf.AuxVarGetFlt "_FC.Archery.Stock.1"
if eval old <= 0 || GameDaysPassed + 1 >= old + 3 || shelf.GetItemCount sealToken == 0
 SetFunctionValue 1
endif
end)FC");
 stamp=compile("archery stamp",R"FC(ref shelf
float day
begin function {shelf}
let day := GameDaysPassed + 1
shelf.AuxVarSetFlt "_FC.Archery.Stock.1" day
SetFunctionValue 1
end)FC");
 getBest=compile("archery best","player.AuxVarGetFlt \"_FC.Archery.Best.1\"",true);
 saveBest=compile("archery save best","float value\nbegin function {value}\nplayer.AuxVarSetFlt \"_FC.Archery.Best.1\" value\nSetFunctionValue 1\nend");
 award=compile("archery Nightjar",R"FC(ref piece
begin function {piece}
if eval player.AuxVarGetFlt "_FC.Archery.Nightjar.1" > 0
 return
endif
player.AuxVarSetFlt "_FC.Archery.Nightjar.1" 1
if eval player.GetItemCount piece > 0
 SetFunctionValue 2
else
 player.AddItem piece 1 1
 SetFunctionValue 1
endif
end)FC");
 consume=compile("archery loose","ref piece\nbegin function {piece}\nif eval player.GetItemCount piece > 0\n player.RemoveItem piece 1 1\n SetFunctionValue 1\nendif\nend");
 restore=compile("archery refund","ref piece\nbegin function {piece}\nplayer.AddItem piece 1 1\nSetFunctionValue 1\nend");
 putAway=compile("archery stow","ref piece\nbegin function {piece}\nplayer.SetWeaponOut 0\nplayer.UnequipItem piece 0 1\nSetFunctionValue (player.GetItemCount piece)\nend");
 {
  std::ostringstream q;
  q<<"ref piece\nbegin function {}\n";
  auto add=[&](int id,int amount){
   char lineBuf[168];sprintf_s(lineBuf,"let piece := GetFormFromMod \"FCArchery.esp\" \"%06X\"\nif eval piece\n player.AddItem piece %d 1\nendif\n",id,amount);q<<lineBuf;
  };
  for(int i=0;i<5;i++)add(0x800+i,1);
  for(int j=0;j<8;j++)add(0x810+j,j<2?24:8);
  q<<"SetFunctionValue 1\nend";
  grantAll=compile("archery sandbox supply",q.str().c_str());
 }
 if(kit){
  std::ostringstream q;
  q<<"ref piece\nbegin function {}\nif eval player.AuxVarGetFlt \"_FC.Archery.Test.1\" > 0\n return\nendif\n";
  auto add=[&](int id,int amount){
   char lineBuf[168];sprintf_s(lineBuf,"let piece := GetFormFromMod \"FCArchery.esp\" \"%06X\"\nplayer.AddItem piece %d 1\n",id,amount);q<<lineBuf;
  };
  for(int i=0;i<5;i++)add(0x800+i,1);
  for(int j=0;j<8;j++)add(0x810+j,j<2?24:5);
  q<<"player.AuxVarSetFlt \"_FC.Archery.Test.1\" 1\nSetFunctionValue 1\nend";
  giveKit=compile("archery test supply",q.str().c_str());
 }
 live=location&&putAway&&getBest&&saveBest&&award&&stockOne&&due&&stamp&&consume&&restore&&(!kit||giveKit);
 log("ARCHERY init %d training=%d mirror=%d merchants=%d developer=%d",live,kit,mirrored,stores,developer);
}
bool setAimArc(bool on){
 aimArc=on;
 if(!configPath.empty())WritePrivateProfileStringA("Archery","AimArc",on?"1":"0",configPath.c_str());
 return aimArc;
}
bool grantSupply(){
 if(!live||!grantAll)return false;
 return number(grantAll)>0;
}

#include "flight.inl"
#include "visual.inl"
Rig rig{};
Sample sample{};
scene::WorldPin rigPin{};
Transform anchored{},raw[2]{};
Vec palmHist[2][3]{};
unsigned palmSamples[2]{};
int item=-1,hand=-1,choice=0,remaining=0,native=-1;
unsigned passes=0,solved=0;
bool usableNow=false,part=false,tracked=false,drawn=false,wasX=false,wasY=false,wasB=false,canceled=false;
ULONGLONG last=0,lastReport=0,pressedAt=0,stowAt=0,lastPose=0,checkTime=0,lastSolved=0;
// A long frame or one implausible hand sample is not a dropped string. Hold
// the rig still for up to this long; a controller that reports loss still resets.
constexpr ULONGLONG hitch=1000,settle=250;
// One slow frame can use up all of settle, so also allow this many bad readings in a row.
constexpr unsigned patience=4;unsigned missed=0;
unsigned resets=0;const char* resetBy="";
Launch pending{};
Event cues[8]{};
unsigned cueCount=0;
bool first=true;
int count(int a){return a==practice?int(onLine)*6:item<0?0:int(number(getCount,ammo[gear[item].bolt()][a]));}
void choose(){
 for(int i=1;i<=5;i++){
  int j=(choice+i)%5;
  if(count(j)>0){choice=j;break;}
 }
 remaining=count(choice);
 sound(11);
 advise(choice==practice?"Practice shafts":std::string(loads[choice].name)+(gear[item].bolt()?" bolts: ":" arrows: ")+std::to_string(remaining));
}
void forget(){
 rigPin.restore();
 int old=held.exchange(-1);inHands=false;usableNow=false;
 if(old>=0&&item>=0&&weapons[item]&&selectedWeaponID==weapons[item]->id){selectedWeaponID=0;weaponHand=-1;}
 item=-1;hand=-1;native=-1;pressedAt=0;wasX=false;wasY=false;wasB=false;lastPose=lastSolved=0;
 palmSamples[0]=palmSamples[1]=0;
 rig.reset();cueCount=0;pending={};part=false;tracked=false;
}
void clear(){
 forget();first=true;player=nullptr;owner=0;available=0;series={};seconds=0;last=0;test={};dirty=true;
 around=onLine=false;checkTime=stowAt=0;resultLane=-1;choice=remaining=0;
 for(auto& pulse:taps)pulse.store(0);
 queuedAt=0;awaiting={};currentShot={};nextSeller=0;shop=0;shelves=0;restocked=0;
 for(auto& f:flags)f=0;
}
void* body(void* playerRoot){
 if(rigPin.node)return rigPin.node;
 void* found=nullptr;
 build_adapter::PouchDiagnostics facts{};
 if(build_adapter::readPouchDiagnostics(facts)&&facts.weaponRoot){
  found=find(facts.weaponRoot,"FCA_Archery");
 }
 if(!found)found=find(playerRoot,"FCA_Archery");
 if(found&&rigPin.attach(found))return rigPin.node;
 return found;
}
void publish(bool completed){
 if(!live||item<0||!player||owner!=GetCurrentThreadId())return;
 ++passes;
 auto root=scene::root(player);
 auto model=root&&completed?body(root):nullptr;
 part=model!=nullptr;
 auto now=GetTickCount64();
 bool interrupted=!completed||!part||!usableNow||!inHands.load()||now-last>hitch;
 if(interrupted){
  if(rig.state!=Wait){++resets;resetBy=!completed?"pass":!part?"model":!usableNow?"use":now-last>hitch?"stall":"stowed";}
  rig.reset();sample.tracked=false;tracked=false;pending={};cueCount=0;
  if(model)show(find(model,"FCA_Quiver"),false);
  return;
 }
 Tracking poses[2];unsigned loss;
 {std::lock_guard<std::mutex> guard(trackingLock);poses[0]=received[0];poses[1]=received[1];loss=lost.load();}
 const bool dropped=loss!=previousLost;const char* why=dropped?"lost":"stall";
 tracked=!dropped&&(!lastPose||now-lastPose<hitch);
 previousLost=loss;lastPose=now;
 for(int h=0;h<2;++h){
  if(!poses[h].at||now-poses[h].at>350||!adapter::aim(poses[h].axes,raw[h])){tracked=false;why="pose";continue;}
  auto p=scene::palm(root,h);
  if(!valid(p)||distance(raw[h].p,p)>24){tracked=false;why="palm";continue;}
  // Anchor to the tracked OpenXR pose with a 3-frame median local palm offset
  // so 1-frame skeleton IK flips never jerk the weapon, while real pose changes
  // converge within 1 frame without ever getting stuck.
  Vec rawDelta=scene::inverseRotate(raw[h],p-raw[h].p);
  auto& hist=palmHist[h];
  hist[palmSamples[h]%3]=rawDelta;
  ++palmSamples[h];
  Vec filtered=rawDelta;
  if(palmSamples[h]>=3){
   auto med=[](float a,float b,float c){return std::max(std::min(a,b),std::min(std::max(a,b),c));};
   filtered={med(hist[0].x,hist[1].x,hist[2].x),med(hist[0].y,hist[1].y,hist[2].y),med(hist[0].z,hist[1].z,hist[2].z)};
  }
  sample.wrist[h]=raw[h];
  sample.wrist[h].p=raw[h].p+rotate(raw[h],filtered);
 }
 auto head=find(root,"Bip01 Head");
 if(!tracked||!head){
  // Nothing moves and nothing can fire while the hand settles.
  if(!dropped&&lastSolved&&now-lastSolved<hitch&&(++missed<=patience||now-lastSolved<settle))return;
  if(rig.state!=Wait){++resets;resetBy=head?why:"head";}
  rig.reset();sample.tracked=false;pending={};cueCount=0;show(find(model,"FCA_Quiver"),false);
  for(int k=0;k<5;++k){char key[22];sprintf_s(key,"FCA_Shaft%d",k);show(find(model,key),false);}
  for(int k=0;k<16;++k){char key[16];sprintf_s(key,"FCA_Arc%d",k);show(find(model,key),false);}
  return;
 }
 ++solved;lastSolved=now;missed=0;
 auto eye=world(head).p;
 auto shoulderA=find(root,"Bip01 L UpperArm"),shoulderB=find(root,"Bip01 R UpperArm");
 Vec along=shoulderA&&shoulderB?world(shoulderB).p-world(shoulderA).p:rotate(world(root),X);
 auto right=unit({along.x,along.y,0},X),forward=cross(Z,right);
 Vec side=right*(hand?-1.f:1.f);
 auto rear=sample.wrist[1-hand];
 sample.pinch=socket(rear,1.5f,1.65f);
 sample.hip=eye+side*20+forward*9-Z*37;
 sample.shoulder=eye+side*18-forward*6-Z*8;
 anchored=look(sample.hip-Z*7.f,forward,unit(Z+side*.22f));
 sample.tracked=true;sample.ammo=remaining>0;sample.ms=unsigned(now);
 if(pending.item<0){
  Launch launch;
  Event e=rig.step(item,hand,choice,sample,launch);
  if(e!=Quiet&&cueCount<std::size(cues))cues[cueCount++]=e;
  if(e==Release)pending=launch;
 }else{
  rig.frame=sample.wrist[hand];
 }
 if(rig.index>=0)pose(model,rig,choice,anchored,remaining>0,aimArc);
}
void notify(ULONGLONG now){
 unsigned n=cueCount;cueCount=0;
 for(unsigned i=0;i<n;++i){
  switch(cues[i]){
   case Pickup: sound(0);tap(1-hand,73,17);break;
   case Nock: ++draws;sound(1);tap(1-hand,104,20);break;
   case Pull: sound(9);tap(1-hand,60,20);break;
   case Click: ++latches;sound(2);tap(1-hand,124,32);tap(hand,94,24);break;
   case Seat: ++loadsDone;sound(3);tap(1-hand,85,16);break;
   case Cancel: sound(10);break;
   case Release:
    if(tracked&&drawn&&pending.item==item&&now-lastPose<350&&lost.load()==previousLost)shoot(pending,now);
    break;
   case Dry: sound(10);advise(remaining?"Pull the string back, then set a bolt.":"Quiver empty. Tap X to change ammo.");break;
   case Tension: tap(1-hand,65,12);break;
   case Support: tap(1-hand,62,16);break;
   default:break;
  }
 }
 pending={};
}
void report(ULONGLONG now){
 if(!developer||now-lastReport<70)return;
 lastReport=now;
 std::ostringstream o;
 o<<std::fixed<<std::setprecision(4)<<"{\"live\":"<<live<<",\"kit\":"<<kit<<",\"registered\":"<<registered<<",\"stores\":"<<stores<<",\"stocked\":"<<shelves
  <<",\"item\":"<<item<<",\"hand\":"<<hand<<",\"native\":"<<native<<",\"drawn\":"<<drawn<<",\"usable\":"<<usableNow<<",\"pose\":"<<passes<<",\"solved\":"<<solved
  <<",\"resets\":"<<resets<<",\"resetBy\":\""<<resetBy<<"\",\"tracked\":"<<tracked<<",\"visible\":"<<part<<",\"state\":\""<<names[rig.state]<<"\",\"charge\":"<<rig.charge<<",\"cord\":"<<rig.string
  <<",\"round\":"<<series.count<<",\"score\":"<<series.total<<",\"last\":"<<series.last<<",\"best\":"<<series.best<<",\"lane\":"<<resultLane
  <<",\"mask\":"<<series.mask<<",\"targets\":"<<available<<",\"panel\":"<<(boardRoot(panel)!=nullptr)<<",\"near\":"<<around<<",\"line\":"<<onLine<<",\"time\":"<<seconds
  <<",\"ammo\":"<<choice<<",\"count\":"<<remaining<<",\"grip\":"<<sample.grip<<",\"trigger\":"<<sample.trigger<<",\"braced\":"<<rig.brace
  <<",\"draws\":"<<draws<<",\"latches\":"<<latches<<",\"loads\":"<<loadsDone<<",\"released\":"<<released<<",\"practiceFlying\":"<<test.flying
  <<",\"dispatched\":"<<dispatched<<",\"created\":"<<created<<",\"impacts\":"<<impacts<<",\"refunded\":"<<refunded<<",\"power\":"<<latest.power
  <<",\"speed\":"<<latest.speed<<",\"damage\":"<<latest.damage<<",\"nativeDamage\":"<<impactDamage;
 auto v=[&](const char* name,Vec p){if(!valid(p))p={};o<<",\""<<name<<"\":["<<p.x<<','<<p.y<<','<<p.z<<"]";};
 v("player",adapter::position(player));v("hip",sample.hip);v("shoulder",sample.shoulder);v("pinch",sample.pinch);
 v("p0",sample.wrist[0].p);v("p1",sample.wrist[1].p);v("raw0",raw[0].p);v("raw1",raw[1].p);
 v("aim0",rotate(raw[0],Y));v("aim1",rotate(raw[1],Y));
 v("forward",rotate(rig.frame,Y));v("up",rotate(rig.frame,Z));v("shaft",rig.shaft.p);
 if(item>=0){
  auto& w=gear[item];v("rest",socket(rig.frame,w.rest(),w.shelf));v("full",socket(rig.frame,w.full,w.shelf));
  v("origin",socket(rig.frame,rig.string+w.length,w.shelf));
 }
 v("lastOrigin",latest.point);v("lastDirection",latest.dir);v("runner",face(3,seconds));
 v("flight",test.p);v("impact",impactPoint);v("nativePoint",nativePoint);o<<"}\n";
 auto next=diagnostic+".tmp";std::ofstream f(next,std::ios::binary);f<<o.str();f.close();
 if(f)MoveFileExA(next.c_str(),diagnostic.c_str(),MOVEFILE_REPLACE_EXISTING);
}
void tick(const Input& in,Form* pc,bool usable,bool menu,ULONGLONG now){
 if(!live||!pc)return;
 owner=GetCurrentThreadId();player=pc;
 float dt=last&&now>last?std::min(.18f,float(now-last)*.001f):0;last=now;
 if(first){
  if(menu||!scene::root(pc)){report(now);return;}
  first=false;prepareSounds();subscribe();
  series.best=std::clamp(int(number(getBest)),0,60);
  if(giveKit&&number(giveKit))advise("Archery test kit added. Open Weapons.");
 }
 if(!menu){
  static void* lastCell=nullptr;
  if(scene::cell(pc)!=lastCell){lastCell=scene::cell(pc);nextSeller=0;shop=0;}
  pollNative(now);resupply(now);
 }
 auto p=adapter::position(pc);
 if(now>=checkTime){
  bool old=around;
  around=nearRange(p)&&number(location)>0;
  if(old!=around){dirty=true;available=0;}
  checkTime=now+(nearRange(p)?275:1200);
 }
 const bool at=around&&atLine(p);
 if(onLine!=at&&item>=0){
  // Never turn a loaded practice shaft into a live round when crossing
  // the line. Require a fresh grab and trigger edge on either side.
  choice=at?practice:0;
  if(!at&&!count(choice))for(int j=1;j<4;++j)if(count(j)){choice=j;break;}
  rig.reset();cueCount=0;pending={};remaining=count(choice);
  pressedAt=0;wasX=in.h[0].primary;
  advise(at?"Coyote Run: practice shafts":"Live ammo");
 }
 onLine=at;
 if(!menu){
  if(around||test.flying){
   seconds+=dt;
   fly(dt);if(around)paintRange();
  }
 }
 auto equipped=form(getEquipped);
 int selection=-1;
 if(equipped)for(int j=0;j<5;j++)if(weapons[j]==equipped)selection=j;
 drawn=selection>=0&&number(weaponOut)!=0;
 if(selection!=item||!drawn||now<stowAt)forget();
 if(!drawn||now<stowAt){report(now);return;}
 bool allowed=usable&&!selectorOpen&&!heightMenu&&!controlsEditor&&!weaponTransition&&!mountedVehicle()&&!bookActive&&
   !usingWristSettings()&&!featureMenu&&number(playerDead)==0;
 if(item==-1&&allowed){
  item=selection;hand=gear[item].bolt()!=mirrored;
  native=build_adapter::drawnWeaponHand();
  if(native<0||native>1)native=hand;
  held=native;
  weaponHand=native;selectedWeaponID=weapons[item]->id;
  redrawAfter=now+900;
  auto note=build_adapter::requestHandDraw(native);
  choice=onLine?practice:0;
  if(!count(choice))for(int j=1;j<4;++j)if(count(j)){choice=j;break;}
  log("ARCHERY equip %s hand=%d native=%d %s",gear[item].name,hand,native,note);
  wasX=in.h[0].primary;wasY=in.h[0].secondary;wasB=in.h[1].secondary;
  if(!tutorialPublished)tutorialPublished=native_pose_dispatch::subscribe(kill_camera_head::restore,publishTutorial);
 }
 if(item<0){report(now);return;}
 usableNow=allowed;inHands=allowed;
 if(!allowed){
  rig.reset();pending={};cueCount=0;pressedAt=0;wasX=in.h[0].primary;wasY=in.h[0].secondary;wasB=in.h[1].secondary;
  report(now);return;
 }
 if(in.h[1].secondary&&!wasB){
  auto copies=number(putAway,weapons[item]);
  log("ARCHERY stow copies %.0f",copies);
  forget();stowAt=now+500;report(now);return;
 }
 wasB=in.h[1].secondary;
 if(in.h[0].secondary&&!wasY){
  aimArc=!aimArc;
  WritePrivateProfileStringA("Archery","AimArc",aimArc?"1":"0",configPath.c_str());
  sound(11);
  advise(aimArc?"Aim arc ON":"Aim arc OFF");
 }
 wasY=in.h[0].secondary;
 if(in.h[0].primary&&!wasX){pressedAt=now;canceled=false;}
 if(in.h[0].primary&&pressedAt&&!canceled&&now-pressedAt>=1100&&onLine&&!test.flying){
  canceled=true;series.clear();dirty=true;choice=practice;rig.reset();cueCount=0;pending={};resultLane=-1;
  for(auto& f:flags)f=0;
  sound(11);advise("New practice round");
 }
 if(!in.h[0].primary&&wasX&&pressedAt){
  if(!canceled&&!rig.visible()&&rig.state!=Spanning&&!test.flying)choose();
  else if(!canceled)advise("Clear the string before changing ammo.");
  pressedAt=0;
 }
 wasX=in.h[0].primary;
 if(cueCount)notify(now);
 remaining=count(choice);
 sample.grip=in.h[1-hand].grip;sample.trigger=in.h[hand].trigger;
 if(!tutorialPublished)publish(true);
 report(now);
}
} // namespace bowplay
