#pragma once
// Peace during a rack. To the game a pool cue is a weapon that hits whatever it touches, so
// brushing past Sunny, her dog or a customer would start a fight in the middle of a match.
// Everybody in the room is out of the cue's reach until the rack closes. Older installs wait for a holster.
namespace truce {
constexpr ULONGLONG LookForNewcomersMs=500;

Script* declare=nullptr;
Script* lift=nullptr;
bool holding=false;
ULONGLONG lookAgainAt=0;

// An actor can leave the original cell before the last stroke. Store the
// references of just the actors we changed alongside each per-actor mark.
// Both survive a save. The original room scan also cleans pre-list saves.
void initialize(){
 const std::string variables=R"(array_var entry
ref person
ref tbl
ref room
int n
begin function {}
let n := player.AuxVarGetFlt "_FC_TruceCount"
)";
 const std::string roomLoop=R"(let room := player.AuxVarGetRef "_FC_PoolTruceRoom"
if eval room == 0
    let tbl := GetFormFromMod "FalloutNV.esm" "107D7B"
    let room := tbl.GetParentCell
endif
foreach entry <- (GetRefsInCell room 200)
    let person := entry["value"]
)";
 const std::string release=R"(    if eval person && (person.AuxVarGetFlt "_FC_PoolTruce") == 1
        person.SetGhost 0
        person.AuxVarErase "_FC_PoolTruce"
    endif
loop
)";
 declare=compile((variables+roomLoop+R"(    if eval person && person != player && person.GetIsGhost == 0 && n >= 0 && n < 256
        player.AuxVarSetRef "_FC_TruceMembers" person n
        if eval (player.AuxVarGetRef "_FC_TruceMembers" n) == person
            person.SetGhost 1
            if eval person.GetIsGhost
                person.AuxVarSetFlt "_FC_PoolTruce" 1
                let n += 1
                player.AuxVarSetFlt "_FC_TruceCount" n
            endif
        endif
    endif
loop
end)").c_str());
 lift=compile((variables+R"(while n > 0 && n <= 256
    let n -= 1
    let person := player.AuxVarGetRef "_FC_TruceMembers" n
)"+release+roomLoop+release+R"(player.AuxVarErase "_FC_TruceMembers"
player.AuxVarErase "_FC_TruceCount"
player.AuxVarErase "_FC_PoolTruceRoom"
end)").c_str());
}

void end(){
 if(!holding||!lift)return;
 holding=false;
 call(lift);
 log("TRUCE over");
}

void update(bool matchOn,bool cueDrawn){
 if(!declare||!lift)return;
 if(!matchOn&&!(holding&&cueDrawn)){end();return;}
 const auto now=GetTickCount64();
 if(holding&&now<lookAgainAt)return;
 if(!holding)log("TRUCE at the table");
 holding=true;
 lookAgainAt=now+LookForNewcomersMs;
 call(declare);
}

// A save made during a match comes back with the truce still marked on everybody.
void afterLoad(){
 holding=true;
 end();
}
}
