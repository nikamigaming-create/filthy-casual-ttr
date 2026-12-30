#include "../pool-vr/prize_mode.hpp"
#include <cassert>
#include <cmath>
#include <initializer_list>

int main(){
    using namespace fc_prize;
    float fraction=0;
    for(int ms=0;ms<=duration;++ms){
        auto s=solve(ms);
        assert(s.fraction>=fraction-.00001f&&s.fraction<1.0001f);
        for(int i=1;i<=sleeves;++i){
            float joint=open[i]+s.displacement[i]-open[i-1]-s.displacement[i-1];
            assert(joint<-.299f&&joint>=open[i]-open[i-1]-.0001f);
            if(!ms)assert(std::abs(open[i]+s.displacement[i]-stowed(i))<.0001f);
        }
        fraction=s.fraction;
        assert(s.seated==(ms==duration));
    }
    auto closed=solve(0),extended=solve(duration);
    assert(extended.tail==0&&extended.displacement[sleeves]==0);
    assert(52.161f+closed.tail-stowed(sleeves)<18.f);
    for(int hz:{30,60,72,80,90,120,144}){
        Slide a{};
        for(int i=0;i<=2*hz;++i)a.step(1,500+i*1000/hz,false,false);
        assert(solve(a.ms).seated);
        a.step(1,5500,true,true);
        assert(a.closing&&a.ms==duration);
        a.step(1,8750,false,false);
        assert(a.ms==duration-65);
        for(int i=0;i<=2*hz;++i)a.step(1,8750+i*1000/hz,false,false);
        assert(a.ms==0&&a.closing);
        a.step(2,12000,false,false);
        assert(a.ms==0&&!a.closing);
        a.step(2,12052,false,false);
        a.step(0,12106,false,false);
        assert(!a.form&&!a.ms&&!a.closing);
    }
    for(int i=0;i<128;++i){
        bool drawn=i&1,cue=i&2,won=i&4,rack=i&8,nearby=i&16,combat=i&32,starting=i&64;
        auto v=fc_prize::decide(drawn,cue,won,rack,nearby,combat,starting);
        assert(v.pinGrip==v.protect);
        assert(!v.protect||(!v.combat&&drawn&&cue&&rack&&nearby&&!combat));
        if(!drawn||!cue)assert(!v.protect&&!v.combat);
        if(rack||starting||!won)assert(!v.combat);
        if(drawn&&cue&&won&&!rack&&!starting)assert(v.combat);
        if(rack&&nearby&&drawn&&cue&&!combat)assert(v.protect);
    }
}
