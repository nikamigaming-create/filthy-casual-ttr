#pragma once
#include "../build_adapter.hpp"
// Private diagnostic: reproduce LocalMetaLink's camera branch in the x86 test
// runtime. This does not claim to emulate Meta's compositor or change Link.
inline void probeTtrMetaProjection(){
 char flag[8]{};if(!GetEnvironmentVariableA("SC_TEST_META_PROJECTION",flag,8)||strcmp(flag,"1"))return;
 auto m=GetModuleHandleW(L"TTWVR.dll");if(!m||!build_adapter::verifiedTTWVR(m)){XRSIM_LOG("Meta projection probe REFUSED hash");return;}
 auto b=reinterpret_cast<unsigned char*>(m),site=b+0x462953,target=b+0x4629D1;
 const unsigned char expected[]={0x0F,0x2F,0xD8,0x76,0x45,0x0F,0x28,0xC5};
 const unsigned char prefix[]={0x8B,0x44,0x24,0x30,0x0F,0x5A,0xC6,0x8D,0x34,0x40,0x03,0xF6};
 const unsigned char stores[][4]={{0xF3,0x0F,0x11,0x35},{0xF3,0x0F,0x11,0x15},{0xF3,0x0F,0x11,0x25},{0xF3,0x0F,0x11,0x0D}};
 bool valid=!memcmp(site,expected,8)&&!memcmp(target,prefix,sizeof(prefix));
 for(unsigned i=0;i<4&&valid;i++){unsigned address{};memcpy(&address,target+16+8*i,4);valid=!memcmp(target+12+8*i,stores[i],4)&&address==reinterpret_cast<uintptr_t>(b+0x10415BC+4*i);}
 if(!valid){XRSIM_LOG("Meta projection probe REFUSED instructions");return;}
 DWORD old{};if(!VirtualProtect(site,8,PAGE_EXECUTE_READWRITE,&old))return;
 const unsigned char change[]={0xE9,0x79,0,0,0,0x90,0x90,0x90};memcpy(site,change,8);
 FlushInstructionCache(GetCurrentProcess(),site,8);DWORD ignored;VirtualProtect(site,8,old,&ignored);
 XRSIM_LOG("Meta projection probe APPLIED exact LocalMetaLink camera branch; runtime remains bvr-xrsim32");
}
