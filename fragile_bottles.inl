// Empty bottles that break on a hard impact, with glass on what they hit. The host (the
// headset plugin or the flat part) names the held item and which effects are chosen.
struct FragileBottle {
 unsigned id=0,base=0;
 bottle_impact::History history{};
};
constexpr size_t MostFragileBottles=64;
std::vector<FragileBottle> fragileBottles;
unsigned bottleBreaks=0;
bool bottleTrace=false;
Vec lastGlassPoint{};

void trackBottle(Form* ref){
 if(!ref)return;
 auto base=scene::field<Form*>(ref,0x20);
 if(!base||!empty_bottles::isEmpty(base->id))return;
 for(auto& bottle:fragileBottles)if(bottle.id==ref->id)return;
 if(fragileBottles.size()>=MostFragileBottles)fragileBottles.erase(fragileBottles.begin());
 fragileBottles.push_back({ref->id,base->id,{}});
}
void clearBottleImpacts(){
 glass_decal_adapter::clearProbes();
 fragileBottles.clear();
}

bool glassAt(Vec point,Vec normal,void* surface,Form* ref,float impact=5){
 static Script* textures[3]{};
 static Script* destroy=nullptr;
 static Script* sound=nullptr;
 const auto style=glass_variation::choose(ref->id^(bottleBreaks*2654435761u)^unsigned(GetTickCount64()),impact);
 auto& texture=textures[style.pattern];
 if(!texture){
  char command[160];
  sprintf_s(command,"GetFormFromMod \"Filthy Casual Glass.esp\" \"%06X\"",0x800+style.pattern);
  texture=compile("glass decal texture",command,true);
 }
 if(!destroy)destroy=compile("broken empty bottle","ref item\nbegin function {item}\nitem.Disable\nitem.MarkForDelete\nSetFunctionValue 1\nend");
 if(!sound)sound=compile("glass impact sound","ref item\nref breaking\nbegin function {item}\nlet breaking := GetFormFromMod \"FalloutNV.esm\" \"0AFA74\"\nitem.PlaySound3D breaking\nSetFunctionValue 1\nend");
 if(!texture||!destroy)return false;
 Element value;
 Form* tx=nullptr;
 if(call(texture,value)&&value.type==2)tx=value.value.form;
 release(value);
 auto node=glass_decal_adapter::raySurface(point,normal,scene::root(ref));
 if(!node)node=glass_decal_adapter::parentNode(surface);
 const auto before=glass_decal_adapter::attempts();
 auto cell=glass_decal_adapter::impactCell(point);
 if(!cell||!tx||!glass_decal_adapter::manager())return false;
 const bool ok=glass_decal_adapter::add(point,normal,node,cell,tx,scene::root(ref),style.width,style.height);
 log("GLASS VARIATION pattern=%u size=%.2fx%.2f impact=%.2f",style.pattern,style.width,style.height,impact);
 log("BOTTLE DECAL accepted=%d tx=%p surface=%p node=%p name=%s active=%u attempts=%u/%u normal=%.3f %.3f %.3f pos=%.2f %.2f %.2f",ok,tx,surface,node,node?scene::name(node):"",glass_decal_adapter::count(),before,glass_decal_adapter::attempts(),normal.x,normal.y,normal.z,point.x,point.y,point.z);
 // A crowded or non-projectable surface can reject a second mark. The
 // verified contact still happened. Keep the other feedback independent.
 // The 1.2 host can own the native sound entry. Leave the adapter
 // guard intact and ask the game to play at the bottle before removal.
 const bool direct=glass_decal_adapter::smashSound(point);
 const bool requested=direct||(sound&&number(sound,ref)==1);
 const bool puff=glass_decal_adapter::puff(point,normal,cell);
 log("BOTTLE EFFECTS puff=%d sound=%d stage=%d route=%s",puff,requested,
     glass_decal_adapter::soundStage,direct?"direct":requested?"PlaySound3D":"none");
 if(!ok&&!requested&&!puff)return false;
 if(number(destroy,ref)!=1)return false;
 lastGlassPoint=point;
 ++bottleBreaks;
 return true;
}

// True when the bottle is gone: broken now, or no longer in the world.
bool bottleEnds(FragileBottle& bottle,Form* held,double now){
 // A spawned replacement is being moved into the native grip, not thrown.
 // Ignore spawn/teleport contacts until that handoff completes; otherwise a
 // nearby wall can shatter it during the 3D-loading delay.
 if(bottle_host::handedOver(bottle.id)){
  bottle.history={};
  return false;
 }
 auto ref=bottle_host::lookup(bottle.id);
 auto base=ref?scene::field<Form*>(ref,0x20):nullptr;
 if(!ref||!base||base->id!=bottle.base||(ref->flags&0x820)||!scene::root(ref))return true;
 void* surface=nullptr;
 const auto sample=bottle_impact_adapter::sample(scene::root(ref),held==ref,now,&surface);
 const double dt=sample.seconds-bottle.history.previous.seconds;
 bottle_impact::Vec change{};
 const auto verdict=bottle.history.update(sample,change);
 if(bottleTrace){
  log("BOTTLE SAMPLE ref=%08X valid=%d held=%d contact=%d dt=%.6f velocity=%.3f %.3f %.3f surface=%.3f %.3f %.3f closing=%.3f delta=%.3f",bottle.id,sample.valid,sample.held,sample.contact,dt,sample.velocity.x,sample.velocity.y,sample.velocity.z,sample.surfaceVelocity.x,sample.surfaceVelocity.y,sample.surfaceVelocity.z,verdict.closingSpeed,verdict.velocityChange);
  bottle_host::trace(ref,sample.held);
 }
 if(!verdict.smash)return false;
 const float speed=verdict.velocityChange;
 const Vec normal{change.x/speed,change.y/speed,change.z/speed};
 log("BOTTLE IMPACT ref=%08X contact=%d closing=%.3f deltaV=%.3f delayMs=%.2f",bottle.id,sample.contact,verdict.closingSpeed,speed,1000*verdict.contactDelay);
 return glassAt(scene::world(scene::root(ref)).p,normal,surface,ref,verdict.closingSpeed);
}

void tickBottleImpacts(bool usable){
 if(!bottle_host::glass()){
  clearBottleImpacts();
  return;
 }
 glass_decal_adapter::inspect([](const char* format,auto... args){log(format,args...);});
 if(!usable){
  for(auto& bottle:fragileBottles)bottle.history={};
  return;
 }
 auto held=bottle_host::held();
 if(held)trackBottle(held);
 if(fragileBottles.empty())return;
 // Multiple Havok updates can share one GetTickCount64 tick. A real
 // contact needs a distinct timestamp or the stale-sample guard rejects it.
 const double now=std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
 for(auto i=fragileBottles.begin();i!=fragileBottles.end();){
  if(bottleEnds(*i,held,now))i=fragileBottles.erase(i);
  else ++i;
 }
}
