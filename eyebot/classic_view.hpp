#pragma once
#include <cstdint>

// The Fallout 1 and 2 pages of the Wrist-Boy: what they show, as a plain copy.
namespace classic {
enum Page : int { Status, Automaps, Archives, Rest, Pages };
struct Line { char label[40]{}, value[24]{}; };
struct View {
    bool on = false;
    int page = Status, selected = 0, count = 0, first = 0;
    char title[40]{}, note[96]{}, place[40]{}, date[24]{}, clock[12]{};
    int health = 0, healthy = 0, rads = 0;
    Line rows[40]{};
    // 200 x 200 tiles. Loaded once and kept for the whole run.
    const unsigned char* map = nullptr;
    int tileX = -1, tileY = -1;
    float heading = 0;
    bool working = false;
};
}
