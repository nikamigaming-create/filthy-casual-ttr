// The rules of the races, for the field inventory plugin and for the flat one.
// All NVSE calls run on the game thread. race_host says where it runs:
// supported() accepts the game and its headset program, headset tells whether
// there are tracked hands and a camera inside the head.
namespace playable_races {
constexpr const char* labels[]={"Human","Wasteland Ghoul","Super Mutant","Protectron",
 "Glowing Ghoul","Nightkin","Army Bot","Ash Ghoul","Iron Mutant","Rust Bucket",
 "Pale Ghoul","Battle Mutant","Rescue Bot","Marked Ghoul","Metro Bot","Outcast Bot","Cowboy Bot",
 "Vault Mutant","Nightkin Scout"};
constexpr const char* styles[]={"","","SuperMutant","Protectron","","Nightkin","Army",
 "","Iron","Rust","","War","Rescue","","Metro","Outcast","Cowboy","Vault","Scout"};
constexpr int families[]={0,1,2,3,1,2,3,1,2,3,1,2,3,1,3,3,3,2,2};
// A single-shape biped slot gets renamed to its native slot and form ID.
// Recognise those by material. Multi-shape torsos retain our own marker.
constexpr const char* surfaces[]={"","",
 "textures\\creatures\\smspinebreaker\\SM_1_D_1024_D.dds","textures\\creatures\\protectron\\Protectron.dds","",
 "textures\\creatures\\smspinebreaker\\SM3D1024_D.dds","textures\\creatures\\protectron\\Protectron(Army).dds","",
 "textures\\creatures\\smspinebreaker\\SM_2_D_1024_D.dds","textures\\FilthyCasual\\Races\\Rust.dds","",
 "textures\\FilthyCasual\\Races\\War.dds","textures\\FilthyCasual\\Races\\Rescue.dds","",
 "textures\\FilthyCasual\\Races\\Metro.dds","textures\\creatures\\protectron\\Protectron(BOSOutcast).dds",
 "textures\\FilthyCasual\\Races\\Cowboy.dds",
 "textures\\creatures\\smspinebreaker\\SMSpineBreaker.dds",
 "textures\\creatures\\smspinebreaker\\SM3D1024_D.dds"};
constexpr int count=sizeof(labels)/sizeof(labels[0])-1;
static_assert(count==18&&sizeof(families)/sizeof(families[0])==count+1&&sizeof(styles)==sizeof(labels));
static_assert(sizeof(surfaces)==sizeof(labels));
int family(int look){return look>=0&&look<=count?families[look]:-1;}
int perkForLook(int look){return look==5||look==18?4:family(look);}
constexpr const char* path="RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_list_item:";
Script *race=nullptr,*page=nullptr,*editor=nullptr,*portrait=nullptr,*title=nullptr,*mark=nullptr,
       *repaint=nullptr,*refresh=nullptr,*rads=nullptr,*absorb=nullptr,*isChild=nullptr,*nursery=nullptr;
Script *pick=nullptr,*focus=nullptr,*up=nullptr,*down=nullptr,*chassis=nullptr,*refit=nullptr;
Script *claim=nullptr,*claimed=nullptr,*checkFit=nullptr,*bindLoot=nullptr,*loot=nullptr;
Script *unwear=nullptr,*interlock=nullptr,*bindInterlock=nullptr;
bool hasKit=false,lootRegistered=false;
Script* resize=nullptr;
// A race is chosen once, at the start of a game. The save carries the mark.
Script *chosen=nullptr,*choose=nullptr,*adopt=nullptr,*press=nullptr;
bool locked=false,adopted=false;
int pageBefore=-1;
ULONGLONG passAt=0;
bool fullSize=true,grown=false;ULONGLONG sizeAt=0;
unsigned raceIds[2][count]{};
int rows[count+1]{};
Script *dadRace[4]{},*restoreDad[4]{};
bool available=false,decorated=false,editing=false,child=false;
int current=-1,worn=-1,preview=-1;
bool released=false;
int follow=0,lastRow=-1;
ULONGLONG followBy=0;
ULONGLONG checkAt=0,perkAt=0,gearAt=0;
double previousRads=-1;

unsigned formId(Script* read){
 Element e{};
 unsigned result=call(read,e)&&e.type==2&&e.value.form?e.value.form->id:0;
 release(e);
 return result;
}
int identify(unsigned id){
 for(auto& group:raceIds)for(int i=0;i<count;i++)if(group[i]==id)return i+1;
 return id?0:-1;
}

void init(){
 if(!race_host::present()||!number(compile("race module","IsModLoaded \"FCPlayableRaces.esp\"",true)))return;
 if(!race_host::supported()){log("RACES unsupported host or executable");return;}
 for(int i=0;i<count;i++){
  for(int age=0;age<(i<4?3:2);age++){
   char query[100]{};
   const int form=age==2?0x850+i:(i<16?0x800:0x920)+age*16+i%16;
   sprintf_s(query,"GetFormFromMod \"FCPlayableRaces.esp\" \"%06X\"",form);
   unsigned id=formId(compile("race form",query,true));
   if(!id){log("RACES missing current records, rebuild FCPlayableRaces.esp");return;}
   if(age<2)raceIds[age][i]=id;
  }
 }
 race=compile("live race","player.GetRace",true);
 chosen=compile("race chosen","player.AuxVarGetFlt \"_FCRaceChosen\"",true);
 choose=compile("choose race","begin function {}\nplayer.AuxVarSetFlt \"_FCRaceChosen\" 1\nend");
 // A save from before this mark keeps its race too, unless its story has
 // not come to the Reflectron or the Gene Projector yet.
 // The game forgets most editor names once it has loaded. Forms go by number.
 adopt=compile("race of an older save",R"FC(begin function {}
 ref fcReflectron
 ref fcGeneProjector
 let fcReflectron := GetFormFromMod "FalloutNV.esm" "104C1C"
 let fcGeneProjector := GetFormFromMod "FalloutNV.esm" "01F388"
 if GetStage fcReflectron >= 36 || GetStage fcGeneProjector >= 60 || player.GetLevel > 1
  player.AuxVarSetFlt "_FCRaceChosen" 1
 endif
end)FC");
 press=compile("press menu button",R"FC(string_var tilePath
begin function {tilePath}
 SetFunctionValue (ClickMenuButton "$tilePath" 1)
end)FC");
 const bool childhood=number(compile("Vault 101 childhood","IsModLoaded \"Fallout3.esm\"",true))!=0;
 isChild=compile("child check",childhood?"player.IsChild || player.GetScale < 0.999 || GetQuestRunning CG03":
                 "player.IsChild || player.GetScale < 0.999",true);
 // CG00 and the Vault exit copy the player's race onto four human story
 // actors. Their FaceGen cannot draw the fixed creature heads. Only repair
 // an exact match to our forms, using the original birth actor as the donor.
 const char* fathers[]={"CG01DadREF","CG02DadREF","CG03DadREF","MQDadREF"};
 for(int i=0;i<4&&childhood;i++){
  std::string ref=fathers[i];
  dadRace[i]=compile("father race",(ref+".GetRace").c_str(),true);
  std::string script="begin function {}\n"
   " if CG00DadREF.GetIsRace CaucasianOld\n"
   "  "+ref+".MatchRace CG00DadREF\n"
   "  "+ref+".AgeRace 1\n"
   "  "+ref+".MatchFaceGeometry CG00DadREF 100\n"
   "  if "+ref+".GetParentCell == player.GetParentCell\n"
   "   "+ref+".Update3D\n"
   "  endif\n"
   "  SetFunctionValue 1\n"
   " endif\nend";
  restoreDad[i]=compile("father appearance",script.c_str());
  if(!dadRace[i]||!restoreDad[i])return;
 }
 // Stand a mutant up to full height. TTWVR scales the eye line and the reach
 // with the actor, so the saved seat height must not be raised as well.
 // The mark travels with the save, so only
 // a scale this feature set is ever undone. Any other scale has another owner.
 resize=compile("mutant size",R"FC(int grow
begin function {grow}
 float now
 let now := player.GetScale
 if grow
  if now > 0.999 && now < 1.001
   player.AuxVarSetFlt "_FCMutantSize" 1
   player.SetScale 1.2
   SetFunctionValue 1
  elseif now > 1.199 && now < 1.201 && player.AuxVarGetFlt "_FCMutantSize"
   SetFunctionValue 1
  endif
 elseif player.AuxVarGetFlt "_FCMutantSize"
  if now > 1.199 && now < 1.201
   player.SetScale 1
  endif
  player.AuxVarSetFlt "_FCMutantSize" 0
 endif
end)FC");
 // TTWVR renders hands alone below 60%. Match only CG01's exact scale
 // in the nursery. The quest still owns the reset to 1 before AgeRace.
 if(childhood)nursery=compile("nursery scale",R"FC(begin function {}
 if player.GetInCell Vault101d && GetStage CG01 < 100
  if player.GetScale > 0.399 && player.GetScale < 0.401
   player.SetScale 0.60
   SetFunctionValue 1
  endif
 endif
end)FC");
 editor=compile("character menu","MenuMode 1036",true);
 page=compile("race page","GetUIFloat \"RaceSexMenu/user0\"",true);
 // TTR scales Neck1 down in the third-person tree to keep it out of the
 // first-person camera. RaceSexMenu reuses that tree for its circular mirror.
 // Touch only the hidden scale during the menu. TTR resumes on return to play.
 portrait=compile("portrait",R"FC(begin function {}
 float s
 let s := player.GetNifScale "Bip01 Neck1" 1
 if s > 0 && s < 0.002
  player.SetNifScale "Bip01 Neck1" 1 1
 endif
 let s := player.GetNifScale "Bip01 Head" 1
 if s > 0 && s < 0.002
  player.SetNifScale "Bip01 Head" 1 1
 endif
end)FC");
 title=compile("read race button",R"FC(string_var tilePath
begin function {tilePath}
 SetFunctionValue (GetUIString "$tilePath")
end)FC");
 // JIP's GetUIString and SetUIFloatGradual walk sibling lists in the
 // same order. xNVSE's SetUIFloat enumerates duplicate names in reverse.
 mark=compile("mark race button",R"FC(string_var tilePath
int value
begin function {tilePath,value}
 SetUIFloatGradual "$tilePath" value
end)FC");
 // Use the same native row for a direct press and the horizontal shortcut.
 // Only a full editor that has actually visited the race list may cycle.
 pick=compile("select look",R"FC(string_var tilePath
begin function {tilePath}
 int prior
 int ok
 let prior := GetUIFloat "RaceSexMenu/user0"
 if prior != 1
  SetUIFloatGradual "RaceSexMenu/user0" 1
 endif
 let ok := ClickMenuButton "$tilePath" 1
 if prior != 1
  SetUIFloatGradual "RaceSexMenu/user0" prior
 endif
 SetFunctionValue ok
end)FC");
 // A button dispatch changes the portrait and the selected square, but
 // not the native list's controller focus. Use the menu's own arrow events
 // so a subsequent A and the next vertical step see the new row.
 focus=compile("race list focus","GetActiveUIComponentName",true);
 up=compile("race list up","begin function {}\nMenuTapKey 200\nend");
 down=compile("race list down","begin function {}\nMenuTapKey 208\nend");
 // The existing player can enter the mirror with a cached invisible head.
 // Dispatch the slider's *existing* integral value to its normal FaceGen
 // handler once, in one game-thread call. The extra step lives only in the
 // UI tile and is never sent to the player. No sex, race or preset change.
 // TTW 3.4: the same slider is #2 in xNVSE and #47 in JIP. Prove the
 // mapping with a private tile trait before touching the value or page.
 repaint=compile("refresh mirror",R"FC(begin function {}
 float v
 int previousPage
 int refreshed
 let previousPage := GetUIFloat "RaceSexMenu/user0"
 SetUIFloatGradual "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/_fcMirror" 31
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/_fcMirror" != 31
  return
 endif
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user0" != 2
  return
 endif
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user2" != 1
  return
 endif
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user3" != 10
  return
 endif
 let v := GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user1"
 if v < 1 || v > 10 || v != floor v
  return
 endif
 SetUIFloatGradual "RaceSexMenu/user0" 2
 if v < 10
  SetUIFloatGradual "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/user1" (v + 1)
  let refreshed := ClickMenuButton "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/RSM_slider_arrow_left" 1
 else
  SetUIFloatGradual "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/user1" (v - 1)
  let refreshed := ClickMenuButton "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/RSM_slider_arrow_right" 1
 endif
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user1" != v
  SetUIFloatGradual "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/user1" v
  let refreshed := 0
 endif
 SetUIFloatGradual "RaceSexMenu/user0" previousPage
 SetFunctionValue refreshed
end)FC");
 refresh=compile("apply race perk",R"FC(int species
int fcBareHands
ref ability
ref leftHandItem
ref fcPipBoyGlove
int n
begin function {species,fcBareHands}
 let fcPipBoyGlove := GetFormFromMod "FalloutNV.esm" "025B83"
 let n := 1
 while n <= 4
  if n == 1
   let ability := GetFormFromMod "FCPlayableRaces.esp" "000850"
  elseif n == 2
   let ability := GetFormFromMod "FCPlayableRaces.esp" "000851"
  elseif n == 3
   let ability := GetFormFromMod "FCPlayableRaces.esp" "000852"
  else
   let ability := GetFormFromMod "FCPlayableRaces.esp" "000853"
  endif
  if player.HasPerk ability
   if species != n
    player.RemovePerk ability
   endif
  elseif species == n
   player.AddPerk ability
  endif
  let n += 1
 loop
 if fcBareHands
  if player.GetEquipped fcPipBoyGlove
   player.UnequipItem fcPipBoyGlove 0 1
   player.AuxVarSetFlt "_FCGloveWasWorn" 1
  endif
 elseif player.AuxVarGetFlt "_FCGloveWasWorn"
  let leftHandItem := player.GetEquippedObject 3
  if eval leftHandItem
   ; Respect a newer choice of handwear, including a suit covering the hand.
   player.AuxVarSetFlt "_FCGloveWasWorn" 0
  elseif player.GetItemCount fcPipBoyGlove
   player.EquipItem fcPipBoyGlove 0 1
   if player.GetEquipped fcPipBoyGlove
    player.AuxVarSetFlt "_FCGloveWasWorn" 0
   endif
  endif
 endif
 SetFunctionValue 1
end)FC");
 // The engine replaces the race mesh when it equips an outfit. Keep all
 // native inventory, condition, quest and DT effects. Resolve just the
 // player's visible slot synchronously, then put the original model path
 // back before returning to the game. Never touch the device or weapon.
 // Mode 1 identifies a slot that needs fitting, 2 restores stock.
 const std::string fittedStyle=R"FC( if slot == 3
  let style += "LeftHand"
 elseif slot == 4
  let style += "RightHand"
 elseif GetArmorDT garment > 0
  let grade := GetArmorClass garment
  if grade == 3
   let style += "Heavy"
  elseif grade == 2
   let style += "Medium"
  else
   let style += "Light"
  endif
 else
  let style += "Body"
 endif
 let marker := "FCM" + style
)FC";
 chassis=compile("fitted player gear",(R"FC(int slot
int fcFitMode
string_var style
string_var node
string_var diffuse
begin function {slot,fcFitMode,style,node,diffuse}
 ref garment
 ref attachments
 int grade
 int fcParts
 int fcIndex
 int fcAddon
 array_var maps
 string_var marker
 let garment := player.GetEquippedObject slot
 ; A few stock jackets supply gloves as ARMA entries, not equipped
 ; objects. Refit those parts by identity. Removing their parent list
 ; causes the game to reattach human hands on the following frame.
 if eval !garment && slot != 2
  let garment := player.GetEquippedObject 2
  if eval !garment || ((GetEquipmentSlotsMask garment) & 31) != 4
   return
  endif
  let attachments := GetBipedModelList garment
  if eval !attachments
   return
  endif
  let fcIndex := ListGetCount attachments
  if fcIndex > 64
   return
  endif
  while fcIndex > 0
   let fcIndex -= 1
   let garment := ListGetNthForm attachments fcIndex
   if eval garment && (IsArmorAddon garment) && ((GetEquipmentSlotsMask garment) == (1 << slot))
    let fcAddon := 1
    break
   endif
  loop
  if fcAddon == 0
   return
  endif
 endif
 if eval !garment
  return
 endif
 ; Keep full costumes made from a single model intact. Extra accessory
 ; flags on a normal jacket are harmless.
 let fcParts := (GetEquipmentSlotsMask garment) & 31
 if fcParts != 4 && fcParts != 8 && fcParts != 16
  return
 endif
 if fcFitMode == 2
  player.ReloadEquippedModels slot
  return
 endif
 if slot != 2
  let maps := player.GetBlockTextureSet (node + (GetFormIDString garment))
  if eval (ar_size maps) > 0
   if eval maps[0] == diffuse
    return
   endif
  endif
 endif
)FC" + fittedStyle + R"FC( if eval ModelHasBlock player "$marker"
  sv_Destruct marker
  return
 endif
 sv_Destruct marker
 SetFunctionValue garment
end)FC").c_str());
 refit=compile("player model reload",(R"FC(ref garment
int slot
string_var style
string_var node
string_var diffuse
begin function {garment,slot,style,node,diffuse}
 int sex
 int grade
 int fcAddon
 string_var original
 string_var model
 string_var marker
 array_var maps
 let fcAddon := IsArmorAddon garment
)FC" + fittedStyle + R"FC( let sex := player.GetIsSex Female
 let model := "FilthyCasual\Races\" + style + ".nif"
 let original := GetBipedModelPath sex garment
 if eval sex && !(sv_Length original)
  let sex := 0
  let original := GetBipedModelPath sex garment
 endif
 if eval (sv_Length model) && (sv_Length model) < 128 && (sv_Length original) && (sv_Length original) < 128
  if fcAddon
   SetBipedModelPathEX "%z" model sex garment
  else
   SetBipedModelPathAlt garment sex "%z" model
  endif
  if eval (GetBipedModelPath sex garment) == model
   player.ReloadEquippedModels slot
   if fcAddon
    SetBipedModelPathEX "%z" original sex garment
   else
    SetBipedModelPathAlt garment sex "%z" original
   endif
   if eval (GetBipedModelPath sex garment) != original
    SetFunctionValue -1
   elseif fcAddon
    let maps := player.GetBlockTextureSet (node + (GetFormIDString garment))
    if eval (ar_size maps) > 0 && maps[0] == diffuse
     SetFunctionValue 1
    else
     SetFunctionValue 2
    endif
   elseif eval slot == 2 && !(ModelHasBlock player "$marker")
    SetFunctionValue 2
   else
    SetFunctionValue 1
   endif
  else
   SetFunctionValue -2
  endif
 endif
 sv_Destruct original model marker
end)FC").c_str());
 // The three new biped slots belong only to the mutant family. Keep a
 // lootable item in inventory if a player changes family with it equipped.
 checkFit=compile("mutant equipment",R"FC(begin function {}
 ref item
 int slot
 int removed
 let slot := 2
 while slot <= 19
  let item := player.GetEquippedObject slot
  if eval item && (GetSourceModIndex item) == (GetModIndex "FCPlayableRaces.esp")
   player.UnequipItem item 0 1
   let removed := 1
  endif
  if slot == 2
   let slot := 18
  else
   let slot += 1
  endif
 loop
 SetFunctionValue removed
end)FC");
 claimed=compile("claimed kit","player.AuxVarGetFlt \"_FCMutantKit\"",true);
 claim=compile("mutant kit",R"FC(begin function {}
 ref torso
 ref arm
 ref legs
 if player.AuxVarGetFlt "_FCMutantKit"
  return
 endif
 let torso := GetFormFromMod "FCPlayableRaces.esp" "000A00"
 let arm := GetFormFromMod "FCPlayableRaces.esp" "000A03"
 let legs := GetFormFromMod "FCPlayableRaces.esp" "000A06"
 if eval torso && arm && legs
  player.AddItem torso 1 1
  player.AddItem arm 1 1
  player.AddItem legs 1 1
  player.AuxVarSetFlt "_FCMutantKit" 1
  SetFunctionValue 1
 endif
end)FC");
 // Catch starting clothes, equipment already worn at a race change and
 // quest-forced equips. Never destroy, transfer or rewrite the item.
 unwear=compile("sealed robot armor",R"FC(begin function {}
 ref fcGarment
 ref fcPipBoy
 ref fcPipBoyGlove
 int fcSlot
 int fcRemoved
 let fcPipBoy := GetFormFromMod "FalloutNV.esm" "015038"
 let fcPipBoyGlove := GetFormFromMod "FalloutNV.esm" "025B83"
 let fcSlot := 0
 while fcSlot < 20
  if fcSlot != 6 && fcSlot != 5
   let fcGarment := player.GetEquippedObject fcSlot
   if eval fcGarment && fcGarment != fcPipBoy && (GetType fcGarment) == (GetType fcPipBoyGlove)
    if eval fcGarment == fcPipBoyGlove
     player.AuxVarSetFlt "_FCGloveWasWorn" 1
    endif
    player.UnequipItem fcGarment 0 1
    let fcRemoved += 1
   endif
  endif
  let fcSlot += 1
 loop
 SetFunctionValue fcRemoved
end)FC");
 interlock=fc::nvse::loadFunction(*scripts,"Races/RobotInventory");
 bindInterlock=compile("register robot inventory",R"FC(ref handler
begin function {handler}
 SetFunctionValue (SetEventHandler "ShowOff:OnPreActivateInventoryItem" handler)
end)FC");
 loot=fc::nvse::loadFunction(*scripts,"Races/MutantLoot");
 bindLoot=compile("register mutant loot",R"FC(ref handler
begin function {handler}
 SetFunctionValue (SetEventHandler "OnDeath" handler)
end)FC");
 log("RACES equipment claim=%d claimed=%d fit=%d loot=%d register=%d",
     claim!=nullptr,claimed!=nullptr,checkFit!=nullptr,loot!=nullptr,bindLoot!=nullptr);
 rads=compile("radiation dose","player.GetAV RadiationRads",true);
 absorb=compile("absorb exposure",R"FC(float dose
int ghoul
begin function {dose,ghoul}
 float reduction
 float baseline
 let baseline := player.GetAV RadiationRads - dose
 let reduction := 0 - dose
 player.ModAV RadiationRads reduction
 ; World exposure goes into the damage component even at 100 resistance.
 ; Restore only the part that was not a temporary ModAV increase.
 let reduction := player.GetAV RadiationRads - baseline
 if reduction > 0.0001
  player.RestoreAV RadiationRads reduction
 endif
 if ghoul
  let dose *= 0.5
  player.RestoreAV Health dose
 endif
 SetFunctionValue (player.GetAV RadiationRads)
end)FC");
 available=race&&isChild&&(nursery||!childhood)&&chosen&&choose&&adopt&&press&&editor&&page&&portrait&&title&&mark&&repaint&&refresh&&rads&&absorb&&pick&&focus&&up&&down&&chassis&&refit&&checkFit&&claim&&claimed;
 available=available&&unwear&&interlock&&bindInterlock;
 log("RACES initialized=%d interlock=%d",available,interlock!=nullptr);
}
void reset(){
 current=worn=preview=-1;previousRads=-1;child=editing=decorated=released=hasKit=lootRegistered=locked=adopted=false;
 checkAt=perkAt=gearAt=sizeAt=passAt=0;grown=false;pageBefore=-1;
 follow=0;
 for(auto& row:rows)row=-1;
}
void decorate(){
 // List length changes with sex, hair packs and presets. Bind by identity,
 // once per entry, without taking ownership of tiles or changing the labels.
 unsigned seen=0;
 for(auto& row:rows)row=-1;
 for(int i=0;i<256&&seen!=(1u<<count)-1;i++){
  std::string base=path+std::to_string(i);
  auto label=string(title,(base+"/string").c_str());
  for(int j=1;j<=count;j++)if(label==labels[j]){
   rows[j]=i;
   number(mark,(base+"/_fcSpecies").c_str(),family(j));
   seen|=1u<<(j-1);
  }
 }
 decorated=true;
 // The looks change with a stick of the headset. A mouse picks them in the list.
 number(mark,"RaceSexMenu/_fcCycle",int(race_host::headset&&seen==(1u<<count)-1));
 log("RACES native buttons=%u",seen);
}
void followRow(ULONGLONG now,const Hand& hand,bool tracked){
 // JIP numbers the active component from the bottom of the *current*
 // list. GetUIString also includes all the hidden lists. In TTW 3.4 the
 // last race is Wasteland Ghoul. Its full tile index changes with Hair.
 if(!follow)return;
 if(!tracked||std::abs(hand.y)>.4f||now>followBy||rows[1]<0||rows[follow]<rows[1]){
  follow=0;
  return;
 }
 const int wanted=rows[follow]-rows[1];
 std::string active=string(focus);
 int at=0;
 if((active!="RSM_list_item"&&sscanf_s(active.c_str(),"RSM_list_item:%d",&at)!=1)
    ||at<0||at>63||wanted>63||at==wanted){
  follow=0;
  return;
 }
 // NVSE merges same-frame taps. Advance by one confirmed row, without
 // repeating a tap when the game is slow to consume a controller update.
 if(at!=lastRow){
  lastRow=at;
  number(at<wanted?up:down);
 }
}
void cycle(int activePage,const Hand& hand,bool tracked){
 if(!tracked||preview<1||activePage<1||activePage>3||rows[preview]<0||
    (activePage!=1&&family(preview)==1)){
  released=false;
  return;
 }
 if(std::abs(hand.x)<.3f&&std::abs(hand.y)<.3f)released=true;
 if(!released||std::abs(hand.x)<.72f||std::abs(hand.y)>.4f)return;
 released=false;
 int next=preview;
 do next=(next-1+(hand.x>0?1:count-1))%count+1;
 while(family(next)!=family(preview));
 if(rows[next]<0)return;
 std::string base=path+std::to_string(rows[next]);
 // The native Hair list rebuilds the pool of same-named tiles, for
 // example when a female switches from a ghoul to a fixed head. Never
 // press a stale index, even if the editor remained open throughout.
 if(string(title,(base+"/string").c_str())!=labels[next]){
  decorate();
  if(rows[next]<0)return;
  base=path+std::to_string(rows[next]);
  if(string(title,(base+"/string").c_str())!=labels[next])return;
 }
 const int result=int(number(pick,base.c_str()));
 if(result){
  follow=next;
  lastRow=-1;
  followBy=0;
 }
 log("RACES cycle=%d result=%d",next,result);
}
void openEditor(){
 locked=number(chosen)!=0;
 // The portrait of the flat game is framed for human height. A tall mutant stands up again after the menu.
 if(!race_host::headset&&grown){
  number(resize,0);
  grown=false;
 }
}
void passRacePage(ULONGLONG now){
 // The same menu may come up later, at a face changer or the Vault door.
 // Face and hair stay open there. The race list is passed over both ways.
 if(now<passAt)return;
 passAt=now+250;
 const bool back=pageBefore>1;
 const bool pressed=number(press,back?"RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_back_button":
                                     "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_next_button")!=0;
 log("RACES chosen before, race page passed back=%d pressed=%d",back,pressed);
}
void shell(int look,ULONGLONG now){
 if(now<gearAt)return;
 gearAt=now+225;
 if(family(look)==3){
  if(int removed=int(number(unwear)))log("RACES robot returned %d equipped parts to inventory",removed);
  return;
 }
 if(family(look)!=2&&number(checkFit))tell("Only a super mutant can wear that armor.");
 if(family(look)<2)return;
 constexpr const char* nodes[]={"UpperBody ","LeftHand ","RightHand "};
 for(int i=0;i<3;i++){
  Element e{};
  Form* garment=call(chassis,e,i+2,1,styles[look],nodes[i],surfaces[look])&&e.type==2?e.value.form:nullptr;
  release(e);
  if(!garment)continue;
  const int changed=biped_model::fitted(garment,i+2,[&](){
   return int(number(refit,garment,i+2,styles[look],nodes[i],surfaces[look]));
  });
  if(changed){
   log("RACES shell %d slot %d reload=%d",look,i+2,changed);
   if(changed<0){gearAt=~0ull;return;}
   if(changed==2)gearAt=now+3000;
  }
 }
}
void tick(ULONGLONG now,bool inMenu,const Input& xr,bool tracked,bool onFoot){
 if(!available)return;
 if(!adopted){
  adopted=true;
  number(adopt);
 }
 if(inMenu){
  if(number(editor)){
   if(!editing)openEditor();
   editing=true;
   if(race_host::headset)number(portrait);
   const int activePage=int(number(page));
   if(activePage==1){
    if(locked)passRacePage(now);
    else if(!decorated)decorate();
   }else{
    decorated=false;
    pageBefore=activePage;
   }
   if(activePage<=3){
    const int choice=identify(formId(race));
    if(choice!=preview){
     if(race_host::headset&&preview<0&&choice>=0&&(activePage==0||activePage==2)&&
        string(title,"RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/string")=="Age")
      log("RACES refreshed mirror=%d",int(number(repaint)));
     preview=choice;
     number(mark,"RaceSexMenu/_fcPreview",std::max(0,family(choice)));
     number(mark,"RaceSexMenu/_fcLook",std::max(0,choice));
     number(mark,"RaceSexMenu/_fcPerk",std::max(0,perkForLook(choice)));
     log("RACES preview=%d",choice);
    }
    if(!locked)cycle(activePage,xr.h[1],tracked);
    if(activePage==1&&follow){
     if(!followBy)followBy=now+1250;
     followRow(now,xr.h[1],tracked);
    }
    if(activePage==0)follow=0;
   }
  }
  return;
 }
 if(editing){
  number(choose);
  pageBefore=-1;passAt=0;
  editing=locked=decorated=released=false;preview=-1;follow=0;checkAt=perkAt=gearAt=0;
  for(auto& row:rows)row=-1;
 }
 if(now<checkAt)return;
 checkAt=now+125;
 const unsigned id=formId(race);
 const int look=identify(id),index=family(look);
 if(index<0)return;
 if(!lootRegistered){
  lootRegistered=true;
  if(loot&&bindLoot)log("RACES loot registration=%d",int(number(bindLoot,loot)));
  log("RACES inventory registration=%d",int(number(bindInterlock,interlock)));
 }
 bool young=look>0&&id==raceIds[1][look-1];
 if(worn!=look||young!=child){
  log("RACES committed=%08X family=%d look=%d child=%d",id,index,look,young);
  // Restore using the same slot filter as fitting. The game still owns
  // any scripted full-body costume that was never fitted by this plugin.
  if(current==2&&index<2)
   for(int slot=2;slot<=4;slot++)number(chassis,slot,2,"","","");
  hasKit=index==2&&number(claimed)>0;
  current=index;worn=look;child=young;previousRads=-1;perkAt=gearAt=0;
 }
 if(now>=perkAt){
  number(refresh,perkForLook(look),int(index>=2||look==4));
  for(int i=0;i<4;i++){
   if(identify(formId(dadRace[i]))>0 && number(restoreDad[i]))
    log("RACES restored Vault father actor %d",i);
  }
  perkAt=now+2000;
 }
 const bool tall=index==2&&!young&&fullSize&&onFoot;
 if(resize&&(tall!=grown||now>=sizeAt)){
  const bool held=number(resize,int(tall))>0;
  if(held!=grown)log("RACES mutant size full=%d",held);
  grown=held;sizeAt=now+1000;
 }
 shell(look,now);
 // Resist Radiation is capped by the game. Cancel the residual, including
 // scripted doses, without curing old rads on a load or counting them as HP.
 if(index){
  if(race_host::headset&&nursery&&!young&&number(nursery))log("RACES Vault 101 toddler full body at 0.60");
  double value=number(rads);
  if(previousRads>=0&&value>previousRads+.001)
   value=number(absorb,bits(float(value-previousRads)),int(index==1));
  previousRads=value;
 }
}
}

