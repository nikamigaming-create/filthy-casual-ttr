// A supported drink leaves its empty bottle, however the game was told to drink it.
struct EmptyEvent {
 unsigned base;
 Script* read;
 Script* handler;
};
std::vector<EmptyEvent> emptyEvents;
bool emptyEventsReady=false;
unsigned nativeEmptyAwarded=0;

// Native CompileScript assigns registered FormIDs. API partial scripts have
// ID zero and cannot be passed as ref arguments to JIP event registration.
EmptyEvent* emptyEventFor(unsigned base){
 for(auto& event:emptyEvents)if(event.base==base)return &event;
 char id[16];
 sprintf_s(id,"%08X",base);
 auto handler=fc::nvse::loadFunction(*scripts,(std::string("Empty-")+id).c_str());
 auto drain=fc::nvse::loadFunction(*scripts,(std::string("EmptyDrain-")+id).c_str());
 if(!handler||!drain)return nullptr;
 number(emptyEventFlag,(std::string("FC.Empty.Pending.")+id).c_str(),0);
 emptyEvents.push_back({base,drain,handler});
 return &emptyEvents.back();
}

void initEmptyEvents(){
 if(emptyEventsReady)return;
 emptyEventsReady=true;
 emptyEventFlag=fc::nvse::loadFunction(*scripts,"EmptyState");
 auto forms=compile("supported drink catalog","GetLoadedTypeArray 47",true);
 auto registerEvent=compile("native drink event registration","ref handler\nref item\nbegin function {handler,item}\nSetOnUseAidItemEventHandler handler 1 item\nSetFunctionValue 1\nend");
 if(!emptyEventFlag||!forms||!registerEvent)return;
 number(emptyEventFlag,"FC.Empty.Enabled",bottle_host::empties()?1:0);
 number(emptyEventFlag,"FC.Empty.Owned",0);
 Element catalog;
 if(!call(forms,catalog)||catalog.type!=4||!catalog.value.array){
  release(catalog);
  return;
 }
 const unsigned count=arrays->size(catalog.value.array);
 unsigned registered=0;
 for(unsigned i=0;count<=100000&&i<count;++i){
  Element key,item;
  key.type=1;
  key.value.number=i;
  if(arrays->get(catalog.value.array,key,item)&&item.type==2&&item.value.form){
   const unsigned empty=empty_bottles::baseForModel(string(getModel,item.value.form));
   auto event=empty?emptyEventFor(empty):nullptr;
   if(event&&number(registerEvent,event->handler,item.value.form)){
    ++registered;
    log("EMPTY EVENT item=%08X bottle=%08X",item.value.form->id,empty);
   }
  }
  release(item);
 }
 release(catalog);
 log("EMPTY EVENTS registered=%u families=%u",registered,unsigned(emptyEvents.size()));
}

void tickEmptyEvents(){
 if(!loaded)return;
 if(emptyFlagDirty){
  number(emptyEventFlag,"FC.Empty.Enabled",bottle_host::empties()?1:0);
  emptyFlagDirty=false;
 }
 if(!bottle_host::empties())return;
 static Script* award=nullptr;
 if(!award)award=compile("normal drink empty","ref bottle\nint count\nbegin function {bottle,count}\nplayer.AddItem bottle count 1\nSetFunctionValue 1\nend");
 for(auto& event:emptyEvents){
  const int count=std::min(int(number(event.read)),100);
  if(count<=0)continue;
  auto base=bottle_host::lookup(event.base);
  if(!base||base->type!=31)continue;
  if(number(award,base,count)){
   nativeEmptyAwarded+=count;
   log("EMPTY EVENTS native consume base=%08X count=%d",event.base,count);
  }
 }
}
