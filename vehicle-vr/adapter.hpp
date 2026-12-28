#pragma once
#include "../build_adapter.hpp"
namespace vehicle_adapter {
// JIP LN ToggleObjectCollision uses a per-reference flag. Read it only on
// the verified build so boarding cannot undo another mod's collision state.
inline bool knownPassengerCollision(){
 static const bool known=[]{
  constexpr unsigned char expected[32]={0x9D,0x27,0x79,0x64,0x7E,0xD0,0xCE,0x63,0x04,0x33,0x90,0xF4,0x7F,0xC9,0x78,0xE3,0x23,0x4A,0xF8,0xE5,0x58,0xDC,0x6C,0xB6,0xBC,0xB2,0x31,0x47,0x8A,0x2D,0x74,0xD4};
  unsigned char hash[32]{};
  return build_adapter::moduleDigest(GetModuleHandleW(L"jip_nvse.dll"),hash)&&!memcmp(hash,expected,sizeof hash);
 }();
 return known;
}
inline bool passengerCollisionEnabled(void* actor){
 return actor&&knownPassengerCollision()&&!(scene::field<unsigned char>(actor,0x5F)&2);
}
inline void* manager(){auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();return b?reinterpret_cast<void*(__cdecl*)()>(b+(build_adapter::inventory120?ttr_field::get().manager:0x141CDu))():nullptr;}
inline float unitsPerMetre(){auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();if(!b)return 0;auto settings=reinterpret_cast<unsigned char*(__cdecl*)()>(b+(build_adapter::inventory120?ttr_field::get().settings:0xB235u))();if(!settings)return 0;float v=*reinterpret_cast<float*>(settings+0x28);return std::isfinite(v)&&v>=20&&v<=200?v:0;}
// Exact native grip query; pose target before the arm solve.
inline bool gripPoint(void* manager,int hand,scene::Vec& point){
 auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();float rotation[9]{};
 return b&&manager&&reinterpret_cast<bool(__thiscall*)(void*,bool,bool,scene::Vec*,float*)>(b+(build_adapter::inventory120?ttr_field::get().grip:0x70ACB0u))(manager,hand!=0,false,&point,rotation);
}
inline bool rawGripPoint(void* manager,int hand,scene::Vec& point){
 auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();float rotation[9]{};
 return b&&manager&&reinterpret_cast<bool(__thiscall*)(void*,bool,bool,scene::Vec*,float*)>(b+(build_adapter::inventory120?ttr_field::get().rawGrip:0x70AFC0u))(manager,hand!=0,false,&point,rotation);
}
// All three offsets belong to the verified manager. Position is followed
// by a 3x3 rotation. The grip query selects +A0 or +E0 for the hands.
inline unsigned headPosition(){return ttr_field::is130()?0x60u:0x20u;}
inline unsigned headRotation(){return headPosition()+12u;}
inline scene::Vec handWorldCorrection(void* manager,int hand){return scene::field<scene::Vec>(manager,(ttr_field::is130()?0x1D5C:0x1A14)+hand*12);}
inline scene::Vec rawStageGrip(void* manager,int hand){return scene::field<scene::Vec>(manager,(ttr_field::is130()?0xA0:0x60)+hand*0x40);}
inline bool heldPolicyVerified(){if(build_adapter::inventory120)return true;auto b=build_adapter::heldModule();if(!b)return false;
 const unsigned char policy[]={0x80,0x7C,0x24,0x08,0x00,0x74,0x24,0x8B,0x4C,0x24,0x04,0x51,0xE8,0xDF,0xDB,0xFF,0xFF,0x83,0xC4,0x04,0x84,0xC0,0x75,0x10};
 const unsigned char held[]={0x8B,0x44,0x24,0x04,0x74,0x08,0x39,0x05};
 const unsigned char freeze[]={0xF6,0x06,0x03,0x74,0x04};
 return !memcmp(b+0x2135D0,policy,sizeof policy)&&b[0x1BBB40]==0x80&&b[0x1BBB41]==0x3D&&scene::field<unsigned char*>(b,0x1BBB42)==b+0x1538805&&!memcmp(b+0x1BBB47,held,sizeof held)&&!memcmp(b+0x47253C,freeze,sizeof freeze);
}
inline bool occupied(int hand,bool weaponVisible){
 if(build_adapter::inventory120){
  return build_adapter::grabbedHand()==hand||build_adapter::stimHand()==hand||(weaponVisible&&build_adapter::drawnWeaponHand()==hand);
 }
 auto b=build_adapter::heldModule();return !b||(weaponVisible&&reinterpret_cast<bool(__cdecl*)(int,bool)>(b+0x2135D0)(hand,true))||reinterpret_cast<bool(__cdecl*)(int)>(b+0x1BBB40)(hand)||build_adapter::stimHand()==hand;
}
// Same native actor-state query consumed by TTR's publication at 3F58A8.
inline int actorState(void* actor){auto b=build_adapter::heldModule();return b&&actor?reinterpret_cast<int(__cdecl*)(void*)>(b+0x46FDE0)(actor):-1;}
// Same exact-build world-to-tracking conversion used by the core diagnostics.
inline scene::Vec tracking(scene::Vec point){
 auto b=build_adapter::inventory120?build_adapter::inventory120:build_adapter::heldModule();scene::Vec result{};if(!b)return result;
 const bool v120=build_adapter::inventory120!=nullptr;
 auto manager=reinterpret_cast<void*(__cdecl*)()>(b+(v120?ttr_field::get().manager:0x141CDu))();
 if(manager)reinterpret_cast<scene::Vec*(__thiscall*)(void*,scene::Vec*,const scene::Vec*)>(b+(v120?ttr_field::get().trackingPoint:0x711040u))(manager,&result,&point);
 return result;
}
// Retail Actor::lifeState 108, verified against JIP LN GameObjects.h. A
// temporary ride restriction is restored only while it still owns state 5.
inline bool restrained(void* actor){return actor&&scene::field<unsigned>(actor,0x108)==5;}

// Current-runtime TESForm map, same retail contract used by the core's physical
// item adapter. Never resolve a live ref through a previous save's mod mapping.
// The flat part sets flatGame: there the game itself is the only host to check.
inline bool flatGame=false;
inline Form* lookup(unsigned id){
 if(!id||(!flatGame&&!build_adapter::inventory120&&!build_adapter::heldModule()))return nullptr;
 struct Entry{Entry* next;unsigned key;Form* data;};
 struct Map{void* vt;unsigned buckets;Entry** table;unsigned count;};
 auto map=*reinterpret_cast<Map**>(0x11C54C0);
 if(!map||!map->table||!map->buckets||map->buckets>1000000)return nullptr;
 unsigned budget=0;for(auto e=map->table[id%map->buckets];e&&budget++<100000;e=e->next)if(e->key==id)return e->data;
 return nullptr;
}

// The vehicle mods keep a plain pointer to the last car or aircraft. Once that
// reference is deleted the pointer is stale, so its form cannot even be read.
// Note the ID while it is new, then ask the game whether it still exists.
struct SeenVehicle{Form* form{};unsigned id{};};
inline SeenVehicle seenCar,seenFlight;
inline Form* stillThere(Form* form,SeenVehicle& seen){
 if(!form){seen={};return nullptr;}
 if(form!=seen.form)seen={form,form->id};
 if(lookup(seen.id)!=form)return nullptr;
 // The game can still list a deleted reference after its contents are freed,
 // and a new form can take over both the ID and the address.
 const auto type=scene::field<unsigned char>(form,4);
 if((scene::field<unsigned>(form,8)&0x20)||type<0x3A||type>0x3C)return nullptr;
 const auto base=scene::field<unsigned>(form,0x20);
 return base>=0x10000&&!(base&3)?form:nullptr;
}

}
