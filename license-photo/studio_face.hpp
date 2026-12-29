// The private simulator hides the first-person head on the same model
// used by the character editor. Operate only inside an armed appearance menu.
#pragma once
#include "../flat_script.hpp"
#include "studio_eye.hpp"

namespace license_studio {
class Face {
    RightEye eye;
    Script *bones = nullptr, *race = nullptr, *label = nullptr, *repaint = nullptr;
    bool seen = false, announced = false;
    int mask = 0, refreshed = -1;
    ULONGLONG settle = 0;

    bool hasPlayerRace() const {
        Element e{};
        const bool found = flat::call(race, e) && e.type == 2 && e.value.form && e.value.form->id;
        flat::release(e);
        return found;
    }

public:
    bool prepare() {
        if (!eye.configure()) {
            flat::log("Invalid FC_STUDIO_FACE_RECT. Expected a 4:5 rectangle in the 1920x1080 mono eye.");
            return false;
        }
        // Match the mirror safeguards in playable_races.inl. Only touch
        // the hidden scale range. TTWVR controls the model outside the menu.
        bones = flat::compile("studio head", R"FC(begin function {}
 float s
 int touched
 let s := player.GetNifScale "Bip01 Neck1" 1
 if s > 0 && s < 0.002
  player.SetNifScale "Bip01 Neck1" 1 1
  let touched := 1
 endif
 let s := player.GetNifScale "Bip01 Head" 1
 if s > 0 && s < 0.002
  player.SetNifScale "Bip01 Head" 1 1
  let touched := touched + 2
 endif
 SetFunctionValue touched
end)FC");
        race = flat::compile("studio race", "player.GetRace", true);
        label = flat::compile("studio Age", R"(GetUIString "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/string")", true);
        // Prove that JIP's row 47 is xNVSE's row 2 and that this really is
        // the integral Age slider. Only its original value reaches FaceGen.
        // Restore both the UI value and page in the same game-thread call.
        repaint = flat::compile("studio mirror", R"FC(begin function {}
 float v
 int previousPage
 int refreshed
 let previousPage := GetUIFloat "RaceSexMenu/user0"
 SetUIFloatGradual "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/_fcStudioProbe" 31
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/_fcStudioProbe" != 31
  return
 endif
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user0" != 2
  return
 endif
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user2" != 1
  return
 endif
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user3" != 10
  return
 endif
 let v := GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user1"
 if v < 1 || v > 10 || v != floor v
  return
 endif
 SetUIFloatGradual "RaceSexMenu/user0" 2
 if v < 10
  SetUIFloatGradual "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/user1" (v + 1)
  let refreshed := ClickMenuButton "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/RSM_slider_arrow_left" 1
 else
  SetUIFloatGradual "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/user1" (v - 1)
  let refreshed := ClickMenuButton "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/RSM_slider_arrow_right" 1
 endif
 if GetUIFloat "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:2/user1" != v
  SetUIFloatGradual "RaceSexMenu/NOGLOW_BRANCH/RSM_Background/RSM_slider_option:47/user1" v
  let refreshed := 0
 endif
 SetUIFloatGradual "RaceSexMenu/user0" previousPage
 SetFunctionValue refreshed
end)FC");
        return bones && race && label && repaint;
    }

    void update(bool first, bool changed, int page, ULONGLONG now, bool dialog) {
        if (first) {
            seen = announced = false;
            mask = 0;
            refreshed = -1;
            settle = 0;
        }
        if (first || changed) eye.begin();
        if (dialog) return;
        const auto prior = mask;
        mask |= int(flat::number(bones));
        if (!seen && page >= 0 && page <= 3 && hasPlayerRace()) {
            seen = true;
            if ((page == 0 || page == 2) && flat::string(label) == "Age") {
                refreshed = int(flat::number(repaint));
                settle = now + 125;
                eye.begin();
            }
        }
        if (mask != prior) settle = now + 125;
    }

    bool ready(ULONGLONG now) {
        if (!seen || now < settle) return false;
        if (!announced) {
            flat::log("Studio face. Hidden bones %d, Age refresh %d, source %s.",
                      mask, refreshed, eye.selected() ? "mono right eye" : "native");
            announced = true;
        }
        return true;
    }

    bool usingEye() const { return eye.selected(); }
    Image capture() {
        const auto previous = eye.frame();
        auto image = eye.capture();
        if (!previous && image.valid()) flat::log("Studio portrait from eye frame %llu.", eye.frame());
        return image;
    }
};
inline Face face;
}
