// Build for x86 alongside the simulator. The test needs no headset or game.
#include "../xrsim/xrsim_history.hpp"
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <vector>
struct PoseSample {
    uint64_t index{};
    int64_t displayTime{};
    int head{}, grip{}, localOrigin{};
};
using xrsim::Lookup;
int main(){
    xrsim::DisplayHistory<PoseSample,8> history;
    PoseSample hit{};
    assert(history.find(1,10,hit)==Lookup::WrongSession);
    int matches=0;
    for(int i=1;i<490;++i){
        // Deliberate delays, dropped and duplicate submissions, wraparound,
        // sudden recenter and opposing velocities. First 20 frames are still.
        const auto make=[](int n){return PoseSample{uint64_t(n),int64_t(n)*100,n<21?0:n,n<21?1:-2*n,n/31};};
        auto now=make(i);
        assert(history.publish(1,now));
        assert(!history.publish(1,now));
        assert(!history.publish(1,{uint64_t(i+1),now.displayTime}));
        if(i>8) {
            assert(history.find(1,(i-8)*100,hit)==Lookup::Retired);
            assert(history.find(1,i*100-1,hit)==Lookup::Unknown);
        }
        if(i%11==0) continue;
        for(int delay:{0,1,1,3,7}){
            if(i<=delay)continue;
            const auto prev=make(i-delay);
            assert(history.find(1,prev.displayTime,hit)==Lookup::Exact);
            assert(hit.index==prev.index && hit.displayTime==prev.displayTime);
            assert(hit.head==prev.head && hit.grip==prev.grip && hit.localOrigin==prev.localOrigin);
            if(i>21 && delay)assert(hit.head!=now.head && hit.grip!=now.grip);
            ++matches;
        }
    }
    const auto held=hit;
    assert(history.find(1,60000,hit)==Lookup::Unknown && hit.index==held.index);
    assert(history.find(1,0,hit)==Lookup::Unknown);
    assert(history.find(2,48900,hit)==Lookup::WrongSession);
    assert(history.publish(2,{1,48900,9,11,13}));
    assert(history.find(1,48900,hit)==Lookup::WrongSession);
    assert(history.find(2,48800,hit)==Lookup::Unknown);
    assert(history.find(2,48900,hit)==Lookup::Exact && hit.index==1 && hit.grip==11);
    assert(!history.publish(1,{900,90000}));
    std::printf("%d delayed and current matches, reset and invalid lookups passed\n",matches);
}
