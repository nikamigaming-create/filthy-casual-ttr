#pragma once

// Used by the 1.3.1 gameplay path after host verification. The two joints
// below carry the collar lengths. Their rotations belong to the native solver.
// Long sessions at large exterior world coordinates can accumulate translation
// error in these two local offsets, even when the user is standing still.
#include <cmath>
#include "scene_adapter.hpp"
#include "vehicle-vr/body_adapter.hpp"

namespace shoulder_span {
struct Fit {
    void* rig=nullptr;
    void* joint[2]{};
    scene::Vec home[2]{};
    bool measured=false;
    unsigned samples=0, corrections=0, observed=0, stage=0;
    float offsets[2]{}, before[2]{};
    unsigned postCount=0, rejected=0;
    float residual=0;

    void clear(){*this=Fit{};}

    // Only accept the stock humanoid hierarchy and proportions. The reference
    // lengths are in unscaled bone-local units. They identify the compatible
    // skeleton, never a replacement target for the player's live offsets.
    static bool bone(void* node,void* parent,float expected,float tolerance){
        if(!node||!parent||scene::parent(node)!=parent)return false;
        const auto& t=scene::local(node);
        return std::isfinite(t.scale)&&std::abs(t.scale-1.f)<.01f&&
               scene::distance(t.p,{expected,0,0})<tolerance;
    }
    void observe(void* root,bool post){
        if(!root){clear();return;}
        if(!ttr_field::v131Selected()||!vehicle_body::verified())return;
        ++observed;
        void* current[2]{};
        for(int i=0;i<2;++i){
            // Start at the same tracked arm as the runtime hand diagnostics.
            // TTWVR can carry another hidden rig under the same scene root.
            stage=10*(i+1);
            auto arm=scene::find(root,i?"Bip01 R UpperArm":"Bip01 L UpperArm");
            if(!arm)return;
            (post?offsets:before)[i]=scene::distance(scene::local(arm).p,{});
            ++stage;
            auto collar=scene::parent(arm);
            if(!collar||strcmp(scene::name(collar),i?"Bip01 R Clavicle":"Bip01 L Clavicle"))return;
            ++stage;
            if(!bone(arm,collar,11.2375f,1.2f))return;
            ++stage;
            auto elbow=scene::find(root,i?"Bip01 R Forearm":"Bip01 L Forearm");
            if(!bone(elbow,arm,17.3637f,.35f))return;
            ++stage;
            auto hand=scene::find(root,i?"Bip01 R Hand":"Bip01 L Hand");
            if(!bone(hand,elbow,18.1286f,.35f))return;
            current[i]=arm;
        }
        // The keys are for identity comparisons only. Never dereference a
        // pointer saved from a previous frame. Verify both sides before writing.
        if(measured&&(root!=rig||current[0]!=joint[0]||current[1]!=joint[1]))clear();
        stage=30;
        if(!measured){
            for(void* arm:current)
                if(!(scene::distance(scene::local(arm).p,{11.2375f,0,0})<.30f))return;
            rig=root;
            for(int i=0;i<2;++i){joint[i]=current[i];home[i]=scene::local(current[i]).p;}
            measured=true;
        }
        stage=31;
        ++samples;
        if(post)++postCount;
        // Ignore sub-millimetre motion. Correct only translation, in parent
        // space, before the next native pose. Never pin the hand or head.
        for(int i=0;i<2;++i){
            auto& p=scene::local(current[i]).p;
            if(scene::distance(p,home[i])>.105f){
                // Native world-space pins otherwise reapply the old length
                // during Update. Release only this arm at the correction.
                vehicle_body::releaseWorldOverride(current[i]);
                p=home[i];
                scene::update(current[i]);
                auto delta=scene::distance(scene::local(current[i]).p,home[i]);
                if(delta>residual)residual=delta;
                if(delta<.02f)++corrections;else ++rejected;
            }
        }
    }
};
inline Fit player;
}
