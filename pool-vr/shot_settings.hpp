#pragma once
#include "../settings_ui.hpp"
#include "../profile_settings.hpp"
#include <atomic>
#include <string>

namespace pool_options {
enum Option { Easy, Planner, Chalk, Count };
struct Definition { const char* key; const char* label; const char* detail; bool initial; };
constexpr Definition definitions[] = {
    {"EasyShot", "Shot mode", "Bridge the cue with your left hand and hold left trigger. In Easy mode, squeeze and release right trigger to shoot.", true},
    {"ShotPlanner", "Pool VATS", "Brace the cue and hold left trigger. Aim to see a medium stroke. Red means scratch. Strike to play.", true},
    {"WallChalk", "Chalk and eraser", "Write or erase on the wall scoreboard. Match tallies are automatic.", true}
};
inline std::atomic<bool> values[Count]{};
inline std::string path;
inline unsigned selected = 0;
// Published by the native match tick. The Pip-Boy pauses that tick.
inline std::atomic<unsigned> generation{}, pending{};
inline std::atomic<int> currentMode{}, turn{}, shots{}, currentGame{};
inline std::atomic<bool> seats{};
inline std::atomic<int> guest{};
inline std::atomic<int> pointsA{}, pointsB{}, ballOn{};
inline int nextMode=1,nextGame=0,confirm=-1;
inline std::atomic<int> sunnySkill{1}, sunnyWins{0};
inline constexpr const char* opponents[]{"Practice","Sunny Smiles","Trick shots","Two players (local)","Easy Pete","Chet","Watch Pete vs Sunny"};
inline constexpr const char* games[]{"Eight-ball","Nine-ball","Six-red snooker"};
inline constexpr const char* skills[]{"ROOKIE","REGULAR","SHARK"};
inline constexpr unsigned EndRack=31, ActionBits=5;
inline void saveWins(){ WritePrivateProfileStringA("Pool","SunnyWins",std::to_string(sunnyWins.load()).c_str(),path.c_str()); }
inline void load(const char* directory) {
    path = std::string(directory) + "Data\\NVSE\\Plugins\\FilthyCasualPool.ini";
    auto local=fc_profile::file("FilthyCasualPool.ini");
    if(!local.empty())path=local;
    char qa[MAX_PATH]{}, config[MAX_PATH]{};
    if (GetEnvironmentVariableA("SEATED_TEST_DIR",qa,MAX_PATH)>0 &&
        GetEnvironmentVariableA("FC_TEST_CONFIG",config,MAX_PATH)>0)
        path=std::string(config)+".pool.ini";
    for (unsigned i = 0; i < Count; ++i)
        values[i] = GetPrivateProfileIntA("Pool", definitions[i].key, definitions[i].initial, path.c_str()) != 0;
    sunnySkill = std::clamp<int>(GetPrivateProfileIntA("Pool", "SunnySkill", 1, path.c_str()), 0, 2);
    sunnyWins = std::max<int>(0, GetPrivateProfileIntA("Pool", "SunnyWins", 0, path.c_str()));
}
inline bool view(unsigned command, int row, int direction, fc_settings::View* output, unsigned size) {
    using namespace fc_settings;
    if (command == DevicePresent) return true;
    if (command == DeviceClose) { confirm=-1; return true; }
    if (!output || size != sizeof(*output)) return false;
    *output = {};
    const unsigned rack=generation.load();
    if (!rack) return false;
    constexpr int Rows=6+Count;
    if (command == DeviceOpen) {
        selected=0; confirm=-1;
        nextMode=guest.load()?guest.load()-8:std::clamp(currentMode.load(),1,4); nextGame=currentGame.load();
    }
    if (command == DeviceMove) {
        selected=(selected+(direction<0?Rows-1:1))%Rows; confirm=-1;
    }
    const bool adjust=command==DeviceAdjust||command==DeviceSelect;
    if (adjust && row>=0 && row<Rows) {
        selected = unsigned(row);
        if(row!=confirm || command!=DeviceSelect) confirm=-1;
        if(row==1 && nextMode<=4) nextGame=(nextGame+(direction<0?2:1))%3;
        if(row==2){
            int count=seats.load()?7:4;
            nextMode=1+(nextMode-1+(direction<0?count-1:1))%count;
            if(nextMode>=5)nextGame=1;
        }
        if((row==3||row==4)&&command==DeviceSelect){
            if(confirm==row){
                const unsigned action=row==4?EndRack:unsigned(nextMode+nextGame*8);
                pending.store((rack<<ActionBits)|action); confirm=-1;
            }else confirm=row;
        }
        if(row==5){
            const int next=(sunnySkill.load()+(direction<0?2:1))%3;
            sunnySkill=next;
            WritePrivateProfileStringA("Pool","SunnySkill",std::to_string(next).c_str(),path.c_str());
        }
        if(row>=6){
            int i=row-6;
            const bool next=direction?direction>0:!values[i].load();
            if (WritePrivateProfileStringA("Pool", definitions[i].key, next?"1":"0",path.c_str()))
                values[i]=next;
            else strcpy_s(output->note,"Could not save pool settings.");
        }
    }
    output->selected=selected; output->count=Rows; output->page=WristPool;
    strcpy_s(output->title, "POOL");
    auto line=[&](int i,const char* label,const char* value,const char* detail,int kind){
        auto& r=output->rows[i];
        strcpy_s(r.label,label); strcpy_s(r.value,value); strcpy_s(r.detail,detail); r.kind=kind;
    };
    char status[64]{};
    const int mode=std::clamp(currentMode.load(),1,4);
    const int game=currentGame.load();
    if(game==2){
        constexpr const char* on[]{"","red","colour","","","","","yellow","green","brown","blue","pink","black"};
        snprintf(status,sizeof(status),"%d - %d / %s on",pointsA.load(),pointsB.load(),on[std::clamp(ballOn.load(),1,12)]);
    }else snprintf(status,sizeof(status),"%s / %d shots",games[game],shots.load());
    const int matchup=guest.load();
    const char* who=matchup==15?(turn?"Sunny's turn":"Pete's turn"):
        matchup?(turn?(matchup==14?"Chet's turn":"Pete's turn"):"Your turn"):
        mode==2&&turn?"Sunny's turn":mode==4&&turn?"Player 2's turn":"Your turn";
    line(0,who,status,
         matchup==15?"Spectating Pete vs Sunny. Stay clear of the players. B leaves the table.":
         "Touch the cue with your left hand and hold its trigger. B unlocks aim, leaves stance, then leaves pool.",Unavailable);
    line(1,"Next game",games[nextGame],nextMode>4?"Guest matches use nine-ball. Change Play with for other rules.":"Choose rules for the next rack.",nextMode>4?Unavailable:Number);
    line(2,"Play with",opponents[nextMode-1],nextMode>4?"Choose an opponent or watch from the rail. B ends the match.":"Choose who plays in the next rack. Sunny must be in the saloon.",Number);
    line(3,"Start new rack",confirm==3?"Confirm":"Rack",
         "Ends this rack and starts the selected game. Select twice to confirm.",Action);
    line(4,"End match",confirm==4?"Confirm":"Leave",
         "Return to the saloon and release the cue controls. Select twice to confirm.",Action);
    line(5,nextMode>4?"Guest skill":"Sunny skill",skills[std::clamp(sunnySkill.load(),0,2)],
         nextMode>4?"Sets the difficulty for the next guest rack. Guest games are friendly and have no stakes.":
         "Next rack: Rookie 50, Regular 150, Shark 350 caps. Win her matching cue.",Number);
    for (int i = 0; i < Count; ++i) {
        auto& item = output->rows[6+i];
        strcpy_s(item.label, definitions[i].label); strcpy_s(item.detail, definitions[i].detail);
        strcpy_s(item.value, i == Easy ? (values[i] ? "EASY" : "PHYSICAL") : (values[i] ? "ON" : "OFF"));
        item.kind = Toggle;
    }
    return true;
}
}
