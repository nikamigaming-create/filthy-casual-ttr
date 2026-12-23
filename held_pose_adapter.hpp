#pragma once
#include "build_adapter.hpp"
#include "scene_adapter.hpp"
// Verified native right-grip frame. Copy only a rigid transform, never old
// references, collision state or native grab ownership into a new object.
namespace held_pose_adapter {
inline scene::Transform localPose{};inline bool pending=false;
inline scene::Vec pickupPoint{};
// 1.2 computes a second pickup offset even for an already aligned bottle.
// In the grip frame, root = body + bodyRotation * rootInBody. Carry over
// only the old visual pose. Use the new model's own body and pivot.
inline bool replacementOrigin(const scene::Transform& desired,const scene::Transform& body,
                              const scene::Transform& model,scene::Vec& origin){
 // A stale zero matrix or a basis with invalid axes is not a grip frame.
 for(int i=0;i<3;++i)for(int j=0;j<3;++j){
  float r=0,dot=0;
  for(int k=0;k<3;++k){
   r+=body.r[i][k]*model.r[k][j];
   dot+=desired.r[i][k]*desired.r[j][k];
  }
  if(!(std::abs(dot-(i==j?1.f:0.f))<.01f&&std::abs(r-desired.r[i][j])<.05f))return false;
 }
 const auto candidate=desired.p-scene::rotate(body,model.p);
 // Never move the native grip target by more than six world units (~8.6 cm).
 if(!(scene::distance(body.p,candidate)<6.f))return false;
 origin=candidate;
 return true;
}
inline unsigned target120(){return ttr_field::get().heldPosition;}
inline bool readGrip120(void* ref,scene::Transform& body,scene::Transform& model){
 auto b=build_adapter::inventory120;
 if(!b||!pending||!ref||b[ttr_field::get().firstHeld]!=1||b[ttr_field::get().hasBody]!=1||b[ttr_field::get().hasRoot]!=1||
    *reinterpret_cast<void**>(b+ttr_field::get().firstRef)!=ref||*reinterpret_cast<int*>(b+ttr_field::get().firstHand)!=1)return false;
 if(b[ttr_field::get().secondHeld]&&(*reinterpret_cast<void**>(b+ttr_field::get().secondRef)==ref||*reinterpret_cast<int*>(b+ttr_field::get().secondHand)==1))return false;
 // enableInventory120 verifies the image digest, cdecl picker and call sites.
 // Also verify relocated operands at the pickup writer and pose consumer.
 auto operand=[&](unsigned site,unsigned offset){
  unsigned char* value=nullptr;memcpy(&value,b+site,sizeof value);return value==b+offset;
 };
 const unsigned target=target120(),bodyRotation=ttr_field::get().heldRotation,rootOffset=ttr_field::get().rootPosition,rootRotation=ttr_field::get().rootRotation;
 const unsigned char writer[]={0xf3,0x0f,0x11,0x1d},reader[]={0xf3,0x0f,0x10,0x1d};
 if(ttr_field::is130()){
  // h2 and h4 share these addresses.
  auto at=[](unsigned older,unsigned v131){return ttr_field::revision(older,older,v131);};
  if(memcmp(b+at(0x139878,0x13add8),writer,sizeof writer)||memcmp(b+at(0x1214c3,0x122a33),reader,sizeof reader)||
     !operand(at(0x137e77,0x1393d7),target)||!operand(at(0x137ead,0x13940d),target+4)||!operand(at(0x137ee2,0x139442),target+8)||
     !operand(at(0x13987c,0x13addc),target)||!operand(at(0x1398a8,0x13ae08),target+4)||!operand(at(0x1398bc,0x13ae1c),target+8)||
     !operand(at(0x1214c7,0x122a37),target)||!operand(at(0x1214d6,0x122a46),target+4)||!operand(at(0x1214f7,0x122a67),target+8)||
     !operand(at(0x121500,0x122a70),bodyRotation)||!operand(at(0x121b33,0x1230a3),rootOffset)||!operand(at(0x121b50,0x1230c0),rootRotation))return false;
 }else if(memcmp(b+0x3f0767,writer,sizeof writer)||memcmp(b+0x69cef3,reader,sizeof reader)||
    !operand(0x3ef0cf,target)||!operand(0x3ef108,target+4)||!operand(0x3ef122,target+8)||
    !operand(0x3f076b,target)||!operand(0x3f078a,target+4)||!operand(0x3f079e,target+8)||
    !operand(0x69cef7,target)||!operand(0x69cf06,target+4)||!operand(0x69cf27,target+8)||
    !operand(0x69cf30,bodyRotation)||!operand(0x69d47b,rootOffset)||!operand(0x69d498,rootRotation))return false;
 memcpy(&body.p,b+target,sizeof body.p);memcpy(body.r,b+bodyRotation,sizeof body.r);
 memcpy(&model.p,b+rootOffset,sizeof model.p);memcpy(model.r,b+rootRotation,sizeof model.r);
 return true;
}
inline scene::Vec pickupTarget(const scene::Transform& visible,const scene::Transform& body,const scene::Transform& model){
 // A rendered item can already have fallen a fraction of a physics step.
 // Preserve the original native target when it agrees within one cm, so
 // gravity is not applied twice. Never extrapolate a moving hand.
 scene::Vec origin{};
 if(replacementOrigin(visible,body,model,origin)&&scene::distance(body.p,origin)<.7f)
  return body.p+scene::rotate(body,model.p);
 return visible.p;
}
inline bool align120(void* ref,scene::Vec& change){
 scene::Transform body{},model{};
 if(!readGrip120(ref,body,model))return false;
 auto desired=localPose;
 desired.p=pickupPoint;
 scene::Vec origin{};
 if(!replacementOrigin(desired,body,model,origin))return false;
 change=origin-body.p;
 // One handoff on the game thread. Native grab, release and collision
 // ownership remain unchanged. Never write a scene node or a Havok body.
 static_assert(sizeof(origin)==12);
 memcpy(build_adapter::inventory120+target120(),&origin,sizeof origin);
 return true;
}
inline bool grip(scene::Transform& pose){
 auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();if(!b)return false;
 const bool v120=build_adapter::inventory120!=nullptr;
 const unsigned char raw[]={0x0F,0xB6,0x44,0x24,0x08,0x83,0xEC,0x30};
 const unsigned rawRva=v120?ttr_field::get().rawGrip:0x70AFC0u,mgrRva=v120?ttr_field::get().manager:0x141CDu;
 if(memcmp(b+rawRva,raw,sizeof raw))return false;
 auto manager=reinterpret_cast<void*(__cdecl*)()>(b+mgrRva)();pose.scale=1;
 return manager&&reinterpret_cast<bool(__thiscall*)(void*,bool,bool,scene::Vec*,float*)>(b+rawRva)(manager,true,false,&pose.p,&pose.r[0][0]);
}
inline scene::Transform relative(const scene::Transform& g,const scene::Transform& p){
 scene::Transform t{};t.p=scene::inverseRotate(g,p.p-g.p);t.scale=p.scale;
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int k=0;k<3;k++)t.r[i][j]+=g.r[k][i]*p.r[k][j];return t;
}
inline bool capture(void* ref){
 auto root=scene::root(ref);scene::Transform g{};pending=root&&grip(g);
 if(!pending)return false;
 localPose=relative(g,scene::world(root));
 scene::Transform body{},model{};
 pickupPoint=readGrip120(ref,body,model)?pickupTarget(localPose,body,model):localPose.p;
 return true;
}
inline bool target(scene::Transform& t){
 scene::Transform g{};if(!pending||!grip(g))return false;t={};t.p=g.p+scene::rotate(g,localPose.p);t.scale=localPose.scale;
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int k=0;k<3;k++)t.r[i][j]+=g.r[i][k]*localPose.r[k][j];return true;
}
}
