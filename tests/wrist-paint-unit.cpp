#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cassert>
#include <cstdio>
#include <fstream>
#include "../eyebot/wrist_paint.hpp"
#include "../field_menu_model.hpp"

#pragma comment(lib,"gdi32.lib")
#pragma comment(lib,"msimg32.lib")

int main(int argc,char** argv) {
    using namespace eyebot::wrist_paint;
    using namespace fc_field_menu;
    auto dc=CreateCompatibleDC(nullptr);
    BITMAPINFO info{};
    info.bmiHeader={sizeof(BITMAPINFOHEADER),Width,-Height,1,32,BI_RGB};
    void* bits=nullptr;
    const auto bitmap=CreateDIBSection(dc,&info,DIB_RGB_COLORS,&bits,nullptr,0);
    assert(dc&&bitmap&&bits);
    const auto old=SelectObject(dc,bitmap);
    const auto pixels=static_cast<uint32_t*>(bits);
    Capabilities cap{};
    cap.hasReload=cap.hasLight=cap.hasRtHead=cap.hasHolsters=true;
    cap.hasTutorial=cap.hasPresentation=cap.hasRemapping=true;
    cap.hasWeapons=cap.hasConsumables=cap.hasMouth=cap.hasFingers=cap.hasBook=true;
    cap.hasDriving=cap.hasSettlements=cap.hasTroops=cap.hasEyebot=true;
    cap.comfort.hasHeight=cap.comfort.hasGrip=cap.comfort.hasWalking=1;
    cap.comfort.heightEnabled=cap.comfort.gripEnabled=cap.comfort.walkingEnabled=1;
    unsigned painted=0;
    for (auto id:{fc_settings::TabQuick,fc_settings::TabLight,fc_settings::TabComfort,
                  fc_settings::TabGear,fc_settings::TabControls,fc_settings::TabWorld}) {
        View screen{};
        screen.settings=true;
        auto& settings=screen.settingsView;
        LiveValues values{};
        values.tutorialEnabled=false;
        settings=build(cap,values,id).view;
        assert(settings.count);
        for(unsigned i=0;i<settings.count;i++){
            settings.selected=i;
            page(dc,screen,nullptr);
            GdiFlush();
            int top=60+(int(i)-std::clamp(int(i)-2,0,std::max(0,int(settings.count)-5)))*44;
            const auto fill=pixels[top*Width+29]&0xffffffu;
            assert(fill);
            int letters=0,value=0;
            for(int y=top;y<top+40;++y){
                assert((pixels[y*Width+29]&0xffffffu)==fill);
                for(int x=50;x<478;++x)if((pixels[y*Width+x]&0xffffffu)!=fill)
                    ++(x<300?letters:value);
            }
            assert(letters>35);
            if(*settings.rows[i].value)assert(value>10);
            if(argc==2 && ((id==fc_settings::TabQuick && i==0) ||
                          (id==fc_settings::TabComfort && i==4) ||
                          (id==fc_settings::TabGear && i==2))){
                // Optional offline UI inspection. No game or headset imagery.
                std::ofstream out(std::string(argv[1])+"/"+std::to_string(id)+".bmp",std::ios::binary);
                constexpr DWORD offset=sizeof(BITMAPFILEHEADER)+sizeof(BITMAPINFOHEADER);
                BITMAPFILEHEADER header{0x4d42,offset+Width*Height*4,0,0,offset};
                out.write(reinterpret_cast<char*>(&header),sizeof(header));
                out.write(reinterpret_cast<char*>(&info.bmiHeader),sizeof(info.bmiHeader));
                out.write(reinterpret_cast<char*>(bits),Width*Height*4);
                assert(out);
            }
            ++painted;
        }
    }
    SelectObject(dc,old);
    DeleteObject(bitmap);
    DeleteDC(dc);
    assert(painted>=40);
    std::printf("PASS %u wrist selections with visible labels and values\n",painted);
}
