#pragma once
#include "field_comfort_ipc.hpp"
#include "settings_ui.hpp"
#include "wrist_light_config.hpp"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <string>

namespace fc_field_menu {

enum class RowId : uint8_t {
    None = 0,
    ReloadMode,
    VehicleSeat,
    HeightEnabled,
    HeightOffset,
    HeightReset,
    LightEnabled,
    LightBrightness,
    LightAngle,
    LightRange,
    LightColor,
    LightForward,
    LightAbove,
    RtHeadShadow,
    GripEnabled,
    GripPress,
    GripRelease,
    WalkEnabled,
    WalkDeadzone,
    WalkRunStart,
    WalkSpeed,
    FingersEnabled,
    HolsterLayout,
    HolsterLoad,
    HolsterSave,
    HolsterPreviews,
    HolsterMarkers,
    MouthUse,
    WeaponWheel,
    AidWheel,
    ControlsBook,
    Tutorials,
    HudDialogue,
    OpenControls,
    OpenSettlements,
    OpenTroops,
    NpcAllegiance,
    OpenEyebot, OpenEquipment, OpenPool,
    CrashStrength,
    DrivingStatus,
    FlightStatus, HeavyThrows, ThrowImpact, BringCompanions, CallButtercup,
    ArcheryAimArc, SandboxOverride, SandboxSupply, MutantKit, RobotRepair,
    LightMount, MutantSize
};

struct Capabilities {
    char vehicle[32]{};
    bool hasReload = false;
    bool hasLight = false;
    bool hasRtHead = false;
    bool hasHolsters = false;
    bool hasTutorial = false;
    bool hasPresentation = false;
    bool hasRemapping = false;
    bool hasWeapons = false;
    bool hasConsumables = false;
    bool hasMouth = false;
    bool hasFingers = false;
    bool hasBook = false;
    bool hasBottles = false;
    bool hasHeavyThrows = false;
    bool hasDriving = false;
    bool hasButtercup = false;
    unsigned buttercupMode = 0; // 0 pocket, 1 out, 2 unfolding, 3 folding
    bool hasPassengerSeats = false;
    bool hasFlight = false;
    bool hasSettlements = false;
    bool hasTroops = false;
    bool hasEyebot = false, hasPool = false, hasArchery = false, hasPlayableRaces = false;
    fc_field_comfort::State comfort{};
};

struct LiveValues {
    bool manualReload = false;
    bool rtHeadShadow = true;
    bool tutorialEnabled = true;
    bool hudEnabled = true;
    bool fingersEnabled = true;
    bool mouthEnabled = true;
    bool weaponsEnabled = true;
    bool consumablesEnabled = true;
    bool bookEnabled = true;
    int holsterSelected = 0;
    const char* holsterLayoutName = "INFINITY";
    bool holsterProfileSaved = false;
    bool holsterPreviews = true;
    bool holsterMarkers = false;
    int throwMode = 0;
    bool hardImpact = false;
    int crashStrength = 0;
    bool bringCompanions = false;
    bool baseOverrideAllegiance = false;
    bool archeryAimArc = true;
    bool sandboxOverride = false;
    int playerRace = 0; // 0=HUMAN, 1=GHOUL, 2=SUPER MUTANT, 3=ROBOT
    bool mutantKitClaimed = false;
    bool mutantSize = true;
    int chargeCount = 0;
    int chargeHP = 0;
    const char* chargeCode = "";
    wrist_light::Config light{};
};

struct BuiltPage {
    fc_settings::View view{};
    RowId rowIds[fc_settings::MaxRows]{};
};

inline std::string fmtFixed(float v, int digits = 1) {
    char buf[40];
    sprintf_s(buf, "%.*f", digits, v);
    return buf;
}

inline const char* onOff(bool on) { return on ? "ON" : "OFF"; }

inline const char* lightColourName(const wrist_light::Config& c) {
    return c.rgb[0] < .8f ? "GREEN"
         : c.rgb[1] < .8f ? "AMBER"
         : c.rgb[2] < .9f ? "WARM WHITE"
                          : "WHITE";
}

inline void populateTabs(fc_settings::View& v, const Capabilities& cap, const LiveValues& val, unsigned activePage) {
    v.tabCount = 0;
    v.activeTab = 0;
    auto pushTab = [&](const char* label, unsigned page) {
        if (v.tabCount >= fc_settings::MaxTabs) return;
        if (page == activePage) v.activeTab = v.tabCount;
        strcpy_s(v.tabs[v.tabCount].label, label);
        v.tabs[v.tabCount].page = page;
        ++v.tabCount;
    };
    pushTab("QUICK", fc_settings::TabQuick);
    if (cap.hasLight || cap.hasRtHead) pushTab("LIGHT", fc_settings::TabLight);
    if (cap.comfort.hasHeight || cap.comfort.hasGrip || cap.comfort.hasWalking || cap.hasFingers)
        pushTab("COMFORT", fc_settings::TabComfort);
    if (cap.hasHolsters || cap.hasWeapons || cap.hasConsumables || cap.hasMouth || cap.hasBook ||
        cap.hasArchery || (cap.hasPlayableRaces && val.playerRace>=2))   // a mutant's kit, a robot's repair
        pushTab("GEAR", fc_settings::TabGear);
    if (cap.hasRemapping || (cap.hasBook && cap.hasPlayableRaces)) pushTab("CONTROLS", fc_settings::TabControls);
    if (cap.hasButtercup || cap.hasHeavyThrows || cap.hasDriving || cap.hasFlight || cap.hasSettlements || cap.hasTroops || cap.hasEyebot || cap.hasPool) pushTab("WORLD", fc_settings::TabWorld);
}

inline BuiltPage build(const Capabilities& cap, const LiveValues& val, unsigned page) {
    BuiltPage out{};
    auto& v = out.view;
    populateTabs(v, cap, val, page);
    if (v.tabCount == 0) return out;
    // Clamp page to a valid installed tab.
    bool validPage = false;
    for (unsigned i = 0; i < v.tabCount; ++i) {
        if (v.tabs[i].page == page) { validPage = true; v.activeTab = i; break; }
    }
    if (!validPage) {
        page = v.tabs[0].page;
        v.activeTab = 0;
    }
    v.page = page;

    auto add = [&](RowId id, const char* label, const std::string& value, fc_settings::Kind kind, const char* detail) {
        if (v.count >= fc_settings::MaxRows) return;
        auto& row = v.rows[v.count];
        strcpy_s(row.label, label);
        strcpy_s(row.value, value.c_str());
        strcpy_s(row.detail, detail);
        row.kind = kind;
        out.rowIds[v.count] = id;
        ++v.count;
    };

    switch (page) {
    case fc_settings::TabQuick:
        strcpy_s(v.title, "FILTHY / QUICK");
        if (cap.hasReload)
            add(RowId::ReloadMode, "Reload mode", val.manualReload ? "MANUAL" : "AUTOMATIC", fc_settings::Toggle,
                "Automatic turns off the guide. Choose Manual to reload by hand.");
        if (cap.vehicle[0])
            add(RowId::VehicleSeat, "Adjust seat", cap.vehicle, fc_settings::Action,
                "Close Pip-Boy. Left stick moves the seat. Right sets height. A saves, B cancels.");
        if (cap.comfort.hasHeight) {
            std::string h = cap.comfort.heightEnabled
                ? ((cap.comfort.heightCm >= 0.f ? "+" : "") + fmtFixed(cap.comfort.heightCm, 0) + " cm")
                : "OFF";
            add(RowId::HeightOffset, "Seated height", h, fc_settings::Number,
                "A switches sit / stand. Left or right adjusts height by 1 cm.");
        }
        if (cap.hasLight)
            add(RowId::LightEnabled, val.light.headMount ? "Headlamp" : "Wrist flashlight", onOff(val.light.enabled), fc_settings::Toggle,
                val.light.headMount ? "Look to aim. Set the beam and color under LIGHT." :
                "Point your wrist to aim. Set the beam and color under LIGHT.");
        if (cap.hasPlayableRaces && val.playerRace==2)
            add(RowId::MutantSize, "Mutant size", val.mutantSize ? "FULL" : "HUMAN", fc_settings::Toggle,
                "Stand as tall as a real super mutant. Human size returns on mounts and in cars.");
        if (cap.hasHolsters)
            add(RowId::HolsterLayout, "Holster layout", val.holsterLayoutName, fc_settings::Number,
                "Left/right picks a layout. Empty both hands, then press A to load.");
        if (cap.hasTutorial)
            add(RowId::Tutorials, "Weapon tutorials", onOff(val.tutorialEnabled), fc_settings::Toggle,
                "Guides switch you to Manual. Choose Automatic to switch them off.");
        if (cap.hasPresentation)
            add(RowId::HudDialogue, "HUD & dialogue", onOff(val.hudEnabled), fc_settings::Toggle,
                "Keep labels steady and put speech beside the speaker.");
        if (cap.hasRtHead)
            add(RowId::RtHeadShadow, "Head shadow", onOff(val.rtHeadShadow), fc_settings::Toggle,
                "Show your head shadow in ray-traced light.");
        if (cap.hasEyebot)
            add(RowId::OpenEyebot, "Eyebot recorder", "OPEN", fc_settings::Action,
                "Fly and park to record. Open Clips to play a saved take.");
        if (cap.hasRemapping)
            add(RowId::OpenControls, "Controller mapping", "EDIT", fc_settings::Action,
                "Change a button or load a saved control scheme.");
        if (v.count == 0)
            add(RowId::None, "Installed modules", "NONE", fc_settings::Unavailable,
                "Choose what to install in Mod Organizer.");
        break;

    case fc_settings::TabLight:
        strcpy_s(v.title, "FILTHY / FLASHLIGHT");
        if (cap.hasLight) {
            add(RowId::LightEnabled, val.light.headMount ? "Headlamp" : "Wrist flashlight", onOff(val.light.enabled), fc_settings::Toggle,
                val.light.headMount ? "Turn on the Pip-Boy light, then look where you want it." :
                "Turn on the Pip-Boy light, then point your wrist.");
            add(RowId::LightMount, "Lamp worn on", val.light.headMount ? "HEAD" : "WRIST", fc_settings::Toggle,
                "Wear the lamp on your wrist or your head. The cord stretches to reach.");
            add(RowId::LightBrightness, "Brightness", fmtFixed(val.light.brightness, 1), fc_settings::Number,
                "Dim the beam for close work or turn it up to search a room.");
            add(RowId::LightAngle, "Beam width", fmtFixed(val.light.angle, 0) + " deg", fc_settings::Number,
                "Narrow the beam for a lock. Widen it for the whole door.");
            add(RowId::LightRange, "Reach", fmtFixed(val.light.range / 69.99125f, 0) + " m", fc_settings::Number,
                "Set how far the beam carries.");
            add(RowId::LightColor, "Light color", lightColourName(val.light), fc_settings::Number,
                "Choose warm white, white, green or amber.");
            if (!val.light.headMount)
            add(RowId::LightForward, "Lamp forward", fmtFixed(val.light.forward / .6999125f, 1) + " cm", fc_settings::Number,
                "Slide the lamp toward your knuckles or back toward your wrist.");
            if (!val.light.headMount)
            add(RowId::LightAbove, "Lamp upward", fmtFixed(val.light.above / .6999125f, 1) + " cm", fc_settings::Number,
                "Move the lamp closer to your hand or raise it above your glove.");
        }
        if (cap.hasRtHead)
            add(RowId::RtHeadShadow, "Head shadow", onOff(val.rtHeadShadow), fc_settings::Toggle,
                "Show your head shadow in ray-traced light.");
        break;

    case fc_settings::TabComfort:
        strcpy_s(v.title, "FILTHY / COMFORT");
        if (cap.vehicle[0])
            add(RowId::VehicleSeat, "Adjust seat", cap.vehicle, fc_settings::Action,
                "Close Pip-Boy. Left stick moves the seat. Right sets height. A saves, B cancels.");
        if (cap.comfort.hasHeight) {
            add(RowId::HeightEnabled, "Seated height", onOff(cap.comfort.heightEnabled != 0), fc_settings::Toggle,
                "Switch off when standing. Switch on to recall your seated height.");
            add(RowId::HeightOffset, "Height offset",
                (cap.comfort.heightCm >= 0.f ? "+" : "") + fmtFixed(cap.comfort.heightCm, 0) + " cm",
                fc_settings::Number, "Left or right moves your view 1 cm. Saves as you go.");
            add(RowId::HeightReset, "Reset height", "0 cm", fc_settings::Action,
                "Return to the default seated height.");
        }
        if (cap.comfort.hasGrip) {
            add(RowId::GripEnabled, "Grip pressure", onOff(cap.comfort.gripEnabled != 0), fc_settings::Toggle,
                "Turn on to use your grip and release thresholds.");
            add(RowId::GripPress, "Grip engages at", fmtFixed(cap.comfort.gripPress * 100.f, 0) + "%",
                fc_settings::Number, "Lower this if you have to squeeze too hard to grab something.");
            add(RowId::GripRelease, "Grip releases at", fmtFixed(cap.comfort.gripRelease * 100.f, 0) + "%",
                fc_settings::Number, "Lower this if your grip releases too soon.");
        }
        if (cap.comfort.hasWalking) {
            add(RowId::WalkEnabled, "Walking response", onOff(cap.comfort.walkingEnabled != 0), fc_settings::Toggle,
                "Set how the left stick takes you from a standstill to a run.");
            add(RowId::WalkDeadzone, "Stick deadzone", fmtFixed(cap.comfort.walkDeadzone * 100.f, 0) + "%",
                fc_settings::Number, "Drifting while standing still? Raise this a little.");
            add(RowId::WalkRunStart, "Run starts at", fmtFixed(cap.comfort.walkRunStart * 100.f, 0) + "%",
                fc_settings::Number, "Set how far to push the stick before you break into a run.");
            add(RowId::WalkSpeed, "Walking pace", fmtFixed(cap.comfort.walkSpeed * 100.f, 0) + "%",
                fc_settings::Number, "Set your walking speed before the run starts.");
        }
        if (cap.hasFingers)
            add(RowId::FingersEnabled, "Articulated fingers", onOff(val.fingersEnabled), fc_settings::Toggle,
                "Empty your hands. Touch the buttons and squeeze to curl your fingers.");
        break;

    case fc_settings::TabGear:
        strcpy_s(v.title, "FILTHY / GEAR");
        if (cap.hasWeapons || cap.hasConsumables)
            add(RowId::OpenEquipment,"Edit wheel slots","OPEN",fc_settings::Action,
                "Pick a wheel, fill its slots, then save and select Use profile.");
        if (cap.hasHolsters) {
            add(RowId::HolsterLayout, "Holster layout", val.holsterLayoutName, fc_settings::Number,
                "A cycles slots. Choose Load layout to apply the selected slot.");
            add(RowId::HolsterLoad, "Load layout", val.holsterProfileSaved ? "SAVED" : "PRESET", fc_settings::Action,
                "Empty both hands first. Your favorites stay assigned.");
            add(RowId::HolsterSave, "Save current", "SAVE", fc_settings::Action,
                val.holsterProfileSaved ? "Replace this layout with your current positions and preview setting." :
                "Save all eight holster positions and the preview setting in this slot.");
            add(RowId::HolsterPreviews, "Hover previews", onOff(val.holsterPreviews), fc_settings::Toggle,
                "Reach for a holster to see what's in it.");
            add(RowId::HolsterMarkers, "Edit markers", onOff(val.holsterMarkers), fc_settings::Toggle,
                "Show the numbers while you move your holsters.");
        }
        if (cap.hasMouth)
            add(RowId::MouthUse, "Auto mouth use", onOff(val.mouthEnabled), fc_settings::Toggle,
                "Bring food or a drink to your mouth to use it.");
        if (cap.hasWeapons)
            add(RowId::WeaponWheel, "Weapon wheel", onOff(val.weaponsEnabled), fc_settings::Toggle,
                "Hold the left thumbrest. Tap the right thumbrest twice.");
        if (cap.hasConsumables)
            add(RowId::AidWheel, "Aid wheel", onOff(val.consumablesEnabled), fc_settings::Toggle,
                "Hold the right thumbrest. Tap the left thumbrest twice.");
        if (cap.hasArchery)
            add(RowId::ArcheryAimArc, "Archery aim arc", onOff(val.archeryAimArc), fc_settings::Toggle,
                "Show the flight arc while aiming bows and crossbows. Press Y in hand to toggle too.");
        if (cap.hasPlayableRaces) {
            if (val.playerRace==2)
                add(RowId::MutantKit, "Mutant kit", val.mutantKitClaimed ? "CLAIMED" : "TAKE", fc_settings::Action,
                    val.mutantKitClaimed ? "Equip in Items > Apparel. Loot mutants for more armor." :
                    "Once per save. Take a scout harness, arm wrap and boots. Equip in Apparel.");
            if (val.playerRace==3) {
                std::string detail=val.chargeCount>0?
                    "Repair up to "+std::to_string(val.chargeHP)+" HP with one "+val.chargeCode+
                    ". Count includes all usable cells and batteries." :
                    "No power. Find Energy Cells, Microfusion Cells, Electron Charge Packs or a Fission Battery.";
                add(RowId::RobotRepair, "Robot repair", val.chargeCount>0 ?
                    std::to_string(val.chargeCount)+" READY" : "0 EMPTY", fc_settings::Action,detail.c_str());
            }
        }
        if (cap.hasBook && v.count<fc_settings::MaxRows)
            add(RowId::ControlsBook, "Controls book", onOff(val.bookEnabled), fc_settings::Toggle,
                "Equip Kupo's Controls. Turn pages with triggers. B puts it away.");
        break;

    case fc_settings::TabControls:
        strcpy_s(v.title, "FILTHY / CONTROLS");
        if (cap.hasRemapping)
            add(RowId::OpenControls, "Controller bindings", "OPEN", fc_settings::Action,
                "Remap buttons or switch controller profiles.");
        // Archery, aid and a race can fill the Gear page.
        // Keep the book reachable, including on a profile without remapping.
        if (cap.hasBook && cap.hasPlayableRaces)
            add(RowId::ControlsBook, "Controls book", onOff(val.bookEnabled), fc_settings::Toggle,
                "Equip Kupo's Controls. Turn pages with triggers. B puts it away.");
        break;

    case fc_settings::TabWorld:
        strcpy_s(v.title, "FILTHY / WORLD");
        if (cap.hasPool)
            add(RowId::OpenPool,"Pool match","OPEN",fc_settings::Action,
                "Start at the saloon table. Choose rules and opponent here.");
        if (cap.hasEyebot)
            add(RowId::OpenEyebot, "Eyebot recorder", "OPEN", fc_settings::Action,
                "Fly and park to record. Open Clips to play a saved take.");
        if (cap.hasSettlements)
            add(RowId::OpenSettlements, "Settlement builder", "OPEN", fc_settings::Action,
                "Browse pieces, place buildings or assign jobs.");
        if (cap.hasTroops)
            add(RowId::OpenTroops, "Troop command", "OPEN", fc_settings::Action,
                "Open the command radio or move a marker.");
        if (cap.hasSettlements || cap.hasTroops)
            add(RowId::NpcAllegiance, "NPC allegiance",
                val.baseOverrideAllegiance ? "BASE OVERRIDE" : "NATIVE",
                fc_settings::Toggle,
                "Native keeps old loyalties. Base Override puts your guards on the same side.");
        if (cap.hasHeavyThrows) {
            static constexpr const char* modes[] = {"OFF", "STOCK", "PRIME"};
            add(RowId::HeavyThrows, "Heavy throws", modes[std::clamp(val.throwMode, 0, 2)],
                fc_settings::Number, "Grab one loose heavy round. Prime changes the mini nuke blast.");
            if (val.throwMode)
                add(RowId::ThrowImpact, "Impact required", val.hardImpact ? "HARD" : "FIRM",
                    fc_settings::Toggle, "Hard needs a stronger hit. Gentle drops stay inert on either setting.");
        }
        if (cap.hasButtercup) {
            const auto mode=cap.buttercupMode;
            add(RowId::CallButtercup, "Giddyup Buttercup",
                mode==1?"COLLAPSE":mode==2?"GROWING":mode==3?"FOLDING":"CALL", fc_settings::Action,
                mode==1?"Fold Buttercup into your pocket. Calling her again costs no parts.":
                mode?"Close the Pip-Boy to let Buttercup finish.":
                "Call outdoors on clear ground. First assembly needs four parts or Sandbox override.");
        }
        if (cap.hasPassengerSeats && (cap.hasDriving || cap.hasFlight))
            add(RowId::BringCompanions, "Bring companions", val.bringCompanions ? "ON" : "OFF",
                fc_settings::Toggle, "Nearby teammates and dogs board where seats fit. Changes apply next ride.");
        if (cap.hasDriving) {
            static constexpr const char* levels[] = {"NORMAL", "HEAVY", "INSANE"};
            add(RowId::CrashStrength, "Crash strength", levels[std::clamp(val.crashStrength, 0, 2)],
                fc_settings::Number, "Set how far cars slide when hit.");
        }
        if (cap.hasSettlements || cap.hasButtercup || cap.hasArchery) {
            add(RowId::SandboxOverride, "Sandbox override", onOff(val.sandboxOverride), fc_settings::Toggle,
                "Allow test supplies and free building where installed. Use a test save.");
            add(RowId::SandboxSupply, "Sandbox supply", val.sandboxOverride?"GRANT":"LOCKED",
                val.sandboxOverride?fc_settings::Action:fc_settings::Unavailable,
                val.sandboxOverride?"Add 100 scrap metal and supplies for installed modules.":
                    "Turn on Sandbox override first. Grants change your inventory.");
        }
        break;
    }
    return out;
}

} // namespace fc_field_menu
