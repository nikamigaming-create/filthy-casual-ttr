// Plays Night Haul without New Vegas, over thousands of balls, and says whether it holds together.
//   pinball-night-haul.exe [games] [seed] [skill 0..1]      a line "FAILED ..." and exit code 1 when something is wrong
//   pinball-night-haul.exe shots                            which shot each place on a flipper makes
//   pinball-night-haul.exe trace <games> <seed>             writes where the ball was, for a picture
#include "../pinball/night_haul/game.hpp"
#include "pinball-play.hpp"
using namespace pinball;

// The insides of the islands, where no ball may ever be.
bool insideAnIsland(const Ball& ball) {
    const float x = ball.at.x, y = ball.at.y;
    const bool left = x > .090f && x < .180f && y > .860f && y < 1.030f, middle = x > .282f && x < .600f && y > .950f && y < 1.035f;
    return left || middle;
}

int main(int count, char** words) {
    const std::string wanted = count > 1 ? words[1] : "";
    night_haul::Game game;
    if (wanted == "shots") return printShots(night_haul::Layout);
    if (wanted == "trace") return trace(game, count > 2 ? atoi(words[2]) : 1, count > 3 ? unsigned(atoi(words[3])) : 1);

    bool good = playGames(game, count > 1 ? atoi(words[1]) : 300, count > 2 ? unsigned(atoi(words[2])) : 1, count > 3 ? float(atof(words[3])) : .75f, insideAnIsland, [](const Ball&) {});
    const auto& f = game.feats;
    good = allSeen(game, {{"hauls", f.hauls, true}, {"out of gas", f.parked, true}, {"tanks filled", f.tanks, true}, {"cargoes", f.cargoes, true}, {"rigs", f.rigs, true}, {"convoys", f.convoys, true}, {"coffees", f.coffees, true}, {"riders", f.riders, true},
                          {"to Flagstaff", f.delivered[0], true}, {"to Amarillo", f.delivered[1], true}, {"to St. Louis", f.delivered[2], true}, {"to Pittsburgh", f.delivered[3], true}, {"to the Capital", f.delivered[4], true},
                          {"last runs", f.lastRuns, true}, {"coast to coast", f.coastToCoast, false}}) && good;
    return verdict(good);
}
