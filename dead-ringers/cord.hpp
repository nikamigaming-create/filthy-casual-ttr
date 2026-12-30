#pragma once
#include "puppet.hpp"
// What joins a pilot to a fighter: a coiled cable from the roof of the cage to the tanks on the fighter's back. It
// stretches and thins, sways behind whoever wears it, and passes every punch down the line as a bulge. Pulled out, it
// springs back and dangles from the cage. The model is one turn of the coil many times over, the plug, and the sparks.
namespace ringers {
struct Cord {
 static constexpr int Turns=34,Sparks=6,Pulses=3;
 static constexpr float Pitch=9,Rest=190;      // arena.py makes a turn this long; Rest is all of it, slack
 Spring sway;Vec tip{},tipSpeed{},lastTip{};float join=0,next=0,quiet=0,at[Sparks]{},roll[Sparks]{},pulse[Pulses]={2,2,2};bool seen=false;unsigned seed=11;
 float chance(){seed=seed*1664525u+1013904223u;return float(seed>>8)/16777216.f;}
 // A punch, on its way from the pilot to the fighter.
 void punch(){if(quiet>0)return;quiet=.22f;for(float& p:pulse)if(p>1.2f){p=0;return;}}
 static float stretch(float span){return std::max(.62f,span/Rest);}
 // Coils flatten as the cable is drawn out, and never vanish.
 static float width(float span){return std::clamp(1/(.55f+.45f*stretch(span)),.45f,1.15f);}
 // u runs from the cage, 0, to the plug, 1. It leaves the cage downwards.
 Vec point(Vec from,float u)const{
  const float slack=std::max(0.f,1.25f-stretch(distance(from,tip))),hang=4*u*(1-u);
  return mix(from,tip,u)+sway.at*hang-Vec{0,0,(9+70*slack)*hang};
 }
 // ``plug``: where the cable goes in, or nothing if nobody is wearing it. ``live``: how much it crackles.
 void hang(void* model,Vec from,const Vec* plug,float floor,float live,float dt){
  if(!model)return;const Vec idle=from-Vec{0,0,Rest*.66f};if(!seen){tip=lastTip=idle;seen=true;}
  move(idle,plug,floor,dt);
  for(float& p:pulse)p+=dt*2.8f;quiet-=dt;
  next-=dt;if(next<=0){next=.04f+.05f*chance();for(int i=0;i<Sparks;i++){at[i]=chance()<live?chance():-1;roll[i]=chance()*360;}for(int i=0;i<Pulses;i++)if(pulse[i]<1)at[i]=pulse[i];}
  lay(model,from,floor);
 }
private:
 void move(Vec idle,const Vec* plug,float floor,float dt){
  join=plug?std::min(1.f,join+dt*2.2f):0;
  if(join>=1){tipSpeed=dt>0?(*plug-tip)*(1/dt):Vec{};if(length(tipSpeed)>500)tipSpeed=unit(tipSpeed)*500;tip=*plug;}
  else{
   tipSpeed=tipSpeed+((idle-tip)*46.f-tipSpeed*2.1f)*dt;tip=tip+tipSpeed*dt;if(tip.z<floor+4){tip.z=floor+4;tipSpeed.z=std::abs(tipSpeed.z)*.3f;}
   if(plug)tip=mix(tip,*plug,ease(join)*std::min(1.f,dt*14)+(join>.8f?(join-.8f)*5:0.f));
  }
  // The middle of the cable stays behind when its end moves.
  const Vec tug=(tip-lastTip)*.5f;lastTip=tip;if(length(tug)<40)sway.at=sway.at-tug;sway.step(dt,46,3.4f);if(length(sway.at)>48)sway.at=unit(sway.at)*48;
 }
 void lay(void* model,Vec from,float floor)const{
  auto spot=[&](float u){Vec p=point(from,u);p.z=std::max(p.z,floor+4);return p;};
  const float wide=width(distance(from,tip));Vec line[Turns+1],side{1,0,0};for(int i=0;i<=Turns;i++)line[i]=spot(float(i)/Turns);
  int i=0;eachChild(model,[&](void* n){
   if(i<Turns){
    // One turn, from where the last ended. ``side`` is carried along, so that every turn starts at the same clock hour.
    const Vec step=line[i+1]-line[i],x=unit(step);side=unit(side-x*dot(side,x),{0,1,0});const Vec z=cross(x,side);const float u=(i+.5f)/Turns;
    float r=wide*std::clamp(std::min(u,1-u)*9,.38f,1.f);for(float p:pulse)if(p<1.1f)r*=1+.75f*std::exp(-(u-p)*(u-p)*320);
    scene::setWorld(n,placed(columns(x*(length(step)/Pitch),side*r,z*r),line[i],1));
   }else if(i==Turns)scene::setWorld(n,placed(along(line[Turns]-line[Turns-1]),line[Turns],1));
   else if(const int k=i-Turns-1;k<Sparks){const bool lit=at[k]>=0;const float u=std::clamp(at[k],.03f,.95f);const Vec a=spot(u),d=spot(u+.03f)-a;scene::setWorld(n,placed(mul(turn(d,roll[k]),along(d)),a,lit?.8f+.5f*wide:.001f));}
   ++i;
  });
  scene::update(model);
 }
};
}
