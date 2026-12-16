#pragma once
#include <cstdint>
namespace pool_visible {
struct Stamp {
 uint64_t epoch=0,sequence=0;int64_t qpc=0;uintptr_t root=0,reference=0;
 unsigned refID=0;int hand=-1;
};
inline bool same(const Stamp& a,const Stamp& b){return a.epoch==b.epoch&&a.root==b.root&&a.reference==b.reference&&a.refID==b.refID&&a.hand==b.hand;}
inline bool fresh(const Stamp& s,int64_t now,int64_t frequency){return s.sequence&&frequency>0&&now>=s.qpc&&double(now-s.qpc)/double(frequency)<=.1;}
enum class Step {Reset,Duplicate,First,Advance};
struct Cursor {
 Stamp previous{};uint64_t skipped=0;float dt=0;
 void reset(){previous={};dt=0;}
 Step take(const Stamp& s,int64_t now,int64_t frequency){
  dt=0;if(!fresh(s,now,frequency)){reset();return Step::Reset;}
  if(previous.sequence&&same(previous,s)){
   if(s.sequence==previous.sequence)return Step::Duplicate;
   if(s.sequence<previous.sequence||s.qpc<=previous.qpc){reset();return Step::Reset;}
   double elapsed=double(s.qpc-previous.qpc)/double(frequency);
   if(elapsed>.1){previous=s;return Step::First;}
   skipped+=s.sequence-previous.sequence-1;dt=float(elapsed);previous=s;return Step::Advance;
  }
  previous=s;return Step::First;
 }
};
}
