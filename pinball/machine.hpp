// One machine as New Vegas sees it: its rules, its model, its voice, whatever else goes on under its glass, and how the
// player's hands work it.
#pragma once
#include "model_view.hpp"
#include "speaker.hpp"

namespace pinball {

enum Button { FlipLeft, FlipRight, Plunge, Start, Leave, ShoveUp, ShoveLeft, ShoveRight };

// What a player without a headset holds down, one bit for each button.
struct Buttons {
    int all = 0, pressed = 0;                      // pressed: since the last frame

    bool down(Button what) const { return (all >> what & 1) != 0; }
    bool fresh(Button what) const { return (pressed >> what & 1) != 0; }
};
using Palms = std::array<scene::Vec, 2>;           // where both hands are, in metres on the machine's field

// Where somebody without a headset stands, and what they see.
struct Stance {
    float back;                                    // units in front of the machine
    float down;                                    // degrees below level
    float wide;                                    // degrees of view at 4:3; wider screens add to the sides
};

class Machine {
public:
    virtual ~Machine() = default;
    virtual Arcade& game() = 0;
    virtual ModelView& view() = 0;
    virtual Talk& talk() = 0;

    virtual void arrive() {}                       // reads what it needs from the game's files, as soon as its model is there
    virtual void leave() { view().leave(); }
    virtual void light() { view().light(); }       // gives everything under the glass its light
    virtual std::vector<std::string> missing() { return view().missing; }      // models that this game does not have

    // ``longer``: the player wants longer games.
    virtual void sit(bool longer) = 0;             // somebody begins to use it
    virtual Stance stance() const = 0;
    virtual const char* hint(bool worn) const = 0;       // which hand does what
    virtual bool within(scene::Vec eye) const = 0;       // a player whose head is here is still at the machine

    // Moves the game on by a frame, with what the hands do in it.
    virtual void idle(float passed) = 0;
    virtual void flat(const Buttons& buttons, float passed, double now) = 0;
    virtual void worn(const Palms& palms, float passed) = 0;
    virtual void byItself(float passed, double now) = 0;

    // Shows it. ``eye``: where the player looks from, in metres on the field. Says whether something new hangs there
    // that the lamps have not met yet.
    virtual bool show(Speaker& speaker, Form* here, scene::Vec eye, float passed, double now) = 0;
};
}
