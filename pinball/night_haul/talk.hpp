// Which of New Vegas's voices answers what happens at Night Haul.
#pragma once
#include "../talk.hpp"

namespace pinball::night_haul {

class Talk final : public pinball::Talk {
    void answer(Sound heard, const pinball::Game& game, double now) override {
        switch (heard) {
        case Sound::Start: say(oneOf({Voice::MojaveProblems, Voice::Dangerous}, game.tally.games), now, true, 4); break;
        case Sound::Engine: say(oneOf({Voice::Haul1, Voice::Haul2, Voice::Haul3}, turn), now, true, 2.5); break;
        case Sound::Brakes: say(Voice::OffTheRoad, now, false, 3); break;
        case Sound::ModeDone: say(Voice::Delivered, now, true, 4); break;
        case Sound::VaultLock: say(Voice::SpecialDelivery, now, false, 2); break;
        case Sound::Horn: say(Voice::Convoy, now, true, 3); break;
        case Sound::OverTheTop: say(Voice::Yeehaw, now, false, 1.5); break;
        case Sound::Jackpot: say(Voice::Jackpot, now, false, 2); break;
        case Sound::Warning: say(oneOf({Voice::Watch1, Voice::Watch2}, turn), now, true, 2); break;
        case Sound::Tilt: say(Voice::Tilt, now, true, 3); break;
        case Sound::Drain: say(Voice::Lost2, now, false, 3); break;
        case Sound::GameOver: say(Voice::GameOver, now, true, 5); break;
        case Sound::Record: say(Voice::Record, now, true, 4); break;
        default: break;
        }
    }
};
}
