#pragma once
// Sunny's or a guest's stroke while nobody is looking at them.
namespace pool_unseen {

// Seconds on their idle clock. Every measured stroke met the white between 4.6230 and 4.6285.
constexpr float Contact=4.63f,StrokeOver=5.1f;
constexpr float Frozen=.48f;      // A hand this long without movement is not being animated.

// `lastMoved` is the last time on that clock at which the hand was seen to move.
inline bool meets(float clock,float lastMoved){
 return clock>=Contact&&clock<StrokeOver&&clock-lastMoved>=Frozen;
}

}
