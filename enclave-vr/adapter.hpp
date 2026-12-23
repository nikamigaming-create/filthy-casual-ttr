#pragma once
// Exact supported TTR tracking conversion; retail ray layout cross-checked
// with the local JIP public source and the existing impact projection adapter.
namespace enclave_adapter {
using scene::Vec;
inline Vec world(Vec point){
 auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();
 Vec result{};if(!b)return result;
 const bool v120=build_adapter::inventory120!=nullptr;
 auto manager=reinterpret_cast<void*(__cdecl*)()>(b+(v120?ttr_field::get().manager:0x141CDu))();
 if(manager)reinterpret_cast<Vec*(__thiscall*)(void*,Vec*,const Vec*)>(b+(v120?ttr_field::get().worldPoint:0x70EC40u))(manager,&result,&point);
 return result;
}
// TES::objRoot at +0C, FNV 1.4.0.525; local JIP nvse/GameData.h.
// Actor ancestor roots are not guaranteed to include the cell's static nodes.
inline void* worldSceneRoot(){auto tes=*reinterpret_cast<void**>(0x11DEA10);return tes?scene::field<void*>(tes,0x0C):nullptr;}
inline Form* owner(void* node){for(unsigned n=0;node&&n<64;n++,node=scene::parent(node))if(scene::field<unsigned>(node,0)==0x10A8F90){auto ref=scene::field<Form*>(node,0xCC);if(ref)return ref;}return nullptr;}
inline bool ray(Vec start,Vec& end,Vec& normal,Form*& ref,Form* ignore,Form* preview=nullptr){
 const unsigned char signature[]={0x55,0x8B,0xEC,0x83,0xEC,0x0C,0x89,0x4D,0xF8};if(memcmp(reinterpret_cast<void*>(0x458440),signature,sizeof signature))return false;
 auto tes=*reinterpret_cast<void**>(0x11DEA10);if(!tes)return false;auto delta=end-start;float length=scene::distance(delta,{});if(!std::isfinite(length)||length<1)return false;auto direction=delta*(1/length);
 for(unsigned i=0;i<8;i++){
  alignas(16) unsigned char data[0xB0]{};scene::field<Vec>(data,0)=start*.14287498593330383f;scene::field<Vec>(data,0x10)=end*.14287498593330383f;
  scene::field<unsigned>(data,0x24)=6;scene::field<float>(data,0x40)=1;scene::field<int>(data,0x44)=scene::field<int>(data,0x50)=-1;
  auto node=reinterpret_cast<void*(__thiscall*)(void*,void*,bool)>(0x458440)(tes,data,true);if(!node)return false;
  auto fraction=scene::field<float>(data,0x40);if(!std::isfinite(fraction)||fraction<0||fraction>1)return false;auto hit=start+(end-start)*fraction;ref=owner(node);
  if(ref!=ignore&&(!preview||ref!=preview)){normal=scene::field<Vec>(data,0x30);float n=scene::distance(normal,{});normal=std::isfinite(n)&&n>.1f?normal*(1/n):Vec{};end=hit;return true;}
  start=hit+direction*2;if(scene::distance(start,end)<2)return false;
 }return false;
}

// Several Forts records carry bounds from a different model. For example,
// the water tank record starts at -117 while the rendered footing is at -5.6.
// Measure each new preview once, using the mesh nodes nearest its base.
struct Footprint {
 Form* ref=nullptr;
 void* root=nullptr;
 unsigned id=0;
 Vec lo{},hi{};
 bool valid=false;
 void measure(Form* marker,void* node){
  *this=Footprint{};
  ref=marker;root=node;id=marker->id;
  const auto frame=scene::world(node);
  if(!(frame.scale>0))return;
  std::vector<scene::Box> mesh;
  scene::boxes(node,mesh);
  for(auto& box:mesh){
   const auto part=scene::world(box.node);
   Vec low{1e20f,1e20f,1e20f},high{-1e20f,-1e20f,-1e20f};
   for(int i=0;i<8;++i){
    Vec v{(i&1)?box.hi.x:box.lo.x,(i&2)?box.hi.y:box.lo.y,(i&4)?box.hi.z:box.lo.z};
    v=scene::inverseRotate(frame,part.p+scene::rotate(part,v)*part.scale-frame.p)*(1/frame.scale);
    low={std::min(low.x,v.x),std::min(low.y,v.y),std::min(low.z,v.z)};
    high={std::max(high.x,v.x),std::max(high.y,v.y),std::max(high.z,v.z)};
   }
   box.lo=low;box.hi=high;
  }
  if(mesh.empty())return;
  float bottom=mesh.front().lo.z;
  for(const auto& box:mesh)bottom=std::min(bottom,box.lo.z);
  lo={1e20f,1e20f,bottom};hi={-1e20f,-1e20f,bottom};
  for(const auto& box:mesh)if(box.lo.z<=bottom+3){
   lo.x=std::min(lo.x,box.lo.x);lo.y=std::min(lo.y,box.lo.y);
   hi.x=std::max(hi.x,box.hi.x);hi.y=std::max(hi.y,box.hi.y);
  }
  valid=hi.x>=lo.x&&hi.y>=lo.y;
 }
};
inline Footprint footprint{};
inline const char* supportReason="idle";
inline bool loadFootprint(Form* preview){
 auto root=scene::root(preview);
 if(!root)return false;
 if(!footprint.valid||footprint.ref!=preview||footprint.root!=root||footprint.id!=preview->id)footprint.measure(preview,root);
 return footprint.valid;
}
// The native floor snap puts the reference origin at grade. Some models'
// visible feet are above or below that origin. Correct the moving marker
// itself before displaying green. Never move a marker under review.
inline bool floorOrigin(Form* preview,Form* player,float& result){
 const auto transform=scene::world(footprint.root);
 const float offset=footprint.lo.z*transform.scale;
 if(!std::isfinite(offset)||std::abs(offset)<.75f)return false;
 const auto pivot=scene::field<Vec>(preview,0x30);
 const auto base=pivot+Vec{0,0,offset};
 const auto start=Vec{base.x,base.y,std::max(pivot.z,base.z)+48};
 auto hit=Vec{base.x,base.y,std::min(pivot.z,base.z)-48};
 Vec normal{};Form* object=nullptr;
 if(!ray(start,hit,normal,object,player,preview)||normal.z<.72f)return false;
 result=hit.z-offset;
 return std::abs(result-pivot.z)>.25f;
}
inline bool groundedPreview(Form* preview,Form* player){
 const auto root=footprint.root;
 const auto transform=scene::world(root);
 const auto angles=scene::field<Vec>(preview,0x24);
 supportReason="tilt";
 if(!(std::cos(angles.x)>=.99985f&&std::cos(angles.y)>=.99985f) || !(transform.scale>0))return false;
 const float cx=(footprint.lo.x+footprint.hi.x)*.5f,cy=(footprint.lo.y+footprint.hi.y)*.5f;
 const float dx=(footprint.hi.x-footprint.lo.x)*.55f+6.f,dy=(footprint.hi.y-footprint.lo.y)*.55f+6.f;
 const float bottom=footprint.lo.z;
 const Vec samples[]={{cx-dx,cy,bottom},{cx+dx,cy,bottom},{cx,cy-dy,bottom},{cx,cy+dy,bottom}};
 bool touching=false;
 int supportedCorners=0;
 for(const auto sample:samples){
  const auto foot=transform.p+scene::rotate(transform,sample)*transform.scale;
  // Cast at the measured sole. A raised deck may have its pivot far above grade.
  auto end=Vec{foot.x,foot.y,foot.z-48};Vec normal{};Form* hit=nullptr;
  if(ray(Vec{foot.x,foot.y,foot.z+32},end,normal,hit,player,preview)&&(normal.z>=.72f)){
   ++supportedCorners;
   if(std::abs(end.z-foot.z)<=24.f)touching=true;
  }
 }
 if(supportedCorners<3){supportReason="footing";return false;}
 supportReason=touching?"supported":"gap";
 return touching;
}
}
