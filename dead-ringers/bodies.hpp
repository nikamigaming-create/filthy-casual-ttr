#pragma once
#include "fight.hpp"
// Who can box, and with what. A body names the few bones that matter; the rest is measured from the living creature.
// '#' in a bone's name stands for its side.
namespace ringers {
enum class Flesh {Red,Bug,Metal};
struct Limb {const char* from=nullptr;const char* to=nullptr;};
struct Body {
 const char* pivot;                 // the hips: what a body leans and rears up about
 const char* bend[3];               // the back
 const char* neck;
 const char* head[2];
 Limb arm;                          // none: a pair of gloves on springs
 Limb leg[3];                       // the ones it stands on. None: wheels, or it flies
 const char* side[2]={"L","R"};
 float stance=0;                    // how upright hips to shoulders should be, in degrees. 0 leaves it as it is
 float hover=0;                     // how high the hips fly
 float girth=1,face=1;              // of a person as tall
 Style style=Style::Boxer;Flesh flesh=Flesh::Red;
 bool gloves=true,severs=true;      // severs: the game can take this head off
 const char* flaps=nullptr;         // what it flies with, if that is not called a wing
};
struct Contender {const char* text;const char* file;unsigned id;const Body* body;float tall;};   // tall: height of the shoulders in the ring, 0 as they come

inline constexpr Limb Arms{"Bip01 # UpperArm","Bip01 # Hand"},Legs{"Bip01 # Thigh","Bip01 # Foot"};
inline constexpr const char *Hips="Bip01 Pelvis",*Neck="Bip01 Neck",*Skull="Bip01 Head";
constexpr Body upright(Style style,float girth,Flesh flesh=Flesh::Red){Body b{Hips,{"Bip01 Spine","Bip01 Spine1","Bip01 Spine2"},Neck,{Skull},Arms,{Legs}};b.style=style;b.girth=girth;b.flesh=flesh;return b;}
constexpr Body hindLegs(Body b,float stance){b.stance=stance;return b;}
constexpr Body person(){Body b=upright(Style::Boxer,1);b.gloves=false;return b;}
constexpr Body keepsHead(Body b){b.severs=false;return b;}

inline constexpr Body Person=person(),Mutant=upright(Style::Slam,1.15f),Behemoth=keepsHead(Mutant),Ghoul=upright(Style::Windmill,.95f),Claw=upright(Style::Slam,1.2f),
 Lurk=upright(Style::Slam,1.3f,Flesh::Bug),Protectron=upright(Style::Spin,1.2f,Flesh::Metal),Prime=upright(Style::Slam,1,Flesh::Metal),Alien=upright(Style::Flurry,.9f),Trog=hindLegs(upright(Style::Flurry,1.1f),74),
 Gecko{Hips,{"Bip01 Spine2","Bip01 Spine3","Bip01 Spine4"},"Bip01 Neck1",{Skull},Arms,{Legs},{"L","R"},0,0,1.1f,1,Style::Windmill},
 // Up on the hind legs, front paws in gloves.
 Paws{Hips,{"Bip01 Spine1","Bip01 Spine2","Bip01 Spine3"},Neck,{Skull},Arms,{Legs},{"L","R"},76,0,1.2f,1,Style::Windmill},Rodent=[]{Body b=Paws;b.style=Style::Flurry;return b;}(),Horned=keepsHead(Paws),
 Stalker{Hips,{"Bip01 Spine2","Bip01 Spine4","Bip01 Spine6"},"Bip01Neck",{Skull},{"Bip01#UpperArm","Bip01#Hand"},{{"Bip01#Calf","Bip01#Calf2"}},{"L","R"},76,0,1.1f,1,Style::Windmill,Flesh::Red,true,false},
 Brahmin{Hips,{"Bip01 Spine","Bip01 Spine1"},"Bip01 Neck1",{"Bip01 HeadL","Bip01 HeadR"},Arms,{Legs},{"L","R"},74,0,1.35f,1.6f,Style::Windmill},
 Centaur{Hips,{"Bip01 Spine"},"Bip01 Neck2",{Skull},Arms,{Legs,{"Bip01 #2 Thigh","Bip01 #2 Foot"}},{"L","R"},0,0,1.7f,1.2f,Style::Flurry},
 // Many legs.
 Scorpion{Hips,{"Bip01 Spine"},nullptr,{nullptr},{"Bip01 # UpperArm","Bip01 # Hand"},{{"Bip01 # Thigh_3","Bip01 # Foot_3"},{"Bip01 # Thigh_4","Bip01 # Foot_4"}},{"L","R"},58,0,1.6f,1.3f,Style::Slam,Flesh::Bug,true,false},
 RoboScorpion=[]{Body b=Scorpion;b.flesh=Flesh::Metal;return b;}(),
 Ant{Hips,{"Bip01 Spine"},"Bip01 Neck1",{Skull},Arms,{{"Bip01 # Thigh Rear","Bip01 # Foot Rear"},{"Bip01 # Thigh Mid","Bip01 # Foot Mid"}},{"L","R"},52,0,1.2f,1.2f,Style::Flurry,Flesh::Bug},
 Roach{Hips,{"Bip01 Spine","Bip01 Spine1"},Neck,{Skull},{"Bip01 # Clavicle","Bip01 # Forearm"},{{"Bip01 # Thigh11","Bip01 # Foot11"}},{"L","R"},62,0,1.2f,1.3f,Style::Flurry,Flesh::Bug},
 Mantis{"Bip01 Root",{"Bip01 Thorax01"},Neck,{Skull},{"Bip01 #Arm00","Bip01 #Arm02"},{{"Bip01 Front#Leg00","Bip01 Front#Leg03"},{"Bip01 Back#Leg00","Bip01 Back#Leg03"}},{"Left","Right"},0,0,1.1f,1.1f,Style::Flurry,Flesh::Bug},
 Cazador{"Bip01 Root",{"Bip01 Root"},Neck,{Skull},{"Bip01 Front#Leg01","Bip01 Front#Leg04"},{},{"Left","Right"},40,90,1.2f,1.2f,Style::Windmill,Flesh::Bug},
 // On wheels, on air, or on nothing anybody understands.
 Securitron{Hips,{"Bip01 Spin01"},nullptr,{"Bip01 Screen01"},{"Bip01 #Arm01","Bip01 #Hand"},{},{"L","R"},0,0,1.6f,1.2f,Style::Spin,Flesh::Metal},
 Sentry{Hips,{"Bip01 Spine"},nullptr,{Skull},{"Bip01 # UpperArm","Bip01 # Finger1"},{},{"L","R"},0,0,1.6f,1.2f,Style::Spin,Flesh::Metal},
 Handy{Hips,{"Bip01 Spine"},"Bip01 Neck 02",{Skull},{"Bip01 # Thigh","Bip01 # Foot 01"},{},{"L","R"},0,0,1.3f,1.1f,Style::Spin,Flesh::Metal},
 Robobrain{Hips,{"Bip01 Spine"},nullptr,{Skull},Arms,{},{"L","R"},0,0,1.3f,1.1f,Style::Windmill,Flesh::Metal},
 Eyebot{Skull,{Skull},nullptr,{nullptr},{},{},{"L","R"},0,92,1.2f,1.4f,Style::Flurry,Flesh::Metal,true,false},
 Bloatfly{"Bip01 Spine",{"Bip01 Spine"},nullptr,{Skull},{},{},{"L","R"},0,70,1.1f,1.2f,Style::Flurry,Flesh::Bug,true,false,"UpperArm"},
 Plant{"Bip01 Spine02",{"Bip01 Spine02","Bip01 Spine03","Bip01 Spine04"},"Bip01 Neck02",{"Bip01 Pitch"},{"Bip01 Leaf# 01","Bip01 Leaf# 05"},{},{"L2","R1"},0,0,1.2f,1.4f,Style::Windmill,Flesh::Bug,true,false},
 Weed{"Bip01 Root",{"Bip01 Root"},nullptr,{nullptr},{},{},{"L","R"},0,78,1.5f,1,Style::Spin,Flesh::Bug,true,false};

inline constexpr Contender Roster[]={
 {"Super Mutant","FalloutNV.esm",0x01CF93,&Mutant,128},{"Nightkin","FalloutNV.esm",0x0CD50A,&Mutant,128},{"Brahmin","FalloutNV.esm",0x028047,&Brahmin,100},{"Radscorpion","FalloutNV.esm",0x01CF9D,&Scorpion,68},
 {"Deathclaw","FalloutNV.esm",0x01CF9A,&Claw,126},{"Protectron","FalloutNV.esm",0x01CF8F,&Protectron,88},{"Gecko","FalloutNV.esm",0x10CD73,&Gecko,88},{"Securitron","FalloutNV.esm",0x158646,&Securitron,112},
 {"Bighorner","FalloutNV.esm",0x108020,&Horned,108},{"Mister Handy","FalloutNV.esm",0x02977A,&Handy,92},{"Mole Rat","FalloutNV.esm",0x01CF9F,&Rodent,84},{"Mirelurk","FalloutNV.esm",0x01CF83,&Lurk,104},
 {"Radroach","FalloutNV.esm",0x01CF7C,&Roach,80},{"Sentry Bot","FalloutNV.esm",0x01CF8A,&Sentry,100},{"Dog","FalloutNV.esm",0x01CF9C,&Paws,88},{"Cazador","FalloutNV.esm",0x0E584D,&Cazador,88},
 {"Yao Guai","Fallout3.esm",0x01CFA0,&Paws,116},{"Eyebot","FalloutNV.esm",0x0E5852,&Eyebot,0},{"Feral Ghoul","FalloutNV.esm",0x09FAFA,&Ghoul,98},{"Centaur","FalloutNV.esm",0x01CF90,&Centaur,24},
 {"Giant Ant","FalloutNV.esm",0x01CF80,&Ant,84},{"Lakelurk","FalloutNV.esm",0x14F44B,&Lurk,104},{"Coyote","FalloutNV.esm",0x0E584E,&Paws,88},{"Robobrain","FalloutNV.esm",0x01CF89,&Robobrain,88},
 {"Giant Mantis","FalloutNV.esm",0x0F0904,&Mantis,84},{"Golden Gecko","FalloutNV.esm",0x118D61,&Gecko,88},{"Giant Rat","FalloutNV.esm",0x0E8E95,&Rodent,80},{"Spore Carrier","HonestHearts.esm",0x009F5E,&Trog,86},
 {"Spore Plant","FalloutNV.esm",0x0EE6CE,&Plant,62},{"Trog","FalloutNV.esm",0x09460A,&Trog,90},{"Robo-Scorpion","OldWorldBlues.esm",0x00F7B1,&RoboScorpion,68},{"Bloatfly","FalloutNV.esm",0x09189C,&Bloatfly,0},
 {"Swampfolk Tracker","PointLookout.esm",0x0107BC,&Mutant,118},{"Alien","FalloutNV.esm",0x1690AC,&Alien,100},{"Abomination","Zeta.esm",0x0058D4,&Alien,104},
 {"Super Mutant Overlord","FalloutNV.esm",0x0E2C19,&Mutant,136},{"Super Mutant Behemoth","FalloutNV.esm",0x01CF95,&Behemoth,150},{"Liberty Prime","Fallout3.esm",0x05FD26,&Prime,150},{"Tumbleweed","FalloutNV.esm",0x16938D,&Weed,0},
 {"Nightstalker","FalloutNV.esm",0x119E50,&Stalker,92},
 // People, adults only.
 {"Fiend","FalloutNV.esm",0x0EF318,&Person,0},{"Powder Ganger","FalloutNV.esm",0x08D375,&Person,0},{"Raider","FalloutNV.esm",0x02F6D1,&Person,0},{"Recruit Legionary","FalloutNV.esm",0x11D99F,&Person,0},
 {"NCR Trooper","FalloutNV.esm",0x0A46E8,&Person,0},{"Viper Leader","FalloutNV.esm",0x167DF3,&Person,0},{"Jackal","FalloutNV.esm",0x167DD5,&Person,0},{"Great Khan Warrior","FalloutNV.esm",0x130C05,&Person,0},
 {"King","FalloutNV.esm",0x10E038,&Person,0},{"Omerta Thug","FalloutNV.esm",0x1270BB,&Person,0},{"White Glove","FalloutNV.esm",0x1168A1,&Person,0},{"Boomer","FalloutNV.esm",0x0FF5C7,&Person,0},
 {"Legion Centurion","FalloutNV.esm",0x174996,&Person,0},{"NCR Veteran Ranger","FalloutNV.esm",0x1483F3,&Person,0},{"Brotherhood Paladin","FalloutNV.esm",0x018248,&Person,0},{"Enclave Soldier","FalloutNV.esm",0x029661,&Person,0},
 {"White Legs Tribal","HonestHearts.esm",0x009487,&Person,0},{"Lobotomite","OldWorldBlues.esm",0x00A93E,&Person,0},{"Marked Man","LonesomeRoad.esm",0x0086F1,&Person,0},{"Hellfire Trooper","BrokenSteel.esm",0x00101F,&Person,0}};
constexpr int Everybody=int(std::size(Roster)),People=20,FirstPerson=Everybody-People;
}
