#include "../xrsim/xrsim_render_margin.hpp"
#include <cassert>
#include <cstdio>

int main(){
    using namespace xrsim;
    int passed=0;
    for (int side=0;side<2;++side) {
        const Fov lens{deg2rad(side?-44.f:-54.f),deg2rad(side?54.f:44.f),deg2rad(55),deg2rad(-55)};
        const Fov request=render_fov(lens,3);
        assert(request.angleLeft==lens.angleLeft && request.angleRight==lens.angleRight);
        assert(lens.angleUp==deg2rad(55) && lens.angleDown==deg2rad(-55));
        assert(render_fov(lens,7).angleUp==lens.angleUp);
        assert(render_fov(lens,0).angleUp==lens.angleUp);
        assert(std::abs(rad2deg(request.angleUp)-58)<.0001f);
        Fov game=lens;
        game.angleLeft=deg2rad(side?-59.5f:-64.6f);
        game.angleRight=deg2rad(side?64.6f:59.5f);
        auto content=render_fov(game,3);
        assert(std::abs(projection_clearance(lens,game,quat_identity()))<1e-6f);
        for(int t=-120;t<=120;++t){
            const Quat delta=quat_from_ypr(0,deg2rad(t*.1f),0);
            if(t) assert(projection_clearance(lens,game,delta)<0);
            const float value=projection_clearance(lens,content,delta);
            if(std::abs(t)<30) assert(value>0);
            else if(std::abs(t)>30) assert(value<0);
            else assert(std::abs(value)<.00001f);
            ++passed;
        }
        for(int i=-12;i<=12;++i){
            const Quat turn=quat_from_ypr(deg2rad(i*.1f),0,deg2rad(-i*.08f));
            assert(projection_clearance(lens,content,turn)>0);
            ++passed;
        }
        assert(projection_clearance(lens,content,quat_from_ypr(deg2rad(36),0,0))<0);
        assert(projection_clearance(lens,content,quat_from_ypr(deg2rad(180),0,0))<0);
        assert(projection_clearance(lens,Fov{},quat_identity())<0);
    }
    printf("Both eyes: %d requested and unmodified display frusta checked\n",passed);
}
