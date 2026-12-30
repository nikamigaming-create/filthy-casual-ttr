// Exercise the same editor and wheel placement code that the two device menus use.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstring>
#include <cstdio>
#include <map>
#include <string>
#include <vector>
#include "../equipment_wheel_profiles.hpp"
#include "../equipment_layout_view.hpp"
#include "../settings_ui.hpp"
struct Form { const char* name; unsigned id; };
struct Item { Form* form{}; std::string name; int count{}; };
struct Script { std::string op,key; };
struct Element { int type{}; union {Form* form; void* array;} value{}; };
namespace fc_features { enum { Consumables,Weapons }; }
namespace {
constexpr float pi=3.14159265358979323846f;
bool ready=true,loaded=true,gates[]={true,true};
bool feature(int hand){return gates[hand];}
std::map<std::string,fc::wheels::Slots<Form*>> saved;
std::map<std::string,int> activeValues;
std::vector<Item> carried[2]; int queries=0,writes=0,scans=0;
std::array<Script,16> tokens;Script saveToken{"save",""};
Script* compile(const char* op,const char* source,bool=false){
    static size_t index=0;
    const std::string expression=source;
    const auto a=expression.find('"'),b=expression.find('"',a+1);
    assert(index<tokens.size()&&a!=expression.npos&&b!=expression.npos);
    tokens[index]={op,expression.substr(a+1,b-a-1)};
    return &tokens[index++];
}
int api=1;int* scripts=&api;
}
namespace fc::nvse {
Script* loadFunction(int&, const char*){return &saveToken;}
}
namespace {
bool call(Script* fn,Element& out){
    ++queries;assert(fn->op=="read wheel slots");
    auto found=saved.find(fn->key);
    if(found==saved.end())return false;
    out.type=4;out.value.array=&found->second;return true;
}
void release(Element& e){e={};}
double number(Script* fn){
    ++queries;
    return fn->op=="read wheel selection"?activeValues[fn->key]:saved.count(fn->key)*6;
}
double number(Script* fn,int value){
    ++queries;++writes;assert(fn->op=="choose wheel profile");activeValues[fn->key]=value;return 1;
}
double number(Script* fn,int index,Form* a,Form* b,Form* c,Form* d,Form* e,Form* f){
    ++queries;++writes;assert(fn->op=="save"&&index>=1&&index<=6);
    const auto key=std::string(index<=3?"_FC.AidWheel.":"_FC.WeaponWheel.")+std::to_string((index-1)%3+1);
    saved[key]={a,b,c,d,e,f};return 6;
}
struct Arrays {
    std::size_t size(void*){return 6;}
    bool elements(void* array,Element* out,void*){
        auto& slots=*static_cast<fc::wheels::Slots<Form*>*>(array);
        for(size_t i=0;i<slots.size();++i){out[i].type=2;out[i].value.form=slots[i];}
        return true;
    }
} arraysStub;
Arrays* arrays=&arraysStub;
Script* getName=nullptr;
std::string string(Script*,Form* form){++queries;return form->name;}
bool readWheelInventory(int hand,std::vector<Item>& items,bool){++queries;++scans;items=carried[hand];return true;}
Item wheelItem(int hand,Form* form,bool){
    ++queries;
    for(const auto& item:carried[hand])if(item.form==form)return item;
    return {};
}
#include "../equipment_wheels.hpp"
}
int main(){
    using namespace fc_settings;
    using namespace wheelEquipment;
    Form pistol{"10mm Pistol",1},rifle{"Hunting Rifle",2},stim{"Stimpak",3},absent{"Absent",4};
    carried[1]={{&pistol,pistol.name,1},{&rifle,rifle.name,1}};
    carried[0]={{&stim,stim.name,2}};
    View view;
    auto command=[&](unsigned cmd,int row=-1,int dir=0){return handle(cmd,row,dir,&view,sizeof view);};
    auto choose=[&](int row){assert(command(DeviceSelect,row));};
    auto back=[&](){assert(command(DeviceBack));};
    assert(command(DeviceOpen)&&view.count==2);
    choose(0);choose(1);choose(3);choose(1); // Slot four holds only the pistol.
    assert(std::string(view.rows[3].value)==pistol.name);
    choose(7);assert(activeProfile(1)==0);
    choose(6);assert(profileMask(1)==3);
    choose(7);assert(activeProfile(1)==1&&activeProfile(0)==0);
    int calls=queries;
    for(int i=0;i<1200;++i)assert(command(DeviceRead));
    assert(queries==calls);
    int oldWrites=writes;
    assert(useProfile(1,1)&&writes==oldWrites&&!useProfile(1,3));
    const int originalScans=scans;
    std::vector<Item> physical;assert(readWheel(1,physical)&&scans==originalScans);
    assert(physical.size()==6&&physical[3].form==&pistol);
    fc_equipment::LayoutView layout{};
    assert(preview(1,1,layout) && layout.kind==fc_equipment::Kind::WeaponWheel);
    assert(layout.count==6 && layout.slots[3].form==pistol.id && layout.slots[0].form==0);
    for(int i:{0,1,2,4,5})assert(!physical[i].form);
    choose(1);choose(0);choose(1); // Move pistol from slot four to slot one.
    assert(std::string(view.rows[3].value)=="Empty");
    back();choose(1);assert(std::string(view.rows[3].value)==pistol.name); // unsaved edit discarded
    back();back();choose(1);choose(3);choose(0);choose(1);choose(6);choose(7);
    assert(activeProfile(0)==3&&activeProfile(1)==1);
    Layout desired{&absent,nullptr,&rifle,nullptr,nullptr,&pistol};
    assert(writeProfile(1,2,desired)&&useProfile(1,2));
    assert(readWheel(1,physical));
    assert(physical.size()==6&&!physical[0].form&&physical[2].form==&rifle&&physical[5].form==&pistol);
    assert(useProfile(1,0));assert(readWheel(1,physical));
    assert(physical.size()==2&&physical[0].form==&pistol);
    gates[0]=false;assert(activeProfile(0)==-1&&profileMask(0)==0&&!useProfile(0,0));
    assert(command(DeviceRead)&&std::string(view.title)=="EQUIPMENT WHEELS"&&view.count==1);
    gates[1]=false;assert(!command(DevicePresent)&&!command(DeviceRead));
    assert(handle(DeviceClose,0,0,nullptr,0));
    std::puts("Two gated wheel editors: six fixed slots, empty/missing geometry, independent saves, Automatic, discarded edits, duplicate moves, read-only redraw and unchanged-apply checks passed.");
}
