// Run against the user's original TTWVR.dll. Map it as data for the adapter
// checks and shader source. The game and its helper processes do not run.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cassert>
#include <cstdio>
#include "ttr118_wrist_cone.hpp"
#include "lamp_shadow_shaders.hpp"
#include "shadow_visibility.hpp"
#pragma comment(lib,"user32.lib")
#pragma comment(lib,"d3d9.lib")

static void checkGround(IDirect3DDevice9* d,IDirect3DSurface9* target,IDirect3DSurface9* cpu,const float* triangle) {
    std::string source=std::string(wristBeamShader)+R"(
        sampler2D depths:register(s0);float4 grade:register(c0);
        float4 main(float2 uv:TEXCOORD0):COLOR0{
            float2 texel=float2(252,253)+uv*float2(7.35,6.5);
            float2 projected=((texel+.5)/512-.5)*float2(2,-2);
            float z=.99+dot(texel-256,grade.xy);
            float4 q=float4(projected,z,1)*100;
            return float4(fcVisibility(depths,q,0),fcVisibility(depths,q,fcReceiverSlope(q)),0,1);
        })";
    ID3DBlob* code=nullptr;
    assert(SUCCEEDED(D3DCompile(source.data(),source.size(),nullptr,nullptr,nullptr,"main","ps_3_0",
                                D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,nullptr)));
    IDirect3DPixelShader9* shader=nullptr;
    assert(SUCCEEDED(d->CreatePixelShader(static_cast<DWORD*>(code->GetBufferPointer()),&shader)));
    code->Release();d->SetPixelShader(shader);
    IDirect3DTexture9* map=nullptr;
    assert(SUCCEEDED(d->CreateTexture(512,512,1,0,D3DFMT_R32F,D3DPOOL_MANAGED,&map,nullptr)));
    d->SetTexture(0,map);d->SetSamplerState(0,D3DSAMP_MINFILTER,D3DTEXF_POINT);d->SetSamplerState(0,D3DSAMP_MAGFILTER,D3DTEXF_POINT);
    unsigned oldStripes=0,newStripes=0,lostShadows=0;
    for(float xSlope:{-.0004f,.0004f})for(float ySlope:{-.0003f,.0003f}){
        float grade[]={xSlope,ySlope,0,0};d->SetPixelShaderConstantF(0,grade,1);
        D3DLOCKED_RECT lock{};assert(SUCCEEDED(map->LockRect(0,&lock,nullptr,0)));
        for(int y=0;y<512;++y){
            auto row=reinterpret_cast<float*>(static_cast<char*>(lock.pBits)+y*lock.Pitch);
            for(int x=0;x<512;++x)row[x]=.99f+(x-256)*xSlope+(y-256)*ySlope-(x>=256?.02f:0);
        }
        map->UnlockRect(0);
        assert(SUCCEEDED(d->BeginScene()));assert(SUCCEEDED(d->DrawPrimitiveUP(D3DPT_TRIANGLELIST,1,triangle,24)));d->EndScene();
        assert(SUCCEEDED(d->GetRenderTargetData(target,cpu)));assert(SUCCEEDED(cpu->LockRect(&lock,nullptr,D3DLOCK_READONLY)));
        for(int y=1;y<7;++y){
            auto row=reinterpret_cast<DWORD*>(static_cast<char*>(lock.pBits)+y*lock.Pitch);
            for(int x=0;x<3;++x){oldStripes+=((row[x]>>16)&255)<250;newStripes+=((row[x]>>8)&255)<250;}
            for(int x=5;x<8;++x)lostShadows+=((row[x]>>8)&255)>4;
        }
        cpu->UnlockRect();
    }
    printf("Sloped ground: striped samples before %u, after %u, blocked samples leaking light %u\n",oldStripes,newStripes,lostShadows);
    assert(oldStripes>0 && !newStripes && !lostShadows);
    d->SetTexture(0,nullptr);d->SetPixelShader(nullptr);map->Release();shader->Release();
}

static void checkLeafCutout(IDirect3DDevice9* d,IDirect3DSurface9* target,IDirect3DSurface9* cpu) {
    // Supply interpolants to the production caster pixel shader. The texture
    // contains empty card, exact cutoff, first surviving alpha and solid leaf.
    std::string source=std::string(lamp_shadow_shaders::caster)+R"(
        float4 leaf(float2 uv:TEXCOORD0,float2 pixel:VPOS):COLOR0{
            VSOut v=(VSOut)0;v.uv=uv;v.zw=float2(.25,1);v.a=1;return ps(v,pixel);
        })";
    ID3DBlob* code=nullptr;
    assert(SUCCEEDED(D3DCompile(source.data(),source.size(),nullptr,nullptr,nullptr,"leaf","ps_3_0",
                                D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,nullptr)));
    IDirect3DPixelShader9* shader=nullptr;
    assert(SUCCEEDED(d->CreatePixelShader(static_cast<DWORD*>(code->GetBufferPointer()),&shader)));
    code->Release();d->SetPixelShader(shader);
    IDirect3DTexture9* leaf=nullptr;
    assert(SUCCEEDED(d->CreateTexture(4,1,1,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&leaf,nullptr)));
    d->SetTexture(0,leaf);
    for(unsigned reference:{0u,92u}){
        D3DLOCKED_RECT lock{};assert(SUCCEEDED(leaf->LockRect(0,&lock,nullptr,0)));
        DWORD pixels[]={0,reference<<24,(reference+1)<<24,0xff000000};
        memcpy(lock.pBits,pixels,sizeof pixels);leaf->UnlockRect(0);
        for(int shift:{0,1}){
            const float dx=float(shift);
            const float triangle[][6]={{dx-.5f,-.5f,.5f,1,0,0},{dx+15.5f,-.5f,.5f,1,2,0},{dx-.5f,15.5f,.5f,1,0,2}};
            for(int mode:{0,1,2}){ // Shadows disabled, old cutoff, corrected cutoff.
                const float cutoff=mode==2?shadow_visibility::cutoutThreshold(4844,(unsigned char)reference):reference/255.f;
                const float alpha[]={1,cutoff,1,0};d->SetPixelShaderConstantF(4,alpha,1);
                assert(SUCCEEDED(d->Clear(0,nullptr,D3DCLEAR_TARGET,0xffffffff,1,0)));
                if(mode){assert(SUCCEEDED(d->BeginScene()));
                    assert(SUCCEEDED(d->DrawPrimitiveUP(D3DPT_TRIANGLELIST,1,triangle,sizeof triangle[0])));d->EndScene();}
                assert(SUCCEEDED(d->GetRenderTargetData(target,cpu)));assert(SUCCEEDED(cpu->LockRect(&lock,nullptr,D3DLOCK_READONLY)));
                const auto row=reinterpret_cast<const DWORD*>(static_cast<const char*>(lock.pBits)+lock.Pitch);
                for(int i=0;i<4;i++){
                    bool cast=(row[2*i+shift]&255)==0 && row[2*i+shift]!=0xffffffff;
                    bool expected=mode==1?(!reference||i>=1):(mode==2&&i>=2);
                    assert(cast==expected);
                }
                cpu->UnlockRect();
            }
        }
    }
    puts("Leaf cutouts: reproduced the old corner shadow; both positions reject the cutoff, retain the leaf and clear with shadows off.");
    d->SetTexture(0,nullptr);d->SetPixelShader(nullptr);leaf->Release();shader->Release();
}

int wmain(int argc,wchar_t** argv) {
    if(argc!=2)return 2;
    auto module=LoadLibraryExW(argv[1],nullptr,DONT_RESOLVE_DLL_REFERENCES);
    assert(module);
    auto host=build_adapter::identifyTTWVR(module);
    assert(build_adapter::fieldBuild(host)&&build_adapter::enableInventory120(module));
    auto layout=ttr_rt::layout(host);
    printf("Verified field adapter for TTWVR %s, lamp sampler %u\n",layout->version,layout->depthSampler);
    assert(ttr118_wrist_cone::install(module,*layout,nullptr));
    auto& source=ttr118_wrist_cone::composite;
    ID3DBlob *code=nullptr,*errors=nullptr;
    HRESULT hr=D3DCompile(source.data(),source.size(),nullptr,nullptr,nullptr,"main","ps_3_0",
                          D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,&errors);
    if(errors){puts(static_cast<char*>(errors->GetBufferPointer()));errors->Release();}
    assert(SUCCEEDED(hr));
    ID3DBlob* indoor=nullptr;
    if(layout->meshDraw){
        D3D_SHADER_MACRO flags[]={{"RT_INDOOR","1"},{nullptr,nullptr}};
        errors=nullptr;
        hr=D3DCompile(source.data(),source.size(),nullptr,flags,nullptr,"main","ps_3_0",D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&indoor,&errors);
        if(errors){puts(static_cast<char*>(errors->GetBufferPointer()));errors->Release();}
        assert(SUCCEEDED(hr));
    }
    auto win=CreateWindowW(L"STATIC",L"RT composite test",WS_POPUP,0,0,8,8,nullptr,nullptr,GetModuleHandle(nullptr),nullptr);
    auto api=Direct3DCreate9(D3D_SDK_VERSION);
    D3DPRESENT_PARAMETERS pp{};pp.Windowed=TRUE;pp.SwapEffect=D3DSWAPEFFECT_DISCARD;pp.hDeviceWindow=win;
    pp.BackBufferWidth=pp.BackBufferHeight=8;pp.BackBufferFormat=D3DFMT_A8R8G8B8;
    IDirect3DDevice9* d=nullptr;
    assert(SUCCEEDED(api->CreateDevice(0,D3DDEVTYPE_HAL,win,D3DCREATE_SOFTWARE_VERTEXPROCESSING,&pp,&d)));
    IDirect3DPixelShader9* shader=nullptr;
    assert(SUCCEEDED(d->CreatePixelShader(static_cast<DWORD*>(code->GetBufferPointer()),&shader)));
    d->SetPixelShader(shader);code->Release();
    IDirect3DSurface9 *target=nullptr,*cpu=nullptr;
    assert(SUCCEEDED(d->GetRenderTarget(0,&target)));
    assert(SUCCEEDED(d->CreateOffscreenPlainSurface(8,8,pp.BackBufferFormat,D3DPOOL_SYSTEMMEM,&cpu,nullptr)));
    IDirect3DTexture9* textures[5]{};
    for(unsigned i=0;i<=layout->depthSampler;++i){
        assert(SUCCEEDED(d->CreateTexture(1,1,1,0,D3DFMT_A32B32G32R32F,D3DPOOL_MANAGED,&textures[i],nullptr)));
        d->SetTexture(i,textures[i]);
    }
    auto texel=[&](unsigned slot,float r,float g,float b,float a){
        D3DLOCKED_RECT lock{};float rgba[]={r,g,b,a};
        assert(SUCCEEDED(textures[slot]->LockRect(0,&lock,nullptr,0)));
        memcpy(lock.pBits,rgba,sizeof rgba);textures[slot]->UnlockRect(0);
    };
    float c[22][4]{};
    c[1][2]=c[1][3]=1; // UV clamp
    c[7][0]=c[7][1]=c[7][2]=c[7][3]=c[8][3]=1;
    c[12][0]=1;c[12][1]=2;c[12][3]=1;c[13][3]=1;
    c[14][3]=.96f;c[15][1]=1;c[15][3]=.99f; // looking along the wrist axis
    c[18][3]=.5f;c[19][3]=1; // fixed depth .5 in the wrist map
    c[20][0]=1000;c[20][1]=1;c[21][0]=c[21][1]=c[21][2]=1;
    d->SetPixelShaderConstantF(0,&c[0][0],22);
    d->SetFVF(D3DFVF_XYZRHW|D3DFVF_TEX1);d->SetRenderState(D3DRS_CULLMODE,D3DCULL_NONE);
    const float triangle[][6]={{-.5f,-.5f,.5f,1,0,0},{15.5f,-.5f,.5f,1,2,0},{-.5f,15.5f,.5f,1,0,2}};
    texel(0,.4f,.4f,.4f,1);texel(1,.25f,1,0,0);
    if(layout->meshDraw)texel(3,.25f,1,0,0);
    auto sample=[&](float nativeVisibility,float wristVisibility){
        texel(2,0,0,nativeVisibility,0);texel(layout->depthSampler,wristVisibility,0,0,1);
        assert(SUCCEEDED(d->BeginScene()));
        assert(SUCCEEDED(d->DrawPrimitiveUP(D3DPT_TRIANGLELIST,1,triangle,sizeof triangle[0])));
        d->EndScene();assert(SUCCEEDED(d->GetRenderTargetData(target,cpu)));
        D3DLOCKED_RECT lock{};assert(SUCCEEDED(cpu->LockRect(&lock,nullptr,D3DLOCK_READONLY)));
        const auto pixel=static_cast<DWORD*>(lock.pBits)[0]&255;cpu->UnlockRect();return pixel;
    };
    auto lit=sample(1,1),nativeOnly=sample(0,1),shadow=sample(1,0),both=sample(0,0);
    printf("RT receiver (8-bit blue): lit %lu, native blocker only %lu, wrist blocker %lu, both %lu\n",
           lit,nativeOnly,shadow,both);
    assert(lit==nativeOnly && shadow==both && lit>shadow+20);
    if(indoor){
        // Interior cells use their own compiled variant of the same source.
        IDirect3DPixelShader9* inside=nullptr;
        assert(SUCCEEDED(d->CreatePixelShader(static_cast<DWORD*>(indoor->GetBufferPointer()),&inside)));
        indoor->Release();d->SetPixelShader(inside);
        const auto room=sample(1,1),blocked=sample(1,0);
        c[20][0]=0;d->SetPixelShaderConstantF(20,c[20],1);
        const auto lampOff=sample(1,1);
        c[20][0]=1000;d->SetPixelShaderConstantF(20,c[20],1);
        printf("RT receiver indoors: lit %lu, wrist blocker %lu, lamp off %lu\n",room,blocked,lampOff);
        assert(room>blocked+20 && room>lampOff+20 && blocked==lampOff);
        d->SetPixelShader(shader);inside->Release();
    }
    c[20][1]=0; // No current wrist map: preserve TTR's native visibility.
    d->SetPixelShaderConstantF(20,c[20],1);
    const auto nativeLit=sample(1,0),nativeShadow=sample(0,1);
    printf("RT receiver without a wrist map: native lit %lu, native shadow %lu\n",nativeLit,nativeShadow);
    assert(nativeLit>nativeShadow+20);
    checkGround(d,target,cpu,&triangle[0][0]);
    checkLeafCutout(d,target,cpu);
    for(unsigned i=0;i<=layout->depthSampler;++i){d->SetTexture(i,nullptr);textures[i]->Release();}
    d->SetPixelShader(nullptr);shader->Release();cpu->Release();target->Release();
    d->Release();api->Release();DestroyWindow(win);FreeLibrary(module);
}
