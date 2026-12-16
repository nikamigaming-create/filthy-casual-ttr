#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <filesystem>
#include <iomanip>
#include <sstream>
#include <tuple>
#include "eyebot/wrist_paint.hpp"
#include "feature_setup.hpp"

namespace {
using Screen = eyebot::wrist_frame::View;
using Row = std::tuple<const char*,const char*,fc_settings::Kind>;

Screen page(fc_settings::Page page,const char* title,std::initializer_list<Row> rows,const char* note = "") {
    Screen screen;
    screen.settings=true;
    auto& view=screen.settingsView;
    view.page=page;
    strcpy_s(view.title,title);
    strcpy_s(view.note,note);
    for(const auto& [label,value,kind]:rows){
        auto& row=view.rows[view.count++];
        strcpy_s(row.label,label);strcpy_s(row.value,value);row.kind=kind;
    }
    return screen;
}

std::vector<std::pair<std::string,Screen>> screens(){
    using namespace fc_settings;
    std::vector<std::pair<std::string,Screen>> items;
    auto add=[&](std::string name,Screen view){items.emplace_back(std::move(name),view);};
    auto general=page(WristHome,"GENERAL SETTINGS",{{"Reload mode","MANUAL",Toggle},{"Seated height","DEFAULT",Action},
        {"Sprint","OPEN",Action},{"Wrist flashlight","OPEN",Action},{"Hands and walking","OPEN",Action},
        {"Features","OPEN",Action},{"Controller mapping","OPEN",Action}},
        "Choose Manual or Automatic Reload.");
    add("general-settings",general);
    general.settingsView.selected=6;
    strcpy_s(general.settingsView.note,"Edit and save your control profiles.");
    add("general-settings-more",general);
    add("seated-height",page(Height,"SEATED HEIGHT / DEFAULT",{{"Height adjustment","0 cm",Number},
        {"Calibrate ground height","CALIBRATE",Action},{"Reset adjustment","RESET",Action},
        {"Selector messages","OFF",Toggle}},"Saved for the current seat."));
    add("sprint",page(Sprint,"SPRINT",{{"Sprint enabled","ON",Toggle},{"Sprint speed","1.50x",Number},
        {"AP drain","8 / second",Number},{"Start at stick position","98%",Number},
        {"Show sprint notification","OFF",Toggle}},"Speed, AP use, stick activation and sprint notifications."));
    add("wrist-flashlight",page(Light,"WRIST FLASHLIGHT",{{"Wrist flashlight","ON",Toggle},
        {"Brightness","1.0",Number},{"Beam width","45 degrees",Number},{"Reach","20 metres",Number},
        {"Light colour","WARM WHITE",Number},{"Lamp position","OPEN",Action}},"Use the wrist-guided light when the native flashlight is switched on."));
    add("lamp-position",page(LampPosition,"WRIST FLASHLIGHT / POSITION",{{"Forward offset","0 cm",Number},
        {"Upward offset","0 cm",Number}},"Move the beam origin toward or away from your knuckles."));
    add("hands-and-walking",page(Comfort,"HANDS AND WALKING",{{"Hands","OPEN",Action},{"Walking","OPEN",Action}},
        "Finger tracking, grip sensitivity and positional smoothing."));
    add("hands",page(Hands,"HANDS",{{"Index finger tracking","AUTO",Toggle},{"Custom grip sensitivity","OFF",Toggle},
        {"Grip engages at","65%",Number},{"Grip releases at","35%",Number},{"Hand smoothing","OFF",Toggle},
        {"Smoothing amount","12 ms",Number}},"Uses a live Index skeleton when the runtime provides one."));
    add("walking",page(Walking,"WALKING",{{"Walking controls","OFF",Toggle},{"Walking speed","60%",Number},
        {"Stick deadzone","15%",Number},{"Allow auto-walk","OFF",Toggle}},"Auto-walk needs a binding in Controller Mapping."));

    constexpr int perPage=5;
    constexpr int count=(fc_features::Count+perPage-1)/perPage;
    for(int s=0;s<count;++s){
        Screen screen;
        screen.settings=true;
        auto& view=screen.settingsView;
        view.page=WristFeatures;
        sprintf_s(view.title,"FEATURES %d / %d",s+1,count);
        for(int id=s*perPage;id<std::min((s+1)*perPage,int(fc_features::Count));++id){
            const auto& definition=fc_features::definitions[id];
            auto& row=view.rows[view.count++];
            strcpy_s(row.label,definition.label);
            strcpy_s(row.detail,definition.detail);
            strcpy_s(row.value,definition.locked?"UNAVAILABLE":definition.addon?"OFF":"ON");
            row.kind=definition.locked?Unavailable:Toggle;
        }
        for(const auto* label:{"Previous page","Next page","Apply changes"}){
            auto& row=view.rows[view.count++];strcpy_s(row.label,label);
            strcpy_s(row.value,row.label[0]=='A'?"SAVE":"OPEN");
        }
        add("features-"+std::to_string(s+1),screen);
    }

    auto remap=page(WristControls,"CONTROLS / SLOT 1",{{"Left trigger","Default",Action},
        {"Left grip","Default",Action},{"X / left primary","Default",Action},
        {"Y / left secondary","Default",Action},{"Left stick click","Default",Action}},
        "On foot | Select a control to change its binding.");
    add("controller-mapping",remap);
    strcpy_s(remap.settingsView.note,"Release buttons, then press the new input or two-input combo.");
    add("controller-capture",remap);
    strcpy_s(remap.settingsView.note,"Proposed: Right grip / Hold 600ms. A applies, B cancels.");
    add("controller-confirm",remap);

    Screen holsters;
    holsters.holsters=1;holsters.holsterState=0x31;holsters.holsterRow=5;
    holsters.settingsView=page(WristHome,"HOLSTER PROFILES",{{"Layout","INFINITY",Action},
        {"Load layout","OPEN",Action},{"Save current","SAVE",Action},{"Previews","ON",Toggle},
        {"Edit markers","OFF",Toggle},{"Grip movement","LOCKED",Toggle}}).settingsView;
    holsters.settingsView.selected=5;
    add("holster-profiles",holsters);
    Screen camera;
    strcpy_s(camera.status,"STOWED");
    add("eyebot",camera);
    return items;
}

void large(HDC dc,const Screen& screen){
    using namespace eyebot::native_theme;
    auto& theme=installed();
    const auto ink=theme.colour();
    auto text=[&](const char* value,int x,int y,int right,int bottom,bool wrap=false){
        theme.text(dc,value,{x,y,right,bottom},31,ink,wrap);
    };
    const RECT background{0,0,960,768};
    FillRect(dc, &background, static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH)));
    if(!screen.settings&&!screen.holsters){
        text("ROBCO EYEBOT",72,78,880,120);
        text("STOWED",72,156,880,193);
        text("Deploy to position the recorder.",72,207,880,242);
        text("Settings",690,419,875,459);
        text("Deploy / Recall",72,491,360,532);
        text("Stay",372,491,520,532);
        text("Take a Snap",583,491,900,532);
        text("Record",72,535,360,576);
        text("Save MP4",372,535,520,576);
        text("Clips",583,535,900,576);
        text("Fly / Aim",72,579,360,620);
        text("Stow",372,579,520,620);
        text("Back",583,579,900,620);
        text("FILTHY CASUALS",725,677,955,722);
        return;
    }
    const auto& view=screen.settingsView;
    text(view.title,60,70,890,105);
    const int first=fc_settings::firstVisible(view);
    for(int i=first;i<std::min(first+5,int(view.count));++i){
        const auto& row=view.rows[i];
        const int y=152+(i-first)*63;
        if(unsigned(i)==view.selected)text(">",33,y,60,y+31);
        text(row.label,60,y,595,y+31);
        text(row.value,610,y,900,y+31);
    }
    text(*view.note?view.note:view.rows[view.selected].detail,60,480,880,560,true);
    theme.icon(dc,1,66,583,32,ink);text("Back",113,581,280,620);
    theme.icon(dc,2,623,583,32,ink);text("Other tabs",668,581,905,620);
    text("FILTHY CASUALS",725,677,955,722);
}

bool save(const std::filesystem::path& path,const Screen& page,bool pip){
    const int width=pip?960:eyebot::wrist_paint::Width;
    const int height=pip?768:eyebot::wrist_paint::Height;
    auto dc=CreateCompatibleDC(nullptr);
    BITMAPINFO info{};
    info.bmiHeader={sizeof(BITMAPINFOHEADER),width,-height,1,32,BI_RGB};
    void* bits=nullptr;
    const auto bitmap=CreateDIBSection(dc,&info,DIB_RGB_COLORS,&bits,nullptr,0);
    if(!bitmap){DeleteDC(dc);return false;}
    const auto previous=SelectObject(dc,bitmap);
    if(pip)large(dc,page);else eyebot::wrist_paint::page(dc,page,nullptr);
    GdiFlush();
    auto pixels=static_cast<uint32_t*>(bits);
    size_t lit=0;
    for(int i=0;i<width*height;++i){if(pixels[i]&0xffffff)++lit;pixels[i]|=0xff000000u;}
    BITMAPFILEHEADER header{0x4d42,DWORD(sizeof(BITMAPFILEHEADER)+sizeof(BITMAPINFOHEADER)+width*height*4),
        0,0,sizeof(BITMAPFILEHEADER)+sizeof(BITMAPINFOHEADER)};
    std::ofstream out(path,std::ios::binary);
    out.write(reinterpret_cast<char*>(&header),sizeof(header));
    out.write(reinterpret_cast<char*>(&info.bmiHeader),sizeof(info.bmiHeader));
    out.write(reinterpret_cast<char*>(pixels),width*height*4);
    SelectObject(dc,previous);DeleteObject(bitmap);DeleteDC(dc);
    return bool(out)&&lit>150;
}
}

int main(int argc,char** argv){
    if(argc!=2||!eyebot::native_theme::installed().available())return 1;
    const std::filesystem::path output=argv[1];
    std::filesystem::create_directories(output);
    int index=0;
    for(const auto& [name,view]:screens()){
        std::ostringstream path;
        path<<std::setw(2)<<std::setfill('0')<<++index<<'-'<<name;
        if(!save(output/(path.str()+"-wrist.bmp"),view,false))return 2;
        if(!save(output/(path.str()+"-pip.bmp"),view,true))return 3;
    }
    return 0;
}
