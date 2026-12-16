#pragma once
#include <windows.h>
#include <string>

namespace fc_profile {
// Resolve a launcher-provided settings file once at startup. A stock
// installation without an explicit local profile keeps its existing paths.
inline std::string file(const char* leaf) {
    char root[MAX_PATH]{};
    const auto n=GetEnvironmentVariableA("FC_PROFILE_DIR",root,MAX_PATH);
    if(n<3 || n>=MAX_PATH || root[1]!=':' || (root[2]!='\\' && root[2]!='/')) return {};
    auto path=std::string(root,n)+"\\"+leaf;
    if(path.size()>=MAX_PATH) return {};
    const auto attributes=GetFileAttributesA(path.c_str());
    if(attributes==INVALID_FILE_ATTRIBUTES || (attributes&FILE_ATTRIBUTE_DIRECTORY)) return {};
    return path;
}
}
