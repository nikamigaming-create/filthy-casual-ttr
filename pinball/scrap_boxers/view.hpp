// Shows the ring in the game: how the boxers stand, strike and lose their heads, the levers, and the steam.
#pragma once
#include "../model_view.hpp"
#include "game.hpp"
#include "miniatures.hpp"

namespace pinball::scrap_boxers {

using Levers = std::array<float, 2>;           // 1 forward, -1 back

class View : public ModelView {
    // Where a right fist is, in its boxer's own frame. The left one mirrors it.
    static constexpr scene::Vec AtRest{.046f, .088f, .182f}, Raised{.021f, .080f, .232f}, Drawn{.072f, .014f, .166f}, Arrived{.010f, .204f, .228f}, Hanging{.082f, .040f, .075f};
    static constexpr float Deep = -.42f;       // under the mat, where a boxer cannot be seen

    std::array<std::array<scene::Vec, 2>, 2> fists{};       // the player's and the rival's
    Levers shown{};
    float toast = 0;

    static scene::Vec between(scene::Vec a, scene::Vec b, float share) { return a + (b - a) * share; }
    static float smooth(float t) { return t * t * (3 - 2 * t); }

    // Lays y along a direction. The other two axes are as level as they can be.
    static Transform along(scene::Vec from, scene::Vec to) {
        const scene::Vec way = to - from;
        const float far = std::sqrt(way.x * way.x + way.y * way.y + way.z * way.z), flat = std::max(.0001f, std::sqrt(way.x * way.x + way.y * way.y));
        const scene::Vec y = way * (1 / far), x{way.y / flat, -way.x / flat, 0};
        const scene::Vec z{x.y * y.z - x.z * y.y, x.z * y.x - x.x * y.z, x.x * y.y - x.y * y.x};
        Transform t{};
        t.r[0][0] = x.x, t.r[0][1] = y.x, t.r[0][2] = z.x;
        t.r[1][0] = x.y, t.r[1][1] = y.y, t.r[1][2] = z.y;
        t.r[2][0] = x.z, t.r[2][1] = y.z, t.r[2][2] = z.z;
        t.p = from * Units, t.scale = 1;
        return t;
    }

    scene::Vec wanted(const Boxer& boxer, const Arm& arm, float beat) const {
        if (boxer.headOff || boxer.spent || arm.move == Arm::Move::Dazed) return Hanging + scene::Vec{0, .012f * std::sin(beat * 9), .006f * std::sin(beat * 7)};
        if (arm.guarding()) return Raised;
        return AtRest + scene::Vec{0, .008f * std::sin(beat * 3.1f), .006f * std::cos(beat * 6.2f)};
    }
    // A blow goes its way exactly as the rules time it; everything else follows softly.
    void moveFist(scene::Vec& at, const Boxer& boxer, const Arm& arm, float beat, float seconds) const {
        const float share = arm.share();
        if (arm.move == Arm::Move::Drawing) at = between(at, Drawn, std::min(1.f, .2f + share));
        else if (arm.move == Arm::Move::Flying) at = between(Drawn, Arrived, share * share);
        else if (arm.move == Arm::Move::Returning) at = between(Arrived, AtRest, smooth(share));
        else at = between(at, wanted(boxer, arm, beat), 1 - std::exp(-(arm.guarding() ? 45.f : 14.f) * seconds));
    }

    void showArm(const std::string& name, int side, float wide, scene::Vec fist) {
        const float hand = side == Left ? -1.f : 1.f;
        const std::string which = std::to_string(side);
        const scene::Vec shoulder{wide * hand, 0, ShoulderHigh};
        fist.x *= hand;
        scene::Vec way = fist - shoulder;
        float far = std::sqrt(way.x * way.x + way.y * way.y + way.z * way.z);
        if (far > 1.98f * Bone) way = way * (1.98f * Bone / far), far = 1.98f * Bone, fist = shoulder + way;
        scene::Vec out{.75f * hand, -.2f, -.65f};
        out = out - way * ((out.x * way.x + out.y * way.y + out.z * way.z) / (far * far));
        const float length = std::sqrt(out.x * out.x + out.y * out.y + out.z * out.z);
        const scene::Vec elbow = shoulder + way * .5f + out * (std::sqrt(std::max(0.f, Bone * Bone - far * far / 4)) / length);
        native::move(node(name + "Upper" + which), along(shoulder, elbow));
        native::move(node(name + "Fore" + which), along(elbow, fist));
        native::move(node(name + "Fist" + which), placed(fist));
    }

    void showHead(const Build& build, const Boxer& boxer, const FlyingHead& flying, const Transform& body, float under) {
        const std::string name = build.name;
        const float rise = boxer.headOff ? NeckRise * (1.1f + .25f * std::sin(clock * 21) * std::exp(-2 * boxer.calm)) : NeckRise * boxer.neck + .002f * std::sin(clock * 33) * boxer.neck;
        Transform spring = placed({0, 0, build.neck}, 0, boxer.headOff ? .5f * std::sin(clock * 9) * std::exp(-1.2f * boxer.calm) : 0);
        for (auto& row : spring.r) row[2] *= (SpringLength + rise) / SpringLength;
        native::move(node(name + "Spring"), spring);
        if (!boxer.headOff) return native::move(node(name + "Head"), placed({0, 0, build.neck + SpringLength + rise}, .25f * boxer.sway[0], .10f * boxer.nod));
        Transform head = placed({}, 0, flying.turn);
        const scene::Vec at = scene::Vec{flying.at[0], flying.at[1], flying.at[2] + under} * Units;
        head.p = scene::inverseRotate(body, at - body.p) * (1 / body.scale);
        native::move(node(name + "Head"), head);
    }

    // ``under``: how far below the mat it stands, 0 when it is up.
    void showBoxer(const Build& build, const Boxer& boxer, const FlyingHead& head, int who, float under, float seconds) {
        const std::string name = build.name;
        const float dir = who ? 1.f : -1.f, at = std::sin(Axis) * Apart * dir, beat = clock + 1.7f * float(who);
        float lunge = 0;
        for (const auto& arm : boxer.arms)
            if (arm.move == Arm::Move::Flying) lunge = std::max(lunge, arm.share());
            else if (arm.move == Arm::Move::Returning) lunge = std::max(lunge, 1 - arm.share());
        const float forward = .024f * Size * lunge * -dir, slump = boxer.spent || boxer.headOff ? .10f : 0;
        const Transform body = placed({at + std::sin(Axis) * forward, at + std::cos(Axis) * forward, under + .003f * std::sin(beat * 6.2f)},
                                      (who ? Pi : 0) - Axis + .8f * boxer.sway[0], boxer.sway[1] - .10f * lunge - slump, Size);
        native::hide(node(name), under <= Deep);
        native::move(node(name), body);
        for (int side = 0; side < 2; ++side) {
            auto& fist = fists[std::size_t(who)][std::size_t(side)];
            moveFist(fist, boxer, boxer.arms[std::size_t(side)], beat + float(side), seconds);
            showArm(name, side, build.wide, fist);
        }
        showHead(build, boxer, head, body, std::min(0.f, under));
    }

    void showEyes(const Game& game) {
        const auto look = [this](const char* name, bool calm, bool angry) { native::hide(node(std::string(name) + "Calm"), !calm), native::hide(node(std::string(name) + "Angry"), !angry); };
        const bool blinks = std::fmod(clock, 3.7f) < .12f, dizzy = std::fmod(clock, .3f) < .15f;
        const auto& rival = game.rival;
        const bool raging = rival.mood == Rival::Mood::Raging;
        look(Builds[0].name, !blinks && (!game.kid.headOff || dizzy), false);
        look(Builds[1 + game.bout].name, !raging && (game.other.headOff || rival.mood == Rival::Mood::Spent ? dizzy : !blinks), raging);
    }

    // The boxers come up through their lids, and the loser goes down again.
    static float depth(const Game& game, bool ofTheKid) {
        const bool playing = game.phase == Arcade::Phase::Playing;
        if (playing && game.stage == Game::Stage::Entering && !(ofTheKid && game.bout)) return Deep * (1 - smooth(std::clamp((game.stageFor - .2f) / 1.5f, 0.f, 1.f)));
        if (game.phase != Arcade::Phase::Attract && game.stage == Game::Stage::HeadOff && !ofTheKid && game.other.headOff) return Deep * smooth(std::clamp((game.stageFor - 3.f) / 1.f, 0.f, 1.f));
        return 0;
    }

public:
    static constexpr float Pi = 3.14159265f;

    View() : ModelView(Miniatures, int(Lamp::Count), int(Picture::Count) - 1) { for (auto& both : fists) both = {AtRest, AtRest}; }

    // Where the top of the rival's head is, in metres on the field.
    static scene::Vec crown(const Game& game) {
        const float at = std::sin(Axis) * Apart;
        const Build& build = Builds[1 + game.bout];
        return {at, at, Size * (build.neck + SpringLength + NeckRise * game.other.neck + .08f)};
    }

    using ModelView::show;
    void show(const Game& game, const Levers& levers, float seconds) {
        ModelView::show(game, seconds);
        showBoxer(Builds[0], game.kid, game.heads[0], 0, depth(game, true), seconds);
        for (int k = 0; k < RivalCount; ++k)
            if (k != game.bout) native::hide(node(Builds[1 + k].name), true);
        showBoxer(Builds[1 + game.bout], game.other, game.heads[1], 1, depth(game, false), seconds);
        showEyes(game);
        const bool up = game.bout == 0 && (game.rival.mood != Rival::Mood::Calm || game.other.headOff);
        toast += std::clamp((up ? .018f : 0.f) - toast, -.05f * seconds, .4f * seconds);
        native::move(node("MortToast"), placed({0, 0, toast}));
        for (int side = 0; side < 2; ++side) {
            float& lever = shown[std::size_t(side)];
            lever += (levers[std::size_t(side)] - lever) * (1 - std::exp(-30 * seconds));
            native::move(node("Lever" + std::to_string(side)), placed({side == Left ? -LeverX : LeverX, LeverY, LeverZ}, 0, -LeverSwing * lever));
        }
    }
    static constexpr float LeverSwing = .5f;       // radians each way
};
}
