// A single 128 by 160 photo, held in memory and stored as short strings in the game's co-save.
// No camera frame, texture or character identifier goes to a file here.
#pragma once
#include <windows.h>
#include <wincodec.h>
#include <wincrypt.h>
#include <wrl/client.h>
#include <algorithm>
#include <cstdint>
#include <string>
#include <vector>

#pragma comment(lib, "ole32.lib")
#pragma comment(lib, "windowscodecs.lib")
#pragma comment(lib, "crypt32.lib")

namespace license_photo {
using Microsoft::WRL::ComPtr;
using Bytes = std::vector<BYTE>;
constexpr UINT Width = 128, Height = 160, Stride = Width * 3, Size = Stride * Height;
constexpr size_t Part = 896;
constexpr size_t MaxParts = 48;

// Store BGR pixels. The display texture supplies opaque alpha.
struct Image {
    Bytes bgr;
    bool valid() const { return bgr.size() == Size; }

    // Discard transition frames before the appearance menu has painted its model.
    bool exposed() const {
        if (!valid()) return false;
        unsigned dark = 0, clear = 0;
        for (size_t k = 0; k < Size; k += 3) {
            const unsigned intensity = (bgr[k] + 2u * bgr[k + 1] + bgr[k + 2]) / 4;
            if (intensity < 8) ++dark;
            if (intensity > 22 && intensity < 245) ++clear;
        }
        const auto bounds = std::minmax_element(bgr.begin(), bgr.end());
        return dark < Width * Height * 9 / 10 && clear > Width * Height / 12 &&
               *bounds.second - *bounds.first >= 22;
    }
};

class Apartment {
    HRESULT initialized = CoInitializeEx(nullptr, COINIT_MULTITHREADED);
public:
    bool ok() const { return SUCCEEDED(initialized) || initialized == RPC_E_CHANGED_MODE; }
    ~Apartment() { if (SUCCEEDED(initialized)) CoUninitialize(); }
};

inline ComPtr<IWICImagingFactory> imaging() {
    ComPtr<IWICImagingFactory> factory;
    if (FAILED(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER,
                                IID_PPV_ARGS(&factory)))) return nullptr;
    return factory;
}

inline Bytes encode(const Image& image) {
    if (!image.exposed()) return {};
    Apartment apartment;
    if (!apartment.ok()) return {};
    auto factory = imaging();
    ComPtr<IStream> memory;
    ComPtr<IWICBitmapEncoder> encoder;
    ComPtr<IWICBitmapFrameEncode> frame;
    ComPtr<IPropertyBag2> options;
    if (!factory || FAILED(CreateStreamOnHGlobal(nullptr, TRUE, &memory)) ||
        FAILED(factory->CreateEncoder(GUID_ContainerFormatJpeg, nullptr, &encoder)) ||
        FAILED(encoder->Initialize(memory.Get(), WICBitmapEncoderNoCache)) ||
        FAILED(encoder->CreateNewFrame(&frame, &options))) return {};
    wchar_t quality[] = L"ImageQuality";
    PROPBAG2 setting{};
    setting.pstrName = quality;
    VARIANT level{};
    level.vt = VT_R4;
    level.fltVal = .90f;
    WICPixelFormatGUID format = GUID_WICPixelFormat24bppBGR;
    if (!options || FAILED(options->Write(1, &setting, &level)) || FAILED(frame->Initialize(options.Get())) ||
        FAILED(frame->SetSize(Width, Height)) || FAILED(frame->SetPixelFormat(&format)) ||
        format != GUID_WICPixelFormat24bppBGR ||
        FAILED(frame->WritePixels(Height, Stride, Size, const_cast<BYTE*>(image.bgr.data()))) ||
        FAILED(frame->Commit()) || FAILED(encoder->Commit())) return {};
    STATSTG details{};
    if (FAILED(memory->Stat(&details, STATFLAG_NONAME)) || !details.cbSize.QuadPart ||
        details.cbSize.QuadPart > MaxParts * Part * 3 / 4 ||
        FAILED(memory->Seek({}, STREAM_SEEK_SET, nullptr))) return {};
    Bytes bytes(details.cbSize.LowPart);
    ULONG read = 0;
    if (FAILED(memory->Read(bytes.data(), ULONG(bytes.size()), &read)) || read != bytes.size()) return {};
    return bytes;
}

inline Image decode(Bytes& bytes) {
    if (bytes.size() < 4 || bytes.size() > MaxParts * Part * 3 / 4 ||
        bytes[0] != 0xff || bytes[1] != 0xd8 || bytes[bytes.size() - 2] != 0xff || bytes.back() != 0xd9) return {};
    Apartment apartment;
    if (!apartment.ok()) return {};
    auto factory = imaging();
    ComPtr<IWICStream> memory;
    ComPtr<IWICBitmapDecoder> decoder;
    ComPtr<IWICBitmapFrameDecode> frame;
    ComPtr<IWICFormatConverter> bgr;
    UINT w = 0, h = 0;
    if (!factory || FAILED(factory->CreateStream(&memory)) ||
        FAILED(memory->InitializeFromMemory(bytes.data(), DWORD(bytes.size()))) ||
        FAILED(factory->CreateDecoder(GUID_ContainerFormatJpeg, nullptr, &decoder)) ||
        FAILED(decoder->Initialize(memory.Get(), WICDecodeMetadataCacheOnDemand)) ||
        FAILED(decoder->GetFrame(0, &frame)) || FAILED(frame->GetSize(&w, &h)) || w != Width || h != Height ||
        FAILED(factory->CreateFormatConverter(&bgr)) ||
        FAILED(bgr->Initialize(frame.Get(), GUID_WICPixelFormat24bppBGR, WICBitmapDitherTypeNone, nullptr, 0,
                               WICBitmapPaletteTypeCustom))) return {};
    Image image{Bytes(Size)};
    if (FAILED(bgr->CopyPixels(nullptr, Stride, Size, image.bgr.data())) || !image.exposed()) return {};
    return image;
}

inline std::string pack(const Image& image) {
    const Bytes bytes = encode(image);
    DWORD length = 0;
    constexpr DWORD flags = CRYPT_STRING_BASE64 | CRYPT_STRING_NOCRLF;
    if (bytes.empty() || !CryptBinaryToStringA(bytes.data(), DWORD(bytes.size()), flags, nullptr, &length) ||
        length + 3 > Part * MaxParts) return {};
    std::string result(length, '\0');
    if (!CryptBinaryToStringA(bytes.data(), DWORD(bytes.size()), flags, result.data(), &length)) return {};
    result.resize(length);
    return "J1:" + result;
}

inline Image unpack(const std::string& text) {
    if (text.size() < 7 || text.size() > Part * MaxParts || text.compare(0, 3, "J1:") ||
        (text.size() - 3) % 4 || text.find_first_not_of(
            "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=", 3) != std::string::npos) return {};
    DWORD length = DWORD(text.size());
    Bytes data(length);
    if (!CryptStringToBinaryA(text.c_str() + 3, DWORD(text.size() - 3), CRYPT_STRING_BASE64 | CRYPT_STRING_STRICT,
                              data.data(), &length, nullptr, nullptr)) return {};
    data.resize(length);
    return decode(data);
}

// Write the short records in order and verify each transaction. Restore the last valid
// version if signing fails, including a character who had no photo at all.
template<class Store> std::string read(Store& store) {
    const int count = store.count();
    if (count <= 0 || count > int(MaxParts)) return {};
    std::string data;
    for (int i = 0; i < count; ++i) {
        const auto part = store.get(i);
        if (part.empty() || part.size() > Part || (i + 1 < count && part.size() != Part)) return {};
        data += part;
    }
    return data;
}

template<class Store> bool replace(Store& store, const std::string& data) {
    if (data.size() > Part * MaxParts || !store.clear()) return false;
    for (size_t at = 0; at < data.size(); at += Part)
        if (!store.put(int(at / Part), data.substr(at, Part))) return false;
    return read(store) == data;
}

template<class Store> bool sign(Store& store, const std::string& data) {
    if (data.empty() || data.size() > Part * MaxParts) return false;
    const auto old = read(store);
    if ((old.empty() && store.count() != 0) || (!old.empty() && !unpack(old).valid())) return false;
    if (old == data || replace(store, data)) return true;
    replace(store, old);
    return false;
}
}
