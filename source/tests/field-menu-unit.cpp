#include "../field_menu_model.hpp"
#include "../json_string.hpp"
#include "../eyebot/wrist_frame.hpp"
#include "../eyebot/camera_menu.hpp"
#include "../eyebot/command_text.hpp"
#include <cassert>
#include <cstdio>
#include <cstring>

int main() {
    assert(eyebot::commandNote("Alpha Squad\r\nActive Units: ")=="Alpha Squad");
    assert(eyebot::commandNote("  Alpha Squad\r\nActive Units: 4 ")=="Alpha Squad  Active Units: 4");
    assert(eyebot::commandNote("Active Units: %d")=="Choose a radio command.");
    assert(eyebot::commandNote("")=="Choose a radio command.");
    assert(fc_json::jsonString("Squad\r\n\"A\"\\B\t")=="\"Squad\\u000d\\u000a\\\"A\\\"\\\\B\\u0009\"");
    assert(fc_json::jsonString(std::string_view("\0\x1f",2))=="\"\\u0000\\u001f\"");
    using namespace fc_field_menu;
    using namespace eyebot::wrist_frame;

    // 1. Empty install shows only QUICK with Installed modules = NONE.
    {
        Capabilities cap{};
        LiveValues val{};
        auto page = build(cap, val, fc_settings::TabQuick);
        assert(page.view.tabCount == 1);
        assert(strcmp(page.view.tabs[0].label, "QUICK") == 0);
        assert(page.view.count == 1);
        assert(page.rowIds[0] == RowId::None);
    }

    // 2. Flashlight-only shows QUICK + LIGHT, no COMFORT/GEAR/CONTROLS.
    {
        Capabilities cap{};
        cap.hasLight = true;
        LiveValues val{};
        val.light.enabled = true;
        val.light.brightness = 1.8f;
        auto q = build(cap, val, fc_settings::TabQuick);
        for(auto id:{fc_settings::TabQuick,fc_settings::TabLight,fc_settings::TabComfort,
                     fc_settings::TabGear,fc_settings::TabControls,fc_settings::TabWorld}){
            auto screen=build(cap,val,id);
            for(unsigned i=0;i<screen.view.count;++i){
                assert(std::strlen(screen.view.rows[i].label)<=22);
                assert(std::strlen(screen.view.rows[i].value)<=18);
            }
        }
        assert(q.view.tabCount == 2);
        assert(strcmp(q.view.tabs[0].label, "QUICK") == 0);
        assert(strcmp(q.view.tabs[1].label, "LIGHT") == 0);
        assert(q.view.count == 1 && q.rowIds[0] == RowId::LightEnabled);

        auto l = build(cap, val, fc_settings::TabLight);
        assert(l.view.activeTab == 1);
        assert(l.view.count == 7); // Enabled, Brightness, Width, Reach, Colour, Forward, Upward (all flat!)
        assert(l.rowIds[5] == RowId::LightForward);
        assert(l.rowIds[6] == RowId::LightAbove);
    }

    // 3. Full Wave 1 install shows all 5 flat tabs (QUICK, LIGHT, COMFORT, GEAR, CONTROLS) with zero overflow.
    {
        Capabilities cap{};
        cap.hasReload = cap.hasLight = cap.hasRtHead = cap.hasHolsters = true;
        cap.hasTutorial = cap.hasPresentation = cap.hasRemapping = true;
        cap.hasWeapons = cap.hasConsumables = cap.hasMouth = cap.hasFingers = cap.hasBook = true;
        cap.hasDriving = cap.hasSettlements = cap.hasTroops = cap.hasEyebot = true;
        cap.comfort.hasHeight = cap.comfort.hasGrip = cap.comfort.hasWalking = 1;
        cap.comfort.heightEnabled = cap.comfort.gripEnabled = cap.comfort.walkingEnabled = 1;
        cap.comfort.heightCm = 20.f;

        LiveValues val{};
        auto q = build(cap, val, fc_settings::TabQuick);
        assert(q.view.tabCount == 6);
        assert(strcmp(q.view.tabs[0].label, "QUICK") == 0);
        assert(strcmp(q.view.tabs[1].label, "LIGHT") == 0);
        assert(strcmp(q.view.tabs[2].label, "COMFORT") == 0);
        assert(strcmp(q.view.tabs[3].label, "GEAR") == 0);
        assert(strcmp(q.view.tabs[4].label, "CONTROLS") == 0);
        assert(strcmp(q.view.tabs[5].label, "WORLD") == 0);
        assert(q.view.count == 9);
        assert(q.rowIds[0] == RowId::ReloadMode);
        assert(q.rowIds[1] == RowId::HeightOffset);
        assert(q.rowIds[7] == RowId::OpenEyebot);

        auto w = build(cap, val, fc_settings::TabWorld);
        assert(w.view.activeTab == 5);
        assert(w.view.count == 6);
        assert(w.rowIds[0] == RowId::OpenEyebot);
        assert(w.rowIds[1] == RowId::OpenSettlements);
        assert(w.rowIds[2] == RowId::OpenTroops);
        assert(w.rowIds[3] == RowId::NpcAllegiance);
        assert(w.rowIds[4] == RowId::CrashStrength);
        assert(w.rowIds[5] == RowId::DrivingStatus);

        auto c = build(cap, val, fc_settings::TabComfort);
        assert(c.view.activeTab == 2);
        assert(c.view.count == 11);
        assert(c.rowIds[0] == RowId::HeightEnabled);
        assert(c.rowIds[1] == RowId::HeightOffset);
        assert(c.rowIds[3] == RowId::GripEnabled);
        assert(c.rowIds[6] == RowId::WalkEnabled);
        assert(c.rowIds[10] == RowId::FingersEnabled);

        auto g = build(cap, val, fc_settings::TabGear);
        assert(g.view.activeTab == 3);
        assert(g.view.count == 10);
        assert(g.rowIds[0] == RowId::OpenEquipment);
        assert(g.rowIds[1] == RowId::HolsterLayout);
        assert(g.rowIds[6] == RowId::MouthUse);
        assert(g.rowIds[9] == RowId::ControlsBook);
    }

    {
        Capabilities cap{};
        cap.hasPool=true;
        auto w=build(cap, LiveValues{}, fc_settings::TabWorld);
        assert(w.view.count==1&&w.rowIds[0]==RowId::OpenPool);
    }
    {
        Capabilities cap{};
        cap.hasHeavyThrows=true;
        LiveValues live{};
        auto world=build(cap,live,fc_settings::TabWorld);
        assert(world.view.count==1&&world.rowIds[0]==RowId::HeavyThrows);
        assert(strcmp(world.view.rows[0].value,"OFF")==0);
        live.throwMode=1;
        world=build(cap,live,fc_settings::TabWorld);
        assert(world.view.count==2&&world.rowIds[1]==RowId::ThrowImpact);
        assert(!strcmp(world.view.rows[0].value,"STOCK")&&!strcmp(world.view.rows[1].value,"FIRM"));
        live.throwMode=2;
        live.hardImpact=true;
        cap.hasPool=cap.hasEyebot=cap.hasSettlements=cap.hasTroops=cap.hasFlight=cap.hasDriving=true;
        world=build(cap,live,fc_settings::TabWorld);
        assert(world.view.count==10&&world.rowIds[9]==RowId::FlightStatus);
        cap.hasPassengerSeats=true;
        world=build(cap,live,fc_settings::TabWorld);
        assert(world.view.count==11&&world.rowIds[7]==RowId::BringCompanions);
        assert(!strcmp(world.view.rows[7].value,"OFF"));
        cap.hasButtercup=true;
        world=build(cap,live,fc_settings::TabWorld);
        assert(world.view.count==12&&world.rowIds[7]==RowId::CallButtercup);
        assert(!strcmp(world.view.rows[7].value,"CALL"));
        cap.hasButtercup=false;
        live.bringCompanions=true;
        world=build(cap,live,fc_settings::TabWorld);
        assert(!strcmp(world.view.rows[7].value,"ON"));
        assert(!strcmp(world.view.rows[5].value,"PRIME")&&!strcmp(world.view.rows[6].value,"HARD"));
    }
    // 4. Pointer hit-testing for flat Pip-Boy dashboard: SubTabs, 7 Rows, inline Dec/Inc, no legacy Back/Less/More.
    {
        // Top sub-tabs (5 tabs evenly across x=60..900, y=82..130)
        assert(fullMenuPointer(140.f / 960.f, 104.f / 768.f, 0, false, false, 5) == SubTab0);
        assert(fullMenuPointer(480.f / 960.f, 104.f / 768.f, 0, false, false, 5) == SubTab2);
        assert(fullMenuPointer(820.f / 960.f, 104.f / 768.f, 0, false, false, 5) == SubTab4);

        // Row 0 body, inline Dec (<), inline Inc (>)
        assert(fullMenuPointer(200.f / 960.f, 174.f / 768.f, 0, false, false, 5) == Row0);
        assert(fullMenuPointer(550.f / 960.f, 174.f / 768.f, 0, false, false, 5) == Row0Dec);
        assert(fullMenuPointer(850.f / 960.f, 174.f / 768.f, 0, false, false, 5) == Row0Inc);

        // Row 6 (7th row)
        assert(fullMenuPointer(200.f / 960.f, 488.f / 768.f, 0, false, false, 5) == Row6);

        // The footer exposes paging when the page contains more than seven rows.
        assert(fullMenuPointer(155.f / 960.f, 608.f / 768.f, 0, false, false, 5) == PointerMiss);
        assert(fullMenuPointer(375.f / 960.f, 608.f / 768.f, 0, false, false, 5) == LessButton);
        // And still work when subTabCount == 0 (controller binding editor / legacy)
        assert(fullMenuPointer(155.f / 960.f, 608.f / 768.f, 0, false, false, 0) == BackButton);
    }

    for(unsigned count=1;count<=fc_settings::MaxRows;++count){
        fc_settings::View v{};v.tabCount=6;v.count=count;
        for(v.selected=0;v.selected<count;++v.selected){
            const int first=fc_settings::firstVisible(v);
              assert(fc_settings::canFocus(v,first));
              assert(!fc_settings::canFocus(v,-1));
              assert(!fc_settings::canFocus(v,int(count)));
            assert(first==int(v.selected/7*7));
            if(first)assert(fc_settings::pageStep(v,-1)==0);
            else if(count>7)assert(fc_settings::pageStep(v,1)==7);
        }
    }
    {
        using namespace eyebot::camera_menu;
        assert(choices(standby,false,false,0).index(7107)==1);
        assert(choices(parked,false,false,0).index(7107)==3);
        assert(choices(captured,false,false,0).index(7105)<0);
        assert(choices(saved,false,false,0).index(7106)<0);
        assert(choices(exporting,false,false,0).count==1);
        assert(choices(standby,true,false,0).rows[0].id==7110);
        assert(choices(standby,true,true,2).rows[0].id==7110);
        for(auto status:{standby,launch,flight,parked,recording,captured,saved,exporting})
            for(int clips:{0,1,2})for(bool library:{true,false})for(bool confirm:{true,false}){
                auto list=choices(status,library,confirm,clips);
                assert(list.count>=1&&list.count<=5);
                for(int i=0;i<list.count;++i){
                    assert(list.index(list.rows[i].id)==i);
                    assert(*list.rows[i].label);
                }
            }
        // Every installed combination must leave a reachable tab and usable rows.
        for(unsigned bits=0;bits<512;++bits){
            Capabilities cap{};
            cap.hasLight=bits&1;cap.hasFingers=bits&2;cap.hasHolsters=bits&4;
            cap.hasRemapping=bits&8;cap.hasDriving=bits&16;cap.hasPool=bits&32;
            cap.hasEyebot=bits&64;cap.hasSettlements=bits&128;cap.hasHeavyThrows=bits&256;
            for(unsigned tab=fc_settings::TabQuick;tab<=fc_settings::TabWorld;++tab){
                auto page=build(cap,LiveValues{},tab);
                auto& v=page.view;
                assert(v.tabCount&&v.activeTab<v.tabCount&&v.tabs[v.activeTab].page==v.page);
                assert(v.count>0&&v.count<=fc_settings::MaxRows);
                for(unsigned r=0;r<v.count;++r)assert(*v.rows[r].label&&*v.rows[r].detail);
            }
        }
    }
    puts("PASS field-menu-unit: dynamic flat tabs, 1-level depth, 11-row comfort, pointer SubTabs & inline steppers");
    return 0;
}
