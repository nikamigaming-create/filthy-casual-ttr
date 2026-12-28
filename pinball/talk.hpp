// Which of New Vegas's voices speaks at the table, and when. One at a time.
#pragma once
#include "forms.hpp"
#include "game.hpp"
#include <vector>

namespace pinball {
using forms::Voice;

class Talk {
    struct Waiting { Voice line; double length, until; };
    std::vector<Waiting> waiting;
    int turn = 0;
    double silentAt = 0;

    template<std::size_t N> static Voice oneOf(const Voice (&lines)[N], int turn) { return lines[std::size_t(turn) % N]; }

public:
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

    void listen(const Game& game, double now) {
        for (const Sound heard : game.sounds) answer(heard, game, now);
        if (waiting.empty() || now <= silentAt + .15) return;
        const auto next = waiting.front();
        waiting.erase(waiting.begin());
        if (now < next.until) say(next.line, now, true, next.length);
    }

private:
    void answer(Sound heard, const Game& game, double now) {
        ++turn;
        switch (heard) {
        case Sound::Start: say(oneOf({Voice::Welcome3, Voice::Welcome1, Voice::Welcome2}, game.tally.games), now, true, 5); break;
        case Sound::Chain: case Sound::OverTheTop: say(Voice::Yeehaw, now, false, 1.5); break;
        case Sound::DinkyBite: say(Voice::Roar, now, false, 2); break;
        case Sound::VaultLock: say(Voice::VaultLock, now, false, 2.5); break;
        case Sound::Jackpot: say(Voice::Jackpot, now, false, 2); break;
        case Sound::SuperJackpot: say(Voice::Goner, now, true, 2); break;
        case Sound::Combo: if (turn % 3 == 0) say(Voice::Combo, now, false, 4); break;
        case Sound::Warning: say(oneOf({Voice::Watch1, Voice::Watch2}, turn), now, true, 2); break;
        case Sound::Tilt: say(Voice::Tilt, now, true, 3); break;
        case Sound::Drain: say(oneOf({Voice::Lost1, Voice::Lost2}, turn), now, false, 3); break;
        case Sound::GameOver: say(Voice::GameOver, now, true, 5); break;
        case Sound::Record: say(Voice::Record, now, true, 4); break;
        default: break;
        }
    }
};

}
