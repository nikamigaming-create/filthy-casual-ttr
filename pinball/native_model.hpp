// Models of the game: reading them, copying them, moving them, and lighting them so that they stand well under the glass.
#pragma once
#include "../scene_adapter.hpp"
#include "model_data.hpp"
#include <cmath>
#include <cstring>
#include <vector>

namespace pinball {
using scene::Transform;
constexpr float Units = model::UnitsPerMetre;

// Turned around x, then around z, in radians. ``at`` in metres on the table.
inline Transform placed(scene::Vec at, float aroundZ = 0, float aroundX = 0, float scale = 1) {
    const float c = std::cos(aroundZ), s = std::sin(aroundZ), k = std::cos(aroundX), h = std::sin(aroundX);
    Transform t{};
    t.r[0][0] = c, t.r[0][1] = -s * k, t.r[0][2] = s * h;
    t.r[1][0] = s, t.r[1][1] = c * k, t.r[1][2] = -c * h;
    t.r[2][1] = h, t.r[2][2] = k;
    t.p = at * Units, t.scale = scale;
    return t;
}
// Rolled around the line that leads away from the player, as a door that rolls aside.
inline Transform rolled(scene::Vec at, float around, float scale = 1) {
    const float c = std::cos(around), s = std::sin(around);
    Transform t{};
    t.r[0][0] = c, t.r[0][2] = s, t.r[1][1] = 1, t.r[2][0] = -s, t.r[2][2] = c;
    t.p = at * Units, t.scale = scale;
    return t;
}

namespace native {
// The game reads the model from the player's files as for any object. The model stays its own; we use copies.
inline void* model(const char* path) {
    const auto loader = *reinterpret_cast<void**>(0x11C3B3C);
    if (!loader) return nullptr;
    return reinterpret_cast<void*(__thiscall*)(void*, const char*, unsigned, bool, unsigned, bool, bool)>(0x447080)(loader, path, 0, true, 0, false, true);
}
inline void* copyOf(void* model) { return reinterpret_cast<void*(__fastcall*)(void*, int)>(0xA5D680)(model, 0); }
inline void* copyOfModel(const char* path) {
    void* const original = model(path);
    return original ? copyOf(original) : nullptr;
}
// Calls ``visit`` with a node and with everything below it.
template <typename Visit> void everything(void* node, const Visit& visit) {
    if (!node) return;
    visit(node);
    if (!reinterpret_cast<void*(__thiscall*)(void*)>(scene::field<void**>(node, 0)[3])(node)) return;      // no children
    void** const children = scene::field<void**>(node, 0xA0);
    for (unsigned k = 0; k < scene::field<unsigned short>(node, 0xA6); ++k) everything(children[k], visit);
}
// Things that can be carried around have a body in the world of physics, which would pull them off the table.
inline void withoutBody(void* node) {
    auto& body = scene::field<void*>(node, 0x1C);
    scene::release(body);
    body = nullptr;
}
inline void moveChildren(void* from, void* to) {
    std::vector<void*> children;
    void** const all = scene::field<void**>(from, 0xA0);
    for (unsigned k = 0; k < scene::field<unsigned short>(from, 0xA6); ++k)
        if (all[k]) children.push_back(all[k]);
    for (void* const child : children) scene::moveParent(child, to);
}
// Every shape keeps the lamps that shine on it. The game fills that in for what it loads itself. For what we hang in
// later, these two calls do it: the first hands the properties down, the second prepares the shapes for the lamps.
inline void handDownProperties(void* node) { reinterpret_cast<void(__thiscall*)(void*)>(0xA5A040)(node); }
inline void meetTheLamps(void* node) {
    handDownProperties(node);
    reinterpret_cast<void(__cdecl*)(void*, int, int, int)>(0xB57BD0)(node, 0, 0, 0);
}
// A miniature under the glass is lit by the table all around it, and not only by the lamps of the room. Its shapes get a
// material of their own for that: copies of a model share theirs with everything else in the game.
constexpr float MiniatureGlow = .5f;
// Traced rays carry the glow of the table from one thing to the next. The game's own renderer cannot, so the table is made
// to glow enough without. With rays that would be far too much. This is the share that is right.
constexpr float GlowUnderRays = .45f;
inline float glowShare = 1;
// Some models bring a picture of what glows on them, such as windows, and stay black everywhere else. Under the glass
// their ordinary picture takes its place. Every copy of a model has lists of its own, and the game frees them with it.
inline bool glowAsPainted(void* shader) {
    constexpr unsigned WithLamps = 0x10AE0D0, Count = 0xA8, Painted = 0xAC, Glowing = 0xB4;
    if (!shader || scene::field<unsigned>(shader, 0) != WithLamps) return false;
    void** const painted = scene::field<void**>(shader, Painted);
    void** const glowing = scene::field<void**>(shader, Glowing);
    if (!painted || !glowing || !painted[0] || !glowing[0]) return false;
    for (unsigned k = 0; k < scene::field<unsigned short>(shader, Count); ++k) {
        scene::retain(painted[k]);
        scene::release(glowing[k]);
        glowing[k] = painted[k];
    }
    return true;
}
inline bool isShape(void* node) { return reinterpret_cast<void*(__thiscall*)(void*)>(scene::field<void**>(node, 0)[6])(node) != nullptr; }
// Gives a shape a material of its own that shines like this, and is otherwise like the one it had.
inline void glow(void* shape, scene::Vec colour, float strength) {
    constexpr unsigned Specular = 0x1C, Emissive = 0x28, Shine = 0x38, Strength = 0x40;
    void* const own = reinterpret_cast<void*(__cdecl*)()>(0xA756D0)();
    if (!own) return;
    auto& material = scene::field<void*>(shape, 0xA4);
    if (material) std::memcpy(static_cast<char*>(own) + Specular, static_cast<char*>(material) + Specular, Emissive - Specular), std::memcpy(static_cast<char*>(own) + Shine, static_cast<char*>(material) + Shine, 8);
    scene::field<scene::Vec>(own, Emissive) = colour;
    scene::field<float>(own, Strength) = strength;
    scene::retain(own);
    scene::release(material);
    material = own;
}
// ``glows``: whether its second picture is one of what glows. On skin and clothes it says how the light goes through.
inline void litByTable(void* shape, bool glows) {
    if (!isShape(shape)) return;
    const bool replaced = glows && glowAsPainted(scene::field<void*>(shape, 0xA8));
    void* const material = scene::field<void*>(shape, 0xA4);
    const bool shinesByItself = !replaced && material && scene::field<float>(material, 0x28) * scene::field<float>(material, 0x40) > MiniatureGlow;
    if (!shinesByItself) glow(shape, scene::Vec{MiniatureGlow, MiniatureGlow, MiniatureGlow} * glowShare, 1);
    else if (glowShare != 1) glow(shape, scene::field<scene::Vec>(material, 0x28) * glowShare, scene::field<float>(material, 0x40));
}
// A person's skin is drawn with pictures of that person's face and race, which only somebody alive brings along. Small
// people have none and would shine violet. Without this mark their skin is drawn like everything else. Says whether it was skin.
inline bool plainSkin(void* shape) {
    if (!isShape(shape)) return false;
    constexpr unsigned WithLamps = 0x10AE0D0, Kind = 0x1C, Marks = 0x20, Skinned = 0x2, OfAFace = 0x400, Tested = 0x80000000;
    constexpr int Ordinary = 1, Skin = 14;
    void* const shader = scene::field<void*>(shape, 0xA8);
    if (!shader || scene::field<unsigned>(shader, 0) != WithLamps) return false;
    auto& marks = scene::field<unsigned>(shader, Marks);
    constexpr unsigned Expected = Skinned | OfAFace | Tested;
    if ((marks & Expected) != Expected) return false;
    marks &= ~OfAFace;
    if (scene::field<int>(shader, Kind) == Skin) scene::field<int>(shader, Kind) = Ordinary;
    return true;
}
inline void hide(void* node, bool hidden) {
    if (!node) return;
    auto& flags = scene::field<unsigned>(node, 0x30);
    flags = hidden ? flags | 1u : flags & ~1u;
}
// A body's skin has pieces that only show where a limb was lost. Their numbers begin at 100. Each has a switch.
inline void hideWounds(void* node) {
    if (!isShape(node)) return;
    void* const skin = scene::field<void*>(node, 0xBC);
    void* const batches = skin ? scene::field<void*>(skin, 0xC) : nullptr;
    if (!batches || scene::field<unsigned>(batches, 0) != 0x109E47C) return;
    struct Piece { bool shown, starts; unsigned short number; };
    const unsigned count = scene::field<unsigned>(skin, 0x34);
    const auto pieces = scene::field<Piece*>(skin, 0x38);
    if (!count || count > 64 || count != scene::field<unsigned>(batches, 8) || !pieces) return;
    for (unsigned k = 0; k < count; ++k)
        if (pieces[k].number >= 100 && pieces[k].number < 1000) pieces[k].shown = false;
}
inline void move(void* node, const Transform& to) {
    if (!node) return;
    scene::local(node) = to;
    scene::update(node);
}
}
}
