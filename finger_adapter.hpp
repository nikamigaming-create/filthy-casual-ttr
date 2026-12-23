#pragma once
#include "build_adapter.hpp"
#include "finger_approach.hpp"
// Native pose extension for the hash verified by build_adapter::heldModule.
// Same-frame bone edits occur inside TTR's own pose pass, before its downstream
// contact/wrapping and skin publication. No controller, hand-root or item transform
// is changed; authored joint bases and bend axes stay owned by the installed mod.
namespace finger_adapter {
using Query=bool(*)(int,float&,float&,float&,float&);
using Pose=void(__cdecl*)(void*,int,float);
using Apply=void(__cdecl*)(void*,const void*,int,const float*);
struct Layout {
 unsigned pose,apply,weaponPolicy,grabPolicy,stimHand,grabActive,leftTable,rightTable;
 unsigned siteContext,distanceInit,distanceEnd,nextPose;
 unsigned names[2][6];
};
inline constexpr Layout layout117{0x1FB9B0,0x217130,0x2135D0,0x1BBB40,0x1041574,0x1538805,
 0xAAA4A0,0xAA9FF0,0x218313,0x2181A7,0x2182E7,0x2059B0,
 {{0xAAACD4,0xAAACE8,0xAAACFC,0x8F9630,0xAAAD10,0xAAAD24},{0xAAABBC,0xAAABD0,0xAAABE4,0x8F961C,0xAAABF8,0xAAAC0C}}};
inline constexpr Layout layout120{0x22DC00,0x24AAC0,0x246F60,0x1EA1A0,0x1333784,0x182CA0D,
 0xC55808,0xC55358,0x24BCB3,0x24BB47,0x24BC87,0x237C50,
 {{0xC56014,0xC56028,0xC5603C,0xAA2850,0xC56050,0xC56064},{0xC55EFC,0xC55F10,0xC55F24,0xAA283C,0xC55F38,0xC55F4C}}};
inline constexpr Layout layout130{0x157c10,0x1702e0,0x16b1c0,0x122e30,0xfe84c8,0x16679ee,
 0x823df8,0x823948,0x1718c4,0x171134,0x17188e,0x160a30,
 {{0x824414,0x824424,0x824434,0x6ba974,0x824444,0x824458},{0x824314,0x824324,0x824334,0x6ba964,0x824344,0x824358}}};
inline constexpr Layout layout130h4{0x158660,0x171dd0,0x16ccc0,0x122e30,0xfee4d0,0x166d4ae,
 0x829df8,0x829948,0x1733c4,0x172c34,0x17338e,0x161480,
 {{0x82a414,0x82a424,0x82a434,0x6c0974,0x82a444,0x82a458},{0x82a314,0x82a324,0x82a334,0x6c0964,0x82a344,0x82a358}}};
inline constexpr Layout layout131{0x159bd0,0x173350,0x16e240,0x1243a0,0x12b84d8,0x1937b2e,
 0x854098,0x853be8,0x174934,0x1741a4,0x1748fe,0x162a00,
 {{0x8546b4,0x8546c4,0x8546d4,0x6eaa54,0x8546e4,0x8546f8},{0x8545b4,0x8545c4,0x8545d4,0x6eaa44,0x8545e4,0x8545f8}}};
inline const Layout* layout=&layout117;
inline unsigned char* module=nullptr;
inline Query query=nullptr;
using Skeletal=bool(*)(int,float*);inline Skeletal skeletal=nullptr;
inline bool installed=false;
 inline std::atomic<int> bookContact{-1};
 inline std::atomic<int> physicalBookHand{-1};
inline std::atomic<unsigned long> applied[2]{};
inline std::atomic<float> freePoseWeight[2]{{1.f},{1.f}};
inline std::atomic<float> nativeApproachWeight[2]{{1.f},{1.f}};
inline scene::Vec thumbLiftAxis[2][2];
inline float thumbLiftAngle[2][2]{};
inline scene::Vec thumbTuckAxis[2];
inline float thumbTuckAngle[2]{};
inline scene::Vec rotateAxis(scene::Vec v,scene::Vec axis,float angle){
 float c=std::cos(angle),s=std::sin(angle),d=axis.x*v.x+axis.y*v.y+axis.z*v.z;
 return v*c+scene::cross(axis,v)*s+axis*(d*(1-c));
}
inline void rotateJoint(scene::Transform& t,scene::Vec axis,float angle){
 for(int col=0;col<3;col++){auto v=rotateAxis({t.r[0][col],t.r[1][col],t.r[2][col]},axis,angle);t.r[0][col]=v.x;t.r[1][col]=v.y;t.r[2][col]=v.z;}
}
inline void blendRotation(scene::Transform& target,const scene::Transform& native,float weight){
 if(weight>=.9999f)return;
 if(weight<=.0001f){target=native;return;}
 auto unit=[](scene::Vec v){float n=scene::distance(v,{});return n>.00001f?v*(1.f/n):scene::Vec{};};
 scene::Vec cols[2];
 for(int c=0;c<2;c++)cols[c]={native.r[0][c]*(1-weight)+target.r[0][c]*weight,native.r[1][c]*(1-weight)+target.r[1][c]*weight,native.r[2][c]*(1-weight)+target.r[2][c]*weight};
 auto x=unit(cols[0]);float d=x.x*cols[1].x+x.y*cols[1].y+x.z*cols[1].z;
 auto y=unit(cols[1]-x*d),z=scene::cross(x,y);
 if(scene::distance(x,{})<.99f||scene::distance(y,{})<.99f){target=native;return;}
 scene::Vec axes[]{x,y,z};for(int c=0;c<3;c++){target.r[0][c]=axes[c].x;target.r[1][c]=axes[c].y;target.r[2][c]=axes[c].z;}
 target.p=native.p;target.scale=native.scale;
}
inline void __cdecl pose(void* root,int hand,float amount,unsigned posedObject,void* object,float approachWeight){
 if(hand>=0&&hand<2){freePoseWeight[hand]=0.f;nativeApproachWeight[hand]=std::isfinite(approachWeight)?std::clamp(approachWeight,0.f,1.f):0.f;}
 auto fieldModule=GetModuleHandleW(L"FilthyCasualEnclave.dll");
 auto fieldHeld=fieldModule?reinterpret_cast<bool(__cdecl*)(int)>(GetProcAddress(fieldModule,"FC_FieldHandContact")):nullptr;
 const bool fieldContact=fieldHeld&&fieldHeld(hand);
 auto vehicle=GetModuleHandleW(L"FilthyCasualVehicles.dll");
 auto contactFn=vehicle?reinterpret_cast<bool(__cdecl*)(int)>(GetProcAddress(vehicle,"FC_VehicleHandContact")):nullptr;
 const bool vehicleContact=hand>=0&&hand<2&&contactFn&&contactFn(hand);
 // A tool uses the native authored grip pose, not the free-gesture thumb
 // opposition override. TTR's downstream contact/skin publication still runs.
 // Claimed vehicle grips suppress the gameplay squeeze. Feed the native pose
 // independently, even when free gestures are disabled/stale. Keep the native
 // object wrap and its thumb opposition, rather than applying a free fist.
 const bool bookHand=hand==bookContact.load()||hand==physicalBookHand.load();
 reinterpret_cast<Pose>(module+layout->pose)(root,hand,bookHand?.08f:fieldContact?.72f:vehicleContact?.86f:amount);
 if(bookHand||fieldContact||vehicleContact||!root||hand<0||hand>1||!query)return;

 if((posedObject&255)&&!vehicleContact)return;
 float freeWeight=finger_approach::freeWeight(approachWeight);
 if(vehicleContact)freeWeight=1.f;
 // The object argument is shared by BOTH hands. Ask TTR which hand actually
 // owns a weapon/support pose, and retain its per-hand item/transition checks.
 if(object){
  if(layout==&layout130||layout==&layout130h4||layout==&layout131){
   const int rev=layout==&layout131?2:layout==&layout130h4?1:0;
   constexpr unsigned support[]={0x173cd1c,0x17427dc,0x1a0ce5c},supportHand[]={0x173d286,0x1742d46,0x1a0d3c6};
   // The field host now inlines the combined two-hand policy. Preserve
   // both native predicates and the designated support hand.
   if(reinterpret_cast<bool(__cdecl*)(int)>(module+layout->weaponPolicy)(hand)||
      (module[support[rev]]&&module[supportHand[rev]]==hand))return;
  }else if(reinterpret_cast<bool(__cdecl*)(int,bool)>(module+layout->weaponPolicy)(hand,true))return;
 }
 if(reinterpret_cast<bool(__cdecl*)(int)>(module+layout->grabPolicy)(hand)||*reinterpret_cast<int*>(module+layout->stimHand)==hand)return;
 freePoseWeight[hand]=freeWeight;
 if(freeWeight<=.0001f)return;
 void* joints[15]{};scene::Transform nativePose[15]{};
 auto nativeTable=module+(hand?layout->rightTable:layout->leftTable);
 for(int n=0;n<15;n++){joints[n]=scene::find(root,*reinterpret_cast<const char**>(nativeTable+n*80));if(joints[n])nativePose[n]=scene::local(joints[n]);}
 float five[5]{};bool tracked=skeletal&&skeletal(hand,five);float thumb=0,index=0,lift=0,freeGrip=-1;
 if(tracked){thumb=five[0];index=five[1];freeGrip=(five[2]+five[3]+five[4])/3;lift=(1-thumb)*freeGrip;}else if(!query(hand,thumb,index,lift,freeGrip))return;
 if(!std::isfinite(thumb)||!std::isfinite(index)||!std::isfinite(lift))return;
 thumb=std::clamp(thumb,0.f,1.f);index=std::clamp(index,0.f,1.f);
 // Use the authored bend at every thumb joint. Reducing distal flexion here
 // compounds the input blend and leaves a fully squeezed fist half open.
 float curls[15]{};for(int j=0;j<3;j++)curls[j]=thumb;
 for(int j=0;j<3;j++)curls[3+j]=index;
 // Empty hands retain physical squeeze on all five fingers, including during
 // approach and modal controls. This pose-only feed runs after per-hand
 // occupancy checks and never reaches gameplay input.
 bool maskedGrip=std::isfinite(freeGrip)&&freeGrip>=0;
 if(maskedGrip)for(int j=6;j<15;j++)curls[j]=tracked?five[j/3]:std::clamp(freeGrip,0.f,1.f);
 reinterpret_cast<Apply>(module+layout->apply)(root,module+(hand?layout->rightTable:layout->leftTable),maskedGrip?15:6,curls);
 // Opposition moves the thumb toward the inside of the curled index/middle
 // fingers. Flexion alone bends it sideways past the fist. Blend from the
 // relaxed pose; preserve every joint position, length, and native held pose.
 float tuck=std::clamp((thumb-.20f)/.80f,0.f,1.f);tuck=tuck*tuck*(3-2*tuck);
 if(tuck>.0001f){
  const char* names[2][3]={{"Bip01 L Thumb1","Bip01 L Thumb11","Bip01 L Thumb12"},{"Bip01 R Thumb1","Bip01 R Thumb11","Bip01 R Thumb12"}};
  auto table=module+(hand?layout->rightTable:layout->leftTable);
  for(int j=0;j<3;j++)if(auto node=scene::find(root,names[hand][j])){
   auto axis=j?*reinterpret_cast<scene::Vec*>(table+j*80+56):thumbTuckAxis[hand];
   float angle=j?(j==1?.43633231f:.08726646f):thumbTuckAngle[hand];
   rotateJoint(scene::local(node),axis,angle*tuck);
  }
 }
 // Keep the long metacarpal inside the palm: limit its abduction and share
 // extension with the MCP joint, instead of swinging the whole thumb out.
 if(lift>0.0001f)for(int joint=0;joint<2;joint++){
  const char* names[2][2]={{"Bip01 L Thumb1","Bip01 L Thumb11"},{"Bip01 R Thumb1","Bip01 R Thumb11"}};
  if(auto node=scene::find(root,names[hand][joint])){
   auto& t=scene::local(node);float angle=thumbLiftAngle[hand][joint]*std::clamp(lift,0.f,1.f);
   for(int col=0;col<3;col++){auto v=rotateAxis({t.r[0][col],t.r[1][col],t.r[2][col]},thumbLiftAxis[hand][joint],angle);t.r[0][col]=v.x;t.r[1][col]=v.y;t.r[2][col]=v.z;}
  }
 }
 // Compress the approach fade at its contact end. Native wrapping/smoothing
 // still run afterward. Do not replace native hand/root positions or held poses.
 for(int n=0;n<15;n++)if(joints[n])blendRotation(scene::local(joints[n]),nativePose[n],freeWeight);
 ++applied[hand];
}
// Exact outer routine's saved EBX is its original argument frame. Preserve the
// original caller's stack and all nonvolatile registers using a cdecl bridge.
__declspec(naked) inline void bridge(){
 __asm {
  push dword ptr [ebp-148h]
  push dword ptr [ebx+14h]
  push dword ptr [ebx+10h]
  push dword ptr [esp+24]
  push dword ptr [esp+24]
  push dword ptr [esp+24]
  call pose
  add esp,24
  ret
 }
}
// The 1.3 cdecl call still carries root, hand and amount. The original
// EBX frame retains posedObject and the weapon. The blend consumed by
// minss at 1715F8 is now [ebp-140h].
__declspec(naked) inline void bridge130(){
 __asm {
  push dword ptr [ebp-140h]
  push dword ptr [ebx+14h]
  push dword ptr [ebx+10h]
  push dword ptr [esp+24]
  push dword ptr [esp+24]
  push dword ptr [esp+24]
  call pose
  add esp,24
  ret
 }
}
inline const char* install(Query fn){
 if(installed)return "already installed";
 auto host=GetModuleHandleW(L"TTWVR.dll");auto build=build_adapter::identifyTTWVR(host);
 if(build!=build_adapter::TtrBuild::V117&&!build_adapter::fieldBuild(build))return "refused: absent or unknown TTWVR build";
 const bool v130=build_adapter::is13(build), h4=build==build_adapter::TtrBuild::V130h4, v131=build==build_adapter::TtrBuild::V131;
 auto at=[h4,v131](unsigned h2Addr,unsigned h4Addr,unsigned v131Addr){return v131?v131Addr:h4?h4Addr:h2Addr;};
 layout=v131?&layout131:h4?&layout130h4:v130?&layout130:build==build_adapter::TtrBuild::V120?&layout120:&layout117;
 auto b=reinterpret_cast<unsigned char*>(host);
 unsigned char before[]={0xF3,0x0F,0x11,0x04,0x24,0xFF,0x73,0x0C,0x56,0xE8};if(v130)before[3]=0x0c;
 const unsigned char after[]={0x6A,0x00,0xFF,0x73,0x0C,0x56,0xE8};
 auto ctx=b+layout->siteContext;
 auto callTarget=[](unsigned char* call){int delta;memcpy(&delta,call+1,4);return call+5+delta;};
 if(memcmp(ctx,before,sizeof(before))||callTarget(ctx+9)!=b+layout->pose||
    memcmp(ctx+14,after,sizeof(after))||callTarget(ctx+20)!=b+layout->nextPose)return "refused: native pose call sites";
 const unsigned char apply[]={0x83,0xEC,0x58,0x8B,0x4C,0x24,0x5C,0x55,0x8B,0x6C,0x24,0x68,0x89,0x4C,0x24,0x10,0x57,0x8B};
 const unsigned char original[]={0x55,0x8B,0xEC,0x83,0xE4,0xF8,0x81,0xEC,0x1C,0x01,0x00,0x00,0x53,0x8B,0x5D,0x08};
 if(v130){
  const unsigned char apply13[]={0x83,0xec,0x60,0x53,0x8b,0x5c,0x24,0x6c,0x55,0x56,0x8b,0x74,0x24,0x78};
  const unsigned char pose13[]={0x55,0x8b,0xec,0x83,0xe4,0xf0,0x81,0xec,0x88,1,0,0,0x56};
  const unsigned char outer13[]={0x53,0x8b,0xdc,0x83,0xec,8,0x83,0xe4,0xf8};
  const unsigned char object13[]={0x8b,0x43,0x14,0x8b,0x73,8};
  if(memcmp(b+layout->apply,apply13,sizeof apply13)||memcmp(b+layout->pose,pose13,sizeof pose13)||
     memcmp(b+at(0x170450,0x171f50,0x1734c0),outer13,sizeof outer13)||memcmp(b+at(0x170491,0x171f91,0x173501),object13,sizeof object13))return "refused: 1.3 pose entry";
 }else if(memcmp(b+layout->apply,apply,sizeof(apply))||memcmp(b+layout->pose,original,sizeof(original)))return "refused: pose entry";
 const unsigned char distanceInit[]={0xF3,0x0F,0x11,0x85,0xB8,0xFE,0xFF,0xFF};
 const unsigned char distanceEnd[]={0xF3,0x0F,0x11,0x95,0xB8,0xFE,0xFF,0xFF};
 if(v130){
  const unsigned char init13[]={0xf3,0x0f,0x11,0x85,0xc0,0xfe,0xff,0xff},end13[]={0xf3,0x0f,0x11,0x8d,0xc0,0xfe,0xff,0xff};
  const unsigned char consume13[]={0xf3,0x0f,0x5d,0x85,0xc0,0xfe,0xff,0xff};
  if(memcmp(b+layout->distanceInit,init13,8)||memcmp(b+layout->distanceEnd,end13,8)||
     memcmp(b+at(0x1718b8,0x1733b8,0x174928),consume13,8))return "refused: 1.3 approach blend";
 }else if(memcmp(b+layout->distanceInit,distanceInit,sizeof(distanceInit))||memcmp(b+layout->distanceEnd,distanceEnd,sizeof(distanceEnd)))return "refused: native approach blend guard";
 const unsigned char policy[]={0x80,0x7C,0x24,0x08,0x00,0x74,0x24,0x8B,0x4C,0x24,0x04,0x51,0xE8};
 const unsigned char predicate[]={0x83,0xC4,0x04,0x84,0xC0,0x75,0x10};
 const unsigned char held[]={0x8B,0x44,0x24,0x04,0x74,0x08,0x39,0x05};
 auto grab=b+layout->grabPolicy;
 const bool weaponOK=v130?
    b[at(0x17174e,0x17324e,0x1747be)]==0xe8&&callTarget(b+at(0x17174e,0x17324e,0x1747be))==b+layout->weaponPolicy&&
    *reinterpret_cast<unsigned char**>(b+at(0x16b1d8,0x16ccd8,0x16e258))==b+at(0x173d286,0x1742d46,0x1a0d3c6)&&*reinterpret_cast<unsigned char**>(b+at(0x176081,0x177b81,0x1790f1))==b+at(0x173cd1c,0x17427dc,0x1a0ce5c):
    !memcmp(b+layout->weaponPolicy,policy,sizeof(policy))&&!memcmp(b+layout->weaponPolicy+17,predicate,sizeof(predicate));
 if(!weaponOK||
    grab[0]!=0x80||grab[1]!=0x3D||*reinterpret_cast<unsigned char**>(grab+2)!=b+layout->grabActive||
    memcmp(grab+7,held,sizeof(held)))return "refused: per-hand native policy guard";
 const char* names[2][6]={{"Bip01 L Thumb1","Bip01 L Thumb11","Bip01 L Thumb12","Bip01 L Finger1","Bip01 L Finger11","Bip01 L Finger12"},{"Bip01 R Thumb1","Bip01 R Thumb11","Bip01 R Thumb12","Bip01 R Finger1","Bip01 R Finger11","Bip01 R Finger12"}};
 for(int h=0;h<2;h++)for(int n=0;n<6;n++){
  auto row=b+(h?layout->rightTable:layout->leftTable)+n*80;auto name=*reinterpret_cast<const char**>(row);
  if(name!=reinterpret_cast<char*>(b+layout->names[h][n])||strcmp(name,names[h][n])||*reinterpret_cast<int*>(row+72)!=n/3||*reinterpret_cast<int*>(row+76)!=n%3)return "refused: native joint table guard";
 }
 for(int h=0;h<2;h++){
  auto table=b+(h?layout->rightTable:layout->leftTable);
  for(int n=6;n<15;n++){
   auto row=table+n*80;char expected[40];int finger=n/3,joint=n%3;
   if(joint)sprintf_s(expected,"Bip01 %c Finger%d%d",h?'R':'L',finger,joint);
   else sprintf_s(expected,"Bip01 %c Finger%d",h?'R':'L',finger);
   if(strcmp(*reinterpret_cast<const char**>(row),expected)||*reinterpret_cast<int*>(row+72)!=finger||*reinterpret_cast<int*>(row+76)!=joint)return "refused: free-finger table guard";
  }
  auto pinky=table+12*80;
  if(strcmp(*reinterpret_cast<const char**>(pinky),h?"Bip01 R Finger4":"Bip01 L Finger4")||*reinterpret_cast<int*>(pinky+72)!=4||*reinterpret_cast<int*>(pinky+76)!=0)return "refused: palm frame guard";
  scene::Transform t[3]{};for(int n=0;n<3;n++)memcpy(&t[n],table+n*80+4,sizeof(scene::Transform));
  auto indexBase=*reinterpret_cast<scene::Vec*>(table+3*80+40),pinkyBase=*reinterpret_cast<scene::Vec*>(pinky+40);
  auto unit=[](scene::Vec v){float len=scene::distance(v,{});return len>.0001f?v*(1/len):scene::Vec{};};
  auto forward=unit((indexBase+pinkyBase)*.5f),radial=indexBase-pinkyBase;
  float projection=radial.x*forward.x+radial.y*forward.y+radial.z*forward.z;
  radial=unit(radial-forward*projection);
  // Calibrate opposition from this build's closed joint table, in hand-local
  // coordinates. Aim the thumb's distal joint inside the index/middle curl,
  // slightly toward their knuckles rather than through their outer surface.
  auto closed=[&](int first,float mcpExtra){
   scene::Transform joints[3]{};
   for(int j=0;j<3;j++){
    auto row=table+(first+j)*80;memcpy(&joints[j],row+4,sizeof(scene::Transform));
    auto axis=*reinterpret_cast<scene::Vec*>(row+56);float degrees=*reinterpret_cast<float*>(row+68)+(j==1?mcpExtra:0.f);
    rotateJoint(joints[j],axis,degrees*.01745329252f);
   }
   return joints[0].p+scene::rotate(joints[0],joints[1].p+scene::rotate(joints[1],joints[2].p));
  };
  auto middle=table+6*80;
  if(strcmp(*reinterpret_cast<const char**>(middle),h?"Bip01 R Finger2":"Bip01 L Finger2"))return "refused: middle finger frame guard";
  auto middleBase=*reinterpret_cast<scene::Vec*>(middle+40);
  auto targetClosed=(closed(3,0)+closed(6,0))*.4f+(indexBase+middleBase)*.1f;
  auto tuckFrom=unit(closed(0,25)-t[0].p),tuckTo=unit(targetClosed-t[0].p);
  thumbTuckAxis[h]=unit(scene::cross(tuckFrom,tuckTo));
  thumbTuckAngle[h]=std::acos(std::clamp(tuckFrom.x*tuckTo.x+tuckFrom.y*tuckTo.y+tuckFrom.z*tuckTo.z,-1.f,1.f));
  if(!std::isfinite(thumbTuckAngle[h])||thumbTuckAngle[h]>.69813170f||scene::distance(thumbTuckAxis[h],{})<.9f)return "refused: thumb opposition frame";
  auto from=unit(scene::rotate(t[0],t[1].p+scene::rotate(t[1],t[2].p)));
  // Raised thumb cants 30 degrees forward of the palm's radial edge. Limit
  // metacarpal movement to 12 degrees to preserve the palm/web silhouette.
  auto to=unit(radial*.8660254f+forward*.5f);
  float dot=std::clamp(from.x*to.x+from.y*to.y+from.z*to.z,-1.f,1.f);
  thumbLiftAxis[h][0]=unit(scene::cross(from,to));thumbLiftAngle[h][0]=std::min(std::acos(dot),.20943951f);
  for(int col=0;col<3;col++){auto v=rotateAxis({t[0].r[0][col],t[0].r[1][col],t[0].r[2][col]},thumbLiftAxis[h][0],thumbLiftAngle[h][0]);t[0].r[0][col]=v.x;t[0].r[1][col]=v.y;t[0].r[2][col]=v.z;}
  auto outer=unit(scene::rotate(t[1],{1,0,0})),target=unit(scene::inverseRotate(t[0],to));
  dot=std::clamp(outer.x*target.x+outer.y*target.y+outer.z*target.z,-1.f,1.f);
  thumbLiftAxis[h][1]=unit(scene::cross(outer,target));thumbLiftAngle[h][1]=std::acos(dot);
  for(int joint=0;joint<2;joint++)if(!std::isfinite(thumbLiftAngle[h][joint])||scene::distance(thumbLiftAxis[h][joint],{})<.9f)return "refused: thumb anatomical frame";
 }
 auto site=ctx+9;DWORD old=0;if(!VirtualProtect(site,5,PAGE_EXECUTE_READWRITE,&old))return "failed: pose site protection";
 module=b;query=fn;int relative=int(reinterpret_cast<unsigned char*>(v130?&bridge130:&bridge)-(site+5));memcpy(site+1,&relative,4);
 FlushInstructionCache(GetCurrentProcess(),site,5);DWORD unused=0;VirtualProtect(site,5,old,&unused);installed=true;
 return "installed: native empty-hand thumb/index pose extension";
}
}
