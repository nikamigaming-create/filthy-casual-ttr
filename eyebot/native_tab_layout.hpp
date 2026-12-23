#pragma once
// Native cdecl selectors and their checked CALL sites, keyed by the host digest.
struct TabLayout {
    unsigned getWorn;
    unsigned setWorn;
    unsigned paint;
    unsigned visible;
    unsigned remove;
    unsigned publish;
    unsigned switchCategory;
    unsigned wornPage;
    unsigned dispatch;
    unsigned lights;
    unsigned owned;
    unsigned pending;
    unsigned mode;
    unsigned navigation;
    unsigned nodes;
    unsigned visibleCall;
    unsigned publishCall;
    unsigned lastVisibleCall;
    unsigned paintCall;
    unsigned switchCall;
    unsigned stockTabCall;
    unsigned wornCall;
    unsigned wornPageCall;
    unsigned dispatchCall;
    unsigned lightsCall;
    unsigned branch;
};
constexpr TabLayout tabs117{
    0x11E640, // getWorn
    0x13AF90, // setWorn
    0xDA99, // paint
    0x35AF90, // visible
    0x35C5E0, // remove
    0x35D600, // publish
    0x35CAD0, // switchCategory
    0x13C270, // wornPage
    0x13D8C0, // dispatch
    0xFFC30, // lights
    0x19F5DE0, // owned
    0x19F5DE8, // pending
    0x12484A8, // mode
    0x124A13A, // navigation
    0x12485FC, // nodes
    0x35EADD, // visibleCall
    0x35D606, // publishCall
    0x35AC82, // lastVisibleCall
    0x101C39, // paintCall
    0x35B058, // switchCall
    0x35A699, // stockTabCall
    0x13CA61, // wornCall
    0x13CA91, // wornPageCall
    0x13CB88, // dispatchCall
    0x10263F, // lightsCall
    0x13CB75, // branch
};
constexpr TabLayout tabs120{
    0x12FAC0, // getWorn
    0x14D5A0, // setWorn
    0xF9F7, // paint
    0x39B750, // visible
    0x4F5D40, // remove
    0x4BC780, // publish
    0x462D90, // switchCategory
    0x14E880, // wornPage
    0x150550, // dispatch
    0x10CD20, // lights
    0x1CF9FE0, // owned
    0x1CF9FE8, // pending
    0x153BDB8, // mode
    0x153DA5A, // navigation
    0x153BF0C, // nodes
    0x39CB7D, // visibleCall
    0x4BC786, // publishCall
    0x39B222, // lastVisibleCall
    0x10ED29, // paintCall
    0x39B908, // switchCall
    0x4F57A9, // stockTabCall
    0x14F6D1, // wornCall
    0x14F701, // wornPageCall
    0x14F7FE, // dispatchCall
    0x10F72F, // lightsCall
    0x14F7EB, // branch
};

// 1.3 optimized the two visibility probes and the on-arm page handler
// inline. These three paths are qualified separately below.
constexpr TabLayout tabs130{
    0x8F3B0, 0xAA7A0, 0x8FE60, 0x255EF0, 0x2578D0, 0x258760,
    0x257E20, 0, 0xAD730, 0x79230, // wornPage is inline
    0x1A7EF48, 0x1A7EF50, 0x143F738, 0x1440F0A, 0, // 1.3 resolves tab light nodes per-call on the stack
    0x258B6A, 0x25877D, 0x255D48,
    0x7B0D2, 0x255FE9, 0x25586A, 0xAC501, 0xAC529, 0xAC7CC, 0x7BC10, 0xAC7B3
};
constexpr TabLayout tabs130h4{
    0x8f400, 0xaa7e0, 0x8feb0, 0x257a90, 0x259470, 0x25a300,
    0x2599c0, 0, 0xad770, 0x79280, // wornPage is inline
    0x1a84a08, 0x1a84a10, 0x14451f8, 0x14469ca, 0, // 1.3 resolves tab light nodes per-call on the stack
    0x25a70a, 0x25a31d, 0x2578e8,
    0x7b122, 0x257b89, 0x25740a, 0xac541, 0xac569, 0xac80c, 0x7bc60, 0xac7f3
};
constexpr TabLayout tabs131{
    0x908f0, 0xabcd0, 0x913a0, 0x259ef0, 0x25b8d0, 0x25c760,
    0x25be20, 0, 0xaec60, 0x7a740, // wornPage is inline
    0x1d57100, 0x1d57108, 0x170f8a8, 0x171107a, 0, // 1.3 resolves tab light nodes per-call on the stack
    0x25cb6a, 0x25c77d, 0x259d48,
    0x7c612, 0x259fe9, 0x25986a, 0xada31, 0xada59, 0xadcfc, 0x7d150, 0xadce3
};
namespace tabs_130 {
    struct InlineSites {unsigned category,pageResume,haptic;};
    constexpr InlineSites h2{0x1441810,0xAC530,0xAC6F6};
    constexpr InlineSites h4{0x14472d0,0xac570,0xac736};
    constexpr InlineSites v131{0x1711980,0xada60,0xadc26};
    constexpr int lastCategory=0x425;
    constexpr unsigned char visible[]{0x6a,0,0x56,0xb8,0x80,0x26,0x70,0,0xff,0xd0,0x83,0xc4,8,0x84,0xc0};
    constexpr unsigned char last[]{0x6a,0,0x68,0x25,4,0,0,0xff,0xd6,0x83,0xc4,8,0x84,0xc0,0x74,4};
    constexpr unsigned char turn[]{0x33,0xc0,0x85,0xf6,0x0f,0x95,0xc0,0x8d,4,0x45,
                                  0xff,0xff,0xff,0xff,0x89,0x45,0xdc,0xff,0x55,0xa0};
    constexpr unsigned char buzz[]{0x8a,0x45,0xef,0x8b,0x4f,0x44,0x88,0x45,0xef,0x85,0xc9};
    inline bool verified(const unsigned char* base,const TabLayout& tabs,InlineSites sites){
        const auto branch=base+tabs.branch;
        uintptr_t address;
        std::memcpy(&address,branch+2,sizeof(address));
        return branch[0]==0x83 && branch[1]==0x3d &&
            address==reinterpret_cast<uintptr_t>(base+sites.category) &&
            branch[6]==2 && branch[7]==0x75 && branch[8]==0x17 &&
            !std::memcmp(base+tabs.visibleCall-3,visible,sizeof(visible)) &&
            !std::memcmp(base+tabs.publishCall-3,visible,sizeof(visible)) &&
            !std::memcmp(base+tabs.lastVisibleCall,last,sizeof(last)) &&
            !std::memcmp(base+tabs.wornPageCall-7,turn,sizeof(turn)) &&
            !std::memcmp(base+sites.haptic,buzz,sizeof(buzz));
    }
}
