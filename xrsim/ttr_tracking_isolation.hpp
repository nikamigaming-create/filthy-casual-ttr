#pragma once
#include "../build_adapter.hpp"
// Private simulator only. TTR also opens VD's body mapping outside OpenXR.
// Never mix that unrelated real-session skeleton with synthetic head/controllers.
inline void isolateTtrExternalBody(){
 char flag[8]{};if(!GetEnvironmentVariableA("SC_TEST_ISOLATE_BODY",flag,8)||strcmp(flag,"1"))return;
 auto m=GetModuleHandleW(L"TTWVR.dll");
 if(!m||!build_adapter::verifiedTTWVR(m)){XRSIM_LOG("Body isolation REFUSED: unknown TTWVR hash");return;}
 auto site=reinterpret_cast<wchar_t*>(reinterpret_cast<unsigned char*>(m)+0xAEE6A8);
 static const wchar_t expected[]=L"VirtualDesktop.BodyState";
 static const wchar_t isolated[]=L"FC.XRSIM.NoExternalBody";
 static_assert(sizeof(isolated)<=sizeof(expected));
 if(memcmp(site,expected,sizeof(expected))){XRSIM_LOG("Body isolation REFUSED: mapping name mismatch");return;}
 DWORD old{};if(!VirtualProtect(site,sizeof(expected),PAGE_READWRITE,&old)){XRSIM_LOG("Body isolation REFUSED: protection");return;}
 memset(site,0,sizeof(expected));memcpy(site,isolated,sizeof(isolated));
 DWORD ignored{};BOOL restored=VirtualProtect(site,sizeof(expected),old,&ignored);
 XRSIM_LOG("Body isolation APPLIED: TTR external VD mapping excluded in this simulator process only; protectionRestored=%d",restored);
}
