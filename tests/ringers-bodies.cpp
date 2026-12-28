#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <memory>
#include <string>
#include <map>
#include "../dead-ringers/cord.hpp"
// Everybody on the roster in a boxing match, on their own real skeleton but without the game. tests/ringers_bodies.py
// reads the skeletons from the player's own archives and hands them over; nothing of them is kept.
using namespace ringers;
static int bad=0;static void check(bool ok,const std::string& what){if(!ok){++bad;printf("FAIL %s\n",what.c_str());}}
// As much of a game node as the adapter touches, at the same places.
struct Node {char raw[0xB0]{};std::string name;std::vector<Node*> children;std::vector<void*> list;};
static void* __fastcall isNode(void* n,void*){return n;}
static void __fastcall refresh(void* n,void*,const void*,unsigned){
 auto& w=scene::field<scene::Transform>(n,0x68);const auto& l=scene::local(n);
 if(auto p=scene::parent(n)){const auto b=scene::world(p);w.p=b.p+scene::rotate(b,l.p)*b.scale;w.scale=b.scale*l.scale;auto m=mul(rotation(b),rotation(l));memcpy(w.r,m.a,sizeof w.r);}else w=l;
 eachChild(n,[](void* c){refresh(c,nullptr,nullptr,0);});
}
static void* table[64]{};
struct Skeleton {
 std::vector<std::unique_ptr<Node>> nodes;
 void add(const std::string& name,int parent,const scene::Transform& t){
  nodes.push_back(std::make_unique<Node>());auto& n=*nodes.back();n.name=name;scene::field<void*>(n.raw,0)=table;scene::local(n.raw)=t;if(parent>=0){nodes[parent]->children.push_back(&n);scene::field<void*>(n.raw,0x18)=nodes[parent]->raw;}
 }
 void finish(){for(auto& p:nodes){auto& n=*p;scene::field<const char*>(n.raw,8)=n.name.c_str();n.list.clear();for(auto c:n.children)n.list.push_back(c->raw);scene::field<void**>(n.raw,0xA0)=n.list.data();scene::field<unsigned short>(n.raw,0xA6)=(unsigned short)n.list.size();}scene::update(root());}
 void* root(){return nodes[0]->raw;}
};
struct Boxer {const Contender* who;Skeleton bones;Puppet puppet;Fighter f;Shape s;Bot bot;float fit=1;};
static std::map<std::string,std::string> given;
static bool ready(Boxer& b,const Contender& c){
 b.who=&c;std::istringstream in(given[c.text]);std::string line;while(std::getline(in,line)){std::istringstream w(line);std::string name;std::getline(w,name,'\t');int parent;scene::Transform t;w>>parent>>t.p.x>>t.p.y>>t.p.z;for(auto& r:t.r)for(float& v:r)w>>v;w>>t.scale;b.bones.add(name,parent,t);}
 if(b.bones.nodes.empty())return false;b.bones.finish();if(!b.puppet.capture(b.bones.root(),0,*c.body))return false;
 if(c.tall){b.fit=c.tall/b.puppet.high;scene::local(b.bones.root()).scale*=b.fit;scene::update(b.bones.root());if(!b.puppet.capture(b.bones.root(),0,*c.body))return false;}
 b.puppet.fit(b.f);b.bot.style=c.body->style;return true;
}
static void draw(FILE* out,const char* tag,Boxer& b){
 fprintf(out,"%s\t%s",tag,b.who->text);std::map<void*,int> at;int n=0;
 for(auto& p:b.bones.nodes){at[p->raw]=n++;auto v=scene::world(p->raw).p;auto q=scene::parent(p->raw);fprintf(out,"\t%.1f %.1f %.1f %d",v.x,v.y,v.z,q?at[q]:-1);}
 auto& s=b.s;for(auto v:{s.head,s.neck,s.hips,s.wrist[0],s.wrist[1],s.elbow[0],s.elbow[1],Puppet::plug(s,b.f.look),Vec{s.size,s.face,0}})fprintf(out,"\t%.1f %.1f %.1f -9",v.x,v.y,v.z);fprintf(out,"\n");
}
int main(int argc,char** argv){
 table[3]=reinterpret_cast<void*>(&isNode);table[0xA4/4]=reinterpret_cast<void*>(&refresh);if(argc<3)return 2;
 {std::ifstream in(argv[1]);std::string line,who;while(std::getline(in,line)){if(line.rfind("== ",0)==0)who=line.substr(3);else given[who]+=line+"\n";}}
 FILE* out=nullptr;fopen_s(&out,argv[2],"w");if(!out)return 2;
 constexpr int Bouts=8;float everything=0;int lasted=0;
 for(int i=0;i<=FirstPerson;i++){
  const auto& c=Roster[i];const std::string name=c.text;int landed[2]{},heads=0,wins=0,ended=0,met=0;float seconds=0,shortest=1e9f,feet=0;bool finite=true;std::unique_ptr<Boxer> a;
  for(int n=0;n<Bouts;n++){
   a=std::make_unique<Boxer>();auto b=std::make_unique<Boxer>();if(!ready(*a,c)){check(false,name+": no usable body");break;}if(!ready(*b,Roster[(i+1+n*5)%(FirstPerson+1)]))continue;++met;
   a->f.pos=Ring.out({0,-45,0});b->f.pos=Ring.out({0,45,0});a->f.corner=-1;b->f.corner=1;a->f.look=Ring;b->f.look={-Ring.x,-Ring.y};a->bot.seed=i*77+n*991+5;b->bot.seed=i*31+n*577+9;a->bot.wait=b->bot.wait=.8f;a->bot.skill=b->bot.skill=.6f;
   float time=0;const float dt=1/60.f;bool shown=n>0,showed=n>0;
   while(time<240&&!a->f.out&&!b->f.out){
    a->bot.think(a->f,b->f,a->puppet.arm,dt);b->bot.think(b->f,a->f,b->puppet.arm,dt);walk(a->f,b->f,dt);walk(b->f,a->f,dt);
    for(auto p:{a.get(),b.get()}){const Vec at=Ring.in(p->f.pos),look=Ring.in({p->f.look.x,p->f.look.y,0});check(at.y*p->f.corner>0&&std::abs(at.x)<=Track+.01f&&-look.y*p->f.corner>.8f,"everybody keeps to their own end and faces the other");}
    for(auto p:{a.get(),b.get()}){check(p->puppet.pose(p->bones.root(),p->f,p->s,nullptr,{},time),std::string(p->who->text)+": lost its bones");remember(p->f,p->s.knuckles(0),p->s.knuckles(1),p->s);}
    for(int k=0;k<a->puppet.legCount;k++){auto& l=a->puppet.legs[k];feet=std::max(feet,a->puppet.at(l.chain.joint[l.chain.count-1]).z-l.home.z);}
    finite=finite&&std::isfinite(a->s.head.x+a->s.wrist[0].z+a->s.wrist[1].y);
    for(int h=0;h<2;h++){auto r=strike(a->f,b->f,b->s,h,dt);if(r.hit!=Hit::None){++landed[0];heads+=r.finish&&r.part==Head;}r=strike(b->f,a->f,a->s,h,dt);if(r.hit!=Hit::None)++landed[1];}
    time+=dt;if(!shown&&time>.7f){draw(out,"guard",*a);shown=true;}if(!showed&&a->bot.move==Bot::Show&&a->bot.t>.32f){draw(out,"show",*a);showed=true;}
   }
   if(!a->f.out&&!b->f.out)printf("     nobody wins against %s: %.0f %.0f and %.0f %.0f left\n",b->who->text,a->f.health[0],a->f.health[1],b->f.health[0],b->f.health[1]);
   ended+=a->f.out||b->f.out;wins+=b->f.out;seconds+=time;shortest=std::min(shortest,time);
  }
  if(!met)continue;everything+=seconds;lasted+=met;
  for(int k=0;k<40;k++){celebrate(a->f,a->puppet.arm,k/60.f,1/60.f);a->puppet.pose(a->bones.root(),a->f,a->s,nullptr,{},k/60.f);}draw(out,"cheer",*a);
  printf("%-22s fit %5.2f hips %3.0f shoulders %3.0f ahead %3.0f arm %3.0f legs %d size %.2f | won %d of %d, %3.0f s on average, shortest %3.0f, landed %3d, took %3d, heads %d\n",c.text,a->fit,a->puppet.hip,a->puppet.high,a->puppet.deep,a->puppet.arm,a->puppet.legCount,a->puppet.size,wins,met,seconds/met,shortest,landed[0],landed[1],heads);
  check(finite,name+": came apart");check(landed[0]>met*4,name+": cannot hit anybody");check(landed[1]>met*4,name+": cannot be hit");check(ended==met,name+": never ends");check(feet<30,name+": feet leave the ground");
 }
 printf("%.0f s on average over %d bouts\n",everything/std::max(1,lasted),lasted);
 // Nobody can stand where the other one cannot reach: over half a minute both of them land something, whoever they are.
 int quietest=1000;
 for(int i=0;i<FirstPerson;i++)for(int j=i%3;j<FirstPerson;j+=3){
  auto a=std::make_unique<Boxer>(),b=std::make_unique<Boxer>();if(!ready(*a,Roster[i])||!ready(*b,Roster[j]))continue;int hits[2]{};
  a->f.pos=Ring.out({0,-45,0});b->f.pos=Ring.out({0,45,0});a->bot.seed=i*991+5;b->bot.seed=j*577+9;a->bot.skill=.85f;a->bot.style=Roster[i].body->style;b->bot.style=Roster[j].body->style;
  for(int n=0;n<900;n++){
   constexpr float dt=1/30.f;for(auto p:{a.get(),b.get()}){p->f.health[0]=p->f.health[1]=500;p->f.age=0;}
   a->bot.think(a->f,b->f,a->puppet.arm,dt);b->bot.think(b->f,a->f,b->puppet.arm,dt);walk(a->f,b->f,dt);walk(b->f,a->f,dt);
   for(auto p:{a.get(),b.get()}){p->puppet.pose(p->bones.root(),p->f,p->s,nullptr,{},n*dt);remember(p->f,p->s.knuckles(0),p->s.knuckles(1),p->s);}
   for(int h=0;h<2;h++){hits[0]+=strike(a->f,b->f,b->s,h,dt).hit!=Hit::None;hits[1]+=strike(b->f,a->f,a->s,h,dt).hit!=Hit::None;}
  }
  const int fewest=std::min(hits[0],hits[1]);quietest=std::min(quietest,fewest);check(fewest>=2,std::string(Roster[i].text)+" and "+Roster[j].text+": one of them cannot reach the other");
 }
 printf("half a minute of anybody against anybody: at least %d blows from each\n",quietest);
 // The cord starts at the cage, ends at the tanks, has no gaps, and springs back to the cage when it is pulled.
 Skeleton cord;scene::Transform t{{{1,0,0},{0,1,0},{0,0,1}},{},1};cord.add("cord",-1,t);for(int i=0;i<Cord::Turns+1+Cord::Sparks;i++)cord.add("piece",0,t);cord.finish();
 Cord line;const Vec from{-40,-195,235};auto piece=[&](int i){return scene::world(cord.nodes[1+i]->raw);};auto put=[&](const Vec* plug){line.hang(cord.root(),from,plug,0,1,1/60.f);};
 for(int i=0;i<300;i++){const Vec plug{60*std::sin(i*.05f),-60,110};if(i%40==0)line.punch();put(&plug);}
 check(distance(piece(0).p,from)<1&&distance(piece(Cord::Turns).p,{60*std::sin(299*.05f),-60,110})<1,"a cord joins cage and fighter");
 for(int i=0;i<Cord::Turns;i++){const auto w=piece(i);const Vec end=w.p+Vec{w.r[0][0],w.r[1][0],w.r[2][0]}*Cord::Pitch;check(distance(end,piece(i+1).p)<.1f,"a cord has no gaps");}
 for(int i=0;i<600;i++){put(nullptr);for(int k=0;k<=Cord::Turns;k++)check(piece(k).p.z>=1,"a cord stays out of the sand");}
 check(distance(piece(Cord::Turns).p,from-Vec{0,0,Cord::Rest*.66f})<4,"a loose cord hangs from its cage");
 fclose(out);printf(bad?"%d FAILED\n":"all fine\n",bad);return bad!=0;
}
