#pragma once
namespace vehicle_selection {
constexpr unsigned car=1,aircraft=2,riding=4|8;
constexpr unsigned flags(bool drive,bool fly,bool ride){
    return (drive?car:0u)|(fly?aircraft:0u)|(ride?riding:0u);
}
// Profiles predating modular installs have no marker folder. A modern
// installation with no active travel module must not enable the whole fleet.
constexpr unsigned allowed(bool modular,bool drive,bool fly,bool ride){
    return modular?flags(drive,fly,ride):flags(true,true,true);
}
constexpr unsigned enabled(unsigned available,bool drive,bool fly,bool ride){
    return flags(drive,fly,ride)&available;
}
}
