#pragma once
#include <cmath>

namespace fc_tour {
// The motion bank is authored against the 0.95-scale adult rig. Step on
// the original floor in normalized reach coordinates, then tilt the cue
// around the grip. No edits to race, skeleton or reference scale.
constexpr float reference=.95f, height=56.f;
inline bool supported(float scale,bool local,bool guest){
    if(!std::isfinite(scale))return false;
    // Charon's live adult skeleton is 1.11. Keep the same 10-unit maximum
    // grip correction and require a real swept shot for visible contact.
    if(local)return scale>=.90f && scale<=1.1101f;
    return std::abs(scale-reference)<=.005f || (guest&&std::abs(scale-1.f)<=.005f);
}
inline float rig(float scale,bool adjusted){return adjusted?scale/reference:1.f;}
inline float correction(float scale,float cloth){
    return height*(scale/reference-1.f)-cloth;
}
inline bool level(float scale,float cloth,bool local){
    if(!std::isfinite(cloth))return false;
    if(!local)return std::abs(cloth)<1.35f;
    return supported(scale,true,false)&&std::abs(cloth)<6.f && std::abs(correction(scale,cloth))<=10.f;
}
}
