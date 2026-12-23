#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cassert>
#include <cstdio>
#include "../controls_book_visual.hpp"

using namespace controls_book;

static void checkPose(const GripFit& fit,const Pages& paper,HandShape hand){
 // Check the pose of the mesh independently of the local collision query.
 scene::Transform start{{{0,-1,0},{0,0,-1},{1,0,0}},{5,3,7},1.25f},book=start;
 fit.apply(book);
 for(int i=0;i<hand.count;i++){
  auto& p=hand.probes[i].p;
  auto w=start.p+scene::rotate(start,p)*start.scale;
  auto q=scene::inverseRotate(book,w-book.p)*(1/book.scale);
  assert(scene::distance(q,fit.local(p))<.0001f);
  p=q;
 }
 assert(!hand.intersects({},paper));
}

int main(){
 const Pages paper(.24f,0,false);
 HandShape grip,freeHand;
 grip.probes[grip.count++]={{12.83f,7.51f,-.14f},.73f};
 grip.probes[grip.count++]={{13.05f,8.82f,.49f},.92f};
 grip.probes[grip.count++]={{13.39f,10.75f,1.42f},.66f};
 auto rest=fitBook(grip,freeHand,9,paper);
 assert(rest.slide==0&&rest.s==0&&std::abs(rest.lift-2.68f)<.001f);

 // Edge-on approach across the lower-left corner. A flat lift, even
 // after the full lateral travel, leaves the thumb inside the cover.
 freeHand.probes[freeHand.count++]={{-9.07f,-.66f,5.03f},.92f};
 freeHand.probes[freeHand.count++]={{-8.39f,-.42f,3.75f},.73f};
 freeHand.probes[freeHand.count++]={{-7.72f,-.17f,2.47f},.92f};
 assert(freeHand.intersects(rest,paper));
 assert(freeHand.intersects({0,4,3.35f},paper));
 auto fit=fitBook(grip,freeHand,9,paper);
 assert(std::abs(fit.s)<=std::sin(.16f)&&std::abs(fit.slide)<4);
 checkPose(fit,paper,grip);checkPose(fit,paper,freeHand);

 // The free hand can also approach from above, requiring the opposite tilt.
 freeHand.count=0;
 freeHand.probes[freeHand.count++]={{-11.21f,-.54f,6.73f},1.25f};
 freeHand.probes[freeHand.count++]={{-10.39f,-.14f,6.53f},1.25f};
 freeHand.probes[freeHand.count++]={{-12.03f,3.07f,6.29f},.74f};
 freeHand.probes[freeHand.count++]={{-8.87f,.22f,7.f},1.25f};
 assert(freeHand.intersects(rest,paper));
 auto other=fitBook(grip,freeHand,9,paper);
 assert(other.s<0);
 checkPose(other,paper,grip);checkPose(other,paper,freeHand);

 // A second finger is on the opposite side of the paper at its bottom
 // edge. A rigid, horizontal correction alone moves into the other finger.
 freeHand.count=0;
 for(int z=0;z<5;z++)
  freeHand.probes[freeHand.count++]={{-6.8f,-.1f,1.1f+1.3f*z},1.25f};
 assert(freeHand.intersects(rest,paper));
 auto edge=fitBook(grip,freeHand,9,paper);
 assert(edge.rise>0&&edge.rise<=2.f);
 checkPose(edge,paper,grip);checkPose(edge,paper,freeHand);
 // Both the leading and trailing edges of a turning page.
 for(int i=0;i<=96;i++){
  Pages leaf(.24f,-2.90159f*i/96,true);
  auto corner=fitBook(grip,freeHand,9,leaf);
  assert(std::abs(corner.rise)<=2.f&&std::abs(corner.slide)<=4.f);
  checkPose(corner,leaf,grip);checkPose(corner,leaf,freeHand);
 }

 // A leaf halfway across the spread is vertical. Test the same grip
 // from the other palm and make sure a stationary page isn't a blocker.
 const Pages turn(.24f,-1.5707963f,true);
 grip.count=0;freeHand.count=0;
 grip.probes[grip.count++]={{-5.f,5.f,-.1f},.75f};
 freeHand.probes[freeHand.count++]={{0,5.f,8.f},.75f};
 auto held=fitBook(grip,freeHand,-5,paper);
 assert(held.slide==0&&held.s==0&&freeHand.intersects(held,turn));
 auto turning=fitBook(grip,freeHand,-5,turn);
 checkPose(turning,turn,grip);checkPose(turning,turn,freeHand);

 // Impossible poses must remain reported and bounded.
 freeHand.probes[0]={{0,5,2},20};
 auto blocked=fitBook(grip,freeHand,-5,paper);
 assert(blocked.slide==0&&blocked.s==0&&blocked.lift==held.lift);
 assert(freeHand.intersects(blocked,paper));
}
