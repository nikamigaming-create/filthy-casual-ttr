#pragma once
#include <cstring>

namespace eyebot::camera_menu {
// The native panel and worn screen share the existing wrist button IDs.
// Keep the exact order, including Back, identical to stick navigation.
struct Choice { int id; const char* label; };
struct List {
    Choice rows[5]{};
    int count=0;
    void add(int id,const char* label){rows[count++]={id,label};}
    int index(int id)const{
        for(int i=0;i<count;++i)if(rows[i].id==id)return i;
        return -1;
    }
};
inline constexpr char standby[]="[ STANDBY ]", launch[]="[ READY TO LAUNCH ]",
    flight[]="[ LIVE FLIGHT ]", parked[]="[ PARKED - READY ]",
    recording[]="[ REC - RECORDING ]", captured[]="[ TAKE CAPTURED ]",
    saved[]="[ MP4 SAVED ]", exporting[]="[ ENCODING MP4... ]";
inline List choices(const char* status,bool library,bool confirming,unsigned clips,bool onArm=true){
    List menu;
    if(library){
        if(confirming&&clips){
            menu.add(7110,"CANCEL");
            menu.add(7114,"CONFIRM DELETE");
        }else{
            // The full screen previews a still. Looping playback is a worn
            // page feature. Keep Back ahead of Delete when it is the only clip.
            const bool stillOnly=clips==1&&!onArm;
            if(stillOnly)menu.add(7110,"BACK");
            if(clips){
                if(!stillOnly)menu.add(7112,clips==1?"PLAY AGAIN":"NEXT CLIP");
                if(clips>1)menu.add(7111,"PREVIOUS");
                menu.add(7113,"DELETE CLIP");
            }
            if(!stillOnly)menu.add(7110,"BACK");
        }
    }else if(!std::strcmp(status,standby)||!std::strcmp(status,"STOWED")){
        menu.add(7102,"LAUNCH EYEBOT");
        menu.add(7107,"CLIP LIBRARY");
        menu.add(7110,"BACK");
    }else if(!std::strcmp(status,flight)){
        menu.add(7103,"PARK");
        // While piloting, both sticks steer. A/B park, X takes a photo.
        // Stow is available in the parked menu.
        menu.add(7104,"SNAP PHOTO");
    }else if(!std::strcmp(status,parked)||!std::strcmp(status,saved)){
        menu.add(7105,!std::strcmp(status,parked)?"START RECORDING":"RECORD NEW");
        if(!std::strcmp(status,parked))menu.add(7104,"SNAP PHOTO");
        menu.add(7108,"FLY & RE-AIM");
        menu.add(7107,"CLIP LIBRARY");
        menu.add(7109,"STOW EYEBOT");
    }else{
        if(!std::strcmp(status,recording))menu.add(7102,"STOP RECORDING");
        if(!std::strcmp(status,captured)){
            menu.add(7106,"SAVE COLOR MP4");
            menu.add(7107,"CLIP LIBRARY");
        }
        menu.add(7110,"BACK");
    }
    return menu;
}
}
