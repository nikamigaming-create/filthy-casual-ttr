#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include "scene_adapter.hpp"
// How the pieces of a broken bottle fly, bounce and come to rest. No game calls: the
// caller supplies the ray. Distances are game units, and a piece's local Z is its thin side.
namespace bottle_shards {
using scene::Vec;
using scene::Transform;
constexpr float Metre=70,Gravity=9.81f*Metre;
constexpr float Bounce=.32f,Drag=.35f;             // speed kept off a surface, and lost along it
constexpr float Rest=.45f*Metre,Level=.6f;         // slower than this on ground this flat, a piece stays
constexpr float Restless=4;                        // seconds until a piece that still rattles is put down
constexpr float Hardest=8*Metre;                   // a harder throw scatters hardly any wider
constexpr float LayDown=11;                        // how fast a resting piece tips onto its flat side

inline float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float length(Vec a){return std::sqrt(dot(a,a));}
inline Vec unit(Vec a,Vec otherwise){const float n=length(a);return n>1e-5f?a*(1/n):otherwise;}

class Dice {
 uint32_t state;
public:
 explicit Dice(uint32_t seed):state(seed?seed:0x9E3779B9){}
 float between(float low,float high){
  state^=state<<13;state^=state>>17;state^=state<<5;
  return low+(high-low)*float(state%10007)/10006;
 }
 Vec direction(){return unit({between(-1,1),between(-1,1),between(-1,1)},{0,0,1});}
};

struct Piece {
 Transform pose{};
 Vec half{};                                       // half its size along its own axes
 Vec speed{},spin{};
 Vec ground{},up{0,0,1};                           // where it came to rest
 bool resting=false;
 float age=0;
 float size()const{return std::max(half.x,half.y);}
};

struct Impact {
 Vec point,normal;                                 // of the surface that was hit, facing the bottle
 Vec speed;                                        // of the bottle just before, in units a second
};

inline void turn(Transform& pose,Vec axis,float angle){
 const float c=std::cos(angle),s=std::sin(angle);
 for(int column=0;column<3;column++){
  const Vec v{pose.r[0][column],pose.r[1][column],pose.r[2][column]};
  const Vec w=v*c+scene::cross(axis,v)*s+axis*(dot(axis,v)*(1-c));
  pose.r[0][column]=w.x;pose.r[1][column]=w.y;pose.r[2][column]=w.z;
 }
}

// The pieces keep the way the bottle was going along the surface, spring off it a little,
// and spread from the point of impact. Crumbs fly farthest.
inline void burst(std::vector<Piece>& pieces,const Impact& hit,uint32_t seed){
 Dice dice(seed);
 const float into=std::max(0.f,-dot(hit.speed,hit.normal));
 const Vec along=hit.speed+hit.normal*into;
 const float force=into/(1+into/Hardest);
 for(auto& piece:pieces){
  const float light=std::clamp(2.2f/std::max(piece.size(),.5f),.6f,1.45f);
  const Vec outward=unit(unit(piece.pose.p-hit.point,hit.normal)+dice.direction()*.7f,hit.normal);
  piece.speed=along*dice.between(.35f,.7f)
             +hit.normal*(force*dice.between(.05f,.3f)*light)
             +outward*((.6f*Metre+force*dice.between(.08f,.3f))*light);
  const float away=dot(piece.speed,hit.normal);
  if(away<.15f*Metre)piece.speed=piece.speed+hit.normal*(.15f*Metre-away);
  piece.spin=dice.direction()*(dice.between(3,9)+force/Metre*light);
 }
}

inline void layDown(Piece& piece,float dt){
 const float step=std::min(1.f,LayDown*dt);
 Vec thin{piece.pose.r[0][2],piece.pose.r[1][2],piece.pose.r[2][2]};
 if(dot(thin,piece.up)<0)thin=thin*-1;
 const Vec axis=scene::cross(thin,piece.up);
 const float angle=std::acos(std::clamp(dot(thin,piece.up),-1.f,1.f));
 if(angle>.001f)turn(piece.pose,unit(axis,{1,0,0}),angle*step);
 piece.pose.p=piece.pose.p+(piece.ground+piece.up*piece.half.z-piece.pose.p)*step;
}

// Moves a piece on. ``trace(from,to,point,normal)`` finds the first surface in between.
// Returns how hard it landed, for its clink, or 0.
template<class Trace>
float advance(Piece& piece,float dt,Trace trace){
 piece.age+=dt;
 if(piece.resting){layDown(piece,dt);return 0;}
 piece.speed.z-=Gravity*dt;
 const float spin=length(piece.spin);
 if(spin>.01f)turn(piece.pose,piece.spin*(1/spin),spin*dt);
 const Vec path=piece.speed*dt;
 const float distance=length(path);
 if(distance<1e-4f)return 0;
 const float reach=piece.half.z+.3f*piece.size();   // a tumbling piece touches with an edge
 Vec point,normal;
 if(!trace(piece.pose.p,piece.pose.p+path*(1+reach/distance),point,normal)){
  piece.pose.p=piece.pose.p+path;
  return 0;
 }
 if(dot(normal,piece.speed)>0)normal=normal*-1;
 const float into=-dot(piece.speed,normal);
 const Vec along=piece.speed+normal*into;
 piece.speed=along*(1-Drag)+normal*(into*Bounce);
 piece.spin=piece.spin*.45f+scene::cross(normal,along)*(.4f/std::max(piece.size(),1.f));
 piece.pose.p=point+normal*reach;
 if(normal.z>Level&&(length(piece.speed)<Rest||piece.age>Restless)){
  piece.resting=true;
  piece.ground=point;
  piece.up=normal;
 }
 return into;
}
}
