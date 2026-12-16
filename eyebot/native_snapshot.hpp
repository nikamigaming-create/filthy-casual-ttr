#pragma once

#include <d3d9.h>
#include <chrono>
#include <wrl/client.h>
#include "snapshot_pixels.hpp"

namespace eyebot::native_snapshot {

// Observes only the dedicated JIP LN camera screen, using the 1.4.0.525
// NiGeometry texture layout and BSShaderNoLightingProperty texture slot.
inline IDirect3DBaseTexture9* screenTexture(void* root) {
    auto screen = scene::find(root, "RobCoEyebotScreen");
    if (!screen) return nullptr;
    auto property = scene::field<void*>(screen, 0xA8);
    if (!property || scene::field<unsigned char>(property, 0x1C) != 0x15) return nullptr;
    auto texture = scene::field<void*>(property, 0x60);
    auto data = texture ? scene::field<void*>(texture, 0x24) : nullptr;
    return data ? scene::field<IDirect3DBaseTexture9*>(data, 0x64) : nullptr;
}

constexpr uint32_t PixelWidth = 256;
constexpr uint32_t PixelHeight = 256;
using Pixels = std::array<unsigned char, PixelWidth * PixelHeight * 4>;
constexpr uint32_t MovieSize = 512;
using MoviePixels = std::array<unsigned char, MovieSize * MovieSize * 4>;

// Optional private QA counters. No clock reads or files during ordinary play.
struct CopyTiming {
    uint64_t prepareUs{}, gpuUs{}, convertUs{};
    uint32_t count{}, format{};
    static uint64_t now() {
        using namespace std::chrono;
        return duration_cast<microseconds>(steady_clock::now().time_since_epoch()).count();
    }
};

// Only the snap and deferred export paths read the GPU target back.
template<size_t Size> bool read(void* root, std::array<unsigned char, Size>& pixels, CopyTiming* timing=nullptr) {
    using Microsoft::WRL::ComPtr;
    const auto start = timing ? CopyTiming::now() : 0;
    auto source = screenTexture(root);
    if (!source || source->GetType() != D3DRTYPE_TEXTURE) return false;
    auto texture = static_cast<IDirect3DTexture9*>(source);
    ComPtr<IDirect3DDevice9> device;
    ComPtr<IDirect3DSurface9> surface, readback;
    D3DSURFACE_DESC desc{};
    if (FAILED(texture->GetLevelDesc(0, &desc)) || !desc.Width || !desc.Height ||
        uint64_t(desc.Width) * desc.Height * 4 != Size ||
        !(desc.Usage & D3DUSAGE_RENDERTARGET) || FAILED(texture->GetDevice(device.GetAddressOf())) ||
        FAILED(texture->GetSurfaceLevel(0, surface.GetAddressOf())) ||
        FAILED(device->CreateOffscreenPlainSurface(desc.Width, desc.Height, desc.Format,
                 D3DPOOL_SYSTEMMEM, readback.GetAddressOf(), nullptr))) return false;
    const bool half = desc.Format == D3DFMT_A16B16G16R16F;
    if (!half && desc.Format != D3DFMT_X8R8G8B8 && desc.Format != D3DFMT_A8R8G8B8) return false;
    const auto ready = timing ? CopyTiming::now() : 0;
    if (FAILED(device->GetRenderTargetData(surface.Get(), readback.Get()))) return false;
    D3DLOCKED_RECT lock{};
    if (FAILED(readback->LockRect(&lock, nullptr, D3DLOCK_READONLY))) return false;
    const auto locked = timing ? CopyTiming::now() : 0;
    int darkest = 765, brightest = 0;
    for (unsigned y = 0; y < desc.Height; ++y) {
        const auto bytes = static_cast<const unsigned char*>(lock.pBits) + y * lock.Pitch;
        auto converted = pixels.data() + y * desc.Width * 4;
        if (half) {
            halfRow(reinterpret_cast<const uint16_t*>(bytes),converted,desc.Width,darkest,brightest);
            continue;
        }
        for (unsigned x = 0; x < desc.Width; ++x) {
            for (int c = 0; c < 3; ++c) converted[x * 4 + c] = bytes[x * 4 + c];
            converted[x * 4 + 3] = 255;
            const auto* pixel = converted + x * 4;
            const int sum = int(pixel[0]) + pixel[1] + pixel[2];
            darkest = std::min(darkest, sum);
            brightest = std::max(brightest, sum);
        }
    }
    readback->UnlockRect();
    if (timing) {
        timing->prepareUs += ready - start;
        timing->gpuUs += locked - ready;
        timing->convertUs += CopyTiming::now() - locked;
        ++timing->count;
        timing->format = desc.Format;
    }
    return brightest - darkest > 24;
}

inline void thumbnail(const MoviePixels& movie, Pixels& still) {
    static_assert(MovieSize == PixelWidth * 2 && MovieSize == PixelHeight * 2);
    for (uint32_t y = 0; y < PixelHeight; ++y) for (uint32_t x = 0; x < PixelWidth; ++x) {
        const auto src = ((y * 2) * MovieSize + x * 2) * 4;
        const auto dst = (y * PixelWidth + x) * 4;
        for (uint32_t c = 0; c != 4; ++c) {
            still[dst + c] = uint8_t((unsigned(movie[src+c]) + movie[src+4+c] +
                movie[src+MovieSize*4+c] + movie[src+MovieSize*4+4+c] + 2) / 4);
        }
    }
}

inline bool saveProof(void* root, const std::string& path) {
    Pixels pixels;
    if (!read(root, pixels)) return false;
    BITMAPINFOHEADER image{};
    image.biSize = sizeof(image);
    image.biWidth = PixelWidth;
    image.biHeight = -static_cast<LONG>(PixelHeight);
    image.biPlanes = 1;
    image.biBitCount = 32;
    image.biSizeImage = pixels.size();
    BITMAPFILEHEADER file{};
    file.bfType = 0x4d42;
    file.bfOffBits = sizeof(file) + sizeof(image);
    file.bfSize = file.bfOffBits + image.biSizeImage;
    std::ofstream output(path, std::ios::binary);
    output.write(reinterpret_cast<const char*>(&file), sizeof(file));
    output.write(reinterpret_cast<const char*>(&image), sizeof(image));
    output.write(reinterpret_cast<const char*>(pixels.data()), pixels.size());
    return bool(output);
}

}
