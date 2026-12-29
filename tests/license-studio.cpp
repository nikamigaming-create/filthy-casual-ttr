// Private studio tests. Use only synthetic pixels in this test process.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include "../license-photo/studio_eye.hpp"
#include <cstdlib>

namespace {
using namespace license_studio;

void check(bool result, const char* what) {
    if (result) return;
    std::fprintf(stderr, "FAILED %s\n", what);
    std::exit(1);
}

void regions() {
    for (auto text : {"", "128,160", "0,0,4,5,", "0,0,4,5x", " 0,0,4,5", "-1,0,4,5", "0,-1,4,5",
                      "0,0,128,161", "0,0,0,0", "1793,920,128,160", "1792,921,128,160",
                      "0,0,18446744073709551616,5", "0,0,4,4294967296"}) {
        check(!Region::parse(text).valid(), "invalid bounds or aspect");
    }
    check(!Region::parse(nullptr).valid(), "null bounds");
    check(Region::parse("0,0,864,1080").valid(), "full height");
    const Region r = Region::parse("1792,920,128,160");
    check(r.valid() && r.width == 128 && r.height == 160, "bottom right edge");
    check(!extract(nullptr, r).valid(), "null pixels");
    license_photo::Bytes pixels(EyePitch * EyeHeight);
    check(!extract(pixels.data(), {}).valid(), "empty region");
    auto* end = pixels.data() + pixels.size();
    end[-4] = 3;
    end[-3] = 97;
    end[-2] = 221;
    end[-1] = 158;
    auto full = extract(pixels.data(), r);
    const size_t last = license_photo::Size - 3;
    check(full.valid() && full.bgr[last] == 3 && full.bgr[last + 1] == 97 && full.bgr[last + 2] == 221,
          "BGRX channels at last pixel");
    for (int i = 0; i < 4; ++i) pixels[(i / 2) * EyePitch + (i % 2) * 4] = BYTE(i * 40);
    auto reduced = extract(pixels.data(), {0, 0, 256, 320});
    check(reduced.valid() && reduced.bgr[0] == 60, "bilinear average");
    auto enlarged = extract(pixels.data(), {1856, 1000, 64, 80});
    check(enlarged.valid() && enlarged.bgr[last] == 3, "enlarged at edge");
}

void progress() {
    const DWORD pid = GetCurrentProcessId();
    const Clock now{2100, 1000};
    const Header base{2, 0x53435631, 2, EyeWidth, EyeHeight, EyePitch, pid, 1, 1, 2010, 1000, 2, 2};
    Progress p;
    check(!p.eligible(base, pid, now), "outside an appearance session");
    p.reset({50, 1000});
    check(!p.eligible(base, pid + 1, now), "wrong process");
    check(!p.eligible(base, pid, {2100, 2000}), "wrong clock");
    check(!p.eligible(base, pid, {2009, 1000}), "future");
    check(!p.eligible(base, pid, {4010, 1000}), "stale");
    for (auto member : {&Header::sequence, &Header::magic, &Header::version, &Header::width,
                        &Header::height, &Header::stride, &Header::pid, &Header::mono, &Header::layers}) {
        Header bad = base;
        bad.*member = 0;
        check(!p.eligible(bad, pid, now), "missing header field");
    }
    Header bad = base;
    ++bad.sequence;
    check(!p.eligible(bad, pid, now), "writer active");
    check(!p.accept(base, bad, pid, now) && !p.primed(), "torn baseline");
    check(!p.accept(base, base, pid, now) && p.primed(), "first frame only primes");
    auto next = base;
    ++next.frame;
    ++next.ticks;
    check(!p.eligible(next, pid, now), "sequence must advance");
    next.sequence += 2;
    bad = next;
    --bad.frame;
    check(!p.eligible(bad, pid, now), "frame must advance");
    bad = next;
    --bad.ticks;
    check(!p.eligible(bad, pid, now), "clock must advance");
    bad = next;
    bad.sequence += 2;
    check(!p.accept(next, bad, pid, now), "sequence changed during copy");
    bad = next;
    ++bad.frame;
    check(!p.accept(next, bad, pid, now), "content changed under stable sequence");
    check(p.accept(next, next, pid, now), "fresh stable frame");
    check(!p.accept(next, next, pid, now), "no repeat");
    p.reset(now);
    check(!p.eligible(next, pid, now) && !p.primed(), "frame predates reopened menu");
}

// Exercise the real read-only mapping path. This new, page-backed test map
// uses only the test executable's own process number. Never join another map.
void synthetic() {
    const DWORD pid = GetCurrentProcessId();
    RightEye eye;
    check(!eye.configure("30,31,32,33"), "invalid configuration");
    check(eye.configure("100,200,128,160") && eye.selected(), "valid configuration");
    wchar_t name[96]{};
    swprintf_s(name, L"Local\\TTWVR_Seated_FinalEyes_%lu", pid);
    HANDLE handle = CreateFileMappingW(INVALID_HANDLE_VALUE, nullptr, PAGE_READWRITE, 0, Capacity, name);
    check(handle && GetLastError() != ERROR_ALREADY_EXISTS, "new local fixture only");
    auto* view = static_cast<BYTE*>(MapViewOfFile(handle, FILE_MAP_WRITE, 0, 0, Capacity));
    check(view != nullptr, "writable synthetic pixels");
    auto* pixels = view + sizeof(Header);
    for (UINT y = 0; y < 160; ++y) {
        for (UINT x = 0; x < 128; ++x) {
            auto* pixel = pixels + (200 + y) * EyePitch + (100 + x) * 4;
            pixel[0] = BYTE(x);
            pixel[1] = BYTE(y);
            pixel[2] = 201;
            pixel[3] = BYTE(x + y);
        }
    }
    auto publish = [view](DWORD owner, uint32_t seq, uint64_t frame) {
        Sleep(1);
        const auto now = Clock::now();
        Header h{seq, 0x53435631, 2, EyeWidth, EyeHeight, EyePitch, owner, 1,
                 frame, now.ticks, now.frequency, 2, 2};
        std::memcpy(view, &h, sizeof(h));
    };
    eye.begin();
    publish(pid + 1, 2, 1);
    check(!eye.capture().valid(), "wrong PID in local map");
    publish(pid, 4, 2);
    check(!eye.capture().valid(), "only own PID can prime");
    publish(pid, 6, 3);
    const auto shot = eye.capture();
    check(shot.exposed() && eye.frame() == 3 && shot.bgr[0] == 0 && shot.bgr[2] == 201 &&
          shot.bgr[license_photo::Size - 2] == 159, "fresh exact crop from mapping");
    check(!eye.capture().valid(), "frozen map");
    std::memset(pixels, 0, EyePitch * EyeHeight);
    publish(pid, 8, 4);
    check(!eye.capture().valid(), "black transition");
    eye.begin();
    check(!eye.capture().valid() && !eye.frame(), "new session clears old eye");
    UnmapViewOfFile(view);
    CloseHandle(handle);
    check(!eye.capture().valid(), "unpublished eye");
}
}

int main() {
    regions();
    progress();
    synthetic();
    std::puts("PASS studio rectangle, scaling, PID, stable sequence, freshness and mapped mono right eye");
}
