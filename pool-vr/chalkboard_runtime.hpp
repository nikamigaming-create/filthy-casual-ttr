#pragma once
#include "chalkboard.hpp"
#include "guests/slate.hpp"
#include "equipment_adapter.hpp"
namespace pool_chalkboard {
constexpr unsigned Count=chalkboard::Players*chalkboard::Limit+chalkboard::ManualLimit;
inline chalkboard::Board board[3];
inline unsigned guestPage=0;
inline bool guestActive=false,guestRobot=false,guestLabel=false;
inline unsigned page=0,painted=0;inline void* anchor=nullptr;
inline void* segments[Count]{},*names[4]{};
inline bool available=false;inline ULONGLONG retry=0;
struct Tip {
 bool valid=false;
 unsigned source=0;
 float end=0,untilNext=chalkboard::BrushStep;
 ULONGLONG time=0;
 chalkboard::P previous{};
 chalkboard::TipPoint raw{};
};
inline Tip tips[2]{};
inline void resetScene(){scene::release(anchor);anchor=nullptr;available=false;painted=0;retry=0;for(auto& t:tips)t={};}
inline void reset(){resetScene();page=guestPage=0;guestActive=false;for(auto& b:board)b={};}
inline void select(unsigned mode){
 if(mode!=2&&mode!=4)return;
 unsigned p=mode==2?0:guestActive?2:1;
 if(page!=p){page=p;painted=0;for(auto& tip:tips)tip={};}
}
inline void guestRack(unsigned mode,bool robot){
 guestPage=mode;guestActive=true;
 board[2]={};guestRobot=robot;guestLabel=false;
 painted=0;select(4);
}
inline void scored(unsigned mode,unsigned winner){if((mode==2||mode==4)&&winner<2){select(mode);board[page].score(winner);}}
inline bool bind(void* root){
 if(!root)return false;
 if(root==anchor&&available)return true;
 if(GetTickCount64()<retry)return false;
 resetScene();retry=GetTickCount64()+1000;
 scene::retain(root);anchor=root;
 for(unsigned i=0;i<Count;i++){char key[48];sprintf_s(key,i<chalkboard::Players*chalkboard::Limit?"FC_Chalk_%03u":"FC_Brush_%03u",i);segments[i]=scene::find(root,key);if(!segments[i])return false;}
 const char* keys[]={"FC_Label_You","FC_Label_Sunny","FC_Label_P1","FC_Label_P2"};
 for(unsigned i=0;i<4;i++){names[i]=scene::find(root,keys[i]);if(!names[i])return false;}
 available=true;return true;
}
inline void hide(void* p,bool h){auto& f=scene::field<unsigned>(p,0x30);if(h)f|=1;else f&=~1u;}
inline scene::Vec slate(float x,float y,float depth=0){return {-depth,-x,y};}
inline void redraw(){
 auto& b=board[page];if(!available||painted==b.serial)return;
 auto title=scene::find(anchor,"FCEP_SaloonNames");
 guestLabel=false;
 if(title){
  auto idx=saloon_slate::choice(guestPage,guestRobot);
  for(unsigned i=0;i<saloon_slate::count;++i){
   if(auto n=scene::find(title,saloon_slate::names[i])){
    bool draw=page==2&&i==idx;
    hide(n,!draw);guestLabel|=draw;
   }
  }
 }
 for(unsigned i=0;i<4;i++){
  bool visible=page==2?i/2==1:i/2==page;
  if(guestLabel)visible=i==(guestPage==15?1u:0u);
  hide(names[i],!visible);
 }
 const auto boardPose=scene::world(anchor);
 for(unsigned i=0;i<Count;i++){
  const auto& m=b.marks[i];auto n=segments[i];
  if(!m.visible){hide(n,true);continue;}
  const float length=chalkboard::distance(m.a,m.b);
  const bool freehand=i>=chalkboard::Players*chalkboard::Limit;
  const auto offset=slate(m.a.x,m.a.y,freehand?1.93f:1.72f);
  const auto origin=boardPose.p+scene::rotate(boardPose,offset)*boardPose.scale;
  if(freehand){
   auto pose=boardPose;pose.p=origin;pose.scale*=chalkboard::BrushRadius;
   hide(n,false);scene::setWorld(n,pose);continue;
  }
  const auto x=scene::rotate(boardPose,slate((m.b.x-m.a.x)/length,(m.b.y-m.a.y)/length));
  const auto y=scene::rotate(boardPose,slate(-(m.b.y-m.a.y)/length,(m.b.x-m.a.x)/length));
  const auto z=scene::cross(x,y);
  hide(n,false);
  scene::setWorld(n,{{{x.x,y.x,z.x},{x.y,y.y,z.y},{x.z,y.z,z.z}},origin,length*boardPose.scale});
 }
 scene::update(anchor);painted=b.serial;
}
inline void tick(void* boardRoot,void* playerRoot,unsigned chalk,unsigned eraser,bool gameplay){
 if(!boardRoot||!playerRoot){if(anchor)resetScene();return;}
 if(scene::distance(scene::world(boardRoot).p,scene::world(playerRoot).p)>500.f){for(auto& t:tips)t={};return;}
 if(!bind(boardRoot))return;
 if(!gameplay||scene::distance(scene::world(boardRoot).p,scene::world(playerRoot).p)>144.f){for(auto& t:tips)t={};redraw();return;}
 auto ss=pool_equipment::snapshot();const auto base=scene::world(boardRoot);
 if(!ss.available||!std::isfinite(base.scale)||base.scale<=.001f){for(auto& tip:tips)tip={};return;}
 for(unsigned h=0;h<2;h++){
  const auto slot=pool_equipment::forHand(ss,h);auto& tip=tips[h];
  const bool wiping=slot&&eraser&&slot->baseID==eraser;
  const bool writing=slot&&chalk&&slot->baseID==chalk;
  if(!slot||!slot->poseValid||(!wiping&&!writing)){tip={};continue;}
  // Both ends of the wrapped white chalk are exposed. The eraser only
  // works felt-first; the wood grip side cannot remove a mark.
  const auto axis=scene::inverseRotate(base,scene::rotate(slot->pose,{0,0,1}));
  const auto center=scene::inverseRotate(base,slot->pose.p-base.p)*(1.f/base.scale);
  const float length=(wiping?1.45f:1.55f)*slot->pose.scale/base.scale;
  const float tipDist=axis.x*length;
  const float distanceToFace=center.x+1.56f;
  const bool nearNegative=std::abs(distanceToFace-tipDist)<std::abs(distanceToFace+tipDist);
  const float end=(wiping||nearNegative)?-1.f:1.f;
  const auto point=center+axis*(end*length);
  if(wiping&&axis.x*end<.52f){tip={};continue;}
  const auto now=GetTickCount64();
  if(tip.source!=slot->refID||tip.end!=end||now-tip.time>100){tip={};tip.source=slot->refID;tip.end=end;}
  const chalkboard::TipPoint raw{{-point.y,point.z},point.x+1.56f};
  chalkboard::P p{};
  const bool touched=chalkboard::contact(raw,tip.time?&tip.raw:nullptr,wiping?1.8f:1.3f,p);
  tip.time=now;tip.raw=raw;
  if(!touched||std::abs(p.x)>56.f||std::abs(p.y)>33.f){tip.valid=false;continue;}
  if(wiping){
   const float d=tip.valid?chalkboard::distance(tip.previous,p):0.f;
   const unsigned steps=d>20.f?1u:std::max(1u,unsigned(std::ceil(d/2.f)));
   for(unsigned i=1;i<=steps;i++){const float t=float(i)/steps;
    board[page].erase(tip.valid?chalkboard::P{tip.previous.x+(p.x-tip.previous.x)*t,tip.previous.y+(p.y-tip.previous.y)*t}:p,4.6f);
   }
  }else if(tip.valid){
   board[page].trace(tip.previous,p,tip.untilNext);
  }else{
   board[page].dab(p);tip.untilNext=chalkboard::BrushStep;
  }
  tip.previous=p;tip.valid=true;
 }
 redraw();
}
}
