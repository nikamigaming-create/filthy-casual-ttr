#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cassert>
#include <cstdio>
#include <limits>
#include "../vehicle-vr/bongo_audio.hpp"

using namespace shoulder_drum;

// A 22 cm downstroke, with the open glove passing through the contact cap.
float strike(int hz,float duration,float x=2.f,bool held=false){
 Stroke s;
 int hits=0;
 float peak=0;
 for(int frame=0;frame<3*hz;frame++){
  double t=double(frame)/hz;
  float progress=std::min(1.f,float(t)/duration);
  float hit=s.update(t,{x,1,22.f-15.4f*progress},{0,held?1.f:1.f-.22f*progress,0});
  if(hit>0){hits++;peak=hit;}
 }
 assert(hits<=1);
 return peak;
}

double magnitude(const Note& note,double hz){
 double x=0,y=0;
 for(int i=720;i<5300;i++){
  double phase=i*6.283185307179586*hz/sampleRate;
  x+=note[i]*std::cos(phase);
  y+=note[i]*std::sin(phase);
 }
 return std::hypot(x,y);
}

int main(){
 for(int hz:{30,45,60,72,80,90,120,144}){
  float loud=strike(hz,.095f),soft=strike(hz,.39f);
  assert(soft>0&&loud>soft&&loud<=1);
  assert(strike(hz,.20f,-3)>0);
  assert(!strike(hz,1.1f));              // Slow placement.
  assert(!strike(hz,.095f,12.f));        // Beside the head.
  assert(!strike(hz,.095f,2.f,true));    // Gait or bobbing only.
 }
 assert(enters({0,0,17},{0,0,-14}));     // Swept through between samples.
 assert(!enters({0,0,6},{0,0,22}));
 assert(!enters({14,0,4},{0,0,3}));
 assert(!enters({1,2,1},{1,2,0}));
 assert(!capHeight({9,0,1})&&capHeight({0,0,5})==touch);
 Stroke s;
 auto tap=[&](double t,float z,float y){return s.update(t,{0,0,z},{0,y,0});};
 assert(!tap(0,8,.70f));                 // Acquired inside the head.
 assert(!tap(.04,18,.86f));
 assert(tap(.08,9,.73f)>0);
 assert(!tap(.10,15,.77f));              // Small bounce, no rearm.
 assert(!tap(.12,8,.72f));
 assert(!tap(.19,17,.84f));
 assert(tap(.24,8,.71f)>0);              // A second deliberate hit.
 assert(!tap(.30,19,.88f));
 assert(!tap(.51,8,.71f));               // Tracking gap.
 assert(!tap(.57,18,.86f));
 assert(!tap(.58,8,.20f));               // Impossible tracking jump.
 assert(!tap(.62,18,.87f));
 assert(!tap(.62,8,.72f));               // Duplicate timestamp.
 assert(!tap(.70,18,.87f));
 assert(!tap(.75,8,std::numeric_limits<float>::quiet_NaN()));
 assert(!s.valid&&!s.contact);
 assert(!tap(.80,8,.71f));

 assert(freeHand(true,10,false,false,0,0));
 assert(!freeHand(false,10,false,false,0,0));
 assert(!freeHand(true,120,false,false,0,0));
 assert(!freeHand(true,10,true,false,0,0));
 assert(!freeHand(true,10,false,true,0,0));
 assert(!freeHand(true,10,false,false,.35f,0));
 assert(!freeHand(true,10,false,false,0,.15f));
 for(int h:{0,1}){
  Note note{};
  synth(note,h);
  assert(note.front()==0&&note.back()==0);
  auto peak=*std::max_element(note.begin(),note.end());
  assert(peak>20000&&peak<=30500);
  assert(magnitude(note,h?318:211)>4*magnitude(note,h?211:318));
 }

 // Do not open a sound device in the unit suite. A zero-volume session
 // still tests both independently consumable paths used by the XR layer.
 auto& d=drums;
 d.volume=0;
 assert(d.start()&&d.active&&!d.engine);
 d.hit(1,.25f);
 assert(!d.takePulse(0)&&d.takePulse(1)==62&&!d.takePulse(1));
 d.hit(0,1.f);d.hit(1,.5f);
 assert(d.takePulse(1)==86&&d.takePulse(0)==134);
 d.haptics=50;d.hit(1,1);
 assert(d.takePulse(1)==67);
 d.pulses[0]=((GetTickCount()-150)<<8)|55u;
 assert(!d.takePulse(0)&&!d.takePulse(2)&&!d.takePulse(-1));
 d.hit(0,1);d.stop();d.hit(0,1);
 assert(!d.takePulse(0)&&!d.active);
 d.haptics=0;
 assert(d.start()&&!d.active);
 d.hit(0,.5f);assert(!d.takePulse(0));
 std::puts("PASS shoulder bongos: tracked strikes, misses, stale inputs, tones, pulse routing and mute");
}
