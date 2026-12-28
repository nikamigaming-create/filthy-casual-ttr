#pragma once
// Included after the guest referee and the NVSE array accessors. Use live
// forms resolved by the engine. Nothing here reads a TTWVR or Fallout offset.
namespace tour {
fc_tour::Seat read(void* a) {
    auto* table=form(a,"table");
    auto* actor=form(a,"opponentRef");
    unsigned number=unsigned(num(a,"tourNumber"));
    const int guest=league::rack.mode;
    if(guest==league::VersusPete||guest==league::VersusChet){
        number=guest==league::VersusPete?fc_tour::Pete:fc_tour::Chet;
        actor=league::rack.seats[guest==league::VersusPete?league::Pete:league::Chet].actor;
    }
    return {unsigned(num(a,"generation")),table?table->id:0,actor?actor->id:0,
            number,unsigned(num(a,"mode")),unsigned(guest),unsigned(num(a,"rules"))};
}
void load(Script* loader) {
    auto has=call(compile("IsModLoaded \"FC Table Tour.esp\"",true));
    if(has.type!=1||has.value.number!=1)return;
    installed=true;
    auto info=call(loader,"FilthyCasualPool/TourCount.txt");
    auto payout=call(loader,"FilthyCasualPool/TourAward.txt");
    if(info.type!=2||!info.value.form||payout.type!=2||!payout.value.form)return;
    auto count=call(reinterpret_cast<Script*>(info.value.form));
    if(count.type!=1||count.value.number<3||count.value.number>255)return;
    for(unsigned n=2;n<=unsigned(count.value.number);++n){
        char query[128];
        sprintf_s(query,"GetFormFromMod \"FC Table Tour.esp\" \"%06X\"",0x800+n);
        auto cue=call(compile(query,true));
        if(cue.type!=2||!cue.value.form||!cue.value.form->id)return;
        const auto id=cue.value.form->id;
        if((id&0xffffff)!=0x800+n||(n!=2&&firstCue+n-2!=id))return;
        if(n==2)firstCue=id;
        lastCue=id;
    }
    for(unsigned i=0;i<16;++i){
        char query[128];
        sprintf_s(query,"GetFormFromMod \"FC Table Tour.esp\" \"%06X\"",0x940+i);
        auto ball=call(compile(query,true));
        if(ball.type!=2||!ball.value.form||ball.value.form->id!=firstCue-0x802+0x940+i)return;
        travelling[i]=ball.value.form;
    }
    award=reinterpret_cast<Script*>(payout.value.form);
    log("Table tour ready: %u player challenges / %u..%u",unsigned(count.value.number),firstCue,lastCue);
}
void begin(void* a){
    if(!installed)return;
    const auto seat=read(a);
    ticket.start(seat);
    if(ticket.open&&seat.number!=fc_tour::Sunny){
        if(seat.number==fc_tour::Pete)rackSkill=2;
        else if(seat.number==fc_tour::Chet)rackSkill=1;
        else rackSkill=std::clamp(int(num(a,"tourSkill")),0,2);
    }
    away=seat.table!=fc_tour::Saloon;
    other=seat.mode==2&&seat.number!=fc_tour::Sunny;
    log("Tour rack gen=%u table=%08X actor=%08X seat=%u mode=%u guest=%u skill=%d ticket=%d",
        seat.generation,seat.table,seat.actor,seat.number,seat.mode,seat.guest,rackSkill,ticket.open);
}
void finish(void* a){
    if(!installed)return;
    const auto seat=read(a);
    const bool won=ticket.close(seat,num(a,"finished")==1,unsigned(num(a,"winner")),
        unsigned(num(a,"shots")),!haveRack||num(a,"vrEnd")!=0);
    if(!won||!award||winStakePaid)return;
    auto* actor=form(a,"opponentRef");
    if(seat.number==fc_tour::Pete)actor=league::rack.seats[league::Pete].actor;
    if(seat.number==fc_tour::Chet)actor=league::rack.seats[league::Chet].actor;
    if(!actor||actor->id!=seat.actor)return;
    winStakePaid=true;
    const auto receipt=call(award,int(seat.number),form(a,"table"),actor,rackSkill);
    if(seat.number==fc_tour::Sunny){
        pool_options::sunnyWins=pool_options::sunnyWins.load()+1;
        pool_options::saveWins();
    }
    log("Tour settlement gen=%u actor=%08X seat=%u skill=%d result=%.0f",
        seat.generation,seat.actor,seat.number,rackSkill,receipt.type==1?receipt.value.number:-1.);
}
}
