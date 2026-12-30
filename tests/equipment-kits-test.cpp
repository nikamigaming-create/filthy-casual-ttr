#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../eyebot/equipment_kits.hpp"
#include <cassert>
#include <cstdio>

namespace {
using namespace fc_equipment_kits;
int active[]{1,2};
int layout=0, blockedHand=-1, blockedProfile=-1;
bool busy=false;
int __cdecl wheel(int hand){return active[hand];}
int __cdecl saved(int){return 15;}
bool __cdecl use(int hand,int profile){
    if(hand==blockedHand && profile==blockedProfile)return false;
    active[hand]=profile;
    return true;
}
unsigned __cdecl holster(unsigned action,unsigned profile){
    if(action==0)return 0x100u|(unsigned(layout)<<12);
    if(busy || action!=2)return 0;
    layout=int(profile);
    return 1;
}
}
int main(){
    using namespace fc_equipment_kits;
    Providers providers{wheel,use,holster,saved};
    const Links original{2,1,0}, kit{3,0,2};
    assert(providers.current()==original);
    blockedHand=0; blockedProfile=0;
    assert(apply(kit,providers)==Apply::MissingWheel && providers.current()==original);
    blockedHand=-1; busy=true;
    assert(apply(kit,providers)==Apply::HolsterBusy && providers.current()==original);
    busy=false;
    assert(apply(kit,providers)==Apply::Done && providers.current()==kit);
    assert(apply(original,providers)==Apply::Done && providers.current()==original);
    assert(apply({5,-1,3},providers)==Apply::Unavailable && providers.current()==original);
    wchar_t tmp[MAX_PATH]{},filename[MAX_PATH]{};
    assert(GetTempPathW(MAX_PATH,tmp) && GetTempFileNameW(tmp,L"FCK",0,filename));
    assert(!load(filename,0));
    assert(save(filename,0,original) && save(filename,2,kit));
    assert(load(filename,0)==original && !load(filename,1) && load(filename,2)==kit);
    assert(!save(filename,3,kit) && !save(filename,0,{7,0,0}));
    assert(WritePrivateProfileStringW(L"Equipment",L"Kit3",L"0,8,2",filename));
    assert(!load(filename,2) && load(filename,0)==original);
    assert(DeleteFileW(filename));
    std::puts("Equipment kits: independent slots, persisted links, missing-wheel rollback, busy-holster rollback and invalid data passed");
}
