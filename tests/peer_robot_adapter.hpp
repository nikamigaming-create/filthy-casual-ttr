#pragma once
#ifndef FC_TWO_SEAT_TEST
#error Private two-seat build only
#endif

// Only the existing QA driver's exact 1.4.0.525 second-seat copy. Its
// instance name is different. Engine code, data layout and xNVSE cdecl
// callbacks are unchanged. No additional game calls. The QA driver
// matches the TTWVR 1.3.1 release both at staging and in each live seat.
namespace peer_robot {
inline bool second(const unsigned char (&digest)[32]){
    constexpr unsigned char fixture[32]={
        0x32,0x17,0x99,0x71,0x45,0xd4,0xd9,0xf5,0x76,0x25,0xfc,0xb2,0x00,0x5b,0xd2,0x54,
        0x0b,0x6f,0x1b,0x04,0x5b,0xae,0x0e,0xd9,0xe1,0xbe,0xb9,0xc8,0x0a,0xea,0x40,0xd7};
    char qa[65]{},seat[2]{},enabled[2]{};
    return !memcmp(digest,fixture,sizeof fixture) &&
           GetEnvironmentVariableA("FC_QA_PACKAGE",enabled,sizeof enabled)==1 && enabled[0]=='1' &&
           GetEnvironmentVariableA("FC_SIM_TEST_SEAT",seat,sizeof seat)==1 && seat[0]=='2' &&
           GetEnvironmentVariableA("FC_QA_PAIR_IMAGE",qa,sizeof qa)==64 &&
           !strcmp(qa,"3217997145d4d9f57625fcb2005bd2540b6f1b045bae0ed9e1beb9c80aea40d7");
}
}
