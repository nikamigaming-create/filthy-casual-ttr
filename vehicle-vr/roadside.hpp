#pragma once
// Built only for 1.3.1 and explicitly selected in the local 8b overlay.
// An offer is never itself a conversion. Do not retain a REFR pointer
// across a frame, modal prompt or a load.
namespace roadside {
struct Site { int dc;unsigned local,base;scene::Vec at;Script* resolve{}; };
std::vector<Site> sites;
bool readyForSites=false;
Form *models[2]{};
Script *eligible{},*inspect{},*targeted{},*prompt{},*answer{},*install{},*fetch{},*finish{},*cancel{},*parked{},*retire{},*disabled{},*fuel{},*recover{},*forgetPending{};
std::atomic<unsigned> focus{0},requested{0};
ULONGLONG nextPoll=0,since=0,until=0;
bool wasDown=false,drainX=false,returning=false;
unsigned ask=0,selected=0;
float ground=0,roadYaw=0;
// Keep only value types between polls. Ray owners can leave the cell
// while the modal confirmation is up.
struct ClearanceReport {
    unsigned ref=0;
    scene::Vec hit{},normal{};
    float startDistance=0;
};
ClearanceReport obstacleInfo{};
void reset(){
    focus=0;requested=0;ask=selected=0;nextPoll=until=0;
    returning=false;
    std::lock_guard<std::mutex> guard(lock);
    wasDown=drainX=false;since=0;
}
void read(const std::string& path){
    std::ifstream map(path+"RoadsideSites.txt");
    Site spot{};
    while(map>>spot.dc>>std::hex>>spot.local>>spot.base>>std::dec>>spot.at.x>>spot.at.y>>spot.at.z){
        if(sites.size()>=128||spot.dc<0||spot.dc>1||!spot.local||spot.local>=0x1000000||
           (spot.base!=0x77B40&&spot.base!=0x1088F5)||!std::isfinite(spot.at.x)||
           !std::isfinite(spot.at.y)||!std::isfinite(spot.at.z)){sites.clear();return;}
        sites.push_back(spot);
    }
    if(!map.eof())sites.clear();
}
// Hold X only next to an eligible machine. Never capture a button already
// held while approaching it, including after a menu or a controller loss.
bool button(bool down,bool valid){
    unsigned i=focus.load();
    if(!down||!valid||!i){
        since=0;
        bool consume=drainX;
        if(!down)drainX=false;
        wasDown=down;
        return consume;
    }
    const auto now=GetTickCount64();
    if(!wasDown){since=now;drainX=true;}
    wasDown=true;
    if(since&&drainX&&now-since>=675){requested=i;since=0;}
    return drainX;
}
void init(){
    if(!motorcycles::enabled||sites.empty())return;
    eligible=compile(R"(begin function {}
if eval player.GetDead || player.IsInInterior || player.IsInCombat || player.GetSitting || player.IsWeaponOut || (player.AuxVarGetFlt "*_FC_PoolActive")
    SetFunctionValue 0
elseif eval player.IsSneaking
    SetFunctionValue 1
endif
end)");
    inspect=compile(R"(ref item
ref model
ref target
begin function {item,model}
if eval item && model && (item.GetBaseObject == model) && item.GetDisabled == 0 && (item.GetParentWorldspace == player.GetParentWorldspace) && (item.GetDistance player) < 163 && item.GetScale > 0.98 && item.GetScale < 1.02
    let target := GetCrosshairRef
    if eval target && target != item
        return
    endif
    if eval (item.GetAngle X) > 10 && (item.GetAngle X) < 350
        return
    endif
    if eval (item.GetAngle Y) > 10 && (item.GetAngle Y) < 350
        return
    endif
    if eval item.GetAngle X < -10 || item.GetAngle Y < -10
        return
    endif
    if eval (item.AuxVarGetRef "_FCRepaired") && ((item.AuxVarGetRef "_FCRepaired").AuxVarGetFlt "_FCUnfilled") == 0
        SetFunctionValue 3
    elseif eval (player.GetItemCount (GetFormFromMod "UmDrivingVIIIb.esp" "000AE1")) > 0
        SetFunctionValue 2
    else
        SetFunctionValue 1
    endif
endif
end)");
    prompt=compile(R"(int giveBack
begin function {giveBack}
player.AuxVarErase "*_FCBikeChoice"
if giveBack == 1
    MessageBoxExAlt ({int answer} => player.AuxVarSetFlt "*_FCBikeChoice" (answer + 1)) "^ROADSIDE   /   RETURN^Store this bike? Scenery returns. Fuel and cargo stay on your stored bike.|Keep riding|Return bike"
elseif giveBack == 2
    MessageBoxExAlt ({int answer} => player.AuxVarSetFlt "*_FCBikeChoice" (answer + 1)) "^ROADSIDE   /   MOTORCYCLE^Bring out your stored motorcycle with its saved fuel, cargo and seat?|Leave it|Retrieve"
else
    MessageBoxExAlt ({int answer} => player.AuxVarSetFlt "*_FCBikeChoice" (answer + 1)) "^ROADSIDE   /   MOTORCYCLE^Use one gas can for the first start? Return here to park and store it.|Leave it|Use 1 gas can"
endif
end)");
    answer=compile("player.AuxVarGetFlt \"*_FCBikeChoice\"",true);
    targeted=compile("GetCrosshairRef",true);
    disabled=compile("GetDisabled",true);
    parked=compile(R"(ref item
ref machine
begin function {item}
let machine := item.AuxVarGetRef "_FCRepaired"
if eval machine && machine.GetDisabled == 0 && (machine.GetVariable "Driving") == 0 && (machine.GetVariable "Dismount") == 0 && (machine.GetBaseObject == (GetFormFromMod "UmDrivingVIIIb.esp" "00ABE5")) && (machine.AuxVarGetRef "_FCParkedAt") == item && (machine.GetParentWorldspace == player.GetParentWorldspace) && (machine.GetDistance player) < 165 && (machine.GetDistance item) < 135 && machine.GetDead == 0 && machine.IsInCombat == 0
    SetFunctionValue machine
endif
end)");
    install=compile(R"(ref item
ref machine
ref standard
float road
float px
float py
float yaw
begin function {item,road,yaw}
let standard := GetFormFromMod "UmDrivingVIIIb.esp" "00ABE5"
if eval standard && item && item.GetDisabled == 0 && player.IsSneaking && (player.GetDistance item) < 165
    let machine := item.AuxVarGetRef "_FCRepaired"
    if eval machine
        if eval machine.GetBaseObject != standard || machine.GetDisabled == 0 || machine.GetDead || (machine.AuxVarGetRef "_FCParkedAt") != item
            return
        endif
        machine.Enable
    else
        let machine := item.PlaceAtMe standard 1 0 0
        if eval machine
            machine.AuxVarSetFlt "_FCUnfilled" 1
        endif
    endif
    if eval machine && machine.GetBaseObject == standard
        machine.SetRestrained 1
        let px := item.GetPos X
        let py := item.GetPos Y
        machine.SetPosEx px py road
        machine.SetAngle Z yaw
        machine.AuxVarSetRef "_FCParkedAt" item
        item.AuxVarSetRef "_FCRepaired" machine
        player.AuxVarSetRef "_FCStartingBike" item
        item.Disable
        SetFunctionValue machine
    endif
endif
end)");
    fetch=compile(R"(ref item
ref machine
begin function {item}
let machine := item.AuxVarGetRef "_FCRepaired"
if eval machine && machine.GetBaseObject == (GetFormFromMod "UmDrivingVIIIb.esp" "00ABE5") && (machine.AuxVarGetRef "_FCParkedAt") == item
    SetFunctionValue machine
endif
end)");
    finish=compile(R"(ref item
ref machine
ref canister
ref units
int spare
int before
begin function {item,machine}
if eval (item.AuxVarGetRef "_FCRepaired") != machine || (machine.AuxVarGetRef "_FCParkedAt") != item || (machine.GetDistance item) > 60 || (player.GetDistance machine) > 200 || machine.GetDead || machine.GetDisabled || item.GetDisabled == 0 || player.IsInCombat
    return
endif
let canister := GetFormFromMod "UmDrivingVIIIb.esp" "000AE1"
let units := GetFormFromMod "UmDrivingVIIIb.esp" "000AE0"
if eval (machine.AuxVarGetFlt "_FCUnfilled")
    let spare := player.GetItemCount canister
    if eval spare < 1
        return
    endif
    let before := machine.GetItemCount units
    if eval before > 0
        machine.RemoveItem units before 1
    endif
    machine.AddItem units 1000 1
    if eval (machine.GetItemCount units) != 1000
        return
    endif
    player.RemoveItem canister 1 1
    if eval (player.GetItemCount canister) != (spare - 1)
        return
    endif
    machine.AuxVarErase "_FCUnfilled"
endif
machine.SetRestrained 0
player.AuxVarErase "_FCStartingBike"
SetFunctionValue 1
end)");
    recover=compile("player.AuxVarGetRef \"_FCStartingBike\"",true);
    forgetPending=compile(R"(begin function {}
player.AuxVarErase "_FCStartingBike"
SetFunctionValue 1
end)");
    cancel=compile(R"(ref item
ref original
ref machine
begin function {item,original}
if eval item && original && (player.AuxVarGetRef "_FCStartingBike") == item && (item.GetBaseObject == original)
    let machine := item.AuxVarGetRef "_FCRepaired"
    if eval machine && (machine.GetBaseObject == (GetFormFromMod "UmDrivingVIIIb.esp" "00ABE5")) && (machine.AuxVarGetRef "_FCParkedAt") == item
        if eval (machine.GetVariable "Driving") != 0 || (machine.GetVariable "Dismount") != 0
            player.AuxVarErase "_FCStartingBike"
            return
        endif
        machine.SetRestrained 0
        machine.Disable
    else
        item.AuxVarErase "_FCRepaired"
    endif
    item.Enable
    player.AuxVarErase "_FCStartingBike"
    SetFunctionValue 1
endif
end)");
    // 8b leaves CurrentCarRef pointing at the last vehicle after exit.
    // Check the two actual attachment states again after the modal prompt.
    retire=compile(R"(ref item
ref machine
begin function {item,machine}
if eval player.IsSneaking && item.GetDisabled && (item.AuxVarGetRef "_FCRepaired") == machine && (machine.AuxVarGetRef "_FCParkedAt") == item && machine.IsInCombat == 0 && machine.GetDead == 0 && (machine.GetDistance item) < 135 && (machine.GetDistance player) < 165 && (machine.GetVariable "Driving") == 0 && (machine.GetVariable "Dismount") == 0 && player.GetSitting == 0
    machine.Disable
    item.Enable
    SetFunctionValue 1
endif
end)");
    fuel=compile(R"(ref machine
begin function {machine}
SetFunctionValue (machine.GetItemCount (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0"))
end)");
    for(int i=0;i<2;i++){
        auto m=call(compile(i?"GetFormFromMod \"FalloutNV.esm\" \"1088F5\"":"GetFormFromMod \"FalloutNV.esm\" \"077B40\"",true));
        models[i]=m.type==2?m.value.form:nullptr;
    }
    readyForSites=eligible&&inspect&&targeted&&prompt&&answer&&install&&fetch&&finish&&cancel&&parked&&retire&&
                 disabled&&fuel&&recover&&forgetPending&&models[0]&&models[1];
    log(readyForSites?"Roadside bikes: local registry ready":"Roadside bikes: controls unavailable");
}
Form* form(Element e){return e.type==2?e.value.form:nullptr;}
int value(Element e){return e.type==1?int(e.value.number):0;}
Form* resolve(Site& s){
    if(!s.resolve){
        char expression[97];
        sprintf_s(expression,"GetFormFromMod \"%s\" \"%06X\"",s.dc?"Fallout3.esm":"FalloutNV.esm",s.local);
        s.resolve=compile(expression,true);
    }
    return form(call(s.resolve));
}
bool where(Form* item,scene::Vec& pos){
    auto x=callOn(getX,item),y=callOn(getY,item),z=callOn(getZ,item);
    if(x.type!=1||y.type!=1||z.type!=1)return false;
    pos={float(x.value.number),float(y.value.number),float(z.value.number)};
    return std::isfinite(pos.x)&&std::isfinite(pos.y)&&std::isfinite(pos.z);
}
// Probe in the actual exterior, including the top of a road or bridge.
// A landscape test alone can put a vehicle underneath a deck. Keep the
// rider outside the new envelope, reject a steep bank and check both ends.
int clearance(Form* item,const scene::Vec& eye,const scene::Vec& pos) {
    using scene::Vec;
    obstacleInfo={};ground=0;
    const auto az=callOn(getAngleZ,item);
    if(az.type!=1||!std::isfinite(az.value.number))return 1;
    // Both supported placements share the original Motorcycle01 NIF.
    // Its headlight points down local -X. The 8b rider faces local +Y.
    roadYaw=std::fmod(float(az.value.number)+630.f,360.f);
    float heading=roadYaw*.01745329252f;
    const Vec forward{std::sin(heading),std::cos(heading),0};
    const Vec side{forward.y,-forward.x,0};
    auto dot=[](Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;};
    const float across=dot(eye-pos,side),along=dot(eye-pos,forward);
    if(std::abs(across)<54&&std::abs(along)<123)return 2;
    const Vec vertical{0,0,1};
    float at[3]{};
    int count=0;
    for(float y:{0.f,-47.f,66.f}){
        Vec start=pos+forward*y+vertical*66.f,end=start-vertical*144.f,n{};
        Form* obstacle=nullptr;
        if(!road_contacts::ray(start,end,n,obstacle,item,player)||n.z<.958f||
           !std::isfinite(end.z)||std::abs(end.z-pos.z)>46.f)return 3+count;
        at[count++]=end.z;
    }
    if(std::abs(at[2]-at[1])>17.f||std::abs(at[0]-(at[1]+at[2])*.5f)>9.f)return 6;
    ground=std::max(at[1],std::max(at[2],at[0]))+3.75f;
    Vec origin{pos.x,pos.y,ground};
    auto blocked=[&](Vec a,Vec b){
        Vec n{};Form* obstacle=nullptr;
        if(!road_contacts::ray(a,b,n,obstacle,item,player))return false;
        const auto offset=b-origin;
        obstacleInfo={obstacle?obstacle->id:0,{dot(offset,side),dot(offset,forward),offset.z},n,scene::distance(a,b)};
        return true;
    };
    if(blocked(eye+vertical*54,origin+vertical*43)){
        // A resting controller can block the low reach about 16 units
        // from the rider. Retry from above the hands only on a direct
        // native pickup target with a nearby unowned hit. Never exempt
        // a world reference or any part of the actual parking envelope.
        if(obstacleInfo.ref||obstacleInfo.startDistance>25.f||
           form(call(targeted))!=item||
           blocked(eye+vertical*69,origin+vertical*43))return 7;
    }
    for(float z:{19.f,54.f,82.f}){
        for(float x:{-22.f,0.f,22.f}){
            const auto middle=origin+vertical*z+side*x;
            if(blocked(middle-forward*104,middle+forward*105)||
               blocked(middle+forward*105,middle-forward*104))return 8;
        }
    }
    for(float y:{-59.f,-12.f,44.f,84.f}){
        const auto launch=origin+forward*y+vertical*4.f;
        if(blocked(launch,launch+vertical*124.f))return 9;
        if(blocked(launch-side*37+vertical*65,launch+side*37+vertical*65))return 10;
    }
    return 0;
}
void trace(const char* status,Form* src=nullptr,Form* ride=nullptr,int code=0){
    if(testDir.empty())return;
    std::ofstream out(testDir+"\\roadside.json");
    out<<"{\"clock\":"<<GetTickCount64()<<",\"step\":\""<<status<<"\",\"code\":"<<code
       <<",\"ref\":"<<(src?src->id:0)<<",\"vehicle\":"<<(ride?ride->id:0)
       <<",\"fuel\":"<<(ride?value(call(fuel,ride)):0)<<",\"ground\":"<<ground
       <<",\"focus\":"<<focus.load()<<",\"sites\":"<<sites.size();
    if(code>=7&&code<=10){
        const auto& o=obstacleInfo;
        out<<",\"obstacle\":"<<o.ref<<",\"rayDistance\":"<<o.startDistance<<",\"localHit\":["<<o.hit.x<<","<<o.hit.y<<","<<o.hit.z<<"]"
           <<",\"normal\":["<<o.normal.x<<","<<o.normal.y<<","<<o.normal.z<<"]";
    }
    out<<"}";
}
void tick(){
    if(!readyForSites||!player)return;
    auto now=GetTickCount64();
    auto req=requested.exchange(0);
    if(!req&&now<nextPoll)return;
    nextPoll=now+(ask||selected?127:385);
    if(selected){
        auto* item=resolve(sites[selected-1]);
        auto* machine=item?form(call(fetch,item)):nullptr;
        if(item&&machine&&scene::root(machine)&&value(call(finish,item,machine))){
            trace("ready",item,machine);
            motorcycles::notify("MOTORCYCLE    Ready to ride\nStand and activate to mount. Sneak to refuel.",5800);
        }else if(now<until)return;
        else {
            if(item)call(cancel,item,models[sites[selected-1].base==0x1088F5]);
            trace("rollback",item,machine);
            motorcycles::notify("Could not start this motorcycle. Keep your gas can.",4100);
        }
        selected=0;nextPoll=now+2300;
        return;
    }
    if(auto prev=form(call(recover))){
        // Do not trust a persisted reference after a load-order change.
        // Touch only a known site, and never disable a foreign vehicle.
        bool fixed=false;
        for(auto& site:sites){
            if((prev->id&0xffffff)!=site.local||resolve(site)!=prev)continue;
            fixed=value(call(cancel,prev,models[site.base==0x1088F5]))!=0;
            break;
        }
        if(!fixed)call(forgetPending);
        trace(fixed?"load rollback":"unlinked pending start",prev);
        return;
    }
    const bool issued=ask!=0;
    if(active||!(requestedModes.load()&DrivingMode)){focus=0;ask=0;return;}
    if(issued&&now>until){ask=0;focus=0;return;}
    if(value(call(getMenu))){focus=0;return;}
    if(issued){
        int choice=value(call(answer));
        if(!choice)return;
        req=ask;ask=0;
        if(choice!=2){trace("declined");nextPoll=now+1500;return;}
    }
    focus=0;
    if(!value(call(eligible)))return;
    scene::Vec eye{};
    if(!where(player,eye))return;
    unsigned winner=0;float best=166;
    bool store=false;
    Form *item=nullptr,*ride=nullptr;
    int offer=0;
    scene::Vec pos{};
    for(unsigned k=0;k<sites.size();k++){
        auto& s=sites[k];
        if((req&&k+1!=req)||scene::distance(s.at,eye)>210.f)continue;
        Form* candidate=resolve(s);
        if(!candidate){trace("unloaded");continue;}
        scene::Vec at{};
        if(!where(candidate,at)||scene::distance(at,s.at)>26.f)continue;
        const auto gap=scene::distance(eye,at);
        if(gap>=best)continue;
        auto off=callOn(disabled,candidate);
        if(off.type!=1)continue;
        bool hidden=off.value.number!=0;
        auto* machine=hidden?form(call(parked,candidate)):nullptr;
        if(hidden&&!machine)continue;
        int opt=hidden?4:value(call(inspect,candidate,models[s.base==0x1088F5]));
        if(!opt){trace("unavailable",candidate);continue;}
        winner=k+1;item=candidate;ride=machine;store=hidden;offer=opt;best=gap;pos=at;
    }
    if(!winner||!item)return;
    if(offer==1){
        motorcycles::notify("MOTORCYCLE    Needs one gas can",933);
        trace("empty",item);return;
    }
    if(req&&(req!=winner||(issued&&store!=returning)))return;
    // Do not ask for input on an unsafe placement. Repeat the same
    // probes on X and on confirmation, including after a passerby moves.
    if(!store){
        int reason=clearance(item,eye,pos);
        if(reason){
            trace("blocked",item,nullptr,reason);
            const char* help=reason==2?"Move beside the motorcycle, clear of its path":
                reason==7?"Motorcycle out of reach. Try the other side":
                reason>7?"Motorcycle blocked. Wait for the path to clear":
                "Ground too uneven to start the motorcycle";
            motorcycles::notify(help,req?3400:1040);
            nextPoll=now+(req?2320:550);
            return;
        }
    }
    if(!req){
        focus=winner;
        motorcycles::notify(store?"Hold X to store your motorcycle here":
                            offer==3?"Hold X to retrieve your motorcycle":"Hold X to repair this motorcycle with 1 gas can",930);
        trace("offer",item,ride,offer);
        return;
    }
    if(!issued){
        returning=store;ask=winner;until=now+55000;
        call(prompt,store?1:offer==3?2:0);
        trace("confirm",item,ride,offer);
    }else if(store&&ride){
        bool result=value(call(retire,item,ride))!=0;
        trace(result?"stored":"occupied",item,ride);
        motorcycles::notify(result?"Stored with your fuel and equipment":"Motorcycle still in use",3600);
        nextPoll=now+3000;
    }else{
        unsigned bits,yawBits;
        memcpy(&bits,&ground,sizeof ground);
        memcpy(&yawBits,&roadYaw,sizeof roadYaw);
        auto* machine=form(call(install,item,bits,yawBits));
        if(!machine){trace("declined",item);return;}
        selected=winner;until=now+4300;
        trace("starting",item,machine);
    }
}
}
