#pragma once
#include <d3dcompiler.h>
#pragma comment(lib,"d3dcompiler.lib")
namespace projected_depth_probe {
template<class T>struct Ref{T* p=nullptr;~Ref(){if(p)p->Release();}T** out(){return &p;}};
inline bool done=false;
inline void camera(FILE* f){
 __try{
  auto graph=*reinterpret_cast<unsigned char**>(0x11DEB7C);
  auto cam=graph?*reinterpret_cast<unsigned char**>(graph+0xAC):nullptr;
  fprintf(f,"camera=%p graph=%p\n",cam,graph);
  if(cam){for(unsigned off:{0x68u,0x9cu,0xdcu}){fprintf(f,"%x:",off);for(int i=0;i<(off==0xdc?6:off==0x68?13:16);i++)fprintf(f," %.9g",reinterpret_cast<float*>(cam+off)[i]);fputc('\n',f);}}
 }__except(EXCEPTION_EXECUTE_HANDLER){fputs("camera unavailable\n",f);}
}
inline void run(IDirect3DDevice9* d,const char* directory){
 if(done)return;
 Ref<IDirect3DSurface9> ds,rt;D3DSURFACE_DESC desc{};
 if(FAILED(d->GetDepthStencilSurface(ds.out()))||!ds.p||FAILED(ds.p->GetDesc(&desc))||desc.Width<1000)return;
 done=true;
 char path[MAX_PATH];sprintf_s(path,"%s\\projected-depth-sample.txt",directory);FILE* f=nullptr;fopen_s(&f,path,"w");if(!f)return;
 camera(f);
 Ref<IDirect3DStateBlock9> state;Ref<IDirect3DTexture9> depth;Ref<IDirect3DSurface9> level,tinyTarget,read;
 Ref<IDirect3DPixelShader9> ps;Ref<ID3DBlob> code,error;
 d->GetRenderTarget(0,rt.out());D3DVIEWPORT9 vp{};d->GetViewport(&vp);
 auto hr=d->CreateStateBlock(D3DSBT_ALL,state.out());if(FAILED(hr)){fclose(f);return;}state.p->Capture();
 bool began=SUCCEEDED(d->BeginScene());
 hr=ds.p->GetContainer(__uuidof(IDirect3DTexture9),reinterpret_cast<void**>(depth.out()));bool direct=SUCCEEDED(hr);if(!direct)hr=d->CreateTexture(desc.Width,desc.Height,1,D3DUSAGE_DEPTHSTENCIL,(D3DFORMAT)MAKEFOURCC('I','N','T','Z'),D3DPOOL_DEFAULT,depth.out(),nullptr);
 fprintf(f,"INTZ create=%08lx %ux%u\n",hr,desc.Width,desc.Height);
 if(SUCCEEDED(hr)){
  depth.p->GetSurfaceLevel(0,level.out());
  hr=direct?S_OK:d->StretchRect(ds.p,nullptr,level.p,nullptr,D3DTEXF_NONE);fprintf(f,"depth copy=%08lx\n",hr);
  if(FAILED(hr)){
   d->SetVertexShader(nullptr);d->SetPixelShader(nullptr);d->SetFVF(D3DFVF_XYZ);d->SetRenderState(D3DRS_COLORWRITEENABLE,0);d->SetRenderState(D3DRS_ZWRITEENABLE,FALSE);d->SetRenderState(D3DRS_ZENABLE,TRUE);
   d->SetTexture(0,depth.p);float vertex[3]{};d->DrawPrimitiveUP(D3DPT_POINTLIST,1,vertex,sizeof(vertex));
   hr=d->SetRenderState(D3DRS_POINTSIZE,MAKEFOURCC('R','E','S','Z'));fprintf(f,"RESZ trigger=%08lx\n",hr);d->SetRenderState(D3DRS_POINTSIZE,0);
  }
  const char source[]="sampler2D Depth:register(s0);float4 main(float2 uv:TEXCOORD0):COLOR0{float z=tex2D(Depth,uv).r;return float4(1-z,frac(z*100),z<.999999?1:0,1);}";
  hr=D3DCompile(source,sizeof(source)-1,nullptr,nullptr,nullptr,"main","ps_3_0",0,0,code.out(),error.out());fprintf(f,"shader compile=%08lx\n",hr);
  if(SUCCEEDED(hr))hr=d->CreatePixelShader((DWORD*)code.p->GetBufferPointer(),ps.out());
  if(SUCCEEDED(hr))hr=d->CreateRenderTarget(16,16,D3DFMT_A8R8G8B8,D3DMULTISAMPLE_NONE,0,FALSE,tinyTarget.out(),nullptr);
  if(SUCCEEDED(hr))hr=d->CreateOffscreenPlainSurface(16,16,D3DFMT_A8R8G8B8,D3DPOOL_SYSTEMMEM,read.out(),nullptr);
  if(SUCCEEDED(hr)){
   d->SetDepthStencilSurface(nullptr);d->SetRenderTarget(0,tinyTarget.p);D3DVIEWPORT9 tiny{0,0,16,16,0,1};d->SetViewport(&tiny);
   d->SetVertexShader(nullptr);d->SetPixelShader(ps.p);d->SetFVF(D3DFVF_XYZRHW|D3DFVF_TEX1);
   d->SetRenderState(D3DRS_ZENABLE,FALSE);d->SetRenderState(D3DRS_ALPHABLENDENABLE,FALSE);d->SetRenderState(D3DRS_ALPHATESTENABLE,FALSE);d->SetRenderState(D3DRS_SCISSORTESTENABLE,FALSE);d->SetRenderState(D3DRS_CULLMODE,D3DCULL_NONE);d->SetRenderState(D3DRS_COLORWRITEENABLE,15);d->SetRenderState(D3DRS_SRGBWRITEENABLE,FALSE);
   d->SetTexture(0,depth.p);d->SetSamplerState(0,D3DSAMP_MINFILTER,D3DTEXF_POINT);d->SetSamplerState(0,D3DSAMP_MAGFILTER,D3DTEXF_POINT);d->SetSamplerState(0,D3DSAMP_MIPFILTER,D3DTEXF_NONE);d->SetSamplerState(0,D3DSAMP_SRGBTEXTURE,FALSE);
   float vertices[4][6]={{-.5f,-.5f,0,1,0,0},{15.5f,-.5f,0,1,1,0},{-.5f,15.5f,0,1,0,1},{15.5f,15.5f,0,1,1,1}};
   hr=d->DrawPrimitiveUP(D3DPT_TRIANGLESTRIP,2,vertices,sizeof(vertices[0]));fprintf(f,"sample draw=%08lx\n",hr);
   hr=d->GetRenderTargetData(tinyTarget.p,read.p);fprintf(f,"readback=%08lx\n",hr);
   if(SUCCEEDED(hr)){D3DLOCKED_RECT lock{};if(SUCCEEDED(read.p->LockRect(&lock,nullptr,D3DLOCK_READONLY))){for(int y=0;y<16;y++){for(int x=0;x<16;x++)fprintf(f,"%08x ",reinterpret_cast<unsigned*>(static_cast<unsigned char*>(lock.pBits)+y*lock.Pitch)[x]);fputc('\n',f);}read.p->UnlockRect();}}
  }
 }
 d->SetTexture(0,nullptr);d->SetRenderTarget(0,rt.p);d->SetDepthStencilSurface(ds.p);state.p->Apply();d->SetViewport(&vp);if(began)d->EndScene();fclose(f);
}
}
