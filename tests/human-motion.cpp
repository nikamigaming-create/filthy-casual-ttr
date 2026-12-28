// The simulator's reaches: on time, never faster than an arm, and no standstill where one movement runs into the next.
#include <cstdio>
#include <cstdint>
#include "../third_party/openxr/include/openxr/openxr.h"
#include "../xrsim/xrsim_math.h"
#include "../xrsim/xrsim_human.h"
using namespace xrsim;
static int bad=0;
static void check(bool ok,const char* what){if(!ok){++bad;printf("FAIL %s\n",what);}}
static Pose pose(float x,float y,float z,float yaw,float pitch,float roll){Pose p;p.p=v3(x,y,z);const float d=3.14159265f/180;p.q=quat_from_ypr(yaw*d,pitch*d,roll*d);return p;}
static float angle(const Quat& a,const Quat& b){return v3_len(turn_between(a,b))*57.29578f;}
int main(){
 Limb l;Pose now=pose(.25f,.8f,-.3f,0,40,0),a=pose(.32f,.54f,-.05f,0,43,0),b=pose(0,1.03f,-.29f,0,40,0),c=pose(-.05f,1.03f,.05f,-20,30,10);
 // Three targets, each given before the last is reached.
 const uint64_t t0=123456789;l.to(2,now,a,t0,500);Pose p=now,last=now;float top=0,slow=9,hard=0,speed=0;
 for(int ms=0;ms<=2000;ms+=11){
  if(ms==440)l.to(2,p,b,t0+ms,600);if(ms==902)l.to(2,p,c,t0+ms,700);
  l.at(2,t0+ms,p);const float v=v3_len(v3_sub(p.p,last.p))/.011f;top=std::max(top,v);hard=std::max(hard,std::abs(v-speed)/.011f);if(ms>220&&ms<1330)slow=std::min(slow,v);speed=v;last=p;
 }
 printf("fastest %.2f m/s, hardest %.1f m/s2, slowest between targets %.3f m/s, lands %.5f m and %.3f deg off\n",top,hard,slow,v3_len(v3_sub(p.p,c.p)),angle(p.q,c.q));
 check(v3_len(v3_sub(p.p,c.p))<1e-4f&&angle(p.q,c.q)<.1f,"it ends exactly where it was told");check(top>.5f&&top<3.5f,"an arm's speed");check(hard<30,"no jerks");check(slow>.02f,"it flows through the targets");check(l.under.empty(),"nothing left over");
 // One plain reach arrives on the millisecond.
 Limb m;m.to(1,now,a,t0,500);Pose q;m.at(1,t0+499,q);check(v3_len(v3_sub(q.p,a.p))<.001f,"on time");m.at(1,t0+501,q);check(v3_len(v3_sub(q.p,a.p))<1e-5f,"there");
 // Being alive never moves a hand far enough to spoil a grab.
 float worst=0,twist=0;for(int i=0;i<3;i++)for(int ms=0;ms<120000;ms+=37){Pose x=alive(a,i,t0+ms);worst=std::max(worst,v3_len(v3_sub(x.p,a.p)));twist=std::max(twist,angle(x.q,a.q));}
 printf("idle drift at most %.1f mm and %.2f deg\n",worst*1000,twist);check(worst<.012f&&worst>.003f&&twist<2,"small and never still");
 // The head turns on its neck, so the eyes swing sideways and still end exactly where they were told.
 Limb h;Pose front=pose(0,1.14f,0,0,0,0),left=pose(0,1.14f,0,70,0,0),e;h.to(0,front,left,t0,500);float swing=0;for(int ms=0;ms<=520;ms+=8){h.at(0,t0+ms,e);swing=std::max(swing,v3_len(v3_sub(e.p,front.p)));}
 printf("eyes swing %.1f mm on the way, land %.3f mm off\n",swing*1000,v3_len(v3_sub(e.p,left.p))*1000);check(swing>.008f&&swing<.06f,"a neck");check(v3_len(v3_sub(e.p,left.p))<1e-4f,"the eyes land");
 // Idle movement never comes round again. Half an hour of it, or a few slow sways look alike by luck.
 std::vector<float> x;for(int ms=0;ms<1800000;ms+=50)x.push_back(alive(a,0,t0+ms+50).p.x-alive(a,0,t0+ms).p.x);float same=0;
 for(size_t g=60;g<1600;g+=3){double xy=0,xx=0,yy=0;for(size_t n=0;n+g<x.size();++n){xy+=x[n]*x[n+g];xx+=x[n]*x[n];yy+=x[n+g]*x[n+g];}same=std::max(same,static_cast<float>(std::abs(xy/std::sqrt(xx*yy))));}
 printf("idle repeats itself %.2f\n",same);check(same<.3f,"no loop");
 printf(bad?"%d FAILED\n":"all fine\n",bad);return bad!=0;
}
