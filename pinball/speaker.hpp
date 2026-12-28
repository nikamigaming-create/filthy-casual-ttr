// What is heard at a machine: its own coils and chimes, and New Vegas's own voices, one at a time.
#pragma once
#include "../flat_script.hpp"
#include "../workshop-native-adapter.hpp"
#include "forms.hpp"
#include "talk.hpp"
#include "trial.hpp"

namespace pinball {

class Speaker {
    static constexpr int VoiceCount = int(Voice::Count);
    enum Extra { Roll1 = int(Sound::Count), Roll2, Wire, Shot, Laser, Knock, Boom, SoundCount };
    std::array<Form*, SoundCount> sounds{};
    std::array<Form*, VoiceCount> voices{};
    // The game's own explosions, by their numbers in FalloutNV.esm.
    static constexpr unsigned MiniNuke = 0x01BD5F, BigNuke = 0x0224EB;
    Script *playAt = nullptr, *hush = nullptr;
    int lastVoice = -1;
    double rollAt = 0, wireAt = 0;

    void sound(Form* table, int which) {
        trial::heard("sound", which);
        if (sounds[std::size_t(which)]) flat::number(playAt, table, sounds[std::size_t(which)]);
    }
    void speak(Form* table, Voice line) {
        if (lastVoice >= 0) flat::number(hush, table, voices[std::size_t(lastVoice)]);
        lastVoice = int(line);
        trial::heard("voice", lastVoice);
        if (voices[std::size_t(line)]) flat::number(playAt, table, voices[std::size_t(line)]);
    }

    void explode(Form* table, unsigned number) {
        if (Form* const what = workshop_native::lookup(number)) flat::number(playAt, table, what);
    }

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
    void prepare() {
        playAt = flat::compile("sound", "ref where\nref what\nbegin function {where,what}\nwhere.PlaySound3D what\nend");
        hush = flat::compile("hush", "ref where\nref what\nbegin function {where,what}\nwhere.StopSound what\nend");
    }
    template<class Find> void learn(const Find& find) {
        for (int k = 0; k < SoundCount; ++k) sounds[std::size_t(k)] = find(forms::FirstSound + unsigned(k));
        for (int k = 0; k < VoiceCount; ++k) voices[std::size_t(k)] = find(forms::FirstVoice + unsigned(k));
    }

    void shot(Form* table, bool laser) { sound(table, laser ? Laser : Shot); }

    void boom(Form* table) { sound(table, Boom); }
    void miniNuke(Form* table) { explode(table, MiniNuke); }
    void bigNuke(Form* table) { explode(table, BigNuke); }

    void play(Form* table, Game& game, Talk& talk, bool voicesOn, double now) {
        talk.on = voicesOn;
        for (const Sound heard : game.sounds) sound(table, int(heard));
        talk.listen(game, now);
        for (const Voice line : talk.said) speak(table, line);
        game.sounds.clear(), talk.said.clear();
        hearBalls(table, game, now);
    }
};
}
