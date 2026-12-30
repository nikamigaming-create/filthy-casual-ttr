#pragma once
// Temporary wild-mutant behaviour. No quest, inventory, permanent faction
// change or damaging explosion. The pop is a visual model plus a sound.
namespace wild_injector {
constexpr unsigned leaseBit=32u;
constexpr char injector[]="Bip01 Neck1|*_FCFEV*Clutter\\Health\\SuperStimpak01.nif";
constexpr char ampoule[]="SuperStimpak_FCFEV";
constexpr char flash[]="Bip01 Neck1|*_FCPop*Effects\\ExplosionRobotLimb01.nif";
constexpr char spark[]="ExplosionRobotLimb01_FCPop";
inline Script *persistent{},*essential{},*script{},*shouldAttack{},*baseName{},*attach{},*detach{},
              *join{},*leave{},*injectSound{},*releaseSound{},*health{};
inline bool available=false,pending=false,owned=false;
inline unsigned popRef=0;
inline ULONGLONG popAt=0;
inline void init(){
 if(!ttr_field::h4())return;
 persistent=compile("IsPersistent",true);
 essential=compile("IsEssential",true);
 script=compile("GetScript (GetBaseObject)",true);
 shouldAttack=compile("GetShouldAttack player",true);
 baseName=compile("GetEditorID (GetBaseObject)",true);
 attach=compile("ref actorRef\nstring_var path\nbegin function {actorRef,path}\nSetFunctionValue (AttachModel actorRef 3 \"%z\" path)\nend");
 detach=compile("ref actorRef\nstring_var path\nbegin function {actorRef,path}\nAttachModel actorRef 2 \"%z\" path\nend");
 join=compile("begin function {}\nSetPlayerTeammate 1\nend");
 leave=compile("begin function {}\nSetPlayerTeammate 0\nend");
 injectSound=compile("begin function {}\nPlaySound3D NPCHumanUsingStimpak\nend");
 releaseSound=compile("begin function {}\nPlaySound3D FXExplosionRobotBuzz\nend");
 health=compile("GetAV Health",true);
 available=persistent&&essential&&script&&shouldAttack&&baseName&&join&&leave&&attach&&detach;
 log(available?"Wild Super Mutant ride ready":"Wild Super Mutant ride unavailable");
}
inline bool equals(Form* actor,Script* fn,int n){
 auto value=callOn(fn,actor);return value.type==1&&value.value.number==n;
}
inline void record(const char* event,Form* actor){
 if(testDir.empty()||!actor)return;
 static unsigned records=0;
 if(records++>512)return;
 auto h=callOn(health,actor),member=callOn(rideTeammate,actor),hostile=callOn(shouldAttack,actor);
 auto root=scene::root(actor);
 std::ofstream out(testDir+"\\mutant-events.csv",std::ios::app);
 out<<GetTickCount64()<<','<<event<<','<<actor->id<<','<<(h.type==1?h.value.number:-1)
    <<','<<(member.type==1?member.value.number:-1)<<','<<(hostile.type==1?hostile.value.number:-1)
    <<','<<(scene::find(root,ampoule)!=nullptr)<<','<<(scene::find(root,spark)!=nullptr)<<'\n';
}
inline bool generic(Form* actor){
 auto id=callOn(baseName,actor);
 if(id.type!=3||!id.value.string)return false;
 bool result=false;
 for(auto stem:{"CrSuperMutant","CrNightkin","LvlSuperMutant","LvlNightkin","VcrSuperMutant","VcrNightkin"})
  if(!_strnicmp(id.value.string,stem,strlen(stem))){result=true;break;}
 build_adapter::freeGameString(id.value.string);
 return result;
}
inline bool eligible(Form* actor){
 if(!available||!actor||vehicle_adapter::restrained(actor)||!equals(actor,rideTeammate,0)||
    !equals(actor,persistent,0)||!equals(actor,essential,0)||!generic(actor))return false;
 auto attached=callOn(script,actor),hostility=callOn(shouldAttack,actor);
 return attached.type==2&&!attached.value.form&&hostility.type==1&&hostility.value.number>0&&
        scene::find(scene::root(actor),"Bip01 Neck1");
}


inline void removeModel(Form* actor,const char* path,const char* block){
 if(!actor)return;
 // AttachModel 2 unregisters placed forms. Created actors only have a
 // local scene node, never a JIP insertion map.
 call(detach,actor,path);
 if(auto own=scene::find(scene::root(actor),block))scene::moveParent(own,nullptr);
}
inline bool pose(Form* actor,bool pop=false,float lift=0){
 auto root=scene::root(actor);
 auto neck=scene::find(root,"Bip01 Neck1");
 auto part=scene::find(root,pop?spark:ampoule);
 if(!neck||!part)return false;
 auto base=scene::world(root);
 // The syringe's +Z end points back and up, away from the collar.
 auto t=base;
 auto y=scene::rotate(base,{0,.66f,.751266f}),z=scene::rotate(base,{0,-.751266f,.66f});
 t.r[0][1]=y.x;t.r[1][1]=y.y;t.r[2][1]=y.z;
 t.r[0][2]=z.x;t.r[1][2]=z.y;t.r[2][2]=z.z;
 t.p=scene::world(neck).p+(scene::rotate(base,{7.5f,-10.f,6.f})+z*lift)*base.scale;
 t.scale=base.scale*(pop?.27f:.70f);
 return scene::setWorld(part,t);
}
inline void clearPop(){
 auto old=popRef?vehicle_adapter::lookup(popRef):nullptr;
 if(old){
  removeModel(old,flash,spark);
  removeModel(old,injector,ampoule);
  record("clear",old);
 }
 popRef=0;popAt=0;
}
inline void tickPop(){
 if(!popRef)return;
 auto dt=GetTickCount64()-popAt;
 auto old=vehicle_adapter::lookup(popRef);
 if(!old||dt>=660){clearPop();return;}
 if(dt<165){
  float t=dt*.001f;
  pose(old,false,t*(160.f-200.f*t));
 }else if(scene::find(scene::root(old),ampoule))removeModel(old,injector,ampoule);
}
inline bool enable(Form* actor){
 if(!pending)return true;
 if(!actor||!equals(actor,rideTeammate,0))return false;
 clearPop();
 call(attach,actor,injector);
 if(!pose(actor)){
  record("model-failed",actor);
  removeModel(actor,injector,ampoule);
  return false;
 }
 auto flags=call(rideLeaseFlags);
 if(flags.type!=1||flags.value.number<0||flags.value.number>31){
  removeModel(actor,injector,ampoule);return false;
 }
 auto updated=unsigned(flags.value.number)|leaseBit|8u;
 call(rideLeaseStore,actor,updated);
 auto savedFlags=call(rideLeaseFlags);
 if(savedFlags.type!=1||savedFlags.value.number!=updated){
  removeModel(actor,injector,ampoule);return false;
 }
 // The original prior status was definitely zero. Record ownership
 // before writing the flag. An interrupted activation can then roll back.
 owned=true;pending=false;
 callOn(join,actor);
 if(!equals(actor,rideTeammate,1)||!equals(actor,shouldAttack,0)){
  record("join-failed",actor);return false;
 }
 if(injectSound)callOn(injectSound,actor);
 shoulder_combat::begin(rideOwnedRestraint);
 call(rideNotice,"FEV INJECTOR ENGAGED");
 record("engaged",actor);
 return shoulder_combat::enabled;
}
inline void unbind(Form* actor,bool burst){
 if(!actor)return;
 record("before",actor);
 if(leave&&equals(actor,rideTeammate,1))callOn(leave,actor);
 if(burst&&scene::root(actor)&&equals(actor,rideDead,0)){
  clearPop();
  popRef=actor->id;popAt=GetTickCount64();
  call(attach,actor,flash);
  pose(actor,true);
  if(releaseSound)callOn(releaseSound,actor);
  call(rideNotice,"FEV INJECTOR RELEASED");
  record("pop",actor);
 }else{
  removeModel(actor,injector,ampoule);
  removeModel(actor,flash,spark);
  record("unbound",actor);
 }
}
inline void reset(){
 owned=pending=false;popRef=0;popAt=0;
}
}

