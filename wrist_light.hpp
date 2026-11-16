#pragma once
#include "scene_adapter.hpp"
#include "build_adapter.hpp"
#include "vehicle-vr/road_contacts.hpp"
#include "lamp_clearance.hpp"
#include "lamp_light_adapter.hpp"
#include "lamp_falloff.hpp"
#include "projected_render_adapter.hpp"
// Wrist-directed projected light with native lighting fallback.
// Original lamp/cord attachment and native toggle; no persistent world reference.
namespace wrist_light {
struct Config {bool enabled=true,projected=true,haze=true,gloveMount=true;float brightness=1.3f,angle=32,range=2450;float forward=-3.f,above=4.2f;float rgb[3]{1.f,.93f,.78f};};
inline Config config;
inline bool baselineComparison=false; // Private simulator A/B only; never persisted.
inline void* player=nullptr;
inline bool gameplay=false,installed=false;
inline unsigned calls=0,draws=0,depthFormat=0,fail=0;
inline unsigned fillHits=0,lightingSamples=0;inline double lightingMicros=0,lightingMaxMicros=0;
inline scene::Vec lastOrigin{},lastDirection{},lastHit{};
inline bool hit=false;
inline void* changed=nullptr;
inline scene::WorldPin beamPin;inline void* cones[9]{};
inline void* lamp=nullptr;inline void* gloveBand=nullptr;inline void* mount=nullptr;inline ULONGLONG deployAt=0;
inline void* cable[64]{};inline void* plug=nullptr;inline scene::Vec cordStart{},cordEnd{};
inline scene::Vec cableAcross{};inline bool cableFrameValid=false;
inline void* pipAnchor=nullptr;inline ULONGLONG pipRetry=0;inline bool fixedSocket=false;
inline void clearSocket(){scene::release(pipAnchor);pipAnchor=nullptr;pipRetry=0;fixedSocket=false;cableFrameValid=false;lamp_clearance::valid=false;}
inline void* pipSocket(void* rig){
 if(pipAnchor)return pipAnchor;
 auto now=GetTickCount64();if(now<pipRetry)return nullptr;pipRetry=now+1000;
 // TTR can rename/reparent the imported root; the original body mesh remains
 // identifiable. Use its direct parent, the NIF's actual device frame.
 auto search=rig;while(search&&scene::parent(search))search=scene::parent(search);
 auto body=scene::find(search,"PipBoyArm:0");
 auto p=body?scene::parent(body):scene::find(search,"PipBoyArm");
 if(p){pipAnchor=p;scene::retain(pipAnchor);lamp_clearance::build(p);}return p;
}
inline bool bindBeam(void* root){if(!root||!beamPin.attach(root))return false;lamp=scene::find(root,"FCLampGear");mount=scene::find(root,"FCLampMount");gloveBand=scene::find(root,"FCGloveBand");plug=scene::find(root,"FCLampPlug");for(int i=0;i<64;i++){char n[32];sprintf_s(n,"FCLampCable%02d",i);cable[i]=scene::find(root,n);}for(int i=0;i<9;i++){char name[32];sprintf_s(name,"FCBeam%d",(i+1)*10);cones[i]=scene::find(root,name);}return true;}
inline void cableSegment(void* node,scene::Vec a,scene::Vec b){
 if(!node)return;auto delta=b-a;float len=scene::distance(delta,{});if(len<.001f)return;
 auto z=delta*(1/len),x=scene::cross(z,{0,0,1});float xl=scene::distance(x,{});
 if(xl<.001f)x={1,0,0};else x=x*(1/xl);auto y=scene::cross(z,x);
 // Stretch along the wire only; its physical diameter remains constant.
 scene::Transform t{{{x.x,y.x,delta.x},{x.y,y.y,delta.y},{x.z,y.z,delta.z}},a,1};scene::setWorld(node,t);
}
inline void hideBeam(){projected_lighting::publish(false,nullptr,nullptr,0,0,nullptr,0);lamp_lights::disable();if(beamPin.node)scene::field<unsigned>(beamPin.node,0x30)|=1;deployAt=0;}
inline scene::Transform originalLocal{};
inline float originalFade=0,originalRadius=0;
inline scene::Vec originalColour{};
inline void* nativeLight(){
 if(!player)return nullptr;
 auto item=reinterpret_cast<unsigned char*(__thiscall*)(void*)>(0x93CCD0)(nullptr);if(!item)return nullptr;
 auto target=static_cast<unsigned char*>(player)+0x94;auto vt=scene::field<void**>(target,0);
 struct Entry{unsigned char* effect;Entry* next;};
 auto first=reinterpret_cast<Entry*(__thiscall*)(void*)>(vt[2])(target);
 for(unsigned n=0;first&&n<128;first=first->next,++n){auto e=first->effect;
  if(e&&scene::field<unsigned>(e,0)==0x107A2CC&&scene::field<void*>(e,8)==item+0x18)return scene::field<void*>(e,0x48);
 }return nullptr;
}
inline void restore(){
 auto light=nativeLight();if(light&&light==changed){
  scene::local(light)=originalLocal;scene::field<float>(light,0xC4)=originalFade;
  scene::field<float>(light,0xE0)=originalRadius;scene::field<scene::Vec>(light,0xD4)=originalColour;
  scene::update(light);
 }changed=nullptr;hit=false;hideBeam();
}
inline void publish(bool completed){
 ++calls;if(!completed||!installed)return;++world_render::generation;projected_render_adapter::install(gameplay&&config.enabled&&config.projected);
 auto light=nativeLight();if(!light){changed=nullptr;hit=false;hideBeam();return;}
 if(!config.enabled||!gameplay){restore();return;}
 auto root=scene::root(player);auto hand=scene::find(root,"Bip01 L Hand");
 auto index=scene::find(hand,"Bip01 L Finger1"),pinky=scene::find(hand,"Bip01 L Finger4");
 auto forearm=scene::find(root,"Bip01 L Forearm");
 if(!hand||!index||!pinky||!forearm){restore();return;}auto h=scene::world(hand),arm=scene::world(forearm);
 // Proximal knuckle positions follow the wrist, not forearm IK or fingertip curl.
 auto a=scene::world(index).p-h.p,b=scene::world(pinky).p-h.p;
 auto direction=(a+b)*.5f,dorsal=scene::cross(a,b);
 float length=scene::distance(direction,{}),dl=scene::distance(dorsal,{});
 if(length<.01f||dl<.01f){restore();return;}
 direction=direction*(1/length);dorsal=dorsal*(1/dl);
 if(!deployAt)deployAt=GetTickCount64();
 float extension=std::clamp(float(GetTickCount64()-deployAt)/180.f,0.f,1.f);extension=extension*extension*(3-2*extension);
 // Power socket stays on the Pip-Boy. The flexible lead follows the lamp.
 auto armForward=scene::rotate(arm,{1,0,0}),armUp=scene::rotate(arm,{0,-1,0});
 auto mountPoint=h.p+armForward*config.forward+armUp*config.above;
 auto pip=pipSocket(root);fixedSocket=pip!=nullptr;
 // Lamp keeps its wrist-guided position; the device anchor controls only the plug.
 auto pivot=mountPoint+armUp*(.35f+.65f*extension);
 lastDirection=direction;lastOrigin=pivot+direction*1.f;
 // Check the entire barrel, not just its emitter. At extreme wrist angles,
 // slide the wired lamp clear of the glove/cuff without changing its aim.
 auto knuckles=h.p+direction*7.f;
 if(config.gloveMount){
  // Left palm is authored +Y; index-to-pinky cross points to the dorsal -Y.
  // Knuckle mount: use the completed hand frame, never a world-space push.
  // Keep beam aim wrist-guided; the housing stays in that hand frame.
  lastOrigin=h.p+direction*4.f+dorsal*4.1f;
 }
 for(int pass=0;!config.gloveMount&&pass<10;pass++){
  float moved=0;
  for(float along:{0.f,1.2f,2.45f}){
   auto sample=lastOrigin-direction*along;
   auto push=lamp_clearance::casePush(pip,sample,1.05f);lastOrigin=lastOrigin+push;moved+=scene::distance(push,{});
   sample=lastOrigin-direction*along;
   push=lamp_clearance::handPush(sample,h.p,knuckles,dorsal,1.05f);lastOrigin=lastOrigin+push;moved+=scene::distance(push,{});
  }if(moved<.01f)break;
 }
 const bool projected=projected_lighting::enabled&&projected_lighting::ready;projected_lighting::publish(projected_lighting::enabled,&lastOrigin.x,&direction.x,config.range,config.angle,config.rgb,config.brightness);
 LARGE_INTEGER costStart,costEnd,costFrequency;QueryPerformanceCounter(&costStart);
 const float reach=baselineComparison?1400.f:config.range;
 auto end=lastOrigin+direction*reach;scene::Vec normal{};Form* owner=nullptr;
 hit=road_contacts::ray(lastOrigin+direction*8,end,normal,owner,static_cast<Form*>(player),static_cast<Form*>(player));
 if(changed!=light){changed=light;originalLocal=scene::local(light);originalFade=scene::field<float>(light,0xC4);originalRadius=scene::field<float>(light,0xE0);originalColour=scene::field<scene::Vec>(light,0xD4);}
 lastHit=end;
 auto target=scene::world(light);float distance=scene::distance(lastOrigin,end);
 float radius=std::clamp(distance*std::tan(config.angle*.5f*.0174532925f),baselineComparison?20.f:30.f,baselineComparison?350.f:850.f);
 // Offset toward the viewer-facing side of the hit so the surface is lit.
 target.p=end+normal*std::min(radius*.35f,40.f);
 scene::field<float>(light,0xC4)=hit&&!projected?config.brightness*(baselineComparison?1.f:lamp_falloff::fade(distance,reach)):0;
 scene::field<float>(light,0xE0)=radius;
 scene::field<scene::Vec>(light,0xD4)={config.rgb[0],config.rgb[1],config.rgb[2]};
 scene::field<bool>(light,0x9E)=false;
 scene::setWorld(light,target);
 // Refresh the renderer's cached light centre/radius after wrist relocation.
 if(auto shadow=*reinterpret_cast<void**>(0x11F91C8)){
  struct Entry{Entry* next;Entry* prev;void* data;};
  auto entry=scene::field<Entry*>(shadow,0xB4);
  for(unsigned i=0;entry&&i<1024;entry=entry->next,++i)if(entry->data&&scene::field<void*>(entry->data,0xF8)==light){reinterpret_cast<void(__thiscall*)(void*,void*)>(0xB5D300)(shadow,entry->data);break;}
 }
 // Three stable perimeter samples fill side walls/ground even when the centre
 // misses. Fixed pool, four rays total per publication; no per-pixel history.
 lamp_lights::activeCount=0;fillHits=0;
 auto fillAcross=scene::cross(direction,dorsal);float acrossLen=scene::distance(fillAcross,{});
 if(!projected&&!baselineComparison&&acrossLen>.001f&&lamp_lights::verify()){
  fillAcross=fillAcross*(1/acrossLen);auto up=scene::cross(fillAcross,direction);
  float spread=std::tan(config.angle*.5f*.0174532925f)*.90f;
  for(int i=0;i<3;i++){
   float theta=(i*120.f+90.f)*.0174532925f;
   auto ray=direction+(fillAcross*std::cos(theta)+up*std::sin(theta))*spread;
   ray=ray*(1/scene::distance(ray,{}));auto point=lastOrigin+ray*config.range;scene::Vec n{};Form* object=nullptr;
   bool found=road_contacts::ray(lastOrigin+ray*8,point,n,object,static_cast<Form*>(player),static_cast<Form*>(player));
   float d=scene::distance(lastOrigin,point),rad=std::clamp(d*std::tan(config.angle*.5f*.0174532925f)*1.05f,40.f,750.f);
   float power=found?config.brightness*.65f*lamp_falloff::fade(d,config.range):0;
   if(found)++fillHits;
   lamp_lights::apply(i,point+n*std::min(rad*.28f,40.f),rad,power,config.rgb);
  }
 }
 if(projected||baselineComparison)lamp_lights::disable();
 QueryPerformanceCounter(&costEnd);QueryPerformanceFrequency(&costFrequency);
 double us=double(costEnd.QuadPart-costStart.QuadPart)*1e6/double(costFrequency.QuadPart);
 lightingMicros+=us;lightingMaxMicros=std::max(lightingMaxMicros,us);++lightingSamples;
 // Haze is subtle and ends within 12m; surface illumination keeps full range.
 if(beamPin.node){
  scene::field<unsigned>(beamPin.node,0x30)&=~1u;
  auto y=direction;auto x=scene::cross(y,dorsal);float xl=scene::distance(x,{});x=x*(1/xl);auto z=scene::cross(x,y);
  scene::Transform frame{{{x.x,y.x,z.x},{x.y,y.y,z.y},{x.z,y.z,z.z}},lastOrigin,std::max(.01f,std::min(distance,std::min(reach,840.f)))};
  scene::setWorld(beamPin.node,frame);int which=std::clamp(int(std::round(config.angle/10))-1,0,8);
  if(lamp){auto hardware=frame;hardware.scale=1;scene::setWorld(lamp,hardware);
   if(gloveBand)scene::field<unsigned>(gloveBand,0x30)|=1u; // Hide legacy rings on older installed meshes.
  }
  auto side=scene::cross(armForward,armUp);auto port=mountPoint-armForward*3+side*1.1f;
  auto portForward=armForward,portUp=armUp;
  if(pip){auto p=scene::world(pip);port=p.p+scene::rotate(p,{14.5f,0,4.18f})*p.scale;portForward=scene::rotate(p,{1,0,0});portUp=scene::rotate(p,{0,0,1});side=scene::cross(portForward,portUp);}
  if(mount){scene::Transform socket{{{side.x,portForward.x,portUp.x},{side.y,portForward.y,portUp.y},{side.z,portForward.z,portUp.z}},port,1};scene::setWorld(mount,socket);}
  auto rear=lastOrigin-direction*2.45f;
  cableSegment(plug,rear,rear-direction*.55f);
  cordStart=port+portUp*.65f;cordEnd=rear-direction*.55f;
  auto delta=cordEnd-cordStart;float span=scene::distance(delta,{});
  if(span>.01f){
   auto dot=[](scene::Vec a,scene::Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;};
   auto axis=delta*(1/span),reference=cableFrameValid?cableAcross:side;
   auto across=reference-axis*dot(reference,axis);float al=scene::distance(across,{});
   if(al<.01f){reference=std::abs(dot(axis,portUp))<.9f?portUp:portForward;across=reference-axis*dot(reference,axis);al=scene::distance(across,{});}
   if(al>.01f){across=across*(1/al);cableAcross=across;cableFrameValid=true;
    // Transport the coil frame instead of flipping between world-up axes at
    // extreme twists. Keep slack when compressed, and lift the middle clear
    // of the case when the lamp is aimed back across it.
    float extreme=std::clamp((.45f-dot(direction,portForward))/.8f,0.f,1.f);
    extreme=extreme*extreme*(3-2*extreme);
    auto bow=armUp*.8f+portUp*(extreme*2.0f+std::max(0.f,1.8f-span))+portForward*(extreme*1.5f);
    auto last=cordStart;
    for(int i=0;i<64;i++){float t=float(i+1)/64,envelope=std::sin(t*3.14159265f),phase=t*5*6.2831853f;
     auto tangent=delta+bow*(3.14159265f*std::cos(t*3.14159265f));float tl=scene::distance(tangent,{});tangent=tangent*(1/std::max(tl,.001f));
     auto coilNormal=across-tangent*dot(across,tangent);float nl=scene::distance(coilNormal,{});coilNormal=nl>.001f?coilNormal*(1/nl):across;auto around=scene::cross(tangent,coilNormal);
     auto next=cordStart+delta*t+bow*envelope+(coilNormal*std::cos(phase)+around*std::sin(phase))*(.36f*envelope);
     if(i<63){for(int contact=0;contact<3;contact++){next=next+lamp_clearance::casePush(pip,next,.16f);next=next+lamp_clearance::handPush(next,h.p,knuckles,dorsal,.16f);}}
     cableSegment(cable[i],last,next);last=next;
    }
   }
  }
  for(int i=0;i<9;i++)if(cones[i]){auto& flags=scene::field<unsigned>(cones[i],0x30);if(i==which&&config.haze)flags&=~1u;else flags|=1;}
 }
 ++draws;
}
inline bool install(){installed=build_adapter::heldModule()!=nullptr;return installed;}
}
