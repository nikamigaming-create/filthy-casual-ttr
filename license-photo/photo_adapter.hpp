// FalloutNV 1.4.0.525, Win32 only. All game layouts for the portrait are confined to this adapter.
#pragma once
#include "print.hpp"
#include "../scene_adapter.hpp"
#include <d3d9.h>
#include <cmath>
#include <cstring>

namespace license_photo::native {
static_assert(sizeof(void*) == 4);

template<typename T> T at(void* base, unsigned offset) {
    return *reinterpret_cast<T*>(static_cast<BYTE*>(base) + offset);
}

// Same in-game back buffer as the existing flat picture probe.
inline IDirect3DDevice9* device() {
    void* renderer = *reinterpret_cast<void**>(0x11C73B4);
    return renderer ? at<IDirect3DDevice9*>(renderer, 0x288) : nullptr;
}

inline void* child(void* parent, const char* name) {
    if (!parent) return nullptr;
    void* link = at<void*>(parent, 4);
    const unsigned count = at<unsigned>(parent, 12);
    for (unsigned k = 0; link && k < count && k < 512; ++k, link = at<void*>(link, 0)) {
        void* tile = at<void*>(link, 8);
        if (!tile || at<void*>(tile, 0x28) != parent) continue;
        const char* key = at<const char*>(tile, 0x20);
        if (key && !_stricmp(key, name)) return tile;
    }
    return nullptr;
}

inline bool ourPath(const char* path, const char* name = "menus\\fcvault\\license_photo.dds") {
    if (!path) return false;
    // The UI trait, the loader and the renderer may expose different path roots.
    if (!_strnicmp(path, "data\\", 5) || !_strnicmp(path, "data/", 5)) path += 5;
    if (!_strnicmp(path, "textures\\", 9) || !_strnicmp(path, "textures/", 9)) path += 9;
    if (!_strnicmp(name, "menus\\", 6)) {
        name += 6;
        if (!_strnicmp(path, "menus\\", 6) || !_strnicmp(path, "menus/", 6)) path += 6;
        if (!_strnicmp(path, "menus50\\", 8) || !_strnicmp(path, "menus80\\", 8)) path += 8;
    }
    while (*name) {
        const char ch = *name++;
        const char c = *path++;
        const char lower = c >= 'A' && c <= 'Z' ? char(c + ('a' - 'A')) : c == '/' ? '\\' : c;
        if (lower != ch) return false;
    }
    return !*path;
}

struct Port {
    IDirect3DTexture9* texture = nullptr;   // borrowed for this MainLoop only
    int stage = 0;
    UINT width = 0, height = 0, format = 0, levels = 0;
};

inline Port stockTexture(void* source, const char* path, UINT width, UINT height, bool namedTile = false) {
    if (!source || at<unsigned>(source, 0) != 0x109B9EC) return {nullptr, 3};  // NiSourceTexture
    const bool known = namedTile || ourPath(at<const char*>(source, 0x30), path) ||
                       ourPath(at<const char*>(source, 0x34), path);
    void* data = at<void*>(source, 0x24);
    if (!data || at<void*>(data, 8) != source) return {nullptr, 5};
    auto texture = at<IDirect3DTexture9*>(data, 0x64);
    if (!texture || texture->GetType() != D3DRTYPE_TEXTURE) return {nullptr, 6};
    D3DSURFACE_DESC size{};
    if (FAILED(texture->GetLevelDesc(0, &size))) return {nullptr, 7};
    const bool extent = (size.Width == width && size.Height == height) ||
                        (width == Width && size.Width == Width && size.Height == 256) ||
                        (width == CardWidth && size.Width == 2048 && size.Height == CardHeight);
    const bool format = size.Format == D3DFMT_A8R8G8B8 || size.Format == D3DFMT_X8R8G8B8;
    const UINT levels = texture->GetLevelCount();
    const bool valid = known && extent && format && levels && levels <= 12;
    return {valid ? texture : nullptr, valid ? 0 : known ? 7 : 4,
            size.Width, size.Height, UINT(size.Format), levels};
}

// Only the two authored shapes on the reference supplied by the card script are eligible.
// Both the geometry and its own texture must match, even if another scene shares a name.
inline Port decal(void* reference, bool paper) {
    __try {
        if (!reference || at<BYTE>(reference, 4) != 0x3A || (at<unsigned>(reference, 12) & 0xffffff) != 0xA52)
            return {nullptr, 1};
        auto root = scene::root(reference);
        if (!root) return {nullptr, 1};
        void* face = scene::find(root, paper ? "FCIDPrint" : "FCIDPhoto");
        if (!face || at<unsigned>(face, 0) != 0x109D454) return {nullptr, 2};
        void* shader = at<void*>(face, 0xA8);
        if (!shader) return {nullptr, 2};
        void* source = nullptr;
        const unsigned type = at<unsigned>(shader, 0);
        if (type == 0x10AE0D0) {                // BSShaderPPLightingProperty
            auto diffuse = at<void**>(shader, 0xAC);
            if (diffuse) source = diffuse[0];
        } else if (type == 0x10AE670) {         // BSShaderNoLightingProperty
            source = at<void*>(shader, 0x60);
        }
        return paper ? stockTexture(source, "fcvault\\idprint.dds", CardWidth, CardHeight)
                     : stockTexture(source, "fcvault\\idphoto.dds", Width, Height);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return {nullptr, 8};
    }
}

// Confirm the complete chain before writing. Never edit another menu's image or a shared vanilla icon.
inline Port portrait(unsigned index, bool namedTile = false) {
    __try {
        auto menus = *reinterpret_cast<void***>(0x11F350C);
        if (!menus || !menus[index]) return {nullptr, 1};
        void* face = child(child(menus[index], "FCVaultLicense"), "Portrait");
        if (!face || at<unsigned>(face, 0) != 0x106F01C) return {nullptr, 2};  // TileImage
        // TileShaderProperty +60 is the diffuse image. The alpha mask is a different slot.
        void* shader = at<void*>(face, 0x40);
        void* source = shader ? at<void*>(shader, 0x60) : nullptr;
        return stockTexture(source, "menus\\fcvault\\license_photo.dds", Width, Height, namedTile);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return {nullptr, 8};
    }
}

inline Port portrait() {
    const auto hud = portrait(3);       // HUDMainMenu, 1004
    if (hud.texture) return hud;
    const auto message = portrait(0);   // MessageMenu, 1001
    return message.texture || message.stage > hud.stage ? message : hud;
}

inline void write(const D3DLOCKED_RECT& target, const Image& image) {
    for (UINT y = 0; y < Height; ++y) {
        BYTE* row = static_cast<BYTE*>(target.pBits) + y * target.Pitch;
        if (!image.valid()) {
            std::memset(row, 0, Width * 4);
            continue;
        }
        const BYTE* input = image.bgr.data() + y * Stride;
        for (UINT x = 0; x < Width; ++x, input += 3, row += 4) {
            std::memcpy(row, input, 3);
            row[3] = 255;
        }
    }
}

template<class Copy> bool upload(IDirect3DTexture9* texture, UINT level, const D3DSURFACE_DESC& desc, const Copy& copy) {
    D3DLOCKED_RECT rows{};
    if (SUCCEEDED(texture->LockRect(level, &rows, nullptr, 0))) {
        copy(rows);
        return SUCCEEDED(texture->UnlockRect(level));
    }
    // Non-lockable default-pool textures need a system-memory surface.
    ComPtr<IDirect3DDevice9> card;
    ComPtr<IDirect3DSurface9> from, to;
    if (FAILED(texture->GetDevice(&card)) || FAILED(texture->GetSurfaceLevel(level, &to)) ||
        FAILED(card->CreateOffscreenPlainSurface(desc.Width, desc.Height, desc.Format, D3DPOOL_SYSTEMMEM, &from, nullptr)) ||
        FAILED(from->LockRect(&rows, nullptr, 0))) return false;
    copy(rows);
    return SUCCEEDED(from->UnlockRect()) && SUCCEEDED(card->UpdateSurface(from.Get(), nullptr, to.Get(), nullptr));
}

using Pyramid = std::vector<Bytes>;

inline bool restore(IDirect3DTexture9* texture, const Pyramid& images) {
    if (!texture || images.empty() || images.size() != texture->GetLevelCount()) return false;
    for (UINT level = 0; level < images.size(); ++level) {
        D3DSURFACE_DESC desc{};
        if (FAILED(texture->GetLevelDesc(level, &desc))) return false;
        const UINT pitch = desc.Width * 4;
        const Bytes& pixels = images[level];
        if (pixels.size() != desc.Height * pitch) return false;
        if (!upload(texture, level, desc, [&](const D3DLOCKED_RECT& rows) {
                for (UINT y = 0; y < desc.Height; ++y)
                    std::memcpy(static_cast<BYTE*>(rows.pBits) + y * rows.Pitch, pixels.data() + y * pitch, pitch);
            })) return false;
    }
    return true;
}

inline bool print(IDirect3DTexture9* texture, Bytes pixels, UINT w, UINT h) {
    if (!texture || pixels.size() != w * h * 4) return false;
    Pyramid images;
    for (UINT level = 0; level < texture->GetLevelCount(); ++level) {
        D3DSURFACE_DESC desc{};
        if (FAILED(texture->GetLevelDesc(level, &desc))) return false;
        if (!level && w == desc.Width && h == desc.Height) images.emplace_back(std::move(pixels));
        else {
            const Bytes& input = level ? images.back() : pixels;
            auto output = resized(input.data(), w, h, desc.Width, desc.Height);
            if (output.empty()) return false;
            images.emplace_back(std::move(output));
        }
        w = desc.Width;
        h = desc.Height;
    }
    return restore(texture, images);
}

inline bool paint(IDirect3DTexture9* texture, const Image& image) {
    Bytes bgra(Width * Height * 4);
    write(D3DLOCKED_RECT{Width * 4, bgra.data()}, image);
    return print(texture, std::move(bgra), Width, Height);
}

// Sample the untouched, dedicated print stock once per resident texture. This also lets
// a reload restore the unmarked license before another character's details are applied.
inline Bytes originalLevel(IDirect3DTexture9* texture, UINT level) {
    D3DSURFACE_DESC desc{};
    ComPtr<IDirect3DSurface9> surface;
    if (FAILED(texture->GetLevelDesc(level, &desc)) || FAILED(texture->GetSurfaceLevel(level, &surface))) return {};
    const UINT w = desc.Width, h = desc.Height;
    const UINT pitch = w * 4;
    Bytes result(pitch * h);
    D3DLOCKED_RECT rows{};
    if (FAILED(surface->LockRect(&rows, nullptr, D3DLOCK_READONLY))) {
        const auto format = desc.Format;
        ComPtr<IDirect3DDevice9> card;
        ComPtr<IDirect3DSurface9> target, cpu;
        if (FAILED(texture->GetDevice(&card)) ||
            FAILED(card->CreateRenderTarget(w, h, format, D3DMULTISAMPLE_NONE, 0, FALSE, &target, nullptr)) ||
            FAILED(card->StretchRect(surface.Get(), nullptr, target.Get(), nullptr, D3DTEXF_NONE)) ||
            FAILED(card->CreateOffscreenPlainSurface(w, h, format, D3DPOOL_SYSTEMMEM, &cpu, nullptr)) ||
            FAILED(card->GetRenderTargetData(target.Get(), cpu.Get())) ||
            FAILED(cpu->LockRect(&rows, nullptr, D3DLOCK_READONLY))) return {};
        surface = cpu;
    }
    for (UINT y = 0; y < h; ++y)
        std::memcpy(result.data() + y * pitch, static_cast<const BYTE*>(rows.pBits) + y * rows.Pitch, pitch);
    surface->UnlockRect();
    return result;
}

inline Pyramid stock(IDirect3DTexture9* texture) {
    Pyramid result;
    for (UINT level = 0; level < texture->GetLevelCount(); ++level) {
        result.push_back(originalLevel(texture, level));
        if (result.back().empty()) return {};
    }
    return result;
}

inline RECT crop(UINT width, UINT height) {
    // The studio target has its own viewport anchor. Both zoom with height.
#ifdef FC_LICENSE_STUDIO
    const float midX = .5f * width - .160f * height;
#else
    const float midX = .5f * width - .135f * height;
#endif
    const float midY = .434f * height;
    const long h = std::max(1L, std::lround(.454f * height));
    const long w = std::max(1L, std::lround(h * (float(Width) / Height)));
    const long left = std::clamp(std::lround(midX) - w / 2, 0L, long(width) - w);
    const long top = std::clamp(std::lround(midY) - h / 2, 0L, long(height) - h);
    return {left, top, left + w, top + h};
}

inline bool overlaps(RECT cropArea, float x, float y) {
    // Its origin is the tip, so include arrows that just graze the top and left edges.
    const float border = std::max(32.f, .11f * (cropArea.bottom - cropArea.top));
    return std::isfinite(x) && std::isfinite(y) && x + border > cropArea.left && x < cropArea.right &&
           y + border > cropArea.top && y < cropArea.bottom;
}

// Only the game's cursor shader, for one render. Pointer position, focus,
// input, UI traits and the desktop cursor are never modified.
class CursorFrame {
    void* retained = nullptr;
    float alpha = 0;

    bool hide(RECT area) {
        __try {
            void* manager = *reinterpret_cast<void**>(0x11D8A80);
            if (!manager || !overlaps(area, at<float>(manager, 0x38), at<float>(manager, 0x40))) return false;
            void* cursor = at<void*>(manager, 0x28);
            if (!cursor || at<unsigned>(cursor, 0) != 0x106F01C) return false;
            void* shader = at<void*>(cursor, 0x40);
            if (!shader || at<unsigned>(shader, 0) != 0x10B9D28) return false;  // TileShaderProperty
            alpha = at<float>(shader, 0x78);
            if (!std::isfinite(alpha) || alpha <= 0.f || alpha > 255.f) return false;
            scene::retain(shader);
            retained = shader;
            scene::field<float>(shader, 0x78) = 0.f;
            return true;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            return false;
        }
    }

public:
    CursorFrame() = default;
    CursorFrame(const CursorFrame&) = delete;
    CursorFrame& operator=(const CursorFrame&) = delete;

    bool prepare() {
        auto card = device();
        ComPtr<IDirect3DSurface9> back;
        D3DSURFACE_DESC size{};
        if (retained || !card || FAILED(card->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &back)) ||
            FAILED(back->GetDesc(&size)) || size.Width < size.Height || size.Height < Height) return false;
        return hide(crop(size.Width, size.Height));
    }

    bool pending() const { return retained != nullptr; }
    bool transparent() const { return retained && at<float>(retained, 0x78) == 0.f; }
    bool restore() {
        if (!retained) return false;
        if (transparent()) scene::field<float>(retained, 0x78) = alpha;
        scene::release(retained);
        retained = nullptr;
        return true;
    }
};

inline Image capture() {
    auto card = device();
    ComPtr<IDirect3DSurface9> back, resolved, scaled, cpu;
    D3DSURFACE_DESC size{};
    if (!card || FAILED(card->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &back)) ||
        FAILED(back->GetDesc(&size)) || size.Width < size.Height || size.Height < Height) return {};
    constexpr auto format = D3DFMT_X8R8G8B8;
    auto source = back.Get();
    if (size.MultiSampleType != D3DMULTISAMPLE_NONE) {
        if (FAILED(card->CreateRenderTarget(size.Width, size.Height, size.Format, D3DMULTISAMPLE_NONE,
                                           0, FALSE, &resolved, nullptr)) ||
            FAILED(card->StretchRect(source, nullptr, resolved.Get(), nullptr, D3DTEXF_NONE))) return {};
        source = resolved.Get();
    }
    const RECT region = crop(size.Width, size.Height);
    if (FAILED(card->CreateRenderTarget(Width, Height, format, D3DMULTISAMPLE_NONE, 0, FALSE, &scaled, nullptr)) ||
        FAILED(card->StretchRect(source, &region, scaled.Get(), nullptr, D3DTEXF_LINEAR)) ||
        FAILED(card->CreateOffscreenPlainSurface(Width, Height, format, D3DPOOL_SYSTEMMEM, &cpu, nullptr)) ||
        FAILED(card->GetRenderTargetData(scaled.Get(), cpu.Get()))) return {};
    D3DLOCKED_RECT rows{};
    Image photo{Bytes(Size)};
    if (FAILED(cpu->LockRect(&rows, nullptr, D3DLOCK_READONLY))) return {};
    for (UINT y = 0; y < Height; ++y) {
        const auto input = static_cast<const BYTE*>(rows.pBits) + y * rows.Pitch;
        for (UINT x = 0; x < Width; ++x)
            std::memcpy(photo.bgr.data() + y * Stride + x * 3, input + x * 4, 3);
    }
    cpu->UnlockRect();
    return photo.exposed() ? photo : Image{};
}
}
