#pragma once

// Local opt-in diagnostic for the x86 playtest runtime. No dump, game
// memory or command lines are written. An exception may be handled by the
// game. Compare these records with the exit code and last game action.
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <cwchar>

namespace xrsim::faults {
inline PVOID observer{};
inline HANDLE file=INVALID_HANDLE_VALUE;
inline volatile LONG writing=0;
inline DWORD count=0;

inline LONG CALLBACK observe(EXCEPTION_POINTERS* info) noexcept {
    if (!info || !info->ExceptionRecord ||
        info->ExceptionRecord->ExceptionCode!=EXCEPTION_ACCESS_VIOLATION ||
        InterlockedCompareExchange(&writing,1,0)!=0) return EXCEPTION_CONTINUE_SEARCH;
    const DWORD previous=GetLastError();
    auto rec=info->ExceptionRecord;
    if (file!=INVALID_HANDLE_VALUE) {
        MEMORY_BASIC_INFORMATION m{};
        HMODULE image{};
        wchar_t module[MAX_PATH]{};
        const wchar_t* name=L"unknown";
        DWORD offset=0;
        if (VirtualQuery(rec->ExceptionAddress,&m,sizeof m) && m.Type==MEM_IMAGE) {
            image=static_cast<HMODULE>(m.AllocationBase);
            const DWORD n=GetModuleFileNameW(image,module,MAX_PATH);
            if (n && n<MAX_PATH) {
                auto slash=wcsrchr(module,L'\\');
                name=slash?slash+1:module;
            }
            offset=DWORD(reinterpret_cast<uintptr_t>(rec->ExceptionAddress)-reinterpret_cast<uintptr_t>(image));
        }
        const auto kind=rec->NumberParameters?rec->ExceptionInformation[0]:~ULONG_PTR(0);
        char line[256]{};
        const int len=_snprintf_s(line,sizeof line,_TRUNCATE,
            "AV %lu pid=%lu thread=%lu time=%llu module=%.112ls rva=%08lX operation=%s nearNull=%u\r\n",
            ++count,GetCurrentProcessId(),GetCurrentThreadId(),GetTickCount64(),name,offset,
            kind==0?"read":kind==1?"write":kind==8?"execute":"unknown",
            unsigned(rec->NumberParameters>=2 && rec->ExceptionInformation[1]<65536));
        if (count%64==1) SetFilePointer(file,0,nullptr,FILE_BEGIN);
        if (len>0) {
            DWORD bytes{};
            WriteFile(file,line,DWORD(len),&bytes,nullptr);
            SetEndOfFile(file);
        }
    }
    InterlockedExchange(&writing,0);
    SetLastError(previous);
    return EXCEPTION_CONTINUE_SEARCH;
}

inline void begin(const wchar_t* dir) noexcept {
    wchar_t enabled[4]{},session[MAX_PATH]{},path[MAX_PATH]{};
    const DWORD length=GetEnvironmentVariableW(L"SEATED_TEST_DIR",session,MAX_PATH);
    if(observer || !dir || !*dir || GetEnvironmentVariableW(L"FC_QA_FAULT_LOG",enabled,4)!=1 ||
       enabled[0]!=L'1' || !length || length>=MAX_PATH ||
       wcscmp(dir,session)!=0 || swprintf_s(path,L"%s\\xr-faults.txt",dir)<0) return;
    file=CreateFileW(path,GENERIC_WRITE,FILE_SHARE_READ,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(file==INVALID_HANDLE_VALUE) return;
    count=0;
    observer=AddVectoredExceptionHandler(0,observe);
    if(!observer){CloseHandle(file);file=INVALID_HANDLE_VALUE;}
}

inline void end() noexcept {
    if(!observer)return;
    RemoveVectoredExceptionHandler(observer);
    observer=nullptr;
    while(InterlockedCompareExchange(&writing,1,0)!=0) Sleep(1);
    if(file!=INVALID_HANDLE_VALUE)CloseHandle(file);
    file=INVALID_HANDLE_VALUE;
    InterlockedExchange(&writing,0);
}
} // namespace xrsim::faults
