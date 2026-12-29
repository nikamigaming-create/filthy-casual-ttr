// Shows a machine's state on its model in the game: lamps, display, smoke and fire, and New Vegas's own miniatures, with the
// light on all of it. What a machine moves is moved by its own view.
#pragma once
#include "arcade.hpp"
#include "effects.hpp"
#include "native_model.hpp"
#include <string>
#include <unordered_map>
#include <vector>

namespace pinball {
class ModelView {
protected:
    struct Mover { void* node; Transform home; };

private:
    const data::Row<model::Miniature> miniatures;
    const int screens;
    void* root = nullptr;
    std::unordered_map<std::string, void*> nodes;
    std::unordered_map<std::string, Mover> movers;
    std::vector<std::vector<void*>> line, score;       // every place of the display with all its letters
    std::vector<int> lineShown, scoreShown;
    std::vector<void*> lamps;
    struct Glowing { void* shape; scene::Vec colour; float strength; };
    std::vector<Glowing> ownShapes;                    // of the table's own model, on its field, as they glow by themselves
    std::vector<Glowing> unpowered;                  // cabinet and backglass while the machine is broken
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
        for (const auto& miniature : miniatures) {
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

    void takeMiniaturesOff() {
        for (int k = 0; k < miniatures.count; ++k)
            if (void* const place = node(numbered("Miniature", k))) native::moveChildren(place, nullptr);
    }
    static void collect(void* part, std::vector<Glowing>& shapes) {
        native::everything(part, [&](void* shape) {
            void* const material = native::isShape(shape) ? scene::field<void*>(shape, 0xA4) : nullptr;
            if (material) shapes.push_back({shape, scene::field<scene::Vec>(material, 0x28), scene::field<float>(material, 0x40)});
        });
    }
    void restoreCabinet() {
        if (unpowered.empty()) return;
        for (const auto& own : unpowered) native::glow(own.shape, own.colour, own.strength);
        unpowered.clear();
        native::hide(node("Display"), false);
    }
    void dimOwnShapes(float share) const {
        for (const auto& own : ownShapes) native::glow(own.shape, own.colour * share, own.strength);
    }
    // The game may keep the model for the next save that is loaded in the same room, so it is left as it was found.
    void restore() {
        write("", line, lineShown), write("", score, scoreShown);
        takeMiniaturesOff();
        restoreCabinet();
        dimOwnShapes(1);
    }

    void remember() {
        witness = nullptr;
        native::everything(node("Miniature00"), [this](void* shape) { if (!witness && native::isShape(shape)) witness = shape; });
        if (witness) witnessMaterial = scene::field<void*>(witness, 0xA4);
    }
    static void inTableLight(void* shape) { native::litByTable(shape, true); }

    void showLights(const Arcade& game) {
        for (std::size_t k = 0; k < lamps.size(); ++k) native::hide(lamps[k], game.lamps[k] < .3f);
        const bool odd = std::fmod(clock, .5f) < .25f;
        native::hide(node("Bulbs1"), odd), native::hide(node("Bulbs2"), !odd);
    }

    void showDisplay(const Arcade& game) {
        for (int k = 1; k <= screens; ++k) native::hide(node("Screen" + std::to_string(k)), k != game.picture);
        native::hide(node("Score"), game.picture != 0);
        write(centred(game.line, model::LineCells), line, lineShown);
        char digits[24];
        snprintf(digits, sizeof digits, "%.0f", game.largeFigure);
        std::string text = digits;
        for (int k = int(text.size()) - 3; k > 0; k -= 3) text.insert(std::size_t(k), ",");
        write(centred(text, model::ScoreCells), score, scoreShown);
    }

public:
    std::vector<std::string> missing;                  // models that this game does not have

    ModelView(data::Row<model::Miniature> miniatures, int lamps, int screens) : miniatures(miniatures), screens(screens), lamps(std::size_t(lamps)) {}
    virtual ~ModelView() { ModelView::leave(); }
    bool ready() const { return root != nullptr; }
    bool isOther(void* model) const { return model != root; }
    void* field() const { return node("Field"); }
    void* part(const std::string& name) const { return node(name); }

    // The game builds the machine's model when its room is entered and drops it when the player goes away.
    bool attach(void* model) {
        if (model == root) return false;
        leave();
        if (!model) return false;
        scene::retain(model);                          // so that a new one can never have the same address
        root = model;
        gather(root);
        line = cells("Line", model::LineCells), score = cells("Score", model::ScoreCells);
        lineShown.assign(line.size(), 0), scoreShown.assign(score.size(), 0);
        for (std::size_t k = 0; k < lamps.size(); ++k) lamps[k] = node(numbered("Lamp", int(k)));
        fieldHome = scene::local(node("Field")).p;
        collect(node("Field"), ownShapes);
        hangMiniatures();
        return true;
    }
    // Turn off this cabinet only. Other machines may be running in the same room.
    void dark() {
        if (unpowered.empty()) {
            collect(node("Cabinet"), unpowered);
            collect(node("Bench"), unpowered);          // Scrap Boxers
        }
        native::handDownProperties(node("Field"));
        for (const auto& own : unpowered) native::glow(own.shape, {}, 0);
        dimOwnShapes(0);
        for (int k = 0; k < miniatures.count; ++k) {
            void* const place = node(numbered("Miniature", k));
            if (!place) continue;
            native::meetTheLamps(place);
            native::everything(place, [](void* shape) {
                if (native::isShape(shape)) native::glow(shape, {}, 0);
            });
        }
        for (void* lamp : lamps) native::hide(lamp, true);
        native::hide(node("Bulbs1"), true), native::hide(node("Bulbs2"), true);
        native::hide(node("Display"), true);           // both rows of letters and every picture
        // Even a cabinet without miniatures must notice when the room restores its materials.
        if (!ownShapes.empty()) {
            witness = ownShapes.front().shape;
            witnessMaterial = scene::field<void*>(witness, 0xA4);
        }
    }
    // Gives everything on the table its light. The people get theirs from Company.
    void light() {
        restoreCabinet();
        native::handDownProperties(node("Field"));
        dimOwnShapes(native::glowShare);
        for (int k = 0; k < miniatures.count; ++k)
            if (void* const place = node(numbered("Miniature", k))) native::meetTheLamps(place), native::everything(place, inTableLight);
        remember();
    }
    // The game gives all shapes of a room their first looks once more when the room is complete. Then this light is gone.
    bool lostItsLight() const { return witness && scene::field<void*>(witness, 0xA4) != witnessMaterial; }
    virtual void leave() {
        if (root) restore();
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

    void show(const Arcade& game, float seconds) {
        clock = std::fmod(clock + seconds, 1000.f);
        showLights(game);
        showDisplay(game);
    }

protected:
    float clock = 0;                                   // seconds, for whatever moves by itself

    void* node(const std::string& name) const {
        const auto found = nodes.find(name);
        return found == nodes.end() ? nullptr : found->second;
    }
    const Mover* mover(const char* name) const {
        const auto found = movers.find(name);
        return found == movers.end() ? nullptr : &found->second;
    }

    // A thing of the game turns around the middle of its foot, wherever its model has its own zero.
    void moveMiniature(const char* name, scene::Vec by, float aroundX = 0, float aroundZ = 0, float scale = 1) {
        const Mover* const thing = mover(name);
        if (!thing) return;
        const Transform turn = placed({}, aroundZ, aroundX);
        const Transform to = thing->home;
        Transform out = to;
        for (int r = 0; r < 3; ++r)
            for (int c = 0; c < 3; ++c) {
                out.r[r][c] = 0;
                for (int k = 0; k < 3; ++k) out.r[r][c] += turn.r[r][k] * to.r[k][c];
            }
        out.p = to.p + by * Units, out.scale = to.scale * scale;
        native::move(thing->node, out);
    }
};
}
