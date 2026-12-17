#pragma once
namespace saloon_slate {
constexpr const char* names[]={"FCNine_PETEL","FCNine_PETER","FCNine_EZ-PZL","FCNine_EZ-PZR","FCNine_CHETR"};
constexpr unsigned count=sizeof(names)/sizeof(names[0]);
constexpr unsigned choice(unsigned mode,bool robot){
    return mode==14?4u:(robot?2u:0u)+(mode!=15);
}
}
