#pragma once
#include <cstring>
namespace cabin_geometry {
// Stock UmDriving 8b root coordinates. Seat is often a script origin below
// the vehicle. Keep eye, hip and footwell data together. A zero eye uses
// the live steering hub. Enclosed hulls without a bench use a raised view.
struct Fit { const char* id; scene::Vec eye,hip; float floor; };
inline constexpr Fit fits[]={
 // Cushion in front of the back at Y -65. Keep the right knee behind
 // the center stack (Y -20.4) and room for the left toe at the firewall.
 {"00E6BC",{-20,-49,107},{-20,-54,65},39},
 {"0010A8",{-43,146,217},{-42,130,172},145},
 {"014CF3",{30,-15,240},{30,-29,194},157},
 {"014CF5",{-40,88,220},{-40,73,175},157},
 {"01008A",{-40,40,99},{-40,25,66},40},
 {"007B0B",{-17,11,106},{-17,-4,67},34},
 {"012308",{-29,99,163},{-29,85,119},79},
 {"00EF58",{-38,28,86},{-32,13,56},25},
 {"00D802",{-40,69,100},{-40,54,66},29},
 {"00EC79",{-45,163,215},{-45,151,166},142},
 {"00A347",{0,-45,125},{0,-60,80},28},
 {"00A064",{0,-28,201},{0,-43,157},117},
 {"00CEC0",{0,52,74},{0,40,35},22},
 {"010C06",{-19,-42,111},{-19,-57,66},16},
 {"00E0FC",{-61,35,125},{-61,20,80},45},
 {"008966",{-29,-22,111},{-27,-29,64},39.3f},
 {"014CF2",{-34,-35,239},{-34,-50,193},160},
 {"006CB3",{},{-26,-9,66},31.6f},
 {"011784",{0,20,145},{0,5,101},58},
 {"014CF4",{35,15,245},{35,0,198},156},
 {"00C8AA",{-28,21,104},{-27,6,66},34},
 {"00A345",{0,-90,106},{0,-105,61},30},
 {"011D4A",{-43,13,249},{-43,-2,204},159},
 {"00E3DC",{},{-45,95,172.5f},144.6f},
 {"00D80D",{-46,59,148},{-47,44,108},88}
};
inline const Fit* find(const char* id){
 if(id)for(auto& fit:fits)if(!std::strcmp(id,fit.id))return &fit;
 return nullptr;
}
}
