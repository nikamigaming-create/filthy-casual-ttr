#include "../pool-vr/tour/ticket.hpp"
#include "../pool-vr/tour/stance.hpp"
#include <cassert>
#include <limits>
#include <cstdio>

using namespace fc_tour;

static void check(Seat a){
    Ticket t;
    assert(!t.close(a,true,0,1,false));
    t.start(a);
    assert(t.close(a,true,0,9,false));
    assert(!t.close(a,true,0,9,false));
    for(int i=0;i<9;++i){
        t.start(a);
        Seat b=a;
        if(i==0)b.actor++;
        if(i==1)b.generation++;
        if(i==2)b.table++;
        if(i==3)b.number++;
        if(i==4)b.mode++;
        if(i==5)b.guest++;
        if(i==6)b.rules++;
        assert(!t.close(b,i!=7,i==8?1:0,7,false));
        assert(!t.close(a,true,0,7,false));
    }
    t.start(a);assert(!t.close(a,true,0,0,false));
    t.start(a);assert(!t.close(a,true,0,9,true));
    t.start(a);t={};assert(!t.close(a,true,0,9,false));
}

int main(){
    assert(!supported(1.f,false,false)&&supported(1.f,true,false)&&supported(1.f,false,true));
    assert(!supported(1.15f,true,false)&&!supported(.85f,true,false));
    assert(!supported(std::numeric_limits<float>::quiet_NaN(),true,false));
    assert(!supported(1.12f,true,false)&&!supported(1.11f,false,false));
    assert(level(1.11f,1.5f,true)&&!level(1.11f,-1.f,true));
    for(int i=90;i<=111;++i) {
        float human=float(i)/100;
        assert(supported(human,true,false)&&level(human,0,true));
        assert(std::abs(correction(human,.5f)+56.5f-height*rig(human,true))<.0001f);
    }
    assert(!level(1.f,9.f,true)&&!level(1.1f,-4.f,true)&&!level(.95f,2,false));
    for(unsigned rules=0;rules<=2;++rules)check({5,Saloon,SunnyRef,Sunny,2,0,rules});
    check({7,Saloon,PeteRef,Pete,4,13,1});
    check({8,Saloon,ChetRef,Chet,4,14,1});
    for(unsigned i=4;i<256;i++)
        for(unsigned rules=0;rules<=2;rules++)check({3,0x301122,0x601234,i,2,0,rules});
    Seat invalid[]={{1,Saloon,PeteRef,Pete,4,15,1}, {1,Saloon,ChetRef,Chet,4,13,1},
        {1,Saloon,PeteRef,Pete,4,0,1},{1,Saloon,SunnyRef,Sunny,4,0,1},{1,Saloon,SunnyRef,Sunny,1,0,1},
        {1,Saloon,SunnyRef,Sunny,3,0,1},{1,Saloon,PeteRef,Sunny,2,0,0},{1,Saloon,SunnyRef,8,2,0,0},
        {1,0,0x301123,23,2,0,1},{1,Saloon,0,4,2,0,0},{0,Saloon,SunnyRef,Sunny,2,0,0},
        {1,Saloon,0x12345,4,2,0,3},{1,0x3,PeteRef,Pete,4,13,1},{1,Saloon,PeteRef,Pete,4,13,0}};
    for(auto a:invalid){Ticket t;t.start(a);assert(!t.close(a,true,0,8,false));}
    puts("PASS 761 valid ticket combinations, 14 invalid routes, replay, quit, loss, reload and identity changes");
}
