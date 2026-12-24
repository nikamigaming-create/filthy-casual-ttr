#pragma once
#include <windows.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
#include "classic_view.hpp"

// Our own drawing of an older Pip-Boy: a worn metal face, round buttons and a green tube. No game art is used.
namespace classic {
inline void box(HDC dc, int l, int t, int r, int b, COLORREF c) {
    const RECT area{l, t, r, b};
    const auto brush = CreateSolidBrush(c);
    FillRect(dc, &area, brush);
    DeleteObject(brush);
}
inline void word(HDC dc, const char* text, int l, int t, int r, int size, COLORREF c, UINT align = DT_LEFT, const char* face = "Consolas") {
    const auto font = CreateFontA(-size, 0, 0, 0, FW_BOLD, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
        CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY, FIXED_PITCH | FF_MODERN, face);
    const auto old = SelectObject(dc, font);
    SetTextColor(dc, c);
    SetBkMode(dc, TRANSPARENT);
    RECT area{l, t, r, t + size + 8};
    DrawTextA(dc, text, -1, &area, align | DT_SINGLELINE | DT_END_ELLIPSIS | DT_NOPREFIX);
    SelectObject(dc, old);
    DeleteObject(font);
}
inline void disc(HDC dc, int x, int y, int r, COLORREF fill, COLORREF edge) {
    const auto pen = CreatePen(PS_SOLID, 2, edge);
    const auto brush = CreateSolidBrush(fill);
    const auto oldPen = SelectObject(dc, pen), oldBrush = SelectObject(dc, brush);
    Ellipse(dc, x - r, y - r, x + r, y + r);
    SelectObject(dc, oldPen);
    SelectObject(dc, oldBrush);
    DeleteObject(pen);
    DeleteObject(brush);
}
// Painted metal: long scratches and grain that never change, so nothing crawls.
inline void metal(HDC dc, int width, int height) {
    static std::vector<uint32_t> face;
    if (face.empty()) {
        face.resize(size_t(width) * height);
        uint32_t seed = 2077;
        const auto next = [&] { seed = seed * 1664525u + 1013904223u; return int(seed >> 24); };
        std::vector<int> streak(height);
        for (auto& s : streak) s = next() % 11 - 5;
        for (int y = 0; y < height; ++y) for (int x = 0; x < width; ++x) {
            const int rust = int(9 * std::sin(x * .021 + 2 * std::sin(y * .017)) + 7 * std::sin(y * .043 + x * .006));
            const int g = streak[y] + next() % 9 - 4 + (y < 6 ? 26 : y > height - 7 ? -26 : 0) + (x < 6 ? 18 : x > width - 7 ? -22 : 0);
            const auto tone = [&](int c) { return uint32_t(std::clamp(c + g, 0, 255)); };
            face[size_t(y) * width + x] = tone(84 + rust) << 16 | tone(76 + rust / 3) << 8 | tone(58 - rust / 2);
        }
    }
    BITMAPINFO info{};
    info.bmiHeader = {sizeof(BITMAPINFOHEADER), width, -height, 1, 32, BI_RGB};
    SetDIBitsToDevice(dc, 0, 0, width, height, 0, 0, 0, height, face.data(), &info, DIB_RGB_COLORS);
}
constexpr COLORREF Bright = RGB(74, 255, 60), Plain = RGB(42, 188, 38), Dim = RGB(18, 92, 20), Tube = RGB(3, 20, 6);
constexpr int Left = 134, Top = 18, Right = 496, Bottom = 376;

inline void automap(HDC dc, const View& v, int l, int t, int size) {
    static std::vector<uint32_t> dots(200 * 200);
    constexpr uint32_t ink[]{0x031406, 0x146414, 0x3CF83C, 0xF0D040};
    for (int i = 0; i < 40000; ++i) dots[i] = ink[v.map[i] & 3];
    BITMAPINFO info{};
    info.bmiHeader = {sizeof(BITMAPINFOHEADER), 200, -200, 1, 32, BI_RGB};
    // The old maps count their columns from the right.
    SetStretchBltMode(dc, COLORONCOLOR);
    StretchDIBits(dc, l + size - 1, t, -size, size, 0, 0, 200, 200, dots.data(), &info, DIB_RGB_COLORS, SRCCOPY);
    if (v.tileX < 0) return;
    const int x = l + size - v.tileX * size / 200, y = t + v.tileY * size / 200;
    const auto pen = CreatePen(PS_SOLID, 3, RGB(255, 70, 40));
    const auto old = SelectObject(dc, pen);
    MoveToEx(dc, x - 7, y, nullptr); LineTo(dc, x + 8, y);
    MoveToEx(dc, x, y - 7, nullptr); LineTo(dc, x, y + 8);
    SelectObject(dc, old);
    DeleteObject(pen);
}

inline void page(HDC dc, const View& v, int width, int height) {
    metal(dc, width, height);
    // Clock and calendar window.
    box(dc, 10, 14, 124, 74, RGB(26, 22, 16));
    box(dc, 13, 17, 121, 71, RGB(20, 9, 3));
    word(dc, v.clock, 13, 18, 121, 30, RGB(255, 150, 40), DT_CENTER);
    word(dc, v.date, 13, 51, 121, 14, RGB(214, 112, 30), DT_CENTER);
    constexpr const char* names[]{"STATUS", "AUTOMAPS", "ARCHIVES", "ALARM"};
    for (int i = 0; i < Pages; ++i) {
        const int y = 104 + i * 53;
        const bool on = i == v.page;
        disc(dc, 27, y, 14, RGB(38, 32, 24), RGB(24, 20, 14));
        disc(dc, 27, y - (on ? 0 : 2), 11, on ? RGB(255, 78, 34) : RGB(126, 30, 18), on ? RGB(255, 176, 96) : RGB(70, 20, 12));
        box(dc, 46, y - 13, 126, y + 13, RGB(33, 29, 21));
        word(dc, names[i], 46, y - 11, 126, 15, on ? RGB(255, 214, 120) : RGB(170, 150, 104), DT_CENTER);
    }
    box(dc, 10, 318, 126, 372, RGB(120, 100, 52));
    box(dc, 13, 321, 123, 369, RGB(46, 38, 24));
    word(dc, "PIP-BOY", 13, 322, 123, 20, RGB(232, 200, 112), DT_CENTER);
    word(dc, "2000", 13, 343, 123, 20, RGB(232, 200, 112), DT_CENTER);
    for (const auto& p : {POINT{8, 8}, POINT{504, 8}, POINT{8, height - 9}, POINT{504, height - 9}}) disc(dc, p.x, p.y, 4, RGB(140, 128, 98), RGB(40, 34, 24));
    // The tube.
    box(dc, Left - 6, Top - 6, Right + 6, Bottom + 6, RGB(24, 20, 14));
    box(dc, Left, Top, Right, Bottom, Tube);
    const int l = Left + 12, r = Right - 10;
    word(dc, v.title, l, Top + 6, r, 22, Bright);
    box(dc, l, Top + 36, r, Top + 38, Dim);
    const bool map = v.page == Automaps && v.map;
    if (map) {
        automap(dc, v, l + 28, Top + 42, 284);
    } else {
        constexpr int shown = 8;
        for (int i = v.first; i < std::min(v.first + shown, v.count); ++i) {
            const int y = Top + 45 + (i - v.first) * 31;
            const bool on = i == v.selected && v.page != Archives;
            if (on) box(dc, l - 5, y - 1, r + 3, y + 28, RGB(8, 52, 12));
            word(dc, v.rows[i].label, l, y, *v.rows[i].value ? r - 104 : r, 21, on ? Bright : Plain);
            word(dc, v.rows[i].value, r - 112, y, r, 19, on ? Bright : Plain, DT_RIGHT);
        }
        if (v.count > shown) {
            const int track = 8 * 31, thumb = std::max(24, track * shown / v.count);
            box(dc, r + 5, Top + 45 + (track - thumb) * v.first / std::max(1, v.count - shown), r + 8, Top + 45 + (track - thumb) * v.first / std::max(1, v.count - shown) + thumb, Plain);
        }
    }
    box(dc, l, Bottom - 30, r, Bottom - 28, Dim);
    word(dc, v.note, l, Bottom - 26, r, 16, v.working ? RGB(255, 208, 64) : Plain);
    // Scan lines of the tube.
    const auto line = CreatePen(PS_SOLID, 1, RGB(2, 13, 4));
    const auto old = SelectObject(dc, line);
    const int mode = SetROP2(dc, R2_MASKPEN);
    const auto soft = CreatePen(PS_SOLID, 1, RGB(191, 191, 191));
    SelectObject(dc, soft);
    for (int y = Top; y < Bottom; y += 3) { MoveToEx(dc, Left, y, nullptr); LineTo(dc, Right, y); }
    SetROP2(dc, mode);
    SelectObject(dc, old);
    DeleteObject(line);
    DeleteObject(soft);
}
}
