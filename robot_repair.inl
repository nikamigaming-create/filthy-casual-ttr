// Called on the game thread. Only the two short vibration requests cross
// to the OpenXR thread. No new inventory forms or dropped references.
namespace robot_repair {
using namespace robot_power;
constexpr char model[]="FilthyCasual\\Races\\PowerCell.nif";
Script *transfer=nullptr,*effects=nullptr,*injectorGate=nullptr;
bool robotMode=false,pausedHere=false;
Form* forms[sourceCount]{};
unsigned autoStim=0,autoSuper=0;
std::atomic<unsigned> pulse[2]{};
unsigned kicks=0;
Supply stock;
Contact contact;
Preview hand;
ULONGLONG nextRead=0;
int lastCount=-1,lastKind=-1;
std::atomic<int> side{-1};
bool circleHold=false;
int kind(){
 if(stock.next<0)return 0;
 return stock.next==sourceCount-1?3:stock.next%3;
}
float range=-1;
Vec target{},terminal{};
bool active(){return playable_races::available&&playable_races::current==3;}
bool stimulant(unsigned id){return id==0x15169||id==0xccef2||id==autoStim||id==autoSuper;}
void init(){
 if(!playable_races::available)return;
 log("RACES robot grab %s",stim_grab::install());
 for(int i=0;i<sourceCount;i++){
  auto id=sources[i].id;
  if(id<0x1000){
   char q[100]{};
   sprintf_s(q,"GetFormFromMod \"GunRunnersArsenal.esm\" \"%06X\"",id);
   id=playable_races::formId(compile("GRA power",q,true));
  }
  if(id)forms[i]=static_cast<Form*>(physical_reload_adapter::lookup(id));
 }
 autoStim=playable_races::formId(compile("auto stim","GetFormFromMod \"LonesomeRoad.esm\" \"00917C\"",true));
 autoSuper=playable_races::formId(compile("auto super","GetFormFromMod \"LonesomeRoad.esm\" \"00917D\"",true));
 // The player-only Lonesome Road quest casts its consumables directly,
 // bypassing the inventory hook. The same script handles tourniquets.
 // JIP's temporary flag leaves the quest, its stages and save alone.
 injectorGate=compile("robot auto injector",R"FC(int fcPause
begin function {fcPause}
 ref fcAutoScript
 let fcAutoScript := GetFormFromMod "LonesomeRoad.esm" "00CDCC"
 if eval fcAutoScript && (GetScriptDisabled fcAutoScript) != fcPause
  SetScriptDisabled fcAutoScript fcPause
  SetFunctionValue ((GetScriptDisabled fcAutoScript) == fcPause)
 endif
end)FC");
 // RestoreAV respects the live maximum, including temporary effects. Do
 // not charge for zero gain, a dead player or a failed inventory change.
 transfer=compile("repair robot",R"FC(ref fcFuel
int fcUnits
begin function {fcFuel,fcUnits}
 int fcBefore
 float fcHealth
 float fcGain
 if eval !fcFuel || player.GetDead || !(player.HasPerk (GetFormFromMod "FCPlayableRaces.esp" "000852"))
  SetFunctionValue -1
  return
 endif
 let fcBefore := player.GetItemCount fcFuel
 let fcHealth := player.GetAV Health
 if fcBefore < 1 || fcHealth <= 0
  SetFunctionValue -1
  return
 endif
 player.RestoreAV Health fcUnits
 let fcGain := (player.GetAV Health) - fcHealth
 if fcGain > 0
  player.RemoveItem fcFuel 1 1
  if eval (player.GetItemCount fcFuel) != (fcBefore - 1)
   player.DamageAV Health fcGain
   SetFunctionValue -1
   return
  endif
 endif
 SetFunctionValue fcGain
end)FC");
 effects=compile("charger sound",R"FC(int fcTone
begin function {fcTone}
 if fcTone == 1
  PlaySound WPNPistolLaserCharge
 elseif fcTone == 2
  PlaySound OBJSwitchElectricalBoxOn
 elseif fcTone == 3
  PlaySound WPNRechargerFail
 else
  PlaySound OBJSwitchElectricalBoxOff
 endif
end)FC");
 log("RACES charger init transfer=%d sound=%d EC=%d optimized=%d",transfer!=nullptr,effects!=nullptr,forms[0]!=nullptr,forms[12]!=nullptr);
}
void cancel(){
 if(hand.inserted||hand.pin.node)clearPreview(hand);
 contact={};side=-1;circleHold=false;lastCount=lastKind=-1;range=-1;target=terminal={};
}
void route(bool bot,bool exiting=false){
 if(bot==robotMode)return;
 robotMode=bot;
 stim_grab::enable(bot);
 if(bot&&build_adapter::inventory120&&ttr_field::is130())build_adapter::clearStim(playerForm(),true);
 // Never enable an injector that was already disabled by another mod.
 if(bot)pausedHere=number(injectorGate,1)>0;
 else{
  if(pausedHere&&!exiting)number(injectorGate,0);
  pausedHere=false;
 }
 log("RACES robot mode=%d injector paused by us=%d",bot,pausedHere);
}
void reset(bool exiting){
 route(false,exiting);cancel();stock={};nextRead=0;kicks=0;
 for(auto& p:pulse)p.store(0);
}
void scan(ULONGLONG now=0){
 if(now&&now<nextRead)return;
 stock={};
 if(!active()){nextRead=0;return;}
 nextRead=(now?now:GetTickCount64())+450;
 for(int i=0;i<sourceCount;i++)if(forms[i])stock.add(i,int(number(getCount,forms[i])));
}
void sound(int tone){
 number(effects,tone);
 const int from=side==0?0:1;
 if(tone==1){pulse[from]=(35<<8)|105;pulse[1-from]=(27<<8)|65;}
 if(tone==2){pulse[from]=(65<<8)|170;pulse[1-from]=(115<<8)|235;kicks++;}
 if(tone==3)pulse[from]=(30<<8)|55;
}
std::string repair(int expected=-1){
 if(!active()||!transfer)return "Charger offline";
 scan();
 if(stock.next<0){sound(3);return "EMPTY   0 cells. Find energy ammo or a battery.";}
 // The weapon can fire the last round of a type just before contact
 // finishes. Never debit another stack for the cell in the player's hand.
 if(expected>=0&&expected!=stock.next){sound(0);return "Cell changed. Pull away to rearm.";}
 const auto& source=sources[stock.next];auto fuel=forms[stock.next];
 const auto gain=number(transfer,fuel,source.hp);
 scan();
 log("RACES repair source=%08X gain=%.3f remaining=%d",fuel->id,gain,stock.total);
 if(gain<0){sound(3);return "Repair offline. Check power supply.";}
 if(gain==0){sound(0);return "Chassis at full health. No cell used.";}
 sound(2);
 return std::string(source.code)+"   +"+std::to_string(int(std::ceil(gain)))+" HP   "+
        (stock.total?std::to_string(stock.total)+" left":"EMPTY   0 left");
}
Item wheelCellItem(){
 Item cell;
 cell.form=forms[stock.next>=0?stock.next:0];cell.id=cell.form->id;
 cell.model=model;cell.scale=1;cell.powerCell=true;cell.count=stock.total;
 cell.name=stock.total?std::string("Charge  ")+sources[stock.next].code:"EMPTY  No cells";
 return cell;
}
void wheel(std::vector<Item>& list){
 if(!active()||!forms[0])return;
 scan();
 list.erase(std::remove_if(list.begin(),list.end(),[](const Item& i){return stimulant(i.id);}),list.end());
 // Overlay the live wheel. Leave stored profiles and owned Stimpaks alone.
 list.insert(list.begin(),wheelCellItem());
}
bool display(void* node,int count,int body){
 // Keep the game's original model. Only the numeral group is unlit.
 bool ok=true;
 auto lens=[&](const char* name,float size,Vec offset={}){
  auto part=scene::find(node,name);
  if(!part){ok=false;return;}
  cullNode(part,!size);scene::local(part).scale=size?size:.0001f;
  scene::local(part).p=size?offset:Vec{};
 };
 constexpr float depth[]={1.32f,2.31f,2.31f,1.76f};
 constexpr float base[]={0,-3.365f,-3.365f,-4.11f};
 for(int i=0;i<4;i++){
  char name[]="FCStock0";name[7]+=char(i);
  lens(name,i==body?1.f:0.f,{0,0,base[i]});
 }
 const std::string digits=count?std::to_string(count):"";
 const float step=std::min(1.19f,3.52f/std::max(1,int(digits.size())));
 for(int d=0;d<10;d++)for(int k=0;k<10;k++){
  char name[]="FCDigit00";name[7]+=char(d);name[8]+=char(k);
  bool on=d<int(digits.size())&&digits[d]-'0'==k;
  lens(name,on?step:0.f,{(d-(int(digits.size())-1)*.5f)*step,-depth[body],0});
 }
 lens("FCZero",count?0.f:1.19f,{0,-depth[body],0});
 lens("FCFlow0",0);lens("FCFlow1",0);
 scene::update(node);
 return ok;
}
bool hold(void* rig,int which,bool circle){
 cancel();scan();
 if(!active()||!rig||!transfer||unsigned(which)>=2||build_adapter::grabbedHand()==which)return false;
 hand.holder="FCRepairHand";hand.attachment=hand.holder+"|"+model;
 hand.inserted=number(insert,hand.holder.c_str())!=0;
 if(hand.inserted)hand.attached=number(attach,hand.attachment.c_str())!=0;
 auto node=hand.attached?scene::find(rig,hand.holder.c_str()):nullptr;
 if(!node||!hand.pin.attach(node)||!display(node,stock.total,kind())){cancel();return false;}
 cullNode(node,true);
 side=which;circleHold=circle;lastCount=stock.total;lastKind=kind();
 log("RACES robot cell hand=%d circle=%d supply=%d",which,circle,stock.total);
 if(!stock.total)sound(3);
 else tell(which?"Touch cell to left forearm":"Touch cell to right forearm");
 return true;
}
void orient(scene::Transform& pose,Vec right,Vec facing,Vec up){
 for(int j=0;j<3;j++){
  auto v=j==0?right:j==1?facing:up;
  pose.r[0][j]=v.x;pose.r[1][j]=v.y;pose.r[2][j]=v.z;
 }
}
bool place(void* rig,int which){
 using namespace wrist_controls;
 auto wrist=scene::find(rig,which?"Bip01 L Hand":"Bip01 R Hand");
 auto elbow=scene::find(rig,which?"Bip01 L Forearm":"Bip01 R Forearm");
 auto grip=scene::find(rig,which?"Bip01 R Hand":"Bip01 L Hand"),head=scene::find(rig,"Bip01 Head");
 auto index=scene::find(grip,which?"Bip01 R Finger1":"Bip01 L Finger1");
 auto little=scene::find(grip,which?"Bip01 R Finger4":"Bip01 L Finger4");
 if(!wrist||!elbow||!grip||!head||!index||!little)return false;
 const Vec palm=scene::palm(rig,which),arm=scene::world(wrist).p;
 Vec up,right,facing,along;
 if(!normalized(scene::world(elbow).p-arm,along)||
    !normalized(scene::world(index).p-scene::world(little).p,up)||
    !normalized(scene::cross(palm-scene::world(head).p,up),right)||
    !normalized(scene::cross(up,right),facing))return false;
 scene::Transform pose{};
 orient(pose,right,facing,up);
 constexpr float tip[]={2.59f,3.36f,3.36f,4.11f};
 // A Protectron's three metal pincers are much thicker than human
 // fingers. Grip at the lower edge so the inventory readout stays clear.
 pose.scale=1.f;
 pose.p=palm+up*(kind()==0?4.26f:4.01f)-facing*.90f+right*(which?-1.f:1.f);
 terminal=pose.p+up*tip[kind()];
 const float length=scene::distance(arm,scene::world(elbow).p);
 if(length<.075f*AssetUnitsPerMetre||length>.60f*AssetUnitsPerMetre)return false;
 target=arm+along*std::clamp(dot(terminal-arm,along),length*.32f,length*.76f);
 range=scene::distance(terminal,target)/AssetUnitsPerMetre;
 return finite(pose.p)&&std::isfinite(range)&&scene::setWorld(hand.pin.node,pose);
}
void flow(){
 using namespace wrist_controls;
 if(!hand.pin.node)return;
 Vec up,right;
 const Vec delta=target-terminal;
 const bool visible=contact.start&&normalized(delta,up)&&
     normalized(scene::cross(axis(scene::world(hand.pin.node),1),up),right);
 for(int i=0;i<2;i++){
  auto bolt=scene::find(hand.pin.node,i?"FCFlow1":"FCFlow0");
  if(!bolt)continue;
  bool on=visible&&i==int((contact.elapsed/75)%2);
  cullNode(bolt,!on);
  if(on){
   scene::Transform spark{};
   orient(spark,right,scene::cross(up,right),up);
   spark.scale=std::max(.1f,scene::distance(terminal,target)-1.1f);
   spark.p=terminal;scene::setWorld(bolt,spark);
  }else scene::local(bolt).scale=.0001f;
 }
}
void tick(void* rig,ULONGLONG now,bool usable,const Input& inputNow){
 const bool bot=active();
 route(bot);
 if(!bot){if(hand.pin.node)cancel();stock={};nextRead=0;return;}
 scan(now);
 if(selectorOpen&&openHand==0&&!items.empty()&&items.front().powerCell){
  auto& cell=items.front();
  if(cell.count!=stock.total||cell.form!=forms[stock.next>=0?stock.next:0]){
   cell=wheelCellItem();
   if(!page&&previews[0].pin.node)display(previews[0].pin.node,cell.count,kind());
  }
 }
 int grab=stim_grab::take();
 if(!usable||!rig){cancel();return;}
 if(unsigned(grab)<2&&!hand.pin.node)hold(rig,grab,true);
 if(!hand.pin.node)return;
 const int h=side.load();
 if(unsigned(h)>=2||build_adapter::grabbedHand()==h||
    (inputNow.h[1].secondary&&!previous.h[1].secondary)||
    (circleHold?inputNow.h[h].grip<.30f:
      (inputNow.h[h].grip>.65f&&previous.h[h].grip<=.65f))||!place(rig,h)){
  cancel();return;
 }
 cullNode(hand.pin.node,false);
 const int before=int(contact.elapsed/125);
 auto event=contact.step(now,range,stock.next);
 if(event==Contact::Connect)sound(1);
 if(event==Contact::Interrupt)sound(0);
 if(event==Contact::Commit){
  const auto result=repair(contact.source);
  tell(result);
 }else if(int(contact.elapsed/125)>before)pulse[1-h]=(37<<8)|unsigned(66+14*before);
 if(lastCount!=stock.total||lastKind!=kind()){
  display(hand.pin.node,stock.total,kind());
  lastCount=stock.total;lastKind=kind();
 }
 flow();
}
}
