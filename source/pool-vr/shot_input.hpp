#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace poolcue {
// Travel and time-to-peak are available on analog OpenXR triggers.
// Latch a single pace at release. A slow release or long hold does not add power.
inline float bridgeAlong(float separation,float signedReach){
    // Near coincident hands, the rear wrist supplies roll and heading.
    const float lever=std::abs(signedReach);
    return std::clamp((lever-3.f)/15.f,0.f,1.f)*std::clamp(separation/3.f,0.f,1.f);
}
struct FollowThrough {
    uint64_t start=0;
    float drawn=0, finish=0, pace=0, duration=0;
    bool hit=false, canStrike=false;
    void reset(){*this={};}
    void begin(uint64_t now,float startOffset,float endOffset,float speed,bool aligned=true){
        start=now;drawn=startOffset;finish=endOffset;pace=speed;hit=false;canStrike=aligned;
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
    float sample(float travel, uint64_t now, bool guided) {
        if (!guided || !std::isfinite(travel)) { cancel(); return 0; }
        if (last && (now < last || now - last > 150)) cancel();
        last = now;
        travel = std::clamp(travel, 0.f, 1.f);
        if (travel <= .12f) {
            const float rise = float(peakAt - start) * .001f;
            const float depth = std::clamp((peak - .22f) / .78f, 0.f, 1.f);
            const float rate = std::clamp((peak - .12f) / std::max(.08f, rise) / 5.f, 0.f, 1.f);
            const float pace = pulling && peak >= .22f ? .22f + 3.4f * depth * (.25f + .75f * rate) : 0.f;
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
