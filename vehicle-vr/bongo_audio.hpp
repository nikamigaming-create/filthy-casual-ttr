#pragma once
#include "shoulder_drum.hpp"
#include <atomic>
#pragma push_macro("small")
#include <xaudio2.h>
#pragma pop_macro("small")

namespace shoulder_drum {
// Game thread only. No files, audio worker callbacks or per-impact
// allocations. Four voices per hand let rapid hits ring over one another.
struct Drums {
 IXAudio2* engine=nullptr;
 IXAudio2MasteringVoice* mixer=nullptr;
 IXAudio2SourceVoice* voices[2][4]{};
 Note notes[2]{};
 unsigned next[2]{};
 bool ready=false,active=false;
 int volume=65,haptics=100;
 Stroke stroke[2]{};
 std::atomic<unsigned> pulses[2]{};

 void reset(){
  for(int h=0;h<2;h++){stroke[h]={};pulses[h]=0;}
 }
 void stop(){
  active=false;
  reset();
  for(auto& bank:voices)for(auto& v:bank)if(v){v->DestroyVoice();v=nullptr;}
  if(mixer){mixer->DestroyVoice();mixer=nullptr;}
  if(engine){engine->Release();engine=nullptr;}
 }
 bool openAudio(){
  if(!ready){synth(notes[0],0);synth(notes[1],1);ready=true;}
  static auto lib=LoadLibraryExW(L"xaudio2_9.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
  using Create=HRESULT(WINAPI*)(IXAudio2**,UINT32,XAUDIO2_PROCESSOR);
  auto create=lib?reinterpret_cast<Create>(GetProcAddress(lib,"XAudio2Create")):nullptr;
  if(!create||FAILED(create(&engine,0,XAUDIO2_DEFAULT_PROCESSOR))||
     FAILED(engine->CreateMasteringVoice(&mixer))){stop();return false;}
  WAVEFORMATEX fmt{WAVE_FORMAT_PCM,1,sampleRate,sampleRate*2,2,16,0};
  for(auto& bank:voices)for(auto& v:bank){
   if(FAILED(engine->CreateSourceVoice(&v,&fmt))||FAILED(v->Start())){stop();return false;}
  }
  return true;
 }
 bool start(){
  stop();
  bool sound=!volume||openAudio();
  active=engine||haptics>0;
  return sound;
 }
 bool play(int h,float force){
  unsigned slot=next[h]++%4;
  auto v=voices[h][slot];
  XAUDIO2_VOICE_STATE state{};
  v->GetState(&state,XAUDIO2_VOICE_NOSAMPLESPLAYED);
  if(state.BuffersQueued)return false;
  XAUDIO2_BUFFER buf{};
  buf.AudioBytes=sizeof(notes[h]);
  buf.pAudioData=reinterpret_cast<const BYTE*>(notes[h].data());
  buf.Flags=XAUDIO2_END_OF_STREAM;
  constexpr float tuning[]={.999f,1.012f,.991f,1.004f};
  if(FAILED(v->SetFrequencyRatio(tuning[slot]*(.985f+.028f*force)))||
     FAILED(v->SetVolume(.0023f*volume*(.28f+.72f*force)))||
     FAILED(v->SubmitSourceBuffer(&buf)))return false;
  return true;
 }
 bool hit(int h,float force){
  if(!active||h<0||h>1||!(force>0&&force<=1))return false;
  // A muted drum or missing output device still gives tactile contact.
  if(haptics>0){
   auto strength=std::max(1u,unsigned((38.f+96.f*force)*haptics*.01f+.5f));
   pulses[h]=(GetTickCount()<<8)|strength;
  }
  return engine&&play(h,force);
 }
 // The XR layer consumes each hand's pulse once. Discard old events on
 // focus loss instead of replaying them when the next session starts.
 unsigned takePulse(int hand){
  if(hand<0||hand>1)return 0;
  auto event=pulses[hand].exchange(0);
  if(!event||((GetTickCount()-(event>>8))&0xffffffu)>100)return 0;
  return event&255u;
 }
};
inline Drums drums;
}
