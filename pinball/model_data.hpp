// Made by models.py. Change the models in machine.py.
#pragma once
#include "layout.hpp"

namespace pinball::model {

constexpr char Letters[] = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789,.:'%+-!?";
constexpr int LineCells = 16, ScoreCells = 12, ShownBalls = 6;
constexpr float UnitsPerMetre = 70.0f, FieldHeight = 0.8f;
constexpr int FireCount = 14, SmokeCount = 16, FlashCount = 8;

// One of New Vegas's own models, by name. The game reads it from the player's files.
struct Miniature { const char* path; float x, y, z, turn, scale; const char* mover; };

}
