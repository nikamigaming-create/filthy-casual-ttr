#pragma once
#include <array>
#include <cmath>
#include <algorithm>

namespace rail {
struct Pt {float x,y;};
struct TableBox {
    Pt center{};
    float cs=1.f,sn=0.f,scale=0.f,margin=0.f;
    float clearance(Pt p)const{
        if(scale<=0.f)return 1e6f;
        const float dx=p.x-center.x,dy=p.y-center.y;
        const float lx=(dx*cs-dy*sn)/scale;
        const float ly=(dx*sn+dy*cs)/scale;
        return std::max(std::abs(lx)-115.f,std::abs(ly)-62.f);
    }
    bool outside(Pt p)const{
        return scale<=0.f||clearance(p)>=margin;
    }
};
// Use the nearest *existing* animation. At an edge the error can be
// mostly lateral and still fit within a normal half-cell diagonal.
inline bool fit(float reach,float lateral,float scale,int& xi,int& di){
    if(!std::isfinite(reach)||!std::isfinite(lateral)||reach<46||reach>184||std::abs(lateral)>34)return false;
    xi=std::clamp(int(std::lround((lateral+30.f)/5.f)),0,12);
    di=std::clamp(int(std::lround((reach-50.f)/5.f)),0,26);
    return scale*std::hypot(reach-(50+5*di),lateral-(-30+5*xi))<=3.54f;
}
struct Block {Pt center;float radius,expires;};
struct Memory {
    std::array<Block,6> recent{};
    unsigned cursor=0;
    void block(Pt bad,float time,float rad=34.f){
        recent[cursor++%recent.size()]={bad,rad,time+11.f};
    }
    bool avoids(Pt p,float time)const{
        for(auto& b:recent)if(b.expires>time&&std::hypot(p.x-b.center.x,p.y-b.center.y)<b.radius)return false;
        return true;
    }
};
// The Prospector Saloon navmesh sometimes steers an actor into the long
// cushion while heading to the other aisle. Pick two intermediate travel
// destinations around a short rail. Neither destination is a shooting mark.
struct Passage {
    Pt corner{},across{},goal{};
    unsigned leg=0;
};
template<class Floor>
bool around(Passage& route,Pt feet,Pt goal,unsigned attempt,Floor supported,TableBox table={}){
    const bool east=feet.x>270.f;
    if(!(east?goal.x<146.f:feet.x<146.f&&goal.x>270.f))return false;
    if(feet.y> -35.f||feet.y< -301.f)return false;
    const bool north=(feet.y+goal.y>-336.f)!=(attempt%2!=0);
    auto good=[&](Pt p){
        if(!table.outside(p))return false;
        for(auto d:{Pt{},Pt{12,0},Pt{-12,0},Pt{0,12},Pt{0,-12}})
            if(!supported({p.x+d.x,p.y+d.y}))return false;
        return true;
    };
    for(bool top:{north,!north}){
        for(float y:{top?7.f:-343.f,top?-4.f:-332.f}){
            Pt mid{east?175.f:241.f,y};
            if(!good(mid))continue;
            for(float x:{east?322.f:94.f,east?305.f:111.f,east?343.f:73.f}){
                if(!good({x,y}))continue;
                route={{x,y},mid,goal,1};
                return true;
            }
        }
    }
    return false;
}
// A shortlist of feet positions for an unchanged shot. The movement package
// still has to reach one. Ground samples never authorize a stroke by themselves.
template<class Floor>
bool choose(Pt& p,Pt white,Pt direction,float base,float extra,
            Memory const& obstacles,float now,Floor supported,TableBox table={}){
    int inspected=0;
    // Travel may settle up to 29 units short. Start at least 82 units
    // back so the shortest (50 unit) pose also fits a 1.00-scale actor.
    float first=std::clamp(base+extra,82.f,158.f);
    for(float shift:{0.f,19.f,35.f,-13.f,51.f,-24.f,67.f,-38.f}){
        float along=first+shift;
        if(along<50||along>175)continue;
        for(float across:{0.f,16.f,-16.f,24.f,-24.f}){
            Pt target={white.x-along*direction.x+across*direction.y,
                       white.y-along*direction.y-across*direction.x};
            if(!table.outside(target))continue;
            if(!obstacles.avoids(target,now))continue;
            if(++inspected>28)return false;
            bool clear=true;
            for(auto delta:{Pt{0,0},Pt{18,0},Pt{-18,0},Pt{0,18},Pt{0,-18},
                             Pt{14,14},Pt{-14,14},Pt{14,-14},Pt{-14,-14}}){
                if(!supported(Pt{target.x+delta.x,target.y+delta.y})){clear=false;break;}
            }
            if(clear){p=target;return true;}
        }
    }
    return false;
}
}
