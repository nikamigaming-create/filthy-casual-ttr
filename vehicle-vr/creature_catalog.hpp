#pragma once
#include <cctype>
#include <cstring>

namespace creature_catalog {

struct Species {
 const char* id;
 const char* label;
 const char* skeleton;       // Retail FO3 / FNV / TTW skeleton path (case-insensitive)
 const char* spineBack;      // Primary spine bone
 const char* spineFront;     // Forward spine bone
 float carrierY;             // Forward/back offset on carrier (game units)
 float carrierZ;             // Saddle height above creature root (game units)
 float seatZ;                // Seat offset below carrier
 float eyeZ;                 // Eye offset above carrier
 float minScale;             // Reject tiny juvenile/mini variants
 float maxSpeed;             // Max forward gallop speed
 float challengeSeconds;     // Bucking challenge duration (0 = docile/pack animal)
 bool sneakRearOnly;         // True for apex predators like Deathclaw
 bool hostileOnDismount;     // Resume native combat on dismount
 bool supportsTack;          // Bighorner saddlebags / tack
 scene::Vec shellCenter;     // Grip surface ellipsoid center (root-local)
 scene::Vec shellRadii;      // Grip surface ellipsoid radii
 scene::Vec handSocket;      // Right-hand grip offset on carrier (+X right, +Y fwd, +Z up)
 float legFlare;             // Outward thigh spread multiplier
 bool shoulderSeat=false;    // Pin the hips above the Capital mutant's high collar
};

inline const Species species[]={
 {"bighorner", "Bighorner", "creatures\\NVBigHorner\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine3", 0.f, 79.5f, -22.f, 48.f, 0.70f, 18.f, 5.f,
  false, false, true, {0,4,68}, {26,42,24}, {13,20,4}, 0.90f},
 {"brahmin", "Brahmin", "creatures\\Brahmin\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine2", -8.f, 84.f, -22.f, 48.f, 0.70f, 13.f, 1.5f,
  false, false, false, {0,-4,72}, {32,48,26}, {16,18,6}, 1.08f},
 {"yaoguai", "Yao Guai", "creatures\\YaoGuai\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine2", -6.f, 74.f, -22.f, 48.f, 0.75f, 20.f, 6.f,
  false, false, false, {0,0,64}, {28,44,24}, {14,18,4}, 0.95f},
 {"nightstalker", "Nightstalker", "creatures\\NVNightstalker\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine2", -6.f, 58.f, -20.f, 46.f, 0.80f, 21.f, 5.f,
  false, false, false, {0,0,48}, {22,38,20}, {11,16,4}, 0.78f},
 {"radscorpion", "Giant Radscorpion", "creatures\\RadScorpion\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine2", 4.f, 56.f, -20.f, 46.f, 0.85f, 15.f, 6.f,
  false, false, false, {0,4,46}, {32,44,22}, {15,16,4}, 1.05f},
 {"deathclaw", "Deathclaw", "creatures\\DeathClaw\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine2", -8.f, 138.f, -22.f, 48.f, 0.75f, 22.f, 8.f,
  true, true, false, {0,0,0}, {40,36,30}, {14,-18,23}, 1.15f},
 {"supermutant", "Super Mutant", "creatures\\SMSpineBreaker\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine2", -8.f, 144.f, -22.f, 46.f, 0.75f, 16.f, 7.f,
  true, true, false, {0,0,0}, {38,34,30}, {14,-14,18}, 1.10f},
 // TTW 3.4 MQ08Fawkes. The Mojave carrier puts the rider's boots inside
 // the larger Vault shirt. Use a level root anchor above the shoulders.
 {"supermutant", "Super Mutant", "creatures\\SMSpineBreakerDC\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine2", 7.f, 154.f, -22.f, 49.f, 0.75f, 16.f, 7.f,
  true, true, false, {0,0,0}, {38,34,30}, {16,20,5}, 1.10f, true},
 {"behemoth", "Super Mutant Behemoth", "creatures\\SMBehemoth\\skeleton.nif",
  "Bip01 Spine1", "Bip01 Spine2", -10.f, 182.f, -24.f, 52.f, 0.75f, 19.f, 9.f,
  true, true, false, {0,0,0}, {52,46,40}, {18,-16,22}, 1.25f},
 {"buttercup", "Giddyup Buttercup", "creatures\\FCButtercup\\skeleton.nif",
  "FCButterBody","FCButterNeck",0.f,98.f,-22.f,62.f,.85f,14.f,0.f,
  false,false,false,{0,0,74},{19,52,25},{12,20,4},.72f}
};

inline bool containsCI(const char* hay, const char* needle) {
 if(!hay||!needle)return false;
 const size_t nlen=std::strlen(needle);
 for(const char* p=hay;*p;++p){
  size_t i=0;
  while(i<nlen&&p[i]&&std::tolower(unsigned char(p[i]))==std::tolower(unsigned char(needle[i])))i++;
  if(i==nlen)return true;
 }
 return false;
}

inline bool mutant(const Species* s){
 return s&&!std::strcmp(s->id,"supermutant");
}
// The shared h4 shoulder solution follows the animated neck landmarks.
// Keep skeleton matching, world scale checks and older mounts unchanged.
inline const Species* shoulderProfile(const Species* s,bool h4){
 if(!h4||!mutant(s)||s->shoulderSeat)return s;
 static const Species mojave=[](){
  Species m{};
  for(auto& entry:species)if(mutant(&entry)&&!entry.shoulderSeat){m=entry;break;}
  m.shoulderSeat=true;m.carrierY=7.f;m.carrierZ=154.f;m.eyeZ=49.f;
  m.handSocket={16,20,5};
  return m;
 }();
 return &mojave;
}

inline const Species* matchSkeleton(const char* path, float scale, bool bighornerOn, bool deathclawOn) {
 if(!path||!*path)return nullptr;
 for(const auto& s:species){
  // The retail Mojave template omits NV. Keep both names on the
  // same species entry so size and feature gates apply equally.
  const bool mojaveNight=!std::strcmp(s.id,"nightstalker")&&
      containsCI(path,"creatures\\NightStalker\\Skeleton.nif");
  const bool boneCrusher=!s.shoulderSeat&&!std::strcmp(s.id,"supermutant")&&
      containsCI(path,"creatures\\SMBoneCrusher\\Skeleton.nif");
  if(!mojaveNight&&!boneCrusher&&!containsCI(path,s.skeleton))continue;
  if(scale>0.01f&&scale<s.minScale)return nullptr;
  if(s.sneakRearOnly)return deathclawOn?&s:nullptr;
  return bighornerOn?&s:nullptr;
 }
 return nullptr;
}

} // namespace creature_catalog
