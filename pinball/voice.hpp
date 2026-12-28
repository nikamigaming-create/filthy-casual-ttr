// What is heard at the table: its own coils and chimes, and New Vegas's own voices, one at a time.
#pragma once
#include "../flat_script.hpp"
#include "forms.hpp"
#include "game.hpp"

namespace pinball {
using forms::Voice;

class Speaker {
    static constexpr int VoiceCount = int(Voice::Count);
    enum Extra { Roll1 = int(Sound::Count), Roll2, Wire, Shot, Laser, Knock, Boom, SoundCount };
    std::array<Form*, SoundCount> sounds{};
    std::array<Form*, VoiceCount> voices{};
    Script *playAt = nullptr, *hush = nullptr;
    int lastVoice = -1, turn = 0;
    double voiceUntil = 0, rollAt = 0, wireAt = 0;
    struct Waiting { Voice line; double length, until; };
    std::vector<Waiting> waiting;

    void sound(Form* table, int which) {
        if (sounds[std::size_t(which)]) flat::number(playAt, table, sounds[std::size_t(which)]);
    }
    template<std::size_t N> static Voice oneOf(const Voice (&lines)[N], int turn) { return lines[std::size_t(turn) % N]; }

    void hearBalls(Form* table, const Game& game, double now) {
        float fastest = 0;
        bool wire = false;
        for (const auto& ball : game.table.balls) {
            if (ball.where == Where::Wood) fastest = std::max(fastest, length(ball.speed));
            if (ball.where == Where::Rail) wire = true;
        }
        if (fastest > .25f && now > rollAt) sound(table, fastest > 1.f ? Roll2 : Roll1), rollAt = now + .17;
        if (wire && now > wireAt) sound(table, Wire), wireAt = now + .15;
    }

public:
    bool talks = true;

    void prepare() {
        playAt = flat::compile("sound", "ref where\nref what\nbegin function {where,what}\nwhere.PlaySound3D what\nend");
        hush = flat::compile("hush", "ref where\nref what\nbegin function {where,what}\nwhere.StopSound what\nend");
    }
    template<class Find> void learn(const Find& find) {
        for (int k = 0; k < SoundCount; ++k) sounds[std::size_t(k)] = find(forms::FirstSound + unsigned(k));
        for (int k = 0; k < VoiceCount; ++k) voices[std::size_t(k)] = find(forms::FirstVoice + unsigned(k));
    }

    // Important words cut others off; the rest waits for silence and is dropped if there is none.
    void say(Form* table, Voice line, double now, bool important, double length = 3) {
        if (!talks || (!important && (now < voiceUntil || !waiting.empty()))) return;
        if (lastVoice >= 0 && now < voiceUntil) flat::number(hush, table, voices[std::size_t(lastVoice)]);
        lastVoice = int(line);
        voiceUntil = now + length;
        if (voices[std::size_t(line)]) flat::number(playAt, table, voices[std::size_t(line)]);
    }
    void shot(Form* table, bool laser) { sound(table, laser ? Laser : Shot); }

    // The story's lines wait for each other, but not for long.
    void later(Voice line, double length, double now) { waiting.push_back({line, length, now + 9}); }
    void boom(Form* table) { sound(table, Boom); }
    void explode(Form* table, Form* what) {
        if (what) flat::number(playAt, table, what);
    }

    void play(Form* table, Game& game, bool voicesOn, double now) {
        talks = voicesOn;
        for (const Sound heard : game.sounds) {
            sound(table, int(heard));
            answer(table, heard, game, now);
        }
        game.sounds.clear();
        if (!waiting.empty() && now > voiceUntil + .15) {
            const auto next = waiting.front();
            waiting.erase(waiting.begin());
            if (now < next.until) say(table, next.line, now, true, next.length);
        }
        hearBalls(table, game, now);
    }

private:
    void answer(Form* table, Sound heard, const Game& game, double now) {
        ++turn;
        switch (heard) {
        case Sound::Start: say(table, oneOf({Voice::Welcome3, Voice::Welcome1, Voice::Welcome2}, game.tally.games), now, true, 5); break;
        case Sound::Chain: case Sound::OverTheTop: say(table, Voice::Yeehaw, now, false, 1.5); break;
        case Sound::DinkyBite: say(table, Voice::Roar, now, false, 2); break;
        case Sound::VaultLock: say(table, Voice::VaultLock, now, false, 2.5); break;
        case Sound::Jackpot: say(table, Voice::Jackpot, now, false, 2); break;
        case Sound::SuperJackpot: say(table, Voice::Goner, now, true, 2); break;
        case Sound::Combo: if (turn % 3 == 0) say(table, Voice::Combo, now, false, 4); break;
        case Sound::Warning: say(table, oneOf({Voice::Watch1, Voice::Watch2}, turn), now, true, 2); break;
        case Sound::Tilt: say(table, Voice::Tilt, now, true, 3); break;
        case Sound::Drain: say(table, oneOf({Voice::Lost1, Voice::Lost2}, turn), now, false, 3); break;
        case Sound::GameOver: say(table, Voice::GameOver, now, true, 5); break;
        case Sound::Record: say(table, Voice::Record, now, true, 4); break;
        default: break;
        }
    }
};
}
