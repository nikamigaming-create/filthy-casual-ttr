// Reproduce the private client's plunger and then the test player at several frame rates.
// Durations describe the simulation. The game must still log a completed, paid round.
#include "../pinball/funhouse/game.hpp"
#include "../pinball/self_player.hpp"
#include <cstdio>
#include <vector>

namespace {
struct Result {
    double seconds;
    double score;
    int balls;
    int searches;
    bool finished;
};

Result play(int rate, int offset, bool flips) {
    pinball::funhouse::Game game;
    pinball::Player player(1, .9f);
    const float step = 1.f / float(rate);
    const int startPull = int(1.7 * rate);
    const int release = startPull + int(.86 * rate) + offset;
    const int automatic = release + int(.3 * rate);
    float pulled = 0;
    int nextPull = automatic + int(1.2 * rate);
    int frame = 0;
    for (; frame < 900 * rate && game.phase != pinball::Arcade::Phase::Over; ++frame) {
        pinball::Controls action;
        if (!frame) action.start = true;
        if (frame == release) {
            action.letGo = true;
            action.pulled = std::min(1.f, (release - startPull) * step / 1.1f);
        }
        if (frame >= automatic && flips) {
            action = player.play(game, double(frame) / rate);
        } else if (frame >= nextPull && !flips) {
            // Reproduce the client's repeated press and release, including a ball served midway.
            const bool pressing = frame < nextPull + (release - startPull);
            if (pressing && game.table.ballWaits()) pulled = std::min(1.f, pulled + step / 1.1f);
            if (!pressing || !game.table.ballWaits()) {
                action.letGo = pulled > 0;
                action.pulled = pulled;
                pulled = 0;
            }
            if (!pressing) nextPull = frame + int(1.2 * rate);
        }
        game.tick(action, step);
        game.sounds.clear();
    }
    return {double(frame) / rate, game.score, game.tally.balls, game.tally.searches,
            game.phase == pinball::Arcade::Phase::Over};
}

bool sample(bool flips) {
    int over = 0, extra = 0, searches = 0, unfinished = 0, empty = 0;
    std::vector<double> times;
    for (int rate : {30, 50, 58, 59, 60, 61, 75, 90, 120, 144}) {
        for (int offset = -2; offset <= 3; ++offset) {
            const auto result = play(rate, offset, flips);
            times.push_back(result.seconds);
            if (result.seconds > 200) ++over;
            if (result.balls > 3) ++extra;
            if (result.score <= 0) ++empty;
            if (!result.finished) ++unfinished;
            searches += result.searches;
        }
    }
    std::sort(times.begin(), times.end());
    std::printf("%s, %zu rounds: median %.1fs, P90 %.1fs, max %.1fs, over 200s %d, extra balls %d, "
                "searches %d, no score %d, unfinished after 900s %d.\n",
                flips ? "Automatic flippers" : "Plunger only", times.size(), times[times.size() / 2],
                times[times.size() * 9 / 10], times.back(), over, extra, searches, empty, unfinished);
    return !empty && !unfinished;
}
}

int main() {
    const bool standard = sample(true);
    const bool released = sample(false);
    return standard && released ? 0 : 1;
}
