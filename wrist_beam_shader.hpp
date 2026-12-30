#pragma once

// Coordinates are relative to the current eye in both compositors. Clip the
// viewing ray to the finite cone and the first visible surface before sampling
// scattering. The shader has fixed cost regardless of the lamp's reach.
inline constexpr char wristBeamShader[] = R"HLSL(
float fcScatter(float3 delta,float3 axis,float outer,float reach) {
    float distance=max(length(delta),.001);
    return smoothstep(outer,lerp(outer,1,.5),dot(delta,axis)/distance)*
           (1-smoothstep(.15,1,distance/reach));
}
float fcVisibility(sampler2D depths, float4 q, float2 slope);
float fcAir(float3 viewRay, float stop, float3 lens, float3 axis, float outer,
            float reach, sampler2D depths, float4x4 shadow, float shadowed) {
    float axial = dot(viewRay,axis);
    float startAxis = -dot(lens,axis);
    float lo = 0, hi = min(stop,reach+length(lens));
    if (abs(axial) < .00001) {
        if (startAxis <= 0 || startAxis >= reach) return 0;
    } else {
        float2 ends = (float2(0,reach)-startAxis)/axial;
        lo = max(lo,min(ends.x,ends.y));
        hi = min(hi,max(ends.x,ends.y));
    }
    if (hi <= lo) return 0;
    // Inside the cone when a*t*t + 2*b*t + c <= 0.
    float k = outer*outer;
    float a = k-axial*axial;
    float b = -k*dot(viewRay,lens)-axial*startAxis;
    float c = k*dot(lens,lens)-startAxis*startAxis;
    if (abs(a)<.000001) {
        if (abs(b)<.000001) { if (c>0) return 0; }
        else if (b>0) hi=min(hi,-.5*c/b);
        else lo=max(lo,-.5*c/b);
    } else {
        float disc=b*b-a*c;
        if (disc<0) { if (a>0) return 0; }
        else {
            float root=sqrt(max(0,disc));
            float2 ends=(float2(-root,root)-b)/a;
            float t0=min(ends.x,ends.y), t1=max(ends.x,ends.y);
            if (a>0) { lo=max(lo,t0); hi=min(hi,t1); }
            else if (axial>0) lo=max(lo,t1);
            else hi=min(hi,t0);
        }
    }
    if (hi<=lo) return 0;
    // Integrate where the light in the column contributes. A long segment's
    // geometric midpoint can be far beyond the bright portion of the shaft.
    float weight=1-exp2(-(hi-lo)/75);
    // Occlude each sample with the lamp's shadow map so the shaft cannot show
    // through walls or rocks. Four taps keep the cost fixed.
    float4 q=float4(.125,.375,.625,.875);
    float4 t=lo-75*log2(1-q*weight);
    float sum=0;
    [unroll] for(int i=0;i<4;++i){
        float3 p=viewRay*t[i]-lens;
        float v=1;
        if(shadowed>0)v=fcVisibility(depths,mul(shadow,float4(viewRay*t[i],1)),float2(0,0));
        sum+=v*fcScatter(p,axis,outer,reach);
    }
    return .0475*weight*.5*sum;
}
// The map stores perspective depth with a one-unit near plane. A constant
// depth bias would erase a grass blade's shadow as the wrist moves away.
float fcBias(float axialDistance) {
    float worldBias=.28+.003*axialDistance;
    return clamp(worldBias/max(1,axialDistance*axialDistance),.000002,.0007);
}
// Match each of the four map samples to the receiver depth at that texel.
// Comparing all four against the pixel centre puts a repeating dark fringe
// across a continuous plane when the light strikes it at a shallow angle.
float2 fcReceiverSlope(float4 q) {
    float3 p=q.xyz/max(q.w,.00001);
    float3 dx=ddx(p),dy=ddy(p);
    float determinant=dx.x*dy.y-dx.y*dy.x;
    float2 slope=float2(dx.z*dy.y-dy.z*dx.y,dx.x*dy.z-dy.x*dx.z);
    float limit=.12/max(q.w,1);
    if(abs(determinant)<1e-12 || max(abs(ddx(q.w)),abs(ddy(q.w)))>.1*max(q.w,1))return 0;
    return clamp(slope*(float2(2,-2)/512)/determinant,-limit,limit);
}
float fcVisibility(sampler2D depths, float4 q, float2 slope) {
    float3 p=q.xyz/max(q.w,.00001);
    if(q.w<=0 || p.z<=0 || p.z>=1 || max(abs(p.x),abs(p.y))>=1) return 1;
    float2 uv=p.xy*float2(.5,-.5)+.5;
    float depth=p.z-fcBias(q.w);
    // Bilinear interpolation of four depth comparisons keeps the shadow
    // edge stable as the wrist moves across sub-texel positions.
    float2 texel=uv*512-.5, f=frac(texel), base=(floor(texel)+.5)/512;
    depth-=dot(f,slope);
    float tl=step(depth,tex2Dlod(depths,float4(base,0,0)).r);
    float tr=step(depth+slope.x,tex2Dlod(depths,float4(base+float2(1,0)/512,0,0)).r);
    float bl=step(depth+slope.y,tex2Dlod(depths,float4(base+float2(0,1)/512,0,0)).r);
    float br=step(depth+slope.x+slope.y,tex2Dlod(depths,float4(base+float2(1,1)/512,0,0)).r);
    return lerp(lerp(tl,tr,f.x),lerp(bl,br,f.x),f.y);
}
)HLSL";
