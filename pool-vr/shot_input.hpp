#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include "cue.hpp"

namespace poolcue {
// Travel and time-to-peak are available on analog OpenXR triggers.
// Latch a single pace at release. A slow release or long hold does not add power.
inline float bridgeAlong(float separation,float signedReach){
    // Near coincident hands, the rear wrist supplies roll and heading.
    const float lever=std::abs(signedReach);
    return std::clamp((lever-3.f)/15.f,0.f,1.f)*std::clamp(separation/3.f,0.f,1.f);
}
// The grip limits forward travel, not the location of the white's centre.
// A ball just beyond ten scaled units may be touched by the endcap before
// the stop. Only the measured sweep can deliver the hit. This calculation
// is shared by the aiming guide and the trigger release.
enum class Reach { OffLine, Short, Ready };
struct EasyTravel {
    Reach reach=Reach::OffLine;
    float end=0;
};
inline EasyTravel easyTravel(V toBall,V axis,float radius,float from,float cueScale,float clothScale){
    if(!(cueScale>0 && clothScale>0 && radius>0 && std::isfinite(cueScale) &&
         std::isfinite(clothScale) && std::isfinite(radius) && std::isfinite(from) &&
         from<=0 && from>=-8.01f*cueScale && std::abs(dot(axis,axis)-1.f)<.001f))return {};
    const float along=dot(toBall,axis);
    const V side=toBall-axis*along;
    const float clearance=radius*radius-dot(side,side);
    if(!(along>0 && along<=31.5f*clothScale && clearance>=0))return {};
    const float limit=10.f*cueScale;
    const float centre=from+along;
    if(centre-std::sqrt(clearance)>limit)return {Reach::Short,0.f};
    return {Reach::Ready,std::min(centre,limit)};
}
struct FollowThrough {
    uint64_t start=0;
    float drawn=0, finish=0, pace=0, duration=0;
    bool hit=false, canStrike=false;
    // Relative endcap coordinates in world units. A frame can span the
    // centre of the ball. Check that entire segment against a sphere.
    V lastDelta{};
    bool haveDelta=false;
    bool touches(V delta,V axis,float radius){
        const V d=delta-lastDelta;
        const float len2=dot(d,d);
        bool contact=false;
        if(haveDelta&&radius>0&&dot(lastDelta,axis)>0&&dot(d,axis)<0&&len2>.000001f){
            const auto nearest=lastDelta+d*std::clamp(-dot(lastDelta,d)/len2,0.f,1.f);
            contact=dot(nearest,nearest)<=radius*radius;
        }
        lastDelta=delta;haveDelta=true;
        return contact;
    }
    void reset(){*this={};}
    void begin(uint64_t now,float startOffset,float endOffset,float speed,bool aligned=true){
        haveDelta=false;start=now;drawn=startOffset;finish=endOffset;pace=speed;hit=false;canStrike=aligned;
        duration=std::clamp((finish-drawn)/(70.f*speed)*1000.f,85.f,480.f);
    }
    float offset(uint64_t now) const {
        if(!start)return 0;
        float t=std::clamp(float(now-start)/duration,0.f,1.f);
        float travel=drawn+(finish-drawn)*t*t*(3.f-2.f*t);
        if(hit)return travel;
        float returnPhase=std::clamp((float(now-start)-duration-65.f)/160.f,0.f,1.f);
        return travel*(1.f-returnPhase*returnPhase*(3.f-2.f*returnPhase));
    }
    bool returning(uint64_t now)const{return start&&float(now-start)>duration+65.f;}
    bool done(uint64_t now)const{return start&&!hit&&float(now-start)>=duration+225.f;}
};
struct SqueezeShot {
    bool neutral = false, pulling = false;
    float peak = 0;
    uint64_t start = 0, peakAt = 0, last = 0;

    void cancel() { *this = {}; }
    float preview() const {
        if(!pulling||peak<.22f)return 0.f;
        const float rise = float(peakAt-start)*.001f;
        const float depth = std::clamp((peak-.22f)/.78f,0.f,1.f);
        const float rate = std::clamp((peak-.12f)/std::max(.08f,rise)/5.f,0.f,1.f);
        return .22f+3.4f*depth*(.25f+.75f*rate);
    }
    float sample(float travel, uint64_t now, bool guided) {
        if (!guided || !std::isfinite(travel)) { cancel(); return 0; }
        if (last && (now < last || now - last > 150)) cancel();
        last = now;
        travel = std::clamp(travel, 0.f, 1.f);
        if (travel <= .12f) {
            const float pace = preview();
            neutral = true; pulling = false; peak = 0;
            return pace;
        }
        if (!neutral) return 0;
        if (!pulling) { pulling = true; start = now; }
        if (travel > peak) { peak = travel; peakAt = now; }
        return 0;
    }
};
}
