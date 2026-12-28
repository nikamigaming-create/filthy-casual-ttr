#pragma once
// Runs after the verified host has published the equipped weapon. Read the
// actor tree afresh. Neither the mesh nor the save retains a pointer.
namespace cue_power {
    Script *playing=nullptr,*protect=nullptr,*restore=nullptr;
    std::atomic<bool> holdRight{false};
    bool guarded=false,activeLast=false;
    unsigned pinned=0,drawnId=0;
    int geometry=0;
    bool hot=false,pulse=false,guide=false;

    fc_prize::Slide slide;
    fc_prize::Stroke stage;
    bool telescope=false;
    // Owned only while a prize is fully out and the palm is beside the cap.
    // A finger already on the trigger is not a new press.
    std::atomic<bool> capNear{false};
    std::atomic<ULONGLONG> capDown{0},capSeen{0};
    ULONGLONG settleAt=0;
    unsigned latchMask=0,lastPulse=0;
    bool waitingStow=false;
    float capGap=-1;
    scene::Vec capLocation{};
    Script* pocket=nullptr;
    void stopSlide(){
        slide.reset();
        stage={};telescope=false;capNear=false;capSeen=0;capDown=0;
        capGap=-1;latchMask=lastPulse=0;waitingStow=false;
    }
    void click(unsigned code){
        if(pool_options::values[pool_options::Feedback])pool_feedback::field.set(1,code,GetTickCount64());
    }
    // Supply the actual equipped form. Never find a second copy, change
    // its condition, or remove/regrant it to simulate a successful stow.
    bool holsterCue(Form* current){
        if(!current||!poolCueId(current->id))return false;
        const unsigned id=current->id;
        auto ack=call(pocket,current);
        if(ack.type!=1||ack.value.number!=1)return false;
        settleAt=GetTickCount64()+340;
        log("Cue pocketed %08X",id);
        return true;
    }
    // The host can publish the equipped mesh one pose before its next
    // weapon tick. Defer presentation only. Moving the slides in this
    // callback changes the reach the native swing solver sees on pickup.
    void firstDraw(){
        if(!loaded||!ready||telescope||!player)return;
        auto assembly=scene::find(scene::root(player),"FC_PrizeFrame");
        if(assembly&&scene::find(assembly,"FC_PrizeLive"))
            poolplan_visual::hideNode(assembly,true);
    }
    void initialize(){
        pool_player_pose::firstDraw=firstDraw;
        pocket=compile(R"(ref item
begin function {item}
if eval item && item == (player.GetEquippedObject 5) && (player.GetItemCount item) > 0
    player.SetWeaponOut 0
    player.UnequipItem item 0 1
    SetFunctionValue 1
endif
end)");
        playing=compile(R"(begin function {}
if eval player.GetDead || player.IsInCombat || (player.AuxVarGetFlt "*_FC_PoolActive") == 0
    SetFunctionValue 0
else
    SetFunctionValue 1
endif
end)");
        // Same truce as the other actors. Claim only our own transition,
        // never cancel protection supplied by another quest, mod or test.
        protect=compile(R"(begin function {}
if eval player.GetIsGhost == 0
    player.SetGhost 1
    if eval player.GetIsGhost
        player.AuxVarSetFlt "_FC_CueGuard" 1
        SetFunctionValue 1
    endif
endif
end)");
        restore=compile(R"(begin function {}
if eval (player.AuxVarGetFlt "_FC_CueGuard") == 1
    player.SetGhost 0
    player.AuxVarErase "_FC_CueGuard"
endif
end)");
    }
    bool ready(){return playing&&protect&&restore&&pocket;}
    void release(){
        if(guarded){call(restore);guarded=false;}
        holdRight=false;pinned=0;
    }
    void reset(bool afterLoad){
        // Loading a game must also unwind a guard saved in a previous session.
        if(afterLoad)call(restore);
        stopSlide();settleAt=0;
        holdRight=false;guarded=false;activeLast=false;hot=pulse=guide=false;pinned=drawnId=0;geometry=0;
    }
    bool display(Form* weapon,bool drawn,bool live,bool rack){
        geometry=0;hot=pulse=guide=false;
        capGap=-1;
        const auto now=GetTickCount64();
        auto rig=drawn&&player?scene::root(player):nullptr;
        auto leaf=rig?scene::find(rig,"PoolCue:0"):nullptr;
        auto root=leaf?scene::parent(leaf):nullptr;
        if(!root||std::strcmp(scene::name(root),"FC_PrizeFrame")){stopSlide();return true;}
        // These joints are children in our own NIF, never engine bones.
        // The attachment frame and the registered pool solver leaf don't move.
        void* layers[9]{root};
        char key[32];
        for(int j=1;j<=8;j++){
            sprintf_s(key,"FC_Slide%d",j);
            if(!(layers[j]=scene::find(root,key))){stopSlide();return true;}
        }
        auto body=scene::find(layers[2],"FC_PrizeLive");
        auto moving=scene::find(layers[2],"FC_PrizePulse");
        auto dim=scene::find(layers[2],"FC_PrizeGuide");
        if(!body||!moving){poolplan_visual::hideNode(root,false);stopSlide();return false;}
        geometry=dim?3:2;
        telescope=true;
        const bool gameplay=poolGameplay.load()&&!casualUI();
        const bool canClose=live&&gameplay&&!rack&&slide.form==weapon->id&&stage.seated&&!slide.closing;
        if(canClose){
            auto t=scene::world(root);
            capLocation=pooladapter::tracking(t.p+scene::rotate(t,{0,52.16078f,0})*t.scale);
            if(scene::find(rig,"Bip01 L Hand")){
                auto palm=pooladapter::tracking(scene::palm(rig,0));
                capGap=scene::distance(palm,capLocation);
            }
        }
        const bool closeEnough=canClose&&capGap>=0&&capGap<(capNear.load()?.135f:.103f);
        capNear=closeEnough;
        if(!closeEnough)capDown=0;
        const auto since=capDown.load();
        const bool fold=closeEnough&&since&&now>=since+380&&now-capSeen.load()<147;
        const bool first=slide.form!=weapon->id;
        // If a match takes over a closing cue, keep it cold, return the
        // sleeves to the playing position and never fire the old stow.
        if(rack&&slide.closing){slide.closing=false;waitingStow=false;}
        slide.step(weapon->id,now,!gameplay,fold);
        stage=fc_prize::solve(slide.ms);
        if(first){lastPulse=0;waitingStow=false;}
        const bool armed=live&&stage.seated&&!slide.closing;
        const bool firing=live&&slide.ms>65;
        const bool cool=stage.seated&&!live;
        hot=poolplan_visual::hideNode(body,!armed);
        pulse=poolplan_visual::hideNode(moving,!armed);
        guide=poolplan_visual::hideNode(dim,!cool);
        unsigned lamps=0;
        auto part=[&](int i,const char* prefix){
            sprintf_s(key,"%s%d",prefix,i);
            return scene::find(layers[i],key);
        };
        for(int i=0;i<=8;i++){
            auto group=layers[i];
            if(i)scene::local(group).p.y=i==8?stage.tail:stage.displacement[i];
            const bool lit=firing&&(i==8?slide.ms>180:slide.ms>=70+fc_prize::intervalMs*i);
            if(poolplan_visual::hideNode(part(i,"FC_Lock"),!lit))lamps|=1u<<i;
            if(i>=3&&i<=7){
                poolplan_visual::hideNode(part(i,"FC_Fibre"),!cool);
                poolplan_visual::hideNode(part(i,"FC_Live"),!armed);
                if(auto p=part(i,"FC_Pilot")){
                    poolplan_visual::hideNode(p,!armed);
                    scene::local(p).p.y=armed?.114f*std::sin(float(now%1100)*.005712f):0;
                }
            }
        }
        latchMask=lamps;
        scene::local(moving).p.y=armed?.13f*std::sin(float(now%1460)*.00430355f):0;
        poolplan_visual::hideNode(root,false);
        scene::update(root);
        if(gameplay&&lastPulse!=unsigned(stage.locks)){
            lastPulse=stage.locks;
            if(stage.seated)click((26u<<8)|78u);
            else if(lastPulse==2||lastPulse==5)click((13u<<8)|36u);
        }
        if(slide.closing&&!slide.ms&&!waitingStow){
            waitingStow=holsterCue(weapon);
            if(waitingStow)click((23u<<8)|65u);
            else slide.closing=false;
        }
        return stage.seated&&!slide.closing;
    }
    void tick(Form* weapon,bool drawn,bool rack,bool pending){
        unsigned id=weapon?weapon->id:0;
        const auto now=GetTickCount64();
        if(settleAt&&now>=settleAt){
            if(!id&&now-settleAt<340)call(holster);
            settleAt=0;
        }
        const bool cue=id&&poolCueId(id),prize=cue&&id!=0x4346;
        bool playingHere=false;
        if(rack&&drawn&&cue){
            auto ok=call(playing);
            playingHere=ok.type==1&&ok.value.number==1;
        }
        auto v=fc_prize::decide(drawn,cue,prize,rack,playingHere,false,pending);
        // A tracking release between strokes must not become a throw.
        // SetWeaponOut requests a real holster before handing a borrowed
        // right grip back to TTWVR. Never add, remove or duplicate a cue.
        if(pinned&&pinned==id&&drawn&&!v.protect){
            float squeeze=0;
            {std::lock_guard<std::mutex> lock(mutex);if(hands[1].active)squeeze=hands[1].grip;}
            if(squeeze<.65f){
                if(holsterCue(weapon)){
                    stopSlide();hot=pulse=guide=false;geometry=0;activeLast=false;
                    drawnId=0;cueEligible=false;release();return;
                }
                v.combat=false;
                log("Pool cue stow on release: %08X",id);
            }
        }
        if(pinned&&(!v.protect||pinned!=id))release();
        if(v.protect&&!pinned){
            auto ok=call(protect);
            guarded=ok.type==1&&ok.value.number==1;
            pinned=id;
            holdRight=v.pinGrip;
        }
        if((prize&&drawn)||activeLast){
            if(!display(weapon,prize&&drawn,v.combat,rack))cueEligible=false;
            activeLast=prize&&drawn;
        }
        else {hot=pulse=guide=false;geometry=0;}
        drawnId=cue&&drawn?id:0;
    }
}
