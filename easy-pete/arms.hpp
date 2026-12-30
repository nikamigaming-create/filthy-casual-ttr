#pragma once
#include "../scene_adapter.hpp"
#include <array>
#include <cstdio>

// Move only the new model. Use wrist and elbow targets from the running
// animation and leave the skeleton, collision and furniture pivots untouched.
namespace pete {
using namespace scene;
inline float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline Vec unit(Vec v,Vec fallback={0,0,1}){
    const float len=distance(v,{});
    return len>.0001f && std::isfinite(len)?v*(1.f/len):fallback;
}
inline Vec lerp(Vec a,Vec b,float t){return a+(b-a)*t;}
inline float ease(float t){
    t=std::clamp(t,0.f,1.f);
    return t*t*(3-2*t);
}
struct Tap {
    float reach=0,contact=0;
    static Tap at(float t){
        Tap beat;
        beat.reach=ease((t-1.02f)/.71f)-ease((t-2.76f)/.54f);
        for(float hit:{2.13f,2.533f}){
            // Accelerate on the way in. Rebound more slowly.
            float u=(t-hit)/(t<hit?.139f:.195f);
            beat.contact+=ease(1-std::abs(u));
        }
        return beat;
    }
};
struct Path {
    Vec shoulder,elbow,wrist;
    Vec sample(float u)const{
        // Round just the bend so it still reads as Pete's original gesture.
        constexpr float span=.22f;
        if(u<.5f-span)return lerp(shoulder,elbow,2*u);
        if(u>.5f+span)return lerp(elbow,wrist,2*u-1);
        const float t=(u-.5f+span)/(span*2);
        Vec a=lerp(elbow,shoulder,span*2);
        Vec b=lerp(elbow,wrist,span*2);
        return lerp(lerp(a,elbow,t),lerp(elbow,b,t),t);
    }
    std::array<Vec,13> sleeves()const{
        // Arc length parameterization keeps the rings equally spaced even
        // when the original human hand travels up to the robot's chest.
        std::array<Vec,49> points{};
        std::array<float,49> length{};
        points[0]=shoulder;
        for(unsigned i=1;i<points.size();i++){
            points[i]=sample(i/48.f);
            length[i]=length[i-1]+distance(points[i],points[i-1]);
        }
        unsigned segment=1;
        std::array<Vec,13> result{};
        for(unsigned i=0;i<result.size();i++){
            const float d=i/12.f*length.back();
            while(segment+1<points.size() && length[segment]<d)++segment;
            float t=(d-length[segment-1])/std::max(.00001f,length[segment]-length[segment-1]);
            result[i]=lerp(points[segment-1],points[segment],std::clamp(t,0.f,1.f));
        }
        return result;
    }
};
inline Transform orient(const Transform& frame,Vec pos,Vec forward,Vec side){
    const Vec z=unit(rotate(frame,forward));
    Vec y=cross(z,rotate(frame,side));
    if(dot(y,y)<.0001f)y=cross(z,std::abs(z.x)<.8f?Vec{1,0,0}:Vec{0,1,0});
    y=unit(y);
    const Vec x=cross(y,z);
    return {{{x.x,y.x,z.x},{x.y,y.y,z.y},{x.z,y.z,z.z}},frame.p+rotate(frame,pos)*frame.scale,frame.scale};
}

inline void animateArm(void* root,const Transform& body,bool right,Tap beat,float laugh){
    if(!std::isfinite(body.scale)||body.scale<.01f)return;
    const float sign=right?1.f:-1.f;
    auto part=[&](const char* suffix){
        char key[48];
        std::snprintf(key,sizeof key,"FCEP_%c%s",right?'R':'L',suffix);
        return find(root,key);
    };
    const auto target=[&](void* prop){
        return inverseRotate(body,world(parent(prop)).p-body.p)*(1/body.scale);
    };
    auto forearm=part("Forearm"),hand=part("Hand");
    void* fingers[]={part("Thumb1"),part("Finger1"),part("Finger3")};
    if(!parent(forearm)||!parent(hand))return;
    for(auto finger:fingers)if(!parent(finger))return;
    Vec elbow=target(forearm),wrist=target(hand);
    Vec f1=target(fingers[1]),f3=target(fingers[2]);
    Vec palm=unit((f1+f3)*.5f-wrist,{0,0,-1});
    Vec across=unit(f1-f3,{1,0,0});
    elbow.x=sign*std::max(21.8f,sign*elbow.x+4.4f+1.4f*laugh);
    wrist.x+=sign*1.83f;
    if(right && beat.reach>0){
        const float swing=beat.reach;
        elbow=lerp(elbow,{27.68f-2.8f*beat.contact,12.24f,-5.4f},swing);
        wrist=lerp(wrist,{14.8f-6.64f*beat.contact,31.95f-7.83f*beat.contact,
                          5.65f-4.6f*beat.contact},swing);
        palm=unit(lerp(palm,{-.746f,-.663f,-.071f},swing));
        across=unit(lerp(across,{0,0,1},swing));
    }
    const Path path{{sign*19.24f,-.76f,4.97f},elbow,wrist};
    auto centres=path.sleeves();
    for(int i=0;i<13;++i){
        char label[16];
        std::snprintf(label,sizeof label,"Hose%02d",i);
        auto link=part(label);
        if(!link)continue;
        Vec tangent=centres[std::min(i+1,12)]-centres[std::max(i-1,0)];
        setWorld(link,orient(body,centres[i],tangent,{0,1,0}));
    }
    auto bell=orient(body,wrist,palm,across);
    setWorld(hand,bell);
    for(int i=0;i<3;++i){
        float k=float(i-1);
        auto digit=orient(bell,{3.42f*k,0,5.78f},{.093f*k,.18f,1},{1,0,0});
        setWorld(fingers[i],digit);
    }
}
}
