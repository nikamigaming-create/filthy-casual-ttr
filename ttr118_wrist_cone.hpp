#pragma once
#include "ttr_rt_layout.hpp"
#include "scene_adapter.hpp"
#include "lamp_shadow_renderer.hpp"
#include "wrist_beam_shader.hpp"
#include <cmath>
#include <d3d9.h>
#include <mutex>
#include <string>

namespace ttr118_wrist_cone {
using Log = void(*)(const char*, ...);

struct Beam {
    scene::Vec origin, axis;
    float outerCos, innerCos;
};

inline std::mutex beamMutex;
inline Beam beam{};
inline bool active;
inline const unsigned char* image;
inline const ttr_rt::Layout* render;
inline std::string composite;
inline Log log;
inline std::atomic<ULONGLONG> lastComposite{0};

inline void clear() {
    std::lock_guard<std::mutex> lock(beamMutex);
    active = false;
}

inline void publish(scene::Vec origin, scene::Vec axis, float degrees) {
    const float half = degrees * .00872664626f;
    std::lock_guard<std::mutex> lock(beamMutex);
    beam = {origin,axis,std::cos(half),std::cos(half*.66f)};
    active = true;
}

inline scene::Vec eyeSpace(scene::Vec value, const float* basis) {
    return {
        value.x*basis[0] + value.y*basis[3] + value.z*basis[6],
        value.x*basis[1] + value.y*basis[4] + value.z*basis[7],
        value.x*basis[2] + value.y*basis[5] + value.z*basis[8],
    };
}

// Scope the extra sampler and constants to TTR's original stereo composite.
inline HRESULT STDMETHODCALLTYPE draw(IDirect3DDevice9* device,D3DPRIMITIVETYPE primitive,
                                       UINT count,const void* vertices,UINT stride) {
    lastComposite.store(GetTickCount64(),std::memory_order_relaxed);
    const auto original=[&](){return device->DrawPrimitiveUP(primitive,count,vertices,stride);};
    projected_lighting::Parameters p;
    { std::lock_guard<std::mutex> lock(projected_lighting::parameterMutex); p=projected_lighting::parameters; }
    float saved[24]{},constants[24]{};
    if(FAILED(device->GetPixelShaderConstantF(16,saved,6)))return original();
    const auto eye = reinterpret_cast<const float*>(image+render->eyePosition);
    const auto basis = reinterpret_cast<const float*>(image+render->eyeBasis);
    bool mapped=p.active && lamp_shadow_renderer::eyeTransform(eye,constants);
    const auto sampler=render->depthSampler;
    IDirect3DBaseTexture9* texture=nullptr;
    constexpr D3DSAMPLERSTATETYPE states[]={D3DSAMP_MINFILTER,D3DSAMP_MAGFILTER,D3DSAMP_MIPFILTER,
                                           D3DSAMP_ADDRESSU,D3DSAMP_ADDRESSV,D3DSAMP_SRGBTEXTURE};
    DWORD values[6]{};
    if(mapped){
        mapped=SUCCEEDED(device->GetTexture(sampler,&texture));
        for(unsigned i=0;mapped && i<6;++i)mapped=SUCCEEDED(device->GetSamplerState(sampler,states[i],values+i));
    }
    if(mapped){
        for(int r=0;r<4;++r){
            auto row=constants+4*r;
            const auto v=eyeSpace({row[0],row[1],row[2]},basis);
            row[0]=v.x;row[1]=v.y;row[2]=v.z;
        }
        lamp_shadow_renderer::sampler(device,sampler,lamp_shadow_renderer::lampMap.texture);
    }
    if(p.active && projected_lighting::measureGpu && log){
        const auto number=*reinterpret_cast<const unsigned*>(image+render->submittedEye);
        static thread_local ULONGLONG next[2]{};
        const auto now=GetTickCount64();
        if(number<2 && now>=next[number]){
            next[number]=now+3000;
            log("RT wrist shadow draw eye=%u mapped=%d map=%u generation=%u",
                number,int(mapped),lamp_shadow_renderer::builtGeneration,lamp_shadow_renderer::generation.load());
        }
    }
    constants[16]=p.active?p.origin[3]:0;
    constants[17]=mapped?1.f:0.f;
    memcpy(constants+20,p.colour,3*sizeof(float));
    device->SetPixelShaderConstantF(16,constants,6);
    const auto result=original();
    if(mapped){
        device->SetTexture(sampler,texture);
        for(unsigned i=0;i<6;++i)device->SetSamplerState(sampler,states[i],values[i]);
    }
    if(texture)texture->Release();
    device->SetPixelShaderConstantF(16,saved,6);
    return result;
}

inline HRESULT STDMETHODCALLTYPE upload(IDirect3DDevice9* device, UINT start, const float* data, UINT count) {
    const HRESULT result = device->SetPixelShaderConstantF(start,data,count);
    if (FAILED(result)) return result;

    // The native compositor uses the same captured eye basis and position for
    // its RT job and lens constants. Coordinates are (right, forward, up).
    const auto eye = *reinterpret_cast<const scene::Vec*>(image+render->eyePosition);
    const auto* basis = reinterpret_cast<const float*>(image+render->eyeBasis);
    Beam current;
    bool enabled;
    {
        std::lock_guard<std::mutex> lock(beamMutex);
        current = beam;
        enabled = active;
    }
    float constants[8]{};
    if (enabled) {
        const auto origin = eyeSpace(current.origin-eye,basis);
        const auto axis = eyeSpace(current.axis,basis);
        const float axisLength = axis.x*axis.x + axis.y*axis.y + axis.z*axis.z;
        if (std::isfinite(axisLength) && axisLength > .98f && axisLength < 1.02f &&
            std::isfinite(origin.x) && std::isfinite(origin.y) && std::isfinite(origin.z)) {
            constants[0] = origin.x; constants[1] = origin.y; constants[2] = origin.z;
            constants[3] = current.outerCos;
            constants[4] = axis.x; constants[5] = axis.y; constants[6] = axis.z;
            constants[7] = current.innerCos;
            const auto eyeNumber = *reinterpret_cast<const unsigned*>(image+render->submittedEye);
            static thread_local ULONGLONG nextDiagnostic[2]{};
            const auto now = GetTickCount64();
            if (log && eyeNumber < 2 && now >= nextDiagnostic[eyeNumber]) {
                nextDiagnostic[eyeNumber] = now + 3000;
                log("RT wrist cone eye=%u lens=%.1f,%.1f,%.1f axis=%.3f,%.3f,%.3f cos=%.4f..%.4f",
                    eyeNumber,origin.x,origin.y,origin.z,axis.x,axis.y,axis.z,current.outerCos,current.innerCos);
            }
        }
    }
    return device->SetPixelShaderConstantF(14,constants,2);
}

inline bool install(HMODULE module, const ttr_rt::Layout& layout, Log logger) {
    auto* base = reinterpret_cast<unsigned char*>(module);
    // The D3D9 composite is compiled from a TTR-owned string at RT startup.
    // Insert our angular weight immediately before the native own-light sum.
    auto** source = reinterpret_cast<const char**>(base+layout.compositeSlot);
    const auto* original = reinterpret_cast<const char*>(base+layout.compositeSource);
    constexpr char combine[] = "float3 t = e + nl * sun + own;";
    constexpr char declarations[] =
        "float4 FCLens : register(c14);\n"
        "float4 FCAxis : register(c15);\n";
    constexpr char weighting[] =
        "if (FCAxis.w > FCLens.w && s.z > -0.5) {\n"
        "  float2 slope = float2(Ln.x + uv.x * Ln.y, Ln.z + uv.y * Ln.w);\n"
        "  float3 delta = z * float3(slope.x, 1.0, slope.y) - FCLens.xyz;\n"
        "  float f = dot(delta, FCAxis.xyz) * rsqrt(max(dot(delta,delta), 0.00001));\n"
        "  own *= smoothstep(FCLens.w, FCAxis.w, f) * step(0.001, z);\n"
        "}\n";

    // Upload c14/c15 alongside the original c10/c11 in this draw only. The
    // original COM call and replacement both pop four x86 stack arguments.
    auto* call = base+layout.compositeUpload;
    constexpr unsigned char expected[]{0xff,0x90,0xb4,0x01,0,0};
    if (*source!=original || strnlen_s(original,layout.sourceLength+1)!=layout.sourceLength || memcmp(call,expected,sizeof expected)) return false;
    composite = original;
    const auto where = composite.find(combine);
    if (where==std::string::npos || composite.find(combine,where+1)!=std::string::npos) return false;
    composite.insert(where,weighting);
    composite.insert(0,declarations);
    auto* drawSite=base+layout.compositeDraw;
    auto* profileSite=base+layout.compositeProfileInstruction;
    constexpr unsigned char drawCall[]={0xff,0x90,0x4c,0x01,0,0};
    if(layout.compositeDraw){
        const char* oldProfile=nullptr;
        memcpy(&oldProfile,profileSite+1,sizeof oldProfile);
        const bool selector=layout.fallbackProfileInEbp?
            !memcmp(profileSite+5,"\x0f\x44\xc5\x50",4):
            profileSite[5]==0xbe && !memcmp(profileSite+10,"\x0f\x44\xc6\x50",4);
        if(profileSite[0]!=0xb8 || oldProfile!=reinterpret_cast<const char*>(base+layout.compositeProfileName)
           || strcmp(oldProfile,layout.meshDraw?"ps_3_0":"ps_2_b") || !selector)return false;
        constexpr char airSum[]="b = b + Sun.rgb * air;";
        const auto air=composite.find(airSum);
        constexpr unsigned char advancedDraw[]={0x6a,0x18,0x51,0x6a,0x02,0x6a,0x05,0x56};
        constexpr unsigned char afterDraw[]={0x80,0x7c,0x24,0x1b,0,0x74};
        if(air==std::string::npos||memcmp(drawSite,drawCall,sizeof drawCall))return false;
        if(layout.meshDraw){
            // Both draw paths pass the same five stdcall arguments. The
            // mesh call dispatches through ESI, the quad through EAX.
            constexpr unsigned char quad[]={0x6a,0x18,0x51,0x6a,2,0x6a,5,0x57};
            constexpr unsigned char mesh[]={0x52,0x6a,4,0x57,0xff,0x96,0x4c,1,0,0,0x8b,7,0x6a,0};
            constexpr unsigned char uploadArgs[]={0x6a,0x0a,0x57,0xf3,0x0f,0x11,0x84,0x24,0x60,3,0,0};
            if(memcmp(drawSite-sizeof quad,quad,sizeof quad)||memcmp(base+layout.meshDraw-4,mesh,sizeof mesh)||
               memcmp(call-sizeof uploadArgs,uploadArgs,sizeof uploadArgs)||layout.depthSampler!=4||
               composite.find("sampler2D X : register(s3);")==std::string::npos||
               composite.find("register(s4)")!=std::string::npos)return false;
        }else if(memcmp(drawSite-sizeof advancedDraw,advancedDraw,sizeof advancedDraw)||
                 memcmp(drawSite+sizeof drawCall,afterDraw,sizeof afterDraw))return false;
        constexpr char airGlow[]=" b += fcAirLight*FCTint.rgb*(1-smoothstep(.12,.65,max(b.r,max(b.g,b.b))));";
        constexpr char beamCode[]=R"HLSL(
          float fcAirLight=0;
          if(FCAxis.w>FCLens.w && FCMode.x>0){
            float2 slope=float2(Ln.x+uv.x*Ln.y,Ln.z+uv.y*Ln.w);
            float3 ray=float3(slope.x,1,slope.y);
            float4 shadowPos=mul(FCShadow,float4(ray*z,1));
            float2 receiverSlope=fcReceiverSlope(shadowPos);
            fcAirLight=fcAir(normalize(ray),z>0?length(ray)*z:FCMode.x+length(FCLens.xyz),
                             FCLens.xyz,FCAxis.xyz,FCLens.w,FCMode.x,FCDepth,FCShadow,FCMode.y);
            if(FCMode.y>0 && x4.a<2.5 && z>0){
              float3 delta=ray*z-FCLens.xyz;
              float distance=max(length(delta),.001);
              float cone=smoothstep(FCLens.w,FCAxis.w,dot(delta,FCAxis.xyz)/distance);
              float direct=cone*(1-smoothstep(.72,1,distance/FCMode.x))/(1+distance*distance*.000001);
              if(s.z>-0.5)own=0;
              if(direct>0)own+=FCTint.rgb*direct*fcVisibility(FCDepth,shadowPos,receiverSlope);
            }
          }
        )HLSL";
        composite.insert(air+strlen(airSum),airGlow);
        composite.insert(composite.find(combine),beamCode);
        // 1.3 compiles this source a second time for interior cells. That
        // variant has no sun, own light or air, so it needs the beam as well.
        if(composite.find("#ifndef RT_INDOOR")!=std::string::npos){
            constexpr char indoorSum[]="float3 t = e; al *= fq;";
            constexpr char finish[]=" float sf = (z < Fg.w";
            const auto sum=composite.find(indoorSum),last=composite.find(finish);
            if(sum==std::string::npos||last==std::string::npos||last<sum||
               composite.find(indoorSum,sum+1)!=std::string::npos||
               composite.find(finish,last+1)!=std::string::npos)return false;
            composite.insert(last,std::string("\n#ifdef RT_INDOOR\n")+airGlow+"\n#endif\n");
            composite.replace(sum,strlen("float3 t = e;"),
                std::string("const float4 x4=0; float3 own=0;\n")+beamCode+"float3 t = e + own;");
        }
        composite.insert(0,"row_major float4x4 FCShadow:register(c16);"
                           "float4 FCMode:register(c20);float4 FCTint:register(c21);\n");
        composite.insert(0,layout.meshDraw?"sampler2D FCDepth:register(s4);":"sampler2D FCDepth:register(s3);");
        composite.insert(0,wristBeamShader);
    }

    DWORD protection{}, ignored{};
    if (!VirtualProtect(call,sizeof expected,PAGE_EXECUTE_READWRITE,&protection)) return false;
    DWORD drawProtection{};
    if(layout.compositeDraw && !VirtualProtect(drawSite,6,PAGE_EXECUTE_READWRITE,&drawProtection)){
        VirtualProtect(call,sizeof expected,protection,&ignored);
        return false;
    }
    DWORD profileProtection{};
    auto* secondary=layout.meshDraw?base+layout.meshDraw:profileSite;
    const unsigned secondarySize=layout.meshDraw?6:5;
    if(layout.compositeDraw && !VirtualProtect(secondary,secondarySize,PAGE_EXECUTE_READWRITE,&profileProtection)){
        VirtualProtect(drawSite,6,drawProtection,&ignored);
        VirtualProtect(call,sizeof expected,protection,&ignored);
        return false;
    }
    image = base;
    render = &layout;
    log = logger;
    const auto displacement = reinterpret_cast<uintptr_t>(&upload)-reinterpret_cast<uintptr_t>(call+5);
    call[0] = 0xe8;
    memcpy(call+1,&displacement,4);
    call[5] = 0x90;
    FlushInstructionCache(GetCurrentProcess(),call,sizeof expected);
    if(layout.compositeDraw){
        if(layout.meshDraw){
            // 1.3 already selects SM3. Leave both native profiles intact.
            const auto rel=reinterpret_cast<uintptr_t>(&draw)-reinterpret_cast<uintptr_t>(secondary+5);
            secondary[0]=0xe8;memcpy(secondary+1,&rel,4);secondary[5]=0x90;
        }else{
            const char* profile="ps_3_0";
            memcpy(profileSite+1,&profile,sizeof profile);
        }
        FlushInstructionCache(GetCurrentProcess(),secondary,secondarySize);
        VirtualProtect(secondary,secondarySize,profileProtection,&ignored);
        const auto relative=reinterpret_cast<uintptr_t>(&draw)-reinterpret_cast<uintptr_t>(drawSite+5);
        drawSite[0]=0xe8;memcpy(drawSite+1,&relative,4);drawSite[5]=0x90;
        FlushInstructionCache(GetCurrentProcess(),drawSite,6);
        VirtualProtect(drawSite,6,drawProtection,&ignored);
    }
    VirtualProtect(call,sizeof expected,protection,&ignored);
    *source = composite.c_str();
    return true;
}
}
