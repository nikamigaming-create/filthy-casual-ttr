#pragma once
#include <cstdint>
#include <algorithm>

namespace asset_condition {
// An object ID belongs to the match, never to the local save. Snapshot
// revisions count accepted mutations. Only the owner spends repair stock.
enum class Asset : uint8_t { Car, Aircraft, Scout, Defense, Guard };
struct Condition {
    uint32_t room, object, owner;
    Asset kind;
    uint32_t revision=0;
    uint8_t hp=100;
    uint16_t parts=0;
    uint32_t destruction=0;

    bool operational() const {return hp>0;}
    bool canScout() const {return kind==Asset::Scout && operational();}
    bool vehicle() const {return kind==Asset::Car || kind==Asset::Aircraft;}

    bool change(uint32_t actor,uint32_t expected,int delta){
        if(!room||!object||!owner||actor!=owner||expected!=revision||revision==UINT32_MAX||
           !delta||delta>100||delta< -100)return false;
        if(delta<0){
            if(!hp)return false;
            hp=uint8_t((std::max)(0,int(hp)+delta));
            if(!hp&&vehicle())++destruction;
        }else{
            if(kind==Asset::Guard||hp==100||(!hp&&vehicle()))return false;
            const int restored=(std::min)(delta,100-int(hp));
            const auto cost=(restored+24)/25;
            if(parts<cost)return false;
            parts=uint16_t(parts-cost);
            hp=uint8_t(hp+restored);
        }
        ++revision;
        return true;
    }
};
}
