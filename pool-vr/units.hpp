#pragma once
#include <cmath>
namespace poolunits {
// Scene transforms are measured in Fallout units. The table and ball
// scripts use a 1000 x 500 coordinate system regardless of asset scale.
constexpr double worldPerMetre=70.;
constexpr double tablePerWorld=4.5;
constexpr double nineFoot=1000./2.54;
inline double perMetre(double scale){
 return (std::isfinite(scale)&&scale>.01)?worldPerMetre*tablePerWorld/scale:0.;
}
}
