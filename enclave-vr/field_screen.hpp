#pragma once
#include <d3d9.h>
#include "field_device_menus.hpp"
#include <vector>
#include <mutex>
#include "../settlement-vr/ui.hpp"
// Original model's unique diffuse texture, rendered by the game's own geometry
// pass. No OpenXR quad, independent pose, desktop UI or screen-space HUD.
// Layouts checked against JIP LN netimmerse.h: NiGeometry shader A8,
// BSShaderPPLightingProperty srcTextures AC, NiTexture data24, DX9 texture64.
namespace field_screen {
constexpr int width=512,height=384;
inline std::mutex mutex;inline std::vector<unsigned char> pixels;
inline ULONGLONG painted=0,uploaded=0;inline bool live=false;inline int reason=0,format=0;
inline int cursorX=-1,cursorY=-1;inline bool pending=false;
inline std::atomic<int> page{0}; // 0 placement/home, 1 original Workshop tools
inline std::atomic<int> menuCount{0},menuOffset{0},hoverChoice{-1};
inline constexpr const char* toolLabels[]={"SNAP", "GROUND", "DISTANCE", "RESET", "MOVE", "HOLD: SCRAP"};
inline void text(HDC dc,const char* value,int x,int y,int w,int h,int size,COLORREF color=RGB(136,238,120)){
 auto font=CreateFontA(-size,0,0,0,FW_MEDIUM,FALSE,FALSE,FALSE,ANSI_CHARSET,OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,ANTIALIASED_QUALITY,FIXED_PITCH,"Consolas");
 auto old=SelectObject(dc,font);SetTextColor(dc,color);RECT rect{x,y,x+w,y+h};DrawTextA(dc,value,-1,&rect,DT_LEFT|DT_WORDBREAK|DT_NOPREFIX);SelectObject(dc,old);DeleteObject(font);
}
inline void paint(int mode,const settlement_ui::State& city,float radius,bool moving,bool ready,bool valid){
 auto now=GetTickCount64();if(now-painted<100)return;
 HDC dc=CreateCompatibleDC(nullptr);BITMAPINFO bi{};bi.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);bi.bmiHeader.biWidth=width;bi.bmiHeader.biHeight=-height;bi.bmiHeader.biPlanes=1;bi.bmiHeader.biBitCount=32;
 void* data=nullptr;auto bitmap=CreateDIBSection(dc,&bi,DIB_RGB_COLORS,&data,nullptr,0);if(!bitmap){DeleteDC(dc);return;}auto old=SelectObject(dc,bitmap);SetBkMode(dc,TRANSPARENT);
 auto bg=CreateSolidBrush(RGB(4,17,9));RECT whole{0,0,width,height};FillRect(dc,&whole,bg);DeleteObject(bg);
 text(dc,mode==1?"FILTHY CASUALS / BUILD":"FILTHY CASUALS / COMMAND",14,12,490,30,25);
 if(field_menus::current.open){
  auto menu=field_menus::current;menuCount=menu.count;int hover=hoverChoice;if(hover>=0&&hover<menu.count)menu.selected=hover;text(dc,menu.title,14,47,480,48,18);
  int offset=(menu.selected/6)*6;menuOffset=offset;for(int i=offset;i<std::min(menu.count,offset+6);i++){int row=i-offset,w=492;RECT cell{10,100+row*35,498,132+row*35};if(i==menu.selected){auto brush=CreateSolidBrush(RGB(30,62,29));FillRect(dc,&cell,brush);DeleteObject(brush);}text(dc,menu.labels[i],cell.left+4,cell.top+3,w-12,29,25);}
  text(dc,"STICK: LIST   A: OK   B: BACK",14,337,480,30,20);
 }else if(mode==1&&page==1){menuCount=0;
 text(dc,"WORKSHOP TOOLS",14,51,480,35,24);
 for(int i=0;i<6;i++){int x=14+(i%2)*250,y=105+(i/2)*65;text(dc,toolLabels[i],x,y,240,48,24);}
 text(dc,"Original Forts tools and safeguards",14,299,480,28,18);
 text(dc,"< PLACEMENT                  BACK",14,337,480,30,21);
 }else{menuCount=0;
 if(mode==1){text(dc,city.category,14,48,480,28,20);text(dc,city.item,14,82,480,56,25);text(dc,city.cost,14,143,480,50,18);}
 else {text(dc,"SQUADS  /  DESTINATIONS",14,52,480,30,22);text(dc,"RADIO       MARKERS",14,93,480,36,24);text(dc,"Orders use Enclave's own AI",14,147,480,28,18);}
 char range[96];sprintf_s(range,"REACH %5.1fm  %s",radius/69.99125f,city.stage==5?"REVIEW":moving?"AIMING":ready?"PARKED":"POINT TO AIM");text(dc,range,14,202,486,32,22);
 text(dc,pending?"CONFIRMING...":city.stage==5?"A: BUILD NOW":valid?"A OR TRIGGER":"FIND LEVEL GROUND",14,237,345,27,19,valid?RGB(136,238,120):RGB(245,152,92));
 if(mode==1)text(dc,"TOOLS >",365,237,140,27,20);
 text(dc,mode==1?"X/Y  ITEM     LT + X/Y  CATEGORY":"RADIO               MARKERS",14,281,480,35,22);
 text(dc,mode==2?"A: CONFIRM   B: CANCEL":city.stage==5?"A: BUILD    B: CANCEL":"STICK: TURN   GRIP: ADJUST   B: BACK",14,335,480,32,22);
 }
 int cx,cy;{std::lock_guard<std::mutex> lock(mutex);cx=cursorX;cy=cursorY;}
 if(cx>=0){auto pen=CreatePen(PS_SOLID,2,RGB(235,255,185));auto op=SelectObject(dc,pen);MoveToEx(dc,cx-7,cy,nullptr);LineTo(dc,cx+8,cy);MoveToEx(dc,cx,cy-7,nullptr);LineTo(dc,cx,cy+8);SelectObject(dc,op);DeleteObject(pen);}
 GdiFlush();{std::lock_guard<std::mutex> lock(mutex);pixels.assign((unsigned char*)data,(unsigned char*)data+width*height*4);for(size_t i=3;i<pixels.size();i+=4)pixels[i]=255;painted=now;}
 SelectObject(dc,old);DeleteObject(bitmap);DeleteDC(dc);
}
inline bool upload(void* root){
 reason=1;if(!root)return false;auto geo=scene::find(root,"FC_LiveScreen");reason=2;if(!geo)return false;
 auto property=scene::field<void*>(geo,0xA8);reason=3;if(!property)return false;
 auto slot=scene::field<void**>(property,0xAC);reason=4;if(!slot||!*slot)return false;
 auto texture=*slot;auto path=scene::field<const char*>(texture,0x30);
 reason=5;if(!path||!strstr(path,"fc_live_screen.dds"))return false;
 auto data=scene::field<void*>(texture,0x24);reason=6;if(!data)return false;
 auto dx=scene::field<IDirect3DTexture9*>(data,0x64);reason=7;if(!dx||dx->GetType()!=D3DRTYPE_TEXTURE)return false;
 std::lock_guard<std::mutex> lock(mutex);reason=8;if(pixels.empty())return false;if(uploaded==painted&&live){reason=0;return true;}
 D3DSURFACE_DESC desc{};reason=9;if(FAILED(dx->GetLevelDesc(0,&desc)))return false;format=int(desc.Format);if(!desc.Width||!desc.Height||desc.Width>2048||desc.Height>2048||desc.Format!=D3DFMT_A8R8G8B8)return false;
 reason=10;D3DLOCKED_RECT locked{};if(FAILED(dx->LockRect(0,&locked,nullptr,0)))return false;
 for(unsigned y=0;y<desc.Height;y++)for(unsigned x=0;x<desc.Width;x++)
  memcpy((char*)locked.pBits+y*locked.Pitch+x*4,pixels.data()+((y*height/desc.Height)*width+x*width/desc.Width)*4,4);
 dx->UnlockRect(0);uploaded=painted;live=true;reason=0;return true;
}
inline void reset(){uploaded=0;live=false;page=0;}
inline int point(float x,float y,int mode){ // Screen centimetres in authored local frame.
 x/=1.3f;int px=int((x+6.25f)/12.5f*width),py=int((8.05f-y)/9.5f*height);
 {std::lock_guard<std::mutex> lock(mutex);cursorX=px;cursorY=py;}
 if(menuCount>0){if(py>=100&&py<310){int i=menuOffset+(py-100)/35;if(i<menuCount){hoverChoice=i;return 200+i;}}if(py>=325)return 5;return 99;}
 if(mode==1&&page==1){if(py>=100&&py<295)return 306+((py-100)/65)*2+(px>=256?1:0);if(py>=325)return px<380?110:5;return 99;}
 if(mode==1&&py>=230&&py<272&&px>=350)return 110;
 if(py>=325)return px<380?3:5;
 if(mode==1&&py>=275&&py<320)return px<112?100:px<245?101:px<380?102:103;
 if(mode==2&&((py>=85&&py<135)||(py>=275&&py<320)))return px<245?4:6;
 return 99; // Still consume a click on inactive screen area.
}
inline void noPointer(){std::lock_guard<std::mutex> lock(mutex);cursorX=cursorY=-1;hoverChoice=-1;}
}
