#pragma once
#include <algorithm>
#include <cctype>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "adapter.hpp"
#include "fleet_catalog.hpp"
#include "road_contacts.hpp"

namespace companion_seating {

struct SeatLayout {
 int maxHumans;
 scene::Vec humanPos[3]; // Local to anchor node ("Seat" for ground cars, "FCCockpitCarrier" for Vertibird)
 bool hasDoggo;
 scene::Vec doggoPos;
 const char* anchorNode;
};

inline SeatLayout layoutFor(const vehicle_fleet::Model* model, bool isFlying) {
 if (isFlying) {
  return {3, {{44.f, 0.f, 0.f}, {-32.f, -92.f, -6.f}, {32.f, -92.f, -6.f}},
          true, {0.f, -54.f, -14.f}, "FCCockpitCarrier"};
 }
 if (!model || !model->name) {
  return {1, {{36.f, 0.f, 0.f}, {}, {}}, true, {24.f, -34.f, -8.f}, "Seat"};
 }
 const char* n = model->name;
 // Single-seat utility / micro / open-wheel racer vehicles: no passenger or doggo room
 if (!_stricmp(n,"Roadster") || !_stricmp(n,"Floor Buffer") || !_stricmp(n,"Frontloader") || !_stricmp(n,"Tractor") ||
     !_stricmp(n,"Street Cleaner") || !_stricmp(n,"Fusion Flea") || !_stricmp(n,"Rocket Cart")) {
  return {0, {}, false, {}, "Seat"};
 }
 // Motorcycles: 1 rear pillion passenger, no doggo
 if (!_stricmp(n,"Motorcycle") || !_stricmp(n,"Classic Motorcycle") || !_stricmp(n,"Chopper")) {
  return {1, {{0.f, -34.f, 4.f}, {}, {}}, false, {}, "Seat"};
 }
 // 4-seaters, trucks, vans, firetrucks, APCs, carriages: 3 human passengers + doggo
 if (!_stricmp(n,"Corvega Sedan") || !_stricmp(n,"Pickup") || !_stricmp(n,"Humvee") ||
     !_stricmp(n,"Van") || !_stricmp(n,"Truck") || !_stricmp(n,"Firetruck") ||
     !_stricmp(n,"Carriage") || !_stricmp(n,"Bradley") || !_stricmp(n,"BTR-80") ||
     !_stricmp(n,"LAV-25") || !_stricmp(n,"Sherman")) {
  return {3, {{36.f, 0.f, 0.f}, {0.f, -52.f, 2.f}, {36.f, -52.f, 2.f}},
          true, {18.f, -58.f, -8.f}, "Seat"};
 }
 // Other two-seaters and coupes
 return {1, {{36.f, 0.f, 0.f}, {}, {}}, true, {18.f, -34.f, -8.f}, "Seat"};
}

enum class Kind { Human, Doggo, Ignore, Hover };

inline bool containsCI(const char* haystack, const char* needle) {
 if (!haystack || !needle) return false;
 std::string h(haystack), n(needle);
 for (auto& c : h) c = char(std::tolower(unsigned char(c)));
 for (auto& c : n) c = char(std::tolower(unsigned char(c)));
 return h.find(n) != std::string::npos;
}

inline Kind classifyCompanion(const char* skeletonPath) {
 if (!skeletonPath || !*skeletonPath) return Kind::Ignore;
 if (containsCI(skeletonPath, "\\eyebot\\skeleton.nif")) return Kind::Hover;
 if (containsCI(skeletonPath,"\\NVDLC04EdeClone\\skeleton_Low.nif") ||
     containsCI(skeletonPath,"\\MisterGutsy\\Skeleton.nif")) return Kind::Hover;
 // Doggo companions (Dogmeat in FO3, Rex in FNV, Cheyenne, canine followers)
 if (containsCI(skeletonPath, "\\dog\\") || containsCI(skeletonPath, "\\cyberdog\\") ||
     containsCI(skeletonPath, "\\nvcyberdog\\") || containsCI(skeletonPath, "\\coyote\\")) {
  return Kind::Doggo;
 }
 // Large non-humanoid robots / creatures that cannot sit in a car cab
 if (containsCI(skeletonPath, "sentrybot") || containsCI(skeletonPath, "brahmin") ||
     containsCI(skeletonPath, "bighorner") || containsCI(skeletonPath, "deathclaw")) {
  return Kind::Ignore;
 }
 return containsCI(skeletonPath,"characters\\") ? Kind::Human : Kind::Ignore;
}

inline bool fits(SeatLayout layout,Kind kind,int humans,bool dog){
 return kind==Kind::Human ? humans<layout.maxHumans : kind==Kind::Doggo && layout.hasDoggo && !dog;
}

// The native companion packages include the word Follow in the wait order
// too. Match the installed player-targeted variants, never a partial match
// on Follow, the AI procedure number, or the identity of the passenger.
enum class Order { Other, Travel, Wait };
inline Order passengerOrder(const char* name){
 if(!name||!*name)return Order::Other;
 if(!_stricmp(name,"DefaultFollowPlayerClose")||!_stricmp(name,"DefaultFollowPlayerFar")||
    !_stricmp(name,"TTWFollowersPackageDogmeatFollowPlayerLONG"))return Order::Travel;
 if(!_stricmp(name,"VFSRexWaitingPackage")||containsCI(name,"FollowPlayerWAIT")||
    containsCI(name,"FiredWait"))return Order::Wait;
 const char* prefixes[]={
    "FollowersBoone","FollowersRaul","FollowersRex","FollowersArcade","FollowersCass",
    "FollowersLily","FollowersVeronica","FollowersEDE","FollowersJericho","FollowersStarPaladinCross",
    "FollowersRL3","FollowersClover","FollowersDogmeat","FollowersCharon","FollowersButch",
    "FollowersFawkes","NVDLC01FollowersDean","NVDLC01FollowersDog","NVDLC01FollowersChristine",
    "NVDLC02FollowsChalk","NVDLC02WakingCloud","NVDLC02JoshuaGraham","NVDLC04EDE"};
 for(auto prefix:prefixes){
  size_t n=std::strlen(prefix);
  if(_strnicmp(name,prefix,n))continue;
  auto suffix=name+n;
  if(!_stricmp(suffix,"FollowPlayerDEFAULT")||!_stricmp(suffix,"FollowPlayerLONG"))return Order::Travel;
  if(!_stricmp(prefix,"FollowersJericho")&&
       (!_stricmp(suffix,"FollowPlayerDEFAULTsmoke")||!_stricmp(suffix,"FollowPlayerLONGsmoke")))return Order::Travel;
 }
 return Order::Other;
}

// A disembark marker can be uphill of the parking spot. Bound its grade
// and test support at the pilot's feet independently of the aircraft.
inline bool plausibleExit(bool flight,float radius,float dz){
 return radius>50 && radius<850 &&
    std::abs(dz)<(flight?std::clamp(radius*.80f+16.f,115.f,325.f):250.f);
}
inline bool supportedExit(scene::Vec anchor,Form* pilot,Form* vehicle){
 scene::Vec from=anchor+scene::Vec{0,0,20},floor=anchor-scene::Vec{0,0,19},normal{};
 Form* hit{};
 if(!road_contacts::ray(from,floor,normal,hit,pilot,vehicle)&&
    !road_contacts::landscape(from,39,floor,normal))return false;
 return normal.z>.52f && std::abs(floor.z-anchor.z)<18;
}

struct Rider {
 unsigned refId = 0;
 bool isDoggo = false;
 bool hover = false;
 int slot = 0;
 std::string nodeName;
 scene::Vec localPos{};
 bool ownedRestraint = false;
 bool ownedCollision = false;
};

struct Manager {
 Script *sTeammate{}, *sDead{}, *sModel{}, *sActors{}, *sInsert{}, *sRemove{};
 Script *sPosition{}, *sRestrain{}, *sUnrestrain{}, *sDogIdle{}, *sStopIdle{};
 Script *sCollision{}, *sExit{}, *sFlightTransfer{}, *sLandingWorld{}, *sOnGround{};
 Script *sPackageName{};
 bool ready = false;
 unsigned vehicleId = 0;
 ULONGLONG lastScan = 0,boardingUntil = 0;
 Script* roster{};
 std::vector<Rider> riders;

 Order order(Form* actor){
  if(!sPackageName)return Order::Other;
  auto pkg=callOn(sPackageName,actor);
  if(pkg.type!=3||!pkg.value.string)return Order::Other;
  Order result=passengerOrder(pkg.value.string);
  if(!testDir.empty()){
   char msg[180];
   sprintf_s(msg,"Passenger order %08X %.92s (%s)",actor->id,pkg.value.string,
       result==Order::Travel?"follow":result==Order::Wait?"wait":"other");
   log(msg);
  }
  build_adapter::freeGameString(pkg.value.string);
  return result;
 }

 void init() {
  sPackageName=compile("GetEditorID (GetCurrentPackage)",true);
  sTeammate = compile("begin function {}\nif eval GetPlayerTeammate && GetDisabled == 0 && (AuxVarGetFlt \"_FCAtFort\") == 0\nif eval (GetCurrentPackage) == DefaultFollowPlayerClose\nSetFunctionValue 2\nelse\nSetFunctionValue 1\nendif\nelse\nSetFunctionValue 0\nendif\nend");
  roster=compile("GetTeammates",true);
  // Player Vertibird stores active followers at its interior marker when
  // the pilot chair is used. Only reclaim eligible occupants of that cell.
  sFlightTransfer=compile(R"(ref marker
begin function {}
 let marker := GetFormFromMod "Player Vertibird.esm" "000B0F"
 if eval marker && (GetParentCell == marker.GetParentCell) && (GetPlayerTeammate) && (GetDisabled == 0) && (GetDead == 0) && ((AuxVarGetFlt "_FCAtFort") == 0)
  MoveTo player 96 0 0
  SetFunctionValue 1
 endif
end)");
  sDead = compile("GetDead", true);
  sLandingWorld=compile(R"(begin function {}
 if eval (player.GetParentWorldspace) && (GetParentWorldspace == player.GetParentWorldspace)
  SetFunctionValue 1
 endif
end)");
  sOnGround=compile(R"(float x
float y
float z
begin function {x,y,z}
 SetPosEx x y z
 SetActorVelocity X 0
 SetActorVelocity Y 0
 SetActorVelocity Z 0
end)");
  sModel = compile("GetSkeletonModel (GetBaseObject)", true);
  sActors = compile("GetActorsByProcessingLevel 0", true);
  sInsert = compile("ref vehicle\nstring_var name\nbegin function {vehicle,name}\nSetFunctionValue (InsertNode vehicle 3 \"%z\" name)\nend");
  sRemove = compile("ref vehicle\nstring_var name\nbegin function {vehicle,name}\nInsertNode vehicle 2 \"%z\" name\nend");
  // JIP SyncPos owns a single player attachment even when called on an NPC.
  // SetPosEx acts on the calling actor and leaves the driver's seat intact.
  sPosition = compile("float x\nfloat y\nfloat z\nref host\nbegin function {x,y,z,host}\nSetPosEx x y z\nSetAngle Z (host.GetAngle Z)\nend");
  sCollision = compile("int enabled\nbegin function {enabled}\nToggleObjectCollision enabled\nend");
  sExit = compile("float x\nfloat y\nfloat z\nfloat bottom\nfloat ground\nbegin function {x,y,z}\nlet bottom := z - 300\nlet z += 200\nlet ground := GetP2PRayCastRange x y z x y bottom 6\nif ground > 0\nlet z := bottom + ground + 4\nelse\nlet z -= 194\nendif\nSetPosEx x y z\nSetActorVelocity X 0\nSetActorVelocity Y 0\nSetActorVelocity Z 0\nend");
  sRestrain = compile("begin function {}\nSetRestrained 1\nend");
  sUnrestrain = compile("begin function {}\nSetRestrained 0\nend");
  sDogIdle = compile("begin function {}\nPlayGroup Idle 1\nend");
  sStopIdle = compile("begin function {}\nPlayGroup Idle 1\nend");
  ready = sTeammate && sDead && sModel && sActors && sInsert && sRemove && sPosition && sRestrain && sUnrestrain
          && sCollision && sExit && vehicle_adapter::knownPassengerCollision();
  log(ready ? "Companion & doggo vehicle seating ready" : "Companion & doggo vehicle seating unavailable");
 }

 // Native exit scripts can still move the driver and restore collision
 // after the seat nodes have been removed. Check that transition once.
 struct ExitCheck {
  unsigned vehicle{},driver{};
  ULONGLONG at{};
  std::vector<unsigned> actors;
  bool landing{};
  scene::Vec origin{};
 } pending;
 void finishExit(Form* driver,bool menu) {
  if(!pending.vehicle)return;
  auto now=GetTickCount64();
  if(now<pending.at)return;
  if(vehicleId||!driver||pending.driver!=driver->id||now-pending.at>(pending.landing?2500u:600u)){
   if(!testDir.empty()&&pending.landing)log("Aircraft exit: expired before pilot was on foot");
   pending={};
   return;
  }
  if(menu)return;
  if(!scene::root(driver))return;
  auto anchor=scene::field<scene::Vec>(driver,0x30);
  // The piloting reference can disappear when the parked aircraft replaces
  // it. Keep only its final position. Ground vehicles have persistent roots.
  auto origin=pending.origin;
  if(!pending.landing){
   auto vehicle=vehicle_adapter::lookup(pending.vehicle);
   if(!vehicle||!scene::root(vehicle))return;
   origin=scene::field<scene::Vec>(vehicle,0x30);
  }
  auto delta=anchor-origin;
  float radius=std::hypot(delta.x,delta.y);
  if(!plausibleExit(pending.landing,radius,delta.z))return;
  if(pending.landing&&!supportedExit(anchor,driver,vehicle_adapter::lookup(pending.vehicle)))return;
  ExitCheck check=std::move(pending);
  pending={};
  if(!testDir.empty()&&check.landing){
   char message[160];
   sprintf_s(message,"Aircraft exit: checking %zu riders at pilot distance %.1f, delta Z %.1f",check.actors.size(),radius,delta.z);
   log(message);
  }
  scene::Vec out{delta.x/radius,delta.y/radius,0},side{-out.y,out.x,0};
  int slot=0;
  std::vector<scene::Vec> placed;
  for(auto id:check.actors){
   auto actor=vehicle_adapter::lookup(id);
   if(!actor||!scene::root(actor)||vehicle_adapter::restrained(actor)){
    if(!testDir.empty()&&check.landing)log("Landing passenger unavailable or restrained");
    continue;
   }
   auto p=scene::field<scene::Vec>(actor,0x30);
   if(!testDir.empty()&&check.landing){
    char message[150];
    sprintf_s(message,"Landing passenger %08X after release, distance %.1f, height delta %.1f",id,scene::distance(anchor,p),p.z-anchor.z);
    log(message);
   }
   // The native exterior transfer can stack everyone at a single point
   // about 20 units behind the pilot. Give those passengers separate exits
   // before their collision resumes, as well as recovering distant riders.
   const bool crowded=check.landing&&std::hypot(p.x-anchor.x,p.y-anchor.y)<45.f&&std::abs(p.z-anchor.z)<65.f;
   if(!((crowded||scene::distance(anchor,p)>450)&&scene::distance(origin,p)<(check.landing?6000.f:950.f)))continue;
   auto tm=callOn(sTeammate,actor),dead=callOn(sDead,actor);
   if(tm.type!=1||tm.value.number==0||dead.type!=1||dead.value.number!=0)continue;
   if(check.landing){
    // Only a current follower of this flight, still in the same exterior
    // world, can follow us back from the native aircraft transfer.
    if(!sLandingWorld||(tm.value.number!=2&&order(actor)!=Order::Travel)){
     if(!testDir.empty())log("Landing passenger skipped: follow package or world query unavailable");
     continue;
    }
    auto same=callOn(sLandingWorld,actor);
    if(same.type!=1||same.value.number!=1){
     if(!testDir.empty())log("Landing passenger skipped: no shared worldspace");
     continue;
    }
   }
   // The hill behind a parked aircraft can defeat all six straight-ahead
   // choices. Search across the contour too. A rejected position must not
   // consume the other follower's choices on the opposite side of the hill.
   bool moved=false;
   for(int i=0;i<(check.landing?36:6)&& (check.landing||slot<6);++i){
    scene::Vec point;
    if(check.landing){
     const float angle=(i%2?1.f:-1.f)*(.72f+float(i%12/2)*.36f);
     const float reach=i<12?106.f:i<24?76.f:137.f;
     point=anchor+(out*std::cos(angle)+side*std::sin(angle))*reach;
     if(scene::distance(point,origin)<std::min(245.f,radius-.5f))continue;
     auto occupiedBy=[&](scene::Vec p){return std::hypot(point.x-p.x,point.y-p.y)<69&&std::abs(anchor.z-p.z)<75;};
     if(std::any_of(placed.begin(),placed.end(),occupiedBy))continue;
     bool occupied=false;
     for(auto other:check.actors)if(other!=id){
      auto ref=vehicle_adapter::lookup(other);
      if(ref&&scene::root(ref)&&occupiedBy(scene::field<scene::Vec>(ref,0x30))){occupied=true;break;}
     }
     if(occupied)continue;
    }else{
     point=anchor+out*(80.f+65.f*(slot/2))+side*((slot%2)?70.f:-70.f);
     ++slot;
    }
    scene::Vec normal{},height{0,0,45},end=point+height;
    Form* hit{};
    if(road_contacts::ray(anchor+height,end,normal,hit,driver,actor))continue;
    end=point-height;
    if(!road_contacts::ray(point+height,end,normal,hit,driver,actor)&&
       !road_contacts::landscape(point+height,90,end,normal))continue;
    if(!(normal.z>.7f&&std::abs(end.z-anchor.z)<36))continue;
    if(check.landing){
     auto crown=end+scene::Vec{0,0,78};
     if(!sOnGround||road_contacts::ray(end+scene::Vec{0,0,6},crown,normal,hit,driver,actor))continue;
     placed.push_back(end);
    }
    if(!testDir.empty())log(crowded?"Landing passenger separated from pilot":
        check.landing?"Regrouping separated flight passenger":"Regrouping separated passenger after ground exit");
    if(check.landing)callOn(sOnGround,actor,floatBits(end.x),floatBits(end.y),floatBits(end.z+4.f));
    else callOn(sExit,actor,floatBits(end.x),floatBits(end.y),floatBits(end.z));
    moved=true;
    break;
   }
   if(!moved&&check.landing&&!testDir.empty())log("Landing passenger could not find a clear grounded exit");
  }
 }

 void dismountAll(Form* vehicle,Form* driverRef=nullptr,bool landing=false) {
  if (riders.empty() && !vehicleId) return;
  auto* veh = vehicle ? vehicle : vehicle_adapter::lookup(vehicleId);
  void* root = veh ? scene::root(veh) : nullptr;
  auto base = root ? scene::world(root) : scene::Transform{};
  pending={};
  if(root&&driverRef&&veh->id==vehicleId&&!riders.empty()){
   pending={vehicleId,driverRef->id,GetTickCount64()+(landing?2300:350),{},landing,scene::field<scene::Vec>(veh,0x30)};
   for(auto& r:riders)if(!r.hover)pending.actors.push_back(r.refId);
   if(landing){
     // Use the aircraft reference, independent of the cockpit transform
     // and of any last-frame suspension offset.
     auto ground=pending.origin;
    if(!testDir.empty()){
     char message[150];
     sprintf_s(message,"Aircraft exit: root Z %.1f, reference Z %.1f, pilot Z %.1f",base.p.z,ground.z,scene::field<scene::Vec>(driverRef,0x30).z);
     log(message);
    }
    base.p=ground;
   }
  }
  int idx = 0;
  for (auto& r : riders) {
   auto* actor = vehicle_adapter::lookup(r.refId);
   if (actor) {
    scene::Vec exitPos = root ? (base.p + scene::rotate(base, {landing?310.f:160.f, 100.f - 90.f * idx, 6.f})) : scene::field<scene::Vec>(actor, 0x30);
    if(root&&!landing){
     const char* exits[]={"PassExitA","PassExitC","PassExitD"};
     auto driver=scene::find(root,"DriverExit");
     auto exitNode=r.isDoggo||r.hover?nullptr:scene::find(root,exits[r.slot]);
     if(exitNode&&scene::distance(scene::world(exitNode).p,base.p)<600.f&&
        (!driver||scene::distance(scene::world(exitNode).p,scene::world(driver).p)<480.f))
      exitPos=scene::world(exitNode).p;
     else if(driver&&scene::distance(scene::world(driver).p,base.p)<650.f){
      // Long vehicles can put the only exit well behind the root. Scatter
      // along the edge of that exit instead of across the vehicle body.
      auto p=scene::world(driver).p;
      auto local=scene::inverseRotate(base,p-base.p);
      // Place the canine outside the door swing and vehicle collision
      // volume before re-enabling physics on a long chassis.
      if(r.isDoggo){
       float length=std::hypot(local.x,local.y);
       if(length>1.f)p=p+scene::rotate(base,{local.x*64.f/length,local.y*64.f/length,0});
      }
      float shift=r.hover?-172.f:r.isDoggo?-86.f:86.f*(r.slot+1);
      exitPos=p+scene::rotate(base,std::abs(local.y)>std::abs(local.x)?scene::Vec{shift,0,0}:scene::Vec{0,shift,0});
     }
    }
    callOn(sExit, actor, floatBits(exitPos.x), floatBits(exitPos.y), floatBits(exitPos.z));
    if (r.ownedCollision) callOn(sCollision,actor,1);
    if (r.ownedRestraint && vehicle_adapter::restrained(actor)) callOn(sUnrestrain, actor);
    if (!r.hover&&sStopIdle) callOn(sStopIdle, actor);
   }
   if (veh && !r.nodeName.empty()) call(sRemove, veh, r.nodeName.c_str());
   idx++;
  }
  if (!riders.empty()) {
   char msg[128];
   sprintf_s(msg, "Dismounted %zu vehicle companion(s)", riders.size());
   log(msg);
  }
  riders.clear();
  lastScan=boardingUntil=0;
  vehicleId = 0;
  if (!testDir.empty()) {
   std::ofstream o(testDir + "\\companion-seating.json");
   o << "{\"active\":false,\"riders\":[]}";
  }
 }

 // Called after the native seat and suspension update, on the game thread.
 // Never reuse a seat transform from the previous main-loop tick.
 void publish(Form* vehicle) {
  if (!vehicle || vehicle->id!=vehicleId || riders.empty()) return;
  void* root = scene::root(vehicle);
  if (!root) return;
  for (auto& r : riders) {
   void* node = scene::find(root, r.nodeName.c_str());
   if (node) {
    scene::Transform t{};
    t.r[0][0] = t.r[1][1] = t.r[2][2] = 1.f;
    t.scale = 1.f;
    t.p = r.localPos;
    scene::local(node) = t;
    scene::update(node);
    auto* actor = vehicle_adapter::lookup(r.refId);
    if (actor && scene::root(actor)) {
     const auto p = scene::world(node).p;
     callOn(sPosition, actor, floatBits(p.x), floatBits(p.y), floatBits(p.z),vehicle);
    }
   }
  }

 }

 void tick(Form* vehicle, Form* plr, const vehicle_fleet::Model* model, bool isFlying) {
  if (!ready || !vehicle || !plr || !rideArrays) return;
  void* root = scene::root(vehicle);
  if (!root) return;
  auto layout = layoutFor(model, isFlying);
  void* anchor = scene::find(root, layout.anchorNode);
  if (!anchor) return;
  // The fitted stock interior is offset from the animation root by hundreds
  // of units. Use the actual pilot seat as the origin for all four positions.
  if(isFlying&&scene::find(anchor,"FCStockPilotAnchor")){
   anchor=scene::find(anchor,"PlayerPos");
   if(!anchor)return;
   // The flight socket marks the cushion. The idle actor root is at its
   // feet, about 46 units below the pelvis. Keep the head inside the roof.
   // Separate passenger cushions in the prop and the transport.
   if(scene::find(root,"FCJeanKit"))layout.humanPos[0]={-52.f,-10.f,-40.f};
   else if(scene::find(root,"FCTransportChair"))layout.humanPos[0]={-62.f,-22.f,-25.f};
   else layout.humanPos[0]={-52.f,0,-46.f};
   layout.humanPos[1]={-52.f,-92.f,-52.f};
   layout.humanPos[2]={0,-92.f,-52.f};
   const bool transport=scene::find(root,"FCTransportChair")&&!scene::find(root,"FCJeanKit");
   layout.doggoPos=transport?scene::Vec{-26.f,-143.f,42.f}:scene::Vec{-26.f,-65.f,-27.f};
  }
  auto now = GetTickCount64();
  if(vehicleId!=vehicle->id){lastScan=0;boardingUntil=now+4000;vehicleId=vehicle->id;}
  const bool boarding=now<boardingUntil;
  if (now - lastScan < (boarding?100u:800u)) return;
  lastScan = now;

  int usedHumans = 0;
  bool usedDoggo = false;
  bool usedHover=isFlying||!model;
  for (auto& r : riders) { if(r.hover)usedHover=true;else if (r.isDoggo) usedDoggo = true; else usedHumans++; }
  if (!usedHover||usedHumans < layout.maxHumans || (layout.hasDoggo && !usedDoggo)) {
   // Some modded teammates enter the processing list before the roster
   // updates. Sample both at departure and deduplicate by actor reference.
   for(auto source:{roster,sActors}){
   if(!source)continue;
   auto list = call(source);
   if (list.type == 4 && list.value.array) {
    auto n = rideArrays->size(list.value.array);
    if (n > 0 && n <= 1024) {
     std::vector<Element> values(n);
     if (rideArrays->elements(list.value.array, values.data(), nullptr)) {
      const auto vehPos = scene::field<scene::Vec>(vehicle, 0x30);
      for (auto& e : values) {
       Form* ref = e.type == 2 ? e.value.form : nullptr;
       if (!ref || ref == plr || ref == vehicle) continue;
       const bool transfer=isFlying&&boarding&&sFlightTransfer&&source==roster;
       if(!scene::root(ref)&&!transfer)continue;
       bool already = false;
       for (auto& r : riders) if (r.refId == ref->id) { already = true; break; }
       if (already) continue;
       auto tm = callOn(sTeammate, ref);
       if (tm.type != 1 || tm.value.number == 0) continue;
       auto dead = callOn(sDead, ref);
       if (dead.type != 1 || dead.value.number != 0) continue;
       const float radius=boarding&&tm.value.number==2?1500.f:750.f;
       const bool away=!scene::root(ref)||scene::distance(scene::field<scene::Vec>(ref, 0x30), vehPos)>radius;
       if(away&&!transfer)continue;
       if(tm.value.number!=2&&order(ref)==Order::Wait)continue;

       auto sk = callOn(sModel, ref);
       const char* skPath = (sk.type == 3 && sk.value.string) ? sk.value.string : "";
       const Kind kind = classifyCompanion(skPath);
       if (!testDir.empty()) { char dm[192]; sprintf_s(dm, "Teammate scan ref=%08X skel=%s kind=%d", ref->id, skPath, int(kind)); log(dm); }
       if (sk.type == 3 && sk.value.string) build_adapter::freeGameString(sk.value.string);
       if (kind==Kind::Hover?usedHover:!fits(layout,kind,usedHumans,usedDoggo)) continue;

       if(away){
        auto result=callOn(sFlightTransfer,ref);
        if(result.type==1&&result.value.number==1)log("Vertibird passenger returned from interior for boarding");
        continue; // Wait for the exterior actor root before attaching.
       }
       Rider r{};
       r.refId = ref->id;
       if(kind==Kind::Hover){
        // ED-E's native idle already supplies the hover above its actor root.
        r.hover=true;
        r.nodeName="FCEyebotEscort";
        r.localPos={-185.f,-95.f,12.f};
       }else if (kind == Kind::Doggo) {
        r.isDoggo = true;
        r.slot = 0;
        r.nodeName = "FCDoggoSeat";
        r.localPos = layout.doggoPos;
       } else {
        r.isDoggo = false;
        r.slot = usedHumans;
        r.nodeName = "FCPassengerSeat" + std::to_string(usedHumans);
        r.localPos = layout.humanPos[usedHumans];
       }
       call(sInsert, vehicle, r.nodeName.c_str());
       void* node = scene::find(root, r.nodeName.c_str());
       if (!node) continue;
       // Prefer the installed mesh's own passenger joint. Its local animation
       // and suspension remain authoritative, including on paint variants.
       const char* seats[]={"SeatB","SeatC","SeatD"};
       auto socket=r.hover||r.isDoggo||isFlying?nullptr:scene::find(root,seats[r.slot]);
       bool rearBench=r.isDoggo&&!isFlying&&model&&!strcmp(model->form,"008966");
       if(r.isDoggo&&!isFlying&&model&&anchor!=root){
        // Locate the paws over the load floor, not the driver's actor origin.
        // Convert into the animated Seat frame once so suspension still carries them.
        scene::Vec point{};
        if(!strcmp(model->form,"006CB3"))point={0,-90,57};
        if(!strcmp(model->form,"00E3DC"))point={0,-130,121};
        auto frame=scene::world(root),pivot=scene::world(anchor);
        if(point.z&&pivot.scale>.001f)
         r.localPos=scene::inverseRotate(pivot,frame.p+scene::rotate(frame,point)*frame.scale-pivot.p)*(1.f/pivot.scale);
       }
       if(rearBench)socket=scene::find(root,"SeatC");
       if(socket&&scene::distance(scene::world(socket).p,scene::world(anchor).p)<400.f){
        scene::moveParent(node,socket);
        r.localPos={};
        if(rearBench){
         auto t=scene::world(socket),frame=scene::world(root);
         // The Jeep's Seat is below its floor. Center Rex between the rear
         // sockets, leaving room for the muzzle behind the front seats.
         auto other=scene::find(root,"SeatD");
         if(other&&t.scale>.001f){
          auto delta=(scene::world(other).p-t.p)*.5f+scene::rotate(frame,{0,25.f,3.f})*frame.scale;
          r.localPos=scene::inverseRotate(t,delta)*(1.f/t.scale);
         }
        }
       }else if (!r.hover&&anchor != root) scene::moveParent(node, anchor);
       scene::Transform t{};
       t.r[0][0] = t.r[1][1] = t.r[2][2] = 1.f;
       t.scale = 1.f;
       t.p = r.localPos;
       scene::local(node) = t;
       scene::update(node);
       r.ownedRestraint = !vehicle_adapter::restrained(ref);
       r.ownedCollision = vehicle_adapter::passengerCollisionEnabled(ref);
       if (r.ownedCollision) callOn(sCollision,ref,0);
       callOn(sRestrain, ref);
       if (r.isDoggo && sDogIdle) callOn(sDogIdle, ref);
       // Human pose is solved after animation publication. A furniture entry idle loops back to standing.
       riders.push_back(r);
       if(r.hover)usedHover=true;else if(r.isDoggo)usedDoggo=true;else ++usedHumans;
       char msg[160];
       sprintf_s(msg, "Seated %s companion %08X in %s (%s)",
                 r.hover?"eyebot":r.isDoggo ? "doggo" : "human", r.refId, r.nodeName.c_str(),
                 isFlying ? "Vertibird" : (model ? model->name : "Vehicle"));
       log(msg);
      }
     }
    }
   }
  }

  }
  if (!testDir.empty()) {
   std::ofstream o(testDir + "\\companion-seating.json");
   o << "{\"active\":true,\"vehicle\":" << vehicle->id << ",\"flying\":" << (isFlying ? "true" : "false")
     << ",\"maxHumans\":" << layout.maxHumans << ",\"hasDoggo\":" << (layout.hasDoggo ? "true" : "false")
     << ",\"riders\":[";
   for (size_t i = 0; i < riders.size(); i++) {
    if (i) o << ",";
    auto actor=vehicle_adapter::lookup(riders[i].refId);
    auto rig=actor?scene::root(actor):nullptr;
    auto face=rig?scene::find(rig,"Bip01 Head"):nullptr;
    auto aim=rig?vehicle_adapter::tracking(scene::world(face?face:rig).p):scene::Vec{};
    o << "{\"ref\":" << riders[i].refId << ",\"doggo\":" << (riders[i].isDoggo ? "true" : "false")
      << ",\"face\":["<<aim.x<<","<<aim.y<<","<<aim.z<<"]"
      << ",\"node\":\"" << riders[i].nodeName << "\"}";
   }
   o << "]}";
  }
 }
};

} // namespace companion_seating
