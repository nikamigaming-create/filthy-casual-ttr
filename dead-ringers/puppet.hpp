#pragma once
#include "bodies.hpp"
#include "../vehicle-vr/knee_steering.hpp"
// Drives a living creature's skeleton from a Fighter. Presentation only: the game keeps its own idea of where they
// stand, and Dead Ringers sets that now and then so that a body falls where it was seen. Nothing here is kept
// between frames but the pose they rested in, and what was measured from it.
namespace ringers {
using knee_steering::Mat;using knee_steering::orient;using knee_steering::align;using knee_steering::rotation;
using mounted_frame::mul;using mounted_frame::transpose;
inline Mat turn(Vec axis,float degrees){
 axis=unit(axis,{0,0,1});float a=degrees*.0174533f,c=std::cos(a),s=std::sin(a),q[]={axis.x,axis.y,axis.z};Mat m{};
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)m.a[i][j]=(i==j?c:0)+(1-c)*q[i]*q[j];
 m.a[0][1]-=axis.z*s;m.a[0][2]+=axis.y*s;m.a[1][0]+=axis.z*s;m.a[1][2]-=axis.x*s;m.a[2][0]-=axis.y*s;m.a[2][1]+=axis.x*s;return m;
}
inline Mat basis(Facing f){return {{{f.y,f.x,0},{-f.x,f.y,0},{0,0,1}}};}
inline Mat columns(Vec x,Vec y,Vec z){return {{{x.x,y.x,z.x},{x.y,y.y,z.y},{x.z,y.z,z.z}}};}
// Along x, with z as near to up as it can be.
inline Mat along(Vec x,Vec up={0,0,1}){x=unit(x);Vec y=unit(cross(up,x),{1,0,0});return columns(x,y,cross(x,y));}
inline scene::Transform placed(Mat m,Vec p,float scale){scene::Transform t;memcpy(t.r,m.a,sizeof t.r);t.p=p;t.scale=scale;return t;}
template<class F> void eachChild(void* node,F&& f){
 if(!node||!reinterpret_cast<void*(__thiscall*)(void*)>(scene::field<void**>(node,0)[3])(node))return;
 const auto count=scene::field<unsigned short>(node,0xA6);const auto children=scene::field<void**>(node,0xA0);if(count>4096||!children)return;
 for(unsigned i=0;i<count;i++)if(children[i])f(children[i]);
}
constexpr int Links=16;
// A chain of bones from a shoulder to a wrist, or a hip to an ankle. However many joints it has, it bends like an arm:
// straight to an elbow half way along, and straight on from there. Lengths never change.
struct Chain {int joint[Links]{};int count=0;explicit operator bool()const{return count>1;}};
inline void reach(void* const* n,int count,Vec goal,Vec pole){
 if(count<2)return;Vec at[Links];float whole=0;for(int i=0;i<count;i++){at[i]=scene::world(n[i]).p;if(i)whole+=distance(at[i],at[i-1]);}if(!(whole>2))return;
 int elbow=1;float u=distance(at[0],at[1]);while(elbow<count-2&&u+distance(at[elbow],at[elbow+1])<=whole*.55f){u+=distance(at[elbow],at[elbow+1]);++elbow;}
 const float v=whole-u;const Vec axis=unit(goal-at[0]);Vec mid=goal;
 if(count>2){
  const Vec bend=unit(pole-axis*dot(pole,axis),cross(axis,{1,0,0}));const float d=std::clamp(distance(goal,at[0]),std::abs(u-v)+.02f*whole,whole*.995f),part=(u*u+d*d-v*v)/(2*d);
  mid=at[0]+axis*part+bend*std::sqrt(std::max(0.f,u*u-part*part));goal=at[0]+axis*d;
 }
 for(int i=0;i+1<count;i++){const auto w=scene::world(n[i]);orient(n[i],mul(align(scene::world(n[i+1]).p-w.p,i<elbow?mid-at[0]:goal-mid),rotation(w)));}
}
struct Puppet {
 struct Joint {char name[32];scene::Transform local;signed char loose;};   // loose: 1 swings, 2 and -2 are wings
 struct Leg {Chain chain;Vec home,knee;Mat sole;int step;};
 enum Worn {GloveL,GloveR,Pack,Spine,SpringL,SpringR,PadL,PadR,WornCount};
 static constexpr int Most=200;
 const Body* body=nullptr;Joint joints[Most];void* node[Most]{};void* worn[WornCount]{};int count=0;
 int pivot=-1,bend[3]{-1,-1,-1},neck=-1,head[2]{-1,-1};Chain arms[2];Leg legs[6];int legCount=0;
 Mat rest{},gaze[2]{};Vec hipsAt{};float hip=66,arm=40,scale=1,rear=0,size=1,high=100,deep=0;bool ready=false;void* rig=nullptr;
 void forget(){count=legCount=0;ready=false;rig=nullptr;}
 static const char* wornName(int i){static const char* n[]={"FCDR_GloveL","FCDR_GloveR","FCDR_Pack","FCDR_Spine","FCDR_SpringL","FCDR_SpringR","FCDR_PadL","FCDR_PadR"};return n[i];}
 // One walk over the skeleton, bones only, always in the same order. The game may add bones of its own; those are passed over.
 bool gather(void* root){
  int at=0;for(auto& w:worn)w=nullptr;
  auto walk=[&](auto&& self,void* n,int depth)->void{
   if(depth>48)return;const char* name=scene::name(n);
   if(!strncmp(name,"FCDR_",5)){for(int i=0;i<WornCount;i++)if(!strcmp(name,wornName(i)))worn[i]=n;return;}
   if(at<count&&!strcmp(joints[at].name,name))node[at++]=n;
   eachChild(n,[&](void* c){self(self,c,depth+1);});
  };
  if(auto trunk=scene::find(root,"Bip01 NonAccum"))walk(walk,trunk,0);return at==count;
 }
 int index(const char* pattern,const char* side="")const{
  if(!pattern)return -1;char wanted[40];int n=0;for(auto c=pattern;*c&&n<30;c++)if(*c=='#')for(auto s=side;*s&&n<30;s++)wanted[n++]=*s;else wanted[n++]=*c;wanted[n]=0;
  for(int i=0;i<count;i++)if(!strcmp(joints[i].name,wanted))return i;return -1;
 }
 Chain chain(Limb l,const char* side)const{
  Chain c;const int from=index(l.from,side),to=index(l.to,side);if(from<0||to<0)return c;int path[Links]{},n=0;
  for(void* p=node[to];p&&n<Links;p=scene::parent(p)){int i=0;while(i<count&&node[i]!=p)i++;if(i==count)return c;path[n++]=i;if(i==from){c.count=n;for(int k=0;k<n;k++)c.joint[k]=path[n-1-k];return c;}}
  return c;
 }
 Vec at(int i)const{return scene::world(node[i]).p;}
 static signed char looseness(const char* n,const char* flaps){
  if(strstr(n,"Wing")||(flaps&&strstr(n,flaps)))return strstr(n,"Left")||strstr(n," L")?-2:2;
  for(auto word:{"Tail","Ponytail","Antenna","Ear","Fin0","Fin1","Fin2","Gullet","Front","tail"})if(strstr(n,word)&&!strstr(n,"Finger")&&!strstr(n,"Leg"))return 1;return 0;
 }
 // Measures a creature as it stands. ``ground``: the height of what it stands on.
 bool capture(void* root,float ground,const Body& of){
  forget();body=&of;auto trunk=scene::find(root,"Bip01 NonAccum");if(!trunk)return false;
  auto list=[&](auto&& self,void* n,int depth)->void{
   if(depth>48||count>=Most)return;const char* name=scene::name(n);if(!strncmp(name,"FCDR_",5))return;
   if(strlen(name)<32&&(!strncmp(name,"Bip",3)||!strncmp(name,"Bone",4)||!strncmp(name," Bip",4))){auto& j=joints[count];strcpy_s(j.name,name);j.local=scene::local(n);j.loose=looseness(name,of.flaps);node[count++]=n;}
   eachChild(n,[&](void* c){self(self,c,depth+1);});
  };
  list(list,trunk,0);
  pivot=index(of.pivot);neck=index(of.neck);if(pivot<0)return false;
  for(int i=0;i<3;i++)bend[i]=index(of.bend[i]);for(int i=0;i<2;i++){head[i]=index(of.head[i]);arms[i]=chain(of.arm,of.side[i]);}
  if(of.arm.from&&!(arms[0]&&arms[1]))return false;
  // Shoulders tell which way a body faces better than the game does: people stand askew. The rest look where the game says.
  const Vec hips=at(pivot);Facing now;
  if(arms[0]){Vec across=at(arms[1].joint[0])-at(arms[0].joint[0]);across.z=0;if(length(across)<1)return false;across=unit(across);now={-across.y,across.x};}
  else{const auto r=scene::world(root);Vec ahead=unit({r.r[0][1],r.r[1][1],0});now={ahead.x,ahead.y};}
  const Mat inward=transpose(basis(now));const auto own=[&](Vec v){return now.in(v);};
  const auto t=scene::world(trunk);rest=mul(inward,rotation(t));scale=t.scale;
  for(int i=0;i<2;i++)if(head[i]>=0)gaze[i]=mul(inward,rotation(scene::world(node[head[i]])));
  // What it stands on, and where that is from the middle of it all.
  for(const auto& l:of.leg)for(int i=0;i<2;i++)if(l.from){
   auto c=chain(l,of.side[i]);if(!c)return false;const Vec top=at(c.joint[0]),sole=at(c.joint[c.count-1]),mid=at(c.joint[c.count/2]);
   const Vec line=unit(sole-top);Vec knee=own(mid-top-line*dot(mid-top,line));if(length(knee)<1.5f)knee={i?.3f:-.3f,1,.1f};
   legs[legCount]={c,own(sole-Vec{0,0,ground}),unit(knee),mul(inward,rotation(scene::world(node[c.joint[c.count-1]]))),(i+legCount/2)%2};++legCount;
  }
  Vec middle=own(hips);if(legCount){middle={};for(int i=0;i<legCount;i++)middle=middle+legs[i].home*(1.f/legCount);}
  middle.z=0;for(int i=0;i<legCount;i++)legs[i].home=legs[i].home-middle;
  hipsAt=own(hips)-middle;hipsAt.z=0;if(of.stance>0&&legCount==2)hipsAt.y=0;hip=of.hover>0?of.hover:hips.z-ground;
  // Up on the hind legs, if that is what it takes.
  Vec chest=arms[0]?(at(arms[0].joint[0])+at(arms[1].joint[0]))*.5f:hips;const Vec back=own(chest-hips);const float tall=std::hypot(back.y,back.z),angle=std::atan2(back.z,back.y);
  rear=of.stance>0&&tall>1?of.stance-angle*57.29578f:0;const float stands=angle+rear*.0174533f;
  high=hip+tall*std::sin(stands);deep=std::max(0.f,hipsAt.y+tall*std::cos(stands));
  if(arms[0]){arm=0;for(int i=1;i<arms[1].count;i++)arm+=distance(at(arms[1].joint[i]),at(arms[1].joint[i-1]));}else arm=44;
  arm=std::min(arm,64.f);          // Longer arms than that fight folded up.
  size=of.girth*std::clamp(high/100,.6f,1.5f);
  if(!(hip>2&&hip<600&&high>4&&arm>2)){forget();return false;}
  rig=root;return ready=true;
 }
 // Where a fighter of this build plants its feet. Two feet stand like a boxer's, one ahead of the other.
 void fit(Fighter& f)const{
  if(body->gloves)for(float& h:f.health)h*=2.4f;      // creatures take more knocking down than people
  f.reach=arm;f.room=std::min(26*size,arm*.75f)+deep*.8f;for(int i=0;i<2;i++)f.stance[i]=legCount==2?Vec{legs[i].home.x*1.1f,(i?-.17f:.18f)*std::min(hip,80.f),0}:Vec{};
 }
 // Close a person's hand. The knuckles give the hinge and the thumb tells which side the palm is on. Fingers start from
 // the resting pose every time, so it does not matter how often this runs.
 void fist(void* hand,int i)const{
  if(!hand)return;char text[28];void* n[5][3]{};static const char* end[]={"","1","2"};
  for(int k=0;k<5;k++)for(int d=0;d<3;d++){
   if(k)sprintf_s(text,"Bip01 %c Finger%d%s",i?'R':'L',k,end[d]);else sprintf_s(text,"Bip01 %c Thumb1%s",i?'R':'L',end[d]);
   if(!(n[k][d]=scene::find(hand,text)))return;for(int j=0;j<count;j++)if(!strcmp(joints[j].name,text))memcpy(scene::local(n[k][d]).r,joints[j].local.r,sizeof joints[j].local.r);
  }
  scene::update(hand);auto at=[&](int k,int d){return scene::world(n[k][d]).p;};
  Vec across=unit(at(1,0)-at(4,0)),ahead=(at(1,1)+at(2,1)+at(3,1)+at(4,1)-at(1,0)-at(2,0)-at(3,0)-at(4,0));ahead=unit(ahead-across*dot(ahead,across));
  Vec palm=unit(cross(across,ahead));if(dot(palm,at(0,2)-(at(1,0)+at(4,0))*.5f)<0)palm=palm*-1.f;
  Vec hinge=unit(cross(ahead,palm));static const float curl[]={68,88,58};
  for(int k=1;k<5;k++)for(int d=0;d<3;d++)orient(n[k][d],mul(turn(hinge,curl[d]),rotation(scene::world(n[k][d]))));
  // The thumb comes over the first two fingers.
  for(int d=0;d<2;d++){Vec now=at(0,2)-at(0,d),to=(at(1,1)+at(2,1))*.5f+palm*1.2f-at(0,d);Vec h=cross(unit(now),unit(to));float a=std::asin(std::clamp(length(h),0.f,1.f))*57.29578f;if(a>1)orient(n[0][d],mul(turn(h,std::min(a,d?48.f:26.f)),rotation(scene::world(n[0][d]))));}
 }
 static void copyFingers(void* to,void* from,int i){
  char text[28];for(int k=0;k<5;k++)for(auto d:{"","1","2"}){if(k)sprintf_s(text,"Bip01 %c Finger%d%s",i?'R':'L',k,d);else sprintf_s(text,"Bip01 %c Thumb1%s",i?'R':'L',d);auto a=scene::find(to,text),b=scene::find(from,text);if(a&&b)memcpy(scene::local(a).r,scene::local(b).r,sizeof scene::local(a).r);}
 }
 // Tails, ears, feelers and wings. They lag behind whatever the body does.
 void wag(const Fighter& f,Vec right,Vec ahead,float time){
  for(int i=0,run=0;i<count;i++){
   const auto kind=joints[i].loose;if(!kind){run=0;continue;}++run;const auto w=rotation(scene::world(node[i]));
   if(kind==1)orient(node[i],mul(mul(turn({0,0,1},7*std::sin(time*7-run*.7f)+std::clamp(f.body.speed.x*.05f,-9.f,9.f)),turn(right,5*std::sin(time*9.3f-run*.5f)+std::clamp(f.body.speed.y*.05f,-9.f,9.f))),w));
   else orient(node[i],mul(turn(ahead,kind*17*std::sin(time*75)),w));
  }
 }
 // ``hands``: the pilot's own hands, to be copied down to the fingers. Nothing for the other pilot's fighter.
 bool pose(void* root,Fighter& f,Shape& out,void* const* hands,Facing pilot,float time,float pop=0){
  if(!ready||root!=rig||!gather(root))return false;
  for(int i=0;i<count;i++)scene::local(node[i])=joints[i].local;
  auto trunk=scene::find(root,"Bip01 NonAccum");const Mat face=basis(f.look);const Vec lean=f.lean+f.body.at,right=f.look.out({1,0,0}),ahead=f.look.out({0,1,0});
  // The left side of a person leads. Hips take some of the lean and all of the crouch.
  const Mat stood=mul(face,mul(turn({0,0,1},legCount==2&&!rear?-16.f:0.f),mul(turn({1,0,0},rear),rest)));
  const float crouch=std::clamp(f.lean.z,-24.f,2.f)*.75f*std::min(1.f,hip/66);const Vec hips=f.pos+Vec{0,0,hip-.045f*hip+crouch+f.hop+(body->hover?4*std::sin(time*3.7f):0)}+f.look.out(hipsAt+Vec{lean.x*.35f,lean.y*.30f,0});
  if(!scene::setWorld(trunk,placed(stood,hips,scale)))return false;
  if(node[pivot]!=trunk){auto t=scene::world(trunk);t.p=t.p+hips-at(pivot);scene::setWorld(trunk,t);}
  const float pitch=std::clamp(lean.y*1.35f+std::max(0.f,-f.lean.z)*.7f,-34.f,46.f),roll=std::clamp(lean.x*1.3f,-34.f,34.f),twist=std::clamp((f.hand[1].y-f.hand[0].y)*38/arm+f.body.at.x*1.5f,-38.f,38.f)+(legCount==2&&!rear?10.f:0.f);
  int backs=0;for(int b:bend)backs+=b>=0;
  for(int k=0;k<3;k++)if(bend[k]>=0)orient(node[bend[k]],mul(mul(turn({0,0,1},twist/backs+(k?0:f.whirl)),mul(turn(ahead,roll/backs),turn(right,-pitch/backs))),rotation(scene::world(node[bend[k]]))));
  if(neck>=0&&rear)orient(node[neck],mul(turn(right,-rear*.55f),rotation(scene::world(node[neck]))));
  wag(f,right,ahead,time);
  // Heads look at the other fighter whatever the body is doing, and are thrown about by what hits them.
  const float back=f.head.at.y-std::abs(f.head.at.z)*.7f;Vec crown{},root0=neck>=0?at(neck):at(pivot);int heads=0;
  for(int i=0;i<2;i++)if(head[i]>=0){
   const float nod=body->gloves?6*std::sin(time*8+i*2.4f):0;orient(node[head[i]],mul(mul(turn({0,0,1},f.head.at.x*1.1f+f.whirl),mul(turn(ahead,-roll*.4f+f.head.at.x*.5f),turn(right,nod-pitch*.15f-std::clamp(back,-65.f,40.f)))),mul(face,gaze[i])));
   if(pop>.01f){auto w=scene::world(node[head[i]]);const Vec up=unit(unit(w.p-root0)+Vec{i?.25f:0,0,1.5f});w.p=w.p+up*(pop*size);scene::setWorld(node[head[i]],w);}
   crown=crown+at(head[i]);++heads;
  }
  for(int i=0;i<legCount;i++){
   auto& l=legs[i];void* n[Links];for(int k=0;k<l.chain.count;k++)n[k]=node[l.chain.joint[k]];const auto& foot=f.foot[l.step];
   Vec goal=foot.on+f.look.out(legCount==2?Vec{0,0,l.home.z}:l.home)+Vec{0,0,f.pos.z+f.hop};reach(n,l.chain.count,goal,f.look.out(l.knee));
   orient(n[l.chain.count-1],mul(face,mul(turn({1,0,0},foot.t<1?-16.f:0.f),l.sole)));
  }
  const Vec up=unit(arms[0]?(at(arms[0].joint[0])+at(arms[1].joint[0]))*.5f-at(pivot):Vec{0,0,1});
  for(int i=0;i<2;i++){
   const float s=i?1.f:-1.f;if(!arms[0]){out.shoulder[i]=at(pivot)+f.look.out({s*11*size,4*size,0});continue;}out.shoulder[i]=at(arms[i].joint[0]);
  }
  const Vec chest=out.chest();
  for(int i=0;i<2;i++){
   const float s=i?1.f:-1.f;const Vec goal=chest+f.look.out(f.hand[i]);
   if(arms[i]){
    void* n[Links];const auto& c=arms[i];for(int k=0;k<c.count;k++)n[k]=node[c.joint[k]];reach(n,c.count,goal,f.look.out({s*.75f,-.35f,-1}));const auto hand=n[c.count-1];
    if(!body->gloves){if(hands&&hands[i]){orient(hand,mul(mul(face,transpose(basis(pilot))),rotation(scene::world(hands[i]))));copyFingers(hand,hands[i],i);}else fist(hand,i);scene::update(hand);}else{scene::local(hand).scale=.4f;scene::update(hand);}      // whatever is in there has to fit a boxing glove
    out.wrist[i]=scene::world(hand).p;out.elbow[i]=scene::world(n[c.count-2]).p;
    for(int k=c.count-2;k>0&&distance(out.elbow[i],out.wrist[i])<arm*.3f;k--)out.elbow[i]=scene::world(n[k]).p;
   }else{const Vec d=goal-out.shoulder[i];const float n=length(d);out.wrist[i]=out.shoulder[i]+d*(std::min(n,arm)/std::max(n,.01f));out.elbow[i]=mix(out.shoulder[i],out.wrist[i],.5f);}
  }
  out.size=size;out.face=body->face;out.guard=body->gloves?8.5f:6.2f;out.hips=at(pivot);
  // Nobody can say where a radscorpion's chin is. Between and a little over the claws will do.
  out.head=heads?crown*(1.f/heads)+Vec{0,0,3*size}:chest+Vec{0,0,9*size}+(arms[0]?Vec{}:ahead*(4*size));out.neck=neck>=0?at(neck):out.head-Vec{0,0,9*size};
  dress(f,out,up,ahead);return true;
 }
 // Gloves on the fists, plates on the shoulders, the tanks on the back, and what is left of a neck.
 void dress(const Fighter&,const Shape& s,Vec up,Vec ahead)const{
  for(int i=0;i<2;i++){
   const Vec way=unit(s.wrist[i]-s.elbow[i]);if(auto g=worn[GloveL+i])scene::setWorld(g,placed(along(way),s.wrist[i],size*1.3f));
   if(auto g=worn[SpringL+i]){auto m=along(s.wrist[i]-s.shoulder[i]);const float stretch=distance(s.wrist[i],s.shoulder[i])/40;for(auto& row:m.a){row[0]*=stretch;row[1]*=size;row[2]*=size;}scene::setWorld(g,placed(m,s.shoulder[i],1));}
  }
  for(int i=0;i<2;i++)if(auto p=worn[PadL+i])scene::setWorld(p,placed(along(unit(s.shoulder[i]-s.shoulder[1-i])*.7f+unit(s.elbow[i]-s.shoulder[i])*.4f,up),s.shoulder[i]+Vec{0,0,1.5f*size},size*.9f));
  if(auto p=worn[Pack])scene::setWorld(p,placed(packed(up,ahead),packAt(s,up,ahead),size));
  if(auto n=worn[Spine]){const Vec d=s.head-s.neck;scene::setWorld(n,placed(along(d),mix(s.neck,s.head,.35f),size*std::clamp(length(d)/16,1.f,2.2f)));}
 }
 // Standing up along the back, or on top of whoever has none.
 static Mat packed(Vec up,Vec ahead){if(up.z<.5f)up={0,0,1};const Vec x=unit(cross(ahead,up));return columns(x,cross(up,x),up);}
 static Vec packAt(const Shape& s,Vec up,Vec ahead){if(up.z<.5f)return s.hips+Vec{0,0,10*s.size};const Vec x=unit(cross(ahead,up));return s.chest()-cross(up,x)*(11*s.size)-up*(9*s.size);}
 static Vec plug(const Shape& s,Facing look){const Vec ahead=look.out({0,1,0}),up=unit(s.chest()-s.hips);return packAt(s,up,ahead)+(up.z<.5f?Vec{0,0,1}:up)*(17*s.size);}
};
}
