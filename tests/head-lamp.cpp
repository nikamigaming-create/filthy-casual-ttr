// The stretching lead between the Pip-Boy and the head lamp, without the game.
#undef NDEBUG
#include <cassert>
#include <cstdio>
#include <cmath>
namespace scene {
struct Vec {float x=0,y=0,z=0;};
inline Vec operator+(Vec a,Vec b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
inline Vec operator-(Vec a,Vec b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline Vec operator*(Vec a,float s){return {a.x*s,a.y*s,a.z*s};}
}
#include "../head_lamp.hpp"
using namespace head_lamp;
int main(){
 Frame head;head.p={0,0,112};head.forward={0,1,0};head.up={0,0,1};head.right={1,0,0};
 const Vec chest{0,1,84};
 constexpr int n=cordCount+1;Vec line[n];
 assert(brow(head).y>ear(head).y&&brow(head).z>ear(head).z);
 // The lamp must sit above and ahead of the eyes, out of the picture.
 assert(brow(head).z>head.p.z+9*cm&&brow(head).y>head.p.y+10*cm);
 int cases=0;float longest=0,closest=1e9f,kink=1,worst=0;Vec at{};
 for(float x=-70;x<=45;x+=5)for(float y=-20;y<=70;y+=5)for(float z=-75;z<=30;z+=5){
  Vec hand=head.p+Vec{x*cm,y*cm,z*cm};
  if(length(hand-head.p)<22*cm||length(hand-chest)<24*cm||std::abs(x)<16&&y<14&&z<0)continue; // inside the wearer
  if(x>10&&y<15||length(hand-(chest+Vec{-18*cm,0,14*cm}))>78*cm)continue; // beyond a left arm
  const float span=length(ear(head)-hand);
  route(hand,{0,-.3f,-.95f},head,{0,0,-sag(span)},chest,line,n);
  assert(length(line[0]-hand)<1e-3f&&length(line[n-1]-ear(head))<1e-3f);
  float total=0;
  for(int i=1;i<n;i++){
   auto step=line[i]-line[i-1];float d=length(step);assert(std::isfinite(d));if(d>worst){worst=d;at=hand;}total+=d;
   if(i>1)kink=std::min(kink,dot(unit(step),unit(line[i-1]-line[i-2])));
   const float t=float(i)/(n-1);
   if(t>.2f&&t<.8f)closest=std::min(closest,length(line[i]-(head.p+head.up*(9*cm))));
  }
  assert(total>=span*.99f);
  longest=std::max(longest,total/std::max(span,rest));++cases;
 }
 std::printf("Lead: %d hand positions, longest/rest %.2f, nearest to skull %.1f cm, sharpest bend cos %.2f\n",cases,longest,closest/cm,kink);
 std::printf("Longest gap between neighbours %.1f cm with the hand at %.0f %.0f %.0f cm\n",worst/cm,at.x/cm,at.y/cm,(at.z-head.p.z)/cm);
 std::fflush(stdout);
 assert(worst<9*cm);
 assert(cases>1500&&closest>9.5f*cm);
 // Pulled out it thins but stays visible; slack hangs, tension flattens it.
 for(float s=0;s<130;s+=1)assert(coil(s*cm)>=coil((s+1)*cm)&&coil(s*cm)>.05f);
 assert(coil(20*cm)==coil(40*cm)&&coil(96*cm)<coil(48*cm)*.35f);
 assert(sag(25*cm)>8*cm&&sag(48*cm)==0&&sag(90*cm)==0);
 // A quick arm swing leaves the middle behind, then it settles without ringing on.
 Swing swing;Vec middle{0,0,0};swing.step(middle,0,1);float lag=0;
 for(int i=0;i<90;i++){if(i<18)middle=middle+Vec{1.6f*cm,0,0};auto p=swing.step(middle,1/90.f,1);lag=std::max(lag,length(p-middle));}
 assert(lag>2*cm&&lag<=9.01f*cm);
 for(int i=0;i<90;i++)swing.step(middle,1/90.f,1);
 assert(length(swing.offset)<.3f*cm);
 // Same answer at any frame rate, no kick after a teleport, a load or a stall.
 for(float hz:{45.f,72.f,120.f}){Swing s;Vec m{};s.step(m,0,1);for(int i=0;i<int(hz);i++){m=m+Vec{90*cm/hz,0,0};s.step(m,1/hz,1);}assert(length(s.offset)<9.01f*cm&&std::isfinite(s.velocity.x));}
 swing.step(middle+Vec{5000,0,0},1/90.f,1);assert(length(swing.offset)==0);
 swing.step(middle,NAN,1);assert(length(swing.offset)==0);
 puts("Head lamp cord PASS");
}
