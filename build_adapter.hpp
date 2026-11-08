#pragma once
#include <windows.h>
#include <bcrypt.h>
#include <cstdio>
#include <cstring>
#include <vector>
#pragma comment(lib,"bcrypt.lib")
// TTWVR build 6AF014A8 only. Evidence: settings reader RVA 9E2A0 uses
// a built-in defaults table at 77DF38 after consulting 13 visible VR options.
// Reload/bManual is absent from those visible options. Entry RVA 7443C8:
// {section="Reload", key="bManual", value="1"}. The cached setting then
// controls the original mod's reload path; we change only this default pointer.
namespace build_adapter {
inline void freeGameString(void* p) {
 // FalloutNV 1.4.0.525, runtime 040020D0; xNVSE GameAPI.cpp FormHeap_Free.
 reinterpret_cast<void(__cdecl*)(void*)>(0x00401030)(p);
}
inline bool verifiedTTWVR(HMODULE m) {
 wchar_t path[MAX_PATH];if(!GetModuleFileNameW(m,path,MAX_PATH))return false;
 FILE* f=nullptr;if(_wfopen_s(&f,path,L"rb"))return false;
 BCRYPT_ALG_HANDLE alg=nullptr;BCRYPT_HASH_HANDLE hash=nullptr;
 DWORD objectSize=0,got=0;unsigned char digest[32]{};
 bool ok=BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)>=0;
 if(ok)ok=BCryptGetProperty(alg,BCRYPT_OBJECT_LENGTH,(PUCHAR)&objectSize,sizeof(objectSize),&got,0)>=0;
 std::vector<unsigned char> object(objectSize),buf(65536);
 if(ok)ok=BCryptCreateHash(alg,&hash,object.data(),objectSize,nullptr,0,0)>=0;
 size_t n;while(ok&&(n=fread(buf.data(),1,buf.size(),f))>0)ok=BCryptHashData(hash,buf.data(),static_cast<ULONG>(n),0)>=0;
 if(ferror(f))ok=false;fclose(f);
 if(ok)ok=BCryptFinishHash(hash,digest,sizeof(digest),0)>=0;
 if(hash)BCryptDestroyHash(hash);if(alg)BCryptCloseAlgorithmProvider(alg,0);
 const unsigned char expected[32]={0xC9,0xD0,0x47,0xD4,0x19,0x9C,0x04,0x58,0x28,0x1D,0x34,0x1A,0xC9,0xDC,0x43,0x8A,0x7C,0x92,0x89,0x99,0xE1,0x9C,0xDA,0xD6,0xF3,0x27,0xF8,0xA4,0x39,0xA7,0xF9,0xEB};
 return ok&&memcmp(digest,expected,32)==0;
}
inline const char* disableManualReload() {
 HMODULE m=GetModuleHandleW(L"TTWVR.dll");if(!m)return "UNAVAILABLE: TTWVR module absent";
 if(!verifiedTTWVR(m))return "REFUSED: TTWVR hash differs";
 auto base=reinterpret_cast<unsigned char*>(m);
 auto dos=reinterpret_cast<IMAGE_DOS_HEADER*>(base);
 auto nt=reinterpret_cast<IMAGE_NT_HEADERS32*>(base+dos->e_lfanew);
 if(nt->FileHeader.Machine!=IMAGE_FILE_MACHINE_I386||nt->FileHeader.TimeDateStamp!=0x6AF014A8)return "REFUSED: PE build mismatch";
 struct Entry {const char* section;const char* key;const char* value;};
 auto entry=reinterpret_cast<Entry*>(base+0x7443C8);
 if(entry->section!=reinterpret_cast<char*>(base+0x745E08)||entry->key!=reinterpret_cast<char*>(base+0x745E10)||entry->value!=reinterpret_cast<char*>(base+0x745064))return "REFUSED: default-table pointer mismatch";
 if(strcmp(entry->section,"Reload")||strcmp(entry->key,"bManual")||strcmp(entry->value,"1"))return "REFUSED: default-table text mismatch";
 static const char automatic[]="0";DWORD old=0;
 if(!VirtualProtect(&entry->value,sizeof(entry->value),PAGE_READWRITE,&old))return "FAILED: default-table protection";
 InterlockedExchangePointer((void* volatile*)(void*)&entry->value,const_cast<char*>(automatic));
 DWORD ignored;VirtualProtect(&entry->value,sizeof(entry->value),old,&ignored);
 return "APPLIED: hash-verified bManual default 1 -> 0 (memory only)";
}
inline const char* testDisableUpscaler() {
 char flag[8]{};if(!GetEnvironmentVariableA("SC_TEST_NO_UPSCALER",flag,sizeof(flag))||strcmp(flag,"1"))return "not requested";
 auto m=GetModuleHandleW(L"TTWVR.dll");if(!m||!verifiedTTWVR(m))return "refused build mismatch";
 struct Entry{const char* section;const char* key;const char* value;};
 auto e=reinterpret_cast<Entry*>(reinterpret_cast<unsigned char*>(m)+0x743EC4);
 if(strcmp(e->section,"DLSS")||strcmp(e->key,"bEnabled")||strcmp(e->value,"1"))return "refused table mismatch";
 static const char off[]="0";DWORD old=0;if(!VirtualProtect(&e->value,4,PAGE_READWRITE,&old))return "protection failed";
 InterlockedExchangePointer((void* volatile*)(void*)&e->value,const_cast<char*>(off));DWORD unused;VirtualProtect(&e->value,4,old,&unused);
 return "DLSS bEnabled=0 (test only)";
}
inline const char* requestHandDraw(int hand=1) {
 auto m=GetModuleHandleW(L"TTWVR.dll");
 static HMODULE verified=nullptr;
 if(!m)return "refused module absent";
 if(verified!=m){if(!verifiedTTWVR(m))return "refused build mismatch";verified=m;}
 auto b=reinterpret_cast<unsigned char*>(m);
 // Verified original holster draw transition, RVA 204639..20469F:
 // clear the released-weapon latch, choose the right-hand convention,
 // set draw timestamp/pending hand, and reset release timeout.
 // RVA 20401F..204034 subsequently adopts the equipped weapon into that hand.
 *reinterpret_cast<void**>(b+0x11EF6C8)=nullptr;
 reinterpret_cast<void(__cdecl*)(bool,const char*)>(b+0x1E17B0)(hand==0,"SeatedControls selection");
 *reinterpret_cast<ULONGLONG*>(b+0x11EF6D0)=GetTickCount64();
 *reinterpret_cast<int*>(b+0xDC71B8)=hand;
 *reinterpret_cast<unsigned char*>(b+0x11EF6A5)=0;
 *reinterpret_cast<float*>(b+0x11EF6E0)=0;
 return "hand draw armed";
}
}
