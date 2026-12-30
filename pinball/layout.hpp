// How a table is described to the program: walls, posts, places that notice a ball, and one rail through the air.
// Every table brings its own description, made by kit.py; what it shares with the others has the same number in all of them.
#pragma once
#include "table_sizes.hpp"
#include <cstddef>

namespace pinball::data {

template<class T> struct Row {
    const T* first = nullptr;
    int count = 0;

    constexpr Row() = default;
    template<std::size_t N> constexpr Row(const T (&all)[N]) : first(all), count(int(N)) {}
    constexpr const T* begin() const { return first; }
    constexpr const T* end() const { return first + count; }
    constexpr const T& operator[](int which) const { return first[which]; }
};

enum class Stuff { Steel, Rubber, Wood };
enum class Holds { No, Hidden, Seen };           // a hole that keeps the ball, out of sight or not

struct Point { float x, y; };
struct Spot { float x, y, z; };
struct Line { Point a, b; Stuff stuff; int part; bool oneWay; };
struct Round { Point at; float radius; int part; };
struct Place { Point at; float radius; Holds holds; };
struct Rail { Row<Spot> track; float x, y, half; int liftStart, liftEnd; };       // where it takes a ball, and where its chain pulls

struct Layout {
    Row<Line> lines;
    Row<Round> rounds;
    Row<Place> places;
    Rail rail;
    int lamps;
};
}

namespace pinball {
// The first names of every table's own lists, in the order of kit.py.
enum class Part { None, LeftSling, RightSling, ShooterGate, LoopGate, Bumper1, Bumper2, Bumper3, FirstOwn };
enum class Zone { TopLane1, TopLane2, TopLane3, LeftOutlane, LeftInlane, RightInlane, RightOutlane, LeftLoop, RightLoop, Kickback, ShooterTop, FirstOwn };
enum class Lamp { TopLane1, TopLane2, TopLane3, LeftLoop, RightLoop, Kickback, LeftInlane, RightInlane, RightOutlane, ShootAgain, Bonus2, Bonus3, Bonus4, Bonus5, Bonus6, DoubleScore, ExtraBall, Combo, FirstOwn };
enum class Picture { None, Title, Tilt, FirstOwn };
constexpr int MostParts = 32, MostZones = 32;
}
