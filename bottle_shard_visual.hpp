#pragma once
#include <string>
#include "bottle_shards.hpp"
#include "glass_decal_adapter.hpp"
#include "scene_segment.hpp"
// The broken bottles that are on show. The game's own impact effect loads each shard model
// into the cell and takes it away again. This moves the pieces in between.
namespace bottle_shard_visual {
using bottle_impact_adapter::readable;
constexpr float Lifetime=25,Vanish=.6f;            // seconds on the floor, the last of them shrinking
constexpr float LoadTime=1.5f;                     // give up on a model that has not come by then
constexpr float LongestStep=1/30.f;
constexpr size_t MostBroken=6;

struct Broken {
 void* effect=nullptr;                             // the game's, with one reference of ours
 void* root=nullptr;
 std::vector<void*> nodes;
 std::vector<bottle_shards::Piece> pieces;
 scene::Transform bottle{};
 bottle_shards::Impact hit{};
 uint32_t seed=0;
 float age=0;
 int clinks=0;
};
inline std::vector<Broken> broken;

inline const char* modelFor(unsigned base){
 switch(base){
  case 0x022103:return "FilthyCasual\\Glass\\Shards-NukaCola.nif";
  case 0x103B1B:return "FilthyCasual\\Glass\\Shards-Sunset.nif";
  case 0x05B6CE:return "FilthyCasual\\Glass\\Shards-Whiskey.nif";
  case 0x05B6CD:return "FilthyCasual\\Glass\\Shards-Scotch.nif";
  default:return nullptr;
 }
}

inline void forget(Broken& b){
 scene::release(b.root);
 scene::release(b.effect);
}
inline void clear(){
 for(auto& b:broken)forget(b);
 broken.clear();
}

// The effect keeps its model in one of its own fields, found by the name we gave it.
inline void* shardRoot(void* effect){
 for(size_t offset=0x18;offset<0x48;offset+=4){
  if(!readable(static_cast<char*>(effect)+offset,4))return nullptr;
  auto node=scene::field<void*>(effect,offset);
  if(!readable(node,0xAC)||!readable(scene::field<void*>(node,8),9))continue;
  if(!strncmp(scene::name(node),"FCShards",8))return node;
 }
 return nullptr;
}

inline scene::Transform joined(const scene::Transform& a,const scene::Transform& b){
 scene::Transform out{};
 for(int r=0;r<3;r++)for(int c=0;c<3;c++)for(int k=0;k<3;k++)out.r[r][c]+=a.r[r][k]*b.r[k][c];
 out.p=a.p+scene::rotate(a,b.p)*a.scale;
 out.scale=a.scale*b.scale;
 return out;
}

inline bool begin(unsigned base,const scene::Transform& bottle,const bottle_shards::Impact& hit,void* cell,uint32_t seed){
 const auto model=modelFor(base);
 if(!model)return false;
 auto effect=glass_decal_adapter::impactEffect(model,Lifetime+LoadTime,hit.point,hit.normal,1,cell);
 if(!effect)return false;
 scene::retain(effect);
 if(broken.size()>=MostBroken){
  forget(broken.front());
  broken.erase(broken.begin());
 }
 Broken b;
 b.effect=effect;b.bottle=bottle;b.hit=hit;b.seed=seed;
 broken.push_back(std::move(b));
 return true;
}

inline bool gather(Broken& b){
 auto root=shardRoot(b.effect);
 if(!root||!scene::parent(root))return false;
 auto children=scene::field<void**>(root,0xA0);
 const unsigned count=scene::field<unsigned short>(root,0xA6);
 if(count>256||!readable(children,count*sizeof(void*)))return false;
 for(unsigned i=0;i<count;i++){
  auto node=children[i];
  if(!node||strncmp(scene::name(node),"FCShard",7))continue;
  std::vector<scene::Box> boxes;
  scene::boxes(node,boxes);
  if(boxes.empty())continue;
  bottle_shards::Piece piece;
  piece.half=(boxes[0].hi-boxes[0].lo)*.5f;
  piece.pose=joined(b.bottle,scene::local(node));
  b.pieces.push_back(piece);
  b.nodes.push_back(node);
 }
 if(b.pieces.empty())return false;
 b.root=root;
 scene::retain(root);
 bottle_shards::burst(b.pieces,b.hit,b.seed);
 return true;
}

inline bool trace(scene::Vec from,scene::Vec to,scene::Vec& point,scene::Vec& normal){
 void* node=nullptr;
 return scene::traceSegment(from,to,point,normal,node);
}

// Returns false when the pieces are gone. ``clink`` is told where a piece lands and how hard.
template<class Clink>
bool advance(Broken& b,float dt,Clink clink){
 b.age+=dt;
 if(!b.root&&!gather(b))return b.age<LoadTime;
 if(b.age>=Lifetime||!scene::parent(b.root))return false;
 const float size=std::clamp((Lifetime-b.age)/Vanish,.01f,1.f);
 for(size_t i=0;i<b.pieces.size();i++){
  auto& piece=b.pieces[i];
  for(float left=dt;left>0;left-=LongestStep){
   const float force=bottle_shards::advance(piece,std::min(left,LongestStep),trace);
   if(force>0)clink(b,piece.pose.p,force);
  }
  piece.pose.scale=b.bottle.scale*size;
  scene::setWorld(b.nodes[i],piece.pose);
 }
 return true;
}

template<class Clink>
void tick(float dt,Clink clink){
 for(auto i=broken.begin();i!=broken.end();){
  if(advance(*i,dt,clink))++i;
  else{forget(*i);i=broken.erase(i);}
 }
}
}
