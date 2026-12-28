// Which of New Vegas's robots says what in the ring: a Mister Handy for the butler, a Mister Gutsy for the sergeant, a
// Protectron for the auditor.
#pragma once
#include "../talk.hpp"
#include "game.hpp"

namespace pinball::scrap_boxers {

class Talk final : public pinball::Talk {
    // What a rival says when it comes, when it is hit, when it hits, when its temper goes, afterwards, and at the end.
    struct Lines { Voice hello, hurt[3], hits[2], stopped, rage, spent, beaten, wins; };
    static constexpr Lines Rivals[RivalCount] = {
        {Voice::MortHello, {Voice::MortHurt1, Voice::MortHurt2, Voice::MortHurt3}, {Voice::MortHits1, Voice::MortHits2}, Voice::MortRules, Voice::MortRage, Voice::MortSorry, Voice::MortBeaten, Voice::MortWins},
        {Voice::KettleHello, {Voice::KettleHurt1, Voice::KettleHurt2, Voice::KettleHurt3}, {Voice::KettleHits1, Voice::KettleHits2}, Voice::KettleWarns, Voice::KettleRage, Voice::KettleSpent, Voice::KettleBeaten, Voice::KettleWins},
        {Voice::AuditorHello, {Voice::Auditor80, Voice::Auditor50, Voice::Auditor20}, {Voice::AuditorHits1, Voice::AuditorHits2}, Voice::AuditorWarns, Voice::AuditorRage, Voice::AuditorSpent, Voice::AuditorBeaten, Voice::AuditorWins},
    };
    int hurt = 0;                              // how many of the three lines about its neck it has said
    int count = 0;

    void answer(Sound heard, const Arcade&, double now) override {
        if (heard == Sound::Record) later(Voice::Record, 4, now);
    }

public:
    // Before the sounds are heard: what happened in the ring since the last frame.
    void follow(const Game& game, double now) {
        const Lines& its = Rivals[game.bout];
        for (const Sound heard : game.sounds) if (heard == Sound::Riser) hurt = 0, say(its.hello, now, true, 3.5);
        for (const Event& event : game.events) {
            ++count;
            const bool clean = event.what == Event::What::Hit || event.what == Event::What::Counter;
            if (event.what == Event::What::Raging) say(its.rage, now, true, 3.5);
            else if (event.what == Event::What::Spent) say(its.spent, now, true, 2.5);
            else if (event.what == Event::What::HeadOff) say(event.byKid ? its.beaten : its.wins, now, true, 3.5);
            else if (clean && event.byKid && hurt < 3 && game.other.neck > .25f * float(hurt + 1)) say(its.hurt[hurt], now, true, 3), ++hurt;
            else if (clean && !event.byKid && count % 3 == 0) say(its.hits[count / 3 % 2], now, false, 2.5);
            else if (event.what == Event::What::Parried && event.byKid && count % 2) say(its.stopped, now, false, 3.5);
        }
    }
};
}
