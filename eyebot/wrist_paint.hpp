#pragma once

#include <windows.h>
#include <algorithm>
#include <cstring>
#include <iterator>
#include "wrist_frame.hpp"
#include "camera_menu.hpp"
#include "native_wrist_theme.hpp"
#include "device_art.hpp"
#include "classic_paint.hpp"

namespace eyebot::wrist_paint {
using wrist_frame::View;
constexpr int Width = 512, Height = 394;
inline void screenText(HDC dc, const char* value, int x, int y, int size, COLORREF tint) {
    if(native_theme::installed().text(dc,value,{x,y,Width,y+size},size,tint))return;
    const auto font = CreateFontA(-size, 0, 0, 0, FW_BOLD, FALSE, FALSE, FALSE,
        DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY,
        FIXED_PITCH | FF_MODERN, "Consolas");
    const auto previous = SelectObject(dc, font);
    SetTextColor(dc, tint);
    SetBkMode(dc, TRANSPARENT);
    TextOutA(dc, x, y, value, int(std::strlen(value)));
    SelectObject(dc, previous);
    DeleteObject(font);
}

inline void fitText(HDC dc,const char* value,int x,int y,int right,int bottom,int size,COLORREF tint) {
    if(native_theme::installed().text(dc,value,{x,y,right,bottom},size,tint))return;
    const auto font=CreateFontA(-size,0,0,0,FW_BOLD,FALSE,FALSE,FALSE,DEFAULT_CHARSET,
        OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,ANTIALIASED_QUALITY,FIXED_PITCH|FF_MODERN,"Consolas");
    const auto previous=SelectObject(dc,font);
    SetTextColor(dc,tint);SetBkMode(dc,TRANSPARENT);
    RECT area{x,y,right,bottom};
    DrawTextA(dc,value,-1,&area,DT_SINGLELINE|DT_END_ELLIPSIS|DT_NOPREFIX);
    SelectObject(dc,previous);DeleteObject(font);
}

// Fit the live value without losing its suffix or changing a row's hit area.
// Keep the same baseline centre when a long label needs a smaller type size.
inline void settingLine(HDC dc,const char* value,int left,int right,int y,int preferred,COLORREF tint,bool center=false) {
    if (!*value) return;
    auto& theme = native_theme::installed();
    if (theme.available()) {
        const int size = theme.fitSize(value, right-left, preferred);
        const int top = y + (40-size)/2;
        const int x=center?left+std::max(0,(right-left-theme.textWidth(value,size))/2):left;
        if (theme.text(dc,value,{x,top,right,top+size},size,tint)) return;
    }
    const int count = int(std::strlen(value));
    const auto makeFont = [](int size) {
        return CreateFontA(-size,0,0,0,FW_BOLD,FALSE,FALSE,FALSE,DEFAULT_CHARSET,
            OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,ANTIALIASED_QUALITY,FIXED_PITCH|FF_MODERN,"Consolas");
    };
    auto font=makeFont(preferred);
    const auto previous=SelectObject(dc,font);
    SIZE extent{};
    if(GetTextExtentPoint32A(dc,value,count,&extent) && extent.cx>right-left-2){
        const int size=std::max(12,int((right-left-3)*preferred/extent.cx)-1);
        SelectObject(dc,previous);
        DeleteObject(font);
        font=makeFont(size);
        SelectObject(dc,font);
    }
    SetTextColor(dc,tint);
    SetBkMode(dc,TRANSPARENT);
    RECT rect{left,y,right,y+40};
    DrawTextA(dc,value,count,&rect,DT_SINGLELINE|DT_VCENTER|DT_END_ELLIPSIS|DT_NOPREFIX|(center?DT_CENTER:0));
    SelectObject(dc,previous);
    DeleteObject(font);
}

inline void detailText(HDC dc,const char* text,RECT box,int size,COLORREF tint){
    if(!text||!*text||native_theme::installed().text(dc,text,box,size,tint,true))return;
    // Mod-only installs may have no native font atlas. Use the available
    // vertical space instead of clipping the second line of controls.
    for(int px=size;px>=14;--px){
        const auto font=CreateFontA(-px,0,0,0,FW_BOLD,FALSE,FALSE,FALSE,DEFAULT_CHARSET,
            OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,ANTIALIASED_QUALITY,FF_SWISS,"Segoe UI");
        const auto old=SelectObject(dc,font);
        RECT need=box;
        constexpr UINT flags=DT_WORDBREAK|DT_NOPREFIX;
        DrawTextA(dc,text,-1,&need,flags|DT_CALCRECT);
        bool draw=need.bottom<=box.bottom||px==14;
        if(draw){
            SetTextColor(dc,tint);SetBkMode(dc,TRANSPARENT);
            DrawTextA(dc,text,-1,&box,flags|DT_END_ELLIPSIS);
        }
        SelectObject(dc,old);DeleteObject(font);
        if(draw)break;
    }
}

inline void prompt(HDC dc,unsigned button,const char* label,int x,int y,COLORREF tint) {
    if(!native_theme::installed().icon(dc,button,x,y+1,19,tint)){
        constexpr const char* fallback[]{"A","B","X","R3"};
        screenText(dc,fallback[button],x,y,21,tint);
    }
    screenText(dc,label,x+25,y,21,tint);
}

inline void pageGrip(HDC dc,wrist_frame::FilthyPage next,int y,COLORREF tint){
    if(next==wrist_frame::NoPage)return;
    const char* label=next==wrist_frame::General?"R GRIP GENERAL":next==wrist_frame::Eyebot?"R GRIP EYEBOT":next==wrist_frame::Pool?"R GRIP POOL":next==wrist_frame::Workshop?"R GRIP BUILD":next==wrist_frame::Equipment?"R GRIP EQUIPMENT":"R GRIP VOICE";
    fitText(dc,label,294,y,477,y+29,21,tint);
}

inline void filthyTabs(HDC dc,const View& view,COLORREF text,COLORREF quiet){
    using namespace wrist_frame;
    constexpr FilthyPage pages[]{General,Eyebot,Voice,Pool,Workshop,Equipment};
    constexpr const char* labels[]{"GENERAL","EYEBOT","VOICE","POOL","BUILD","EQUIP"};
    if(!(view.availableFilthyPages&~(bit(General)|bit(Classic))))return;
    unsigned count=0,slot=0;
    for(auto page:pages)if(view.availableFilthyPages&bit(page))++count;
    const int width=440/int(count);
    for(unsigned i=0;i<std::size(pages);++i){
        if(!(view.availableFilthyPages&bit(pages[i])))continue;
        const int left=35+int(slot++) * width;
        const bool selected=view.activeFilthyPage==pages[i];
        if(selected){
            const RECT line{left,363,left+width-8,365};
            const auto brush=CreateSolidBrush(text);
            FillRect(dc,&line,brush);
            DeleteObject(brush);
        }
        fitText(dc,labels[i],left+4,370,left+width-8,393,19,selected?text:quiet);
    }
}

inline void settingsPage(HDC dc,const fc_settings::View& settings,COLORREF text,COLORREF quiet,[[maybe_unused]] wrist_frame::FilthyPage nextPage,const unsigned char* picture=nullptr) {
    const auto dim=RGB(GetRValue(text)*2/5,GetGValue(text)*2/5,GetBValue(text)*2/5);
    const auto rule=[&](int x,int y,int right,COLORREF colour){
        const RECT line{x,y,right,y+1};
        const auto brush=CreateSolidBrush(colour);
        FillRect(dc,&line,brush);
        DeleteObject(brush);
    };

    // Native wrist screen. Keep the tab and row locations fixed as focus moves.
    if (settings.tabCount > 0 && !picture) {
        constexpr int left=28, right=484;
        const unsigned tc = std::min<unsigned>(settings.tabCount, fc_settings::MaxTabs);
        if (tc > 1) {
            const int tabW = (right - left) / int(tc);
            const int tabFont = tc >= 5 ? 16 : 20;
            for (unsigned i = 0; i < tc; ++i) {
                const int tx = left + int(i) * tabW;
                const bool active = i == settings.activeTab;
                if (active) {
                    const RECT bar{tx + 2, 48, tx + tabW - 4, 51};
                    const auto brush = CreateSolidBrush(text);
                    FillRect(dc, &bar, brush);
                    DeleteObject(brush);
                }
                settingLine(dc,settings.tabs[i].label,tx+1,tx+tabW-1,13,tabFont,active ? text : quiet,true);
            }
        } else {
            fitText(dc, settings.title, left + 34, 18, 400, 48, 26, text);
        }
        rule(left, 53, right, quiet);

        const int count = std::min<int>(settings.count, int(fc_settings::MaxRows));
        if (!count) return;
        const int selected = std::clamp(int(settings.selected), 0, count - 1);
        const auto& focused = settings.rows[selected];
        constexpr int visibleRows = 5;
        const int first = std::clamp(selected - 2, 0, std::max(0, count - visibleRows));

        for (int i = first; i < std::min(first + visibleRows, count); ++i) {
            const auto& row = settings.rows[i];
            const int y = 60 + (i - first) * 44;
            const bool active = i == selected;
            const bool canOpen = row.kind != fc_settings::Unavailable;
            const COLORREF ink = active ? RGB(0,0,0) : canOpen ? quiet : dim;
            if (active) {
                const RECT area{left, y, right, y + 40};
                const auto brush = CreateSolidBrush(text);
                FillRect(dc, &area, brush);
                DeleteObject(brush);
                screenText(dc, ">", left + 4, y + 8, 23, ink);
            }
            settingLine(dc,row.label,left+22,*row.value ? 300 : right-6,y,active ? 30 : 24,ink);

            char valBuf[sizeof(row.value)+5]{};
            if (*row.value) {
                if (active && row.kind == fc_settings::Number) sprintf_s(valBuf, "< %s >", row.value);
                else if (row.kind == fc_settings::Toggle || row.kind == fc_settings::Action) sprintf_s(valBuf, "[%s]", row.value);
                else strcpy_s(valBuf, row.value);
            }
            settingLine(dc,valBuf,304,right-6,y,active ? 28 : 23,ink);
            if (i < std::min(first + visibleRows, count) - 1) rule(left, y + 41, right - 4, dim);
        }
        if (count > visibleRows) {
            const int trackTop = 62, trackH = 214;
            const int thumbH = std::max(26, trackH * visibleRows / count);
            const int thumbY = trackTop + (trackH - thumbH) * first / std::max(1, count - visibleRows);
            const RECT track{right + 2, trackTop, right + 5, trackTop + trackH};
            const RECT thumb{right + 2, thumbY, right + 5, thumbY + thumbH};
            auto tb = CreateSolidBrush(dim); FillRect(dc, &track, tb); DeleteObject(tb);
            auto sb = CreateSolidBrush(text); FillRect(dc, &thumb, sb); DeleteObject(sb);
        }

        const char* detail = *settings.note ? settings.note : focused.detail;
        detailText(dc,detail,{left+2,286,right,334},19,quiet);
        rule(left, 338, right, dim);

        if (focused.kind == fc_settings::Number) screenText(dc, "STICK L/R ADJUST", left, 348, 19, text);
        else if (focused.kind != fc_settings::Unavailable)
            prompt(dc, 0, focused.kind == fc_settings::Toggle ? "TOGGLE" : "SELECT", left, 346, text);

        char footerRight[32]{};
        if (tc > 1) sprintf_s(footerRight, "X NEXT TAB %u/%u", settings.activeTab + 1, tc);
        else sprintf_s(footerRight, "%d / %d", selected + 1, count);
        fitText(dc, footerRight, 300, 348, right, 374, 19, quiet);
        return;
    }

    constexpr int left=34,right=475;
    fitText(dc,settings.page==fc_settings::WristHome?"FILTHY":settings.title,left+36,21,393,61,30,text);
    rule(left,61,right,quiet);

    const int count=std::min<int>(settings.count,int(fc_settings::MaxRows));
    if(!count)return;
    const int selected=std::clamp(int(settings.selected),0,count-1);
    const auto& focused=settings.rows[selected];
    const int first=std::clamp(selected-1,0,std::max(0,count-3));
    char position[16]{};
    sprintf_s(position,"%d / %d",selected+1,count);
    fitText(dc,position,405,32,right,58,21,quiet);
    const int rowRight=picture?263:right;
    if(picture){
        BITMAPINFO info{};
        info.bmiHeader={sizeof(BITMAPINFOHEADER),256,-256,1,32,BI_RGB};
        SetStretchBltMode(dc,HALFTONE);
        StretchDIBits(dc,268,69,205,205,0,0,256,256,picture,&info,DIB_RGB_COLORS,SRCCOPY);
    }
    for(int i=first;i<std::min(first+3,count);++i){
        const auto& row=settings.rows[i];
        const int y=74+(i-first)*47;
        const bool active=i==selected,canOpen=row.kind!=fc_settings::Unavailable;
        if(active){
            const RECT area{left,y,rowRight,y+41};
            const auto brush=CreateSolidBrush(RGB(GetRValue(text)/10,GetGValue(text)/10,GetBValue(text)/10));
            FillRect(dc,&area,brush);
            DeleteObject(brush);
            screenText(dc,">",left+6,y+9,23,text);
        }
        fitText(dc,row.label,left+23,y+8,rowRight-3,y+41,picture?24:28,active?text:canOpen?quiet:dim);
        if(i<first+2)rule(left,y+43,rowRight,dim);
    }

    const char* detail=*settings.note?settings.note:focused.detail;
    const bool showValue=*focused.value&&std::strcmp(focused.value,"OPEN");
    if(showValue){
        fitText(dc,focused.value,left+3,221,rowRight,260,picture?26:32,text);
    }
    const int detailTop=picture?280:showValue?262:225;
    detailText(dc,detail,{left+3,detailTop,right,327},21,quiet);
    rule(left,332,right,dim);
    if(focused.kind==fc_settings::Number&&settings.page!=fc_settings::WristSettlement)screenText(dc,"STICK L/R",left,343,21,text);
    else if(focused.kind!=fc_settings::Unavailable)
        prompt(dc,0,focused.kind==fc_settings::Toggle?"TOGGLE":"SELECT",left,343,text);
    if(settings.page!=fc_settings::WristHome)prompt(dc,1,"BACK",194,343,quiet);
#if defined(FC_SETTINGS_ONLY)
    if(settings.page==fc_settings::WristControls)prompt(dc,3,"MODE",345,343,quiet);
    else pageGrip(dc,nextPage,343,quiet);
#else
    prompt(dc,settings.page==fc_settings::WristControls?3:2,
           settings.page==fc_settings::WristControls?"MODE":"TABS",345,343,quiet);
#endif
}

inline void page(HDC dc, const View& view, const unsigned char* photograph) {
    if (view.activeFilthyPage == wrist_frame::Classic) { classic::page(dc, view.classicView, Width, Height); return; }
    const auto text = native_theme::installed().colour();
    const auto quiet = RGB(GetRValue(text)*4/5, GetGValue(text)*4/5, GetBValue(text)*4/5);
    const auto ground = RGB(0, 0, 0);
    const auto backingBrush = CreateSolidBrush(ground);
    const RECT backing{0, 0, Width, Height};
    FillRect(dc, &backing, backingBrush);
    DeleteObject(backingBrush);

    if (view.settings) {
        settingsPage(dc,view.settingsView,text,quiet,view.nextFilthyPage,view.hasStill?photograph:nullptr);
        if (view.settingsView.tabCount <= 1)
            device_art::glyph(dc,view.activeFilthyPage,34,23,31,text);
        if (view.settingsView.tabCount == 0)
            filthyTabs(dc,view,text,quiet);
        return;
    }

    if (view.holsters) {
        constexpr const char* profiles[]{"INFINITY", "DIAMOND", "ARC"};
        char profile[48], previews[36], markers[36], movement[40];
        sprintf_s(profile,"LAYOUT  %s%s",profiles[std::min(view.profile,2u)],
                  view.holsterState & (1u << std::min(view.profile,2u)) ? "" : "  NEW");
        sprintf_s(previews,"PREVIEWS  %s",view.holsterState & 0x10 ? "ON" : "OFF");
        sprintf_s(markers,"EDIT MARKERS  %s",view.holsterMarkers ? "ON" : "OFF");
        sprintf_s(movement,"GRIP MOVEMENT  %s",view.holsterState & 0x20 ? "LOCKED" : "ON");
        const char* rows[]{profile,"LOAD LAYOUT","SAVE CURRENT",previews,markers,movement};
        screenText(dc,"FILTHY CASUALS",36,17,33,text);
        screenText(dc,"EYEBOT / [HOLSTERS]",36,55,23,quiet);
        for (unsigned i=0;i<std::size(rows);++i) {
            const int y=91+34*i;
            screenText(dc,i==view.holsterRow?">":" ",34,y,25,text);
            screenText(dc,rows[i],63,y,27,i==view.holsterRow?text:quiet);
        }
        if (*view.status) screenText(dc,view.status,37,304,25,text);
        prompt(dc,0,"SELECT",38,338,quiet);
        prompt(dc,2,"TABS",337,338,quiet);
        return;
    }

    const bool stowed = !view.library && !view.piloting &&
        (!std::strcmp(view.status, "STOWED") || !std::strcmp(view.status, "[ STANDBY ]") || !std::strcmp(view.status, "[ READY TO LAUNCH ]"));
    screenText(dc, stowed ? "EYEBOT CAMERA" : view.piloting ? "EYEBOT LIVE" : "EYEBOT",
               67, 14, 33, text);
    device_art::glyph(dc,wrist_frame::Eyebot,28,16,32,text);
    if (!stowed && !view.piloting) fitText(dc, view.status, 202, 17, 488, 50, 22, text);
    auto rule = CreatePen(PS_SOLID, 2, quiet);
    const auto previous = SelectObject(dc, rule);
    MoveToEx(dc, 24, 56, nullptr); LineTo(dc, 488, 56);
    MoveToEx(dc, 30, 292, nullptr); LineTo(dc, 482, 292);

    if (view.hasStill && !stowed) {
        BITMAPINFO snap{};
        snap.bmiHeader = {sizeof(BITMAPINFOHEADER), 256, -256, 1, 32, BI_RGB};
        if (view.piloting) {
            // Center the crop on the lens axis below the piloting hint line.
            StretchDIBits(dc, 30, 82, 452, 202, 0, 67, 256, 122,
                          photograph, &snap, DIB_RGB_COLORS, SRCCOPY);
        } else {
            StretchDIBits(dc, 326, 83, 154, 154, 0, 0, 256, 256,
                          photograph, &snap, DIB_RGB_COLORS, SRCCOPY);
        }
    } else if (view.piloting) {
        screenText(dc, "LINKING CAMERA...", 95, 164, 31, quiet);
    }

    if (view.piloting) {
        screenText(dc,"TRIGGERS HEIGHT   L MOVE   R AIM",33,61,17,quiet);
        prompt(dc,0,"PARK",38,301,text);
        prompt(dc,2,"SNAP",295,301,quiet);
    } else {
        const auto menu=camera_menu::choices(view.status,view.library,view.confirm,view.count);
        const auto& items=menu.rows;
        const int count=menu.count;
        if(stowed){
            detailText(dc,!std::strcmp(view.status,camera_menu::launch)?
                "Close Pip-Boy to launch.":"Fly, then park to record.",{328,87,482,248},21,quiet);
        }
        int selected = 0;
        for (int i = 0; i < count; ++i) if (items[i].id == view.selection) { selected = i; break; }
        const int visibleRows = std::min(count, 3);
        const int first = std::clamp(selected - 1, 0, std::max(0, count - visibleRows));
        for (int i = first; i < first + visibleRows; ++i) {
            const int y = 80 + (i - first) * 59;
            if (i == selected) {
                const RECT area{25, y - 2, 318, y + 50};
                const auto fill = CreateSolidBrush(RGB(GetRValue(text)/9, GetGValue(text)/9, GetBValue(text)/9));
                FillRect(dc, &area, fill);
                DeleteObject(fill);
                const auto brush = SelectObject(dc, GetStockObject(NULL_BRUSH));
                Rectangle(dc, 25, y - 2, 318, y + 50);
                SelectObject(dc, brush);
            }
            fitText(dc, items[i].label, 36, y + 9, 312, y + 46, 26, i == selected ? text : quiet);
        }
        if(view.library)fitText(dc,view.count?view.clip:"No recordings yet.",33,259,478,287,21,quiet);
        else if(!std::strcmp(view.status,camera_menu::exporting))fitText(dc,"Saving. Close Pip-Boy to finish.",33,259,478,287,20,quiet);
        else if(count>visibleRows){
            char position[32];
            sprintf_s(position,"OPTION %d OF %d",selected+1,count);
            screenText(dc,position,33,259,20,quiet);
        }
        if(view.library){prompt(dc,0,"SELECT",38,304,text);prompt(dc,1,"BACK",292,304,quiet);}
        else {
            prompt(dc,0,"SELECT",38,304,text);
            if(view.nextFilthyPage)pageGrip(dc,view.nextFilthyPage,304,quiet);
            else prompt(dc,2,"FILTHY",272,304,quiet);
        }
    }
    SelectObject(dc, previous);
    DeleteObject(rule);
    filthyTabs(dc,view,text,quiet);
}

}
