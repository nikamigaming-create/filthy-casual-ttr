// For the flat tests: pictures of what the game itself has drawn, and a keyboard and mouse that only the test can move.
//
// A test writes the path of a .bmp into FCTestPicture.txt in the game's folder. The picture lies there once that file
// is gone. What Windows shows of the window can be black.
// A script writes two numbers into FCTestKeys.txt: the scan code of the key it holds, or 0 to let go, and how far the
// mouse moves away from the player in every frame.
#include "flat_script.hpp"
#include <d3d9.h>
#define DIRECTINPUT_VERSION 0x0800
#include <dinput.h>
#include <fstream>
#include <wrl/client.h>
using Microsoft::WRL::ComPtr;

namespace {
std::string wish,keysFile;
BYTE keyboard[256]{};
LONG mouseUp=0;

// The renderer of FalloutNV 1.4.0.525 and the device in it.
IDirect3DDevice9* device(){
 const auto renderer=*reinterpret_cast<char**>(0x11C73B4);
 return renderer?*reinterpret_cast<IDirect3DDevice9**>(renderer+0x288):nullptr;
}

ComPtr<IDirect3DSurface9> drawn(D3DSURFACE_DESC& size){
 ComPtr<IDirect3DSurface9> back,plain,readable;
 const auto card=device();
 if(!card||FAILED(card->GetBackBuffer(0,0,D3DBACKBUFFER_TYPE_MONO,&back))||FAILED(back->GetDesc(&size)))return nullptr;
 if(FAILED(card->CreateRenderTarget(size.Width,size.Height,D3DFMT_X8R8G8B8,D3DMULTISAMPLE_NONE,0,FALSE,&plain,nullptr)))return nullptr;
 if(FAILED(card->CreateOffscreenPlainSurface(size.Width,size.Height,D3DFMT_X8R8G8B8,D3DPOOL_SYSTEMMEM,&readable,nullptr)))return nullptr;
 if(FAILED(card->StretchRect(back.Get(),nullptr,plain.Get(),nullptr,D3DTEXF_NONE)))return nullptr;
 return SUCCEEDED(card->GetRenderTargetData(plain.Get(),readable.Get()))?readable:nullptr;
}

void save(const std::string& path){
 D3DSURFACE_DESC size{};
 D3DLOCKED_RECT rows{};
 const auto picture=drawn(size);
 if(!picture||FAILED(picture->LockRect(&rows,nullptr,D3DLOCK_READONLY)))return;
 const DWORD row=size.Width*4;
 BITMAPINFOHEADER head{sizeof(head),LONG(size.Width),-LONG(size.Height),1,32,BI_RGB};
 BITMAPFILEHEADER file{0x4D42,DWORD(sizeof(file)+sizeof(head)+row*size.Height),0,0,DWORD(sizeof(file)+sizeof(head))};
 std::ofstream out(path,std::ios::binary);
 out.write(reinterpret_cast<char*>(&file),sizeof(file));
 out.write(reinterpret_cast<char*>(&head),sizeof(head));
 for(UINT y=0;y<size.Height;++y)out.write(static_cast<char*>(rows.pBits)+y*rows.Pitch,row);
 picture->UnlockRect();
}

// The game hears keys and mouse even in the background. These answers leave out whoever uses the PC meanwhile.
// IsKeyPressed and IsControlPressed do not see the keys that xNVSE itself presses, so the test has a keyboard here.
HRESULT __stdcall testInput(void*,DWORD size,void* state){
 static bool read=false;
 memset(state,0,size);
 if(size==sizeof(DIMOUSESTATE)||size==sizeof(DIMOUSESTATE2))static_cast<DIMOUSESTATE*>(state)->lY=-mouseUp;
 if(size!=sizeof(keyboard))return DI_OK;
 memcpy(state,keyboard,size);
 if(!read)flat::log("The game reads the test's keyboard.");
 read=true;
 return DI_OK;
}
HRESULT __stdcall nothingHappened(void*,DWORD,void*,DWORD* events,DWORD){
 if(events)*events=0;
 return DI_OK;
}
void replace(void** entry,void* ours){
 DWORD access=0;
 VirtualProtect(entry,sizeof(ours),PAGE_READWRITE,&access);
 *entry=ours;
 VirtualProtect(entry,sizeof(ours),access,&access);
}
// All keyboards and mice of a program share the functions of one table, for as long as one of them is there.
void takeInput(){
 static ComPtr<IDirectInput8A> input;
 static ComPtr<IDirectInputDevice8A> devices[2];
 if(FAILED(DirectInput8Create(GetModuleHandleA(nullptr),DIRECTINPUT_VERSION,IID_IDirectInput8A,reinterpret_cast<void**>(input.GetAddressOf()),nullptr)))return;
 const GUID kinds[]={GUID_SysKeyboard,GUID_SysMouse};
 for(int i=0;i<2;++i){
  auto& device=devices[i];
  if(FAILED(input->CreateDevice(kinds[i],&device,nullptr)))return;
  const auto functions=*reinterpret_cast<void***>(device.Get());
  constexpr int GetDeviceState=9,GetDeviceData=10;
  replace(functions+GetDeviceState,&testInput);
  replace(functions+GetDeviceData,&nothingHappened);
  flat::log("Input table %d at %p.",i,functions);
 }
}

// The window never comes to the front, so it takes the keys of nobody. But the game reads its input only while it is
// in front, and pauses when it no longer is. So it is told once that it is, and never the opposite.
LRESULT CALLBACK stayBehind(int what,WPARAM a,LPARAM b){
 return what==HCBT_ACTIVATE||what==HCBT_SETFOCUS?1:CallNextHookEx(nullptr,what,a,b);
}
BOOL CALLBACK tellActive(HWND window,LPARAM){
 if(!IsWindowVisible(window))return TRUE;
 SendMessageA(window,WM_ACTIVATEAPP,TRUE,0);
 SendMessageA(window,WM_ACTIVATE,WA_ACTIVE,0);
 return TRUE;
}

void readKeys(){
 if(GetFileAttributesA(keysFile.c_str())==INVALID_FILE_ATTRIBUTES)return;
 unsigned key=0;
 mouseUp=0;
 std::ifstream(keysFile)>>key>>mouseUp;
 memset(keyboard,0,sizeof(keyboard));
 if(key&&key<sizeof(keyboard))keyboard[key]=0x80;
 DeleteFileA(keysFile.c_str());
}

void __cdecl hear(Message* m){
 if(m->type==DeferredInit){
  takeInput();
  EnumThreadWindows(GetCurrentThreadId(),tellActive,0);
 }
 if(m->type!=MainLoop)return;
 readKeys();
 if(GetFileAttributesA(wish.c_str())==INVALID_FILE_ATTRIBUTES)return;
 std::string path;
 std::getline(std::ifstream(wish),path);
 if(path.empty())return;                      // still being written
 save(path);
 DeleteFileA(wish.c_str());
}
}

extern "C" __declspec(dllexport) bool NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){
 info->infoVersion=1;
 info->name="FCTestPicture";
 info->version=1;
 return flat::knownRuntime(nvse);
}
extern "C" __declspec(dllexport) bool NVSEPlugin_Load(NVSE* nvse){
 wish=std::string(nvse->runtimeDirectory())+"FCTestPicture.txt";
 keysFile=std::string(nvse->runtimeDirectory())+"FCTestKeys.txt";
 SetWindowsHookExA(WH_CBT,stayBehind,nullptr,GetCurrentThreadId());
 return flat::start(nvse,"FCTestPicture",hear);
}
