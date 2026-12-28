#pragma once
#include "companion_seating.hpp"
bool ground120=false,radio120=false;
ULONGLONG radioPressedAt=0;
Script *radioName{};
Script *projectBellyCam{},*attachNoseCam{},*detachNoseCam{};
ULONGLONG nextBellyFrame=0;
#include "wheel_handoff.hpp"
#include "jean_travel.hpp"
static jean_path::Travel jeanTravel;
static Script* moveJean{};
WheelHandoff wheelHandoff{};
companion_seating::Manager companionSeats;
void solvePassengers(void* root,void* body){
 if(!root||!body||!car||car->id!=companionSeats.vehicleId)return;
 auto frame=scene::world(body);
 auto driver=scene::find(root,seatName());
 if(!driver)return;
 for(auto& rider:companionSeats.riders){
  if(rider.isDoggo||rider.hover)continue;
  auto actor=vehicle_adapter::lookup(rider.refId);
  auto rig=actor?scene::root(actor):nullptr;
  auto socket=scene::find(root,rider.nodeName.c_str());
  if(!rig||!socket)continue;
  auto p=scene::world(socket).p;
  float drop=flying&&stockCabin.propeller?23.f:16.f;
  if(flying)p=p+scene::rotate(frame,{0,0,46});
  else{
   auto offset=scene::inverseRotate(frame,p-scene::world(driver).p);
   if(seated_animation::hipSeat!=driver)continue;
   p=p+scene::rotate(frame,{0,0,seated_animation::neutralHips.z-offset.z});
   // SeatB is an animation origin, not a cushion. Z values are the
   // upward surface hits at the front passenger on the installed 8b mesh.
   if(carModel&&rider.slot==0){
    auto modelFrame=scene::world(root);
    if(!(modelFrame.scale>.05f&&modelFrame.scale<10.f))continue;
    auto local=scene::inverseRotate(modelFrame,p-modelFrame.p)*(1.f/modelFrame.scale);
    float cushion=0,floor=0;
    if(auto fit=cabin_geometry::find(carModel->form)){
     if(!strcmp(carModel->form,"008966"))local.x=std::clamp(local.x,-27.f,27.f);
     cushion=fit->hip.z-7.f;floor=fit->floor;
    }
    if(cushion){
     float scale=scene::world(rig).scale/modelFrame.scale;
     if(scale>.3f&&scale<2.f){
      local.z=cushion+7.f*scale;
      drop=std::clamp((local.z-floor)/scale-12.f,10.f,26.f);
      p=modelFrame.p+scene::rotate(modelFrame,local)*modelFrame.scale;
     }
    }
   }
  }
  passenger_ik::apply(rig,frame,p,false,rider.refId,car->id,rider.slot,drop);
 }
}
bool passengersForRide=false;
vehicle_drive::BikeBrake bikeBrake;
Script* restoreDriverScale{};
bool brakingNative=false;
vehicle_drive::LowBandBrake lowBrake;
bool nativeCrewDrive(){
 return carModel&&(!strcmp(carModel->form,"014CF2")||!strcmp(carModel->form,"014CF3")||
                !strcmp(carModel->form,"014CF4")||!strcmp(carModel->form,"014CF5"));
}
bool passengerSetting(){
 auto core=GetModuleHandleW(L"SeatedControls.dll");
 auto enabled=core?reinterpret_cast<bool(__cdecl*)()>(GetProcAddress(core,"FC_BringCompanions")):nullptr;
 return enabled&&enabled()&&companionSeats.ready;
}

// Same publication, after the arm and seated pose solves. Use cabin-local
// coordinates so a turn cannot be mistaken for movement of a stationary hand.
// The older mounted-hands recorder reads a different host revision.
// Use the input already acquired by the verified 1.2 control path.
struct DriverDiagnostic {
 scene::Vec grip[2]{};
 bool valid[2]{};
 bool enabled(){
  if(testDir.empty())return false;
  static const bool road=bool(std::ifstream(testDir+"\\driver-motion.flag"));
  return flying||road;
 }
 void sample(void* rig,const scene::Transform& cabin){
  static std::ofstream file(testDir+"\\driver-frame.bin",std::ios::binary);
  static unsigned frames=0;
  if(!file||frames++>=14000)return;
  LARGE_INTEGER qpc;QueryPerformanceCounter(&qpc);
  // Don't format hundreds of floats on the game thread. The QA reader
  // accepts only complete 227-value rows through the final composed frame.
  double row[11+18*12]={double(GetCurrentProcessId()),double(publicationCalls.load()),double(qpc.QuadPart)};
  auto cursor=row+3;
  for(int i=0;i<2;i++){
   *cursor++=valid[i];*cursor++=grip[i].x;*cursor++=grip[i].y;*cursor++=grip[i].z;
  }
  // Include bone bases. A shoulder plate can flip with a constant wrist
  // point and no change in measured arm length.
  for(auto name:{"Bip01 L Hand","Bip01 L Forearm","Bip01 L UpperArm",
                 "Bip01 R Hand","Bip01 R Forearm","Bip01 R UpperArm",
                 "Bip01 Spine","Bip01 Spine1","Bip01 Spine2","Bip01 Neck1",
                 "Bip01 L Clavicle","Bip01 R Clavicle","Bip01 Head","Bip01 Neck",
                 "Bip01 LUpArmTwistBone","Bip01 L ForeTwist","Bip01 RUpArmTwistBone","Bip01 R ForeTwist"}){
   auto node=scene::find(rig,name);
   auto part=node?vehicle_grip::relative(cabin,scene::world(node)):scene::Transform{};
   *cursor++=part.p.x;*cursor++=part.p.y;*cursor++=part.p.z;
   for(int k=0;k<9;k++)*cursor++=part.r[k/3][k%3];
  }
  file.write(reinterpret_cast<const char*>(row),sizeof row);
  if(frames%12==0)file.flush();
 }
} driverDiagnostic;

void sampleCabin(void* rig,void* vehicleRoot,void* body){
 if(!rig||!vehicleRoot)return;
 static std::ofstream out(testDir+"\\cabin.csv");
 static unsigned count=0;
 if(!out||count++>=100000)return;
 const auto t=scene::world(body);
 if(driverDiagnostic.enabled())driverDiagnostic.sample(rig,t);
 auto point=[&](scene::Vec p){
  auto v=scene::inverseRotate(t,p-t.p);
  out<<','<<v.x<<','<<v.y<<','<<v.z;
 };
 out<<car->id<<','<<publicationCalls.load()<<','<<GetTickCount64()<<','<<t.p.x<<','<<t.p.y<<','<<t.p.z;
 for(int i=0;i<2;i++){
  const auto& target=vehicle_grip::targets[i];
  out<<','<<target.active<<','<<grabbed[i];
  point(palmSocket(vehicleRoot,i));
  point(scene::palm(rig,i));
  for(auto name:{i?"Bip01 R Forearm":"Bip01 L Forearm",i?"Bip01 R UpperArm":"Bip01 L UpperArm"}){
   auto bone=scene::find(rig,name);
   point(bone?scene::world(bone).p:scene::Vec{});
  }
 }
 auto seat=scene::find(vehicleRoot,seatName());
 point(seat?scene::world(seat).p:scene::Vec{});
 auto wheel=scene::find(vehicleRoot,flying?"FCFlightControl":"FCSteeringWheel");
 out<<','<<(wheel!=nullptr);
 point(wheel?scene::world(wheel).p:t.p);
 float worst=0;
 for(const auto& rider:companionSeats.riders){
  auto node=scene::find(vehicleRoot,rider.nodeName.c_str());
  auto actor=vehicle_adapter::lookup(rider.refId);
  auto root=actor?scene::root(actor):nullptr;
  worst=std::max(worst,node&&root?scene::distance(scene::world(root).p,scene::world(node).p):1e6f);
 }
 if((!companionSeats.riders.empty()&&(!flying||stockCabin.carrier))||
    (!flying&&carModel&&!strcmp(carModel->form,"00E6BC"))){
  static std::ofstream fit(testDir+"\\seat-fit.csv");
  auto cabin=scene::world(flying?stockCabin.carrier:vehicleRoot);
  if(cabin.scale>.01f){
   auto recordFit=[&](unsigned id,void* who){
    if(!who)return;
    fit<<GetTickCount64()<<','<<car->id<<','<<id;
    for(auto name:{"Bip01 Pelvis","Bip01 Head","Bip01 L Calf","Bip01 R Calf","Bip01 L Foot","Bip01 R Foot","Bip01 L Toe0","Bip01 R Toe0","Bip01 L Hand","Bip01 R Hand"}){
     auto joint=scene::find(who,name);
     auto pos=joint?scene::inverseRotate(cabin,scene::world(joint).p-cabin.p)*(1/cabin.scale):scene::Vec{};
     fit<<','<<pos.x<<','<<pos.y<<','<<pos.z;
    }
    fit<<'\n';
   };
   recordFit(player->id,rig);
   for(auto& r:companionSeats.riders)if(auto ref=vehicle_adapter::lookup(r.refId))recordFit(r.refId,scene::root(ref));
   if(count%12==0)fit.flush();
  }
 }
 if(flying&&stockCabin.propeller&&companionSeats.riders.size()==2){
  static std::ofstream heads(testDir+"\\jean-heads.csv");
  auto cabin=scene::world(stockCabin.carrier);
  heads<<GetTickCount64();
  auto record=[&](void* actorRoot){
   auto head=actorRoot?scene::find(actorRoot,"Bip01 Head"):nullptr;
   auto pos=head?scene::inverseRotate(cabin,scene::world(head).p-cabin.p)*(1/cabin.scale):scene::Vec{};
   heads<<','<<pos.x<<','<<pos.y<<','<<pos.z;
  };
  record(rig);
  for(auto& r:companionSeats.riders){
   auto ref=vehicle_adapter::lookup(r.refId);heads<<','<<r.refId;record(ref?scene::root(ref):nullptr);
  }
  heads<<'\n';if(count%12==0)heads.flush();
 }
 out<<','<<companionSeats.riders.size()<<','<<worst<<'\n';
 if(count%12==0)out.flush();
 // The grip query runs before the leg solve. Measure clearance here, on
 // the final seated skeleton, using the tilted rim from this publication.
 if(!flying&&wheel&&wheel==stockWheel.pivot&&stockWheel.rim&&stockWheel.basis&&
    grabbed[0]&&grabbed[1]&&!kneeDriving){
  static std::ofstream knees(testDir+"\\rim-knees.csv");
  auto basis=scene::world(stockWheel.basis);
  auto rimUp=unit(stockWheel.rim->up);
  auto hub=scene::world(wheel).p;
  knees<<GetTickCount64();
  for(int h=0;h<2;h++){
   auto knee=scene::find(rig,h?"Bip01 R Calf":"Bip01 L Calf");
   if(!knee){knees<<",-1,-1";continue;}
   auto pos=scene::world(knee).p;
   auto d=scene::inverseRotate(basis,pos-hub);
   float plane=dot(d,scene::cross({1,0,0},rimUp));
   float radius=std::hypot(d.x,dot(d,rimUp));
   knees<<','<<std::hypot(plane,radius-stockWheel.rim->radius*basis.scale)
        <<','<<scene::distance(scene::palm(rig,h),pos);
  }
  knees<<'\n';
  if(count%12==0)knees.flush();
 }
}

void updateGround120Wheel(void* manager);
void updateFlight120Controls(void* manager);
void finalizeGround120(void* manager){
 finalizePublication(manager);
 if(publicationCommitted&&manager){
  if(!riding)companionSeats.publish(car);
  if(riding){
   rideContacts(manager);
   // Keep released hands on the same mounted transform as the saddle.
   Hand input[2];
   {std::lock_guard<std::mutex> guard(lock);std::copy(hands,hands+2,input);}
   const auto now=GetTickCount64();
   for(int i=0;i<2;i++){
    scene::Transform current{};
    if(!grabbed[i]&&!handOccupied[i]&&!nativeMenu&&!cabin_seat::editing&&
       input[i].valid&&now-input[i].poseAt<450&&vehicle_grip::raw(manager,i,current))
     vehicle_grip::targets[i]={true,manager,current};
   }
   spreadRideLegs();
  }
  else if(flying)updateFlight120Controls(manager);
  else updateGround120Wheel(manager);
 }
}

// Compare solved palms and the rendered rim at the end of the same publication.
struct WheelPalm {
 scene::Vec offset{},socket{};
 float error=0;
 bool calibrated=false;
};
WheelPalm wheelPalms[2]{};
scene::Vec palmSocket(void* vehicleRoot,int side){
 if(!flying&&!riding&&grabbed[side]&&stockWheel.root==vehicleRoot&&stockWheel.pivot){
  auto hub=scene::world(stockWheel.pivot);
  return hub.p+scene::rotate(hub,wheelPalms[side].socket)*hub.scale;
 }
 return vehicle_grip::targets[side].pose.p;
}
struct ReleaseOffset {
 scene::Vec local{};
 ULONGLONG start{};
};
ReleaseOffset wheelRelease[2]{};

// Grip centers measured in the 8b skin bind pose, relative to the chassis.
// The bars are welded to the fairing. Never turn the whole mesh as a rim.
scene::Vec bikeSocket(int h){
 if(!carModel)return {};
 if(int kind=motorcycles::family())return bike_fit::bars[kind-1][h];
 float side=h?1.f:-1.f;
 if(!strcmp(carModel->form,"00ABE5"))return {side*28.f,45.f,73.f};
 if(!strcmp(carModel->form,"00B482"))return {side*31.f,27.f,90.f};
 if(!strcmp(carModel->form,"00D4D8"))return {side*28.f,19.f,99.f};
 return {};
}
void measureGroundGrip(void* rig,void* vehicleRoot){
 auto wheel=vehicleRoot?scene::find(vehicleRoot,"FCSteeringWheel"):nullptr;
 bool bike=vehicleRoot&&bikeSocket(0).z>0;
 if(bike)wheel=mountedCarrier(vehicleRoot);
 if(!rig||!wheel||(!bike&&(wheel!=stockWheel.pivot||!stockWheel.rim||!stockWheel.basis)))return;
 auto wt=scene::world(wheel);
 auto manager=mounted_frame::read().manager;
 if(!(wt.scale>.001f)||!manager)return;
 for(int h=0;h<2;h++){
  auto& palm=wheelPalms[h];
  if(bike&&grabbed[h]&&!nativeMenu&&!handOccupied[h]&&vehicle_grip::targets[h].active)
   saddle_reach::apply(rig,h,wt.p+scene::rotate(wt,palm.socket)*wt.scale,true);
  if(!bike&&grabbed[h]&&testDir.empty())continue;
  auto p=scene::palm(rig,h);
  scene::Transform raw{};
  if(!vehicle_grip::raw(manager,h,raw))continue;
  auto offset=scene::inverseRotate(raw,p-raw.p);
  if(!grabbed[h]){
   if(!bike&&!testDir.empty()&&arcadeOwns){
    static std::ofstream trace(testDir+"\\free-palms.csv");
    static unsigned samples=0;
    if(samples++<9000){
     auto basis=scene::world(stockWheel.basis);
     auto point=scene::inverseRotate(basis,p-basis.p);
     trace<<GetTickCount64()<<','<<h<<','<<driveState.speed<<','<<point.x<<','<<point.y<<','<<point.z<<','<<offset.x<<','<<offset.y<<','<<offset.z;
     for(auto name:{h?"Bip01 R Forearm":"Bip01 L Forearm",h?"Bip01 R UpperArm":"Bip01 L UpperArm"}){
      auto joint=scene::find(rig,name);
      auto relative=joint?scene::inverseRotate(basis,scene::world(joint).p-basis.p):scene::Vec{};
      trace<<','<<relative.x<<','<<relative.y<<','<<relative.z;
     }
     trace<<'\n';
     if(samples%8==0)trace.flush();
    }
   }
   // A turned torso can leave a free palm several inches behind its
   // controller. Never learn that reach error as a controller calibration.
   if(!(scene::distance(offset,{})<=3.f))continue;
   palm={};
   palm.offset=offset;palm.calibrated=true;
   continue;
  }
  auto local=scene::inverseRotate(wt,p-wt.p)*(1.f/wt.scale);
  auto delta=palm.socket-local;
  palm.error=scene::distance(delta,{});
  // A full torso turn can put a bar outside the avatar's reach even when
  // tracking still reports the controller there. Do not report false contact.
  if(bike&&palm.error>4.9f){
   grabbed[h]=false;controlHeld[h]=false;vehicle_grip::targets[h]={};
   std::lock_guard<std::mutex> guard(lock);hands[h].rimPressAt=0;hands[h].gripClaim=false;
   if(!testDir.empty())log("Released unreachable motorcycle grip");
  }
  if(!testDir.empty()){
   static std::ofstream out(testDir+"\\rim-contact.csv");static unsigned rows=0;
   // Keep enough bounded samples for three bikes and the gearbox tests in
   // a single simulator run. This stream does not exist in an ordinary ride.
   if(rows++<64000)out<<GetTickCount64()<<','<<h<<','<<wheelAngle<<','<<palm.error<<','<<vehicle_grip::applied[h]<<','<<local.x<<','<<local.y<<','<<local.z<<','<<palm.socket.x<<','<<palm.socket.y<<','<<palm.socket.z<<','<<offset.x<<','<<offset.y<<','<<offset.z<<'\n';
   if(rows%32==0)out.flush();
  }
 }
}

// Every car script ends its exit with player.SyncPos SelfRef 0 0 "Null". That
// leaves JIP holding the car itself, with no owner, for the rest of the session.
// If the car is deleted later, JIP's next position sync reads freed memory
// (jip_nvse.dll+A8F6). Hand the attachment to the player once the exit is over.
Script* releaseSync{};
unsigned leftCar{};
ULONGLONG leftAt{};
void leaveGroundCar() {
 if(active&&!riding&&!flying&&loaded&&car){leftCar=car->id;leftAt=GetTickCount64();}
 bikeBrake={};brakingNative=false;lowBrake={};
 motorcycles::clear();
 wheelPalms[0]={};wheelPalms[1]={};wheelRelease[0]={};wheelRelease[1]={};
 cabin_seat::clear();
 if(engineMode&&car&&loaded)callOn(engineStop,car);
 restoreEnginePitch();engineMode=0;
 if(active&&!testDir.empty())vehicle_perf::write(testDir);
 if(vehicle_radio::host){
  if(loaded&&vehicle_radio::on)vehicle_radio::tune(nullptr,false,false);
  vehicle_radio::reset();
 }
 radioPressedAt=0;nextBellyFrame=0;wheelHandoff={};
 if(riding){stopRide(true);}
 passenger_ik::clearSeats();
 companionSeats.dismountAll(car,loaded&&passengersForRide?player:nullptr,flying);
 passengersForRide=false;
 restoreDrive();
 vehicle_motion::clear();
 clearStockWheel();
 clearStockCabin();
 if(seatedPose&&player&&loaded){call(stopPose);seatedPose=false;}
 seated_animation::restore();
 invalidateMountedFrame();
 if(active){
  std::lock_guard<std::mutex> guard(lock);
  for(auto& hand:hands)hand={};
 }
 active=false;flying=false;fittedFlightControls=false;car=nullptr;carModel=nullptr;drivingScript=nullptr;exitWas=false;
 steering=throttle=brake=wheelAngle=0;flightX=flightY=flightPitch=flightBank=physicalLift=0;flightButtons=0;
 weaponVisible=false;handOccupied[0]=handOccupied[1]=false;
}

void updateFlight120Controls(void* manager){
 if(!active||!flying||!car||!player||!manager)return;
 for(int h=0;h<2;h++)handOccupied[h]=vehicle_adapter::occupied(h,weaponVisible);
 auto carrier=scene::find(scene::root(car),"FCCockpitCarrier"),stick=scene::find(carrier,"FCFlightControl");
 if(!stick){resetGrips();return;}
 auto collective=scene::find(carrier,"FCFlightCollective");
 auto c=scene::world(carrier);
 Hand h[2];{std::lock_guard<std::mutex> g(lock);h[0]=hands[0];h[1]=hands[1];}
 auto now=GetTickCount64();freshActions(h,now);flight_gimbal::Axis input{};int count=0;physicalLift=0;
 scene::Transform frames[2]{};void* controls[2]={collective?collective:stick,stick};
 for(int i=0;i<2;i++){
  auto control=controls[i];auto t=scene::world(control);auto local=scene::local(control);
  for(int r=0;r<3;r++)for(int k=0;k<3;k++)local.r[r][k]=r==k?1.f:0.f;
  auto neutral=vehicle_grip::world(c,local);scene::Transform raw{};
  auto socket=scene::find(control,i?"FCFlightGripR":"FCFlightGripL");
  bool valid=socket&&vehicle_grip::raw(manager,i,raw)&&h[i].valid&&now-h[i].poseAt<450;
  if(!testDir.empty()){
   driverDiagnostic.valid[i]=valid;
   driverDiagnostic.grip[i]=scene::inverseRotate(c,raw.p-c.p)*(1/c.scale);
  }
  bool nearControl=valid&&scene::distance(raw.p,scene::world(socket).p)<18*c.scale;
  controlNear[i]=nearControl&&!nativeMenu&&!handOccupied[i];
  const bool recent=h[i].rimPressAt&&now>=h[i].rimPressAt&&now-h[i].rimPressAt<=260;
  static bool flightHoldLatched[2]{};
  if(!valid||h[i].grip<.35f||nativeMenu||handOccupied[i]){grabbed[i]=false;flightHoldLatched[i]=false;}
  else if(!grabbed[i]&&nearControl&&(h[i].gripClaim||recent||flightHoldLatched[i])&&h[i].grip>.65f){
   grabbed[i]=true;flightHoldLatched[i]=true;gripLocal[i]=vehicle_grip::relative(t,raw);flightGrabAt[i]=now;
   {std::lock_guard<std::mutex> guard(lock);hands[i].rimPressAt=0;hands[i].gripClaim=false;}
   char msg[96];sprintf_s(msg,"TTR 1.2 Vertibird %s gripped",i?"cyclic":"collective");log(msg);
  }
  if(grabbed[i]){
   auto target=vehicle_grip::world(t,gripLocal[i]);
   if(scene::distance(raw.p,target.p)>30*c.scale)grabbed[i]=false;
   else {
    auto lever=scene::inverseRotate(neutral,raw.p-neutral.p)*(1/c.scale);
    if(collective&&i==0){
     float neutralAngle=std::atan2(gripLocal[i].p.z,gripLocal[i].p.y);
     physicalLift=flight_gimbal::response((std::atan2(lever.z,lever.y)-neutralAngle)/.34906585f,0).x;
    }else{
     lever.x-=gripLocal[i].p.x;lever.y-=gripLocal[i].p.y;
     auto value=scene::find(stick,"FCGimbalV2")?flight_gimbal::fromLever(lever.x,lever.y,lever.z):flight_gimbal::response(lever.x/10,lever.y/10);
     input.x+=value.x;input.y+=value.y;++count;
    }
   }
  }
 }
 stickX=count?input.x/count:0;stickY=count?input.y/count:0;
 auto angles=flight_gimbal::angles({stickX,stickY});
 float cp=std::cos(angles.x),sp=std::sin(angles.x),cr=std::cos(angles.y),sr=std::sin(angles.y);
 mounted_frame::Mat rx={{{1,0,0},{0,cp,-sp},{0,sp,cp}}},ry={{{cr,0,sr},{0,1,0},{-sr,0,cr}}};auto rot=mounted_frame::mul(rx,ry);
 memcpy(scene::local(stick).r,rot.a,sizeof rot.a);scene::update(stick);
 if(collective){
  float angle=physicalLift*.34906585f,co=std::cos(angle),si=std::sin(angle);
  mounted_frame::Mat r={{{1,0,0},{0,co,-si},{0,si,co}}};memcpy(scene::local(collective).r,r.a,sizeof r.a);scene::update(collective);
 }
 for(int i=0;i<2;i++){
  frames[i]=scene::world(controls[i]);controlHeld[i]=grabbed[i];auto contact=gripLocal[i];
  auto socket=scene::find(controls[i],i?"FCFlightGripR":"FCFlightGripL");
  if(grabbed[i]&&socket){float blend=std::clamp(float(now-flightGrabAt[i])/100.f,0.f,1.f);blend=blend*blend*(3-2*blend);contact.p=contact.p*(1-blend)+scene::local(socket).p*blend;}
  vehicle_grip::targets[i]={grabbed[i],manager,vehicle_grip::world(frames[i],contact)};
  scene::Transform current{};
  if(!grabbed[i]&&!handOccupied[i]&&!nativeMenu&&!cabin_seat::editing&&
     h[i].valid&&now-h[i].poseAt<450&&vehicle_grip::raw(manager,i,current))
   vehicle_grip::targets[i]={true,manager,current};
 }
 if(!testDir.empty()){
  static ULONGLONG last=0;
  if(now-last>=100){
   last=now;
   std::ofstream o(testDir+"\\flight-control.json");
   float dists[2]={-1.f,-1.f};
   for(int i=0;i<2;i++){scene::Transform rw{};auto sn=scene::find(controls[i],i?"FCFlightGripR":"FCFlightGripL");if(sn&&vehicle_grip::raw(manager,i,rw))dists[i]=scene::distance(rw.p,scene::world(sn).p);}
   o<<"{\"gripped\":["<<grabbed[0]<<","<<grabbed[1]<<"],\"near\":["<<controlNear[0]<<","<<controlNear[1]<<"],\"grip\":["<<h[0].grip<<","<<h[1].grip<<"],\"dist\":["<<dists[0]<<","<<dists[1]<<"],\"sockets\":[";
   for(int i=0;i<2;i++){
    if(i)o<<",";
    auto n=scene::find(controls[i],i?"FCFlightGripR":"FCFlightGripL");
    auto p=n?vehicle_adapter::tracking(scene::world(n).p):scene::Vec{};
    o<<"["<<p.x<<","<<p.y<<","<<p.z<<"]";
   }
   o<<"],\"x\":"<<stickX<<",\"y\":"<<stickY<<",\"lift\":"<<physicalLift<<",\"separateCollective\":"<<(collective!=nullptr)<<"}";
  }
 }
}

void prepareRoadsterWheel120(void* root){
 if(!root||root==stockWheelAttempt)return;
 clearStockWheel();stockWheelAttempt=root;
 scene::Transform bind{};
 if(!insertStockWheel||!removeStockWheel||scene::find(root,"FCWheelCarrier")||!stockWheel.stockRim(root,stock_vehicle_wheel::roadster,bind))return;
 call(insertStockWheel,car);
 if(stockWheel.attach(root,stock_vehicle_wheel::roadster))log("TTR 1.2 physical Roadster wheel bound");
 else{
  call(removeStockWheel,car);
  if(auto basis=scene::find(root,"FCStockWheelBasis"))scene::moveParent(basis,nullptr);
  stockWheel.restore();
 }
}

void updateGround120Wheel(void* manager){
 if(!active||!car||!player||!manager)return;
 auto root=scene::root(car);if(!root)return;
 auto wheel=scene::find(root,"FCSteeringWheel");
 Hand hand[2];
 {std::lock_guard<std::mutex> guard(lock);std::copy(hands,hands+2,hand);}
 auto now=GetTickCount64();
 bool valid=!nativeMenu&&!cabin_seat::editing&&hand[0].valid&&hand[1].valid&&now-hand[0].poseAt<450&&now-hand[1].poseAt<450;
 freshActions(hand,now);
 bool previouslyHeld[2]={grabbed[0],grabbed[1]};
 auto bars=bikeSocket(0).z>0?mountedCarrier(root):nullptr;
 float rimRadius=10.f;
 if(bars&&scene::world(bars).scale>.001f){
  auto t=scene::world(bars);
  const bool physical=motorcycles::family()!=0;
  float forward[2]{};
  wheelHandoff={};wheelAngle=0;
  steering=valid?arcade_drive::axis(hand[0].sx):0;
  for(int i=0;i<2;i++){
   scene::Transform raw{};
   auto& palm=wheelPalms[i];
   auto socket=bikeSocket(i);
   bool available=!nativeMenu&&!cabin_seat::editing&&!handOccupied[i]&&hand[i].valid&&
      now-hand[i].poseAt<(physical?200:450)&&vehicle_grip::raw(manager,i,raw);
   const auto actual=physical?motorcycles::assembly().fork.at(socket):socket;
   auto point=t.p+scene::rotate(t,actual)*t.scale;
   float gap=available?scene::distance(raw.p+scene::rotate(raw,palm.offset),point)/t.scale:1000.f;
   controlNear[i]=available&&gap<8.f;
   if(!available||hand[i].grip<.35f||gap>20.f)grabbed[i]=false;
   else if(!grabbed[i]&&controlNear[i]&&hand[i].grip>.65f&&
           (hand[i].gripClaim||(hand[i].rimPressAt&&now-hand[i].rimPressAt<=260))){
    palm.socket=socket;
    gripLocal[i]=vehicle_grip::relative(t,raw);
    gripLocal[i].p=socket-scene::rotate(gripLocal[i],palm.offset)*(1.f/t.scale);
    grabbed[i]=true;
    std::lock_guard<std::mutex> guard(lock);hands[i].rimPressAt=0;hands[i].gripClaim=false;
   }
   controlHeld[i]=grabbed[i];
   vehicle_grip::targets[i]={grabbed[i],manager,vehicle_grip::world(t,gripLocal[i])};
   if(physical)motorcycles::raw(i,t,raw,palm.offset,forward[i]);
  }
  if(physical){
   steering=motorcycles::steer(steering,forward[0],forward[1],bikeSocket(1).x*2,now);
   wheelAngle=motorcycles::yaw;
   for(int i=0;i<2;i++)if(grabbed[i]){
    auto& palm=wheelPalms[i];palm.socket=bikeSocket(i);
    gripLocal[i]=motorcycles::presented(i,palm.socket,palm.offset,t);
    vehicle_grip::targets[i]={true,manager,vehicle_grip::world(t,gripLocal[i])};
   }
   motorcycles::articulate(root);
  }
 }else if(wheel&&wheel==stockWheel.pivot&&stockWheel.basis){
  auto t=scene::world(stockWheel.basis);
  center=scene::world(wheel).p;
  right=unit(scene::rotate(t,{1,0,0}));up=unit(scene::rotate(t,stockWheel.rim->up));axis=unit(scene::cross(right,up));
  rimRadius=stockWheel.rim->radius*t.scale;
  auto wt=scene::world(wheel);
  float sum=0;int count=0;
  for(int i=0;i<2;i++){
   bool fresh=!cabin_seat::editing&&hand[i].valid&&now-hand[i].poseAt<450;
   scene::Transform raw{};bool rawOk=vehicle_grip::raw(manager,i,raw);
   if(driverDiagnostic.enabled()){
    driverDiagnostic.valid[i]=fresh&&rawOk;
    driverDiagnostic.grip[i]=scene::inverseRotate(t,raw.p-t.p)*(1.f/t.scale);
   }
   auto& palm=wheelPalms[i];
   auto d=raw.p+scene::rotate(raw,palm.offset)-center;
   float x=dot(d,right),y=dot(d,up),z=dot(d,axis),rad=std::sqrt(x*x+y*y);
   float angle=std::atan2(y,x);bool nearRim=rawOk&&std::abs(z)<14*t.scale&&std::abs(rad-rimRadius)<12*t.scale;
   controlNear[i]=nearRim&&!handOccupied[i]&&!nativeMenu;
   if(!fresh||!rawOk||handOccupied[i]||hand[i].grip<.35f||nativeMenu){grabbed[i]=false;continue;}
   const bool recent=hand[i].rimPressAt&&now>=hand[i].rimPressAt&&now-hand[i].rimPressAt<=260;
   if(!grabbed[i]&&nearRim&&(hand[i].gripClaim||recent)&&hand[i].grip>.65f){
    auto point=(right*std::cos(angle)+up*std::sin(angle))*rimRadius;
    palm.socket=scene::inverseRotate(wt,point)*(1.f/wt.scale);
    grabbed[i]=true;grabAngle[i]=angle;grabWheel[i]=wheelAngle;gripLocal[i]=vehicle_grip::relative(wt,raw);
    if(palm.calibrated)gripLocal[i].p=palm.socket-scene::rotate(gripLocal[i],palm.offset)*(1.f/wt.scale);
    {std::lock_guard<std::mutex> guard(lock);hands[i].rimPressAt=0;hands[i].gripClaim=false;}
    char msg[96];sprintf_s(msg,"TTR 1.2 wheel grip hand=%d",i);log(msg);
   }
   if(grabbed[i]){
    auto targetPose=vehicle_grip::world(wt,gripLocal[i]);
    if(scene::distance(raw.p,targetPose.p)>42*t.scale){grabbed[i]=false;continue;}
    sum+=grabWheel[i]+wrap(angle-grabAngle[i]);count++;
   }
  }
  const bool physical=count&&valid;
  const float requested=physical?std::clamp(sum/count,-1.5707963f,1.5707963f)
                                :(valid?-arcade_drive::axis(hand[0].sx)*1.5707963f:0.f);
  wheelAngle=wheelHandoff.follow(physical,valid,wheelAngle,requested,now);
  auto& local=scene::local(wheel);scene::Vec n=unit(scene::inverseRotate(t,axis));float co=std::cos(wheelAngle),si=std::sin(wheelAngle),v=1-co;
  float q[3]={n.x,n.y,n.z};for(int row=0;row<3;row++)for(int col=0;col<3;col++)local.r[row][col]=(row==col?co:0)+q[row]*q[col]*v;
  local.r[0][1]-=n.z*si;local.r[0][2]+=n.y*si;local.r[1][0]+=n.z*si;local.r[1][2]-=n.x*si;local.r[2][0]-=n.y*si;local.r[2][1]+=n.x*si;scene::update(wheel);
  steering=std::clamp(-wheelAngle/1.5707963f,-1.f,1.f);
  wt=scene::world(wheel);for(int i=0;i<2;i++){controlHeld[i]=grabbed[i];vehicle_grip::targets[i]={grabbed[i],manager,vehicle_grip::world(wt,gripLocal[i])};}
 }else{
  wheelHandoff={};steering=valid?arcade_drive::axis(hand[0].sx):0;wheelAngle=0;
  for(int i=0;i<2;i++){controlNear[i]=controlHeld[i]=grabbed[i]=false;vehicle_grip::targets[i]={};}
 }
 // Empty, released hands must follow the current mounted pose too. Native
 // contact history may still be in the previous world frame at road speed.
 // Never override an item, menu interaction or an expired controller.
 for(int i=0;i<2;i++){
  auto& release=wheelRelease[i];
  scene::Transform current{};
  if(grabbed[i]||handOccupied[i]||nativeMenu||cabin_seat::editing||
     !hand[i].valid||now-hand[i].poseAt>=450||!vehicle_grip::raw(manager,i,current)){
   release={};continue;
  }
  if(bars||(wheel&&stockWheel.pivot==wheel&&stockWheel.basis)){
   auto basis=scene::world(bars?bars:stockWheel.basis);
   if(previouslyHeld[i]){
    // Ease away from the grip in this frame's cabin. Never interpolate
    // absolute positions across frames of a moving car.
    auto delta=vehicle_grip::world(scene::world(bars?bars:wheel),gripLocal[i]).p-current.p;
    if(scene::distance(delta,{})<18.f)release={scene::inverseRotate(basis,delta),now};
   }
   if(release.start&&now-release.start<145){
    float u=float(now-release.start)/145.f;
    current.p=current.p+scene::rotate(basis,release.local)*(1.f-u*u*(3.f-2.f*u));
   }else release={};
  }
  vehicle_grip::targets[i]={true,manager,current};
 }
 if(!testDir.empty()){
  static ULONGLONG last=0;
  if(now-last>=100){
   last=now;
   const bool hasRim=wheel&&wheel==stockWheel.pivot&&stockWheel.basis;
   auto c=hasRim?vehicle_adapter::tracking(center):scene::Vec{};
   auto r=hasRim?vehicle_adapter::tracking(center+right*rimRadius):scene::Vec{};
   auto u=hasRim?vehicle_adapter::tracking(center+up*rimRadius):scene::Vec{};
   if(bars){
    auto t=scene::world(bars);
    r=vehicle_adapter::tracking(t.p+scene::rotate(t,bikeSocket(1))*t.scale);
    u=vehicle_adapter::tracking(t.p+scene::rotate(t,bikeSocket(0))*t.scale);
   }
   std::ofstream o(testDir+"\\vehicle-state.json");
   o<<"{\"active\":true,\"car\":"<<car->id<<",\"movingRim\":"<<(stockWheel.skins[0]&&stockWheel.driven?1:0)<<",\"angle\":"<<wheelAngle<<",\"steer\":"<<steering<<",\"gas\":"<<throttle<<",\"brake\":"<<brake<<",\"knees\":"<<knee_steering::weight<<",\"grabbed\":["<<grabbed[0]<<","<<grabbed[1]<<"],\"center\":["<<c.x<<","<<c.y<<","<<c.z<<"],\"right\":["<<r.x<<","<<r.y<<","<<r.z<<"],\"up\":["<<u.x<<","<<u.y<<","<<u.z<<"]}";
  }
 }
}

// The car's own script unlocks the driver when they climb out. A car that is
// disabled or deleted under them never runs it, and TTWVR 1.3.1 keeps the whole
// body hidden while the controls stay locked. Finish the exit in its place.
bool carGone(Form* target){return !target||(scene::field<unsigned>(target,8)&0x820);}
void rescueDriver(Form* vehicle){
 if(!rescueLost||!loaded||!active||riding||flying)return;
 if(vehicle&&vehicle==car){variable("Driving",0);variable("PassMode",0);variable("Dismount",0);}
 call(rescueLost);
 log("Driver released: the car was removed while they were seated");
}

// The car still needs its own attachment until its exit sequence has finished.
void finishCarExit(){
 if(!leftCar)return;
 if(active||!loaded||!releaseSync){leftCar=0;return;}
 if(GetTickCount64()-leftAt<250)return;
 auto old=static_cast<Form*>(vehicle_adapter::lookup(leftCar));
 if(!carGone(old)){
  auto step=callOn(getVar,old,"Dismount"),driving=callOn(getDriving,old);
  if(step.type!=1||driving.type!=1||step.value.number!=0||driving.value.number!=0)return;
 }
 leftCar=0;
 call(releaseSync);
 log("Car attachment released after the driver's exit");
}

void tickGroundCar() {
 vehicle_perf::Scope measure(0,!testDir.empty());
 mainThread=GetCurrentThreadId();
 finishCarExit();
 if(companionSeats.pending.vehicle){
  if(active)companionSeats.pending={};
  else if(GetTickCount64()>=companionSeats.pending.at){
   // nativeMenu is the last in-cabin sample. The pilot exit sequence can
   // cover that frame with a fade, so sample the menu again on foot.
   auto menu=call(getMenu);
   companionSeats.finishExit(player,menu.type!=1||menu.value.number!=0);
  }
 }
 if(active&&!nativeMenu){
  auto delta=call(getDelta);
  if(delta.type==1)seated_animation::advance(float(delta.value.number));
 }
 vehicle_grip::owner=mainThread;
 if(flightFeature&&flightBase&&getFlight&&getPiloting&&(requestedModes.load()&FlightMode)){
  auto flight=call(getFlight),piloting=call(getPiloting);
  auto bird=vehicle_adapter::stillThere(flight.type==2?flight.value.form:nullptr,vehicle_adapter::seenFlight);
  auto birdRoot=bird?scene::root(bird):nullptr;
  const auto pilotModel=bird?scene::field<Form*>(bird,0x20):nullptr;
  const bool isJean=jeanBase&&pilotModel==jeanBase;
  if(bird&&(pilotModel==flightBase||isJean)&&piloting.type==1&&piloting.value.number==1&&scene::find(birdRoot,"PlayerPos")){
   auto p=call(getPlayer);player=p.type==2?p.value.form:nullptr;
   if(car!=bird){
    leaveGroundCar();car=bird;cabin_seat::board(isJean?"JeanPlane":"Vertibird");flightPitch=flightBank=0;
    passengersForRide=passengerSetting();
    auto heading=callOn(getAngleZ,player);flightHeading=heading.type==1?float(heading.value.number):0;
    if(showPilot)call(showPilot);call(allowDriveCombat);
    log(isJean?"TTR 1.2 pilot entered Jean plane":"TTR 1.2 pilot entered Vertibird cockpit");
   }
   flying=true;active=true;call(allowDriveCombat);ensureSeatedPose();
   prepareStockCabin(birdRoot);
   if(passengersForRide)companionSeats.tick(car,player,nullptr,true);
   auto cockpit=scene::find(birdRoot,"FCCockpitCarrier");
   const bool hasHandles=scene::find(cockpit,"FCFlightGripR")&&scene::find(cockpit,"FCFlightGripL");
   fittedFlightControls=hasHandles;
   if(cockpit){
    // The simulator dolly sees the outside skin. Restore the cockpit cutaway
    // on the very first pilot frame. Never expose it on the Jean conversion.
    const bool exterior=!stockCabin.propeller&&!testDir.empty()&&GetModuleHandleW(L"bvr_xrsim32.dll")
                        &&bool(std::ifstream(testDir+"\\external-eye.flag"));
    for(auto name:{"BodyMain","BodyTail"})if(auto body=scene::find(birdRoot,name)){
     auto& flags=scene::field<unsigned>(body,0x30);
     flags=exterior?(flags&~1u):(flags|1u);
    }
    if(auto caps=scene::find(cockpit,"VertibirdHull01:2"))scene::field<unsigned>(caps,0x30)|=1u;
   }
   auto menu=call(getMenu),weapon=call(getWeaponOut);
   nativeMenu=menu.type!=1||menu.value.number!=0;
   cabin_seat::tick();
   weaponVisible=weapon.type!=1||weapon.value.number!=0;
   auto now=GetTickCount64();
   if(!nativeMenu&&attachNoseCam&&detachNoseCam&&projectBellyCam&&cockpit&&now>=nextBellyFrame&&scene::find(cockpit,"VertibirdTerminal01:1")&&scene::find(cockpit,"FCVertibirdBellyCam")){
    LARGE_INTEGER freq{},t0{},t1{};QueryPerformanceFrequency(&freq);QueryPerformanceCounter(&t0);
    // AttachExtraCamera supplies its own orientation. Write the actual lens
    // after attachment and before projection, just as the Eyebot recorder does.
    auto attached=call(attachNoseCam,car);
    double status=-1;
    if(attached.type==1&&attached.value.number==1){
     auto camera=scene::find(birdRoot,"FCVertibirdBellyStill");
     auto mount=scene::find(cockpit,"FCVertibirdBellyCam");
     auto cabin=scene::world(cockpit);
     scene::Transform lens{};lens.scale=1; lens.p=scene::world(mount).p;
     for(int row=0;row<3;row++){
      lens.r[row][0]=cabin.r[row][1];
      // Stock terminal UVs run right-to-left and bottom-to-top.
      lens.r[row][1]=-cabin.r[row][2];
      lens.r[row][2]=-cabin.r[row][0];
     }
     if(camera&&scene::setWorld(camera,lens)){
      auto projected=call(projectBellyCam,car);
      if(projected.type==1)status=projected.value.number;
     }
     call(detachNoseCam,car);
    }
    QueryPerformanceCounter(&t1);
    const uint64_t elapsedUs=freq.QuadPart?uint64_t((t1.QuadPart-t0.QuadPart)*1000000/freq.QuadPart):0;
    // Limit the instrument to 30 Hz and back off when another view costs over 8% of the budget.
    nextBellyFrame=GetTickCount64()+std::max<ULONGLONG>(33,elapsedUs/80);
    if(!testDir.empty()){
     static ULONGLONG reportAt=0;
     if(now>=reportAt){
      reportAt=now+1000;
      std::ofstream(testDir+"\\flight-screen.json")<<"{\"vehicle\":"<<car->id<<",\"projectResult\":"<<status<<",\"costUs\":"<<elapsedUs<<"}";
     }
    }
   }
   for(int hi=0;hi<2;hi++)handOccupied[hi]=vehicle_adapter::occupied(hi,weaponVisible);
   Hand h[2];{std::lock_guard<std::mutex> g(lock);h[0]=hands[0];h[1]=hands[1];}
   bool live=!nativeMenu&&!cabin_seat::editing;
   auto sampleAt=GetTickCount64();freshActions(h,sampleAt);
   for(auto& v:h)live=live&&v.valid&&sampleAt-v.poseAt<450;
   const bool cyclicGripped=live&&hasHandles&&controlHeld[1]&&h[1].grip>.35f;
   const bool collectiveGripped=live&&hasHandles&&controlHeld[0]&&h[0].grip>.35f;
   const bool thumbR=std::abs(h[1].sx)>.15f||std::abs(h[1].sy)>.15f;
   flightX=live?(cyclicGripped?(thumbR?h[1].sx:stickX):(!hasHandles||!handOccupied[1]?h[1].sx:0)):0;
   flightY=live?(cyclicGripped?(thumbR?h[1].sy:stickY):(!hasHandles||!handOccupied[1]?h[1].sy:0)):0;
   auto flightDelta=call(getDelta);float flightDt=flightDelta.type==1?std::clamp(float(flightDelta.value.number),0.f,.05f):0;
   const bool plane=stockCabin.propeller!=nullptr;
   float lift=collectiveGripped?(std::abs(h[0].sy)>.15f?h[0].sy:physicalLift):(!handOccupied[0]?h[0].sy:0);
   float yaw=!handOccupied[0]&&std::abs(h[0].sx)>.18f?h[0].sx:0;
   if(plane&&live){
    jean::motor.start();
    auto& motion=stockCabin.motion;
    if(h[1].x&&!weaponVisible&&!handOccupied[1])lift=1;
    if(h[0].x&&!cabin_seat::offer&&!weaponVisible&&!handOccupied[0])lift=-1;
    motion.step(flightDt,flightY,flightX,lift,yaw);
    flightY=motion.speed;flightX=0;lift=motion.climb;yaw=motion.turn;
    if(hideRotorOverlay)call(hideRotorOverlay);
    stockCabin.turnProp(flightDt,flightY);
    if(moveJean){
     auto ctrl=callOn(getVar,car,"Controlling"),land=callOn(getVar,car,"Landing");
     if(ctrl.type==1&&ctrl.value.number&&land.type==1&&!land.value.number)
      jeanTravel.advance(car,player,stockCabin.carrier,flightDt,motion.speed,moveJean);
     else jeanTravel={};
     flightY=0; // no second translation from the carrier animation
    }
   }
   flightPitch=arcade_drive::approach(flightPitch,plane?-stockCabin.motion.climb*10.f:-arcade_drive::axis(flightY)*14.f,flightDt*35.f);
   auto landing=callOn(getVar,car,"Landing");
   float bankTarget=live&&landing.type==1&&landing.value.number==0?(plane?-stockCabin.motion.bank*24.f:-arcade_drive::axis(flightX)*12.f):0;
   flightBank=arcade_drive::approach(flightBank,bankTarget,flightDt*30.f);
   unsigned bankBits;memcpy(&bankBits,&flightBank,4);callOn(setFlightBank,car,bankBits);
   throttle=live&&!weaponVisible&&h[1].triggerClaim?h[1].trigger:0;
   brake=live&&!weaponVisible&&h[0].triggerClaim?h[0].trigger:0;
   flightButtons=0;
   if(live){
    if(!plane&&h[1].x&&!weaponVisible&&!handOccupied[1])flightButtons|=32768;
    if(!plane&&h[0].x&&!cabin_seat::offer&&!weaponVisible&&!handOccupied[0])flightButtons|=64;
    if(h[1].b)flightButtons|=4096|64;
    if(h[0].b)flightButtons|=32;
    if(h[1].stick)flightButtons|=16384;
    if(h[0].stick)flightButtons|=8192;

    if(lift>.22f)flightButtons|=32768;else if(lift<-.22f)flightButtons|=64;

    flightHeading=std::fmod(flightHeading+yaw*60*flightDt+360.f,360.f);
    unsigned bits;memcpy(&bits,&yaw,4);call(yawFlight,bits);
   }
   if(!testDir.empty()){
    static ULONGLONG last=0;
    if(now-last>=100){
     last=now;
     auto px=callOn(getX,car),py=callOn(getY,car),pz=callOn(getZ,car),ctrl=callOn(getVar,car,"Controlling"),land=callOn(getVar,car,"Landing");
     std::ofstream o(testDir+"\\flight-state.json");
     o<<"{\"active\":true,\"live\":"<<live<<",\"car\":"<<car->id<<",\"cabin\":"<<(cockpit!=nullptr)<<",\"handles\":"<<hasHandles<<",\"jean\":"<<(stockCabin.propeller!=nullptr)<<",\"motor\":"<<(jean::motor.source!=nullptr)<<",\"flaps\":"<<stockCabin.flaps<<",\"bank\":"<<stockCabin.motion.bank<<",\"climb\":"<<stockCabin.motion.climb<<",\"terrainReady\":"<<jeanTravel.ready<<",\"blocked\":"<<jeanTravel.blocked<<",\"agl\":"<<jeanTravel.clearance
      <<",\"x\":"<<px.value.number<<",\"y\":"<<py.value.number<<",\"z\":"<<pz.value.number
      <<",\"sx\":"<<flightX<<",\"sy\":"<<(plane?stockCabin.motion.speed:flightY)<<",\"lift\":"<<physicalLift<<",\"buttons\":"<<flightButtons
      <<",\"controlling\":"<<ctrl.value.number<<",\"landing\":"<<land.value.number<<"}";
    }
   }
   return;
  }
  if(flying)leaveGroundCar();
 }
 // FO3 + FNV Creature Riding (Bighorner, Brahmin/Caravan Pack Brahmin, Yao Guai, Nightstalker, Giant Radscorpion, Deathclaw)
 if(rideEnabled&&!flying&&!(active&&!riding)){
  const unsigned rm=requestedModes.load();
  bighornerEnabled=(rm&BighornerMode)!=0;
  deathclawEnabled=(rm&DeathclawMode)!=0;
  if((bighornerEnabled||deathclawEnabled)&&tickRide())return;
 }
 if(!drivingFeature||!(requestedModes.load()&DrivingMode)){if(active&&!riding)leaveGroundCar();return;}
 auto current=call(getCar);
 auto target=vehicle_adapter::stillThere(current.type==2?current.value.form:nullptr,vehicle_adapter::seenCar);
 if(active&&carGone(target)){
  rescueDriver(target);
  if(!target)car=nullptr; // Freed with its reference; never call on it again.
  leaveGroundCar();return;
 }
 auto model=findCarModel(target);
 if(!target||!model||carGone(target)){leaveGroundCar();return;}
 auto state=callOn(getDriving,target);
 if(state.type!=1||state.value.number!=3){leaveGroundCar();return;}
 if(target!=car){
  leaveGroundCar();
  auto script=callOn(getAttachedScript,target);
  if(script.type!=2||!script.value.form)return;
  car=target;drivingScript=script.value.form;
  chooseCarModel(model);cabin_seat::board(model->name);motorcycles::board();
  // These scripts hide the flat-screen driver by shrinking the entire actor.
  // Restore exactly the pre-boarding scale saved by the vehicle itself.
  if(restoreDriverScale&&(!strcmp(model->form,"00EF58")||!strcmp(model->form,"00CEC0")||!strcmp(model->form,"011784")
     ||!strcmp(model->form,"01008A")||!strcmp(model->form,"00D802")||!strcmp(model->form,"00C8AA")))
   callOn(restoreDriverScale,car);
  passengersForRide=passengerSetting();
  char msg[128];sprintf_s(msg,"TTR 1.2 driver entered %s",model->name);log(msg);
  call(allowDriveCombat);
  if(showPilot)call(showPilot);
  active=true;
 }
 auto root=scene::root(car);auto p=call(getPlayer);player=p.type==2?p.value.form:nullptr;
 if(showPilot)call(showPilot);
 if(root)prepareStockWheel(root);
 ensureSeatedPose();
 if(passengersForRide){
  // These scripts move native followers to an unrelated holding cell.
  // Stop only the initial collection pass while our cabin owns boarding.
  if(nativeCrewDrive()){
   auto pass=callOn(getVar,car,"PassMode");
   if(pass.type==1&&pass.value.number>=1&&pass.value.number<=3)variable("PassMode",0);
  }
  companionSeats.tick(car,player,carModel,false);
 }
 auto menu=call(getMenu),weapon=call(getWeaponOut);
 nativeMenu=menu.type!=1||menu.value.number!=0;
   cabin_seat::tick();
 weaponVisible=weapon.type!=1||weapon.value.number!=0;
 const int grabbedItem=build_adapter::grabbedHand(),stim=build_adapter::stimHand(),wpnHand=weaponVisible?build_adapter::drawnWeaponHand():-1;
 for(int h=0;h<2;h++)handOccupied[h]=grabbedItem==h||stim==h||wpnHand==h;
 Hand hand[2];
 {std::lock_guard<std::mutex> guard(lock);std::copy(hands,hands+2,hand);}
 auto now=GetTickCount64();
 bool valid=!nativeMenu&&!cabin_seat::editing&&hand[0].valid&&hand[1].valid&&now-hand[0].poseAt<450&&now-hand[1].poseAt<450;
 freshActions(hand,now);
 // Right-stick click is already reserved by the car. Do not take the flight binding.
 if(radio120){
  if(!valid)radioPressedAt=0;
  else if(hand[1].stick&&!radioPressedAt)radioPressedAt=now;
  else if(!hand[1].stick&&radioPressedAt){
   vehicle_radio::pending.fetch_or(now-radioPressedAt>=700?1u:2u);
   radioPressedAt=0;
  }
  if(!nativeMenu)vehicle_radio::tick();
  if(!testDir.empty()){
   static ULONGLONG nextReport=0;
   if(now>=nextReport){
    nextReport=now+200;
    std::string label;
    if(radioName&&vehicle_radio::station){
     auto title=call(radioName,vehicle_radio::station);
     if(title.type==3&&title.value.string){
      for(auto p=title.value.string;*p;p++)if(*p>=32&&*p<127&&*p!='"'&&*p!='\\')label+=*p;
      build_adapter::freeGameString(title.value.string);
     }
    }
    std::ofstream(testDir+"\\ground-radio.json")<<"{\"label\":\""<<label<<"\",\"vehicle\":"<<car->id<<",\"station\":"<<(vehicle_radio::station?vehicle_radio::station->id:0)<<",\"on\":"<<vehicle_radio::on<<",\"count\":"<<vehicle_radio::stations.size()<<"}";
   }
  }
 }
 auto gear=callOn(getVar,car,"Reverse"),momentum=callOn(getVar,car,"Momentum");
 float demand=(hand[1].triggerClaim?hand[1].trigger:0)-(hand[0].triggerClaim?hand[0].trigger:0);
 bool pedalLive=valid&&!weaponVisible&&gear.type==1&&momentum.type==1;
 // These 8b scripts share a momentum timer but have different brake limits.
 const bool tractor=carModel&&!strcmp(carModel->form,"011D4A");
 // The army truck can keep accelerating through the first brake interval
 // when its cruise timer is left running. Keep its original steering.
 const bool truck=carModel&&!strcmp(carModel->form,"00E3DC");
 const float brakeLimit=(bikeSocket(0).z>0||tractor)?5.f:(nativeCrewDrive()||truck)?3.f:0.f;
 auto pedals=bikeBrake.update(demand,pedalLive,gear.value.number!=0,float(momentum.value.number));
 if(motorcycles::family()){
  const bool reverse=gear.value.number!=0;
  float speed=arcadeOwns?driveState.speed:momentum.type==1?float(momentum.value.number)*.1f*(reverse?-1:1):0;
  motorcycles::input(hand,pedalLive,speed,now);
  auto& bike=motorcycles::pedals;
  bool backwards=bike.gear<0;
  bool change=backwards!=reverse&&std::abs(speed)<.07f&&pedalLive;
  pedals={backwards==reverse?bike.throttle:0.f,bike.brake,backwards,change};
  if(!arcadeOwns&&pedals.gas>0)pedals.gas*=bike.limit/(backwards?1.8f:12.f);
 }
 throttle=pedals.gas;brake=valid&&!weaponVisible?pedals.brake:0;
 updateDrive();
 updateEngineAudio();
 kneeDriving=valid&&((arcadeOwns&&std::abs(driveState.speed)>.35f)||(momentum.type==1&&momentum.value.number>.5))&&!grabbed[0]&&!grabbed[1];
 if(!arcadeOwns){
  if(pedals.changeGear)variable("Reverse",pedals.reverse?1.f:0.f);
  if(!throttle)variable("Throttle",0);
  if(!brake)variable("BrakeForce",0);
  else if(brakeLimit>0){
   variable("CruiseControl",0);
   variable("BrakeForce",brakeLimit*brake);
   if(!brakingNative)variable("MomentumTimer",0);
  }
  // BTR-80 uses a different low gear. Its own brake ramp must run to completion.
  if(brake>0&&pedalLive&&(nativeCrewDrive()||tractor||truck)&&strcmp(carModel->form,"014CF5")){
   const float measured=float(momentum.value.number);
   const float limited=lowBrake.step(measured,now);
   if(limited<measured)variable("Momentum",limited);
  }else lowBrake={};
  // The tractor can carry residual travel from the preceding animation
  // even after its own script has reached idle. Suppress that travel only
  // while stationary with the brake held. Gravity and collision stay native.
  if(tractor){
   if(brake>0&&pedalLive&&momentum.value.number==0&&vehicle_motion::install())
    vehicle_motion::command(car,0);
   else vehicle_motion::clear();
  }
  brakingNative=brake>0&&brakeLimit>0;
 }
 if(valid&&hand[1].b&&!exitWas)variable("Dismount",1);
 exitWas=hand[1].b;
 if(!testDir.empty()){
  static ULONGLONG last=0;
  if(now-last>=100){
   last=now;
   auto x=callOn(getX,car),y=callOn(getY,car);
   auto yaw=callOn(getAngleZ,car);
   std::ofstream(testDir+"\\road-motion.json")<<"{\"ref\":"<<car->id<<",\"tick\":"<<now<<",\"x\":"<<x.value.number<<",\"y\":"<<y.value.number<<",\"angle\":"<<yaw.value.number<<",\"arcade\":"<<arcadeOwns<<"}";
   std::ofstream(testDir+"\\ground-car.txt")<<car->id<<" "<<steering<<" "<<throttle<<" "<<brake<<" "<<momentum.value.number<<" "<<x.value.number<<" "<<y.value.number;
  }
 }
}

void groundMessage(Message* m) {
 if(m->type==NewGame||m->type==PostLoadGame||m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type))
    roadside::reset();
 if(m->type==DeferredInit){
  if(selectedTravel&DrivingMode){
   engineIdle=fc::nvse::loadFunction(*scripts,"Vehicles/StartEngineIdle");
   engineDrive=fc::nvse::loadFunction(*scripts,"Vehicles/StartEngineDrive");
   engineStop=fc::nvse::loadFunction(*scripts,"Vehicles/StopEngine");
  }
  cabin_seat::init();radio120=vehicle_radio::init();
  roadside::init();
  radioName=compile("ref item\nbegin function {item}\nSetFunctionValue (item.LNGetName)\nend");
  if(!radio120)log("TTR 1.2 radio unavailable");
  getPlayer=compile("player",true);getPlayedIdle=compile("player.GetPlayedIdle",true);
  getCar=compile("GetRefVariable \"CurrentCarRef\" (GetFormFromMod \"UmDrivingVIIIb.esp\" \"000ADE\")",true);
  getDriving=compile("GetVariable \"Driving\"",true);
  getMenu=compile("MenuMode",true);getWeaponOut=compile("player.IsWeaponOut",true);
  getAttachedScript=compile("GetScript",true);
  getX=compile("GetPos X",true);getY=compile("GetPos Y",true);getZ=compile("GetPos Z",true);getAngleZ=compile("GetAngle Z",true);getDelta=compile("GetSecondsPassed",true);
  releaseSync=compile("begin function {}\nplayer.SyncPos player 0 0 \"Null\"\nend");
  rescueLost=compile("begin function {}\nplayer.SyncPos player 0 0 \"Null\"\nEnablePlayerControls\nplayer.SetActorAlpha 1\nend");
  setVerticalVelocity=compile("float velocity\nbegin function {velocity}\nSetActorVelocity Z velocity\nend");
  readFrequency=fc::nvse::loadFunction(*scripts,"Vehicles/ReadFrequency");
  setFrequency=fc::nvse::loadFunction(*scripts,"Vehicles/SetFrequency");
  insertStockWheel=compile("ref vehicle\nbegin function {vehicle}\nInsertNode vehicle 3 \"Bip01 Spine|FCStockWheelBasis\"\nInsertNode vehicle 3 \"FCStockWheelBasis|FCSteeringWheel\"\nInsertNode vehicle 3 \"FCSteeringWheel|FCStockWheelSkin\"\nend");
  removeStockWheel=compile("ref vehicle\nbegin function {vehicle}\nInsertNode vehicle 2 \"FCSteeringWheel|FCStockWheelSkin\"\nInsertNode vehicle 2 \"FCStockWheelBasis|FCSteeringWheel\"\nInsertNode vehicle 2 \"Bip01 Spine|FCStockWheelBasis\"\nend");
  // The local patch both selects the Jean kit and removes the pilot
  // creature's ambient rotor. Other aircraft and sound forms stay intact.
  auto jeanFlag=call(compile("GetFormFromMod \"FC Jean Plane.esp\" \"000800\"",true));
  jeanBase=jeanFlag.type==2?jeanFlag.value.form:nullptr;
  if(jeanBase)moveJean=compile("float px\nfloat py\nfloat pz\nbegin function {px,py,pz}\nSetPosEx px py pz\nend");
  if(jeanBase)hideRotorOverlay=compile("begin function {}\nSetUIFloat \"HudMainMenu\\_31VertibirdHUDVis\" 0\nend");
  if(jeanBase)attachJean=compile("ref vehicle\nbegin function {vehicle}\nInsertNode vehicle 3 \"FCCockpitCarrier|FCJeanShell\"\nAttachModel vehicle 3 \"FCJeanShell|Vehicles\\NVSmallPropPlane01.nif\"\nAttachModel vehicle 3 \"FCCockpitCarrier|FilthyCasual\\jean-kit.nif\"\nend");
  insertStockCabin=compile("ref vehicle\nbegin function {vehicle}\nInsertNode vehicle 3 \"Bip01 Spine1|FCCockpitCarrier\"\nInsertNode vehicle 3 \"FCCockpitCarrier|FCStockCabin\"\nInsertNode vehicle 3 \"FCCockpitCarrier|FCStockPilotAnchor\"\nInsertNode vehicle 3 \"FCCockpitCarrier|FCPilotEye\"\nAttachModel vehicle 3 \"FCStockCabin|PlayerVertibird\\vertibirdinterior.nif\"\nAttachModel vehicle 3 \"FCStockCabin|PlayerVertibird\\vertibirdinterior_console.nif\"\nAttachModel vehicle 3 \"FCCockpitCarrier|FilthyCasual\\flight-controls.nif\"\nend");
  removeStockCabin=compile("ref vehicle\nbegin function {vehicle}\nInsertNode vehicle 2 \"Bip01 Spine1|FCCockpitCarrier\"\nend");
  attachNoseCam=compile("ref vehicle\nbegin function {vehicle}\nSetFunctionValue (vehicle.AttachExtraCamera \"FCVertibirdBellyStill\" 1 \"FCVertibirdBellyCam\")\nend");
  detachNoseCam=compile("ref vehicle\nbegin function {vehicle}\nvehicle.AttachExtraCamera \"FCVertibirdBellyStill\" 0\nend");
  projectBellyCam=compile("ref vehicle\nbegin function {vehicle}\nSetFunctionValue (vehicle.ProjectExtraCamera \"FCVertibirdBellyStill\" \"VertibirdTerminal01:1\" 76 512 0)\nend");
  stockCabinEnabled=true;
  getVar=fc::nvse::loadFunction(*scripts,"Vehicles/ReadVariable");
  restoreDriverScale=compile("float saved\nbegin function {}\nlet saved := GetVariable \"PScale\"\nif eval saved > 0 && saved <= 10 && ((abs ((player.GetScale) - 0.3)) < 0.001 || (abs ((player.GetScale) - 0.8)) < 0.001)\nplayer.SetScale saved\nendif\nend");
  setVar=fc::nvse::loadFunction(*scripts,"Vehicles/WriteVariable");
  allowDriveCombat=fc::nvse::loadFunction(*scripts,"Vehicles/AllowCombat");
  refreshSeat=fc::nvse::loadFunction(*scripts,"Vehicles/RefreshSeat");
  showPilot=fc::nvse::loadFunction(*scripts,"Vehicles/ShowPilot");
  sitPose=fc::nvse::loadFunction(*scripts,"Vehicles/StartSeatIdle");
  stopPose=fc::nvse::loadFunction(*scripts,"Vehicles/StopSeatIdle");
  if(selectedTravel&FlightMode)flightControlLocks=fc::nvse::loadFunction(*scripts,"Vehicles/FlightSeatLocks");
  yawFlight=compile("float axis\nbegin function {axis}\nplayer.SetAngle Z (player.GetAngle Z + axis * 60 * GetSecondsPassed)\nend");
  setFlightBank=compile("float angle\nbegin function {angle}\nSetAngle Y angle\nend");
  auto base=call(compile("GetFormFromMod \"UmDrivingVIIIb.esp\" \"00E6BC\"",true));
  supported=base.type==2?base.value.form:nullptr;
  indexVehicleFamilies();
  if(supported&&fleetModels.find(supported->id)==fleetModels.end())fleetModels.emplace(supported->id,&vehicle_fleet::models[0]);
  auto fb=call(compile("GetFormFromMod \"Player Vertibird.esm\" \"0045B4\"",true));
  flightBase=fb.type==2?fb.value.form:nullptr;
  auto fs=call(compile("GetFormFromMod \"Player Vertibird.esm\" \"0045B6\"",true));
  flightScript=fs.type==2?fs.value.form:nullptr;
  if(flightBase){
   getFlight=compile("GetRefVariable \"PilotingBird\" (GetFormFromMod \"Player Vertibird.esm\" \"000AE7\")",true);
   getPiloting=compile("GetVariable \"Piloting\" (GetFormFromMod \"Player Vertibird.esm\" \"000AE7\")",true);
  }
  const bool gripOk=vehicle_grip::install();
  const bool frameOk=mounted_frame::install();
  const bool pubOk=frameOk&&vehicle_publication::install(beginPublication,endPublication,anchorPublication,finalizeGround120,observeBody,nullptr);
  log(gripOk?"TTR 1.2 physical vehicle grip hook installed":"TTR 1.2 physical vehicle grip hook refused (stick only)");
  log(pubOk?"TTR 1.2 full seat/body/camera publication installed":"TTR 1.2 vehicle seat publication refused");
  const bool cars=(selectedTravel&DrivingMode)&&supported&&getCar&&getDriving&&getAttachedScript;
  const bool aircraft=(selectedTravel&FlightMode)&&flightBase&&flightScript&&getFlight&&getPiloting&&yawFlight&&setFlightBank&&flightControlLocks;
  drivingFeature=cars;
  flightFeature=aircraft;
  if(vehicle_glazing::candidate&&(cars||aircraft)){
   parkedActors=compile("GetActorsByProcessingLevel 0",true);
   log(parkedActors&&vehicle_glazing::init()?"TTR 1.2 window impacts ready":"TTR 1.2 window events unavailable");
  }
  companionSeats.init();
  rideEnabled=bighornerEnabled=deathclawEnabled=(selectedTravel&vehicle_selection::riding)!=0;
  // Keep recovery available to saves that were made while mounted.
  initRide();
  ready=(cars||aircraft||rideEnabled)&&getPlayer&&getMenu&&getWeaponOut&&getX&&getY&&getVar&&setVar&&allowDriveCombat&&installVehicleCommands(cars,aircraft);
  installedModes=ready?((cars?DrivingMode:0u)|(aircraft?FlightMode:0u)|(rideEnabled?(BighornerMode|DeathclawMode):0u)):0u;
  requestedModes=installedModes;
  controlsAvailable=installedModes;
  if(!testDir.empty())std::ofstream(testDir+"\\vehicle-modes.json")<<"{\"selected\":"<<selectedTravel
   <<",\"available\":"<<installedModes<<",\"requested\":"<<requestedModes.load()<<"}";
  log(aircraft?"TTR 1.2 Vertibird flight + physical cyclic/collective ready":"TTR 1.2 Vertibird dependency not loaded");
  log(cars?"TTR 1.2 Ground driving ready":"TTR 1.2 Ground driving dependency not loaded");
 }
 if(m->type==NewGame||m->type==PostLoadGame){leaveGroundCar();loaded=m->type==NewGame||m->data!=nullptr;if(loaded&&getPlayer){auto p=call(getPlayer);player=p.type==2?p.value.form:nullptr;}}
 if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)){
  if(riding)stopRide(false);
  leaveGroundCar();leftCar=0;vehicle_adapter::seenCar=vehicle_adapter::seenFlight={};loaded=false;player=nullptr;
 }
 if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)||m->type==NewGame||m->type==PostLoadGame){
  rideRestorePending=loaded&&m->type==PostLoadGame&&rideLeaseVersion&&ttr_field::h4();
  rideHostileRef=0;
  wild_injector::reset();
  pocket_horse::clearState(loaded);
 }
 if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)||m->type==NewGame||m->type==PostLoadGame)
  companionSeats.pending={};
 if(vehicle_glazing::enabled){
  if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type))vehicle_glazing::clear();
  if(m->type==PostLoadGame||m->type==NewGame)vehicle_glazing::subscribeProjectiles();
  if(m->type==MainLoop&&ready&&loaded)vehicle_glazing::tick();
 }
 if(m->type==MainLoop&&ready&&loaded){
  roadside::tick();
  // A save can contain a borrowed restraint even if rides were since disabled.
  if(rideRestorePending)restoreRideLease();
  if(rideHostileRef)tickRideHostility();
  if(rideEnabled&&(requestedModes.load()&vehicle_selection::riding)){
   pocket_horse::tick();
   wild_injector::tickPop();
  }else if(riding)stopRide(true);
  if(requestedModes.load()&(DrivingMode|FlightMode|BighornerMode|DeathclawMode))tickGroundCar();else leaveGroundCar();
 }
}
