#include "../vehicle-vr/glazing_hit.hpp"
#include <cassert>
#include <limits>
int main(){using namespace glazing_hit;Vec a{-1,-1,0},b{1,-1,0},c{0,1,0};float f=0;
 assert(segment({0,0,2},{0,0,-2},a,b,c,f)&&std::abs(f-.5f)<1e-6f);
 assert(segment({0,0,-2},{0,0,2},a,b,c,f)); // both sides, any shooter
 assert(!segment({3,0,2},{3,0,-2},a,b,c,f)); // nearby bodywork is not glass
 assert(!segment({0,0,2},{0,0,1},a,b,c,f)); // stopped before the window
 assert(!segment({0,0,2},{1,0,2},a,b,c,f));
 assert(!segment({0,0,0},{0,0,0},a,b,c,f));
 assert(!segment({0,0,std::numeric_limits<float>::quiet_NaN()},{0,0,1},a,b,c,f));
 assert(!segment({0,0,2},{0,0,-2},a,a,a,f));
 // A barrel can cross a pane while its tip passes above the pane. Checking
 // only the tip trajectory misses this real shaft contact.
 assert(!segment({0,3,2},{0,3,-2},a,b,c,f));
 assert(segment({0,-3,2},{0,3,-2},a,b,c,f));
}
