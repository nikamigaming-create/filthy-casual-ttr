#pragma once
#include <openxr/openxr.h>
#include "xrsim_math.h"
#include <algorithm>

namespace xrsim {

// An opt-in request for extra *rendered* pixels. The virtual display, both
// eye poses, controller spaces, sub-images, quads and output lens are unchanged.
// TTWVR already submits lateral overscan. Its vertical limit usually coincides
// with the last display ray, leaving no room to reproject a late view.
inline Fov render_fov(Fov display,float verticalDegrees) {
    if (!(verticalDegrees>0 && verticalDegrees<=6)) return display;
    const float extra=deg2rad(verticalDegrees);
    if (display.angleUp+extra>=deg2rad(85) || display.angleDown-extra<=deg2rad(-85))
        return display;
    display.angleUp+=extra;
    display.angleDown-=extra;
    return display;
}

// Minimum signed distance from a display corner to the submitted frustum,
// in normalized sub-image coordinates. A nonnegative value guarantees that
// every ray intersects the projection. The four half-planes are convex.
// Use the same rotation and FOV convention as PSProjection, including roll.
inline float projection_clearance(Fov display,Fov content,const Quat& relative) {
    const float x0=tanf(content.angleLeft),x1=tanf(content.angleRight);
    const float y0=tanf(content.angleDown),y1=tanf(content.angleUp);
    if (!(x1>x0 && y1>y0)) return -1.f;
    float minimum=1.f;
    for (float x : {tanf(display.angleLeft),tanf(display.angleRight)}) {
        for (float y : {tanf(display.angleDown),tanf(display.angleUp)}) {
            const Vec3 d=quat_rotate(relative,v3_norm({x,y,-1.f}));
            if (!(d.z<-.0001f)) return -1.f;
            const float u=(d.x/-d.z-x0)/(x1-x0);
            const float v=(d.y/-d.z-y0)/(y1-y0);
            if (!std::isfinite(u) || !std::isfinite(v)) return -1.f;
            minimum=std::min(minimum,std::min(std::min(u,1-u),std::min(v,1-v)));
        }
    }
    return minimum;
}

} // namespace xrsim
