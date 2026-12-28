#include "../vehicle-vr/selection.hpp"
#include <cassert>
#include <cstdio>

int main(){
    using namespace vehicle_selection;
    for(unsigned offer=0;offer<8;++offer){
        const unsigned selected=(offer&3)|((offer&4)?12u:0u);
        assert(allowed(false,offer&1,offer&2,offer&4)==15);
        assert(allowed(true,offer&1,offer&2,offer&4)==selected);
        for(unsigned request=0;request<8;++request){
            const unsigned both=request&offer;
            const auto result=enabled(selected,request&1,request&2,request&4);
            assert(result==((both&3)|((both&4)?12u:0u)));
        }
    }
    puts("Passed 64 travel configurations and legacy startup");
}
