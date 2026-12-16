// Game thread only. TTR owns the grip, the release and all motion.
namespace heavy_game {
 using namespace heavy_throws;
 struct Entry {Form* item=nullptr;Form* fx=nullptr;};
 Entry records[count]{};
 Form* prime=nullptr;
 Script *single=nullptr,*impact=nullptr;
 bool initialized=false;
 Form* resolve(const char* file,unsigned id,unsigned type){
  char query[160];
  sprintf_s(query,"GetFormFromMod \"%s\" \"%06X\"",file,id);
  Element e;Form* result=nullptr;
  if(call(compile("heavy throw record",query,true),e)&&e.type==2&&e.value.form&&e.value.form->type==type)result=e.value.form;
  release(e);
  return result;
 }
 void initRecords(){
  if(initialized)return;
  initialized=true;
  single=compile("single heavy prop","ref item\nbegin function {item}\nSetFunctionValue (item.GetRefCount)\nend");
  impact=compile("heavy impact","ref item\nref fx\nref placed\nbegin function {item fx}\nlet placed := item.PlaceAtMe fx 1\nif eval (IsFormValid placed)\nitem.Disable\nitem.MarkForDelete\nSetFunctionValue 1\nendif\nend");
  prime=resolve(NV,0x08c815,0x51);
  unsigned available=0;
  for(unsigned i=0;i<count;i++){
   const auto& t=types[i];
   records[i]={resolve(t.master,t.base,0x29),resolve(t.effects,t.effect,0x51)};
   if(records[i].item&&records[i].fx)++available;
   else log("HEAVY unavailable %s item=%p fx=%p",t.name,records[i].item,records[i].fx);
  }
  log("HEAVY available=%u prime=%p single=%p impact=%p mode=%d",available,prime,single,impact,throwMode);
 }
 struct Active {
  unsigned id=0;
  Form *base=nullptr,*fx=nullptr;
  Flight flight{};
  Vec from{};
 };
 Active tracked{};
 unsigned seen=0,stageId=0;
 ULONGLONG stageUntil=0,nextTry=0;
 bool trace=false;
 void reset(){tracked={};seen=stageId=0;trace=false;}
 // The private simulator requests an ordinary world item, never an impact.
 void testStage(int n){
  if(!throwMode||n<0||n>=int(count)||build_adapter::grabbedItem()){log("HEAVY staging refused mode=%d held=%p",throwMode,build_adapter::grabbedItem());return;}
  initRecords();
  static auto spawn=compile("test loose heavy prop","ref item\nbegin function {item}\nSetFunctionValue (player.PlaceAtMe item 1)\nend");
  Element e;
  if(records[n].item&&call(spawn,e,records[n].item)&&e.type==2&&e.value.form){
   stageId=e.value.form->id;
   stageUntil=GetTickCount64()+1400;
   nextTry=GetTickCount64()+140;
   auto palm=scene::palm(scene::root(playerForm()),1);
   double moved=number(moveRef,e.value.form,bits(palm.x),bits(palm.y),bits(palm.z));
   log("HEAVY init %p palm=%.1f %.1f %.1f moved=%.1f",e.value.form,palm.x,palm.y,palm.z,moved);
   trace=true;
  }
  log("HEAVY stage %s ref=%08X",types[n].name,stageId);
  release(e);
 }
 void handoff(ULONGLONG now){
  if(now>stageUntil||build_adapter::grabbedItem()){stageId=0;return;}
  if(now<nextTry)return;
  nextTry=now+105;
  auto ref=static_cast<Form*>(physical_reload_adapter::lookup(stageId));
  Vec head;
  if(!ref||!scene::root(ref)||!pos("Bip01 Head",1,head)){log("HEAVY no 3d/head ref=%p root=%p",ref,ref?scene::root(ref):nullptr);return;}
  auto palm=scene::palm(scene::root(playerForm()),1);
  auto point=scene::world(scene::root(ref)).p;
  auto sample=bottle_impact_adapter::sample(scene::root(ref),false,now*.001);
  log("HEAVY test d=%.1f head=%.1f body=%d count=%.0f flags=%X",scene::distance(point,palm),scene::distance(head,palm),sample.valid,number(single,ref),scene::field<Form*>(ref,0x20)->flags);
  auto result=build_adapter::grabSelected(playerForm(),&head.x,ref,1);
  if(!build_adapter::grabbedItem())number(moveRef,ref,bits(palm.x),bits(palm.y),bits(palm.z));
  if(build_adapter::grabbedItem()){
   log("HEAVY grab result=%d held=%p expected=%p",result,build_adapter::grabbedItem(),ref);
   stageId=0;
  }
 }
 void tick(bool usable,ULONGLONG now){
  if(!throwMode||!usable){if(stageId)log("HEAVY unable usable=%d",usable);if(tracked.id||stageId||seen)reset();return;}
  if(stageId)handoff(now);
  auto held=static_cast<Form*>(build_adapter::grabbedItem());
  unsigned id=held?held->id:0;
  if(id!=seen){
   seen=id;
   auto base=held?scene::field<Form*>(held,0x20):nullptr;
   if(trace&&base)log("HEAVY pickup type=%d flags=%08X ref=%08X",base->type,base->flags,id);
   if(base&&base->type==0x29&&!(base->flags&0x400)&&(!(held->flags&0x400)||(id>>24)==0xff)){
    initRecords();
    for(unsigned i=0;i<count;i++)if(records[i].item==base){
     auto fx=throwMode==2&&types[i].family==Family::Mini?prime:records[i].fx;
     double amount=number(single,held);
     if(trace)log("HEAVY held %s count=%.0f fx=%p",types[i].name,amount,fx);
     if(fx&&impact&&amount==1)tracked={id,base,fx};
     break;
    }
   }
  }
  if(!tracked.id)return;
  auto ref=static_cast<Form*>(physical_reload_adapter::lookup(tracked.id));
  if(!ref||(ref->flags&0x820)||scene::field<Form*>(ref,0x20)!=tracked.base||!scene::root(ref)||scene::cell(ref)!=scene::cell(playerForm())){if(trace)log("HEAVY lost ref=%p flags=%08X",ref,ref?ref->flags:0);tracked={};return;}
  auto root=scene::root(ref);
  auto point=scene::world(root).p;
  double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
  auto s=bottle_impact_adapter::sample(root,held==ref,seconds);
  if(s.held)tracked.from=point;
  float distance=scene::distance(point,tracked.from);
  auto result=tracked.flight.update(s,distance,throwHard);
  if(trace&&(s.contact||result!=Result::Wait||(!s.held&&tracked.flight.air==1)))log("HEAVY sample valid=%d held=%d contact=%d velocity=%.2f %.2f %.2f dist=%.2f result=%d",s.valid,s.held,s.contact,s.velocity.x,s.velocity.y,s.velocity.z,distance,int(result));
  if(result==Result::Wait)return;
  auto fx=tracked.fx;
  tracked={};
  if(result==Result::Impact&&number(single,ref)==1){
   unsigned refId=ref->id;
   double ok=number(impact,ref,fx);
   log("HEAVY hit %08X fx=%08X ok=%.0f",refId,fx->id,ok);
  }
 }
}
