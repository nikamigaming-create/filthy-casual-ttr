// A pinball table as a machine: balls, flippers, walls, bumpers and one rail through the air, at a fixed small step.
// It is told its layout and knows no table by name. It tells what happened; the table's own rules decide what that means.
#pragma once
#include "layout.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

namespace pinball {

struct Vec {
    float x = 0, y = 0;
};
inline Vec operator+(Vec a, Vec b) { return {a.x + b.x, a.y + b.y}; }
inline Vec operator-(Vec a, Vec b) { return {a.x - b.x, a.y - b.y}; }
inline Vec operator*(Vec a, float s) { return {a.x * s, a.y * s}; }
inline float dot(Vec a, Vec b) { return a.x * b.x + a.y * b.y; }
inline float length(Vec a) { return std::sqrt(dot(a, a)); }
inline Vec vec(data::Point p) { return {p.x, p.y}; }

constexpr float Step = 1.f / 2000;            // seconds
constexpr float Gravity = 9.81f;
constexpr float Radians = 3.14159265f / 180;
constexpr int MostBalls = 5;

namespace feel {                              // what makes it play well; found by playing
constexpr float Pull = 1.02f;                 // towards the player on the wood, m/s2
constexpr float WoodDrag = .055f;             // share of the speed lost in a second
constexpr float Rolling = 5.f / 7;            // a rolling ball speeds up less than a sliding one
constexpr float RailDrag = .10f;
constexpr float ChainSpeed = .42f;            // where a chain pulls a ball up a rail
constexpr float FlipperSpeed = 27.f, FlipperReturn = 17.f, FlipperPush = 2600.f;    // rad/s, rad/s, rad/s2
constexpr float BumperKick = 1.25f, SlingKick = 1.05f, SlingWakes = .22f;
constexpr float StrongestPlunge = 2.75f, WeakestPlunge = .55f;
constexpr float FastestBall = 5.f;
constexpr float SearchAfter = 3.5f;           // a ball that lies still for so long is shaken loose
}

enum class Where { Gone, Wood, Rail, Held };

struct Ball {
    Where where = Where::Gone;
    Vec at, speed;
    float height = 0, climb = 0;              // above the wood, while it falls
    float along = 0, pace = 0;                // on the rail
    int holder = -1;                          // the zone of the hole that holds it
    std::uint32_t inside = 0;                 // the zones it is in now
    float still = 0;                          // seconds without moving
};

enum class Happening { Hit, Entered, OntoRail, RolledBack, OverTheTop, OffRail, Drained, Search };
struct Event {
    Happening what;
    int which;                                // a part or a zone of this table, by its number
    int ball;
    float strength;                           // speed of the blow, m/s
};

struct Flipper {
    Vec pivot;
    float side = 1;                           // 1 points right (the left flipper), -1 points left
    float lift = data::FlipperRest * Radians; // angle above level
    float turning = 0;
    bool pressed = false;

    Vec tip() const { return pivot + Vec{side * std::cos(lift), std::sin(lift)} * data::FlipperLength; }
    bool up() const { return lift >= data::FlipperUp * Radians - .001f; }
    void move() {
        const float low = data::FlipperRest * Radians, high = data::FlipperUp * Radians;
        turning = pressed ? std::min(turning + feel::FlipperPush * Step, feel::FlipperSpeed) : std::max(turning - feel::FlipperPush * Step, -feel::FlipperReturn);
        lift += turning * Step;
        if (lift >= high) lift = high, turning = std::min(turning, 0.f);
        if (lift <= low) lift = low, turning = std::max(turning, 0.f);
    }
};

// Which walls and posts are near a place. Without it a step looks at all of them, for every ball.
class Nearby {
    static constexpr int Across = 16, Up = 32;
    static constexpr float Side = .05f;
    std::array<std::vector<short>, Across * Up> lines, rounds;

    static int column(float x) { return std::clamp(int(x / Side), 0, Across - 1); }
    static int row(float y) { return std::clamp(int(y / Side), 0, Up - 1); }
    static void enter(std::array<std::vector<short>, Across * Up>& cells, short what, Vec low, Vec high) {
        for (int y = row(low.y); y <= row(high.y); ++y)
            for (int x = column(low.x); x <= column(high.x); ++x) cells[y * Across + x].push_back(what);
    }

public:
    explicit Nearby(const data::Layout& layout) {
        constexpr float Reach = data::BallRadius + .012f;
        for (short k = 0; k < short(layout.lines.count); ++k) {
            const Vec a = vec(layout.lines[k].a), b = vec(layout.lines[k].b);
            enter(lines, k, {std::min(a.x, b.x) - Reach, std::min(a.y, b.y) - Reach}, {std::max(a.x, b.x) + Reach, std::max(a.y, b.y) + Reach});
        }
        for (short k = 0; k < short(layout.rounds.count); ++k) {
            const Vec at = vec(layout.rounds[k].at);
            const float reach = layout.rounds[k].radius + Reach;
            enter(rounds, k, at - Vec{reach, reach}, at + Vec{reach, reach});
        }
    }
    const std::vector<short>& linesAt(Vec p) const { return lines[row(p.y) * Across + column(p.x)]; }
    const std::vector<short>& roundsAt(Vec p) const { return rounds[row(p.y) * Across + column(p.x)]; }
};

// The rail as one line with a height: how far along each of its points lies, and which way it leads there.
class Rail {
    data::Row<data::Spot> track;
    std::vector<float> reached;

public:
    explicit Rail(data::Row<data::Spot> track) : track(track), reached(std::size_t(track.count)) {
        for (int k = 1; k < track.count; ++k) {
            const auto &a = track[k - 1], &b = track[k];
            reached[k] = reached[k - 1] + std::sqrt((b.x - a.x) * (b.x - a.x) + (b.y - a.y) * (b.y - a.y) + (b.z - a.z) * (b.z - a.z));
        }
    }
    float end() const { return reached.back(); }
    float at(int point) const { return reached[point]; }
    int piece(float along) const {
        const auto after = std::upper_bound(reached.begin() + 1, reached.end() - 1, along);
        return int(after - reached.begin()) - 1;
    }
    data::Spot place(float along) const {
        const int k = piece(along);
        const auto &a = track[k], &b = track[k + 1];
        const float share = std::clamp((along - reached[k]) / (reached[k + 1] - reached[k]), 0.f, 1.f);
        return {a.x + (b.x - a.x) * share, a.y + (b.y - a.y) * share, a.z + (b.z - a.z) * share};
    }
    data::Spot way(float along) const {
        const int k = piece(along);
        const auto &a = track[k], &b = track[k + 1];
        const float size = reached[k + 1] - reached[k];
        return {(b.x - a.x) / size, (b.y - a.y) / size, (b.z - a.z) / size};
    }
};

class Table {
public:
    const data::Layout& layout;
    std::array<Ball, MostBalls> balls;
    Flipper left{{data::LeftPivotX, data::PivotY}, 1}, right{{data::RightPivotX, data::PivotY}, -1};
    std::array<bool, MostParts> there;        // a dropped target or an open door is not there
    std::vector<Event> events;                // since they were last read
    const Rail rail;

    explicit Table(const data::Layout& layout) : layout(layout), rail(layout.rail.track), nearby(layout) { there.fill(true); }

    template<class Name> bool& part(Name which) { return there[std::size_t(which)]; }

    // A new ball in the shooter lane. Says which, or -1 when all are in play.
    int serve() {
        for (int k = 0; k < MostBalls; ++k) {
            if (balls[k].where != Where::Gone) continue;
            balls[k] = {};
            balls[k].where = Where::Wood;
            balls[k].at = {data::ShooterX, data::BallRest + .02f};
            return k;
        }
        return -1;
    }
    bool waiting(const Ball& ball) const { return ball.where == Where::Wood && ball.at.x > data::LaneWall && ball.at.y < data::BallRest + .012f; }
    bool ballWaits() const { return std::any_of(balls.begin(), balls.end(), [this](const Ball& ball) { return waiting(ball); }); }
    void plunge(float power) {
        for (auto& ball : balls)
            if (waiting(ball)) ball.speed = {0, feel::WeakestPlunge + (feel::StrongestPlunge - feel::WeakestPlunge) * std::clamp(power, 0.f, 1.f)};
    }
    // Lets go of a ball that a hole holds.
    void release(int which, Vec from, Vec speed) {
        auto& ball = balls[which];
        ball = {};
        ball.where = Where::Wood, ball.at = from, ball.speed = speed;
        ball.inside = zonesAt(ball);          // it does not fall into its own hole again at once
    }
    void nudge(Vec push) {
        for (auto& ball : balls)
            if (ball.where == Where::Wood) ball.speed = ball.speed + push;
    }
    int inPlay() const {
        return int(std::count_if(balls.begin(), balls.end(), [](const Ball& ball) { return ball.where != Where::Gone; }));
    }
    data::Spot place(const Ball& ball) const {
        if (ball.where == Where::Rail) return rail.place(ball.along);
        return {ball.at.x, ball.at.y, ball.height};
    }

    // Whether a ball can be seen: some holes swallow it.
    bool seen(const Ball& ball) const {
        return ball.where != Where::Gone && !(ball.where == Where::Held && layout.places[ball.holder].holds == data::Holds::Hidden);
    }

    void step() {
        left.move(), right.move();
        for (int k = 0; k < MostBalls; ++k) {
            if (balls[k].where == Where::Wood) roll(k);
            else if (balls[k].where == Where::Rail) ride(k);
        }
        for (int a = 0; a < MostBalls; ++a)
            for (int b = a + 1; b < MostBalls; ++b) meet(balls[a], balls[b]);
    }

private:
    const Nearby nearby;
    std::uint32_t chance = 2463534242u;

    float random() {                          // from 0 to 1
        chance ^= chance << 13, chance ^= chance >> 17, chance ^= chance << 5;
        return float(chance >> 8) / float(1 << 24);
    }
    void tell(Happening what, int which, int ball, float strength = 0) { events.push_back({what, which, ball, strength}); }

    std::uint32_t zonesAt(const Ball& ball) const {
        std::uint32_t inside = 0;
        for (int k = 0; k < layout.places.count; ++k) {
            const Vec away = ball.at - vec(layout.places[k].at);
            if (dot(away, away) < layout.places[k].radius * layout.places[k].radius) inside |= 1u << k;
        }
        return inside;
    }

    // Turns the ball back from a surface that may itself be moving. Returns the speed of the blow.
    static float bounce(Ball& ball, Vec out, float depth, Vec surface, float liveliness, float grip) {
        ball.at = ball.at + out * depth;
        Vec against = ball.speed - surface;
        const float blow = -dot(against, out);
        if (blow <= 0) return 0;
        const bool rolls = blow < .06f;       // it lies on the surface and rolls along it: no rebound, no rubbing
        const float back = rolls ? 0 : liveliness / (1 + .12f * blow);
        if (rolls) grip = 0;
        const Vec slide = against + out * blow;
        const float sliding = length(slide), lost = std::min(grip * (1 + back) * blow, sliding * 2 / 7);
        against = out * (back * blow) + (sliding > 1e-6f ? slide * ((sliding - lost) / sliding) : Vec{});
        ball.speed = against + surface;
        return blow;
    }

    void touchLines(int which) {
        auto& ball = balls[which];
        for (const short k : nearby.linesAt(ball.at)) {
            const auto& line = layout.lines[k];
            if (!there[std::size_t(line.part)]) continue;
            const Vec a = vec(line.a), way = vec(line.b) - a, from = ball.at - a;
            const float along = std::clamp(dot(from, way) / dot(way, way), 0.f, 1.f);
            const Vec away = from - way * along;
            const float far = length(away);
            if (far >= data::BallRadius || far < 1e-6f) continue;
            const bool onTheLeft = way.x * from.y - way.y * from.x > 0;
            if (line.oneWay && !onTheLeft) continue;
            const float lively = line.stuff == data::Stuff::Rubber ? .72f : line.stuff == data::Stuff::Steel ? .45f : .40f;
            const Vec out = away * (1 / far);
            const float blow = bounce(ball, out, data::BallRadius - far, {}, lively, line.stuff == data::Stuff::Rubber ? .25f : .08f);
            if (line.part == int(Part::None) || blow <= 0) continue;
            const bool sling = line.part == int(Part::LeftSling) || line.part == int(Part::RightSling);
            if (sling && blow < feel::SlingWakes) continue;
            if (sling) ball.speed = ball.speed + out * feel::SlingKick;
            if (blow > .10f) tell(Happening::Hit, line.part, which, blow);
        }
    }

    void touchRounds(int which) {
        auto& ball = balls[which];
        for (const short k : nearby.roundsAt(ball.at)) {
            const auto& post = layout.rounds[k];
            const Vec away = ball.at - vec(post.at);
            const float far = length(away), reach = post.radius + data::BallRadius;
            if (far >= reach || far < 1e-6f) continue;
            const Vec out = away * (1 / far);
            const float blow = bounce(ball, out, reach - far, {}, .65f, .15f);
            if (post.part == int(Part::None) || blow <= 0) continue;
            ball.speed = ball.speed + out * feel::BumperKick;
            tell(Happening::Hit, post.part, which, blow);
        }
    }

    void touchFlipper(Ball& ball, const Flipper& flipper) {
        const Vec way = flipper.tip() - flipper.pivot, from = ball.at - flipper.pivot;
        const float along = std::clamp(dot(from, way) / dot(way, way), 0.f, 1.f);
        const Vec away = from - way * along;
        const float far = length(away), reach = data::BallRadius + data::FlipperBase + (data::FlipperTip - data::FlipperBase) * along;
        if (far >= reach || far < 1e-6f) return;
        const Vec out = away * (1 / far), arm = way * along + out * (reach - data::BallRadius);
        const float turning = flipper.turning * flipper.side;
        bounce(ball, out, reach - far, Vec{-arm.y, arm.x} * turning, .42f, .30f);
    }

    void roll(int which) {
        auto& ball = balls[which];
        const Vec before = ball.at;
        ball.speed.y -= feel::Pull * Step;
        ball.speed = ball.speed * (1 - feel::WoodDrag * Step);
        const float fast = length(ball.speed);
        if (fast > feel::FastestBall) ball.speed = ball.speed * (feel::FastestBall / fast);
        ball.at = ball.at + ball.speed * Step;
        if (ball.height > 0 || ball.climb > 0) fall(ball);

        touchLines(which);
        touchRounds(which);
        if (ball.at.y < .40f) touchFlipper(ball, left), touchFlipper(ball, right);
        if (ball.at.x > data::LaneWall && ball.at.y < data::BallRest) ball.at.y = data::BallRest, ball.speed.y = std::max(0.f, -.25f * ball.speed.y - .02f);

        if (takesRail(ball)) {
            ball.where = Where::Rail, ball.along = .001f, ball.pace = ball.speed.y, ball.height = ball.climb = 0, ball.inside = 0, ball.still = 0;
            tell(Happening::OntoRail, 0, which, ball.pace);
            return;
        }
        if (ball.at.x < data::LaneWall && ball.at.y < data::Drain) {
            ball = {};
            tell(Happening::Drained, 0, which);
            return;
        }
        notice(which);
        search(which);
    }

    bool takesRail(const Ball& ball) const {
        const auto& way = layout.rail;
        return ball.speed.y > 0 && ball.at.y >= way.y && ball.at.y < way.y + .03f && std::abs(ball.at.x - way.x) < way.half;
    }

    static void fall(Ball& ball) {
        ball.climb -= Gravity * Step;
        ball.height += ball.climb * Step;
        if (ball.height > 0) return;
        ball.height = 0;
        ball.climb = ball.climb < -.35f ? -.30f * ball.climb : 0;
    }

    void notice(int which) {
        auto& ball = balls[which];
        const std::uint32_t inside = ball.height > .02f ? 0 : zonesAt(ball), fresh = inside & ~ball.inside;
        ball.inside = inside;
        if (!fresh) return;
        for (int k = 0; k < layout.places.count; ++k) {
            if (!(fresh >> k & 1)) continue;
            tell(Happening::Entered, k, which, length(ball.speed));
            if (layout.places[k].holds == data::Holds::No) continue;
            ball.where = Where::Held, ball.holder = k, ball.speed = {}, ball.at = vec(layout.places[k].at);
            return;
        }
    }

    void search(int which) {
        auto& ball = balls[which];
        const bool resting = length(ball.speed) < .03f && !waiting(ball) && !(ball.at.y < .40f && (left.pressed || right.pressed));
        ball.still = resting ? ball.still + Step : 0;
        if (ball.still < feel::SearchAfter) return;
        ball.still = 0;
        ball.speed = {random() * 1.2f - .6f, .3f + .6f * random()};
        tell(Happening::Search, 0, which);
    }

    void ride(int which) {
        auto& ball = balls[which];
        const float lift = rail.at(layout.rail.liftStart), top = rail.at(layout.rail.liftEnd), before = ball.along;
        const auto way = rail.way(ball.along);
        const float lean = data::Slope * Radians;
        ball.pace -= Gravity * feel::Rolling * (way.z * std::cos(lean) + way.y * std::sin(lean)) * Step;
        ball.pace -= feel::RailDrag * ball.pace * Step;
        if (ball.along > lift && ball.along < top) ball.pace = std::max(ball.pace, feel::ChainSpeed);
        ball.along += ball.pace * Step;
        if (before < top && ball.along >= top) tell(Happening::OverTheTop, 0, which, ball.pace);
        if (ball.along <= 0) {
            const float back = std::min(ball.pace, -.05f);
            ball.where = Where::Wood, ball.at = {layout.rail.x, layout.rail.y - .001f}, ball.speed = {0, back}, ball.height = ball.climb = 0;
            tell(Happening::RolledBack, 0, which, -back);
        } else if (ball.along >= rail.end()) {
            const auto end = rail.place(rail.end()), last = rail.way(rail.end());
            ball.where = Where::Wood, ball.at = {end.x, end.y}, ball.height = end.z;
            ball.speed = Vec{last.x, last.y} * (ball.pace * .55f), ball.climb = last.z * ball.pace * .55f;
            tell(Happening::OffRail, 0, which, ball.pace);
        }
    }

    void meet(Ball& a, Ball& b) const {
        if (a.where == Where::Rail && b.where == Where::Rail) {
            Ball &first = a.along > b.along ? a : b, &second = a.along > b.along ? b : a;
            const float close = 2 * data::BallRadius - (first.along - second.along);
            if (close <= 0) return;
            second.along -= close;
            if (second.pace > first.pace) std::swap(first.pace, second.pace);
            return;
        }
        if (a.where != Where::Wood || b.where != Where::Wood || std::abs(a.height - b.height) > data::BallRadius) return;
        const Vec between = b.at - a.at;
        const float far = length(between);
        if (far >= 2 * data::BallRadius || far < 1e-6f) return;
        const Vec out = between * (1 / far);
        const float overlap = data::BallRadius - far / 2, closing = dot(a.speed - b.speed, out);
        a.at = a.at - out * overlap, b.at = b.at + out * overlap;
        if (closing <= 0) return;
        const Vec push = out * (closing * .95f);
        a.speed = a.speed - push, b.speed = b.speed + push;
    }
};
}
