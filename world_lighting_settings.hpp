#pragma once
#include <windows.h>

// World effects have their own preferences. They must never inherit the wrist
// lamp's enable flag or become enabled when another feature is selected.
namespace world_lighting {
struct Preferences { bool shadows=false,volumetrics=false; };
struct Capabilities { bool shadows=false,volumetrics=false; };
// Implemented capability is not a visual/performance acceptance claim.
inline constexpr Capabilities implemented{true,true};
// Withdrawn from the release after visible outdoor strobing. Keep the renderer
// and saved preferences for development; neither UI nor old INIs may enable it.
inline constexpr Capabilities released{false,false};
inline constexpr bool settingsVisible=released.shadows||released.volumetrics;
inline constexpr unsigned releaseFlags(unsigned wanted){
 return wanted&((released.shadows?1u:0u)|(released.volumetrics?2u:0u));
}
inline Preferences preferences;
inline Preferences effective(Preferences wanted,Capabilities available){
 return {wanted.shadows&&available.shadows,wanted.volumetrics&&available.volumetrics};
}
inline bool change(bool& value,bool available,int direction,bool select){
 if(!available||(!direction&&!select))return false;
 value=direction?direction>0:!value;return true;
}
inline Preferences read(const char* path){
 return {GetPrivateProfileIntA("WorldLighting","Shadows",0,path)!=0,
         GetPrivateProfileIntA("WorldLighting","VolumetricLighting",0,path)!=0};
}
// Save only the preference that changed, preserving the other switch and all
// unrelated settings. Callers apply it only after the write succeeds.
inline bool save(const char* path,bool shadow,bool value){
 return WritePrivateProfileStringA("WorldLighting",shadow?"Shadows":"VolumetricLighting",value?"1":"0",path)!=0;
}
}
