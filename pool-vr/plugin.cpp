#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "unseen_stroke.hpp"
#include "../feature_client.hpp"
#include <windows.h>
#include <cstddef>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <atomic>
#include <mutex>
#include <map>
#include <string>
#include <fstream>
#include <share.h>
#include <future>
#include <chrono>
#include "../nvse_api.hpp"
#include "../build_adapter.hpp"
#include "../scene_adapter.hpp"
#include "../scene_segment.hpp"
#include "../easy-pete/adapter.hpp"
#include "cue.hpp"
#include "shot_input.hpp"
#include "prize_mode.hpp"
#include "shot_settings.hpp"
#include "cue_feedback.hpp"
#include "../reload_adapter.hpp"
#include "../native_pose_dispatch.hpp"
#include "adapter.hpp"
#include "equipment_adapter.hpp"
#include "visible_pose_adapter.hpp"
#include "stroke_contract.hpp"
#include "player_pose.hpp"
#include "recording_events.hpp"
#include "chalkboard_runtime.hpp"
#include "planner.hpp"
#include "rotation.hpp"
#include "guests/footing.hpp"
#include "guests/turn.hpp"
#include "planner_visual.hpp"
#include "../layer_discovery.hpp"
namespace {
// Public xNVSE 6 event interface, prefix through SetNativeEventHandler.
struct Events {
 bool(__cdecl* reg)(const char*,uint8_t,uint8_t*,uint32_t);
 void* dispatch;void* dispatchAlt;
 bool(__cdecl* listen)(const char*,void(__cdecl*)(Form*,void*));
};
Scripts* scripts{};Arrays* arrays{};FILE* file{};std::mutex mutex;
std::atomic<ULONGLONG> liveUntil{0};bool loaded=false,ready=false;
struct Hand {float grip=0,trigger=0;bool a=false,b=false;bool active=false,poseValid=false;ULONGLONG time=0,poseTime=0;unsigned poseEpoch=0,triggerReleases=0;};
poolcue::SqueezeShot easyStroke;
float releasePace=0;
ULONGLONG releaseAt=0;
std::atomic<unsigned> leftTriggerRelease{0};
poolcue::FrontSqueeze frontSqueeze; // sampled under mutex
unsigned lastStrokeRelease=0;
Hand hands[2];bool drain[2][6]{},wasPressed[2][6]{};std::atomic<bool> poolGameplay{false};bool priorTrigger=false;bool cueStrokeReady=false;
unsigned poseEpochs[2]{};
std::atomic<bool> plannerVisible{false};std::atomic<bool> poolBack{false};scene::Transform stanceTable{};float stanceYaw=0;scene::Vec stanceCueBall{};bool stanceHasCueBall=false;
void cancelPlanner(const char* reason="reset");
Script *vatsEnter{},*vatsExit{},*vatsSelect{},*vatsReady{};
pool_visible::Cursor visibleCursor;
poolcue::Stroke stroke;scene::Transform cuePose{};bool cueVisible=false;
Script *equippedWeapon{},*weaponDrawn{},*storeCue{},*setCueCollision{},*getKnockSpeed{},*setKnockSpeed{},*readTablePrompt{},*sunnyMarkBoard{},*awardWinStake{},*sunnyChatter{},*parkCheyenne{};
ULONGLONG lastSunnyChatterAt=0;bool cheyenneParked=false;
unsigned pendingBoardCounts[2]{0,0},pendingBoardMode=0;ULONGLONG pendingBoardDrawAt=0;
unsigned sunnySmartShotGen=0,sunnySmartShotNum=9999;bool winStakePaid=false;
#include "sunny_rules.hpp"
#include "other_shot.hpp"
#include "sunny_plan.hpp"
#include "../slow_frame.hpp"
#include "tour/ticket.hpp"
#include "tour/stance.hpp"
namespace tour {
    bool installed=false;
    unsigned firstCue=0,lastCue=0;
    Form* travelling[16]{};
    Script* award=nullptr;
    fc_tour::Ticket ticket;
    std::atomic<bool> away{false},other{false};
    void finish(void*);
    void reset(){ticket={};away=false;other=false;}
}
Form* prizeCues[3]{};
int rackSkill=1;
bool poolCueId(unsigned id){
 if(id==0x4346)return true;
 if(tour::award&&id>=tour::firstCue&&id<=tour::lastCue)return true;
 for(auto cue:prizeCues)if(cue&&cue->id==id)return true;
 return false;
}
Form* heldCueCollisionDisabled{};float usualKnockSpeed=0;   // Set while the shield is up.
std::atomic<bool> canSpotWhite{false},spotWhiteRequested{false};
std::atomic<int> poolStatus{0},matchMode{0},linkWait{0};
std::atomic<ULONGLONG> poolStatusUntil{0};
std::atomic<bool> cueInHand{false};
Script *getPlayer{},*request{},*start{},*init{},*equipmentInit{},*clearRequest{},*closeMenus{};
bool roomInitialized=false;ULONGLONG roomInitAt=0;
Form* idleBank[351]{};
Script *menuMode{},*holster{},*dialogueTarget{};int pendingRequest=0;ULONGLONG pendingAt=0,pendingClearAt=0;
poolcue::EmptySlot emptySlot;
Form* player{};unsigned frame=0;std::string testDir;
void log(const char* f,...){if(!file)return;va_list a;va_start(a,f);vfprintf(file,f,a);va_end(a);fputc('\n',file);fflush(file);}
bool enablePoolInput(){
 wchar_t path[MAX_PATH]{};if(!GetModuleFileNameW(GetModuleHandleW(L"FilthyCasualPool.dll"),path,MAX_PATH))return false;
 auto slash=wcsrchr(path,L'\\');if(!slash)return false;*slash=0;
 std::wstring dir=std::wstring(path)+L"\\FilthyCasualPool";
 if(GetFileAttributesW((dir+L"\\FilthyCasualPoolInput.json").c_str())==INVALID_FILE_ATTRIBUTES)return false;
 return layer_discovery::append(L"XR_API_LAYER_PATH",dir)&&layer_discovery::append(L"XR_ENABLE_API_LAYERS",L"XR_APILAYER_NIKAMI_pool");
}
void release(Element& e){if(e.type==3&&e.value.string)build_adapter::freeGameString(e.value.string);}
template<class... A> Element call(Script* fn,A... a){Element out;if(fn)scripts->call(fn,nullptr,nullptr,&out,sizeof...(a),a...);return out;}
// Unconditional CloseAllMenus in gameplay can release the wheel-held cue.
void closePoolMenuIfOpen(){
 auto menu=call(menuMode);
 if(menu.type==1&&menu.value.number)call(closeMenus);
}
void restoreCueCollision(){if(heldCueCollisionDisabled&&setCueCollision){call(setCueCollision,heldCueCollisionDisabled,1);heldCueCollisionDisabled=nullptr;}}
unsigned floatAsBits(float value){unsigned bits;memcpy(&bits,&value,4);return bits;}
// A ball or the long cue can knock the player hard enough to kill. The game counts a knock from
// a set speed upwards, so a match moves that speed out of reach and puts it back afterwards.
void setPhysicsShield(bool on){
 constexpr float OutOfReach=100000.f;
 const bool match=GetTickCount64()<liveUntil.load();
 if(match&&!tour::away&&!cheyenneParked&&parkCheyenne)call(parkCheyenne);
 cheyenneParked=match;
 if(on==(usualKnockSpeed>0))return;
 if(!on){call(setKnockSpeed,floatAsBits(usualKnockSpeed));usualKnockSpeed=0;return;}
 const auto speed=call(getKnockSpeed);
 if(speed.type!=1||speed.value.number<=0)return;
 usualKnockSpeed=float(speed.value.number);
 call(setKnockSpeed,floatAsBits(OutOfReach));
}
Script* compile(const char* text,bool expression=false){auto s=expression?scripts->expression(text):scripts->compile(text);if(!s)log("FAILED compile: %s",text);return s;}
// "Play Pool" hangs over the cloth in every shot. TTWVR draws it from the table's own text,
// so a match borrows that text and hands it back. The button still opens the table's menu.
struct TablePrompt {Form* table{};std::string words;} hiddenPrompt;
// SetActivatorPrompt takes no string variable, so each text is a script of its own.
void writeTablePrompt(Form* table,const std::string& words){
 static std::map<std::string,Script*> writers;
 auto& writer=writers[words];
 if(!writer)writer=compile(("ref tbl\nref base\nbegin function {tbl}\nlet base := tbl.GetBaseObject\nSetActivatorPrompt \""+words+"\" base\nend").c_str());
 call(writer,table);
}
void showTablePrompt(){
 if(!hiddenPrompt.table)return;
 writeTablePrompt(hiddenPrompt.table,hiddenPrompt.words);
 hiddenPrompt={};
}
void hideTablePrompt(Form* table){
 if(!table||table==hiddenPrompt.table)return;
 showTablePrompt();
 auto words=call(readTablePrompt,table);
 if(words.type==3&&words.value.string){hiddenPrompt={table,words.value.string};writeTablePrompt(table," ");}
 release(words);
}
Element key(const char* s){Element e;e.type=3;e.value.string=const_cast<char*>(s);return e;}
Element idx(int i){Element e;e.type=1;e.value.number=i;return e;}
Element get(void* a,Element k){Element e;if(a)arrays->get(a,k,e);return e;}
double num(void* a,const char* k){auto e=get(a,key(k));double n=e.type==1?e.value.number:0;release(e);return n;}
double at(void* a,int i){auto e=get(a,idx(i));double n=e.type==1?e.value.number:0;release(e);return n;}
void* arr(void* a,const char* k){auto e=get(a,key(k));return e.type==4?e.value.array:nullptr;}
Form* form(void* a,const char* k){auto e=get(a,key(k));return e.type==2?e.value.form:nullptr;}
void set(void* a,const char* k,double n){Element v;v.type=1;v.value.number=n;reinterpret_cast<void(__cdecl*)(void*,const Element&,const Element&)>(arrays->set)(a,key(k),v);}
#include "match_step.inl"
struct SunnysTurn {poolplan::Table table{};bool readable=true;int rules=0,lowest=0,group=0;};
SunnysTurn sunnysTurn(void* match,void* balls){
 SunnysTurn turn;
 turn.table.sizeForWorld(num(match,"fcTableScale"));
 for(int i=0;i<16;i++){
  const auto ball=get(balls,idx(i));
  if(ball.type!=4||!ball.value.array){turn.readable=false;continue;}
  turn.table[i]={{at(ball.value.array,0),at(ball.value.array,1)},{},at(ball.value.array,4)!=0};
 }
 turn.rules=int(num(match,"rules"));
 turn.lowest=int(num(match,"lowest"));
 const int yours=int(num(match,"playerGroup"));
 turn.group=int(num(match,"opponentGroup"));
 if(!turn.group&&yours)turn.group=yours==1?2:1;
 return turn;
}
// Everything Sunny could play from this table, best first.
std::vector<pool_other::Shot> otherShots(void* match,void* balls){
 const auto turn=sunnysTurn(match,balls);
 pool_other::Table table{};
 for(int i=0;i<16;i++)table[i]={float(turn.table[i].p.x),float(turn.table[i].p.y),turn.table[i].live};
 const auto counting=sunny_plan::ballsThatCount(turn.table,turn.rules,turn.lowest,turn.group);
 return pool_other::list(table,[&](int ball){return std::find(counting.begin(),counting.end(),ball)!=counting.end();});
}
struct SunnyThought {unsigned game=0,shot=0;poolplan::Table table;std::future<sunny_plan::Choice> choice;} sunnyThought;
// False while she is still thinking. The game goes on meanwhile.
bool sunnyDecides(void* match,void* balls,unsigned game,unsigned shot){
 if(!sunnyThought.choice.valid()){
  const auto turn=sunnysTurn(match,balls);
  if(!turn.readable||!turn.table[0].live){sunnySmartShotGen=game;sunnySmartShotNum=shot;return true;}
  sunnyThought.game=game;sunnyThought.shot=shot;sunnyThought.table=turn.table;
  sunnyThought.choice=std::async(std::launch::async,[turn,skill=rackSkill]{
   return sunny_plan::choose(turn.table,sunny_plan::ballsThatCount(turn.table,turn.rules,turn.lowest,turn.group),skill);
  });
  return false;
 }
 if(sunnyThought.choice.wait_for(std::chrono::seconds(0))!=std::future_status::ready)return false;
 const auto choice=sunnyThought.choice.get();
 if(sunnyThought.game!=game||sunnyThought.shot!=shot)return false;      // About another table. Think again.
 sunnySmartShotGen=game;sunnySmartShotNum=shot;
 if(!choice.ball)return true;
 const auto& route=choice.route;
 const float distance=float(poolplan::length(sunnyThought.table[choice.ball].p-sunnyThought.table[0].p));
 const float slip=sunny_rules::jitter(shot,game)*sunny_rules::aimLimit(rackSkill,distance);
 const float c=std::cos(slip),s=std::sin(slip);
 set(match,"nx",route.direction.x*c-route.direction.y*s);
 set(match,"ny",route.direction.x*s+route.direction.y*c);
 set(match,"aiSpeed",route.speed);set(match,"aiTargetBall",choice.ball);
 log("Sunny (%s) goes for ball %d: speed=%.0f cushions=%d",pool_options::skills[rackSkill],choice.ball,route.speed,route.prediction.banks);
 return true;
}
void setForm(void* a,const char* k,Form* f){Element v;v.type=2;v.value.form=f;reinterpret_cast<void(__cdecl*)(void*,const Element&,const Element&)>(arrays->set)(a,key(k),v);}
void* state(void* p){if(!p)return nullptr;auto a=arrays->lookup(reinterpret_cast<u32>(*static_cast<void**>(p)));return a&&form(a,"table")?a:nullptr;}
poolcue::V v(scene::Vec a){return {a.x,a.y,a.z};}
scene::Vec s(poolcue::V a){return {a.x,a.y,a.z};}
// Only our cue node is reparented. Retain/restore its original scene parent;
// no actor data, save data or native hand animation is replaced.
struct CueAttachment {
 void *node=nullptr,*home=nullptr,*hand=nullptr;scene::Transform original{};
 void restore(){if(!node)return;scene::moveParent(node,home);scene::local(node)=original;scene::update(node);scene::release(hand);scene::release(home);scene::release(node);node=home=hand=nullptr;}
 void bind(void* source,void* target,const scene::Transform& pose){
  if(!source||!target)return;
  if(node!=source||hand!=target){restore();if(!scene::parent(source))return;node=source;home=scene::parent(source);hand=target;original=scene::local(node);scene::retain(node);scene::retain(home);scene::retain(hand);scene::moveParent(node,hand);}
  scene::local(node)=pose;scene::update(node);
 }
} cueAttachment;
Form* equipmentCueBase{};Form* equipmentChalkBase{};Form* equipmentRackBase{};
Form* equipmentRefs[24]{};Form* cueStorageRef{};
Form *scoreboardRef{},*scoreboardEraser{},*scoreboardChalk{};
bool haveRack=false;ULONGLONG lastBoardDebug=0;
unsigned strokeCueRef=0;uintptr_t strokeCueRoot=0;bool cueEligible=false;ULONGLONG cueEligibilityAt=0;
bool npcCue=false;scene::Transform npcCueLocal{};
void clear(){canSpotWhite=false;spotWhiteRequested=false;restoreCueCollision();showTablePrompt();setPhysicsShield(false);{std::lock_guard<std::mutex> guard(mutex); easyStroke.cancel(); releasePace=0; pool_player_pose::bridgeHeld=false;pool_player_pose::waitForRelease=false;}cancelPlanner();poolplan_visual::clear();cueStrokeReady=false;stanceTable={};stanceTable.scale=0;poolBack=false;poolGameplay=false;pool_player_pose::reset();cueEligible=false;poolStatus=0;poolStatusUntil=0;cueInHand=false;pool_visible::reset();visibleCursor.reset();cueAttachment.restore();npcCue=false;liveUntil=0;strokeCueRef=0;strokeCueRoot=0;stroke.reset();cueVisible=false;priorTrigger=false;}
unsigned recordPocketed(void* a){
 unsigned count=0;auto balls=arr(a,"balls");for(int i=1;i<16;i++){auto e=get(balls,idx(i));
 if(e.type==4&&e.value.array&&at(e.value.array,4)==0)++count;}return count;
}
// Sunny's stroke, in seconds. Between two animations the clock is gone for a few frames.
constexpr float LastContactTime=5.1f,LongestStall=1.5f,LongestGap=.25f;
namespace league { int invitation(); }
bool hasHit(void* a){return num(a,"actorHitDone")||num(a,"moving")||num(a,"shotPending");}
// Her animation can no longer be followed. That never costs the player the game:
// a ball she has hit counts, and one she has not is another try or a lost turn.
void strokeLost(void* a,const char* how){
 set(a,"actorClockWait",0);set(a,"actorClockStall",0);
 if(hasHit(a)){set(a,"actorFollow",0);return;}
 if(num(a,"actorRetryRequested"))return;
 const auto action=guest_turn::onMiss(int(num(a,"mode")),league::invitation(),int(num(a,"turn")),int(num(a,"actorMisses")));
 const bool tryAgain=action==guest_turn::Outcome::Retry,canPass=action==guest_turn::Outcome::Pass;
 log("Opponent stroke %s: %s",how,tryAgain?"another stance":canPass?"passing the turn":"ending the game");
 set(a,"actorRetryRequested",1);set(a,"actorReady",0);set(a,"actorGapValid",0);
 if(!tryAgain)set(a,canPass?"actorPass":"vrEnd",1);
}
int pendingGame=0,pendingSeat=0;
namespace league {
    extern int next,arming;
    extern ULONGLONG armedAt;
    bool isGuest(int);
    void close(void*);
}
void resetMatchPage(){
 pool_options::generation=0;
 pool_options::pending=0;
 pendingRequest=0;
 pendingGame=0;pendingSeat=0;linkWait=0;
 emptySlot.reset();
}
bool updateMatchPage(void* a,bool playing){
 const unsigned rack=unsigned(num(a,"generation"));
 pool_options::currentMode=int(num(a,"mode"));
 pool_options::turn=int(num(a,"turn"));
 pool_options::shots=int(num(a,"shots"));
 const int game=std::clamp(int(num(a,"rules")),0,2);
 pool_options::currentGame=game;
 if(game==2){
  pool_options::pointsA=int(num(a,"pointsA"));
  pool_options::pointsB=int(num(a,"pointsB"));
  pool_options::ballOn=int(num(a,"ballOn"));
 }
 pool_options::generation=rack;
 const unsigned action=pool_options::takeAction(rack,playing);
 if(!action)return false;
 if(action!=pool_options::EndRack){
  league::next=league::isGuest(action)?int(action):0;
  pendingGame=league::next?1:action>>3;
  pendingSeat=0; // A rematch requires both players to opt in again.
  pendingRequest=league::next?4:action&7;
  pendingAt=GetTickCount64();pendingClearAt=0;emptySlot.reset();
 }
 if(!testDir.empty())log("Pool gameplay applying confirmed action=%u generation=%u",action,rack);
 set(a,"vrEnd",1);
 return true;
}
void freezeEquipment(void* a){
 set(a,"actorGapValid",0);set(a,"actorClockStall",0);
 auto ss=pool_equipment::snapshot();auto refs=arr(a,"ballRefs"),skips=arr(a,"equipmentSkip");
 for(int i=0;i<16;i++){auto e=get(refs,idx(i));if(e.type!=2||pool_equipment::nativeOwnsOrUnknown(ss,e.value.form)){Element v;v.type=1;v.value.number=1;if(skips)reinterpret_cast<void(__cdecl*)(void*,const Element&,const Element&)>(arrays->set)(skips,idx(i),v);}}
 if(num(a,"finished")&&!testDir.empty()){std::ofstream o(testDir+"\\pool-result.json");o<<"{\"finished\":1,\"winner\":"<<num(a,"winner")<<",\"shots\":"<<num(a,"shots")<<"}";}
}
void __cdecl suspend(Form*,void* params){
 if(auto a=state(params)){updateMatchPage(a,false);freezeEquipment(a);}
 clear();
}
void flushBoard(){
 for(unsigned who=0;who<2;who++){
  for(unsigned g=0;g<pendingBoardCounts[who];g++)pool_chalkboard::scored(pendingBoardMode,who);
  pendingBoardCounts[who]=0;
 }
 pendingBoardDrawAt=0;
 pool_chalkboard::redraw();
}
void __cdecl recordClose(Form*,void* params){
 if(auto a=state(params)){
  tour::finish(a);
  league::close(a);
  const bool finished=num(a,"finished")!=0;
  const unsigned winner=unsigned(num(a,"winner"));
  if(haveRack&&finished){
   flushBoard();
   if(!tour::away&&!tour::other)pool_chalkboard::scored(unsigned(num(a,"mode")),winner);
   pool_chalkboard::redraw();
   if(!tour::other&&num(a,"mode")==2&&sunnyMarkBoard&&scoreboardRef)call(sunnyMarkBoard,scoreboardRef);
   if(!tour::installed&&unsigned(num(a,"mode"))==2&&winner==0&&!winStakePaid&&awardWinStake){
    winStakePaid=true;
    const int sk=rackSkill;
    const int caps=sk==2?350:(sk==1?150:50);
    auto prize=prizeCues[sk];
    pool_options::sunnyWins=pool_options::sunnyWins.load()+1;
    pool_options::saveWins();
    call(awardWinStake,caps,prize);
    log("Sunny Cue Stakes awarded: skill=%s caps=%d cue=%d wins=%d",pool_options::skills[sk],caps,prize?prize->id:0,pool_options::sunnyWins.load());
   }
  }
  if(!finished)flushBoard();
  pool_chalkboard::guestActive=false;
  pool_recording::end(unsigned(num(a,"shots")),unsigned(num(a,"turn")),recordPocketed(a),finished,winner);
  freezeEquipment(a);
 }
 haveRack=false;
 tour::reset();
 clear();
 pool_options::generation=0;pool_options::pending=0;
}
void __cdecl check(Form*,void* params){
 auto a=state(params);if(!a)return;
 if(GetModuleHandleW(L"SeatedControls.dll")){
  auto layer=GetModuleHandleW(L"SeatedInput.dll");auto compatible=layer?reinterpret_cast<unsigned(__cdecl*)(uint64_t)>(GetProcAddress(layer,"SC_PoolBridgeVersion")):nullptr;
  if(!compatible||!compatible(0)){set(a,"canStart",0);log("Pool requires Filthy Casual TTR 1.4.5 or newer when the optional seated addon is installed");return;}
 }
 auto actor=form(a,"opponentRef");auto package=pooladapter::backupPackage(actor);
 auto prior=form(a,"priorPackage");
 // GetCurrentAIPackage uses script IDs: Wander=13, Sandbox=36. Sunny's
 // ordinary idle routine is the owned master's DefaultStayAtEditorLocation.
 const bool challenger=tour::installed&&num(a,"tourNumber")>3;
 const bool available=challenger ? (prior&&num(a,"tourDuty")==1) :
    ((prior&&(prior->id==0x200D5||prior->id==0x105CC7))||num(a,"priorAIType")==36||num(a,"priorAIType")==13);
 set(a,"canStart",!actor||(!package&&available));
 log("Start ownership: actor=%08X backupPackage=%08X priorAIType=%g priorPackage=%08X",actor?actor->id:0,package?package->id:0,num(a,"priorAIType"),prior?prior->id:0);
}
void __cdecl releaseSunny(Form*,void* params){
 auto a=state(params);if(!a)return;
 auto own=form(a,"actorPackage"),backup=pooladapter::backupPackage(form(a,"opponentRef"));
 set(a,"removePackage",own&&(backup==own||form(a,"stablePackage")==own));
}
scene::Vec tableToWorld(const scene::Transform& t,float yaw,float x,float y){
 float sn=std::sin(yaw),cs=std::cos(yaw),lx=-109.777778f+x/4.5f,ly=55.111111f-y/4.5f;
 return {t.p.x+(lx*cs+ly*sn)*t.scale,t.p.y+(-lx*sn+ly*cs)*t.scale,t.p.z+27.566667f*t.scale};
}
// A penetrating controller sample must never score a shot through the table.
bool tableBlocksShot(void* table,scene::Vec tip,scene::Vec axis,float shaft) {
 auto hitsTable=[&](scene::Vec from,scene::Vec to){
  scene::Vec point{},normal{};void* node=nullptr;
  if(!scene::traceSegment(from,to,point,normal,node))return false;
  for(int depth=0;node&&depth<48;++depth,node=scene::parent(node))if(node==table)return true;
  return false;
 };
 return hitsTable(tip-axis*shaft,tip)||hitsTable(tip,tip-axis*shaft);
}
bool casualUI(){
 auto mod=GetModuleHandleW(L"SeatedControls.dll");
 auto fn=mod?reinterpret_cast<unsigned(__cdecl*)()>(GetProcAddress(mod,"SC_UIState")):nullptr;
 if(fn&&(fn()&3)!=0)return true;
 auto host=GetModuleHandleW(L"FilthyCasualNativeSettings.dll");
 auto wrist=host?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(host,"FC_WristOwnsFieldInput")):nullptr;
 return wrist&&wrist();
}
pool_player_pose::Context cueContext(){
 pool_player_pose::Context c;auto now=GetTickCount64();
 const auto deadline=liveUntil.load();
 c.poolActive=loaded&&ready&&now<deadline;
 if(!loaded||!ready||casualUI())return c;
 if(!c.poolActive){
  c.delayed=deadline!=0&&poolGameplay.load()&&cueEligible&&cueStrokeReady;
  return c;
 }
 c.table=stanceTable;c.tableYaw=stanceYaw;c.shotReady=c.poolActive&&cueStrokeReady;
 auto ss=pool_equipment::snapshot();if(!ss.available)return {};
 bool miscCueRight=false, nativeGrab=false;
 for(const auto& slot:ss.slots){
  if(!slot.active)continue;
  const bool cue=poolCueId(slot.baseID)||(equipmentCueBase&&slot.baseID==equipmentCueBase->id);
  nativeGrab|=cue||slot.hand==1;
  miscCueRight|=equipmentCueBase&&slot.baseID==equipmentCueBase->id&&slot.hand==1&&slot.poseValid;
 }
 if(!nativeGrab&&cueEligible&&now-cueEligibilityAt>200){c.delayed=c.shotReady;return c;}
 const bool weaponCue=!nativeGrab&&cueEligible&&build_adapter::drawnWeaponHand()==1;
 if(!weaponCue&&!miscCueRight)return c;
 Hand h[2];{std::lock_guard<std::mutex> lock(mutex);h[0]=hands[0];h[1]=hands[1];}
 for(auto& hand:h)if(!hand.active||!hand.poseValid)return c;
 for(auto& hand:h)if(now-hand.time>=200||now-hand.poseTime>=200){c.delayed=weaponCue&&c.shotReady;return c;}
 c.actor=player;c.enabled=weaponCue;c.heldMiscCue=miscCueRight;c.diagnostics=!testDir.empty();c.leftFree=true;c.cueBallPos=stanceCueBall;c.hasCueBall=stanceHasCueBall;
 for(auto& slot:ss.slots)if(slot.active&&slot.hand==0)c.leftFree=false;
 if(ss.pulls[0].active)c.leftFree=false;
 const auto rackBalls=tour::away.load()?tour::travelling:equipmentRefs+8;
 if((cueStrokeReady||pool_player_pose::shotFinished)&&rackBalls[0]&&!pool_equipment::heldMask(ss,rackBalls[0])&&!pool_equipment::pullingMask(ss,rackBalls[0])){
  c.contactBall=rackBalls[0];
  if(cueStrokeReady)for(int i=0;i<16;i++)if(rackBalls[i]&&!pool_equipment::heldMask(ss,rackBalls[i])&&!pool_equipment::pullingMask(ss,rackBalls[i]))c.balls[i]=rackBalls[i];
 }
 return c;
}
#include "prize_runtime.hpp"
#include "equipment_runtime.hpp"
#include "planner_runtime.hpp"
#include "table_lean.hpp"
#include "truce.hpp"
#include "guests/runtime.hpp"
#include "tour/runtime.hpp"
scene::Transform calibratedCue(scene::Vec tip,scene::Vec axis,float scale){
 auto side=scene::cross({0,0,1},axis);float n=scene::distance(side,{});scene::Transform out{};out.scale=scale;if(n<.001f)return out;
 side=side*(1/n);auto up=scene::cross(axis,side);float basis[3][3]{};
 for(int i=0;i<3;i++){basis[i][0]=(&axis.x)[i];basis[i][1]=(&side.x)[i];basis[i][2]=(&up.x)[i];}
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int k=0;k<3;k++)out.r[i][j]+=basis[i][k]*poolmotion::SourceToAxis[k][j];
 out.p=tip-scene::rotate(out,poolmotion::SourceTip)*scale;return out;
}
void orientCue(scene::Vec tip,scene::Vec axis,float scale){cuePose=calibratedCue(tip,axis,scale);}
void __cdecl draw(Form*,void* params){
 auto a=state(params);if(!a)return;
 if(!cueVisible){cueAttachment.restore();return;}
 auto root=scene::root(form(a,"cueRef"));if(!root){cueAttachment.restore();return;}
 if(npcCue){
  auto hand=scene::find(scene::root(form(a,"opponentRef")),"Bip01 R Hand");
  if(hand)cueAttachment.bind(root,hand,npcCueLocal);else cueAttachment.restore();
 }else{cueAttachment.restore();scene::setWorld(root,cuePose);}
}
void __cdecl candidate(Form*,void* params){
 auto a=state(params);if(!a)return;auto balls=arr(a,"balls");auto e=get(balls,idx(0));auto ball=e.type==4?e.value.array:nullptr;
 set(a,"candidateReachable",ball&&poolcue::stanceDistance(float(at(ball,0)),float(at(ball,1)),float(num(a,"candidateNX")),float(num(a,"candidateNY")))<=poolcue::MaxStanceReach);
}
// Linearization point for the strike. Input may have changed since update
// took its hand snapshot. Do not hold mutex across an NVSE call.
bool acceptBridge(const Hand (&snapshot)[2],unsigned release){
 std::lock_guard<std::mutex> lock(mutex);
 const auto now=GetTickCount64();
 if(release!=leftTriggerRelease.load()||!pool_player_pose::bridgeHeld.load()||
    pool_player_pose::waitForRelease.load()||poolBack.load()||!poolGameplay.load()||now>=liveUntil.load())return false;
 for(int i=0;i<2;++i){
  const auto& hand=hands[i];
  if(!hand.active||!hand.poseValid||hand.poseEpoch!=snapshot[i].poseEpoch||
     now-hand.time>=200||now-hand.poseTime>=200||
     now-snapshot[i].time>=200||now-snapshot[i].poseTime>=200)return false;
 }
 return true;
}
void __cdecl update(Form*,void* params){
 auto a=state(params);if(!a||!player)return;
 if(updateMatchPage(a,true)){clear();return;}
 Hand h[2];unsigned bridgeOwned=0;float easyPace=0,previewPace=0;ULONGLONG received=0;
 {std::lock_guard<std::mutex> lock(mutex);easyPace=releasePace;received=releaseAt;releasePace=0;
  previewPace=easyStroke.preview();h[0]=hands[0];h[1]=hands[1];bridgeOwned=drain[0][0]?1u:0u;}
 auto now=GetTickCount64();if(now-received>120)easyPace=0;
 const bool finished=num(a,"finished")!=0;liveUntil=finished?0:now+200;
 if(finished){pool_recording::end(unsigned(num(a,"shots")),unsigned(num(a,"turn")),recordPocketed(a),true,unsigned(num(a,"winner")));}
 else if(now>=pool_recording::retry){
  pool_recording::frame(unsigned(num(a,"mode")),unsigned(num(a,"shots")),unsigned(num(a,"turn")),recordPocketed(a));
  pool_recording::retry=now+(pool_recording::shared?100:1000);
 }
 set(a,"vrShot",0);set(a,"vrPlace",0);set(a,"vrShowCue",0);set(a,"actorContact",0);cueVisible=false;npcCue=false;
 if(poolBack.exchange(false)&&!casualUI()){
  easyPace=0;
  if(pool_player_pose::back()){cancelPlanner("B");stroke.reset();visibleCursor.reset();}
  else{set(a,"vrEnd",1);clear();return;}
 }
 auto table=form(a,"table");
 if(table&&table_lean::table!=table){
  auto* guard=tour::installed?form(a,"tourApron"):nullptr;
  if(guard&&(!tour::firstCue||(table->id>>24)!=(tour::firstCue>>24)||
     (table->id&0xffff00)!=0x1000||guard->id!=table->id+0x100))guard=nullptr;
  table_lean::bind(table,guard);
 }
 auto root=scene::root(table);auto rig=scene::root(player);
 if(!root||!rig){stanceTable.scale=0;cueStrokeReady=false;pool_player_pose::leaveStance();cancelPlanner("missing scene");stroke.reset();return;}
 auto t=scene::world(root);float yaw=float(num(a,"yaw"))*.01745329252f;
 if(poolunits::perMetre(t.scale)>0.&&num(a,"fcTableScale")!=t.scale)set(a,"fcTableScale",t.scale);
 auto balls=arr(a,"balls");auto e=get(balls,idx(0));auto ball=e.type==4?e.value.array:nullptr;if(!ball){cancelPlanner("missing cue ball");return;}
 auto ballWorld=tableToWorld(t,yaw,float(at(ball,0)),float(at(ball,1)));
 auto equipment=pool_equipment::snapshot();
 if(league::arming&&table->id!=fc_tour::Saloon){league::arming=0;set(a,"vrEnd",1);return;}
 if(league::arming)league::startRack(a);
 if(league::rack.ended)return;
 // Older pool packages have no physical-equipment ESP or equipment arrays.
 // Their native/NPC loop must not pause on missing optional equipment state.
 if(equipmentCueBase)updateEquipment(a,equipment,t,yaw,h,bridgeOwned);
 const bool ui=casualUI();
 matchMode=int(num(a,"mode"));
 static uint16_t lastPocketMask=0;
 static unsigned lastPocketGen=0;
 static int claimedPlayerGroup=0;
 static unsigned shotOwner=0;
 if(!num(a,"finished")){
  const unsigned gen=unsigned(num(a,"generation"));
  const bool newRack=!haveRack||gen!=lastPocketGen;
  if(newRack){
   pendingBoardCounts[0]=pendingBoardCounts[1]=0;pendingBoardDrawAt=0;
   league::regular={};lastPocketGen=gen;claimedPlayerGroup=0;winStakePaid=false;
   rackSkill=std::clamp(pool_options::sunnySkill.load(),0,2);
   tour::begin(a);
   sunnySmartShotNum=~0u;
  }
  haveRack=true;
  uint16_t curMask=0;
  if(balls){for(int bi=1;bi<16;bi++){auto be=get(balls,idx(bi));if(be.type==4&&be.value.array&&at(be.value.array,4)==0)curMask|=(1u<<bi);}}
  const int rules=int(num(a,"rules"));
  // Remember the shooter before the rules engine hands the next turn over.
  if(newRack||(!num(a,"moving")&&!num(a,"shotPending")&&curMask==lastPocketMask))
   shotOwner=num(a,"turn")?1u:0u;
  const uint16_t newlyPocketed=newRack||rules>1?0:uint16_t(curMask&~lastPocketMask);
  lastPocketMask=curMask;
  if(newlyPocketed&&!tour::away&&!tour::other){
   int pGrp=int(num(a,"playerGroup")),oGrp=int(num(a,"opponentGroup"));
   if(pGrp==0&&claimedPlayerGroup!=0)pGrp=claimedPlayerGroup;
   if(pGrp!=0&&oGrp==0)oGrp=(pGrp==1)?2:1;
   else if(oGrp!=0&&pGrp==0)pGrp=(oGrp==1)?2:1;
   const unsigned shooter=unsigned(num(a,"turn"))?1u:0u;
   for(int bi=1;bi<16;bi++){
    if(!(newlyPocketed&(1u<<bi)))continue;
    if(rules==1){
     // Only 1-8 are progress tallies. The legal nine belongs to recordClose,
     // including a combination win. A respotted nine earns nothing.
     if(bi>8)continue;
     const unsigned mode=unsigned(matchMode.load());
     if(mode==2&&sunnyMarkBoard&&scoreboardRef){
      if(!pendingBoardCounts[0]&&!pendingBoardCounts[1])call(sunnyMarkBoard,scoreboardRef);
      ++pendingBoardCounts[shotOwner];pendingBoardMode=mode;pendingBoardDrawAt=now+450;
     }else{pool_chalkboard::scored(mode,shotOwner);pool_chalkboard::redraw();}
     continue;
    }
    if(bi==8)continue;
    const int ballGrp=(bi<=7)?1:2; // 1 = Solids (1-7), 2 = Stripes (9-15)
    if(pGrp==0&&oGrp==0){
     pGrp=(shooter==0u)?ballGrp:((ballGrp==1)?2:1);
     oGrp=(pGrp==1)?2:1;
     claimedPlayerGroup=pGrp;
    }
    const unsigned scorer=(pGrp==ballGrp)?0u:1u;
    log("Ball %d (%s) pocketed -> %s scores (groups: you=%s sunny=%s)",bi,ballGrp==1?"SOLID":"STRIPE",scorer?"SUNNY":"YOU",pGrp==1?"SOLIDS":"STRIPES",oGrp==1?"SOLIDS":"STRIPES");
    if(matchMode.load()==2&&sunnyMarkBoard&&scoreboardRef){
     pendingBoardCounts[scorer]+=1;pendingBoardMode=unsigned(matchMode.load());
     pendingBoardDrawAt=now+950;
     call(sunnyMarkBoard,scoreboardRef);
     if(sunnyChatter&&now-lastSunnyChatterAt>9000){lastSunnyChatterAt=now;call(sunnyChatter,1);}
    }else{
     pool_chalkboard::scored(unsigned(matchMode.load()),scorer);
     pool_chalkboard::redraw();
    }
   }
  }
 }
 if((pendingBoardCounts[0]||pendingBoardCounts[1])&&now>=pendingBoardDrawAt){
  for(unsigned who=0;who<2;who++)for(unsigned g=0;g<pendingBoardCounts[who];g++)pool_chalkboard::scored(pendingBoardMode,who);
  pool_chalkboard::redraw();
  log("Scoreboard marked by Sunny: added=[%u,%u] scores=[%u,%u]",pendingBoardCounts[0],pendingBoardCounts[1],pool_chalkboard::board[0].total[0],pool_chalkboard::board[0].total[1]);
  pendingBoardCounts[0]=0;pendingBoardCounts[1]=0;
 }
 if(num(a,"rules")==0&&num(a,"shotsLeft")>1)set(a,"shotsLeft",1); // American 8-ball: 1 shot per turn unless you pot your own ball
 pool_chalkboard::select(unsigned(matchMode.load()));
 int nextStatus=num(a,"mode")==4?(num(a,"turn")?3:4):(num(a,"turn")?2:1);
 if(nextStatus!=poolStatus.load()){
  poolStatus=nextStatus;poolStatusUntil=now+2500;
  if(!tour::other&&matchMode.load()==2&&sunnyChatter&&now-lastSunnyChatterAt>12000){lastSunnyChatterAt=now;call(sunnyChatter,nextStatus==2?1:2);}
 }
 const bool guestRack=league::rack.mode!=0;
 const bool localRival=tour::other.load()&&tour::ticket.open&&num(a,"mode")==2;
 const bool npcTurn=guestRack&&league::rack.who(num(a,"turn")!=0)>=0;
 const int linkSeat=int(num(a,"linkSeat"));
 const bool linked=linkSeat==1||linkSeat==2;
 const bool permitted=!linkSeat||(linked&&num(a,"linkRack")>0&&num(a,"linkReady")==1&&
     num(a,"linkCanAct")==1&&num(a,"turn")+1==linkSeat);
 linkWait=!linked||permitted?0:!num(a,"linkReady")?1:num(a,"turn")+1!=linkSeat?2:3;
 bool ownTurn=permitted&&!npcTurn&&!ui&&(num(a,"turn")==0||num(a,"mode")==4)&&!num(a,"finished")&&!num(a,"moving")&&!num(a,"equipmentPause");
 // A scratch can leave the physical white out of reach. Offer a legal
 // head-spot return, without displacing a held ball or starting a stroke.
 const bool spot=ownTurn&&num(a,"inhand")&&!num(a,"shotPending")&&!num(a,"vrPlace")&&balls;
 canSpotWhite=spot;
 if(spotWhiteRequested.exchange(false)&&spot){
  for(int i=0;i<25;i++){
   float x=250.f+35.f*(i%5-2),y=250.f+35.f*(i/5-2);
   if(i==0){x=250;y=250;}else if(i==12){x=180;y=180;}
   if(!validBallPlacement(balls,0,x,y))continue;
   set(a,"vrBallX",x);set(a,"vrBallY",y);set(a,"vrPlace",1);break;
  }
 }
 stanceTable=t;stanceYaw=yaw;stanceCueBall=ballWorld;stanceHasCueBall=true;cueStrokeReady=ownTurn&&!num(a,"inhand");
 for(int i=0;i<2;i++)if(poseEpochs[i]!=h[i].poseEpoch){cancelPlanner("tracking epoch");pool_player_pose::leaveStance();stroke.reset();poseEpochs[i]=h[i].poseEpoch;}
 bool fresh=h[0].active&&h[1].active&&h[0].poseValid&&h[1].poseValid&&now-h[0].time<200&&now-h[1].time<200&&now-h[0].poseTime<200&&now-h[1].poseTime<200;
 auto left=scene::palm(rig,0),right=scene::palm(rig,1);
 // A native pickup owns the cue, including its root transform and grip.
 // Measure its actual tip; do not manufacture/reparent a second player cue.
 const pool_equipment::Slot* heldCue=nullptr;
 for(const auto& slot:equipment.slots)if(slot.active&&slot.poseValid&&equipmentCueBase&&slot.baseID==equipmentCueBase->id&&(!heldCue||slot.hand==1))heldCue=&slot;
 pool_visible::Sample equippedSample;
 bool nativeCue=!heldCue&&cueEligible&&pool_player_pose::read(equippedSample);
 cueInHand=nativeCue||heldCue;
 unsigned cueID=nativeCue?0x4346:heldCue?heldCue->refID:0;
 uintptr_t cueRoot=nativeCue?equippedSample.stamp.root:heldCue?reinterpret_cast<uintptr_t>(heldCue->root):0;
 pool_visible::Sample visibleLoose{};bool looseBridge=false;
 if(!nativeCue&&heldCue&&heldCue->hand==1&&pool_visible::read(*heldCue,visibleLoose)){
  const auto& pose=visibleLoose.pose;
  const auto axis=pool_player_pose::unit(scene::rotate(pose,{poolmotion::SourceToAxis[0][0],poolmotion::SourceToAxis[0][1],poolmotion::SourceToAxis[0][2]}));
  const auto tip=pose.p+scene::rotate(pose,poolmotion::SourceTip)*pose.scale;
  looseBridge=poolcue::braced(v(left),v(right),v(tip),v(axis),poolmotion::LooseCueLength,pose.scale)&&!equipment.pulls[0].active;
  for(const auto& slot:equipment.slots)if(slot.active&&slot.hand==0)looseBridge=false;
 }
 if(cueID!=strokeCueRef||cueRoot!=strokeCueRoot){easyPace=0;pool_player_pose::follow.reset();pool_player_pose::drawOffset=0;visibleCursor.reset();stroke.reset();strokeCueRef=cueID;strokeCueRoot=cueRoot;}
 pool_visible::Sample visible;
 const bool easy=pool_options::values[pool_options::Easy];
 const bool bridgeHeld=pool_player_pose::bridgeHeld.load()&&!pool_player_pose::waitForRelease.load();
 auto& swing=pool_player_pose::follow;
 if(!easy||!fresh||!bridgeHeld||ui||!nativeCue||finished||(!ownTurn&&!swing.hit)||swing.done(now)){
  swing.reset();pool_player_pose::drawOffset=0;
 }
 if(easy&&bridgeHeld&&nativeCue&&ownTurn&&pool_player_pose::phase.load()==pool_player_pose::Aim&&!swing.start&&easyPace<=0)
  pool_player_pose::drawOffset=-8.f*std::clamp(h[1].trigger,0.f,1.f)*equippedSample.pose.scale;
 const auto phase=pool_player_pose::phase.load();
 const bool touching=nativeCue?pool_player_pose::shaftSupported.load():looseBridge;
 if(!touching){
  swing.reset();pool_player_pose::drawOffset=0;easyPace=0;
  std::lock_guard<std::mutex> guard(mutex);easyStroke.cancel();releasePace=0;
 }
 const unsigned release=h[0].triggerReleases;
 if(lastStrokeRelease!=release){
  lastStrokeRelease=release;stroke.reset();visibleCursor.reset();
  swing.reset();pool_player_pose::drawOffset=0;easyPace=0;
 }
 // Physical play follows the live line through both hands. A deliberate
 // lock constrains the stroke, but a free stroke needs no second press.
 const bool stance=phase==pool_player_pose::Aim||(!easy&&phase==pool_player_pose::Locked);
 bool usable=touching&&fresh&&ownTurn&&!num(a,"inhand")&&!num(a,"shotPending")&&bridgeHeld&&
     (nativeCue ? stance&&pool_player_pose::cradleBlend()>=1.f : looseBridge&&!easy);
 if(pool_options::values[pool_options::Planner]&&nativeCue&&ownTurn&&fresh&&touching&&bridgeHeld&&
    phase!=pool_player_pose::Free&&!num(a,"shotPending")&&!num(a,"inhand")&&!num(a,"moving")&&
    poolGameplay.load()&&!casualUI()&&now-cueEligibilityAt<200&&!swing.start)
  updatePlanner(a,root,t,yaw,rig,equippedSample,ballWorld,easy?previewPace:0.f);
 else cancelPlanner("stance");
 visible=nativeCue?equippedSample:visibleLoose;
 auto visibleStep=usable?visibleCursor.take(visible.stamp,pool_visible::clock(),nativeCue?pool_player_pose::frequency:pool_visible::frequency):pool_visible::Step::Reset;
 if(visibleStep==pool_visible::Step::First)stroke.reset();
 if(usable&&easy&&easyPace>0&&visibleStep==pool_visible::Step::Duplicate){
  // A simulation tick may run before another composed cue pose. Defer
  // exactly this release, never a new bridge, different cue or stale hand.
  std::lock_guard<std::mutex> guard(mutex);
  if(!releasePace&&bridgeHeld&&release==leftTriggerRelease.load()&&pool_player_pose::bridgeHeld.load()&&!pool_player_pose::waitForRelease.load()&&
     !poolBack.load()&&hands[1].trigger<=.12f){releasePace=easyPace;releaseAt=received;}
 }
 bool looseAdvance=false,looseBlocked=false;
 float looseSpeed=0;
 if(usable&&(visibleStep==pool_visible::Step::Advance||(easy&&visibleStep==pool_visible::Step::First))){
  auto pose=visible.pose;
  auto axis=scene::rotate(pose,nativeCue?scene::Vec{0,-1,0}:scene::Vec{poolmotion::SourceToAxis[0][0],poolmotion::SourceToAxis[0][1],poolmotion::SourceToAxis[0][2]});
  axis=axis*(1/scene::distance(axis,{}));
  auto tip=pose.p+scene::rotate(pose,nativeCue?scene::Vec{0,-50.66993332f,0}:poolmotion::SourceTip)*pose.scale;
  cuePose=pose;
  // Match equipment_assets.py's forward capsule endpoint: tip-axis*radius.
  // The measured 1.235516603 game-unit radius belongs around this endcap
  // center. A physical equipped stroke must reach the actual ball surface.
  const float cueCapsuleRadius=nativeCue?.51f:1.235516603f;
  const auto contactPoint=tip-axis*(cueCapsuleRadius*pose.scale);
  const float contactRadius=(poolmotion::Radius*t.scale+cueCapsuleRadius*pose.scale)/70.f+
      ((nativeCue&&!easy)?0.f:.001f);
  const auto delta=ballWorld-contactPoint;
  const auto drive=nativeCue?v(pool_player_pose::trackedRear)*(1/70.f):poolcue::V{};
  float speed=0;
  if(easy&&nativeCue){
   if(easyPace>0 && !swing.start){
    const float from=pool_player_pose::drawOffset;
    // Keep the animated stroke within the butt still supported by the rear
    // hand. A distant ball gives a short practice stroke.
    const auto plan=poolcue::easyTravel(v(delta),v(axis),contactRadius*70.f,from,pose.scale,t.scale);
    const bool reachable=plan.reach==poolcue::Reach::Ready;
    swing.begin(now,from,reachable?plan.end:5.f*pose.scale,easyPace,reachable);
   }
   if(swing.start&&swing.canStrike&&!swing.hit&&!swing.returning(now)){
    if(swing.touches(v(delta),v(axis),contactRadius*70.f)){
     speed=swing.pace;
    }
   }
  }else if(!easy){
   speed=stroke.update(v(contactPoint)*(1/70.f),v(axis),v(ballWorld)*(1/70.f),visibleCursor.dt,
        !nativeCue||pool_player_pose::trackedRearValid,contactRadius,nativeCue?&drive:nullptr);
  }
  if(nativeCue&&!testDir.empty()){
   const auto r=pool_player_pose::solvedRear,bp=pool_player_pose::solvedBridge;
   static unsigned traced=0;static std::ofstream trace;
   if(!trace.is_open()){trace.open(testDir+"\\pool-contact.csv",std::ios::trunc);trace.precision(9);trace<<"qpc,tipX,tipY,tipZ,ballX,ballY,ballZ,axisX,axisY,axisZ,dt,speed,latched,armed,driveX,driveY,driveZ,phase,hz,solvedRearX,solvedRearY,solvedRearZ,solvedBridgeX,solvedBridgeY,solvedBridgeZ,scale,cueScale,tableScale\n";}
   if(traced++<60000){trace<<visible.stamp.qpc<<','<<tip.x<<','<<tip.y<<','<<tip.z<<','<<ballWorld.x<<','<<ballWorld.y<<','<<ballWorld.z<<','<<axis.x<<','<<axis.y<<','<<axis.z<<','<<visibleCursor.dt<<','<<speed<<','<<pool_player_pose::latched<<','<<stroke.armed<<','<<drive.x<<','<<drive.y<<','<<drive.z<<','<<phase
      <<','<<pool_player_pose::frequency<<','<<r.x<<','<<r.y<<','<<r.z<<','<<bp.x<<','<<bp.y<<','<<bp.z<<','<<pose.scale<<','<<pose.scale<<','<<t.scale<<'\n';trace.flush();}
  }
  float cs=std::cos(yaw),sn=std::sin(yaw);
  float nx=axis.x*cs-axis.y*sn,ny=-axis.x*sn-axis.y*cs,n=std::sqrt(nx*nx+ny*ny);
  const bool blocked=(nativeCue&&phase==pool_player_pose::Locked)
   ? (poolcue::clothDepth(tip.z,t.p.z,t.scale)>1.5f*t.scale)
   : tableBlocksShot(root,tip,axis,(nativeCue?pool_player_pose::cueLength:poolmotion::LooseCueLength)*pose.scale);
  if(!nativeCue){looseAdvance=true;looseSpeed=speed;looseBlocked=blocked;}
  if(speed>0&&n>.25f&&!blocked&&acceptBridge(h,release)){
   cancelPlanner("contact");
   set(a,"vrNX",nx/n);set(a,"vrNY",ny/n);
   const float transfer=nativeCue&&!easy
     ?poolcue::contactPower(v(axis),v(ballWorld-tip),poolmotion::Radius*t.scale,pose.scale):1.f;
   const float launch=poolcue::ballSpeed(speed*transfer,t.scale);
   set(a,"vrShot",launch);
   if(pool_options::values[pool_options::Feedback])
    pool_feedback::pending.set(1,pool_feedback::impact(speed),GetTickCount64());
   if(easy)swing.hit=true;
   if(nativeCue)pool_player_pose::finishStroke();
   log("Native held cue stroke speed=%.3f m/s ref=%08X ball=%.3f scale=%.3f mode=%s transfer=%.6f",speed,cueID,launch,t.scale,easy?"easy":phase==pool_player_pose::Locked?"locked":"free",transfer);
  }else if(speed>0&&easy){swing.reset();pool_player_pose::drawOffset=0;}
 }else if(!usable||visibleStep==pool_visible::Step::Reset){stroke.reset();visibleCursor.reset();}
 if(!testDir.empty()&&heldCue&&heldCue->hand==1){
  // Table props use native object poses. Keep these out of the equipped
  // weapon replay, which has different grip and capsule geometry.
  static unsigned rows=0;
  static std::ofstream trace;
  if(!trace.is_open()){
   trace.open(testDir+"\\pool-loose.csv",std::ios::trunc);
   trace<<"ref,qpc,fresh,touch,trigger,releaseNeeded,ownTurn,usable,advance,blocked,speed\n";
  }
  if(rows++<18000){
   trace<<heldCue->refID<<','<<visible.stamp.qpc<<','<<fresh<<','<<touching<<','<<bridgeHeld<<','
        <<pool_player_pose::waitForRelease.load()<<','<<ownTurn<<','<<usable<<','
        <<looseAdvance<<','<<looseBlocked<<','<<looseSpeed<<'\n';
   trace.flush();
  }
 }
 if(guestRack){
  league::frame(a,*static_cast<unsigned*>(params),balls);
  if(league::rack.ended)return;
 }
 if(!num(a,"equipmentPause")&&(num(a,"turn")||guestRack)&&num(a,"aiPlanned")&&(!num(a,"moving")||num(a,"actorFollow")>0)){
  float nx=float(num(a,"nx")),ny=float(num(a,"ny"));float cs=std::cos(yaw),sn=std::sin(yaw);
  const unsigned curGen=unsigned(num(a,"generation")),curShot=unsigned(num(a,"shots"));
  const bool sunnyHasToThink=num(a,"mode")==2&&num(a,"rules")!=2&&!num(a,"actorPositioned")&&curShot>=1&&
   (curGen!=sunnySmartShotGen||curShot!=sunnySmartShotNum);
  if(sunnyHasToThink){
   if(!sunnyDecides(a,balls,curGen,curShot))return;
   nx=float(num(a,"nx"));ny=float(num(a,"ny"));
  }
  if(!num(a,"actorPositioned")&&poolcue::stanceDistance(float(at(ball,0)),float(at(ball,1)),nx,ny)>poolcue::MaxStanceReach){
   // Aim at the nearest live object ball instead of shooting blindly into an empty rail.
   float cx=float(at(ball,0)),cy=float(at(ball,1)),bestD=1e9f;int bestIdx=0;float bnx=nx,bny=ny;
   if(balls){for(int bi=1;bi<16;bi++){auto be=get(balls,idx(bi));if(be.type==4&&be.value.array&&at(be.value.array,4)!=0){
    float dx=float(at(be.value.array,0))-cx,dy=float(at(be.value.array,1))-cy,d=std::sqrt(dx*dx+dy*dy);
    if(num(a,"rules")==1&&bi!=int(num(a,"lowest")))continue;
    if(d>15.f&&d<bestD){bestD=d;bestIdx=bi;bnx=dx/d;bny=dy/d;}
   }}}
   nx=bnx;ny=bny;set(a,"nx",nx);set(a,"ny",ny);set(a,"aiSpeed",750);set(a,"aiTargetBall",bestIdx);log("Reachable ball-targeted fallback target=%d",bestIdx);
  }
  scene::Vec axis{nx*cs-ny*sn,-nx*sn-ny*cs,0};
  const bool saloonFloor=guestRack||(league::available&&num(a,"mode")==2&&table->id==0x107D7B);
  const bool homeFloor=localRival&&tour::away&&league::support;
  const bool floorChecked=saloonFloor||homeFloor;
  if(floorChecked&&!guestRack&&league::replan(a,std::clamp(float(num(a,"dt")),0.f,.067f),homeFloor))return;
  const unsigned railRetry=floorChecked?4:2;
  if(num(a,"actorPass"))return;
  if(!num(a,"actorPositioned")&&num(a,"actorStanceRetries")>=railRetry){
   // The aimed shot has no usable stance. Guests try alternate
   // supported floor points before changing the shot.
   const auto shots=otherShots(a,balls);
   const size_t pick=size_t(num(a,"actorStanceRetries"))-railRetry;
   if(pick>=shots.size()){
    if(guestRack)league::unreachable(a);
    else if(saloonFloor||localRival){log("No reachable shot: passing the turn");set(a,"actorPass",1);}
    else set(a,"vrEnd",1);
    return;
   }
   const auto& choice=shots[pick];
   nx=choice.nx;ny=choice.ny;axis={nx*cs-ny*sn,-nx*sn-ny*cs,0};
   set(a,"nx",nx);set(a,"ny",ny);set(a,"aiSpeed",choice.speed);set(a,"aiTargetBall",choice.target);
   log("Pool: opponent tries another shot: %u of %u target=%d speed=%.0f",unsigned(pick+1),unsigned(shots.size()),choice.target,choice.speed);
  }
  if(!num(a,"actorPositioned")){
   float bx=-109.777778f+float(at(ball,0))/4.5f,by=55.111111f-float(at(ball,1))/4.5f;
   float dx=-nx,dy=ny,exit=10000.f;
   if(std::abs(dx)>.0001f)exit=std::min(exit,((dx>0?115.f:-115.f)-bx)/dx);
   if(std::abs(dy)>.0001f)exit=std::min(exit,((dy>0?62.f:-62.f)-by)/dy);
   auto position=ballWorld-axis*((std::max(0.f,exit)+42.f+std::min(20.f,float(num(a,"actorApproachExtra"))))*t.scale);
   if(floorChecked&&!league::stance(a,position,ballWorld,axis,std::max(0.f,exit)+42.f,homeFloor)){return;}
   // A previous target may have been reached just as the planner changed
   // the chosen shot. First wait for this marker and its travel package.
   if(homeFloor){
    for(auto key:{"actorSettled","actorAligned","actorIdleChosen","nearMarkerTime","actorAlignmentOK"})set(a,key,0);
   }
   set(a,"actorX",position.x);set(a,"actorY",position.y);set(a,"actorZ",t.p.z-(homeFloor?29.f:24.f)*t.scale);
   float angle=std::atan2(axis.x,axis.y)*57.2957795f;if(angle<0)angle+=360;
   set(a,"actorYaw",angle);set(a,"actorMove",1);set(a,"actorPositioned",1);
   set(a,"actorCueX",ballWorld.x);set(a,"actorCueY",ballWorld.y);set(a,"actorCueZ",ballWorld.z);
  }
  if(floorChecked&&league::approach().path.leg)return;
  if(num(a,"actorSettled")&&!num(a,"actorIdleChosen")&&!num(a,"actorMove")){
   auto actorRoot=scene::root(form(a,"opponentRef"));
   if(actorRoot){auto actorFrame=scene::world(actorRoot);
    if(!fc_tour::supported(actorFrame.scale,localRival,guestRack)){
      set(a,"vrEnd",1);log("Unsupported opponent rig scale %.5f",actorFrame.scale);return;}
    const auto ratio=fc_tour::rig(actorFrame.scale,guestRack||localRival);
    auto offset=(ballWorld-actorFrame.p)*(1.f/ratio);
    float lateral=offset.x*axis.y-offset.y*axis.x,reach=offset.x*axis.x+offset.y*axis.y;
    int xi=0,di=0;
    bool fits=rail::fit(reach,lateral,ratio,xi,di);
    const rail::TableBox tbox{{t.p.x,t.p.y},cs,sn,t.scale,saloonFloor?league::bodyMargin(a):22.f};
    const float rawClear=tbox.clearance({actorFrame.p.x,actorFrame.p.y});
    scene::Vec aligned=actorFrame.p;
    if(fits){
     float rd=reach-(50+5*di),rx=lateral-(-30+5*xi);
     aligned=actorFrame.p+(axis*rd+scene::Vec{axis.y,-axis.x,0}*rx)*ratio;
    }
    const float alignedClear=tbox.clearance({aligned.x,aligned.y});
    const bool clearOfRail=tbox.outside({actorFrame.p.x,actorFrame.p.y})&&tbox.outside({aligned.x,aligned.y});
    if(!fits||!clearOfRail||(!saloonFloor&&!localRival&&(reach<50||reach>180||lateral<-30||lateral>30))){
     // The travel package can stop within its arrival radius on the wrong
     // side of the marker or inside the table rail envelope. Replan instead.
     const unsigned attempts=unsigned(num(a,"actorStanceRetries"));
     log("Pool approach rejected: reach=%.2f lateral=%.2f clear=%.2f/%.2f; retry=%u",reach,lateral,rawClear,alignedClear,attempts);
     if(floorChecked){
      auto& r=league::approach();
      r.blocked.block({float(num(a,"actorX")),float(num(a,"actorY"))},r.age,15.f);
      r.blocked.block({actorFrame.p.x,actorFrame.p.y},r.age,26.f);
      if(reach<50||!clearOfRail)set(a,"actorApproachExtra",20.f);
     }else if(localRival){
      set(a,"actorApproachExtra",(attempts%2==0)?13.f:4.f);
     }else if(attempts>=3){set(a,"vrEnd",1);return;}
     set(a,"actorStanceRetries",attempts+1);
     set(a,"actorPositioned",0);set(a,"actorSettled",0);set(a,"actorAligned",0);
     return;
    }
    auto idle=idleBank[di*13+xi];
    if(idle){
     auto p=actorFrame.p;
     set(a,"actorGridD",50+5*di);set(a,"actorGridX",-30+5*xi);
     set(a,"actorAlignX",aligned.x);set(a,"actorAlignY",aligned.y);set(a,"actorAlignZ",p.z);
     setForm(a,"actorIdle",idle);set(a,"actorIdleChosen",1);set(a,"actorStanceRetries",0);set(a,"actorPoseReach",reach);set(a,"actorPoseLateral",lateral);
     log("Pose: reach=%.2f lateral=%.2f alignment=%.3f idle=%08X",reach,lateral,scene::distance(p,aligned),idle->id);
    }

   }
  }
  if(num(a,"actorAligned")&&!num(a,"actorStarted")){
   auto actorRoot=scene::root(form(a,"opponentRef"));set(a,"actorAlignmentOK",0);
   if(actorRoot){auto p=scene::world(actorRoot).p;float dx=p.x-float(num(a,"actorAlignX")),dy=p.y-float(num(a,"actorAlignY"));
    float height=ballWorld.z-p.z-56.f;set(a,"actorHeightResidual",height);
    // A small change along the shaft changes contact time, not aim.
    // Limit transverse drift separately. The swept tip still has to hit.
    float along=dx*axis.x+dy*axis.y,side=dx*axis.y-dy*axis.x;
    set(a,"actorSideError",side);set(a,"actorAlongError",along);
    set(a,"actorAlignmentOK",std::abs(along)<2.6f&&std::abs(side)<.85f&&fc_tour::level(scene::world(actorRoot).scale,height,localRival));
   }
  }
  if(num(a,"actorStarted")){
   auto actor=form(a,"opponentRef");auto clock=pooladapter::ownAnimation(actor,num(a,"actorOwnIdle")!=0,poolmotion::Duration,int(num(a,"actorGridD")),int(num(a,"actorGridX")));
   float previous=float(num(a,"actorAimTime"));
   if(clock.valid&&clock.time+.001f>=previous){
    set(a,"actorClockStall",clock.time>previous+.00001f?0:num(a,"actorClockStall")+num(a,"dt"));
    if(clock.time>LastContactTime&&!hasHit(a))return strokeLost(a,"missed the white");
    if(num(a,"actorClockStall")>LongestStall)return strokeLost(a,"stopped halfway");
    set(a,"actorAimTime",clock.time);set(a,"actorReady",1);set(a,"actorClockWait",0);set(a,"actorFollow",std::max(0.f,poolmotion::Duration-clock.time));
    auto hand=scene::find(scene::root(actor),"Bip01 R Hand");
    if(hand&&clock.time<poolmotion::Duration-.03f){
     auto handPose=scene::world(hand);auto tip=handPose.p+scene::rotate(handPose,poolmotion::HandTip)*handPose.scale;
     auto direction=scene::rotate(handPose,{poolmotion::Slope,0,1});direction=direction*(1/scene::distance(direction,{}));
     if(guestRack||localRival){
      // The same idle places a taller player's grip above the reference.
      // Incline the stick about that grip. Keep the actor's original scale.
      float extra=fc_tour::correction(scene::world(scene::root(actor)).scale,localRival?float(num(a,"actorHeightResidual")):0.f);
      const float span=88.43f*handPose.scale;
      if(!(span>40.f&&span<150.f))return strokeLost(a,"unsupported hand scale");
      auto grip=tip-direction*span;
      direction.z-=extra/span;
      direction=direction*(1/scene::distance(direction,{}));
      tip=grip+direction*span;
     }
     // Keep the wooden cue physically above the pool table felt and rails at all times.
     const float feltZ=t.p.z+27.566667f*t.scale;
     const float railTopZ=feltZ+3.2f*t.scale;
     auto overTable=[&](scene::Vec p){
      const float dx=p.x-t.p.x,dy=p.y-t.p.y;
      const float lx=dx*std::cos(yaw)+dy*std::sin(yaw),ly=-dx*std::sin(yaw)+dy*std::cos(yaw);
      return std::abs(lx)<52.f*t.scale&&std::abs(ly)<96.f*t.scale;
     };
     if(overTable(tip)&&tip.z<feltZ+0.8f*t.scale)tip.z=feltZ+0.8f*t.scale;
     scene::Vec mid=tip-direction*(44.f*t.scale);
     if(overTable(mid)&&mid.z<railTopZ){
      const float lift=railTopZ-mid.z;
      direction.z-=lift/(44.f*t.scale);
      direction=direction*(1/scene::distance(direction,{}));
     }
     orientCue(tip,direction,handPose.scale);cueVisible=true;npcCue=true;
     // Convert the calibrated world pose into the actual hand's local frame.
     npcCueLocal={};npcCueLocal.scale=cuePose.scale/handPose.scale;npcCueLocal.p=scene::inverseRotate(handPose,cuePose.p-handPose.p)*(1/handPose.scale);
     for(int r=0;r<3;r++)for(int c=0;c<3;c++)for(int k=0;k<3;k++)npcCueLocal.r[r][c]+=handPose.r[k][r]*cuePose.r[k][c];
     scene::Vec origin{float(num(a,"actorCueX")),float(num(a,"actorCueY")),float(num(a,"actorCueZ"))};
     auto delta=origin-tip;float gap=delta.x*direction.x+delta.y*direction.y+delta.z*direction.z;
     float lateralGap=scene::distance(delta-direction*gap,{}),radius=poolmotion::Radius*t.scale;
     if(int(clock.time*10)!=int(previous*10)&&clock.time>=4.3f&&clock.time<=5.1f){
      auto ar=scene::world(scene::root(actor));
      log("Stroke geometry: t=%.4f root=(%.3f %.3f %.3f) scales=(%.5f %.5f %.5f) hand=(%.3f %.3f %.3f) tip=(%.3f %.3f %.3f) axis=(%.5f %.5f %.5f) gap=%.4f side=%.4f",clock.time,ar.p.x,ar.p.y,ar.p.z,ar.scale,handPose.scale,t.scale,handPose.p.x,handPose.p.y,handPose.p.z,tip.x,tip.y,tip.z,direction.x,direction.y,direction.z,gap,lateralGap);
     }
     if(!num(a,"actorHitDone")&&clock.time>=4.3f&&clock.time<5.1f&&lateralGap<radius){
      float surface=std::sqrt(radius*radius-lateralGap*lateralGap);
      if(num(a,"actorGapValid")&&num(a,"actorLastGap")>surface&&gap<=surface&&poolcue::clothDepth(tip.z,t.p.z,t.scale)<=1.5f*t.scale){set(a,"actorContact",1);set(a,"actorMisses",0);log("Native cue contact: time=%.4f gap=%.3f lateral=%.3f",clock.time,gap,lateralGap);}
     }
     set(a,"actorLastGap",gap);set(a,"actorGapValid",1);
     // The game stops moving the skeleton of anybody out of view while the idle clock runs on. They are already lined up,
     // and this stroke always meets the white at the same moment, so looking away must not make them miss.
     static scene::Vec seenHand{};static float seenAt=0;
     if(!previous||clock.time<seenAt||scene::distance(handPose.p,seenHand)>.02f){seenHand=handPose.p;seenAt=clock.time;}
     if(pool_unseen::meets(clock.time,seenAt)&&!num(a,"actorHitDone")&&!num(a,"actorContact")&&!num(a,"moving")&&!num(a,"shotPending")){
      set(a,"actorContact",1);set(a,"actorMisses",0);log("Unseen cue contact: time=%.4f still=%.3f",clock.time,clock.time-seenAt);
     }
    }
   }else{
    set(a,"actorGapValid",0);
    set(a,"actorReady",0);set(a,"actorClockWait",num(a,"actorClockWait")+num(a,"dt"));
    if(clock.valid&&clock.time+.05f<previous)return strokeLost(a,"started over");
    if(num(a,"actorClockWait")>(hasHit(a)?LongestGap:LongestStall))return strokeLost(a,"ended early");
   }
  }
 }
 if(guestRack)league::contact(a);
 set(a,"vrShowCue",cueVisible?1:0);
 if(++frame%15==0&&!testDir.empty()){
  matchDiagnostics(a);
  std::ofstream o(testDir+"\\pool-state.json");
  auto bt=pooladapter::tracking(ballWorld);
  auto lt=pooladapter::tracking(left),rt=pooladapter::tracking(right);
  auto ahead=pooladapter::tracking(tableToWorld(t,yaw,float(at(ball,0))+100.f,float(at(ball,1))));
  auto direction=ahead-bt;direction=direction*(1/scene::distance(direction,{}));
  std::ofstream tracking(testDir+"\\pool-tracking.json");
  std::ofstream opponent(testDir+"\\pool-opponent.json");auto actor=form(a,"opponentRef");
  auto actorRoot=scene::root(actor);auto p=actorRoot?scene::world(actorRoot).p:scene::Vec{};
  if(actorRoot&&num(a,"actorStarted")&&t.scale>0){
   static std::ofstream feet(testDir+"\\pool-leg-clearance-"+std::to_string(GetCurrentProcessId())+".csv");
   if(feet.tellp()==std::streampos(0))feet<<"age,bone,local_x,local_y,rail_clearance\n";
   for(const char* name:{"Bip01 L Calf","Bip01 L Foot","Bip01 L Toe0","Bip01 R Calf","Bip01 R Foot","Bip01 R Toe0"}){
    if(auto joint=scene::find(actorRoot,name)){
     const auto delta=scene::world(joint).p-t.p;
     const float x=(delta.x*std::cos(yaw)-delta.y*std::sin(yaw))/t.scale;
     const float y=(delta.x*std::sin(yaw)+delta.y*std::cos(yaw))/t.scale;
     feet<<num(a,"actorAimTime")<<','<<name<<','<<x<<','<<y<<','<<std::max(std::abs(x)-115.f,std::abs(y)-62.f)<<'\n';
    }
   }
   feet.flush();
  }
  auto package=pooladapter::backupPackage(actor);
  float ay=float(num(a,"actorYaw"))*.01745329252f;auto look=pooladapter::tracking(p+scene::Vec{std::sin(ay)*40,std::cos(ay)*40,70});
  opponent<<"{\"actorRef\":"<<(actor?actor->id:0)<<",\"tableRef\":"<<table->id<<",\"generation\":"<<num(a,"generation")<<",\"shots\":"<<num(a,"shots")<<",\"contact\":"<<num(a,"actorContact")<<",\"settle\":"<<num(a,"actorSettleTime")<<",\"height\":"<<num(a,"actorHeightResidual")<<",\"side\":"<<num(a,"actorSideError")<<",\"along\":"<<num(a,"actorAlongError")<<",\"alignment\":"<<num(a,"actorAlignmentOK")<<",\"ready\":"<<num(a,"actorReady")<<",\"aligned\":"<<num(a,"actorAligned")<<",\"started\":"<<num(a,"actorStarted")<<",\"aimTime\":"<<num(a,"actorAimTime")<<",\"look\":["<<look.x<<","<<look.y<<","<<look.z<<"],\"planned\":"<<num(a,"aiPlanned")<<",\"wait\":"<<num(a,"aiWait")<<",\"actor\":["<<p.x<<","<<p.y<<","<<p.z<<"],\"target\":["<<num(a,"actorX")<<","<<num(a,"actorY")<<","<<num(a,"actorZ")<<"],\"package\":"<<(package?package->id:0)<<"}";
  tracking<<"{\"ball\":["<<bt.x<<","<<bt.y<<","<<bt.z<<"],\"left\":["<<lt.x<<","<<lt.y<<","<<lt.z<<"],\"right\":["<<rt.x<<","<<rt.y<<","<<rt.z<<"],\"forward\":["<<direction.x<<","<<direction.y<<","<<direction.z<<"]}";
  o<<"{\"frames\":"<<frame<<",\"turn\":"<<num(a,"turn")<<",\"shots\":"<<num(a,"shots")<<",\"moving\":"<<num(a,"moving")<<",\"finished\":"<<num(a,"finished")<<",\"cueVisible\":"<<(cueVisible?"true":"false")<<",\"tip\":["<<cuePose.p.x<<","<<cuePose.p.y<<","<<cuePose.p.z<<"],\"ball\":["<<ballWorld.x<<","<<ballWorld.y<<","<<ballWorld.z<<"],\"left\":["<<left.x<<","<<left.y<<","<<left.z<<"],\"right\":["<<right.x<<","<<right.y<<","<<right.z<<"]}";
 }
}
void __cdecl message(Message* m){
 if(!fc_feature_client::enabled("Pool"))return;
 if(m->type==DeferredInit){
  const bool nativeReady=pool_equipment::initialize();
  const bool cuePoseReady=nativeReady&&pool_player_pose::install(cueContext);
  log("Native equipped cue paired pose: %s",cuePoseReady?"installed":"FAILED");
  log("Native equipment adapter: %s",nativeReady?"verified":"FAILED");
  vatsEnter=compile("begin function {}\nPlaySound UIVATSEnter\nend");vatsExit=compile("begin function {}\nPlaySound UIVATSExit\nend");
  vatsSelect=compile("begin function {}\nPlaySound UIVATSSelectTarget\nend");vatsReady=compile("begin function {}\nPlaySound UIVATSReady\nend");
  equippedWeapon=compile("player.GetEquippedObject 5",true);weaponDrawn=compile("player.IsWeaponOut",true);
  table_lean::initialize();
  truce::initialize();
  cue_power::initialize();
  setCueCollision=compile("ref item\nint on\nbegin function {item,on}\nitem.ToggleObjectCollision on\nend");
  getKnockSpeed=compile("GetNumericGameSetting \"fPhysicsDamageSpeedMin\"",true);
  setKnockSpeed=compile("float speed\nbegin function {speed}\nSetNumericGameSetting \"fPhysicsDamageSpeedMin\" speed\nend");
  readTablePrompt=compile("ref tbl\nref base\nbegin function {tbl}\nlet base := tbl.GetBaseObject\nSetFunctionValue (GetActivatorPrompt base)\nend");
  sunnyMarkBoard=compile("ref board\nbegin function {board}\nif eval board\nSunnyRef.Look board 1\nendif\nend");
  sunnyChatter=compile("int kind\nbegin function {kind}\nif kind == 1\nSunnyRef.Say HELLO 1\nelse\nSunnyRef.Say GOODBYE 1\nendif\nend");
  parkCheyenne=compile("ref tbl\nref dog\nbegin function {}\nlet tbl := GetFormFromMod \"FalloutNV.esm\" \"107D7B\"\nlet dog := GetFormFromMod \"FalloutNV.esm\" \"10588E\"\nif eval tbl && dog && (dog.GetParentCell) == (tbl.GetParentCell) && dog.GetDead == 0 && dog.GetDisabled == 0 && dog.IsInCombat == 0 && (dog.GetDistance tbl) < 180\ndog.MoveTo tbl 240 -140 -24\nendif\nend");
  awardWinStake=compile("int caps\nref cue\nbegin function {caps,cue}\nplayer.AddItem 0000000F caps 1\nif eval cue\nplayer.AddItem cue 1 0\nMessageEx \"You beat Sunny! Won %g Caps + Sunny's Cue Stake!\" caps\nelse\nMessageEx \"You beat Sunny! Won %g Caps!\" caps\nendif\nend");
  getPlayer=compile("player",true);request=compile("PlayerRef.AuxVarGetFlt \"*_FC_PoolRequest\"",true);
  clearRequest=compile("begin function {}\nPlayerRef.AuxVarSetFlt \"*_FC_PoolRequest\" 0\nend");
  closeMenus=compile("begin function {}\nCloseAllMenus\nend");
  menuMode=compile("MenuMode",true);dialogueTarget=compile("SunnyRef.GetDialogueTarget",true);
  auto equipmentForm=[&](unsigned id){char expr[128];sprintf_s(expr,"GetFormFromMod \"Filthy Casual Pool Equipment.esp\" \"%06X\"",id);auto e=call(compile(expr,true));return e.type==2?e.value.form:nullptr;};
  for(int i=0;i<3;++i){
   char expr[128];sprintf_s(expr,"GetFormFromMod \"Filthy Sunny Stakes.esp\" \"%06X\"",0x800+i);
   auto cue=call(compile(expr,true));prizeCues[i]=cue.type==2?cue.value.form:nullptr;
  }
  equipmentCueBase=equipmentForm(0x800);cueStorageRef=equipmentForm(0x916);
  // Physical equipment is an optional companion package. Absence is not a
  // failed hook; when present, both native adapter and exact hook must pass.
  const bool visibleReady=!equipmentCueBase||(nativeReady&&pool_visible::install(equipmentCueBase->id));
  log("Native held cue publication observer: %s",!equipmentCueBase?"not required (optional Equipment ESP absent)":visibleReady?"installed":"FAILED");
  equipmentRackBase=equipmentForm(0x801);equipmentChalkBase=equipmentForm(0x802);
  scoreboardRef=equipmentForm(0x917);scoreboardEraser=equipmentForm(0x808);scoreboardChalk=equipmentForm(0x809);
  for(unsigned i=0;i<4;i++)equipmentRefs[i]=equipmentForm(0x900+i);
  equipmentRefs[4]=equipmentForm(0x910);for(unsigned i=0;i<3;i++)equipmentRefs[5+i]=equipmentForm(0x911+i);
  for(unsigned i=0;i<16;i++)equipmentRefs[8+i]=equipmentForm(0x920+i);
  unsigned idleCount=0;
  for(unsigned i=0;i<351;i++){char expr[128];sprintf_s(expr,"GetFormFromMod \"Filthy Casual Pool.esp\" \"%06X\"",0x900+i);auto e=call(compile(expr,true));if(e.type==2&&e.value.form){idleBank[i]=e.value.form;++idleCount;}}
  log("Native pool pose forms: %u/351",idleCount);
  holster=compile("begin function {}\nplayer.SetWeaponOut 0\nend");
  auto load=compile("string_var p\nbegin function {p}\nSetFunctionValue (CompileScript p)\nend");
  league::initialize(load,build_adapter::inventory120!=nullptr);
  tour::load(load);
  // Optional saloon table state lives in the game's own globals. The normal
  // local request remains available when that content isn't installed.
  auto tableMode=call(compile("GetFormFromMod \"Filthy Sunny Stakes.esp\" \"000803\"",true));
  if(tableMode.type==2&&tableMode.value.form){
   auto visit=call(load,"FilthyCasualPool/TableVisit.txt");
   if(visit.type==2&&visit.value.form)request=reinterpret_cast<Script*>(visit.value.form);
  }
  auto i=call(load,"FilthyCasualPool/Init.txt");init=i.type==2?reinterpret_cast<Script*>(i.value.form):nullptr;
  if(equipmentCueBase){auto room=call(load,"FilthyCasualPool/EquipmentInit.txt");equipmentInit=room.type==2?reinterpret_cast<Script*>(room.value.form):nullptr;}
  auto storage=call(load,"FilthyCasualPool/StoreCue.txt");storeCue=storage.type==2?reinterpret_cast<Script*>(storage.value.form):nullptr;
  auto st=call(load,"FilthyCasualPool/Start.txt");start=st.type==2?reinterpret_cast<Script*>(st.value.form):nullptr;
  ready=cue_power::ready()&&(!tour::installed||tour::award)&&nativeReady&&cuePoseReady&&visibleReady&&equippedWeapon&&weaponDrawn&&(!equipmentCueBase||(equipmentInit&&storeCue))&&getPlayer&&request&&clearRequest&&init&&start&&menuMode&&holster&&dialogueTarget&&idleCount==351;log("Initialize: %s",ready?"ready":"FAILED");return;
 }
 if(m->type==PostLoadGame||m->type==NewGame){resetMatchPage();tour::reset();clear();haveRack=false;winStakePaid=false;pool_chalkboard::reset();loaded=m->type==NewGame||m->data!=nullptr;auto e=call(getPlayer);player=e.type==2?e.value.form:nullptr;roomInitialized=false;roomInitAt=0;if(loaded&&ready){resetEquipment();call(init);truce::afterLoad();cue_power::reset(true);league::reset(true);}return;}
 if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type))league::reset(false);
 if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)){cue_power::reset(false);table_lean::reset();tour::reset();resetMatchPage();pool_recording::end(0,0,0,false,0);clear();haveRack=false;pool_chalkboard::resetScene();pendingClearAt=0;loaded=false;player=nullptr;return;}
 if(m->type==MainLoop&&loaded){
  slow_frame::Watch watch("pool",log);
  if(ready){auto weapon=call(equippedWeapon),drawn=call(weaponDrawn),menu=call(menuMode);
   cueEligible=weapon.type==2&&weapon.value.form&&poolCueId(weapon.value.form->id)&&drawn.type==1&&drawn.value.number&&menu.type==1&&!menu.value.number;
   cueEligibilityAt=GetTickCount64();poolGameplay=menu.type==1&&!menu.value.number;
   // Prevent a grabbed 1.4m physical cue or flying pool ball from slamming into
   // the player's Havok capsule and causing lethal blunt-force physics damage.
   Form* heldCue=nullptr;
   if(equipmentCueBase){
    auto snap=pool_equipment::snapshot();
    for(const auto& slot:snap.slots)if(slot.active&&slot.reference&&slot.baseID==equipmentCueBase->id){heldCue=static_cast<Form*>(slot.reference);break;}
   }
   if(heldCue!=heldCueCollisionDisabled){
    if(heldCueCollisionDisabled&&setCueCollision)call(setCueCollision,heldCueCollisionDisabled,1);
    heldCueCollisionDisabled=heldCue;
    if(heldCueCollisionDisabled&&setCueCollision)call(setCueCollision,heldCueCollisionDisabled,0);
   }
   setPhysicsShield(GetTickCount64()<liveUntil.load()||heldCueCollisionDisabled!=nullptr);
   if(GetTickCount64()<liveUntil.load())hideTablePrompt(table_lean::table);else showTablePrompt();
   table_lean::update(GetTickCount64()<liveUntil.load()&&(cueEligible||cueInHand.load()));
   const bool cueDrawn=weapon.type==2&&weapon.value.form&&poolCueId(weapon.value.form->id)&&drawn.type==1&&drawn.value.number;
   cue_power::tick(weapon.type==2?weapon.value.form:nullptr,cueDrawn,haveRack,pendingRequest!=0);
   truce::update(tour::installed?haveRack:GetTickCount64()<liveUntil.load(),!tour::installed&&(cueDrawn||cueInHand.load()));
   if(scoreboardRef&&scoreboardEraser&&scoreboardChalk){
    const auto boardNow=GetTickCount64();
    if(!testDir.empty()&&boardNow-lastBoardDebug>=100){
     lastBoardDebug=boardNow;
     slow_frame::Watch testNotes("pool test notes",log);
     const auto command=testDir+"\\pool-chalkboard-fixture.txt";
     if(std::ifstream fixture{command}; fixture){
      std::string word;fixture>>word;fixture.close();DeleteFileA(command.c_str());
      if(word=="sample-tallies"&&pool_chalkboard::board[0].total[1]==0){
       for(int i=0;i<5;i++)pool_chalkboard::scored(2,1);
       for(int i=0;i<2;i++)pool_chalkboard::scored(2,0);
      }
     }
     auto& b=pool_chalkboard::board[pool_chalkboard::page];
     std::ofstream trace(testDir+"\\pool-chalkboard.json");
     auto s=pool_equipment::snapshot();const auto h=pool_equipment::forHand(s,1);
     trace<<"{\"ready\":"<<(pool_chalkboard::available?1:0)<<",\"serial\":"<<b.serial
          <<",\"label\":"<<pool_chalkboard::guestLabel<<",\"page\":"<<pool_chalkboard::page<<",\"guest\":"<<pool_chalkboard::guestPage<<",\"manual\":"<<b.manual<<",\"scores\":["<<b.total[0]<<','<<b.total[1]<<"],\"sunnySlash\":"<<(b.marks[34].visible?1:0)
          <<",\"sunnyFirst\":"<<(b.marks[30].visible?1:0)<<",\"held\":"<<(h?h->refID:0)
          <<",\"contact\":"<<(pool_chalkboard::tips[1].valid?1:0);
     if(h&&h->poseValid){
      auto p=h->pose.p;trace<<",\"position\":["<<p.x<<','<<p.y<<','<<p.z<<"],\"rotation\":[";
      for(int i=0;i<9;i++){if(i)trace<<',';trace<<h->pose.r[i/3][i%3];}trace<<']';
     }
     if(pool_chalkboard::available){
      auto* node=pool_chalkboard::segments[30];
      const auto rendered=scene::world(node);
      const auto bounds=scene::field<const float*>(node,0x20);
      trace<<",\"markProbe\":{\"flags\":"<<scene::field<unsigned>(node,0x30)
           <<",\"world\":["<<rendered.p.x<<','<<rendered.p.y<<','<<rendered.p.z<<"],\"scale\":"<<rendered.scale
           <<",\"radius\":"<<(bounds?bounds[3]:0.f)<<'}';
     }
     trace<<'}';
    }
    pool_chalkboard::tick(scene::root(scoreboardRef),scene::root(player),scoreboardChalk->id,scoreboardEraser->id,poolGameplay&&!casualUI()&&pool_options::values[pool_options::Chalk]);
   }
  }

  static ULONGLONG equipmentLast=0;auto equipmentNow=GetTickCount64();if(equipmentNow-equipmentLast>=100){equipmentLast=equipmentNow;slow_frame::Watch testNotes("pool test notes",log);equipmentDiagnostics();}
  if(!ready)return;
  if(!poolGameplay.load()||casualUI()||GetTickCount64()>=liveUntil.load()){cancelPlanner("native menu or inactive pool");}
  // Native inventory owns taken cues. Convert only our own legacy MISC base,
  // one-for-one, after all native holds/pulls have released it. No save edits.
  static ULONGLONG storeAt=0;
  if(storeCue&&equipmentCueBase&&equipmentNow-storeAt>=250){
   storeAt=equipmentNow;auto menu=call(menuMode);auto ownership=pool_equipment::snapshot();
   bool safe=ownership.available&&menu.type==1&&!menu.value.number;
   for(auto& slot:ownership.slots)if(slot.active&&slot.baseID==equipmentCueBase->id)safe=false;
   for(auto& pull:ownership.pulls)if(pull.active)safe=false;
   if(safe){auto converted=call(storeCue);if(converted.type==1&&converted.value.number>0)log("Stored cue as native weapon: %.0f",converted.value.number);}
  }
  // Room placement waits for the saloon collision and native ownership state.
  // Retry only until the per-load setup completes, never reposition props per frame.
  if(equipmentInit&&!roomInitialized&&equipmentNow-roomInitAt>=1000){
   roomInitAt=equipmentNow;auto result=call(equipmentInit);
   roomInitialized=result.type==1&&result.value.number==1;
   if(roomInitialized)log("Pool room initialized: authored duplicates replaced, no physics impulses");
  }
  static ULONGLONG last=0;auto now=GetTickCount64();if(now-last<100)return;last=now;
  auto e=call(request);int r=e.type==1?int(e.value.number):0;
  if(r){
   call(clearRequest);
   // These two explicit menu actions request the native play mode,
   // with a separate role. A normal two-player game remains local.
   if((r<1||r>12)&&!league::isGuest(r)&&r!=16&&r!=17)return;
   pendingSeat=(r==16||r==17)?r-15:0;
   if(pendingSeat)r=4;
   league::next=league::isGuest(r)?r:0;
   if(league::next)r=8;
   pendingGame=(r-1)/4;pendingRequest=1+(r-1)%4;r=pendingRequest;pendingAt=now;pendingClearAt=0;emptySlot.reset();
   closePoolMenuIfOpen();log("Requested mode=%d game=%d guest=%d",r,pendingGame,league::next);
  }
  if(pendingRequest&&now-pendingAt>=350){
   auto menu=call(menuMode);auto target=pendingRequest==2?call(dialogueTarget):Element{};
   bool targetClear=pendingRequest!=2||(target.type==2&&!target.value.form)||(target.type==1&&target.value.number==0);
   bool nativeClear=menu.type==1&&!menu.value.number&&targetClear&&!casualUI();
   if(!nativeClear){pendingClearAt=0;emptySlot.reset();}
   else if(!pendingClearAt)pendingClearAt=now;
   // Let native dialogue finish before assigning our travel package. MenuMode
   // alone can clear while the actor still owns its dialogue animation.
   if(now-pendingAt>8000){
    log("Start cancelled: %s",!targetClear?"dialogue busy":!nativeClear?"menu open":pool_options::generation?"previous rack active":"weapon state not ready");
    pendingRequest=0;pendingSeat=0;pendingClearAt=0;emptySlot.reset();
   }
   else if(nativeClear&&!pool_options::generation&&(pendingRequest!=2||now-pendingClearAt>=1500)){
    auto selected=call(equippedWeapon),drawn=call(weaponDrawn);
    unsigned base=selected.type==2&&selected.value.form?selected.value.form->id:0;
    // The native draw flag can outlive the equipped slot during a wheel handoff.
    // Never dispatch Start in the same frame as holstering.
    const bool validSlot=selected.type==2||(selected.type==1&&selected.value.number==0.);
    if(drawn.type!=1||!validSlot){emptySlot.reset();return;}
    const bool fists=emptySlot.steady(now,!base&&drawn.value.number!=0);
    if(drawn.value.number&&!poolCueId(base)){
     if(!base&&!fists)return;
     log("Preparing rack: holster %s %08X",base?"non-cue":"raised fists",base);
     call(holster);pendingClearAt=0;emptySlot.reset();return;
    }
    int wanted=pendingRequest;pendingRequest=0;pendingClearAt=0;
    league::arming=league::next;league::armedAt=now;league::next=0;
    int role=pendingSeat;pendingSeat=0;
    auto result=call(start,role?11+role:(wanted-1)+4*pendingGame);
    if(tour::installed&&league::arming&&(result.type!=1||result.value.number!=1))league::arming=0;
    log("Rack request: mode=%d rules=%d equipped=%08X drawn=%g status=%g",wanted,pendingGame,base,drawn.value.number,result.type==1?result.value.number:0.);
    pendingGame=0;
   }
  }
 }
}
}
extern "C" __declspec(dllexport) unsigned __cdecl FC_PoolStatus(char* text,unsigned capacity){
 auto now=GetTickCount64();
 if(!text||capacity<2||now>=liveUntil.load())return 0;
 // On an NPC turn, announce the handoff once. The aim tutorial belongs
 // to the player and should never cover the other player's cue stroke.
 const int st=poolStatus.load();
 if(matchMode.load()==2&&st==2){
  if(casualUI()||now>=poolStatusUntil.load()||(scoreboardRef&&!tour::away&&!tour::other))return 0;
  snprintf(text,capacity,"@FC_POOL@POOL  |  %s\nB: leave pool",tour::other?"Rival's turn":"Sunny's turn");
  return 1;
 }
 if(auto state=linkWait.load();state&&matchMode.load()==4){
  if(casualUI())return 0;
  const char* label=state==1?"Waiting for partner":state==2?"Partner's turn":"Checking table";
  snprintf(text,capacity,"@FC_POOL@TTWVR  |  %s\nB: leave table",label);return 1;
 }
 if(canSpotWhite&&!casualUI()){
  snprintf(text,capacity,"@FC_POOL@BALL IN HAND\nPlace the white on the cloth or press A to spot it");return 1;
 }
 if(plannerVisible.load()||casualUI())return 0;
 const auto shortAt=guideShortAt.load();
 if(shortAt&&now>=shortAt&&now-shortAt>=450){
  snprintf(text,capacity,"@FC_POOL@OUT OF REACH\nSlide the tip closer to the white");return 1;
 }
 const auto blocked=guideBlockedAt.load();
 if(blocked&&now>=blocked&&now-blocked>=450){
  snprintf(text,capacity,"@FC_POOL@CUE BLOCKED\nLift the tip clear of the rail or felt");return 1;
 }
 if(scoreboardRef&&!tour::away&&!tour::other)return 0;
 const char* turn=st==2?(tour::other?"Rival's turn":"Sunny's turn"):st==3?"Player 2's turn":st==4?"Player 1's turn":"Your turn";
 const int stance=pool_player_pose::phase.load();
 const char* cue=!cueInHand.load()?"Equip a Pool Cue, then draw and hold it with your right grip":
  stance==pool_player_pose::Locked?"Line locked. Slide your right hand to shoot":
  stance==pool_player_pose::Aim?(pool_options::values[pool_options::Easy]?"Squeeze and release right trigger to shoot":
     pool_options::values[pool_options::FrontLock]?"Stroke freely or squeeze left fully to lock":"Stroke freely or tap right trigger to lock"):
  "Rest your bridge hand and lightly hold left trigger";
 const char* back=stance==pool_player_pose::Locked?"unlock aim":stance==pool_player_pose::Aim?"leave stance":"leave pool";
 snprintf(text,capacity,"@FC_POOL@POOL | %s | %s\n%s\nB: %s",matchMode==2?(tour::other?"Table Tour":"Sunny Smiles"):matchMode==4?"Two players":matchMode==3?"Trick shots":"Practice",turn,cue,back);return 1;
}
extern "C" __declspec(dllexport) bool __cdecl FC_PoolSettings(unsigned command,int row,int direction,fc_settings::View* out,unsigned size){
 if(!ready||!fc_feature_client::enabled("Pool"))return false;
 if(command==fc_settings::DeviceRead&&!out)return pool_options::generation!=0;
 return pool_options::view(command,row,direction,out,size);
}
extern "C" __declspec(dllexport) bool __cdecl FC_PoolActive(){return GetTickCount64()<liveUntil.load();}
// Poll once on XR sync. Only a current event may wait for the host to
// release a controller. Discard on focus loss, UI, expiry or mode change.
extern "C" __declspec(dllexport) unsigned __cdecl FC_PoolFeedbackForHands(unsigned busy,unsigned focused){
 const bool eligible=focused&&pool_options::values[pool_options::Feedback].load()&&
     poolGameplay.load()&&!casualUI();
 return pool_feedback::drain(pool_feedback::pending,pool_feedback::field,GetTickCount64(),
                             eligible,FC_PoolActive(),busy,pool_player_pose::phase.load()==pool_player_pose::Locked);
}
extern "C" __declspec(dllexport) unsigned __cdecl FC_PoolFeedback(){
 return FC_PoolFeedbackForHands(0,1);
}
extern "C" __declspec(dllexport) unsigned __cdecl FC_PoolInput(const char* name,int hand,int kind,float x,float y){
 if(!name||hand<0||hand>1)return 0;bool active=(kind&8)!=0;
 if(!strcmp(name,"pool_pose")){
  std::lock_guard<std::mutex> lock(mutex);
  auto& h=hands[hand];
  const auto sampled=GetTickCount64();
  if(h.poseValid&&(!active||poolcue::expiredPair(sampled,h.poseTime))){
   ++h.poseEpoch;
   if(pool_player_pose::bridgeHeld.load()||wasPressed[0][1]){
    pool_player_pose::waitForRelease=true;
    pool_player_pose::lockClick=false;
    easyStroke.cancel();releasePace=0;
   }
  }
  h.poseValid=active;h.poseTime=sampled;
  return 0;
 }
 if(hand==0&&active&&!strcmp(name,"thumbstick"))table_lean::onLeftStick(x,y);
 int control=!strcmp(name,"squeeze")?0:!strcmp(name,"trigger")?1:!strcmp(name,"primary_click")?2:!strcmp(name,"secondary_click")?3:!strcmp(name,"thumbstick_click")?4:!strcmp(name,"menu_click")?5:-1;
 if(control<0)return 0;
 std::lock_guard<std::mutex> lock(mutex);auto& h=hands[hand];
 if(control==0){h.active=active;h.time=GetTickCount64();}
 if(control==0)h.grip=active?x:0;if(control==1)h.trigger=active?x:0;if(control==2)h.a=active&&x>.5f;
 const int mode=pool_player_pose::phase.load();
 const bool inPool=FC_PoolActive()&&poolGameplay.load()&&!casualUI();
 const bool capClick=!inPool&&control==1&&hand==0&&cue_power::capNear.load()&&poolGameplay.load()&&!casualUI();
 const bool eligible=capClick||inPool&&((hand==1&&control==2&&canSpotWhite)||(hand==1&&control==3)||
  (hand==0&&control==0&&pool_player_pose::captureSqueeze.load())||
  (hand==1&&control==4&&pool_player_pose::bridgeHeld&&mode==pool_player_pose::Aim&&!pool_options::values[pool_options::Easy])||
  (hand==0&&control==1&&(mode!=pool_player_pose::Free||pool_player_pose::stanceReady.load()))||
  (hand==1&&control==1&&mode!=pool_player_pose::Free));
 const bool pressed=active&&x>.15f;auto& d=drain[hand][control];auto& previous=wasPressed[hand][control];
 // Only presses which start in this mode are owned. Drain them through release,
 // even if the shot, stance or match ends while the button is still down.
 const bool own=eligible&&(!pressed||!previous||d);
 if(control==1&&hand==0){
  if(capClick&&own&&pressed&&x>.58f&&h.poseValid&&GetTickCount64()-h.poseTime<165){
   const auto tick=GetTickCount64();
   cue_power::capSeen=tick;
   if(!cue_power::capDown.load())cue_power::capDown=tick;
  }else cue_power::capDown=0;
 }
 if(own&&pressed){
  if(!previous){
   if(hand==1&&control==2&&canSpotWhite)spotWhiteRequested=true;
   if(hand==1&&control==3)poolBack=true;
   if(hand==1&&(control==1||control==4)&&mode==pool_player_pose::Aim&&!pool_options::values[pool_options::Easy])pool_player_pose::lockClick=true;
  }
  d=true;
 }
 if(hand==0&&control==1){
  // Observe a held trigger even when its initial press belonged to TTR.
  // The input drain above still only takes ownership on a new eligible press.
  // Keep an already-held bridge through one late frame without taking
  // ownership of any new press. Actual releases always clear it.
  const bool holding=mode!=pool_player_pose::Free&&pool_player_pose::bridgeHeld.load()&&
                     previous&&poolGameplay.load()&&!casualUI()&&liveUntil.load();
  pool_player_pose::bridgeHeld=pressed&&(inPool||holding);
  // A light pull still steers. A full pull can lock in one motion, but
  // only if this press belongs to the active table and this shot.
  const bool front=own&&pressed&&mode!=pool_player_pose::Locked&&
      pool_options::values[pool_options::FrontLock]&&!pool_options::values[pool_options::Easy];
  if(frontSqueeze.sample(active?x:0.f,front))pool_player_pose::lockClick=true;
  if(!pressed){
   pool_player_pose::lockClick=false;
   if(previous)h.triggerReleases=++leftTriggerRelease;
   if(active)pool_player_pose::waitForRelease=false;
   else if(previous)pool_player_pose::waitForRelease=true;
  }
  if(!pool_player_pose::bridgeHeld){easyStroke.cancel();releasePace=0;}
 }
 if(hand==1&&control==1){
  const auto pace=easyStroke.sample(x,GetTickCount64(),active&&inPool&&
      pool_player_pose::bridgeHeld&&pool_player_pose::shaftSupported&&mode==pool_player_pose::Aim&&pool_options::values[pool_options::Easy]);
  if(pace>0&&!poolBack.load()){releasePace=pace;releaseAt=GetTickCount64();}
 }
 if(control==3)h.b=d&&pressed;
 bool block=own||d;if(!pressed)d=false;previous=pressed;
 // Keep only a drawn, equipped table cue through right squeeze release.
 // No gesture can equip an item here. Menus retain their usual ownership.
 if(active&&hand==1&&control==0&&cue_power::holdRight.load()&&!block)return 2;
 return block?1:0;
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Query(const NVSE* n,PluginInfo* i){i->infoVersion=1;i->name="FilthyCasualPool";i->version=1;return !n->isEditor&&n->runtime==0x040020D0;}
static bool setUp(const NVSE* n){
 if(!build_adapter::headsetLoaded())return true;
 file=_fsopen((std::string(n->runtimeDirectory())+"FilthyCasualPool.log").c_str(),"w",_SH_DENYNO);
 scripts=static_cast<Scripts*>(n->queryInterface(6));arrays=static_cast<Arrays*>(n->queryInterface(5));auto events=static_cast<Events*>(n->queryInterface(8));auto msgs=static_cast<Messaging*>(n->queryInterface(2));
 pool_options::load(n->runtimeDirectory());
 auto ttr=GetModuleHandleW(L"TTWVR.dll");
 const auto build=build_adapter::identifyTTWVR(ttr);
#ifdef FC_SALOON_BUILD
 if(!build_adapter::fieldBuild(build)||!pete::knownGame())return false;
#endif
 if(build_adapter::fieldBuild(build)&&!build_adapter::enableInventory120(ttr))return false;
 if(!scripts||!arrays||!events||!msgs||(build!=build_adapter::TtrBuild::V117&&!build_adapter::fieldBuild(build)))return false;
 if(!enablePoolInput()){log("Standalone pool input discovery failed");return false;}
 char dir[MAX_PATH]{};GetEnvironmentVariableA("SEATED_TEST_DIR",dir,MAX_PATH);testDir=dir;
 if(!events->reg("FC:PoolPhysics",0,nullptr,6)||!events->listen("FC:PoolPhysics",pool_match::solve))return false;
 for(auto name:{"FC:PoolFrame","FC:PoolDraw","FC:PoolClose","FC:PoolSuspend","FC:PoolCheck","FC:PoolRelease","FC:PoolCandidate","FC:PoolEquipmentCheck"}){
  if(!events->reg(name,0,nullptr,6))return false;
  auto fn=!strcmp(name,"FC:PoolClose")?recordClose:!strcmp(name,"FC:PoolFrame")?update:!strcmp(name,"FC:PoolDraw")?draw:!strcmp(name,"FC:PoolCheck")?check:!strcmp(name,"FC:PoolRelease")?releaseSunny:!strcmp(name,"FC:PoolCandidate")?candidate:!strcmp(name,"FC:PoolEquipmentCheck")?equipmentCheck:suspend;
  if(!events->listen(name,fn))return false;
 }
 log("Pool bridge loaded; native camera untouched");return msgs->listen(n->getPluginHandle(),"NVSE",message);
}
extern "C" __declspec(dllexport) bool __cdecl NVSEPlugin_Load(const NVSE* n){setUp(n);return true;} // never refuse: see build_adapter.hpp

extern "C" __declspec(dllexport) bool __cdecl FC_NativePoseOwner(){return native_pose_dispatch::original!=nullptr;}
extern "C" __declspec(dllexport) bool __cdecl FC_NativePoseSubscribe(native_pose_dispatch::Callback before,native_pose_dispatch::Completed after){return native_pose_dispatch::local(before,after);}

extern "C" __declspec(dllexport) unsigned __cdecl FC_FeatureGateVersion(){return 1;}
