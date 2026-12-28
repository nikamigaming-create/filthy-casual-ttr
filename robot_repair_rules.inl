// What repairs a robot and what it costs, for the headset and the flat game.
// Called on the game thread. The host defines sound(): what the player hears
// and feels at a tone. No new inventory forms or dropped references.
namespace robot_repair {
using namespace robot_power;
Script *transfer=nullptr,*effects=nullptr,*injectorGate=nullptr;
bool pausedHere=false;
Form* forms[sourceCount]{};
unsigned autoStim=0,autoSuper=0;
Supply stock;
ULONGLONG nextRead=0;
bool active(){return playable_races::available&&playable_races::current==3;}
bool stimulant(unsigned id){return id==0x15169||id==0xccef2||id==autoStim||id==autoSuper;}
void initRules(){
 for(int i=0;i<sourceCount;i++){
  auto id=sources[i].id;
  if(id<0x1000){
   char q[100]{};
   sprintf_s(q,"GetFormFromMod \"GunRunnersArsenal.esm\" \"%06X\"",id);
   id=playable_races::formId(compile("GRA power",q,true));
  }
  if(id)forms[i]=race_host::lookup(id);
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
ref fcSound
begin function {fcTone}
 if fcTone == 1
  ; WPNPistolLaserCharge
  let fcSound := GetFormFromMod "FalloutNV.esm" "17242A"
 elseif fcTone == 2
  ; OBJSwitchElectricalBoxOn
  let fcSound := GetFormFromMod "FalloutNV.esm" "036C19"
 elseif fcTone == 3
  ; WPNRechargerFail
  let fcSound := GetFormFromMod "FalloutNV.esm" "173E72"
 else
  ; OBJSwitchElectricalBoxOff
  let fcSound := GetFormFromMod "FalloutNV.esm" "036C1A"
 endif
 PlaySound fcSound
end)FC");
 log("RACES charger init transfer=%d sound=%d EC=%d optimized=%d",transfer!=nullptr,effects!=nullptr,forms[0]!=nullptr,forms[12]!=nullptr);
}
void pauseInjector(bool bot,bool exiting){
 // Never enable an injector that was already disabled by another mod.
 if(bot)pausedHere=number(injectorGate,1)>0;
 else{
  if(pausedHere&&!exiting)number(injectorGate,0);
  pausedHere=false;
 }
}
void scan(ULONGLONG now=0){
 if(now&&now<nextRead)return;
 stock={};
 if(!active()){nextRead=0;return;}
 nextRead=(now?now:GetTickCount64())+450;
 for(int i=0;i<sourceCount;i++)if(forms[i])stock.add(i,int(number(getCount,forms[i])));
}
void sound(int tone);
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
}
