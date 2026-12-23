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
#include "../vehicle-vr/shoulder_seat.hpp"
#include "../vehicle-vr/pony_motion.hpp"
#include "../vehicle-vr/seat_follow.hpp"
#include "../vehicle-vr/companion_seating.hpp"
#include "../vehicle-vr/cabin_geometry.hpp"

int main() {
 seat_follow::CameraAttachment camera;
 unsigned char walking=0,alreadySeated=1;
 for(int i=0;i<100;++i){
  camera.publish(walking);
  assert(walking==1);
  camera.release(&walking);
  assert(walking==0);
 }
 camera.publish(alreadySeated);
 camera.release(&alreadySeated);
 assert(alreadySeated==1);
 camera.publish(walking);
 camera.release(&alreadySeated);
 assert(walking==1&&alreadySeated==1&&!camera.owned);
 walking=0;
 camera.publish(walking);
 walking=2;
 camera.release(&walking);
 assert(walking==2&&!camera.owned);
 using companion_seating::Order;
 using companion_seating::passengerOrder;
 assert(passengerOrder("FollowersRexFollowPlayerDEFAULT")==Order::Travel);
 assert(passengerOrder("FollowersRexFollowPlayerLONG")==Order::Travel);
 assert(passengerOrder("FollowersRexFollowPlayerWAIT")==Order::Wait);
 assert(passengerOrder("VFSRexWaitingPackage")==Order::Wait);
 assert(passengerOrder("NVDLC01FollowersDeanFollowPlayerWAIT")==Order::Wait);
 assert(passengerOrder("FollowersDogmeatFiredWaitV101")==Order::Wait);
 assert(passengerOrder("FollowersJerichoFollowPlayerLONGsmoke")==Order::Travel);
 assert(passengerOrder("FollowersRexFollowPlayerLONGExtra")==Order::Other);
 assert(passengerOrder("MyQuestFollowPlayerDEFAULT")==Order::Other);
 assert(passengerOrder(nullptr)==Order::Other);
 // Sloped Jean landing. Never accept a pilot still in the cabin, a
 // vertical jump at the door, or a position outside the exit envelope.
 assert(companion_seating::plausibleExit(true,360.16f,171.70f));
 assert(companion_seating::plausibleExit(true,360.16f,-171.70f));
 assert(!companion_seating::plausibleExit(true,48.f,4.f));
 assert(!companion_seating::plausibleExit(true,98.f,165.f));
 assert(!companion_seating::plausibleExit(true,700.f,330.f));
 assert(!companion_seating::plausibleExit(true,852.f,70.f));
 assert(!companion_seating::plausibleExit(false,426.f,260.f));
 const char* night="creatures\\NightStalker\\Skeleton.nif";
 auto liveNight=creature_catalog::matchSkeleton(night,1.25f,true,true);
 assert(liveNight&&std::string(liveNight->id)=="nightstalker");
 assert(!creature_catalog::matchSkeleton(night,.50f,true,true));
 assert(!creature_catalog::matchSkeleton(night,1.25f,false,true));
 const char* fawkes="Creatures\\SMSpineBreakerDC\\Skeleton.nif";
 auto shoulder=creature_catalog::matchSkeleton(fawkes,1.f,true,true);
 assert(shoulder&&std::string(shoulder->id)=="supermutant");
 auto mojave=creature_catalog::matchSkeleton("creatures\\smspinebreaker\\skeleton.nif",1.f,true,true);
 assert(mojave&&!mojave->shoulderSeat&&shoulder->shoulderSeat);
 assert(shoulder->carrierZ>mojave->carrierZ&&shoulder->carrierY>mojave->carrierY);
 assert(mojave==creature_catalog::matchSkeleton("creatures\\SMBoneCrusher\\skeleton.nif",1.f,true,true));
 assert(shoulder==creature_catalog::matchSkeleton("meshes\\creatures\\smspinebreakerdc\\skeleton.nif",1.f,false,true));
 assert(!creature_catalog::matchSkeleton(fawkes,.5f,true,true));
 assert(!creature_catalog::matchSkeleton(fawkes,1.f,true,false));
 auto behemoth=creature_catalog::matchSkeleton("creatures\\SMBehemoth\\skeleton.nif",1.f,true,true);
 assert(behemoth&&!creature_catalog::mutant(behemoth));
 assert(!creature_catalog::mutant(nullptr));
 assert(creature_catalog::shoulderProfile(nullptr,true)==nullptr);
 assert(creature_catalog::shoulderProfile(mojave,false)==mojave);
 assert(creature_catalog::shoulderProfile(shoulder,true)==shoulder);
 assert(creature_catalog::shoulderProfile(behemoth,true)==behemoth);
 auto shared=creature_catalog::shoulderProfile(mojave,true);
 assert(shared->shoulderSeat&&shared->sneakRearOnly&&shared->hostileOnDismount);
 assert(shared->carrierZ==shoulder->carrierZ&&shared->eyeZ==shoulder->eyeZ);
 assert(shared->handSocket.z==shoulder->handSocket.z);
 assert(shared->skeleton==mojave->skeleton&&shared->minScale==mojave->minScale);
 for(const auto& s:creature_catalog::species)
  if(!creature_catalog::mutant(&s))assert(creature_catalog::shoulderProfile(&s,true)==&s);
 // Compare the upright and running upper spine in level carrier space.
 scene::Vec sitting{},running{};
 assert(shoulder_seat::contact({0,-2,-35},{0,8,-12},sitting));
 assert(shoulder_seat::contact({0,6,-43},{0,27,-28},running));
 assert(running.y>sitting.y+20&&running.z<sitting.z-6);
 assert(std::abs(scene::distance(running,{0,27,-28})-17.5f)<.001f);
 auto last=running;
 assert(!shoulder_seat::contact({},{},running)&&scene::distance(last,running)==0.f);
 assert(!shoulder_seat::contact({0,100,0},{0,100,20},running));
 shoulder_seat::Stance stance;
 assert(stance.forward(sitting.y)==10.f&&stance.forward(running.y)>=running.y+14.f);
 // No attack, weapon choice, draw, or item usage is disabled by steering.
 assert((shoulder_seat::travelActions & (0x1ffu|0xc000u|0xc00000u))==0);
 assert(shoulder_seat::travelActions==0x72f3e00u);
 assert(shoulder_seat::combatMovement(-4)==0x102);
 assert(shoulder_seat::combatMovement(-.05f)==0x100);
 assert(shoulder_seat::combatMovement(4)==0x101);
 assert(shoulder_seat::combatMovement(9)==0x201);
 assert(shoulder_seat::combatMovement(9,25)==0x205);
 assert(shoulder_seat::combatMovement(-3,25)==0x10a);
 assert(shoulder_seat::combatMovement(3,-40)==0x109);
 assert(shoulder_seat::aimOffset(0,-359,.04f)==1);
 assert(shoulder_seat::aimOffset(0,359,.04f)==-1);
 assert(shoulder_seat::aimOffset(54,150,.1f)==55);
 assert(shoulder_seat::aimOffset(-54,-150,.1f)==-55);
 assert(shoulder_seat::aimOffset(0,20,.1f)==13.5f);
 for(int fps:{20,45,72,90,120}){
  pony_motion::Motion grow,fold{0,true};
  assert(grow.size()==pony_motion::small&&fold.size()==1);
  assert(!grow.advance(0)&&!grow.advance(-.3f)&&!grow.advance(NAN));
  assert(grow.size()==pony_motion::small&&grow.elapsed==0);
  float lastSmall=grow.size(),lastBig=fold.size();
  for(int i=0;i<3*fps;++i){
   auto done=grow.advance(1.f/fps);
   assert(fold.advance(1.f/fps)==done);
   assert(grow.size()>=lastSmall&&grow.size()<=1);
   assert(fold.size()<=lastBig&&fold.size()>=pony_motion::small);
   if(grow.elapsed<=pony_motion::hold)assert(grow.size()==pony_motion::small);
   assert(std::abs(grow.size()-pony_motion::scale(pony_motion::duration-grow.elapsed,true))<.0001f);
   lastSmall=grow.size();lastBig=fold.size();
  }
  assert(lastSmall==1&&lastBig==pony_motion::small);
 }
 for(int step=0;step<18;step++)stance.advance(true,1.f/72);
 assert(stance.forward(running.y)>=31.f&&stance.forward(100)<=32.f);
 for(int step=0;step<30;step++)stance.advance(false,1.f/72);
 assert(stance.forward(sitting.y)==10.f);
 assert(passengerOrder("FollowersFawkesFollowPlayerDEFAULT")==Order::Travel);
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
