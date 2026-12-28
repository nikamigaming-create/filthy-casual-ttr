#pragma once
// Pure decision, independent of game, XR and the actor scene graph.
namespace fc_prize {
// Joint positions are in the original cue's frame. Each carriage runs inside
// its predecessor. Its world travel includes every earlier joint's motion.
// At zero stroke the front lip of the last sleeve is at +29.74. At full
// extension the ferrule seats at -50.66993332 without moving the grip.
constexpr int sleeves=7;
constexpr float open[sleeves+1]={31.84f,20.53f,9.48f,-2.05f,-13.55f,-25.05f,-36.55f,-50.66993332f};
constexpr float stowed(int i){return open[0]-.30f*i;}
constexpr float travel(int i){return stowed(i)-open[i];}
constexpr int delayMs=151, runMs=371, intervalMs=116;
constexpr int duration=delayMs+runMs+intervalMs*(sleeves-1);
constexpr float ease(int ms){
    if(ms<=0)return 0;
    if(ms>=runMs)return 1;
    const float t=ms/float(runMs);
    return t*t*(3-2*t);
}
struct Stroke {
    float displacement[sleeves+1]{},tail=0;
    float fraction=0;
    int locks=0;
    bool seated=false;
};
inline Stroke solve(int ms){
    Stroke s{};
    s.tail=-4.72f*(1-ease(ms-delayMs));
    for(int i=1;i<=sleeves;++i){
        const float f=ease(ms-delayMs-intervalMs*(i-1));
        s.displacement[i]=s.displacement[i-1]+(1-f)*(travel(i)-travel(i-1));
        if(f==1)++s.locks;
    }
    s.fraction=1-s.displacement[sleeves]/travel(sleeves);
    s.seated=s.locks==sleeves;
    return s;
}
// Milliseconds only advance in the game, with a bounded delta on resume.
// A new object always begins in the compact state. A missed poll may never
// launch the assembly in one frame.
struct Slide {
    unsigned form=0;
    int ms=0;
    bool closing=false;
    unsigned long long last=0;
    void reset(){*this={};}
    void step(unsigned id,unsigned long long now,bool pause,bool stow){
        if(!id){reset();return;}
        if(form!=id||now<last){reset();form=id;last=now;}
        const int dt=pause?0:now-last>65?65:int(now-last);
        last=now;
        if(stow)closing=true;
        ms+=closing?-dt:dt;
        if(ms<0)ms=0;
        if(ms>duration)ms=duration;
    }
};

struct View { bool pinGrip, protect, combat; };
constexpr View decide(bool drawn,bool cue,bool prize,bool rack,bool nearLiveTable,bool fighting,bool pending){
    const bool onTable=drawn&&cue&&rack&&nearLiveTable&&!fighting;
    return {onTable,onTable,drawn&&cue&&prize&&!rack&&!pending};
}
}
