#include "../eyebot/snapshot_pixels.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>

static float original(uint16_t value) {
    const int exponent = (value >> 10) & 31;
    if ((value & 0x8000) || exponent == 31) return 0.f;
    const float fraction = float(value & 1023) / 1024.f;
    return exponent ? std::ldexp(1.f + fraction, exponent - 15) : std::ldexp(fraction, -14);
}

int main() {
    using namespace eyebot::native_snapshot;
    for (unsigned i=0; i<65536; ++i) {
        const auto expected=static_cast<unsigned char>(255 * std::min(1.f,original(uint16_t(i))));
        assert(cameraBytes().values[i]==expected);
    }
    uint16_t row[]={0x3c00,0x3800,0,1, 0x7c00,0xfc00,0x7fff,0, 0x3c00,0x4800,0x4200,0, 0x7bff};
    unsigned char pixels[13]{};
    int low=765,high=0;
    halfRow(row,pixels,3,low,high);
    assert(pixels[0]==0 && pixels[1]==127 && pixels[2]==255 && pixels[3]==255);
    assert(pixels[4]==0 && pixels[5]==0 && pixels[6]==0 && pixels[7]==255);
    assert(pixels[8]==255 && pixels[9]==255 && pixels[10]==255 && pixels[11]==255);
    assert(pixels[12]==0 && low==0 && high==765);
    std::puts("PASS all half values, color order, opacity, pitch boundary and range");
}
