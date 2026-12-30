#pragma once
#include "../build_adapter.hpp"
// Private simulator only. TTR also opens VD's body mapping outside OpenXR.
// Never mix that unrelated real-session skeleton with synthetic head/controllers.
inline void isolateTtrExternalBody(){
 char flag[8]{};if(!GetEnvironmentVariableA("SC_TEST_ISOLATE_BODY",flag,8)||strcmp(flag,"1"))return;
 auto m=GetModuleHandleW(L"TTWVR.dll");
 unsigned mappingNameRva=0;
 switch(build_adapter::identifyTTWVR(m)){
 case build_adapter::TtrBuild::V117: mappingNameRva=0xAEE6A8;break;
 // The 1.1.8 call at RVA 7FDD55 pushes this name into OpenFileMappingW.
 case build_adapter::TtrBuild::V118: mappingNameRva=0xCF14C8;break;
 case build_adapter::TtrBuild::V119: mappingNameRva=0xD7C968;break;
 case build_adapter::TtrBuild::V120: mappingNameRva=0xDD6768;break;
 // 1.3 pushes this wide name, FALSE and FILE_MAP_READ before OpenFileMappingW.
 case build_adapter::TtrBuild::V130: mappingNameRva=0xAB7114;break;
 case build_adapter::TtrBuild::V130h4: mappingNameRva=0xABD114;break;
 case build_adapter::TtrBuild::V131: mappingNameRva=0xd85644;break;
 default: XRSIM_LOG("Body isolation REFUSED: unknown TTWVR hash");return;
 }
 auto site=reinterpret_cast<wchar_t*>(reinterpret_cast<unsigned char*>(m)+mappingNameRva);
 static const wchar_t expected[]=L"VirtualDesktop.BodyState";
 static const wchar_t isolated[]=L"FC.XRSIM.NoExternalBody";
 static_assert(sizeof(isolated)<=sizeof(expected));
 if(memcmp(site,expected,sizeof(expected))){XRSIM_LOG("Body isolation REFUSED: mapping name mismatch");return;}
 DWORD old{};if(!VirtualProtect(site,sizeof(expected),PAGE_READWRITE,&old)){XRSIM_LOG("Body isolation REFUSED: protection");return;}
 memset(site,0,sizeof(expected));memcpy(site,isolated,sizeof(isolated));
 DWORD ignored{};BOOL restored=VirtualProtect(site,sizeof(expected),old,&ignored);
 XRSIM_LOG("Body isolation APPLIED: TTR external VD mapping excluded in this simulator process only; protectionRestored=%d",restored);
}
