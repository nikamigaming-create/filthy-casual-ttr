// Ink on an in-memory copy of the license stock. A memory DC rasterizes text only.
// No window, display surface, desktop capture or font installation is used.
#pragma once
#include "photo.hpp"
#include <array>
#include <cstring>

#pragma comment(lib, "gdi32.lib")

namespace license_photo {
constexpr unsigned CardWidth = 1536;
constexpr unsigned CardHeight = 1024;
constexpr unsigned CardPitch = CardWidth * 4;
constexpr unsigned CardBytes = CardPitch * CardHeight;

// The engine rounds some DDS dimensions up to powers of two. Keep the record
// independent of that hardware choice and paint each GPU mip in its own extent.
struct Sample {
    UINT a, b, fraction;
};

inline Sample sample(UINT position, UINT source, UINT destination) {
    const int mid = int((2 * position + 1) * source * 128 / destination) - 128;
    const UINT index = UINT(std::clamp(mid, 0, int(source - 1) * 256));
    return {index >> 8, std::min((index >> 8) + 1, source - 1), index & 255};
}

inline Bytes resized(const BYTE* pixels, UINT width, UINT height, UINT w, UINT h) {
    if (!pixels || !width || !height || !w || !h || width > 2048 || height > 1024 || w > 2048 || h > 1024)
        return {};
    std::vector<Sample> cols;
    cols.reserve(w);
    for (UINT x = 0; x < w; ++x) cols.push_back(sample(x, width, w));
    Bytes out(w * h * 4);
    BYTE* dst = out.data();
    for (UINT y = 0; y < h; ++y) {
        const Sample row = sample(y, height, h);
        const BYTE* first = pixels + row.a * width * 4;
        const BYTE* second = pixels + row.b * width * 4;
        for (auto col : cols) {
            for (UINT i = 0; i < 4; ++i) {
                const UINT a = col.a * 4 + i, b = col.b * 4 + i;
                const UINT upper = first[a] * (256 - col.fraction) + first[b] * col.fraction;
                const UINT lower = second[a] * (256 - col.fraction) + second[b] * col.fraction;
                *dst++ = BYTE((upper * (256 - row.fraction) + lower * row.fraction + 32768) >> 16);
            }
        }
    }
    return out;
}

struct Details {
    std::string driver;
    std::array<int, 7> scores{};

    bool complete() const {
        if (driver.empty() || driver.size() > 128) return false;
        for (auto score : scores) if (score < 1 || score > 10) return false;
        return true;
    }
};

namespace ink {
class Mask {
    HDC dc = nullptr;
    HBITMAP bitmap = nullptr;
    HGDIOBJ previous = nullptr;
    BYTE* pixels = nullptr;

    bool line(const std::string& text, int x, int y, int width, int height, bool centered) {
        RECT bounds{x, y, x + width, y + height};
        // Keep the full signed name. Reduce height first, then condense exceptionally long lines.
        int size = height;
        int advance = 0;
        for (int attempt = 0; attempt < 3; ++attempt) {
            HFONT font = CreateFontA(-size, advance, 0, 0, FW_BOLD, FALSE, FALSE, FALSE, ANSI_CHARSET,
                                     OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY,
                                     DEFAULT_PITCH | FF_SWISS, "Arial");
            if (!font) return false;
            HGDIOBJ old = SelectObject(dc, font);
            SIZE actual{};
            const bool measured = old && GetTextExtentPoint32A(dc, text.c_str(), int(text.size()), &actual);
            const bool fits = measured && actual.cx <= width;
            const int dx = centered ? (width - actual.cx) / 2 : 0;
            const int dy = (height - actual.cy) / 2;
            const bool drawn = fits && ExtTextOutA(dc, x + dx, y + dy, ETO_CLIPPED, &bounds, text.c_str(),
                                                   UINT(text.size()), nullptr);
            if (old) SelectObject(dc, old);
            DeleteObject(font);
            if (!measured || fits) return drawn;
            if (attempt == 0) size = std::max(18, int(size * width / actual.cx) - 1);
            else advance = std::max(1, int(size * width / actual.cx / 3));
        }
        return false;
    }

public:
    Mask() = default;
    Mask(const Mask&) = delete;
    Mask& operator=(const Mask&) = delete;
    ~Mask() {
        if (previous) SelectObject(dc, previous);
        if (bitmap) DeleteObject(bitmap);
        if (dc) DeleteDC(dc);
    }

    bool draw(const Details& what) {
        BITMAPINFO description{};
        auto& header = description.bmiHeader;
        header.biSize = sizeof(header);
        header.biWidth = CardWidth;
        header.biHeight = -LONG(CardHeight);
        header.biPlanes = 1;
        header.biBitCount = 32;
        header.biCompression = BI_RGB;
        dc = CreateCompatibleDC(nullptr);
        if (!dc) return false;
        void* bits = nullptr;
        bitmap = CreateDIBSection(dc, &description, DIB_RGB_COLORS, &bits, nullptr, 0);
        if (!bitmap || !bits || !(previous = SelectObject(dc, bitmap))) return false;
        pixels = static_cast<BYTE*>(bits);
        std::memset(pixels, 0, CardBytes);
        SetTextColor(dc, RGB(255, 255, 255));
        SetBkMode(dc, TRANSPARENT);
        if (!line(what.driver, 515, 295, 685, 66, false) ||
            !line("ISSUED BY ROBCO    /    LONG HAUL", 314, 882, 886, 43, false)) return false;
        constexpr int centers[] = {556, 704, 847, 991, 1134, 1277, 1422};
        for (size_t i = 0; i < what.scores.size(); ++i)
            if (!line(std::to_string(what.scores[i]), centers[i] - 52, 751, 104, 66, true)) return false;
        return GdiFlush() != FALSE;
    }

    void apply(Bytes& card, UINT w, UINT h) const {
        constexpr unsigned colour[] = {45, 51, 24}; // blue, green, red
        Bytes scaled;
        if (w != CardWidth || h != CardHeight) scaled = resized(pixels, CardWidth, CardHeight, w, h);
        const BYTE* mask = scaled.empty() ? pixels : scaled.data();
        for (size_t p = 0; p < card.size(); p += 4) {
            const unsigned alpha = mask[p + 1];
            if (!alpha) continue;
            for (unsigned k = 0; k < 3; ++k)
                card[p + k] = BYTE((colour[k] * alpha + card[p + k] * (255 - alpha) + 127) / 255);
        }
    }
};
}

inline Bytes printed(const Bytes& stock, const Details& details, UINT w = CardWidth, UINT h = CardHeight) {
    if ((w != CardWidth && w != 2048) || h != CardHeight ||
        stock.size() != w * h * 4 || !details.complete()) return {};
    ink::Mask mask;
    if (!mask.draw(details)) return {};
    Bytes card = stock;
    mask.apply(card, w, h);
    return card;
}
}
