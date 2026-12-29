// Empty bottles that break on a hard impact into pieces that fly, bounce and lie about. The
// host (the headset plugin or the flat part) names the held item and which effects are chosen.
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
 bottle_shard_visual::clear();
 fragileBottles.clear();
}

// The crack, then the pieces falling. Both are the game's own.
constexpr unsigned BottleCrack=0x0AFA74,GlassFalling=0x018933,GlassClink=0x01F0C2;

bool playGlass(unsigned form,Vec point,Form* from=nullptr){
 if(glass_decal_adapter::playSound(form,point))return true;
 // The headset host can own the native sound entry. Then the game plays it at the bottle.
 static Script* sound=nullptr;
 if(!from)return false;
 if(!sound)sound=compile("breaking glass","ref item\nref breaking\nbegin function {item breaking}\nitem.PlaySound3D breaking\nSetFunctionValue 1\nend");
 auto record=bottle_host::lookup(form);
 return sound&&record&&number(sound,from,record)==1;
}

// A few pieces are heard as they land, the first and hardest ones.
void clinkOf(bottle_shard_visual::Broken& bottle,Vec point,float force){
 constexpr float Heard=.9f*bottle_shards::Metre,Apart=.09f;
 constexpr int Most=5;
 if(force<Heard||bottle.clinks>=Most||bottle.age<.12f+Apart*bottle.clinks)return;
 if(playGlass(GlassClink,point))++bottle.clinks;
}

bool shatter(Form* ref,unsigned base,Vec point,Vec normal,Vec speed){
 static Script* destroy=nullptr;
 if(!destroy)destroy=compile("broken empty bottle","ref item\nbegin function {item}\nitem.Disable\nitem.MarkForDelete\nSetFunctionValue 1\nend");
 if(!destroy)return false;
 glass_decal_adapter::raySurface(point,normal,scene::root(ref));
 auto cell=glass_decal_adapter::impactCell(point);
 if(!cell)return false;
 const auto seed=ref->id^(bottleBreaks*2654435761u)^unsigned(GetTickCount64());
 const bool shards=bottle_shard_visual::begin(base,scene::world(scene::root(ref)),{point,normal,speed},cell,seed);
 const bool spray=glass_decal_adapter::puff(point,normal,cell,.25f);
 const bool crack=playGlass(BottleCrack,point,ref),falling=playGlass(GlassFalling,point,ref);
 log("BOTTLE EFFECTS shards=%d spray=%d crack=%d falling=%d",shards,spray,crack,falling);
 if(!shards&&!crack)return false;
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
 const auto after=sample.velocity;
 const Vec before=Vec{after.x-change.x,after.y-change.y,after.z-change.z}*bottle_shards::Metre;
 return shatter(ref,base->id,scene::world(scene::root(ref)).p,normal,before);
}

double secondsNow(){
 // Multiple Havok updates can share one GetTickCount64 tick. A real
 // contact needs a distinct timestamp or the stale-sample guard rejects it.
 return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

double lastShardTick=0;                            // 0 while the game is paused
void tickShards(){
 const double now=secondsNow();
 const float dt=lastShardTick?float(std::min(now-lastShardTick,.1)):0;
 lastShardTick=now;
 if(dt>0)bottle_shard_visual::tick(dt,clinkOf);
}

void tickBottleImpacts(bool usable){
 if(!bottle_host::glass()){
  clearBottleImpacts();
  return;
 }
 if(!usable){
  for(auto& bottle:fragileBottles)bottle.history={};
  lastShardTick=0;
  return;
 }
 tickShards();
 auto held=bottle_host::held();
 if(held)trackBottle(held);
 if(fragileBottles.empty())return;
 const double now=secondsNow();
 for(auto i=fragileBottles.begin();i!=fragileBottles.end();){
  if(bottleEnds(*i,held,now))i=fragileBottles.erase(i);
  else ++i;
 }
}
