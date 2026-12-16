#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <cassert>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <windows.h>

struct Form { unsigned id; };
struct Script {};
struct Element { int type; union { double number; Form* form; char* string; void* array; } value; };
struct Arrays {
 unsigned (*size)(void*);
 bool (*elements)(void*, Element*, void*);
};
#include "../scene_adapter.hpp"
static Script* compile(const char*, bool = false) { return nullptr; }
template<class... A> static Element call(Script*, A...) { return {}; }
template<class... A> static Element callOn(Script*, Form*, A...) { return {}; }
static unsigned floatBits(float) { return 0; }
static void log(const char*) {}
static std::string testDir;
static Arrays* rideArrays = nullptr;

#include "../vehicle-vr/creature_catalog.hpp"
#include "../vehicle-vr/companion_seating.hpp"
#include "../vehicle-vr/cabin_geometry.hpp"

int main() {
 const char* night="creatures\\NightStalker\\Skeleton.nif";
 auto liveNight=creature_catalog::matchSkeleton(night,1.25f,true,true);
 assert(liveNight&&std::string(liveNight->id)=="nightstalker");
 assert(!creature_catalog::matchSkeleton(night,.50f,true,true));
 assert(!creature_catalog::matchSkeleton(night,1.25f,false,true));
 // 1. Verify FO3 + FNV creature riding catalog
 assert(creature_catalog::matchSkeleton("creatures\\NVBigHorner\\skeleton.nif", 1.0f, true, true)->id == std::string("bighorner"));
 assert(creature_catalog::matchSkeleton("creatures\\Brahmin\\skeleton.nif", 1.0f, true, true)->id == std::string("brahmin"));
 assert(creature_catalog::matchSkeleton("creatures\\YaoGuai\\skeleton.nif", 1.0f, true, true)->id == std::string("yaoguai"));
 assert(creature_catalog::matchSkeleton("creatures\\NVNightstalker\\skeleton.nif", 1.0f, true, true)->id == std::string("nightstalker"));
 assert(creature_catalog::matchSkeleton("creatures\\RadScorpion\\skeleton.nif", 1.0f, true, true)->id == std::string("radscorpion"));
 assert(creature_catalog::matchSkeleton("creatures\\RadScorpion\\skeleton.nif", 0.50f, true, true) == nullptr); // Reject small scorpions!
 assert(creature_catalog::matchSkeleton("creatures\\DeathClaw\\skeleton.nif", 1.0f, true, true)->id == std::string("deathclaw"));
 assert(creature_catalog::matchSkeleton("creatures\\DeathClaw\\skeleton.nif", 1.0f, true, false) == nullptr); // Respects deathclaw gate

 // 2. Verify companion & doggo classification (FO3 + FNV)
 assert(companion_seating::classifyCompanion("creatures\\dog\\skeleton.nif") == companion_seating::Kind::Doggo);       // FO3 Dogmeat
 assert(companion_seating::classifyCompanion("creatures\\nvcyberdog\\skeleton.nif") == companion_seating::Kind::Doggo); // FNV Rex
 assert(companion_seating::classifyCompanion("creatures\\eyebot\\skeleton.nif") == companion_seating::Kind::Hover);
 assert(companion_seating::classifyCompanion("characters\\_male\\skeleton.nif") == companion_seating::Kind::Human);     // Boone/Cass/Charon
 assert(companion_seating::classifyCompanion("creatures\\brahmin\\skeleton.nif") == companion_seating::Kind::Ignore);   // Doesn't sit in car cab

 // 3. Verify all 28 Uhmatt ground vehicles + Vertibird seat layouts
 int withDoggo = 0, singleSeat = 0, multiSeat = 0;
 for (const auto& m : vehicle_fleet::models) {
  const auto* fit=cabin_geometry::find(m.form);
  const bool bike=!strcmp(m.form,"00ABE5")||!strcmp(m.form,"00B482")||!strcmp(m.form,"00D4D8");
  assert(bool(fit)==!bike);
  if(fit){
   assert(fit->floor<fit->hip.z&&fit->hip.z-fit->floor<55);
   if(fit->eye.z){
    assert(fit->eye.z-fit->hip.z>=30&&fit->eye.z-fit->hip.z<=55);
    assert(std::abs(fit->eye.x-fit->hip.x)<10);
    assert(fit->eye.y>=fit->hip.y);
   }else assert(!strcmp(m.form,"006CB3")||!strcmp(m.form,"00E3DC"));
  }
  auto l = companion_seating::layoutFor(&m, false);
  if (l.hasDoggo) withDoggo++;
  if (l.maxHumans == 0) singleSeat++;
  else if (l.maxHumans >= 1) multiSeat++;
 }
 assert(singleSeat == 7);
 assert(multiSeat == 21);
 assert(withDoggo == 18);
 auto vb = companion_seating::layoutFor(nullptr, true);
 using namespace companion_seating;
 for(const char* name : {"Protectron","Robot","SentryBot","MrHandy","Robobrain","Securitron","Unknown"}){
  auto path=std::string("Creatures\\")+name+"\\Skeleton.nif";
  assert(classifyCompanion(path.c_str())==Kind::Ignore);
 }
 assert(classifyCompanion("NVDLC04\\Creatures\\NVDLC04EdeClone\\skeleton_Low.nif")==Kind::Hover);
 assert(classifyCompanion("Creatures\\MisterGutsy\\Skeleton.nif")==Kind::Hover);
 for(auto family:{"SMSpineBreaker","SMSpineBreakerDC","NVSecuritron"}){
  auto path=std::string("Creatures\\")+family+"\\Skeleton.nif";
  assert(classifyCompanion(path.c_str())==Kind::Ignore);
 }
 assert(classifyCompanion(nullptr)==Kind::Ignore);
 unsigned combinations=0;
 for(int model=-1;model<28;model++){
  auto layout=model<0?vb:layoutFor(&vehicle_fleet::models[model],false);
  // Every ordered six-member party from four human, two canine and
  // two unsupported robot samples, including repeats and overflow.
  for(unsigned order=0;order<(1u<<18);++order){
   int people=0,dogs=0,available=0,canines=0;
   for(unsigned shift=0;shift<18;shift+=3){
    unsigned member=(order>>shift)&7;
    auto k=member<4?Kind::Human:member<6?Kind::Doggo:Kind::Ignore;
    available+=member<4;canines+=member>=4&&member<6;
    if(fits(layout,k,people,dogs!=0)){
     assert(k!=Kind::Ignore);
     if(k==Kind::Doggo)++dogs;else ++people;
    }
   }
   assert(people==std::min(available,layout.maxHumans)&&dogs==int(canines&&layout.hasDoggo));
   ++combinations;
  }
 }
 std::printf("Verified %u ordered capacity cases\n",combinations);
 assert(vb.maxHumans == 3 && vb.hasDoggo && std::strcmp(vb.anchorNode, "FCCockpitCarrier") == 0);

 std::printf("PASS: FO3+FNV creature catalog (6 species) + companion/doggo seating (28 vehicles + Vertibird)\n");
 return 0;
}
