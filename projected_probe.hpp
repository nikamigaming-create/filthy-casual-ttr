#pragma once
#include <d3d9.h>
#include <cstdio>
#include <cstring>
#include <atomic>
#include "build_adapter.hpp"
#include "projected_depth_probe.hpp"
#include "projected_depth_adapter.hpp"
#include "projected_lighting.hpp"
// Private, bounded D3D9 observation only. No render-state/resource changes.
// NiDX9Renderer singleton and device layout corroborated in JIP netimmerse.h.
namespace projected_probe {
inline std::atomic<bool> active{false};
inline bool attempted=false;inline char output[MAX_PATH]{};
using End=HRESULT(__stdcall*)(IDirect3DDevice9*);
using Transform=HRESULT(__stdcall*)(IDirect3DDevice9*,D3DTRANSFORMSTATETYPE,const D3DMATRIX*);
inline End originalEnd=nullptr;inline Transform originalTransform=nullptr;
inline D3DMATRIX lastPerspective{},lastView{};inline unsigned perspectiveCalls=0,frames=0,written=0;
inline HRESULT __stdcall transform(IDirect3DDevice9* d,D3DTRANSFORMSTATETYPE type,const D3DMATRIX* m){
 auto hr=originalTransform(d,type,m);
 if(SUCCEEDED(hr)&&m){if(type==D3DTS_VIEW)lastView=*m;if(type==D3DTS_PROJECTION&&fabsf(m->_44)<.01f&&fabsf(m->_34)>.01f){lastPerspective=*m;++perspectiveCalls;}}
 return hr;
}
inline void matrix(FILE* f,const D3DMATRIX& m){fputc('[',f);for(int i=0;i<16;i++)fprintf(f,"%s%.8g",i?",":"",reinterpret_cast<const float*>(&m)[i]);fputc(']',f);}
inline HRESULT __stdcall end(IDirect3DDevice9* d){
 if(active&&written<16&&++frames%30==0){
  IDirect3DSurface9 *rt=nullptr,*ds=nullptr;IDirect3DTexture9* tex=nullptr;D3DSURFACE_DESC rd{},sd{};D3DVIEWPORT9 vp{};D3DMATRIX v{},p{};
  HRESULT rh=d->GetRenderTarget(0,&rt),dh=d->GetDepthStencilSurface(&ds),th=E_FAIL;
  if(rt)rt->GetDesc(&rd);if(ds){ds->GetDesc(&sd);th=ds->GetContainer(__uuidof(IDirect3DTexture9),reinterpret_cast<void**>(&tex));}
  d->GetViewport(&vp);d->GetTransform(D3DTS_VIEW,&v);d->GetTransform(D3DTS_PROJECTION,&p);
  FILE* f=nullptr;fopen_s(&f,output,"a");if(f){
   fprintf(f,"{\"frame\":%u,\"rt\":[%u,%u,%u,%u],\"ds\":[%u,%u,%u,%u],\"results\":[%ld,%ld,%ld],\"viewport\":[%u,%u,%u,%u],\"perspectiveCalls\":%u,\"view\":",frames,rd.Width,rd.Height,rd.Format,rd.MultiSampleType,sd.Width,sd.Height,sd.Format,sd.MultiSampleType,rh,dh,th,vp.X,vp.Y,vp.Width,vp.Height,perspectiveCalls);
   matrix(f,v);fputs(",\"projection\":",f);matrix(f,p);fputs(",\"lastPerspective\":",f);matrix(f,lastPerspective);fputs(",\"lastView\":",f);matrix(f,lastView);fputs("}\n",f);fclose(f);++written;
  }
  if(tex)tex->Release();if(ds)ds->Release();if(rt)rt->Release();
 }
 return originalEnd(d);
}
// FNV live PID15472: 874414 pushes two zero args, calls 872DD0,
// caller adds 8; target writes two state bytes and returns with plain RET.
inline IDirect3DDevice9* device(){auto renderer=*reinterpret_cast<unsigned char**>(0x11F4748);return renderer?*reinterpret_cast<IDirect3DDevice9**>(renderer+0x288):nullptr;}
inline HRESULT __stdcall noEnd(IDirect3DDevice9*){return S_OK;}
inline void __cdecl worldEnd(int a,int b){
 if(auto d=device()){projected_lighting::draw(d);end(d);if(active&&frames>90){char directory[MAX_PATH]{};GetEnvironmentVariableA("SEATED_TEST_DIR",directory,MAX_PATH);projected_depth_probe::run(d,directory);}}
 reinterpret_cast<void(__cdecl*)(int,int)>(0x872DD0)(a,b);
}
inline void install(bool playing){
 active=playing;if(attempted)return;
 char directory[MAX_PATH]{},marker[MAX_PATH]{};
 if(!GetEnvironmentVariableA("SEATED_TEST_DIR",directory,MAX_PATH))return;
 sprintf_s(marker,"%s\\projected-probe.enable",directory);if(GetFileAttributesA(marker)==INVALID_FILE_ATTRIBUTES)return;
 attempted=true;if(!build_adapter::heldModule())return;
 const unsigned char call[]={0x6a,0,0x6a,0,0xe8,0xb3,0xe9,0xff,0xff,0x83,0xc4,8};
 const unsigned char target[]={0x55,0x8b,0xec,0x8a,0x45,8,0xa2};
 if(memcmp((void*)0x874414,call,sizeof(call))||memcmp((void*)0x872dd0,target,sizeof(target)))return;
 auto d=device();if(!d)return;D3DDEVICE_CREATION_PARAMETERS cp{};if(FAILED(d->GetCreationParameters(&cp)))return;
 projected_depth_adapter::install(d);projected_depth_adapter::beforeReset=projected_lighting::release;char flag[MAX_PATH];sprintf_s(flag,"%s\\projected-shader.enable",directory);projected_lighting::enabled=GetFileAttributesA(flag)!=INVALID_FILE_ATTRIBUTES;DWORD protection=0;if(!VirtualProtect((void*)0x874418,5,PAGE_EXECUTE_READWRITE,&protection))return;
 sprintf_s(output,"%s\\projected-depth-probe.jsonl",directory);originalEnd=noEnd;
 int rel=int(reinterpret_cast<unsigned char*>(&worldEnd)-reinterpret_cast<unsigned char*>(0x87441d));
 memcpy((void*)0x874419,&rel,4);FlushInstructionCache(GetCurrentProcess(),(void*)0x874418,5);
 DWORD ignored;VirtualProtect((void*)0x874418,5,protection,&ignored);
}
}
