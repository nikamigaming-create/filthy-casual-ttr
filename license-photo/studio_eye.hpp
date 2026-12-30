// Read only the active simulator's own monoscopic right-eye feed.
// The layout is the v2 transport in xrsim/xrsim_compositor.cpp.
#pragma once
#ifndef FC_LICENSE_STUDIO
#error This adapter is private to the simulator build
#endif

#include "print.hpp"
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>

namespace license_studio {
using license_photo::Image;
constexpr UINT EyeWidth = 1920;
constexpr UINT EyeHeight = 1080;
constexpr UINT EyePitch = EyeWidth * 4;
constexpr UINT Capacity = 32 * 1024 * 1024;

struct Region {
    UINT left = 0, top = 0, width = 0, height = 0;

    bool valid() const {
        return width && height && width <= EyeWidth && height <= EyeHeight &&
               left <= EyeWidth - width && top <= EyeHeight - height && width * 5 == height * 4;
    }

    static Region parse(const char* text) {
        if (!text) return {};
        UINT parts[4]{};
        for (int i = 0; i < 4; ++i) {
            if (*text < '0' || *text > '9') return {};
            do {
                parts[i] = parts[i] * 10 + UINT(*text++ - '0');
                if (parts[i] > EyeWidth) return {};
            } while (*text >= '0' && *text <= '9');
            if (*text++ != (i < 3 ? ',' : '\0')) return {};
        }
        Region r{parts[0], parts[1], parts[2], parts[3]};
        return r.valid() ? r : Region{};
    }
};

struct Header {
    uint32_t sequence, magic, version, width, height, stride, pid, mono;
    uint64_t frame, ticks, frequency;
    uint32_t layers, projections;
};
static_assert(sizeof(Header) == 64);
static_assert(sizeof(Header) + EyePitch * EyeHeight < Capacity);

struct Clock {
    uint64_t ticks = 0, frequency = 0;
    static Clock now() {
        LARGE_INTEGER at{}, hz{};
        if (!QueryPerformanceCounter(&at) || !QueryPerformanceFrequency(&hz)) return {};
        return {uint64_t(at.QuadPart), uint64_t(hz.QuadPart)};
    }
};

// Each appearance session needs a new baseline. New samples must follow it
// in all three counters. Never treat an exposed but frozen buffer as a photo.
class Progress {
    uint64_t opened = 0;
    Header last{};

public:
    void reset(Clock start) {
        opened = start.ticks;
        last = {};
    }

    bool eligible(const Header& h, DWORD pid, Clock now) const {
        return opened && pid && h.pid == pid && h.magic == 0x53435631 && h.version == 2 &&
               h.mono == 1 && h.width == EyeWidth && h.height == EyeHeight && h.stride == EyePitch &&
               h.layers && !(h.sequence & 1u) && h.sequence > last.sequence && h.frame > last.frame &&
               h.ticks > opened && h.ticks > last.ticks && h.frequency && h.frequency == now.frequency &&
               now.ticks >= h.ticks && (now.ticks - h.ticks) / now.frequency < 2;
    }

    bool accept(const Header& before, const Header& after, DWORD pid, Clock now) {
        if (std::memcmp(&before, &after, sizeof(before)) || !eligible(after, pid, now)) return false;
        const bool advanced = last.frame != 0;
        last = after;
        return advanced;
    }
    bool primed() const { return last.frame != 0; }
};

// Sample only the requested pixels from the game's BGRX image. Preserve the
// measured framing, including the edges, without copying or saving the eye.
inline Image extract(const BYTE* pixels, Region r) {
    if (!pixels || !r.valid()) return {};
    Image image{license_photo::Bytes(license_photo::Size)};
    BYTE* target = image.bgr.data();
    std::array<license_photo::Sample, license_photo::Width> columns{};
    for (UINT x = 0; x < columns.size(); ++x)
        columns[x] = license_photo::sample(x, r.width, license_photo::Width);
    for (UINT y = 0; y < license_photo::Height; ++y) {
        const auto row = license_photo::sample(y, r.height, license_photo::Height);
        const BYTE* top = pixels + (r.top + row.a) * EyePitch + r.left * 4;
        const BYTE* bottom = pixels + (r.top + row.b) * EyePitch + r.left * 4;
        for (auto x : columns) {
            for (UINT c = 0; c < 3; ++c) {
                const UINT a = x.a * 4 + c, b = x.b * 4 + c;
                const UINT high = top[a] * (256 - x.fraction) + top[b] * x.fraction;
                const UINT low = bottom[a] * (256 - x.fraction) + bottom[b] * x.fraction;
                *target++ = BYTE((high * (256 - row.fraction) + low * row.fraction + 32768) >> 16);
            }
        }
    }
    return image;
}

class RightEye {
    Region bounds;
    Progress frames;
    uint64_t lastFrame = 0;

    static bool snapshot(const BYTE* view, Header& out) {
        const auto seq = reinterpret_cast<volatile const uint32_t*>(view);
        const uint32_t start = *seq;
        if (start & 1u) return false;
        MemoryBarrier();
        std::memcpy(&out, view, sizeof(out));
        MemoryBarrier();
        return *seq == start && out.sequence == start;
    }

    Image read(const BYTE* view, DWORD pid) {
        Header first{}, second{};
        if (!snapshot(view, first) || !frames.eligible(first, pid, Clock::now())) return {};
        Image result;
        if (frames.primed()) result = extract(view + sizeof(Header), bounds);
        MemoryBarrier();
        if (!snapshot(view, second) || !frames.accept(first, second, pid, Clock::now())) return {};
        if (!result.exposed()) return {};
        lastFrame = first.frame;
        return result;
    }

public:
    bool configure(const char* text) {
        bounds = Region::parse(text);
        return bounds.valid();
    }

    bool configure() {
        char text[64]{};
        SetLastError(ERROR_SUCCESS);
        const DWORD count = GetEnvironmentVariableA("FC_STUDIO_FACE_RECT", text, DWORD(sizeof(text)));
        if (!count && GetLastError() == ERROR_ENVVAR_NOT_FOUND) return true;
        if (!count || count >= sizeof(text)) return false;
        return configure(text);
    }

    bool selected() const { return bounds.valid(); }
    uint64_t frame() const { return lastFrame; }
    void begin() {
        frames.reset(Clock::now());
        lastFrame = 0;
    }

    Image capture() {
        if (!selected()) return {};
        const DWORD pid = GetCurrentProcessId();
        wchar_t name[96]{};
        if (swprintf_s(name, L"Local\\TTWVR_Seated_FinalEyes_%lu", pid) < 0) return {};
        const HANDLE mapping = OpenFileMappingW(FILE_MAP_READ, FALSE, name);
        if (!mapping) return {};
        const auto view = static_cast<const BYTE*>(MapViewOfFile(mapping, FILE_MAP_READ, 0, 0, Capacity));
        CloseHandle(mapping);
        if (!view) return {};
        const auto unmap = [](const BYTE* p) { UnmapViewOfFile(p); };
        std::unique_ptr<const BYTE, decltype(unmap)> guard(view, unmap);
        return read(view, pid);
    }
};
}
