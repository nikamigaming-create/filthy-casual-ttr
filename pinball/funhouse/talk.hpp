// Which of New Vegas's voices answers what happens at Astr0's Funhouse.
#pragma once
#include "../talk.hpp"

namespace pinball::funhouse {

class Talk final : public pinball::Talk {
    void answer(Sound heard, const pinball::Game& game, double now) override {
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
