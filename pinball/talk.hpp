// When New Vegas's voices speak at a machine: one at a time. Which of them answers what is the machine's own choice.
#pragma once
#include "arcade.hpp"
#include "forms.hpp"
#include <vector>

namespace pinball {
using forms::Voice;

class Talk {
    struct Waiting { Voice line; double length, until; };
    std::vector<Waiting> waiting;
    double silentAt = 0;

public:
    virtual ~Talk() = default;
    std::vector<Voice> said;                    // what begins now; each one cuts off the one before
    bool on = true;

    // Important words cut others off. The others are dropped unless there is silence.
    void say(Voice line, double now, bool important, double length = 3) {
        if (!on || (!important && (now < silentAt || !waiting.empty()))) return;
        said.push_back(line);
        silentAt = now + length;
    }
    // The story's lines wait for each other, but not for long.
    void later(Voice line, double length, double now) { waiting.push_back({line, length, now + 9}); }

    void listen(const Arcade& game, double now) {
        for (const Sound heard : game.sounds) ++turn, answer(heard, game, now);
        if (waiting.empty() || now <= silentAt + .15) return;
        const auto next = waiting.front();
        waiting.erase(waiting.begin());
        if (now < next.until) say(next.line, now, true, next.length);
    }

protected:
    int turn = 0;                               // counts all that was heard, for lines that take turns

    template<std::size_t N> static Voice oneOf(const Voice (&lines)[N], int turn) { return lines[std::size_t(turn) % N]; }

private:
    virtual void answer(Sound heard, const Arcade& game, double now) = 0;
};
}
