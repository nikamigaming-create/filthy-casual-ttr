// Windows process loopback only. Never falls back to a system mix or microphone.
#include <windows.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <audioclientactivationparams.h>
#include <wrl.h>
#include <cstdio>
#include <cstdlib>
using namespace Microsoft::WRL;
struct Handler final : RuntimeClass<RuntimeClassFlags<ClassicCom>,IActivateAudioInterfaceCompletionHandler,FtmBase> {
 HANDLE event=CreateEventW(nullptr,FALSE,FALSE,nullptr);
 ComPtr<IAudioClient> client;
 HRESULT status=E_FAIL;
 ~Handler(){CloseHandle(event);}
 STDMETHOD(ActivateCompleted)(IActivateAudioInterfaceAsyncOperation* op) override{
  ComPtr<IUnknown> u;
  HRESULT result=E_FAIL;
  status=op->GetActivateResult(&result,&u);
  if(SUCCEEDED(status))status=FAILED(result)?result:u.As(&client);
  SetEvent(event);return S_OK;
 }
};
#define CHECK(x) do{HRESULT hr_=(x);if(FAILED(hr_)){fprintf(stderr,"%s %08lX\n",#x,hr_);return 2;}}while(0)
int wmain(int argc,wchar_t** argv){
 if(argc!=4&&argc!=5)return 1;
 DWORD pid=_wtoi(argv[1]);int seconds=_wtoi(argv[3]);
 if(!pid||seconds<1||seconds>210)return 1;
 CHECK(CoInitializeEx(nullptr,COINIT_MULTITHREADED));
 auto h=Make<Handler>();
 AUDIOCLIENT_ACTIVATION_PARAMS params{};
 params.ActivationType=AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK;
 params.ProcessLoopbackParams.TargetProcessId=pid;
 params.ProcessLoopbackParams.ProcessLoopbackMode=PROCESS_LOOPBACK_MODE_INCLUDE_TARGET_PROCESS_TREE;
 PROPVARIANT pv{};pv.vt=VT_BLOB;pv.blob={sizeof(params),reinterpret_cast<BYTE*>(&params)};
 ComPtr<IActivateAudioInterfaceAsyncOperation> op;
 CHECK(ActivateAudioInterfaceAsync(VIRTUAL_AUDIO_DEVICE_PROCESS_LOOPBACK,__uuidof(IAudioClient),&pv,h.Get(),&op));
 if(WaitForSingleObject(h->event,5000)!=WAIT_OBJECT_0)return 3;
 CHECK(h->status);
 // Preserve quiet game mixes before 16-bit quantization. The packet
 // reader normalizes the captured take once, never the OS mix or volume.
 const bool precise=GetEnvironmentVariableW(L"FC_AUDIO_FLOAT",nullptr,0)>0;
 WAVEFORMATEX fmt{WAVE_FORMAT_PCM,2,48000,192000,4,16,0};
 if(precise)fmt=WAVEFORMATEX{WAVE_FORMAT_IEEE_FLOAT,2,48000,384000,8,32,0};
 auto client=h->client;
 CHECK(client->Initialize(AUDCLNT_SHAREMODE_SHARED,AUDCLNT_STREAMFLAGS_LOOPBACK|AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM|AUDCLNT_STREAMFLAGS_EVENTCALLBACK,0,0,&fmt,nullptr));
 HANDLE tick=CreateEventW(nullptr,FALSE,FALSE,nullptr);
 CHECK(client->SetEventHandle(tick));
 ComPtr<IAudioCaptureClient> capture;
 CHECK(client->GetService(IID_PPV_ARGS(&capture)));
 FILE* out=nullptr;if(_wfopen_s(&out,argv[2],L"wb"))return 4;
 CHECK(client->Start());
 puts("ready");fflush(stdout);
 auto until=GetTickCount64()+seconds*1000;
 while(GetTickCount64()<until){
  if(argc==5&&GetFileAttributesW(argv[4])!=INVALID_FILE_ATTRIBUTES)break;
  if(WaitForSingleObject(tick,100)!=WAIT_OBJECT_0)continue;
  UINT32 count;
  for(;;){
   CHECK(capture->GetNextPacketSize(&count));if(!count)break;
   BYTE* data;DWORD flags;UINT64 stamp,pos;
   CHECK(capture->GetBuffer(&data,&count,&flags,&pos,&stamp));
   if(precise)flags|=0x80000000u;
   fwrite(&stamp,8,1,out);fwrite(&count,4,1,out);fwrite(&flags,4,1,out);
   if(!(flags&AUDCLNT_BUFFERFLAGS_SILENT))fwrite(data,fmt.nBlockAlign,count,out);
   CHECK(capture->ReleaseBuffer(count));
  }
 }
 client->Stop();fclose(out);CloseHandle(tick);return 0;
}
