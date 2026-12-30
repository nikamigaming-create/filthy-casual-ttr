#pragma once
namespace fc_archery {
struct Axes {
 float origin[3]{},forward[3]{},up[3]{};
};
using Post=unsigned(__cdecl*)(int,const Axes*);
}
