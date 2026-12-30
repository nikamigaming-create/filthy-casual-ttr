// Independent shot preview only. The game's own referee still adjudicates every rack.
#include "../pool-vr/rotation.hpp"
#include "../pool-vr/guests/footing.hpp"
#include "../pool-vr/guests/slate.hpp"
#include "../pool-vr/guests/turn.hpp"
#include <cstdio>
#include <cassert>
using poolplan::V;
using poolplan::Table;
static Table rack(){
    const V spots[]={{250,250},{707.392,250},{728.696,237.7},{728.696,262.3},
        {750,225.4},{750,274.6},{771.304,237.7},{771.304,262.3},{792.608,250},{750,250}};
    Table balls{};
    for(int i=0;i<=9;++i)balls[i]={spots[i],{},true};
    return balls;
}
int main(){
    {
        using namespace guest_turn;
        // A failure on the final white and a mid-rack failure have the
        // same rule. No extra shot and no transfer from a watched match.
        for(int guest:{VersusPete,VersusChet}){
            for(int n=0;n<Retries;++n)assert(onMiss(4,guest,1,n)==Outcome::Retry);
            assert(onMiss(4,guest,1,Retries)==Outcome::Pass);
            assert(onMiss(4,guest,0,Retries)==Outcome::End);
            for(int shot:{0,5,9,12}){
                assert(canYield(guest,1,1,1,shot,shot,shot-1,false,false));
                assert(!canYield(guest,0,1,1,shot,shot,shot-1,false,false));
                assert(!canYield(guest,1,1,1,shot,shot,shot,false,false));
                assert(!canYield(guest,1,1,1,shot,shot-1,shot-1,false,false));
                assert(!canYield(guest,1,0,1,shot,shot,shot-1,false,false));
                assert(!canYield(guest,1,-1,-1,shot,shot,shot-1,false,false));
                assert(!canYield(guest,1,1,1,shot,shot,shot-1,true,false));
                assert(!canYield(guest,1,1,1,shot,shot,shot-1,false,true));
            }
        }
        assert(onMiss(2,0,1,Retries)==Outcome::Pass);
        assert(onMiss(4,Watch,1,Retries)==Outcome::End);
        assert(onMiss(4,0,1,Retries)==Outcome::End);
        assert(!canYield(Watch,1,0,0,5,5,4,false,false));
        assert(!canYield(Watch,0,0,0,5,5,4,false,false));
    }
    {
        rail::Walk leg;
        for(int i=0;i<160;i++)assert(!leg.blocked(280.f-i,0.05f));
        for(int i=0;i<90;i++)leg.blocked(i%2?140.f:165.f,0.05f);
        assert(leg.blocked(140.f,0.06f));
        assert(!leg.blocked(100.f,0.06f));
        leg={};
        assert(!leg.blocked(200.f,0.06f));
    }
    {
    rail::Memory busy;
    rail::Pt p{},q{161.74f,-179.265f},axis{.5371f,.8435f};
    // Regression for the open upper end, where an actor stopped short
    // with only 47.65 units of reach on the six.
    assert(rail::choose(p,{180,0},{1,0},53.f,0,busy,0,[](rail::Pt){return true;}));
    assert((180-p.x-29)*.95f>=50);
    busy.block(p,1.f,15.f);
    assert(rail::choose(p,{180,0},{1,0},53.f,0,busy,2,[](rail::Pt){return true;}));
    assert(busy.avoids(p,2));
    busy={};
    auto aisle=[](rail::Pt v){return std::hypot(v.x-104.f,v.y+239.f)>19.f&&v.x<146;};
    assert(rail::choose(p,q,axis,71.3f,0,busy,1,aisle));
    assert(std::hypot(p.x-104,p.y+239)>32);
    busy.block(p,1.f);
    assert(!busy.avoids(p,2.f)&&busy.avoids(p,13.f));
    assert(!rail::choose(p,q,axis,71.3f,0,busy,2,[](rail::Pt){return false;}));
    // On the six Sunny tried to walk through the west long rail.
    rail::Passage path;
    const rail::Pt west{116.4f,-161.2f},east{310,-102};
    auto clear=[](rail::Pt){return true;};
    assert(rail::around(path,west,east,0,clear));
    assert(path.leg==1&&path.corner.x<146&&path.corner.y>-25&&path.across.x>208);
    assert(path.goal.x==east.x&&path.goal.y==east.y);
    assert(rail::around(path,east,west,1,clear));
    assert(path.corner.x>270&&path.corner.y<-311&&path.across.x<208);
    assert(rail::around(path,west,east,0,[](rail::Pt p){return p.y<-311;}));
    assert(path.corner.y<-311);
    assert(!rail::around(path,west,east,0,[](rail::Pt){return false;}));
    assert(!rail::around(path,west,{95,-248},0,clear));
    assert(!rail::around(path,{115,3},east,0,clear));
    int xi,di;
    assert(rail::fit(151.19f,33.26f,1,xi,di)&&xi==12&&di==20);
    assert(rail::fit(151.49f,32.90f,1,xi,di)&&xi==12&&di==20);
    assert(!rail::fit(152.40f,33.26f,1,xi,di));
    assert(!rail::fit(151.19f,33.26f,1/.95f,xi,di));
    assert(rail::fit(180,-30,1,xi,di)&&xi==0&&di==26);
    // Oracle O1: TableBox exclusion prevents any human or EZ-PZ robot stance inside the 115x62 rail + body radius.
    const rail::TableBox humanBox{{0.f,0.f},1.f,0.f,1.f,22.f};
    const rail::TableBox robotBox{{0.f,0.f},1.f,0.f,1.f,28.f};
    // Rotated tour tables have no connection to the Prospector's coordinates.
    for(int angle=0;angle<360;angle+=15){
        const float radians=angle*.01745329252f;
        const float sn=std::sin(radians),cs=std::cos(radians);
        const rail::TableBox table{{-730,810},cs,sn,1.f,22.f};
        auto world=[&](float x,float y){return rail::Pt{-730+x*cs+y*sn,810+y*cs-x*sn};};
        auto first=world(0,-126),last=world(0,126);
        rail::Passage trip{};
        assert(rail::bypass(trip,first,last,0,clear,table));
        assert(table.outside(trip.corner)&&table.outside(trip.across));
        assert(trip.leg==1 && trip.goal.x==last.x);
        assert(!rail::bypass(trip,first,last,1,[](rail::Pt){return false;},table));
        assert(!rail::bypass(trip,first,world(0,0),0,clear,table));
        assert(!rail::bypass(trip,first,world(78,-114),0,clear,table));
        assert(rail::bypass(trip,world(-175,0),world(175,0),0,clear,table));
    }
    assert(!humanBox.outside({0.f,0.f})&&!humanBox.outside({115.f,0.f})&&!humanBox.outside({136.f,0.f}));
    assert(humanBox.outside({137.5f,0.f})&&!robotBox.outside({137.5f,0.f})&&robotBox.outside({143.5f,0.f}));
    // Mid-table cue ball shooting along +X: base=80 would place feet inside the table if not pushed out.
    busy={};
    assert(rail::choose(p,{0.f,0.f},{1.f,0.f},80.f,0.f,busy,0.f,clear,humanBox));
    assert(humanBox.outside(p)&&humanBox.clearance(p)>=22.f);
    assert(rail::choose(p,{0.f,0.f},{1.f,0.f},80.f,0.f,busy,0.f,clear,robotBox));
    assert(robotBox.outside(p)&&robotBox.clearance(p)>=28.f);
    // Mid-table diagonal shot: ensure EZ-PZ never clips a corner or long rail.
    assert(rail::choose(p,{20.f,10.f},{.7071f,.7071f},70.f,0.f,busy,0.f,clear,robotBox));
    assert(robotBox.outside(p)&&robotBox.clearance(p)>=28.f);
    }
    assert(saloon_slate::choice(13,false)==1&&saloon_slate::choice(13,true)==3);
    assert(saloon_slate::choice(14,false)==4&&saloon_slate::choice(14,true)==4);
    assert(saloon_slate::choice(15,false)==0&&saloon_slate::choice(15,true)==2);
    auto invalid=rack();
    assert(!nine::decide(invalid,0,0).valid()&&!nine::decide(invalid,10,0).valid());
    invalid[0].live=false;
    assert(!nine::decide(invalid,1,0).valid());
    for(int skill:{0,1,2})for(int first:{0,1,2}){
        Table b=rack();
        int seat=first,lowest=1,shot=0;
        std::printf("Preview skill=%d first=%d ",skill,first);
        for(;shot<44 && b[9].live;shot++){
            while(lowest<=9 && !b[lowest].live)++lowest;
            assert(lowest<=9);
            const auto original=b;
            auto p=nine::decide(b,lowest,shot,seat,skill);
            assert(p.valid() && std::abs(poolplan::length(p.direction)-1.)<1e-6);
            for(int i=0;i<10;i++)assert(b[i].live==original[i].live && poolplan::length(b[i].p-original[i].p)<1e-6);
            assert(nine::reach(b[0].p,p.direction)<176.);
            if(!shot)assert(p.first==1);
            b[0].v=p.direction*p.pace;
            poolplan::Result result;
            result.pockets.fill(-1);
            for(int j=0;j<1500&&poolplan::step(b,1./120.,&result);++j){}
            bool pot=false;
            for(int i=1;i<10;++i)if(result.pockets[i]>=0)pot=true;
            bool foul=!b[0].live||result.firstHit!=lowest;
            std::printf("%c%c", "PCS"[seat],foul?'!':pot?'+':'-');
            if(!b[9].live)break;
            if(!pot || foul)seat=seat==2?(first==1?1:0):2;
            if(foul){
                while(!b[lowest].live)++lowest;
                auto q=nine::spot(b,lowest);
                assert(q.x>12&&q.x<988&&q.y>12&&q.y<488);
                b[0]={q,{},true};
            }
        }
        std::printf(" %d attempts\n",shot+1);
        assert(!b[9].live);
    }
    std::puts("PASS legal opening, reachable unit vectors, fallback, ball in hand and preview racks");
}
