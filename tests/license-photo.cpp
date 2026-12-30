// Tests with generated colour gradients. No game assets, window, device or save required.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include "../license-photo/photo_adapter.hpp"
#include <cstdio>
#include <cstdlib>

namespace {
using namespace license_photo;

void check(bool ok, const char* what) {
    if (ok) return;
    std::fprintf(stderr, "FAILED %s\n", what);
    std::exit(1);
}

struct Store {
    std::vector<std::string> chunks;
    int failOnce = -1;
    int count() const { return int(chunks.size()); }
    bool clear() { chunks.clear(); return true; }
    std::string get(int k) const { return chunks.at(k); }
    bool put(int k, const std::string& value) {
        if (k == failOnce) {
            failOnce = -1;
            return false;
        }
        if (k != count() || value.empty() || value.size() > Part) return false;
        chunks.push_back(value);
        return true;
    }
};

Image gradient(unsigned channel) {
    Image image{Bytes(Size)};
    for (UINT y = 0; y < Height; ++y)
        for (UINT x = 0; x < Width; ++x) {
            const UINT start = y * Stride + x * 3;
            image.bgr[start + channel] = BYTE(x * 2);
            image.bgr[start + (channel + 1) % 3] = BYTE(y);
            image.bgr[start + (channel + 2) % 3] = BYTE((x + y) / 2);
        }
    return image;
}

void archive() {
    const auto source = gradient(0);
    const auto data = pack(source);
    const auto other = pack(gradient(2));
    const auto decoded = unpack(data);
    check(source.exposed() && decoded.exposed() && data != other, "separate portraits");
    unsigned distance = 0;
    for (size_t k = 0; k < Size; ++k)
        distance += unsigned(std::abs(int(source.bgr[k]) - decoded.bgr[k]));
    check(distance < 4 * Size, "JPEG round trip");
    check(pack(Image{Bytes(Size)}).empty(), "empty capture");
    check(pack(Image{Bytes(Size, 128)}).empty(), "flat transition");
    check(!unpack("J1:AAAA").valid(), "not a JPEG");
    check(!unpack(data.substr(0, data.size() - 4)).valid(), "truncated record");
    check(!unpack("J2:" + data.substr(3)).valid(), "wrong version");
    check(!unpack(std::string(Part * MaxParts + 1, 'a')).valid(), "oversized record");

    Store first, second;
    check(sign(first, data) && sign(second, other), "write two characters");
    check(first.count() > 1 && read(first) == data && read(second) == other, "separate co-saves");
    first.failOnce = 1;
    check(!sign(first, other) && read(first) == data, "failed edit keeps signed photo");
    check(sign(first, other) && read(first) == other, "deliberate correction");
    first.chunks.front()[1] = '2';
    check(!sign(first, data) && read(first)[1] == '2', "unknown version preserved");
    first.chunks.front().pop_back();
    check(read(first).empty() && !sign(first, data), "malformed old data is preserved");
    std::printf("JPEG text %u bytes. Mean error %.2f.\n", unsigned(data.size()), double(distance) / Size);
}

void paper() {
    const Bytes original(CardBytes, 226);
    const Details signedBy{"Alex Doe", {1, 10, 2, 3, 5, 6, 9}};
    const Bytes result = printed(original, signedBy);
    check(result.size() == CardBytes, "valid print stock");
    check(printed(Bytes(CardBytes-1), signedBy).empty(), "truncated stock");
    Details missing = signedBy;
    missing.scores[3] = 0;
    check(printed(original, missing).empty(), "all seven attributes required");
    missing = signedBy;
    missing.driver = "";
    check(printed(original, missing).empty(), "a signature is required");
    auto hasInk = [&](int x, int y, int w, int h) {
        for (int row = y; row < y + h; ++row)
            for (int column = x; column < x + w; ++column)
                if (result[row * CardPitch + column * 4] < 120) return true;
        return false;
    };
    check(hasInk(515, 295, 933, 66), "printed surname");
    check(hasInk(314, 882, 1120, 43), "issuer");
    for (int x : {556, 704, 847, 991, 1134, 1277, 1422})
        check(hasInk(x - 50, 751, 100, 66), "printed score");
    check(!hasInk(52, 327, 400, 500), "leave portrait area clear");
    check(!hasInk(1200, 295, 300, 66) && !hasInk(1200, 882, 300, 43), "preserve printed emblems");
    for (size_t i = 3; i < CardBytes; i += 4)
        check(original[i] == result[i], "preserve alpha");
    check(original == Bytes(CardBytes, 226), "stock remains unchanged");
    const Bytes large(2048 * 1024 * 4, 221);
    const auto expanded = printed(large, signedBy, 2048, 1024);
    check(expanded.size() == large.size() && expanded != large, "power-of-two print");
    for (size_t at = 3; at < expanded.size(); at += 4)
        check(expanded[at] == 221, "print expansion preserves original alpha");
    const auto enlarged = resized(large.data(), 128, 160, 128, 256);
    check(enlarged == Bytes(128 * 256 * 4, 221), "opaque photo expansion");
    const auto mip = resized(enlarged.data(), 128, 256, 64, 128);
    check(mip == Bytes(64 * 128 * 4, 221), "first mip");
    const Bytes tiny{0,0,0,255, 255,255,255,255, 0,0,0,255, 255,255,255,255};
    check(resized(tiny.data(), 2, 2, 1, 1) == Bytes{128,128,128,255}, "box-average mip");
    missing = signedBy;
    missing.driver = std::string(40, 'W');
    check(printed(original, missing).size() == CardBytes, "fit long name");

    check(native::ourPath("FCVault\\license_photo.dds"), "direct tile name");
    check(native::ourPath("data/textures/menus/FCVault/license_photo.dds"), "raw path");
    check(native::ourPath("textures/FCVault/IDPhoto.dds", "fcvault\\idphoto.dds"), "decal name");
    check(!native::ourPath("textures/FCVault/IDPrint.dds", "fcvault\\idphoto.dds"), "separate surfaces");
    check(!native::ourPath("other/menus/FCVault/license_photo.dds"), "unknown asset root");
}

void screen() {
    const RECT face = native::crop(1280, 720);
    check(native::overlaps(face, 640, 360), "cursor over portrait");
    check(native::overlaps(face, float(face.left - 8), 360), "cursor at portrait boundary");
    check(!native::overlaps(face, 1100, 360) && !native::overlaps(face, 600, 620), "leave controls alone");
    check(face.left <= 459 && face.right >= 670 && face.top <= 200 && face.bottom >= 406, "measured face inside crop");
    for (UINT w : {960, 1280, 1920, 2560}) {
        const auto r = native::crop(w, 720);
        check(r.top >= 0 && r.left >= 0 && r.right <= long(w) && r.bottom <= 720, "bounded crop");
    }
    check(native::ourPath("textures\\menus\\FCVault\\license_photo.dds"), "texture path");
    check(native::ourPath("menus/FCVault/license_photo.dds"), "relative UI path");
    check(!native::ourPath("menus/FCVault/license_photo.dds.2"), "refuse another image");
    check(!native::ourPath(nullptr), "missing path");

    const auto image = gradient(1);
    const int pitch = Width * 4 + 16;
    Bytes screen(Height * pitch, 37);
    D3DLOCKED_RECT rows{pitch, screen.data()};
    native::write(rows, image);
    for (UINT y = 0; y < Height; ++y) {
        for (UINT x = 0; x < Width; ++x) {
            const size_t out = y * pitch + x * 4;
            check(std::memcmp(screen.data() + out, image.bgr.data() + y * Stride + x * 3, 3) == 0 &&
                  screen[out + 3] == 255, "opaque BGR upload");
        }
        check(screen[y * pitch + Width * 4] == 37, "preserve row padding");
    }
    native::write(rows, {});
    for (UINT y = 0; y < Height; ++y)
        for (UINT x = 0; x < Width * 4; ++x) check(screen[y * pitch + x] == 0, "clear after close or load");
}
}

int main() {
    archive();
    screen();
    paper();
    std::puts("License photo: good");
}
