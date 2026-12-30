#include "../pool-vr/sunny_rules.hpp"
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cassert>
#include <cstdio>
#include "../pool-vr/shot_settings.hpp"

int main() {
    for(unsigned n=0;n<10000;++n){
        const float bias=sunny_rules::jitter(n,17);
        assert(bias>=-1 && bias<=1);
    }
    for(int d=0;d<=1120;d+=10){
        const float regular=sunny_rules::aimLimit(1,float(d));
        assert(regular>sunny_rules::aimLimit(2,float(d)));
        assert(regular<sunny_rules::aimLimit(0,float(d)));
        assert(d*regular<=.45001f);
    }
    for(int lowest=1;lowest<=9;++lowest)
        for(int ball=1;ball<=15;++ball)
            assert(sunny_rules::target(1,ball,lowest,2)==(ball==lowest));
    assert(!sunny_rules::target(0,8,1,0));
    assert(!sunny_rules::target(0,9,1,1));
    assert(!sunny_rules::target(2,3,3,0));

    using namespace fc_settings;
    using namespace pool_options;
    View page{};
    auto open=[&](unsigned command,int row=0,int direction=0) {
        return view(command,row,direction,&page,sizeof(page));
    };
    assert(!open(DeviceOpen));
    generation=21;
    currentMode=2;
    currentGame=1;
    turn=1;
    shots=7;
    assert(open(DeviceOpen));
    assert(page.page==WristPool && page.count==11 && page.selected==0);
    assert(strcmp(page.rows[0].label,"Sunny's turn")==0);
    assert(strcmp(page.rows[0].value,"Nine-ball / 7 shots")==0);
    assert(open(DeviceMove,0,-1) && page.selected==10 && firstVisible(page)==(11-DeviceRows));
    assert(definitions[Feedback].initial && strcmp(page.rows[10].label,"Cue feedback")==0);
    assert(strcmp(page.rows[9].label,"Chalk and eraser")==0);
    assert(open(DeviceMove,0,1) && page.selected==0 && firstVisible(page)==0);
    assert(open(DeviceMove,0,-1) && page.selected==10);
    assert(definitions[FrontLock].initial && !definitions[Easy].initial);
    assert(strcmp(page.rows[6+FrontLock].label,"Front trigger lock")==0);
    assert(strcmp(page.rows[5].label,"Sunny skill")==0 && strcmp(page.rows[5].value,"REGULAR")==0);
    assert(open(DeviceAdjust,5,1) && strcmp(page.rows[5].value,"SHARK")==0);
    assert(open(DeviceAdjust,5,-1) && strcmp(page.rows[5].value,"REGULAR")==0);
    assert(open(DeviceSelect,1) && strcmp(page.rows[1].value,"Six-red snooker")==0);
    assert(open(DeviceSelect,1));
    assert(open(DeviceAdjust,2,-1));
    assert(open(DeviceSelect,3) && !pending && strcmp(page.rows[3].value,"Confirm")==0);
    assert(open(DeviceSelect,3) && pending.exchange(0)==((21u<<ActionBits)|1u));
    assert(open(DeviceSelect,4) && !pending);
    assert(open(DeviceMove,0,-1) && strcmp(page.rows[4].value,"Leave")==0);
    assert(open(DeviceSelect,4) && !pending);
    assert(open(DeviceSelect,4) && pending.exchange(0)==((21u<<ActionBits)|EndRack));
    assert(open(DeviceClose));
    // Full Pip-Boy. A paused callback cannot consume an action or
    // force the host menu shut. A normal close preserves it for one tick.
    currentMode=1;currentGame=0;
    assert(open(DeviceOpen)&&open(DeviceSelect,1)&&open(DeviceSelect,1));
    assert(open(DeviceSelect,3)&&open(DeviceSelect,3));
    assert(!strcmp(page.rows[3].value,"Queued")&&strstr(page.note,"left trigger"));
    for(int i=0;i<12;++i)assert(!takeAction(21,false));
    assert(open(DeviceRead)&&!strcmp(page.rows[3].value,"Queued"));
    assert(open(DeviceClose)&&takeAction(21,true)==17&&!takeAction(21,true));
    assert(open(DeviceOpen)&&open(DeviceSelect,4)&&open(DeviceSelect,4));
    assert(!strcmp(page.rows[4].value,"Queued")&&!takeAction(21,false));
    assert(open(DeviceSelect,4)&&!pending&&!strcmp(page.rows[4].value,"Leave"));
    assert(open(DeviceSelect,3)&&open(DeviceSelect,3)&&open(DeviceMove,0,1)&&!pending);
    for(int row:{3,4}){
        // B and a page change both leave the provider before the user
        // closes the outer Pip-Boy. Ordinary DeviceClose alone still applies.
        assert(open(DeviceOpen)&&open(DeviceSelect,row)&&open(DeviceSelect,row)&&pending);
        assert(open(DeviceBack)&&!pending&&open(DeviceClose));
        assert(!takeAction(21,true));
        assert(open(DeviceOpen)&&open(DeviceSelect,row)&&!pending);
        assert(open(DeviceClose)&&!takeAction(21,true));
    }
    assert(open(DeviceSelect,3)&&open(DeviceSelect,3)&&!takeAction(22,true)&&!pending);
    assert(open(DeviceSelect,4)&&open(DeviceSelect,4)&&open(DeviceClose));
    assert(!takeAction(21,false)&&takeAction(21,true)==EndRack&&!takeAction(21,true));
    seats=true;
    for(int id:{13,14,15}){
        guest=id;turn=1;currentGame=1;currentMode=4;
        assert(open(DeviceOpen));
        assert(!strcmp(page.rows[2].value,opponents[id-9]));
        assert(!strcmp(page.rows[0].label,id==15?"Sunny's turn":id==14?"Chet's turn":"Pete's turn"));
        assert(open(DeviceAdjust,1,1)&&nextGame==1);
        turn=0;
        assert(open(DeviceRead)&&!strcmp(page.rows[0].label,id==15?"Pete's turn":"Your turn"));
        assert(open(DeviceSelect,3)&&!pending);
        assert(open(DeviceSelect,3)&&pending.exchange(0)==((21u<<ActionBits)|unsigned(id)));
        assert(open(DeviceClose));
    }
    guest=0;currentMode=4;currentGame=2;
    assert(open(DeviceOpen)&&open(DeviceAdjust,2,1)&&nextMode==5&&nextGame==1);
    assert(open(DeviceAdjust,2,1)&&nextMode==6);
    assert(open(DeviceAdjust,2,1)&&nextMode==7);
    assert(open(DeviceAdjust,2,1)&&nextMode==1);
    assert(open(DeviceClose));
    generation=0;
    assert(!open(DeviceRead));
    puts("PASS match-gated pool page, mode selection, pagination and rack/leave confirmation");
}
