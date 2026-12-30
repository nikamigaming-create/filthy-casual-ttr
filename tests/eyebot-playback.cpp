#define NOMINMAX
#include <windows.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdio>
#include <fstream>
#include "../eyebot/native_scene.hpp"
#include "../eyebot/native_snapshot.hpp"
#include "../eyebot/movie_player.hpp"
int main(){
 using namespace eyebot;
 const auto path=std::filesystem::absolute("build/eyebot/round-trip.mp4");
 if(std::filesystem::exists(path))return 1;
 struct Cleanup{std::filesystem::path file;~Cleanup(){DeleteFileW(file.c_str());}} cleanup{path};
 MovieWriter writer;
 if(!writer.begin(path))return 2;
 auto end=GetTickCount64()+15000;
 for(unsigned i=0;i<36;i++){
  while(!writer.writable()){if(GetTickCount64()>end)return 3;Sleep(5);}
  auto p=std::make_unique<MovieWriter::Pixels>();
  for(unsigned j=0;j<p->size();j+=4){
   (*p)[j+(j<p->size()/2?2:0)]=i<18?225:95;
   (*p)[j+3]=255;
  }
  if(!writer.write(i,std::move(p)))return 4;
 }
 writer.seal();
 HRESULT status{};
 while(!writer.finished(status)){if(GetTickCount64()>end)return 5;Sleep(5);}
 if(FAILED(status))return 6;
 auto player=std::make_unique<MoviePlayer>();
 auto pixels=std::make_unique<native_snapshot::Pixels>();
 player->play(path);
 int bright=0,dim=0;
 while(GetTickCount64()<end){
  auto i=player->receive(*pixels);
  if(i){
   auto top=(*pixels)[2],bottom=(*pixels)[pixels->size()-4];
   if(top<60||bottom<60){printf("Frame %u top red %u bottom blue %u\n",i,top,bottom);return 7;}
   if(i<18&&top>170)++bright;
   if(i>20&&top<150)++dim;
   if(i>=36)break;
  }
  Sleep(5);
 }
 player->stop();
 printf("MP4 round trip: %d bright and %d dim samples\n",bright,dim);
 return bright>=8&&dim>=8?0:8;
}
