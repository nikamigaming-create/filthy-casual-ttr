// Shows the machine's state on its model in the game: balls, flippers, targets, lamps, display and New Vegas's own miniatures.
#pragma once
#include "../scene_adapter.hpp"
#include "effects.hpp"
#include "game.hpp"
#include "model_data.hpp"
#include <string>
#include <unordered_map>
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

class TableView {
    void* root = nullptr;
    std::unordered_map<std::string, void*> nodes;
    struct Mover { void* node; Transform home; };
    std::unordered_map<std::string, Mover> movers;
    std::vector<std::vector<void*>> line, score;       // every place of the display with all its letters
    std::vector<int> lineShown, scoreShown;
    std::array<void*, LampCount> lamps{};
    std::array<float, PartCount> sunk{};
    float clock = 0;
    std::vector<void*> ownShapes;                      // of the table's own model, on its field
    void *witness = nullptr, *witnessMaterial = nullptr;
    scene::Vec fieldHome;
    bool shook = false;

    void gather(void* node, int depth = 0) {
        if (!node || depth > 12) return;
        nodes.emplace(scene::name(node), node);
        if (!reinterpret_cast<void*(__thiscall*)(void*)>(scene::field<void**>(node, 0)[3])(node)) return;
        const auto children = scene::field<void**>(node, 0xA0);
        for (unsigned k = 0; children && k < scene::field<unsigned short>(node, 0xA6); ++k) gather(children[k], depth + 1);
    }
    void* node(const std::string& name) const {
        const auto found = nodes.find(name);
        return found == nodes.end() ? nullptr : found->second;
    }
    static std::string numbered(const char* name, int number) {
        char text[32];
        snprintf(text, sizeof text, "%s%02d", name, number);
        return text;
    }
    std::vector<std::vector<void*>> cells(const char* name, int count) const {
        std::vector<std::vector<void*>> all;
        for (int k = 0; k < count; ++k) {
            auto& letters = all.emplace_back();
            for (int letter = 0; model::Letters[letter]; ++letter) letters.push_back(node(numbered(numbered(name, k).c_str(), letter)));
        }
        return all;
    }
    static void write(const std::string& text, std::vector<std::vector<void*>>& cells, std::vector<int>& shown) {
        for (std::size_t k = 0; k < cells.size(); ++k) {
            const char letter = k < text.size() ? text[k] : ' ';
            const char* const found = std::strchr(model::Letters, std::toupper(static_cast<unsigned char>(letter)));
            const int wanted = found && *found ? int(found - model::Letters) : 0;
            if (wanted == shown[k]) continue;
            native::hide(cells[k][std::size_t(shown[k])], true);
            native::hide(cells[k][std::size_t(wanted)], false);
            shown[k] = wanted;
        }
    }
    static std::string centred(const std::string& text, int width) { return std::string(std::size_t(std::max(0, (width - int(text.size())) / 2)), ' ') + text; }

    // The room's lamps shine on what hangs in the table's own nodes, but not into a model that keeps its own root.
    // So only what is under the root comes along.
    void hangMiniatures() {
        int number = 0;
        for (const auto& miniature : model::Miniatures) {
            void* const place = node(numbered("Miniature", number++));
            const auto copy = native::copyOfModel(miniature.path);
            if (!copy || !place) { missing.push_back(miniature.path); continue; }
            scene::retain(copy);
            native::everything(copy, native::withoutBody);
            native::moveChildren(copy, place);
            const Transform home = placed({miniature.x, miniature.y, miniature.z}, miniature.turn * Radians, 0, miniature.scale);
            native::move(place, home);
            if (*miniature.mover) movers[miniature.mover] = {place, home};
            scene::release(copy);
        }
    }

    void remember() {
        witness = nullptr;
        native::everything(node("Miniature00"), [this](void* shape) { if (!witness && native::isShape(shape)) witness = shape; });
        if (witness) witnessMaterial = scene::field<void*>(witness, 0xA4);
    }
    static void inTableLight(void* shape) { native::litByTable(shape, true); }

    // A thing of the game turns around the middle of its foot, wherever its model has its own zero.
    void moveMiniature(const char* name, scene::Vec by, float aroundX = 0, float aroundZ = 0, float scale = 1) {
        const auto found = movers.find(name);
        if (found == movers.end()) return;
        const Transform turn = placed({}, aroundZ, aroundX);
        Transform to = found->second.home;
        Transform out = to;
        for (int r = 0; r < 3; ++r)
            for (int c = 0; c < 3; ++c) {
                out.r[r][c] = 0;
                for (int k = 0; k < 3; ++k) out.r[r][c] += turn.r[r][k] * to.r[k][c];
            }
        out.p = to.p + by * Units, out.scale = to.scale * scale;
        native::move(found->second.node, out);
    }

    void showBalls(const Game& game) {
        for (int k = 0; k < model::ShownBalls; ++k) {
            const auto ballNode = node("Ball" + std::to_string(k));
            const bool known = k < MostBalls;
            const Ball ball = known ? game.table.balls[std::size_t(k)] : Ball{};
            const bool swallowed = ball.where == Where::Held && ball.holder != Zone::Vault;
            const bool seen = ball.where != Where::Gone && !swallowed;
            native::hide(ballNode, !seen);
            if (!seen) continue;
            const auto spot = game.table.place(ball);
            native::move(ballNode, placed({spot.x, spot.y, spot.z + data::BallRadius}));
        }
    }

    void showTargets(const Game& game, float seconds) {
        static constexpr std::pair<Part, const char*> targets[] = {{Part::Securitron1, "Securitron1"}, {Part::Securitron2, "Securitron2"}, {Part::Securitron3, "Securitron3"}};
        for (const auto& [part, name] : targets) {
            float& down = sunk[std::size_t(part)];
            const float wanted = game.table.there[std::size_t(part)] ? 0.f : 1.f;
            if (down == wanted) continue;
            down += std::clamp(wanted - down, -6 * seconds, 9 * seconds);
            Transform to = scene::local(node(name));
            to.p.z = -.042f * Units * down;
            native::move(node(name), to);
        }
    }

    void showDoor(const Game& game) {
        const float open = game.doorOpen, turn = -4.2f * open, sink = -.140f * std::max(0.f, open - .25f) / .75f;
        native::move(node("VaultDisc"), rolled({.3575f, 1.004f, .064f + sink}, turn));
        const auto found = movers.find("VaultDoor");
        if (found == movers.end()) return;
        // The gear turns around its own middle: what lies between its zero and that middle turns with it.
        const Transform& home = found->second.home;
        const scene::Vec middle = scene::Vec{.3575f, 1.006f, .064f} * Units;
        Transform to = rolled({}, turn, home.scale);
        to.p = middle + scene::rotate(to, home.p - middle) + scene::Vec{0, 0, sink * Units};
        native::move(found->second.node, to);
    }

    void showRocket(const Game& game) {
        const float t = game.rocketAt;
        const float up = t < .6f ? 0 : .55f * (t - .6f) * (t - .6f);
        const bool back = t > 5.5f;
        const float shiver = t > 0 && t < 2 ? .0008f * std::sin(clock * 90) : 0;
        if (back) moveMiniature("Rocket", {}, 0, 0, std::min(1.f, (t - 5.5f) / 1.2f));
        else moveMiniature("Rocket", {shiver, 0, up}, 0, 0, up > 2.2f ? .001f : 1);
    }

    void showMiniatures(const Game& game) {
        const float chewing = game.dinkyBites;
        moveMiniature("Dinky", {0, chewing > 0 ? -.012f : 0, 0}, chewing > 0 ? .22f + .12f * std::sin(clock * 16) : 0, 0);
        showRocket(game);
        for (int k = 0; k < 5; ++k) moveMiniature(("Mirror" + std::to_string(k + 1)).c_str(), {}, 0, .35f * std::sin(clock * .7f + float(k)));
        native::move(node("Mill"), placed({scene::local(node("Mill")).p.x / Units, scene::local(node("Mill")).p.y / Units, scene::local(node("Mill")).p.z / Units}, 0, game.millTurn));
    }

    void showLights(const Game& game) {
        for (int k = 0; k < LampCount; ++k) native::hide(lamps[std::size_t(k)], game.lamps[std::size_t(k)] < .3f);
        for (int k = 0; k < 3; ++k) native::hide(node("BumperGlow" + std::to_string(k + 1)), game.bumperGlow[std::size_t(k)] < .3f);
        for (int k = 0; k < 2; ++k) native::hide(node("SlingGlow" + std::to_string(k + 1)), game.slingGlow[k] < .3f);
        const bool odd = std::fmod(clock, .5f) < .25f;
        native::hide(node("Bulbs1"), odd), native::hide(node("Bulbs2"), !odd);
    }

    void showDisplay(const Game& game) {
        const int picture = int(game.picture);
        for (int k = 1; k < int(Picture::Count); ++k) native::hide(node("Screen" + std::to_string(k)), k != picture);
        native::hide(node("Score"), picture != 0);
        write(centred(game.line, model::LineCells), line, lineShown);
        char digits[24];
        snprintf(digits, sizeof digits, "%.0f", game.score);
        std::string text = digits;
        for (int k = int(text.size()) - 3; k > 0; k -= 3) text.insert(std::size_t(k), ",");
        write(centred(text, model::ScoreCells), score, scoreShown);
    }

public:
    std::vector<std::string> missing;                  // models that this game does not have

    ~TableView() { leave(); }
    bool ready() const { return root != nullptr; }
    bool isOther(void* model) const { return model != root; }
    void* field() const { return node("Field"); }
    void* part(const std::string& name) const { return node(name); }

    // The game builds the table's model when its room is entered and drops it when the player goes away.
    bool attach(void* model) {
        if (model == root) return false;
        leave();
        if (!model) return false;
        scene::retain(model);                          // so that a new one can never have the same address
        root = model;
        gather(root);
        line = cells("Line", model::LineCells), score = cells("Score", model::ScoreCells);
        lineShown.assign(line.size(), 0), scoreShown.assign(score.size(), 0);
        for (int k = 0; k < LampCount; ++k) lamps[std::size_t(k)] = node(numbered("Lamp", k));
        sunk.fill(0);
        fieldHome = scene::local(node("Field")).p;
        native::everything(node("Field"), [this](void* shape) { if (native::isShape(shape)) ownShapes.push_back(shape); });
        hangMiniatures();
        return true;
    }
    // Gives everything on the table its light. The people get theirs from Company.
    void light() {
        native::handDownProperties(node("Field"));
        if (native::glowShare != 1)
            for (void* const shape : ownShapes)
                if (void* const material = scene::field<void*>(shape, 0xA4)) native::glow(shape, scene::field<scene::Vec>(material, 0x28) * native::glowShare, scene::field<float>(material, 0x40));
        for (int k = 0; k < int(std::size(model::Miniatures)); ++k)
            if (void* const place = node(numbered("Miniature", k))) native::meetTheLamps(place), native::everything(place, inTableLight);
        remember();
    }
    // The game gives all shapes of a room their first looks once more when the room is complete. Then this light is gone.
    bool lostItsLight() const { return witness && scene::field<void*>(witness, 0xA4) != witnessMaterial; }
    void leave() {
        nodes.clear(), movers.clear(), line.clear(), score.clear(), missing.clear(), ownShapes.clear();
        witness = nullptr;
        scene::release(root);
        root = nullptr;
    }

    // ``eye``: where the player looks from, in metres on the table. The pictures of smoke and fire turn to it.
    void show(const Effects& effects, scene::Vec eye) {
        static constexpr const char* names[Puff::KindCount] = {"Fire", "Smoke", "Flash"};
        static constexpr int counts[Puff::KindCount] = {model::FireCount, model::SmokeCount, model::FlashCount};
        int used[Puff::KindCount]{};
        for (const auto& puff : effects.all()) {
            if (!puff.seen() || used[puff.kind] >= counts[puff.kind]) continue;
            void* const picture = node(numbered(names[puff.kind], used[puff.kind]++));
            const float x = eye.x - puff.x, y = eye.y - puff.y, z = eye.z - puff.z;
            Transform to = placed({puff.x, puff.y, puff.z}, std::atan2(x, -y), -std::atan2(z, std::sqrt(x * x + y * y)), puff.widthNow());
            native::hide(picture, false);
            native::move(picture, to);
        }
        for (int kind = 0; kind < Puff::KindCount; ++kind)
            for (int k = used[kind]; k < counts[kind]; ++k) native::hide(node(numbered(names[kind], k)), true);
        native::hide(node("BlastGlow"), effects.blast < .25f || (effects.blast < .8f && std::fmod(clock, .08f) < .04f));
        // The whole field trembles in its cabinet.
        void* const field = node("Field");
        const float shake = effects.quake * .010f * Units;
        scene::local(field).p.x = fieldHome.x + shake * std::sin(clock * 71), scene::local(field).p.z = fieldHome.z + shake * .7f * std::sin(clock * 93);
        if (shake > 0 || shook) scene::update(field);
        shook = shake > 0;
    }

    void show(const Game& game, float pulled, float seconds) {
        clock = std::fmod(clock + seconds, 1000.f);
        showBalls(game);
        native::move(node("FlipperLeft"), placed({data::LeftPivotX, data::PivotY, 0}, game.table.left.lift));
        native::move(node("FlipperRight"), placed({data::RightPivotX, data::PivotY, 0}, -game.table.right.lift));
        native::move(node("Plunger"), placed({data::ShooterX, -.045f * pulled, .0185f}));
        native::hide(node("LoopGate"), !game.table.there[std::size_t(Part::LoopGate)]);
        showTargets(game, seconds);
        showDoor(game);
        showMiniatures(game);
        showLights(game);
        showDisplay(game);
    }
};
}
