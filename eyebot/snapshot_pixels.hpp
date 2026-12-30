#pragma once
#include <algorithm>
#include <cstdint>

namespace eyebot::native_snapshot {
// Match the original clamp, truncate, and non-finite rules for every half.
// Positive normalized values are (1024 + fraction) * 2^(exponent - 25).
// Half subnormals are too small to produce even one 8-bit step.
struct CameraBytes {
    unsigned char values[65536]{};
    CameraBytes() {
        for (unsigned i=0x400; i<0x3c00; ++i) {
            const unsigned scaled = 255u * (1024u + (i & 1023u));
            values[i] = static_cast<unsigned char>(scaled >> (25u - (i >> 10)));
        }
        std::fill(values+0x3c00,values+0x7c00,static_cast<unsigned char>(255));
    }
};

inline const CameraBytes& cameraBytes() {
    static const CameraBytes table;
    return table;
}

// D3DFMT_A16B16G16R16F stores red first. The movie writer takes opaque BGRA.
inline void halfRow(const uint16_t* src,unsigned char* dst,unsigned width,int& darkest,int& brightest) {
    const auto& map=cameraBytes().values;
    for (unsigned x=0; x<width; ++x,src+=4,dst+=4) {
        const unsigned char b=map[src[2]],g=map[src[1]],r=map[src[0]];
        dst[0]=b; dst[1]=g; dst[2]=r; dst[3]=255;
        const int sum=int(b)+g+r;
        darkest=std::min(darkest,sum);
        brightest=std::max(brightest,sum);
    }
}
}
