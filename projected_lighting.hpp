#pragma once
#include <d3d9.h>
#include <d3dcompiler.h>
#include <mutex>
#include <algorithm>
#include <cmath>
#include "projected_depth_adapter.hpp"
#pragma comment(lib,"d3dcompiler.lib")
namespace projected_lighting {
struct Parameters {float origin[4]{},direction[4]{},colour[4]{};bool active=false;};
inline Parameters parameters;inline std::mutex parameterMutex;
inline bool enabled=false;inline bool ready=false;inline bool measureGpu=false;inline IDirect3DPixelShader9* shader=nullptr;inline IDirect3DStateBlock9* state=nullptr;
inline IDirect3DTexture9* sceneColour=nullptr;inline IDirect3DSurface9* sceneSurface=nullptr;inline D3DSURFACE_DESC sceneDesc{};
inline double cpuTotalUs=0,cpuMaxUs=0;inline unsigned cpuSamples=0;
inline unsigned draws=0,failures=0;inline HRESULT lastResult=S_OK;
inline unsigned shaderCompiles=0;
inline bool (*lampShadow)(IDirect3DDevice9*,const float*,float*)=nullptr;
inline IDirect3DQuery9 *gpuStart=nullptr,*gpuEnd=nullptr,*gpuFrequency=nullptr;inline bool gpuPending=false,gpuAttempted=false;
inline double gpuTotalMs=0,gpuMaxMs=0;inline unsigned gpuSamples=0;
inline void pollGpu(IDirect3DDevice9* d){
 if(!gpuAttempted){gpuAttempted=true;d->CreateQuery(D3DQUERYTYPE_TIMESTAMP,&gpuStart);d->CreateQuery(D3DQUERYTYPE_TIMESTAMP,&gpuEnd);d->CreateQuery(D3DQUERYTYPE_TIMESTAMPFREQ,&gpuFrequency);}
 if(gpuPending){UINT64 a{},b{},f{};if(gpuStart->GetData(&a,sizeof(a),0)==S_OK&&gpuEnd->GetData(&b,sizeof(b),0)==S_OK&&gpuFrequency->GetData(&f,sizeof(f),0)==S_OK){gpuPending=false;if(f&&b>=a){double ms=double(b-a)*1000/double(f);gpuTotalMs+=ms;gpuMaxMs=std::max(gpuMaxMs,ms);++gpuSamples;}}}
}
inline void release(){ready=false;
 if(gpuStart)gpuStart->Release();if(gpuEnd)gpuEnd->Release();if(gpuFrequency)gpuFrequency->Release();gpuStart=gpuEnd=gpuFrequency=nullptr;gpuPending=gpuAttempted=false;
if(sceneSurface)sceneSurface->Release();if(sceneColour)sceneColour->Release();sceneSurface=nullptr;sceneColour=nullptr;sceneDesc={};
if(state)state->Release();if(shader)shader->Release();state=nullptr;shader=nullptr;}
inline void publish(bool active,const float* pos,const float* dir,float range,float degrees,const float* rgb,float brightness){
 std::lock_guard<std::mutex> lock(parameterMutex);parameters.active=active;
 if(!active)return;for(int i=0;i<3;i++){parameters.origin[i]=pos[i];parameters.direction[i]=dir[i];parameters.colour[i]=rgb[i]*brightness;}
 parameters.origin[3]=range;parameters.direction[3]=cosf(degrees*.5f*.0174532925f);parameters.colour[3]=cosf(degrees*.14f*.0174532925f);
}
inline bool inverse(const float* source,float* result){
 double a[4][8]{};for(int r=0;r<4;r++)for(int c=0;c<4;c++){a[r][c]=source[r*4+c];a[r][c+4]=r==c?1:0;}
 for(int c=0;c<4;c++){int pivot=c;for(int r=c+1;r<4;r++)if(fabs(a[r][c])>fabs(a[pivot][c]))pivot=r;if(fabs(a[pivot][c])<1e-10)return false;
  for(int j=0;j<8;j++)std::swap(a[c][j],a[pivot][j]);double divisor=a[c][c];for(int j=0;j<8;j++)a[c][j]/=divisor;
  for(int r=0;r<4;r++)if(r!=c){double f=a[r][c];for(int j=0;j<8;j++)a[r][j]-=f*a[c][j];}
 }for(int r=0;r<4;r++)for(int c=0;c<4;c++)result[r*4+c]=float(a[r][c+4]);return true;
}
}
#include "projected_camera_adapter.hpp"
namespace projected_lighting {
inline bool prepare(IDirect3DDevice9* d){
 if(shader&&state)return true;if(shader){shader->Release();shader=nullptr;}if(state){state->Release();state=nullptr;}
 static const char source[]=R"HLSL(
 sampler2D Depth:register(s0);sampler2D Scene:register(s1);sampler2D Shadow:register(s2);
 row_major float4x4 InverseClip:register(c0);
 float4 Lamp:register(c4);float4 Aim:register(c5);float4 Tint:register(c6);float4 Eye:register(c7);
 row_major float4x4 ShadowClip:register(c8);float4 ShadowMode:register(c12);
 float4 main(float2 uv:TEXCOORD0):COLOR0{
  float z=tex2D(Depth,uv).r;
  float4 h=mul(InverseClip,float4(uv.x*2-1,1-uv.y*2,z,1));float3 world=h.xyz/h.w;
  float3 offset=world-Lamp.xyz;float distance=max(length(offset),.001);float3 ray=offset/distance;
  float cone=smoothstep(Aim.w,Tint.w,dot(ray,Aim.xyz));
  // The source image already carries authored material normals and shading.
  // Depth derivatives would reveal coarse triangles and silhouette discontinuities.
  // Apply a smooth projected exposure only; never synthesize edge normals here.
  float attenuation=(1-smoothstep(.72,1,distance/Lamp.w))/(1+pow(distance/1000,2));
  float gain=cone*attenuation*.85*(z>0&&z<.999999&&h.w>0);
  if(ShadowMode.x>0){float4 q=mul(ShadowClip,float4(world,1));float3 p=q.xyz/max(q.w,.00001);float2 uvShadow=p.xy*float2(.5,-.5)+.5;
   if(q.w>0&&p.z>0&&p.z<1&&min(uvShadow.x,uvShadow.y)>0&&max(uvShadow.x,uvShadow.y)<1){
    float visible=0;float bias=.0007;
    visible+=(p.z-bias<=tex2D(Shadow,uvShadow+float2(-.5,-.5)/512).r);
    visible+=(p.z-bias<=tex2D(Shadow,uvShadow+float2(.5,-.5)/512).r);
    visible+=(p.z-bias<=tex2D(Shadow,uvShadow+float2(-.5,.5)/512).r);
    visible+=(p.z-bias<=tex2D(Shadow,uvShadow+float2(.5,.5)/512).r);gain*=visible*.25;
   }
  }
  float3 base=max(tex2D(Scene,uv).rgb,0);
  float peak=max(base.r,max(base.g,base.b));
  // Bounded relighting: brighten dark texture detail without whitening bright ground.
  float3 added=base/(.035+peak)*Tint.rgb*gain;
  // Preserve existing bright rims/specular highlights instead of amplifying
  // them into a traced white contour. A soft shoulder avoids a hard clamp.
  float headroom=max(.65-peak,0);
  added*=headroom/(headroom+max(added.r,max(added.g,added.b))+.00001);
  return float4(added,0);
 }
 )HLSL";
 ID3DBlob *code=nullptr,*error=nullptr;
 ++shaderCompiles;lastResult=D3DCompile(source,sizeof(source)-1,nullptr,nullptr,nullptr,"main","ps_3_0",D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,&error);
 if(error)error->Release();if(SUCCEEDED(lastResult))lastResult=d->CreatePixelShader(reinterpret_cast<DWORD*>(code->GetBufferPointer()),&shader);if(code)code->Release();
 if(SUCCEEDED(lastResult))lastResult=d->CreateStateBlock(D3DSBT_ALL,&state);
 return SUCCEEDED(lastResult);
}
inline bool copyScene(IDirect3DDevice9* d){
 IDirect3DSurface9* rt=nullptr;if(FAILED(d->GetRenderTarget(0,&rt))||!rt)return false;
 D3DSURFACE_DESC desc{};rt->GetDesc(&desc);
 if(!sceneColour||desc.Width!=sceneDesc.Width||desc.Height!=sceneDesc.Height||desc.Format!=sceneDesc.Format){
  if(sceneSurface)sceneSurface->Release();if(sceneColour)sceneColour->Release();sceneSurface=nullptr;sceneColour=nullptr;
  lastResult=d->CreateTexture(desc.Width,desc.Height,1,D3DUSAGE_RENDERTARGET,desc.Format,D3DPOOL_DEFAULT,&sceneColour,nullptr);
  if(SUCCEEDED(lastResult))lastResult=sceneColour->GetSurfaceLevel(0,&sceneSurface);
  sceneDesc=desc;
 }
 if(sceneSurface)lastResult=d->StretchRect(rt,nullptr,sceneSurface,nullptr,D3DTEXF_NONE);
 rt->Release();return sceneSurface&&SUCCEEDED(lastResult);
}
inline void draw(IDirect3DDevice9* d){
 if(!enabled)return;Parameters p;{std::lock_guard<std::mutex> lock(parameterMutex);p=parameters;}if(!p.active)return;
 IDirect3DSurface9* ds=nullptr;if(FAILED(d->GetDepthStencilSurface(&ds))||!ds)return;
 if(ds!=projected_depth_adapter::surface){ready=false;ds->Release();return;}
 LARGE_INTEGER begin{},finish{},frequency{};if(measureGpu){QueryPerformanceCounter(&begin);QueryPerformanceFrequency(&frequency);}
 float constants[52]{};if(!camera(constants,constants+28)||!prepare(d)){ready=false;++failures;ds->Release();return;}float worldEye[4];memcpy(worldEye,constants+28,16);
 memcpy(constants+16,p.origin,16);for(int i=0;i<3;i++){constants[16+i]-=constants[28+i];constants[28+i]=0;}memcpy(constants+20,p.direction,16);memcpy(constants+24,p.colour,16);
 if(measureGpu)pollGpu(d);bool measure=measureGpu&&!gpuPending&&gpuStart&&gpuEnd&&gpuFrequency;if(measure){gpuFrequency->Issue(D3DISSUE_END);gpuStart->Issue(D3DISSUE_END);}
 if(!copyScene(d)){ready=false;++failures;ds->Release();return;}
 D3DVIEWPORT9 vp{};d->GetViewport(&vp);state->Capture();bool began=SUCCEEDED(d->BeginScene());
 constants[48]=lampShadow&&lampShadow(d,worldEye,constants+32)?1.f:0;
 d->SetDepthStencilSurface(nullptr);d->SetVertexShader(nullptr);d->SetPixelShader(shader);d->SetPixelShaderConstantF(0,constants,13);
 d->SetFVF(D3DFVF_XYZRHW|D3DFVF_TEX1);d->SetRenderState(D3DRS_ZENABLE,FALSE);d->SetRenderState(D3DRS_ZWRITEENABLE,FALSE);d->SetRenderState(D3DRS_ALPHATESTENABLE,FALSE);
 d->SetRenderState(D3DRS_ALPHABLENDENABLE,TRUE);d->SetRenderState(D3DRS_BLENDOP,D3DBLENDOP_ADD);d->SetRenderState(D3DRS_SRCBLEND,D3DBLEND_ONE);d->SetRenderState(D3DRS_DESTBLEND,D3DBLEND_ONE);
 d->SetRenderState(D3DRS_SEPARATEALPHABLENDENABLE,FALSE);d->SetRenderState(D3DRS_SCISSORTESTENABLE,FALSE);d->SetRenderState(D3DRS_CULLMODE,D3DCULL_NONE);d->SetRenderState(D3DRS_COLORWRITEENABLE,7);d->SetRenderState(D3DRS_SRGBWRITEENABLE,FALSE);
 d->SetTexture(0,projected_depth_adapter::texture);d->SetSamplerState(0,D3DSAMP_MINFILTER,D3DTEXF_POINT);d->SetSamplerState(0,D3DSAMP_MAGFILTER,D3DTEXF_POINT);d->SetSamplerState(0,D3DSAMP_MIPFILTER,D3DTEXF_NONE);d->SetSamplerState(0,D3DSAMP_SRGBTEXTURE,FALSE);d->SetSamplerState(0,D3DSAMP_ADDRESSU,D3DTADDRESS_CLAMP);d->SetSamplerState(0,D3DSAMP_ADDRESSV,D3DTADDRESS_CLAMP);
 d->SetTexture(1,sceneColour);d->SetSamplerState(1,D3DSAMP_MINFILTER,D3DTEXF_POINT);d->SetSamplerState(1,D3DSAMP_MAGFILTER,D3DTEXF_POINT);d->SetSamplerState(1,D3DSAMP_MIPFILTER,D3DTEXF_NONE);d->SetSamplerState(1,D3DSAMP_SRGBTEXTURE,FALSE);d->SetSamplerState(1,D3DSAMP_ADDRESSU,D3DTADDRESS_CLAMP);d->SetSamplerState(1,D3DSAMP_ADDRESSV,D3DTADDRESS_CLAMP);
 float x=float(vp.X)-.5f,y=float(vp.Y)-.5f,w=float(vp.Width),h=float(vp.Height);
 float quad[4][6]={{x,y,0,1,0,0},{x+w,y,0,1,1,0},{x,y+h,0,1,0,1},{x+w,y+h,0,1,1,1}};
 lastResult=d->DrawPrimitiveUP(D3DPT_TRIANGLESTRIP,2,quad,sizeof(quad[0]));ready=SUCCEEDED(lastResult);if(ready)++draws;else ++failures;
 d->SetTexture(0,nullptr);d->SetTexture(1,nullptr);d->SetTexture(2,nullptr);d->SetDepthStencilSurface(ds);state->Apply();d->SetViewport(&vp);if(began)d->EndScene();ds->Release();if(measure){gpuEnd->Issue(D3DISSUE_END);gpuPending=true;}
 if(measureGpu){QueryPerformanceCounter(&finish);double us=double(finish.QuadPart-begin.QuadPart)*1e6/double(frequency.QuadPart);cpuTotalUs+=us;cpuMaxUs=std::max(cpuMaxUs,us);++cpuSamples;}
}
}
