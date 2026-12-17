#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cassert>
#include <limits>
#include "../easy-pete/expression.hpp"
#include "../easy-pete/arms.hpp"

int main(){
    using namespace pete;
    Performance voice;
    assert(voice.update(1,1.36f,4.23f).jaw==0);
    auto open=voice.update(1.025,.49f,5.74f);
    assert(open.jaw>2.46f && open.wide>.95f);
    for(int i=0;i<80;i++)assert(voice.update(1.05+i*.015,.49f,5.74f).laugh==0);
    int pulses=0;
    for(int i=0;i<5;++i){
        for(int j=0;j<17;++j){
            auto e=voice.update(4+i*.255+j*.015,j<11?.49f:1.36f,j<11?4.41f:4.23f);
            if(j==9 && e.laugh>.85f && e.lift>1.7f)pulses++;
            assert(std::isfinite(e.gaze) && e.jaw>=0 && e.jaw<=2.47f);
        }
    }
    assert(pulses>=4);
    auto reset=voice.update(15,1.36f,4.23f);
    assert(reset.lift==0 && reset.jaw==0 && reset.laugh==0);
    const float bad=std::numeric_limits<float>::quiet_NaN();
    assert(voice.update(15.01,bad,bad).jaw==0);
    assert(voice.update(3,1.36f,4.23f).laugh==0);
    assert(Tap::at(2.13f).contact==1 && Tap::at(2.533f).contact==1);
    assert(Tap::at(1.8f).reach==1 && Tap::at(3.33f).reach==0);
    const Transform frame={{{1,0,0},{0,1,0},{0,0,1}},{1,2,3},1};
    for(float side:{-1.f,1.f}){
        for(float dy:{5.f,15.f,29.f}){
            Path path{{19.24f*side,-.76f,4.97f},{22.5f*side,7.f,-9.f},{10.f*side,dy,-6.f}};
            auto points=path.sleeves();
            assert(distance(points.front(),path.shoulder)<.001f && distance(points.back(),path.wrist)<.001f);
            for(int i=1;i<13;i++){
                float gap=distance(points[i],points[i-1]);
                assert(gap>.5f && gap<5.f);
                auto pose=orient(frame,points[i],points[i]-points[i-1],{0,1,0});
                auto z=rotate(pose,{0,0,1});
                assert(std::abs(dot(z,z)-1)<.0001f);
                assert(std::abs(dot(z,rotate(pose,{1,0,0})))<.0001f);
                assert(dot(z,points[i]-points[i-1])>.99f*gap);
            }
        }
    }
    puts("PASS: mouth, laugh, idle reset, twin hits, socket/wrist endpoints and right-handed link frames");
}
