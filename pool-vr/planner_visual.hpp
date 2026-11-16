#pragma once
#include "adapter.hpp"
#include "planner.hpp"
namespace poolplan_visual {
inline char failure[256]="not loaded";inline void* root=nullptr;inline void* anchor=nullptr;inline void* edges[3][128]{};inline void* card=nullptr;inline void* markers[16]{};inline void* selected[16]{};inline void* labels[15]{};inline void* states[4]{};inline unsigned shown=0;inline bool placed=false;inline ULONGLONG retry=0;
inline void hideNode(void* n,bool hide){if(n){auto& f=scene::field<unsigned>(n,0x30);if(hide)f|=1;else f&=~1u;}}
inline void hide(){hideNode(root,true);shown=0;placed=false;}
inline void clear(){if(root){if(auto parent=scene::parent(root))reinterpret_cast<void(__thiscall*)(void*,void*)>(scene::field<void**>(parent,0)[0xE8/4])(parent,root);scene::release(root);}scene::release(anchor);root=anchor=card=nullptr;memset(edges,0,sizeof edges);shown=0;}
inline bool bind(void* table){
 if(anchor==table&&root)return true;clear();if(!table||GetTickCount64()<retry)return false;retry=GetTickCount64()+2000;
 root=pooladapter::loadOwnVisual("FilthyCasual\\pool-vats.nif");if(!root){strcpy_s(failure,pooladapter::ownVisualFailure);return false;}scene::retain(root);anchor=table;scene::retain(anchor);scene::moveParent(root,anchor);scene::update(root);
 const char* names[]={"cue","object","scratch"};for(int c=0;c<3;c++)for(int i=0;i<(c==1?128:64);i++){char n[48];sprintf_s(n,"FCP_%s_%d",names[c],i);edges[c][i]=scene::find(root,n);if(!edges[c][i]){sprintf_s(failure,"Missing %s under root %s",n,scene::name(root));clear();return false;}}
 card=scene::find(root,"FCP_Card");
 for(int i=0;i<16;i++){char n[64];sprintf_s(n,"FCP_Ball_%d",i);markers[i]=scene::find(root,n);sprintf_s(n,"FCP_Selected_%d",i);selected[i]=scene::find(root,n);if(i){sprintf_s(n,"FCP_Label_ball-%d",i);labels[i-1]=scene::find(root,n);}}
 const char* keys[]={"search","ready","no-route","planning"};for(int i=0;i<4;i++)states[i]=scene::find(root,(std::string("FCP_Label_")+keys[i]).c_str());
 hide();strcpy_s(failure,card?"ready":"Missing card");return card!=nullptr;
}
inline scene::Vec unit(scene::Vec v){float n=scene::distance(v,{});return n>1e-5f?v*(1/n):scene::Vec{};}
inline scene::Transform basis(scene::Vec x,scene::Vec y,scene::Vec z,scene::Vec p,float scale=1){return {{{x.x,y.x,z.x},{x.y,y.y,z.y},{x.z,y.z,z.z}},p,scale};}
inline void segment(void* node,scene::Vec a,scene::Vec b){if(!node)return;float n=scene::distance(a,b);if(n<.02f)return;auto x=unit(b-a);auto y=unit(scene::cross({0,0,1},x)),z=scene::cross(x,y);if(scene::setWorld(node,basis(x,y,z,a,n))){hideNode(node,false);++shown;}}
inline scene::Vec world(const scene::Transform& t,float yaw,poolplan::V p){float cs=std::cos(yaw),sn=std::sin(yaw);float x=-109.777778f+float(p.x)/4.5f,y=55.111111f-float(p.y)/4.5f;return {t.p.x+(x*cs+y*sn)*t.scale,t.p.y+(-x*sn+y*cs)*t.scale,t.p.z+26.f*t.scale};}
inline bool draw(void* table,const scene::Transform& t,float yaw,const poolplan::Result& result,scene::Vec eye,const poolplan::Table& balls,int target,int state){
 if(!bind(table))return false;hideNode(root,false);shown=0;for(auto& group:edges)for(auto n:group)hideNode(n,true);
 unsigned used[3]{};
 for(int ball=0;ball<16;ball++){
  int color=ball?1:result.pockets[0]>=0?2:0;auto& path=result.paths[ball];unsigned cap=color==1?128:64;
  for(size_t k=1;k<path.size()&&used[color]<cap;k++){
   auto a=world(t,yaw,path[k-1]),b=world(t,yaw,path[k]);float n=scene::distance(a,b);unsigned pieces=std::max(1u,unsigned(std::ceil(n/12.f)));auto d=(b-a)*(1.f/pieces);
   for(unsigned j=0;j<pieces&&used[color]<cap;j++)segment(edges[color][used[color]++],a+d*(float(j)+.04f),a+d*(float(j)+.96f));
  }
 }
 // Fixed beside the table, facing the user's current view; never blocks balls.
 auto centre=world(t,yaw,{500,250});auto toward=unit(eye-centre);toward.z=0;toward=unit(toward);
 auto point=centre-toward*90.f+scene::Vec{0,0,35};auto z=unit(eye-point),x=unit(scene::cross({0,0,1},z)),y=scene::cross(z,x);
 if(!placed&&scene::distance(x,{})>.9f)placed=scene::setWorld(card,basis(x,y,z,point,1.5f));
 auto panel=scene::world(card);for(int i=0;i<4;i++){hideNode(states[i],i!=state);if(i==state)scene::setWorld(states[i],basis({panel.r[0][0],panel.r[1][0],panel.r[2][0]},{panel.r[0][1],panel.r[1][1],panel.r[2][1]},{panel.r[0][2],panel.r[1][2],panel.r[2][2]},panel.p+scene::rotate(panel,{0,14.f,0}),1.4f));}
 for(auto n:labels)hideNode(n,true);
 for(int i=0;i<16;i++){
  hideNode(markers[i],!balls[i].live||i==0);hideNode(selected[i],!balls[i].live||target!=i);if(!balls[i].live||i==0)continue;
  auto p=world(t,yaw,balls[i].p)+scene::Vec{0,0,1.566667f* t.scale};auto bz=unit(eye-p),bx=unit(scene::cross({0,0,1},bz)),by=scene::cross(bz,bx);
  // Move brackets just toward the eye so the real ball remains visible inside.
  p=p+bz*(3.f*t.scale);auto pose=basis(bx,by,bz,p,t.scale);
  scene::setWorld(markers[i],pose);scene::setWorld(selected[i],pose);++shown;
  if(target==i&&labels[i-1]){hideNode(labels[i-1],false);pose.p=pose.p+by*(7.f*t.scale);pose.scale=.8f*t.scale;scene::setWorld(labels[i-1],pose);}
 }
 // Publish aggregate bounds after moving children; stale bounds can cull the panel.
 scene::update(root);return shown>0;
}
}
