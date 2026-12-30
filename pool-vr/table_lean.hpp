#pragma once
// Lets the player lean over the pool table.
//
// The rail stops the player's body, and TTWVR keeps the eyes with the body, so
// leaning in to aim used to slide the whole table away. While the player is
// lining up a shot the table lets the body through. It turns solid again when
// they walk or stop playing, but never while their head is still over it.
//
// Included by plugin.cpp, which provides call(), compile(), log() and player.
namespace table_lean {
constexpr float StickDeadzone=.2f;
constexpr ULONGLONG StickSettleMs=250;
// Half the table in model units, plus the room a standing body needs.
constexpr float HalfLength=150.f;
constexpr float HalfWidth=95.f;

Form* table=nullptr;
Form* apron=nullptr;
Script* setSolid=nullptr;
bool yielding=false;
std::atomic<ULONGLONG> stickPushedAt{0};

void initialize(){
 setSolid=compile("ref tbl\nint solid\nbegin function {tbl,solid}\n"
                  "if eval tbl\ntbl.ToggleObjectCollision solid\nendif\nend");
}

void onLeftStick(float x,float y){
 if(x*x+y*y>StickDeadzone*StickDeadzone)stickPushedAt=GetTickCount64();
}

bool walking(){return GetTickCount64()-stickPushedAt.load()<=StickSettleMs;}

bool headOverTable(){
 auto tableRoot=scene::root(table);
 auto playerRoot=scene::root(player);
 auto head=playerRoot?scene::find(playerRoot,"Bip01 Head"):nullptr;
 if(!tableRoot||!head)return false;
 const auto& tablePose=scene::world(tableRoot);
 const auto fromCentre=scene::inverseRotate(tablePose,scene::world(head).p-tablePose.p);
 return std::fabs(fromCentre.x)<HalfLength*tablePose.scale&&std::fabs(fromCentre.y)<HalfWidth*tablePose.scale;
}

void setYielding(bool yield){
 if(yield==yielding||!setSolid)return;
 if(!table||!scene::root(table)){yielding=false;return;}
 // An added table has two independent collision objects. Neither
 // should push the player's body while leaning to aim. Use the
 // selected references for both transitions, including a table switch.
 call(setSolid,table,yield?0:1);
 if(apron&&scene::root(apron))call(setSolid,apron,yield?0:1);
 yielding=yield;
 log("TABLE %s table=%08X apron=%08X",yield?"lets the player lean over":"solid",
     table->id,apron?apron->id:0);
}

void bind(Form* selected,Form* guard){
 if(table==selected&&apron==guard)return;
 setYielding(false);
 table=selected;
 apron=guard;
}

void update(bool aiming){
 setYielding((aiming&&!walking())||(yielding&&headOverTable()));
}

void reset(){
 bind(nullptr,nullptr);
}
}
