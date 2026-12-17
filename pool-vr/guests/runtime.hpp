#pragma once
// Private table state. Never keep the event's array or a scene node between frames.
// Existing scripts own the referee, ball placement, scoring, saves and cleanup.
namespace league {
enum Person {Pete,Chet,Sunny,People};
constexpr unsigned ids[People]={0x104C80,0x104C79,0x104E85};
constexpr int VersusPete=13,VersusChet=14,Watch=15;
struct Seat {Form* actor=nullptr;Form* travel=nullptr;Form* marker=nullptr;float nextLook=0;bool watching=false;};
struct Approach {
    rail::Memory blocked{};
    rail::Passage path{};
    unsigned detours=0;
    int pathShot=-1;
    float noMotion=0,age=0;
};
Approach regular{};
struct Rack : Approach {
    int mode=0,shooter=-1,lastShot=-1,contact=-1,turn=-1,returning=-1;
    unsigned gen=0,seen=0;
    bool arrived=false,ended=false;
    float begin=0,release=0,lastSpeech=-30,quietUntil=0,nextSample=0;
    int lines[4]{},spoken=0,total=0;float nextCheck=0;
    Seat seats[People]{};
    float handChanged=0,stoppedAt=0;
    scene::Vec handPoint{};
    bool waitForHand=false;
    bool includes(int i)const{return mode==Watch?i==Sunny||i==Pete:
        mode==VersusPete?i==Pete:mode==VersusChet&&i==Chet;}
    int who(bool turnFlag)const {
        if(!turnFlag)return mode==Watch?Pete:-1;
        return mode==Watch?Sunny:mode==VersusChet?Chet:Pete;
    }
} rack;
int next=0,arming=0;
ULONGLONG armedAt=0;
bool available=false;
Script *lease=nullptr,*say=nullptr,*remember=nullptr,*note=nullptr,*activeFlag=nullptr,*drive=nullptr,*lights=nullptr,*support=nullptr,*attachNames=nullptr;
Seat roster[People]{};
Form* banter[27]{};
std::future<nine::Plan> pending;
unsigned planningGen=0;
int planningShot=-1;

bool isGuest(int i){return available&&i>=VersusPete&&i<=Watch;}
void event(const char* tag,int id=0,double value=0){
    log("Saloon: %s t=%.2f id=%d val=%.3f shots=%d turn=%d",tag,rack.age,id,value,rack.lastShot,rack.turn);
    if(testDir.empty()||rack.seen++>450)return;
    LARGE_INTEGER now{};QueryPerformanceCounter(&now);
    std::ofstream f(testDir+"\\guest-events.csv",std::ios::app);
    f<<now.QuadPart<<','<<tag<<','<<id<<','<<value<<','<<rack.age<<','<<rack.lastShot<<','<<rack.turn<<'\n';
}
void initialize(Script* load,bool supported){
    if(!supported){log("Saloon seats require TTR 1.2");return;}
    auto resolve=[](const char* expr)->Form*{
        auto e=call(compile(expr,true));
        return e.type==2?e.value.form:nullptr;
    };
    auto udf=[&](const char* name)->Script*{
        auto e=call(load,name);
        return e.type==2?reinterpret_cast<Script*>(e.value.form):nullptr;
    };
    for(int i=0;i<People;++i){
        char expr[128];
        sprintf_s(expr,"GetFormFromMod \"FCSaloonNine.esp\" \"%06X\"",0x800+i);
        auto travel=resolve(expr);
        if(!travel){log("Saloon package %d unavailable",i);return;}
        auto actor=workshop_native::lookup(ids[i]);
        if(!actor||actor->id!=ids[i]||actor->type!=0x3B){log("Saloon actor %d unavailable type=%d",i,actor?actor->type:-1);return;}
        roster[i]={actor,travel};
    }
    for(int i=0;i<9;i++){
        char expr[128];
        sprintf_s(expr,"GetFormFromMod \"FCEasyPeasy.esp\" \"%06X\"",0x800+2*i+(i>=4?8:0));
        banter[i]=resolve(expr);
    }
    for(int i=0;i<17;i++){
        char expr[128];
        sprintf_s(expr,"GetFormFromMod \"FCSaloonNine.esp\" \"%06X\"",0x820+2*i);
        banter[9+i]=resolve(expr);
        if(!banter[9+i]){log("Saloon topic %d unavailable",i);return;}
    }
    // Pete's ordinary "Yup" has no result script. Use the game's own topic.
    banter[26]=workshop_native::lookup(0x15D3DB);
    lights=udf("FilthyCasualPool/GuestLight.txt");
    attachNames=compile(R"(ref board
begin function {board}
    SetFunctionValue (AttachModel board 3 "FilthyCasualPool\SaloonNames.nif")
end)");
    support=compile(R"(float x
float y
float z
float bottom
begin function {x,y,z}
    let bottom := z - 20
    let z += 70
    SetFunctionValue (GetP2PRayCastRange x y z x y bottom 6)
end)");
    lease=udf("FilthyCasualPool/GuestSeat.txt");
    note=udf("FilthyCasualPool/GuestNotice.txt");
    remember=udf("FilthyCasualPool/GuestTurn.txt");
    say=udf("FilthyCasualPool/GuestSay.txt");
    drive=udf("FilthyCasualPool/SunnyTick.txt");
    activeFlag=compile("begin function {}\nPlayerRef.AuxVarSetFlt \"*_FC_SaloonSeats\" 1\nend");
    available=lease&&note&&remember&&say&&drive&&activeFlag&&lights&&support;
    pool_options::seats=available;
    log("Saloon seats: %d seat=%d notice=%d cue=%d voice=%d motion=%d robot=%d",available,!!lease,!!note,!!remember,!!say,!!drive,!!banter[0]);
}
void reset(bool entering){
    rack={};regular={};next=arming=0;pool_options::guest=0;
    if(!entering||!available)return;
    call(activeFlag);
    call(lights,0);
    for(const auto& s:roster)call(lease,s.actor,s.travel,0,0);
}
// Seconds in each rendered .ogg, in stable local key order. All speech goes
// through Say so the engine owns timing, spatial audio, and native LIP playback.
constexpr float length[]={
    2.05f,3.22f,6.78f,2.82f,1.85f,3.39f,2.05f,2.63f,2.7f,
    1.991f,1.744f,2.086f,2.076f,1.843f,1.806f,3.173f,.933f,1.37f,1.382f,1.147f,
    3.321f,3.291f,1.693f,2.073f,1.532f,1.119f,1.f
};
static_assert(std::size(length)==std::size(banter));
bool speak(int key){
    if(key<0||key>=int(std::size(banter))||!banter[key]||rack.age<rack.quietUntil)return false;
    int person=key<9||key==26?Pete:key<20?Sunny:Chet;
    if(!rack.includes(person))return false;
    auto ok=call(say,rack.seats[person].actor,banter[key]);
    if(ok.type!=1||!ok.value.number)return false;
    rack.quietUntil=rack.age+length[key]+.17f;
    rack.lastSpeech=rack.age;
    event("line",person,key);
    return true;
}
void exchange(std::initializer_list<int> keys){
    rack.spoken=rack.total=0;
    for(int key:keys)if(banter[key]&&rack.total<4)rack.lines[rack.total++]=key;
}
void banterForTurn(int shots,int previous,int turn){
    if(rack.mode==Watch){
        if(!banter[0]){
            if(shots==0)exchange({26,9});
            if(shots==3&&previous==turn)exchange({17});
            return;
        }
        switch(shots){
            case 0:exchange({0,9});break;           // Back / I'll break
            case 1:exchange({4,10});break;          // Break / a good start
            case 2:exchange({11,1,12});break;       // 40 percent
            case 3:exchange({13,5});break;          // Angles / calculating
            case 4:exchange({14,2,15});break;       // The Strip
            case 5:exchange({3,16});break;          // Shiny / laugh
            default:
                if(shots>7&&turn==0&&turn==previous&&rack.age-rack.lastSpeech>45)exchange({17});
                break;
        }
    }else if(rack.mode==VersusChet){
        if(!shots)exchange({20});
        else if(shots==2)exchange({21});
        else if(shots==5)exchange({22});
        else if(shots==9&&turn==0)exchange({24});
    }else if(!shots)exchange({banter[0]?0:26});
    else if(banter[0]){
        if(shots==2)exchange({1});
        else if(shots==4)exchange({5});
        else if(shots==6)exchange({2});
        else if(shots==8)exchange({3});
    }
}
void runLines(){
    if(rack.spoken==rack.total||rack.age<rack.quietUntil)return;
    // A missing topic or a busy speaker never holds up play.
    if(speak(rack.lines[rack.spoken]))rack.release=std::max(rack.release,rack.quietUntil-.18f);
    rack.spoken++;
}
void close(void* a){
    if(!rack.mode)return;
    bool win=num(a,"finished")!=0;
    int winner=win?rack.who(num(a,"winner")!=0):-1;
    rack.lastShot=int(num(a,"shots"));
    event(win?"finish":"cancel",winner,rack.mode);
    if(win){
        call(note,winner==Sunny?4:winner==Pete?5:winner==Chet?6:7);
        if(rack.includes(Pete)&&banter[0])speak(winner==Pete?7:8);
        else if(rack.mode==Watch)speak(18);
        else if(rack.mode==VersusChet)speak(winner==Chet?23:25);
    }
    for(int i=0;i<People;i++)if(rack.includes(i)){
        auto s=rack.seats[i];
        if(s.marker)call(lease,s.actor,s.travel,0,0);
    }
    call(lights,0);
    rack={};pool_options::guest=0;
}
void stop(void* a,int reason){
    if(!rack.ended){event("declined",reason);call(note,reason);}
    rack.ended=true;set(a,"vrEnd",1);
}
Approach& approach(){return rack.mode?static_cast<Approach&>(rack):regular;}
float bodyMargin(void* a){
    if(rack.mode&&rack.shooter==Pete&&banter[0])return 28.f;
    if(auto opp=form(a,"opponentRef");opp&&opp->id==0x104C80&&banter[0])return 28.f;
    return 22.f;
}
rail::TableBox tableBox(void* a){
    auto root=scene::root(form(a,"table"));
    if(!root)return {};
    auto t=scene::world(root);
    float yaw=std::atan2(t.r[0][1],t.r[0][0]);
    return {{t.p.x,t.p.y},std::cos(yaw),std::sin(yaw),t.scale,bodyMargin(a)};
}
bool hasFloor(rail::Pt p,float whiteZ){
    // JIP range is measured from impact to segment endpoint. End the
    // downward check 20 game units beneath this table's measured floor.
    auto bits=[](float x){unsigned b;memcpy(&b,&x,4);return b;};
    auto r=call(support,bits(p.x),bits(p.y),bits(whiteZ-57.57f));
    return r.type==1&&std::abs(r.value.number-20.)<1.8;
}
bool replan(void* a,float dt){
    auto& step=approach();
    if(!rack.mode)step.age+=dt;
    if(step.pathShot!=int(num(a,"shots"))){
        step.pathShot=int(num(a,"shots"));step.path={};step.detours=0;step.noMotion=0;
    }
    if(num(a,"actorPositioned")&&!num(a,"actorStarted")&&!num(a,"actorMove")){
        auto root=scene::root(form(a,"opponentRef"));
        if(!root)return true;
        auto p=scene::world(root).p;
        float clearance=std::abs(float(num(a,"actorCueZ"))-p.z-56.f);
        rail::Pt dest{float(num(a,"actorX")),float(num(a,"actorY"))};
        float distance=std::hypot(dest.x-p.x,dest.y-p.y);
        auto resetMark=[&]{
            for(auto key:{"actorAligned","actorSettled","actorIdleChosen","actorSettleTime",
                         "actorAlignmentOK","nearMarkerTime","routeStall"})set(a,key,0);
            step.noMotion=0;
        };
        auto travel=[&](rail::Pt q){
            resetMark();
            set(a,"actorX",q.x);set(a,"actorY",q.y);set(a,"actorMove",1);
            if(rack.mode)event("detour",step.path.leg,q.y);
            else log("Saloon: Sunny via %.1f %.1f",q.x,q.y);
        };
        if(step.path.leg&&(distance<32.f||num(a,"actorSettled"))){
            step.path.leg=step.path.leg==1?2:0;
            travel(step.path.leg?step.path.across:step.path.goal);
            return false;
        }
        step.noMotion=clearance>1.35f&&distance<48.f?step.noMotion+dt:0.f;
        if(step.noMotion>.48f||num(a,"routeStall")>2.35){
            auto floor=[&](rail::Pt q){return hasFloor(q,float(num(a,"actorCueZ")));};
            if(step.detours<2&&distance>80&&
               rail::around(step.path,{p.x,p.y},step.path.leg?step.path.goal:dest,step.detours,floor,tableBox(a))){
                ++step.detours;
                travel(step.path.corner);
                return false;
            }
            step.path={};
            step.blocked.block({p.x,p.y},step.age,41.f);
            step.blocked.block(dest,step.age,24.f);
            resetMark();set(a,"actorPositioned",0);
            if(rack.mode)event("replan",rack.shooter,clearance);
            else log("Saloon: replan Sunny stance, height %.2f",clearance);
            return true;
        }
    }
    return false;
}
bool stance(void* a,scene::Vec& mark,scene::Vec white,scene::Vec axis,float reach){
    auto& step=approach();
    step.path={};
    auto floor=[&](rail::Pt p){return hasFloor(p,white.z);};
    rail::Pt p{};
    if(!rail::choose(p,{white.x,white.y},{axis.x,axis.y},reach,
                   std::clamp(float(num(a,"actorApproachExtra")),0.f,20.f),step.blocked,step.age,floor,tableBox(a))){
        if(rack.mode){
            event("no-footing",rack.shooter,reach);
            stop(a,10);
        }else{
            call(note,10);set(a,"vrEnd",1);
        }
        return false;
    }
    if(testDir.size())log("Saloon: support at %.1f %.1f, original %.1f %.1f",p.x,p.y,mark.x,mark.y);
    mark.x=p.x;mark.y=p.y;
    return true;
}
void startRack(void* a){
    if(!arming||rack.mode)return;
    const int invitation=arming;
    arming=0;
    if(num(a,"mode")!=4||num(a,"rules")!=1||num(a,"shots")||GetTickCount64()-armedAt>5000)return;
    rack={};rack.mode=invitation;rack.gen=unsigned(num(a,"generation"));
    pool_options::guest=rack.mode;
    if(attachNames&&scoreboardRef){
        auto root=scene::root(scoreboardRef);
        if(root&&!scene::find(root,"FCEP_SaloonNames"))call(attachNames,scoreboardRef);
    }
    pool_chalkboard::guestRack(invitation,banter[0]!=nullptr);
    event("start",invitation);
    call(lights,1);
    for(int i=0;i<People;i++)if(rack.includes(i)){
        auto& s=rack.seats[i];
        s=roster[i];
        if(pooladapter::backupPackage(s.actor)){stop(a,9);return;}
        auto marker=call(lease,s.actor,s.travel,1,i==Sunny?1:0);
        if(marker.type!=2||!marker.value.form){stop(a,9);return;}
        s.marker=marker.value.form;
    }
    // Always let the NPC break in a human challenge. The visitor can watch
    // before choosing a cue. Watch mode starts with Sunny at the table.
    set(a,"turn",1);
    set(a,"settled",1); // the private closing notice names the actual winner
    call(note,invitation-12);
}
void clearStroke(void* a){
    for(auto name:{"aiPlanned","aiWait","actorMove","actorStarted","actorReady","actorFollow",
          "actorIdleChosen","actorSettled","actorPositioned","actorAligned","actorHitDone",
          "actorGapValid","actorOwnIdle","actorClockWait","actorSettleTime","actorAimTime",
          "actorMisses","actorRetryRequested","actorStanceRetries","actorApproachExtra",
          "actorClockStall","actorAlignmentOK","alignFails","routeStall","nearMarkerTime"})
        set(a,name,0);
}
bool arrived(void* a){
    auto table=scene::cell(form(a,"table"));
    bool readyToPlay=table!=nullptr;
    for(int i=0;i<People;i++)if(rack.includes(i)){
        auto& s=rack.seats[i];
        auto root=scene::root(s.actor);
        if(rack.age<1.2f&&root&&scene::cell(s.actor)==table)call(lease,s.actor,s.travel,4,0);
        if(!testDir.empty()&&rack.age>=rack.nextSample){
            auto p=root?scene::world(root).p:scene::Vec{};
            std::ofstream trace(testDir+"\\guest-pose.csv",std::ios::app);
            LARGE_INTEGER now{};QueryPerformanceCounter(&now);
            trace<<now.QuadPart<<','<<rack.age<<','<<i<<','<<(scene::cell(s.actor)==table)<<','<<p.x<<','<<p.y<<','<<p.z;
            auto head=root?scene::find(root,"Bip01 Head"):nullptr;
            auto h=head?scene::world(head).p:scene::Vec{};
            auto eyes=i==Pete&&root?scene::find(root,"FCEP_Gaze"):nullptr;
            auto face=eyes?scene::world(eyes).p:h;
            auto dir=root?scene::rotate(scene::world(root),{0,1,0}):scene::Vec{};
            if(eyes)dir=scene::rotate(scene::world(eyes),{0,1,0});
            trace<<','<<h.x<<','<<h.y<<','<<h.z<<','<<face.x<<','<<face.y<<','<<face.z
                 <<','<<dir.x<<','<<dir.y<<','<<dir.z<<'\n';
        }
        if(!root||scene::cell(s.actor)!=table)readyToPlay=false;
        else if(!rack.arrived&&scene::root(s.marker)&&scene::distance(scene::world(root).p,scene::world(scene::root(s.marker)).p)>26)readyToPlay=false;
    }
    if(rack.age>=rack.nextSample)rack.nextSample=rack.age+.12f;
    if(!readyToPlay){
        if(rack.arrived||rack.age>60)stop(a,10);
        return false;
    }
    if(!rack.arrived){
        if(rack.age<2)return false;
        rack.arrived=true;rack.release=rack.age+2.9f;
        event("arrived",rack.mode);
        rack.quietUntil=rack.age+.64f;
    }
    return true;
}
void plan(void* a,void* balls){
    int shots=int(num(a,"shots")),low=int(num(a,"lowest"));
    poolplan::Table board{};
    for(int i=0;i<10;i++){
        auto b=arrayIndex(balls,i);if(!b){stop(a,10);return;}
        board[i]={{at(b,0),at(b,1)},{},at(b,4)!=0};
    }
    if(num(a,"inhand")){
        auto p=nine::spot(board,low);
        if(!validBallPlacement(balls,0,float(p.x),float(p.y))){
            for(int i=0;i<100;++i){
                p={100.+(i%10)*80.,70.+(i/10)*40.};
                if(validBallPlacement(balls,0,float(p.x),float(p.y)))break;
            }
        }
        if(validBallPlacement(balls,0,float(p.x),float(p.y))){
            set(a,"vrBallX",p.x);set(a,"vrBallY",p.y);set(a,"vrPlace",1);
            event("spot",low);
        }
        return;
    }
    if(!board[0].live||low<1||low>9||!board[low].live)return;
    if(!pending.valid()){
        planningGen=rack.gen;planningShot=shots;
        int seat=rack.shooter,skill=rackSkill;
        pending=std::async(std::launch::async,[board,low,shots,seat,skill]{return nine::decide(board,low,shots,seat,skill);});
        return;
    }
    if(pending.wait_for(std::chrono::seconds(0))!=std::future_status::ready)return;
    auto choice=pending.get();
    if(planningGen!=rack.gen||planningShot!=shots)return;
    if(!choice.valid()){stop(a,10);return;}
    set(a,"nx",choice.direction.x);set(a,"ny",choice.direction.y);
    set(a,"aiSpeed",choice.pace);set(a,"aiTargetBall",low);set(a,"aiPlanned",1);
    event("plan",low,choice.pocket);
    if(rack.shooter==Pete&&low==9&&choice.pocket>=0&&choice.pocket%3!=1)
        speak(6);
}
// Runs inside the standard local nine-ball frame, before its normal shot test.
// Only the referee advances the ball coordinates, shot count, turn and winner.
void frame(void* a,unsigned arrayId,void* balls){
    if(!rack.mode||rack.ended||num(a,"equipmentPause"))return;
    if(rack.gen!=unsigned(num(a,"generation"))||num(a,"mode")!=4||num(a,"rules")!=1){stop(a,9);return;}
    float dt=std::clamp(float(num(a,"dt")),0.f,.067f);
    rack.age+=dt;
    if(!arrived(a))return;
    int shots=int(num(a,"shots")),turn=int(num(a,"turn"));
    if(rack.age>=rack.nextCheck){
        rack.nextCheck=rack.age+.45f;
        for(int i=0;i<People;i++)if(rack.includes(i)){
            auto& s=rack.seats[i];
            auto ok=call(lease,s.actor,s.travel,3,0);
            if(ok.type!=1||!ok.value.number){stop(a,9);return;}
            if(!s.watching&&rack.age>=s.nextLook&&!(rack.shooter==i&&num(a,"aiPlanned"))){
                auto face=call(lease,s.actor,s.travel,5,i==Sunny?1:0);
                s.watching=face.type==1&&face.value.number;
                s.nextLook=rack.age+.3f;
            }
        }
    }
    if(num(a,"actorFollow")>.03&&num(a,"actorHitDone"))return;
    if(num(a,"actorHitDone")&&shots>rack.lastShot)clearStroke(a);
    if(num(a,"moving")||num(a,"shotPending")||num(a,"finished"))return;
    if(rack.lastShot!=shots){
        if(rack.shooter>=0&&rack.shooter!=rack.who(turn!=0)){
            // Let a shooter finish their line at the rail before walking away.
            rack.returning=rack.shooter;
        }
        clearStroke(a);
        int previous=rack.turn;
        rack.turn=turn;rack.shooter=rack.who(turn!=0);rack.lastShot=shots;
        rack.begin=rack.age;rack.noMotion=0;rack.blocked={};
        event("turn",rack.shooter,num(a,"lowest"));
        if(shots)rack.release=rack.age+.44f;
        banterForTurn(shots,previous,turn);
        if(rack.shooter<0){call(note,8);return;}
        auto s=rack.seats[rack.shooter];
        setForm(a,"opponentRef",s.actor);setForm(a,"actorMarker",s.marker);
        setForm(a,"actorPackage",s.travel);setForm(a,"actorIdle",idleBank[0]);
    }
    runLines();
    if(rack.spoken<rack.total||rack.age<rack.release)return;
    if(rack.returning>=0){
        auto& s=rack.seats[rack.returning];
        s.watching=false;s.nextLook=rack.age+.5f;
        call(lease,s.actor,s.travel,2,rack.returning==Sunny?1:0);
        rack.returning=-1;
    }
    if(rack.shooter<0)return;
    if(rack.waitForHand){
        auto root=scene::root(rack.seats[rack.shooter].actor);
        auto hand=root?scene::find(root,"Bip01 R Hand"):nullptr;
        // Stopping the idle itself publishes a new hand once. Ignore
        // that transition and require movement after the blend settles.
        if(!hand)return;
        if(rack.age-rack.stoppedAt<.25f){rack.handPoint=scene::world(hand).p;return;}
        if(scene::distance(scene::world(hand).p,rack.handPoint)<.25f)return;
        rack.waitForHand=false;
        rack.release=rack.age;
        set(a,"aiWait",0);
        event("resumed",rack.shooter);
    }
    if(rack.age-rack.release>44){stop(a,10);return;}
    if(!num(a,"aiPlanned")){plan(a,balls);return;}
    set(a,"aiWait",num(a,"aiWait")+dt);
    if(replan(a,dt))return;
    bool started=num(a,"actorStarted")!=0;
    call(drive,arrayId);
    if(!started&&num(a,"actorStarted")){
        call(remember,rack.seats[rack.shooter].actor,form(a,"actorIdle"));
        event("stance",rack.shooter,num(a,"actorGridD"));
    }
}
// FNV may keep advancing the idle clock while the off-screen skeleton is
// culled. Never infer a hit from that clock. Let the owned idle stop, wait
// for the hand to resume real motion and re-address the unchanged white.
bool lostPose(void* a,unsigned arrayId,Form* actor,float time,float prior){
    if(rack.shooter<0||num(a,"actorHitDone")||num(a,"moving")||num(a,"shotPending"))return false;
    auto root=scene::root(actor);
    auto hand=root?scene::find(root,"Bip01 R Hand"):nullptr;
    if(!hand)return false;
    auto pos=scene::world(hand).p;
    if(!prior||scene::distance(pos,rack.handPoint)>.02f){
        rack.handPoint=pos;rack.handChanged=time;
    }
    if(time<=5.1f||time-rack.handChanged<.48f)return false;
    auto misses=num(a,"actorMisses"),extra=num(a,"actorApproachExtra");
    set(a,"actorRetryRequested",1);set(a,"actorReady",0);set(a,"actorGapValid",0);
    call(drive,arrayId);
    set(a,"actorMisses",misses);set(a,"actorApproachExtra",extra);
    set(a,"actorClockWait",0);set(a,"actorClockStall",0);
    rack.stoppedAt=rack.age;
    rack.waitForHand=true;
    event("unseen",rack.shooter,time-rack.handChanged);
    call(note,11);
    return true;
}
void contact(void* a){
    if(!rack.mode||rack.ended||rack.shooter<0||rack.contact==rack.lastShot||!num(a,"actorContact")||
       !num(a,"actorReady")||num(a,"actorHitDone")||num(a,"shotPending")||num(a,"moving")||
       num(a,"equipmentPause")||num(a,"vrEnd")||num(a,"inhand")||num(a,"shots")!=rack.lastShot)return;
    set(a,"vrNX",num(a,"nx"));set(a,"vrNY",num(a,"ny"));
    set(a,"vrShot",num(a,"aiSpeed"));set(a,"actorHitDone",1);
    rack.contact=rack.lastShot;
    event("hit",rack.shooter,num(a,"actorAimTime"));
}
}
