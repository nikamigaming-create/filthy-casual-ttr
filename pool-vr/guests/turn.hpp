#pragma once

// The watched exhibition has two actors. Only a challenge has a human
// opponent to take an unplayed shot. Never move a ball to solve a missed cue.
namespace guest_turn {
constexpr int VersusPete=13,VersusChet=14,Watch=15;
constexpr int Retries=2;
enum class Outcome { Retry, Pass, End };
constexpr bool humanChallenge(int invitation,int turn) {
    return turn==1 && (invitation==VersusPete || invitation==VersusChet);
}
constexpr Outcome onMiss(int mode,int invitation,int turn,int previousMisses) {
    if(previousMisses<Retries)return Outcome::Retry;
    if(mode==2||(mode==4&&humanChallenge(invitation,turn)))return Outcome::Pass;
    return Outcome::End;
}
// A delayed retry must not reach a new shooter or erase a hit. The standard
// referee alone handles actual strokes and their consequences.
constexpr bool canYield(int invitation,int turn,int currentShooter,int expectedShooter,
                        int shots,int plannedShot,int contact,bool busy,bool ending) {
    return humanChallenge(invitation,turn) && currentShooter>=0 && currentShooter==expectedShooter
        && shots>=0 && shots==plannedShot && contact!=shots && !busy && !ending;
}
}
