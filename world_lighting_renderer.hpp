#pragma once
#include "world_lighting_settings.hpp"
#include "world_shadow_scene_adapter.hpp"
#include "world_lighting_shaders.hpp"
#include "projected_lighting.hpp"
#include <atomic>
#include "shadow_visibility.hpp"

namespace world_render {
using scene::Vec;
inline std::atomic<unsigned> requested{0},generation{0};
inline std::atomic<bool> gameplay{false};
inline unsigned builtGeneration=~0u,frames=0,failures=0,maps=0;
inline unsigned shaderCompiles=0;inline bool warmAttempted=false;
inline bool valid=false,sunValid=false,lampValid=false,attempted=false;inline bool roomValid[2]{};
inline HRESULT result=S_OK;
inline char error[512]{};
inline world_shadow_scene::Snapshot snapshot;
inline IDirect3DVertexShader9 *casterVS=nullptr,*grassVS=nullptr,*opaqueVS=nullptr;
inline IDirect3DPixelShader9 *casterPS=nullptr,*volumePS=nullptr,*compositePS=nullptr;
inline IDirect3DVertexDeclaration9* declaration=nullptr;
inline IDirect3DStateBlock9* state=nullptr;
inline IDirect3DQuery9 *start=nullptr,*end=nullptr,*frequency=nullptr;inline bool pending=false;
inline double gpuTotalMs=0,gpuMaxMs=0,cpuTotalMs=0,cpuMaxMs=0;inline unsigned gpuSamples=0,cpuSamples=0;
template<class T>inline void drop(T*& p){if(p)p->Release();p=nullptr;}
struct Target {
 IDirect3DTexture9* texture=nullptr;IDirect3DSurface9* surface=nullptr;IDirect3DSurface9* depth=nullptr;unsigned w=0,h=0;
 void release(){drop(depth);drop(surface);drop(texture);w=h=0;}
 bool create(IDirect3DDevice9* d,unsigned width,unsigned height,D3DFORMAT format,bool z){
  if(texture&&w==width&&h==height)return true;release();
  result=d->CreateTexture(width,height,1,D3DUSAGE_RENDERTARGET,format,D3DPOOL_DEFAULT,&texture,nullptr);
  if(SUCCEEDED(result))result=texture->GetSurfaceLevel(0,&surface);
  if(z&&SUCCEEDED(result))result=d->CreateDepthStencilSurface(width,height,D3DFMT_D24X8,D3DMULTISAMPLE_NONE,0,FALSE,&depth,nullptr);
  if(FAILED(result)){release();return false;}w=width;h=height;return true;
 }
};
inline unsigned casterDraws=0,culledDraws=0,farUpdates=0,farReuses=0;
inline bool farCached=false;inline ULONGLONG farAt=0;inline Vec farOrigin{},farDirection{};
inline void* farCell=nullptr;inline unsigned farNodes=0;inline float farSavedMatrix[16]{};
inline shadow_visibility::Coverage sceneCoverage;inline void* coverageCell=nullptr;
inline Target sunMap,sunMiddleMap,sunFarMap,lampMap,volume,colour,roomMap[2];
inline float sunMatrix[16]{},sunMiddleMatrix[16]{},sunFarMatrix[16]{},lampMatrix[16]{};
inline Vec sunAnchors[3]{};inline bool sunAnchorValid[3]{};
inline void release(bool programs=true){sceneCoverage={};coverageCell=nullptr;farCached=false;farCell=nullptr;for(unsigned i=0;i<2;++i){roomMap[i].release();roomValid[i]=false;}sunMap.release();sunMiddleMap.release();sunFarMap.release();lampMap.release();volume.release();colour.release();if(programs){drop(casterVS);drop(grassVS);drop(opaqueVS);drop(casterPS);drop(volumePS);drop(compositePS);drop(declaration);warmAttempted=false;}drop(state);drop(start);drop(end);drop(frequency);pending=false;attempted=false;valid=sunValid=lampValid=false;builtGeneration=~0u;sunAnchorValid[0]=sunAnchorValid[1]=sunAnchorValid[2]=false;snapshot.clear();world_shadow_scene::cache.clear();world_shadow_scene::cacheBytes=0;}
inline Vec unit(Vec v){float n=scene::distance(v,{});return n>.0001f?v*(1/n):Vec{0,0,1};}
inline float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline void matrix(float* m,Vec position,Vec direction,bool perspective,float angle,float reach,float halfExtent=2200.f,unsigned cascade=0){
 Vec z=unit(direction),x=unit(scene::cross(std::abs(z.z)>.98f?Vec{0,1,0}:Vec{0,0,1},z)),y=scene::cross(z,x);
 float nearZ=perspective?1.f:0.f;
 float sx=perspective?1/std::tan(angle*.5f):1/halfExtent,sy=sx;
 float zz=perspective?reach/(reach-nearZ):1/reach;
 float rows[16]={x.x*sx,x.y*sx,x.z*sx,-dot(x,position)*sx,y.x*sy,y.y*sy,y.z*sy,-dot(y,position)*sy,
 z.x*zz,z.y*zz,z.z*zz,-dot(z,position)*zz-(perspective?nearZ*zz:0),perspective?z.x:0,perspective?z.y:0,perspective?z.z:0,perspective?-dot(z,position):1};
 if(!perspective){
  // Snap in world space, then translate back to the shared eye-relative origin.
  // Snapping the relative matrix alone leaves the texel grid moving with the head.
  // Rotate the texel grid around a nearby persistent anchor, not world zero.
  // At distant cells, rotating a grid around zero churns its sampling phase.
  Vec& sunAnchor=sunAnchors[cascade];
  if(!sunAnchorValid[cascade]){sunAnchor=snapshot.origin;sunAnchorValid[cascade]=true;}
  Vec delta=snapshot.origin-sunAnchor;
  if(scene::distance(delta,{})>halfExtent){
   // Preserve this light-space texel phase when rebasing for long travel.
   float texel=2*halfExtent/2048;
   sunAnchor=sunAnchor+x*(std::floor(dot(x,delta)/texel)*texel)
                      +y*(std::floor(dot(y,delta)/texel)*texel)+z*dot(z,delta);
   delta=snapshot.origin-sunAnchor;
  }
  float step=2.f/2048,ox=dot(x,delta)*sx,oy=dot(y,delta)*sy;
  rows[3]=std::floor((rows[3]-ox)/step+.5f)*step+ox;
  rows[7]=std::floor((rows[7]-oy)/step+.5f)*step+oy;
 }
 memcpy(m,rows,sizeof rows);
}
inline ID3DBlob* compile(const char* source,const char* entry,const char* profile){
 ID3DBlob *code=nullptr,*messages=nullptr;++shaderCompiles;result=D3DCompile(source,strlen(source),nullptr,nullptr,nullptr,entry,profile,D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,&messages);
 if(messages){strncpy_s(error,static_cast<const char*>(messages->GetBufferPointer()),_TRUNCATE);messages->Release();}if(FAILED(result))drop(code);return code;
}
inline bool prepare(IDirect3DDevice9* d){
 if(state)return true;if(attempted)return false;release(false);attempted=true;
 if(!casterVS||!grassVS||!opaqueVS||!casterPS||!declaration){
 drop(casterVS);drop(grassVS);drop(opaqueVS);drop(casterPS);drop(volumePS);drop(compositePS);drop(declaration);
 auto code=compile(world_lighting_shaders::caster,"vs","vs_3_0");if(!code)return false;result=d->CreateVertexShader(static_cast<const DWORD*>(code->GetBufferPointer()),&casterVS);drop(code);if(FAILED(result))return false;
 code=compile(world_lighting_shaders::caster,"grass","vs_3_0");if(!code)return false;result=d->CreateVertexShader(static_cast<const DWORD*>(code->GetBufferPointer()),&grassVS);drop(code);if(FAILED(result))return false;
 code=compile(world_lighting_shaders::caster,"opaque","vs_3_0");if(!code)return false;result=d->CreateVertexShader(static_cast<const DWORD*>(code->GetBufferPointer()),&opaqueVS);drop(code);if(FAILED(result))return false;
 auto pixel=[&](const char* src,const char* entry,IDirect3DPixelShader9** out){auto c=compile(src,entry,"ps_3_0");if(!c)return false;result=d->CreatePixelShader(static_cast<const DWORD*>(c->GetBufferPointer()),out);drop(c);return SUCCEEDED(result);};
 if(!pixel(world_lighting_shaders::caster,"ps",&casterPS))return false;
 if(world_lighting::released.volumetrics&&!pixel(world_lighting_shaders::receiver,"volume",&volumePS))return false;
 if(world_lighting::settingsVisible&&!pixel(world_lighting_shaders::receiver,"composite",&compositePS))return false;
 D3DVERTEXELEMENT9 layout[]={{0,0,D3DDECLTYPE_FLOAT3,D3DDECLMETHOD_DEFAULT,D3DDECLUSAGE_POSITION,0},{0,12,D3DDECLTYPE_FLOAT2,D3DDECLMETHOD_DEFAULT,D3DDECLUSAGE_TEXCOORD,0},{0,20,D3DDECLTYPE_FLOAT1,D3DDECLMETHOD_DEFAULT,D3DDECLUSAGE_TEXCOORD,1},{0,24,D3DDECLTYPE_FLOAT1,D3DDECLMETHOD_DEFAULT,D3DDECLUSAGE_TEXCOORD,2},D3DDECL_END()};
 result=d->CreateVertexDeclaration(layout,&declaration);if(FAILED(result))return false;
 }
 result=d->CreateStateBlock(D3DSBT_ALL,&state);if(FAILED(result))return false;
 if(projected_lighting::measureGpu){d->CreateQuery(D3DQUERYTYPE_TIMESTAMP,&start);d->CreateQuery(D3DQUERYTYPE_TIMESTAMP,&end);d->CreateQuery(D3DQUERYTYPE_TIMESTAMPFREQ,&frequency);}return true;
}
inline void sampler(IDirect3DDevice9* d,int slot,IDirect3DTexture9* tex){
 d->SetTexture(slot,tex);d->SetSamplerState(slot,D3DSAMP_MINFILTER,D3DTEXF_POINT);d->SetSamplerState(slot,D3DSAMP_MAGFILTER,D3DTEXF_POINT);d->SetSamplerState(slot,D3DSAMP_MIPFILTER,D3DTEXF_NONE);d->SetSamplerState(slot,D3DSAMP_ADDRESSU,D3DTADDRESS_CLAMP);d->SetSamplerState(slot,D3DSAMP_ADDRESSV,D3DTADDRESS_CLAMP);d->SetSamplerState(slot,D3DSAMP_SRGBTEXTURE,FALSE);
}
inline void baseline(IDirect3DDevice9* d){
 d->SetRenderState(D3DRS_CLIPPING,TRUE);
 for(unsigned stream=0;stream<16;++stream)d->SetStreamSourceFreq(stream,1);
 d->SetRenderState(D3DRS_ALPHATESTENABLE,FALSE);d->SetRenderState(D3DRS_ALPHABLENDENABLE,FALSE);d->SetRenderState(D3DRS_SCISSORTESTENABLE,FALSE);d->SetRenderState(D3DRS_CULLMODE,D3DCULL_NONE);d->SetRenderState(D3DRS_STENCILENABLE,FALSE);d->SetRenderState(D3DRS_COLORWRITEENABLE,15);d->SetRenderState(D3DRS_SRGBWRITEENABLE,FALSE);d->SetRenderState(D3DRS_CLIPPLANEENABLE,0);d->SetRenderState(D3DRS_FILLMODE,D3DFILL_SOLID);d->SetRenderState(D3DRS_DEPTHBIAS,0);d->SetRenderState(D3DRS_SLOPESCALEDEPTHBIAS,0);
}
inline bool map(IDirect3DDevice9* d,Target& target,const float* transform,Target* sharedRaster=nullptr,const float* radial=nullptr,const D3DVIEWPORT9* face=nullptr){
 // Cascades render sequentially and share one depth-stencil surface.
 // Each retains its own comparison-depth texture.
 Target& raster=sharedRaster?*sharedRaster:target;
 if(raster.w!=target.w||raster.h!=target.h||!raster.depth)return false;
 for(int i=0;i<9;i++)d->SetTexture(i,nullptr);
 d->SetDepthStencilSurface(nullptr);
 if(FAILED(d->SetRenderTarget(0,target.surface))||FAILED(d->SetDepthStencilSurface(raster.depth)))return false;
 d->SetRenderState(D3DRS_MULTISAMPLEANTIALIAS,TRUE);d->SetRenderState(D3DRS_MULTISAMPLEMASK,0xFFFFFFFF);
 D3DVIEWPORT9 vp=face?*face:D3DVIEWPORT9{0,0,target.w,target.h,0,1};d->SetViewport(&vp);
 D3DRECT rect{LONG(vp.X),LONG(vp.Y),LONG(vp.X+vp.Width),LONG(vp.Y+vp.Height)};
 d->Clear(1,&rect,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xFFFFFFFF,1,0);
 float point[4]{};if(radial)memcpy(point,radial,sizeof point);d->SetPixelShaderConstantF(5,point,1);
 d->SetVertexShader(casterVS);d->SetPixelShader(casterPS);d->SetVertexDeclaration(declaration);d->SetVertexShaderConstantF(0,transform,4);
 // D3D9 pixel centres are integer-valued; texture centres are half-integers.
 // Align rasterized depth with the receiver's standard [0,1] shadow UVs.
 float rasterOffset[4]={-1.f/vp.Width,1.f/vp.Height,0,0};d->SetVertexShaderConstantF(4,rasterOffset,1);
 d->SetRenderState(D3DRS_ZENABLE,TRUE);d->SetRenderState(D3DRS_ZWRITEENABLE,TRUE);d->SetRenderState(D3DRS_ZFUNC,D3DCMP_LESSEQUAL);
 shadow_visibility::Frustum lightFrustum(transform);
 for(auto& b:snapshot.batches){if(!lightFrustum.intersects(b.centre.x,b.centre.y,b.centre.z,b.radius)){++culledDraws;continue;}++casterDraws;float alpha[4]={b.alpha?1.f:0,b.threshold,0,0};d->SetPixelShaderConstantF(4,alpha,1);d->SetTexture(0,b.alpha);
  float pose[16]{};for(int r=0;r<3;r++){for(int c=0;c<3;c++)pose[r*4+c]=b.pose.r[r][c]*b.pose.scale;pose[r*4+3]=(&b.pose.p.x)[r];}pose[15]=1;d->SetVertexShaderConstantF(5,pose,4);
  d->SetVertexShader(b.gpu>=0?opaqueVS:(b.grass>=0?grassVS:casterVS));
  d->SetVertexDeclaration(b.gpu>=0?snapshot.gpuMeshes[b.gpu].declaration:declaration);
  if(b.grass>=0){const auto& grass=snapshot.grasses[b.grass];d->SetVertexShaderConstantF(10,grass.wind,1);d->SetVertexShaderConstantF(11,grass.scale,1);d->SetVertexShaderConstantF(20,grass.positions.data(),228);}
  d->SetSamplerState(0,D3DSAMP_ADDRESSU,D3DTADDRESS_WRAP);d->SetSamplerState(0,D3DSAMP_ADDRESSV,D3DTADDRESS_WRAP);d->SetSamplerState(0,D3DSAMP_MINFILTER,D3DTEXF_LINEAR);d->SetSamplerState(0,D3DSAMP_MAGFILTER,D3DTEXF_LINEAR);
  if(b.gpu>=0){const auto& gpu=snapshot.gpuMeshes[b.gpu];
   d->SetStreamSource(0,gpu.vb,0,gpu.stride);d->SetIndices(gpu.ib);
   result=d->DrawIndexedPrimitive(gpu.topology,gpu.base,0,gpu.vertices,0,gpu.triangles);
   if(FAILED(result))return false;continue;
  }
  auto& mesh=*b.mesh;
  if(!b.skinned){if(!mesh.upload(d))return false;d->SetStreamSource(0,mesh.vb,0,sizeof(world_shadow_scene::Vertex));d->SetIndices(mesh.ib);result=d->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,0,0,UINT(mesh.vertices.size()),0,b.indexCount/3);}
  else result=d->DrawIndexedPrimitiveUP(D3DPT_TRIANGLELIST,0,UINT(mesh.vertices.size()),b.indexCount/3,mesh.indices.data(),D3DFMT_INDEX16,mesh.vertices.data(),sizeof(world_shadow_scene::Vertex));
  if(FAILED(result))return false;
 }
 ++maps;return true;
}
inline bool roomShadow(IDirect3DDevice9* d,Target& target,const world_shadow_scene::RoomLight& light){
 if(!target.create(d,1536,1024,D3DFMT_R32F,true))return false;
 const Vec directions[6]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
 Vec origin=light.position-snapshot.origin;float radial[4]={origin.x,origin.y,origin.z,1/light.radius};
 for(unsigned i=0;i<6;++i){float projection[16];matrix(projection,origin,directions[i],true,1.57079632679f,light.radius);
  D3DVIEWPORT9 face{(i%3)*512,(i/3)*512,512,512,0,1};
  if(!map(d,target,projection,nullptr,radial,&face))return false;
 }
 return true;
}
inline void quad(IDirect3DDevice9* d,D3DVIEWPORT9 vp){
 d->SetViewport(&vp);d->SetVertexShader(nullptr);d->SetFVF(D3DFVF_XYZRHW|D3DFVF_TEX1);d->SetRenderState(D3DRS_ZENABLE,FALSE);d->SetRenderState(D3DRS_ZWRITEENABLE,FALSE);
 float x=float(vp.X)-.5f,y=float(vp.Y)-.5f,w=float(vp.Width),h=float(vp.Height);float q[4][6]={{x,y,0,1,0,0},{x+w,y,0,1,1,0},{x,y+h,0,1,0,1},{x+w,y+h,0,1,1,1}};
 result=d->DrawPrimitiveUP(D3DPT_TRIANGLESTRIP,2,q,sizeof q[0]);
}

inline void measure(){if(!pending)return;UINT64 a{},b{},f{};if(start->GetData(&a,sizeof a,0)==S_OK&&end->GetData(&b,sizeof b,0)==S_OK&&frequency->GetData(&f,sizeof f,0)==S_OK){pending=false;if(f&&b>=a){double ms=double(b-a)*1000/double(f);gpuTotalMs+=ms;gpuMaxMs=std::max(gpuMaxMs,ms);++gpuSamples;}}}
inline void draw(IDirect3DDevice9* d){
 projected_lighting::Parameters p;{std::lock_guard<std::mutex> lock(projected_lighting::parameterMutex);p=projected_lighting::parameters;}
 // Compile once at scene startup, not on the user's first toggle. Temporary
 // light/menu/wheel inactivity frees maps and captured state, not programs.
 if(!warmAttempted&&gameplay&&projected_lighting::enabled){warmAttempted=true;prepare(d);projected_lighting::prepare(d);}
 unsigned flags=world_lighting::releaseFlags(requested.load());if((!flags&&!p.active)||!gameplay){if(state||attempted)release(false);return;}
 IDirect3DSurface9* ds=nullptr;d->GetDepthStencilSurface(&ds);if(ds!=projected_depth_adapter::surface||!ds){drop(ds);return;}
 float c[128]{};Vec eye;float e[4]{};if(!projected_lighting::camera(c,e)||!prepare(d)){++failures;drop(ds);return;}eye={e[0],e[1],e[2]};

 IDirect3DSurface9* rt=nullptr;d->GetRenderTarget(0,&rt);if(!rt){drop(ds);return;}D3DSURFACE_DESC rd{};rt->GetDesc(&rd);D3DVIEWPORT9 vp{};d->GetViewport(&vp);
 if((flags&&!colour.create(d,rd.Width,rd.Height,rd.Format,false))||((flags&2)&&!volume.create(d,std::min<DWORD>(640,(vp.Width+1)/2),std::min<DWORD>(640,(vp.Height+1)/2),D3DFMT_A16B16G16R16F,false))){++failures;drop(ds);drop(rt);return;}
 if(!(flags&2))volume.release();
 LARGE_INTEGER begin{},finish{},freq{};if(projected_lighting::measureGpu){QueryPerformanceCounter(&begin);QueryPerformanceFrequency(&freq);}
 measure();bool timing=!pending&&start&&end&&frequency;if(timing){frequency->Issue(D3DISSUE_END);start->Issue(D3DISSUE_END);}
 IDirect3DSurface9* extra[3]{};for(unsigned i=1;i<4;i++)d->GetRenderTarget(i,&extra[i-1]);
 state->Capture();bool began=SUCCEEDED(d->BeginScene());baseline(d);for(unsigned i=1;i<4;i++)d->SetRenderTarget(i,nullptr);
 unsigned frame=generation.load();bool okay=true;
 if(frame!=builtGeneration){builtGeneration=frame;valid=world_shadow_scene::collect(snapshot,eye,p.active,flags!=0,p.origin[3]+scene::distance(eye,{p.origin[0],p.origin[1],p.origin[2]}));sunValid=lampValid=false;roomValid[0]=roomValid[1]=false;
  if(valid){
   if(snapshot.sun){
    Vec z=unit(snapshot.sunDirection),x=unit(scene::cross(std::abs(z.z)>.98f?Vec{0,1,0}:Vec{0,0,1},z)),y=scene::cross(z,x);
    float basis[9]={x.x,x.y,x.z,y.x,y.y,y.z,z.x,z.y,z.z};shadow_visibility::Bounds bounds;
    for(const auto& b:snapshot.batches){Vec w=b.centre+snapshot.origin;bounds.sphere(basis,w.x,w.y,w.z,b.radius);}
    auto cell=scene::cell(*reinterpret_cast<void**>(0x11DEA3C));auto now=GetTickCount64();
    bool refit=coverageCell!=cell||!sceneCoverage.contains(bounds,16);
    if(refit){sceneCoverage=shadow_visibility::Coverage::fit(bounds);coverageCell=cell;farCached=false;}
    float nearOrigin=sceneCoverage.z-dot(z,snapshot.origin);
    matrix(sunMatrix,z*nearOrigin,z,false,0,sceneCoverage.depth);
    matrix(sunMiddleMatrix,z*nearOrigin,z,false,0,sceneCoverage.depth,12000,1);
    sunValid=sceneCoverage.half>0&&sunMap.create(d,2048,2048,D3DFMT_R32F,true)&&map(d,sunMap,sunMatrix);
    sunValid=sunValid&&sunMiddleMap.create(d,2048,2048,D3DFMT_R32F,false)&&map(d,sunMiddleMap,sunMiddleMatrix,&sunMap);
    // Animation changes the total node count without changing distant LOD.
    // Keep its bounded 250 ms refresh instead of invalidating on every actor.
    bool refresh=!farCached||farCell!=cell||now-farAt>=250||farNodes!=snapshot.gpuMeshes.size();
    if(refresh&&sunValid){
     // Absolute scene fit, not a radius about the player. Last-level coverage
     // includes all admitted native caster bounds with no outer fade-to-light.
     Vec centre=x*sceneCoverage.x+y*sceneCoverage.y+z*sceneCoverage.z-snapshot.origin;
     float half=sceneCoverage.half,depth=sceneCoverage.depth;
     float rows[16]={x.x/half,x.y/half,x.z/half,-dot(x,centre)/half,y.x/half,y.y/half,y.z/half,-dot(y,centre)/half,
      z.x/depth,z.y/depth,z.z/depth,-dot(z,centre)/depth,0,0,0,1};memcpy(sunFarMatrix,rows,sizeof rows);
     farCached=sunFarMap.create(d,2048,2048,D3DFMT_R32F,false)&&map(d,sunFarMap,sunFarMatrix,&sunMap);
     if(farCached){memcpy(farSavedMatrix,sunFarMatrix,sizeof farSavedMatrix);farAt=now;farOrigin=snapshot.origin;farDirection=z;farCell=cell;farNodes=unsigned(snapshot.gpuMeshes.size());++farUpdates;}
    }else if(farCached){auto delta=snapshot.origin-farOrigin;shadow_visibility::rebase(sunFarMatrix,farSavedMatrix,delta.x,delta.y,delta.z);++farReuses;}
    sunValid=sunValid&&farCached;okay&=sunValid;
   }else{sunMap.release();sunMiddleMap.release();sunFarMap.release();farCached=false;}

   for(unsigned i=0;i<2;++i){
    if(i<snapshot.roomCount){roomValid[i]=roomShadow(d,roomMap[i],snapshot.room[i]);okay&=roomValid[i];}
    else roomMap[i].release();
   }
   if(p.active){Vec origin{p.origin[0],p.origin[1],p.origin[2]},dir{p.direction[0],p.direction[1],p.direction[2]};matrix(lampMatrix,origin-snapshot.origin,dir,true,std::acos(p.direction[3])*2.15f,p.origin[3]);lampValid=lampMap.create(d,512,512,D3DFMT_R32F,true)&&map(d,lampMap,lampMatrix);okay&=lampValid;}else{lampMap.release();}
  }
 }
 if(flags&&okay&&valid&&(sunValid||lampValid||roomValid[0]||roomValid[1])){
  d->SetTexture(0,nullptr);d->SetDepthStencilSurface(nullptr);d->SetRenderTarget(0,rt);
  result=d->StretchRect(rt,nullptr,colour.surface,nullptr,D3DTEXF_NONE);okay=SUCCEEDED(result);
  memcpy(c+16,sunMatrix,64);memcpy(c+32,lampMatrix,64);Vec shift=eye-snapshot.origin;memcpy(c+48,&shift,12);memcpy(c+52,&snapshot.sunColour,12);memcpy(c+56,&snapshot.sunDirection,12);
  memcpy(c+60,p.origin,16);for(int i=0;i<3;i++)c[60+i]-=(&snapshot.origin.x)[i];memcpy(c+64,p.direction,16);memcpy(c+68,p.colour,16);
  c[72]=sunValid?1.f:0;c[73]=lampValid?1.f:0;c[74]=.75f/std::max(sceneCoverage.depth,1.f);c[75]=(flags&1)?1.f:0;c[76]=volume.w?1.f/volume.w:0;c[77]=volume.h?1.f/volume.h:0;c[78]=(flags&2)?1.f:0;
  memcpy(c+80,sunFarMatrix,64);memcpy(c+112,sunMiddleMatrix,64);
  for(unsigned i=0;i<2;++i){
   float* position=c+96+i*8;const auto& light=snapshot.room[i];Vec relative=light.position-snapshot.origin;
   memcpy(position,&relative,12);position[3]=light.radius;memcpy(position+4,&light.colour,12);position[7]=roomValid[i]?1.f:0;
  }
  d->SetPixelShaderConstantF(0,c,32);sampler(d,0,projected_depth_adapter::texture);sampler(d,1,colour.texture);sampler(d,2,sunValid?sunMap.texture:nullptr);sampler(d,3,lampValid?lampMap.texture:nullptr);sampler(d,5,sunValid?sunFarMap.texture:nullptr);sampler(d,8,sunValid?sunMiddleMap.texture:nullptr);
  sampler(d,6,roomValid[0]?roomMap[0].texture:nullptr);sampler(d,7,roomValid[1]?roomMap[1].texture:nullptr);
  if(okay&&(flags&2)){d->SetRenderTarget(0,volume.surface);d->SetPixelShader(volumePS);quad(d,{0,0,volume.w,volume.h,0,1});okay=SUCCEEDED(result);}
  if(okay){d->SetRenderTarget(0,rt);sampler(d,4,(flags&2)?volume.texture:nullptr);d->SetPixelShader(compositePS);quad(d,vp);okay=SUCCEEDED(result);if(okay)++frames;}
 }
 for(int i=0;i<9;i++)d->SetTexture(i,nullptr);d->SetRenderTarget(0,rt);for(unsigned i=1;i<4;i++){d->SetRenderTarget(i,extra[i-1]);drop(extra[i-1]);}d->SetDepthStencilSurface(ds);state->Apply();d->SetViewport(&vp);if(began)d->EndScene();drop(rt);drop(ds);
 if(timing){end->Issue(D3DISSUE_END);pending=true;}if(projected_lighting::measureGpu){QueryPerformanceCounter(&finish);double ms=double(finish.QuadPart-begin.QuadPart)*1000/double(freq.QuadPart);cpuTotalMs+=ms;cpuMaxMs=std::max(cpuMaxMs,ms);++cpuSamples;}if(!okay||!valid)++failures;
}
// Called inside the existing flashlight's saved D3D state. Relative-eye
// projection keeps the shadow map's scene origin identical for either eye.
inline bool bindLamp(IDirect3DDevice9* d,const float* eye,float* transform){
 if(!gameplay||!valid||!lampValid)return false;
 memcpy(transform,lampMatrix,64);float delta[4]={eye[0]-snapshot.origin.x,eye[1]-snapshot.origin.y,eye[2]-snapshot.origin.z,0};
 for(int r=0;r<4;r++)transform[r*4+3]+=lampMatrix[r*4]*delta[0]+lampMatrix[r*4+1]*delta[1]+lampMatrix[r*4+2]*delta[2];
 sampler(d,2,lampMap.texture);return true;
}
}
