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
