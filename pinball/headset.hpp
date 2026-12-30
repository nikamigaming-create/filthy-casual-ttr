// Playing with the hands in a headset: triggers are the flippers, the right hand pulls the plunger, a push against
// the cabinet shoves it. The headset's buttons come in on another thread, so only plain numbers are shared with it.
#pragma once
#include "../interaction_provider.hpp"
#include "game.hpp"
#include "model_view.hpp"
#include <array>
#include <atomic>
#include <cstring>

namespace pinball::headset {

enum Hand { Left, Right, HandCount };
enum Held { Trigger, Grip, LowButton, HighButton, HeldCount };         // LowButton: A or X, HighButton: B or Y

inline std::atomic<float> held[HandCount][HeldCount];
inline std::atomic<bool> atTable{false};

// Called for every button the game reads. The answer 1 keeps the button from the game.
inline std::uint32_t __cdecl input(const char* name, int hand, int kind, float x, float) {
    static constexpr const char* names[HeldCount] = {"trigger", "squeeze", "primary_click", "secondary_click"};
    if (!name || hand < 0 || hand >= HandCount) return 0;
    const bool working = (kind & 8) != 0;
    for (int what = 0; what < HeldCount; ++what) {
        if (std::strcmp(name, names[what])) continue;
        held[hand][what] = working ? x : 0.f;
        return atTable ? 1 : 0;
    }
    return 0;
}

inline bool pressed(Hand hand, Held what) { return held[hand][what] > .4f; }
inline bool wantsToLeave() { return pressed(Right, HighButton) || pressed(Left, HighButton); }

// What both hands do at the table, once a frame.
class Hands {
    struct Side { scene::Vec at; bool known = false; };
    std::array<Side, HandCount> sides;
    bool pulling = false, startHeld = true;
    float pullBegan = 0, restUntil = 0;

    static constexpr float Reach = .20f;                 // how near the hand must be to the plunger's knob, in metres
    static constexpr float LongestPull = .11f;           // how far the hand moves for a full pull
    static constexpr float ShoveSpeed = .7f;             // metres a second

    static bool atCabinet(scene::Vec at) {
        const bool side = at.x < .06f || at.x > data::Width - .06f, front = at.y < .03f;
        return (side || front) && at.x > -.18f && at.x < data::Width + .18f && at.y > -.25f && at.y < 1.1f && std::abs(at.z) < .22f;
    }

public:
    float pulled = 0;

    void begin() { *this = {}; }

    // ``palms``: where both hands are, in metres on the table.
    Controls read(const std::array<scene::Vec, HandCount>& palms, const Game& game, float passed) {
        Controls controls;
        const scene::Vec knob{data::ShooterX, -.105f, .0185f};
        const scene::Vec right = palms[Right];
        const bool closed = pressed(Right, Trigger) || pressed(Right, Grip);
        if (!pulling && closed && game.table.ballWaits() && scene::distance(right, knob) < Reach) pulling = true, pullBegan = right.y;
        if (pulling && closed) {
            pulled = std::clamp((pullBegan - right.y) / LongestPull, 0.f, 1.f);
        } else if (pulling) {
            controls.letGo = pulled > .05f, controls.pulled = pulled;
            pulling = false, pulled = 0;
        }

        controls.left = pressed(Left, Trigger), controls.right = pressed(Right, Trigger) && !pulling;
        const bool start = pressed(Right, LowButton) || pressed(Left, LowButton);
        controls.start = start && !startHeld && (game.phase == Game::Phase::Attract || game.phase == Game::Phase::Over);
        startHeld = start;

        restUntil = std::max(0.f, restUntil - passed);
        for (int hand = 0; hand < HandCount; ++hand) {
            Side& side = sides[std::size_t(hand)];
            const scene::Vec at = palms[std::size_t(hand)], speed = (at - side.at) * (1 / std::max(passed, .004f));
            const float pace = std::sqrt(speed.x * speed.x + speed.y * speed.y);
            if (side.known && !restUntil && !pulling && atCabinet(at) && pace > ShoveSpeed && pace < 6) {
                const float strength = std::min(.30f, pace * .16f) / pace;
                controls.nudge = {speed.x * strength, std::max(0.f, speed.y) * strength};
                restUntil = .3f;
            }
            side = {at, true};
        }
        return controls;
    }
};
}
