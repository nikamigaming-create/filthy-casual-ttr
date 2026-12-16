#pragma once
#include <windows.h>
#include <d3d11.h>
#include <dxgi.h>
#include <wrl/client.h>
#include <algorithm>
#include <atomic>
#include <thread>

// Simulator desktop output. Present the exact right-eye render target produced for
// captures, without reading pixels back through the CPU or changing the game window.
namespace xrsim::desktop_eye {
using Microsoft::WRL::ComPtr;
inline std::atomic<HWND> window{};
inline std::atomic<bool> visible{};
inline std::thread ui;
inline ComPtr<IDXGISwapChain> chain;
inline ComPtr<ID3D11Texture2D> buffer;
inline UINT width{}, height{};
inline ULONGLONG lastPresent{};
inline constexpr wchar_t className[]=L"FC_Sim_Composed_Right_Eye";
inline constexpr UINT stopMessage=WM_APP+1;

inline LRESULT CALLBACK messages(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    if(msg==WM_CLOSE){visible=false;ShowWindow(hwnd,SW_HIDE);return 0;}
    if(msg==stopMessage){DestroyWindow(hwnd);return 0;}
    if(msg==WM_DESTROY){PostQuitMessage(0);return 0;}
    if(msg==WM_MOUSEACTIVATE)return MA_NOACTIVATE;
    return DefWindowProcW(hwnd,msg,wp,lp);
}
inline void start(){
    wchar_t option[8]{};
    if(GetEnvironmentVariableW(L"FC_SIM_DESKTOP_EYE",option,8)!=1 || option[0]!=L'1' || ui.joinable())return;
    HANDLE ready=CreateEventW(nullptr,TRUE,FALSE,nullptr);
    if(!ready)return;
    ui=std::thread([ready](){
        auto instance=GetModuleHandleW(nullptr);
        WNDCLASSW wc{};wc.hInstance=instance;wc.lpfnWndProc=messages;wc.lpszClassName=className;wc.hCursor=LoadCursor(nullptr,IDC_ARROW);
        if(!RegisterClassW(&wc)){SetEvent(ready);return;}
        HWND owner=CreateWindowExW(WS_EX_TOOLWINDOW,L"STATIC",L"",WS_POPUP,0,0,0,0,nullptr,nullptr,instance,nullptr);
        HWND hwnd=CreateWindowExW(WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW,className,L"Fallout VR | Simulator right eye",WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU,0,0,1,1,owner,nullptr,instance,nullptr);
        window=hwnd;visible=hwnd!=nullptr;SetEvent(ready);
        if(hwnd){MSG msg{};while(GetMessageW(&msg,nullptr,0,0)>0){TranslateMessage(&msg);DispatchMessageW(&msg);}}
        if(owner)DestroyWindow(owner);
        visible=false;window=nullptr;UnregisterClassW(className,instance);
    });
    WaitForSingleObject(ready,INFINITE);CloseHandle(ready);
}
inline void stop(){
    visible=false;buffer.Reset();chain.Reset();width=height=0;lastPresent=0;
    if(auto hwnd=window.load())PostMessageW(hwnd,stopMessage,0,0);
    if(ui.joinable())ui.join();
}
inline bool due(){
    if(!visible)return false;
    auto now=GetTickCount64();
    if(now-lastPresent<33)return false;
    lastPresent=now;return true;
}
inline bool configure(ID3D11Device* device,HWND hwnd,UINT w,UINT h){
    if(buffer && w==width && h==height)return true;
    buffer.Reset();chain.Reset();
    ComPtr<IDXGIDevice> dx;
    ComPtr<IDXGIAdapter> adapter;
    ComPtr<IDXGIFactory> factory;
    if(FAILED(device->QueryInterface(IID_PPV_ARGS(&dx))) || FAILED(dx->GetAdapter(&adapter)) || FAILED(adapter->GetParent(IID_PPV_ARGS(&factory))))return false;
    DXGI_SWAP_CHAIN_DESC desc{};
    desc.BufferDesc.Width=w;desc.BufferDesc.Height=h;desc.BufferDesc.Format=DXGI_FORMAT_B8G8R8A8_UNORM;
    desc.SampleDesc.Count=1;desc.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;desc.BufferCount=2;
    desc.OutputWindow=hwnd;desc.Windowed=TRUE;desc.SwapEffect=DXGI_SWAP_EFFECT_DISCARD;
    if(FAILED(factory->CreateSwapChain(device,&desc,&chain)) || FAILED(chain->GetBuffer(0,IID_PPV_ARGS(&buffer))))return false;
    factory->MakeWindowAssociation(hwnd,DXGI_MWA_NO_ALT_ENTER);
    MONITORINFO mon{sizeof(mon)};
    if(!GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTOPRIMARY),&mon))return false;
    auto area=mon.rcWork;
    float scale=std::min({1.f,float(area.right-area.left)*.8f/w,float(area.bottom-area.top)*.8f/h});
    RECT size{0,0,LONG(w*scale),LONG(h*scale)};
    AdjustWindowRectEx(&size,GetWindowLongW(hwnd,GWL_STYLE),FALSE,GetWindowLongW(hwnd,GWL_EXSTYLE));
    SetWindowPos(hwnd,HWND_TOP,area.left+12,area.top+12,size.right-size.left,size.bottom-size.top,SWP_SHOWWINDOW|SWP_NOACTIVATE|SWP_ASYNCWINDOWPOS);
    width=w;height=h;return true;
}
inline bool present(ID3D11Device* device,ID3D11DeviceContext* ctx,ID3D11Texture2D* eye,UINT w,UINT h){
    auto hwnd=window.load();
    if(!visible||!hwnd)return true;
    if(!configure(device,hwnd,w,h)){visible=false;return false;}
    ctx->CopyResource(buffer.Get(),eye);
    auto hr=chain->Present(0,DXGI_PRESENT_DO_NOT_WAIT);
    if(FAILED(hr)&&hr!=DXGI_ERROR_WAS_STILL_DRAWING){visible=false;return false;}
    return true;
}
}
