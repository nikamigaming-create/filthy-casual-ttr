#pragma once
#include <algorithm>
#include <cmath>

namespace pete {
struct Expression {
    float jaw=0, wide=0, blink=0, glance=0, gaze=0, brow=0, lift=0, tilt=0, pitch=0, laugh=0;
};
struct Performance {
    float envelope=0, smile=0;
    double previous=0, openAt=-1, laughUntil=-1;
    bool released=true;
    Expression update(double seconds,float toothZ,float width){
        if(!std::isfinite(seconds))return {};
        if(seconds<previous || seconds-previous>.5)*this={};
        if(!std::isfinite(toothZ))toothZ=1.36f;
        if(!std::isfinite(width))width=4.26f;
        const float dt=std::clamp(float(seconds-previous),.001f,.1f);
        previous=seconds;
        // Calibrated on GSEasyPete's lower dental mesh at rest and in speech.
        const float opening=std::clamp((1.36f-toothZ)*1.34f,0.f,1.f);
        const float spread=std::clamp((width-4.26f)*.66f,0.f,1.f);
        const float target=std::min(1.f,opening+.38f*spread);
        envelope+=(target-envelope)*(1-std::exp(-dt*(target>envelope?16.f:4.6f)));
        // Catch the repeated full-open vowels of a chuckle. A fresh, narrow
        // closure between pulses keeps a long vowel from lifting the shoulders.
        if(opening<.37f && width<4.31f)released=true;
        if(released && opening>.84f){
            const double gap=seconds-openAt;
            if(gap>.145 && gap<.46)laughUntil=seconds+.32;
            openAt=seconds;
            released=false;
        }
        const bool repeat=seconds<laughUntil;
        smile+=((repeat?1.f:0.f)-smile)*(1-std::exp(-dt*(repeat?18.f:7.2f)));
        const float t=float(std::fmod(seconds,240.));
        const auto pulse=[](float a,float length){
            return a<0 || a>length ? 0.f:std::sin(3.141593f*a/length);
        };
        float phase=std::fmod(t,10.86f);
        float blink=pulse(phase-.62f,.162f)+pulse(phase-5.15f,.168f)+pulse(phase-8.42f,.14f);
        float aside=pulse(phase-2.07f,1.18f)-.9f*pulse(phase-6.88f,.85f);
        Expression e;
        e.jaw=2.47f*opening;
        e.wide=spread;
        e.laugh=smile;
        e.blink=blink;
        e.glance=.24f*std::sin(t*1.24f)+.88f*aside;
        e.gaze=.08f*std::cos(t*.93f)+.17f*opening-.32f*aside;
        e.brow=.42f*std::sin(t*2.3f)*envelope+.34f*aside;
        e.lift=.48f*opening+.38f*envelope+smile*(.22f+.84f*opening);
        e.tilt=.023f*std::sin(t*1.7f)+envelope*.065f*std::sin(3.46f*t);
        e.pitch=.061f*opening+.042f*envelope*std::cos(t*4.27f)+smile*(.039f+.082f*opening);
        return e;
    }
};
}
