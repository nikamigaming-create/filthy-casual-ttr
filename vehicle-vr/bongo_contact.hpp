#pragma once
// Called once, on the game thread, after shoulder, elbow and palm publication.
void playShoulderDrums(void* root,void* body,void* rig){
 auto& drum=shoulder_drum::drums;
 auto manager=mounted_frame::read().manager;
 if(!body||!rig||!manager||nativeMenu||cabin_seat::editing||weaponVisible||
    !rideChallenge.controlled||!ridingSpecies||!ridingSpecies->shoulderSeat||wild_injector::owned){
  drum.reset();return;
 }
 auto head=scene::find(root,"Bip01 Head");
 if(!head){drum.reset();return;}
 auto skull=scene::world(head),level=scene::world(body);
 if(!(skull.scale>.05f&&skull.scale<5.f)){drum.reset();return;}
 auto centre=skull.p+scene::rotate(skull,shoulder_drum::centre)*skull.scale;
 auto relative=[&](scene::Vec p){return scene::inverseRotate(level,p-centre)*(1.f/skull.scale);};
 Hand input[2];
 {std::lock_guard<std::mutex> guard(lock);std::copy(hands,hands+2,input);}
 static const double hz=[](){LARGE_INTEGER f;QueryPerformanceFrequency(&f);return double(f.QuadPart);}();
 LARGE_INTEGER stamp;QueryPerformanceCounter(&stamp);
 const auto now=GetTickCount64();
 for(int h=0;h<2;h++){
  auto& stroke=drum.stroke[h];
  auto& target=vehicle_grip::targets[h];
  if(!shoulder_drum::freeHand(target.active&&target.manager==manager&&input[h].valid,
         now-input[h].poseAt,grabbed[h],handOccupied[h],input[h].grip,input[h].trigger)){
   stroke={};continue;
  }
  auto grip=vehicle_adapter::rawStageGrip(manager,h);
  auto hand=scene::palm(rig,h);
  auto palm=relative(hand);
  // A dropped arm solve must not count as a downstroke, even if it
  // coincides with real controller motion. Measure before cap correction.
  float miss=scene::distance(hand,target.pose.p)/skull.scale;
  if(!(miss<=6.f))stroke={};
  float force=miss<=6.f?stroke.update(stamp.QuadPart/hz,palm,grip):0.f;
  // Let a tapping palm meet the surface as the head bobs. Only remove
  // shallow penetration, never drag a released hand along with the rider.
  float surface=shoulder_drum::capHeight(palm);
  if(stroke.contact&&surface>0&&palm.z<surface&&surface-palm.z<12.f){
   auto goal=centre+scene::rotate(level,{palm.x,palm.y,surface})*skull.scale;
   saddle_reach::apply(rig,h,goal,true);
  }
  bool played=force>0&&drum.hit(h,force);
  if(!testDir.empty()){
   static std::ofstream o(testDir+"\\bongo.csv");
   static unsigned rows=0;
   if(o&&rows++<60000){
    auto final=relative(scene::palm(rig,h));
    o<<stamp.QuadPart<<','<<car->id<<','<<rideGait<<','<<h<<','<<grip.y
     <<','<<palm.x<<','<<palm.y<<','<<palm.z<<','<<force<<','<<played
     <<','<<final.x<<','<<final.y<<','<<final.z<<','<<miss<<'\n';
    if(force>0||rows%30==0)o.flush();
   }
  }
 }
}
