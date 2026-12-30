#pragma once
#pragma push_macro("small")
#include <xaudio2.h>
#pragma pop_macro("small")
#include <cmath>
#include <array>

namespace jean {
// In-process, two-blade, four-cylinder engine. One source second at 1800 RPM.
// Integer cycles and circular filtering avoid a click at the loop seam.
struct Motor {
 IXAudio2* engine{};
 IXAudio2MasteringVoice* mixer{};
 IXAudio2SourceVoice* source{};
 bool attempted{};
 std::array<short,44100> wave{};
 void stop(){
  if(source){source->DestroyVoice();source=nullptr;}
  if(mixer){mixer->DestroyVoice();mixer=nullptr;}
  if(engine){engine->Release();engine=nullptr;}
  attempted=false;
 }
 bool start(){
  if(attempted)return source!=nullptr;
  attempted=true;
  static auto lib=LoadLibraryExW(L"xaudio2_9.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
  using Create=HRESULT(WINAPI*)(IXAudio2**,UINT32,XAUDIO2_PROCESSOR);
  auto create=lib?reinterpret_cast<Create>(GetProcAddress(lib,"XAudio2Create")):nullptr;
  if(!create||FAILED(create(&engine,0,XAUDIO2_DEFAULT_PROCESSOR))||FAILED(engine->CreateMasteringVoice(&mixer)))return false;
  WAVEFORMATEX fmt{WAVE_FORMAT_PCM,1,44100,88200,2,16,0};
  if(FAILED(engine->CreateSourceVoice(&source,&fmt)))return false;
  unsigned rng=56467;float air=0,low=0;
  for(int i=0;i<44100;i++){
   float t=i*6.283185307f/44100.f,p=30*t+.055f*std::sin(3*t)+.025f*std::sin(7*t);
   rng=1664525*rng+1013904223;
   air+=.17f*((rng>>8)/8388608.f-1.f-air);low+=.014f*(air-low);
   float body=.35f*std::sin(2*p)+.27f*std::sin(4*p+.38f)+.15f*std::sin(6*p+.8f)+.09f*std::sin(8*p+1.f);
   float exhaust=.14f*std::sin(p)+.068f*std::sin(3*p)+.035f*std::sin(13*p)+.03f*std::sin(17*p);
   float wash=(air-low)*(.4f+.1f*std::cos(2*p))*std::min(1.f,std::min(i,44099-i)/240.f);
   wave[i]=short(22000*std::tanh(body+exhaust+wash));
  }
  XAUDIO2_BUFFER buf{};buf.AudioBytes=sizeof(wave);buf.pAudioData=reinterpret_cast<const BYTE*>(wave.data());
  buf.LoopCount=XAUDIO2_LOOP_INFINITE;
  if(FAILED(source->SubmitSourceBuffer(&buf))||FAILED(source->Start())){source->DestroyVoice();source=nullptr;return false;}
  return true;
 }
 void drive(float rpm){
  if(!source)return;
  source->SetFrequencyRatio(rpm/1800.f);
  source->SetVolume(.11f+.30f*rpm/2400.f);
 }
};
inline Motor motor;
}
