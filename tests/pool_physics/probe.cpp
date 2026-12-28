// Numeric probe only. Checks and tolerances live in run.py. No game process.
#include "planner.hpp"
#include "cue.hpp"
#include "shot_input.hpp"
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>

static_assert(sizeof(void*) == 4, "Run the audit against the x86 build");
constexpr double dt = 1. / 120.;
constexpr double radians = 3.141592653589793 / 180.;

// The legacy conversion was inline in plugin.cpp, outside the standalone API.
// Keep the fallback labelled so it can never be mistaken for a runtime check.
float transfer(float pace, float scale) {
#ifdef POOLCUE_PHYSICAL_SPEED
    return poolcue::ballSpeed(pace, scale);
#else
    return std::clamp(pace * 70.f * 13.5f / scale, 180.f, 1600.f);
#endif
}

void simulate(bool firstOnly, bool physical=false) {
    double x, y, speed, degrees, tx, ty;
    std::cin >> x >> y >> speed >> degrees >> tx >> ty;
    poolplan::Table balls{};
    if (physical) {
        double scale;
        std::cin >> scale;
        balls.sizeForWorld(scale);
    }
    const poolplan::V direction{std::cos(degrees*radians), std::sin(degrees*radians)};
    balls[0] = {{x,y},direction*speed,true};
    if (tx >= 0.) balls[1] = {{tx,ty},{},true};
    poolplan::Result result{};
    result.pockets.fill(-1);
    double depart = 999., hitTime = -1.;
    int ticks = 0;
    bool moving = true;
    while (ticks < 3600 && moving) {
        moving = poolplan::step(balls, dt, &result);
        ++ticks;
        if (hitTime < 0. && (result.firstHit >= 0 || result.banks || result.pockets[0] >= 0)) {
            hitTime = ticks * dt;
            if (result.firstHit == 1 && result.banksBeforeHit == 0 && poolplan::length(balls[1].v) > 0.)
                depart = std::atan2(balls[1].v.y, balls[1].v.x) / radians;
            if (firstOnly) break;
        }
    }
    std::cout << ticks*dt << ' ' << moving << ' ' << balls[0].p.x << ' ' << balls[0].p.y
              << ' ' << balls[1].p.x << ' ' << balls[1].p.y << ' ' << result.banks
              << ' ' << result.pockets[0] << ' ' << result.pockets[1]
              << ' ' << hitTime << ' ' << depart << '\n';
}

void pocket() {
    double x, speed;
    std::cin >> x >> speed;
    poolplan::Table table{};
    table[0] = {{x,35.},{},true};
    const auto result = poolplan::predict(table, {0.,-1.}, speed);
    std::cout << result.pockets[0] << ' ' << result.end[0].p.x << ' ' << result.end[0].p.y << '\n';
}

void squeeze() {
    float peak;
    unsigned interval, hold;
    std::cin >> peak >> interval >> hold;
    poolcue::SqueezeShot shot;
    unsigned now = 100;
    shot.sample(0, now, true);
    for (unsigned i = 1; i <= 8; ++i) {
        now += interval;
        shot.sample(peak * i / 8.f, now, true);
    }
    for (unsigned i = 0; i < hold; ++i) {
        now += 10;
        shot.sample(peak, now, true);
    }
    const float pace = shot.sample(0, now + 10, true);
    const float repeat = shot.sample(0, now + 20, true);
    std::cout << pace << ' ' << repeat << ' ' << transfer(pace, 1.f) << '\n';
}

void stroke() {
    float speed, hz, side;
    std::cin >> speed >> hz >> side;
    // Native cue endcap centre, using plugin.cpp's unit-scale radius in metres.
    constexpr float radius = (2.66666675f + .51f) / 70.f;
    poolcue::Stroke shot;
    int hits = 0;
    float measured = 0;
    auto sample = [&](float x) {
        float v = shot.update({x,side,0}, {1,0,0}, {}, 1.f/hz, true, radius);
        if (v > 0) { ++hits; measured = v; }
    };
    sample(-.16f);
    sample(-.16f);
    // Preserve a whole frame's displacement even if it ends past the ball.
    for (float x = -.16f; x < .06f; x += speed/hz) sample(x + speed/hz);
    std::cout << hits << ' ' << measured << '\n';
}

void trace() {
    unsigned frames;
    std::cin >> frames;
    poolcue::Stroke shot;
    unsigned hits=0;
    float speed=0;
    for (unsigned i=0;i<frames;i++) {
        poolcue::V p{},axis{};
        float delta;
        std::cin >> delta >> p.x >> p.y >> p.z >> axis.x >> axis.y >> axis.z;
        constexpr float radius=(2.66666675f+.51f)/70.f;
        const auto v=shot.update(p,axis,{},delta,true,radius);
        // Each saved excerpt starts after the original withdrawal.
        if (!i) shot.armed=true;
        if (v>0) { ++hits; speed=v; }
    }
    std::cout << hits << ' ' << speed << '\n';
}

// Feed the retail x86 header exactly the vectors sampled by the released
// native plugin, including the separately tracked rear hand.
void tracked(){
    unsigned count;
    std::cin >> count;
    poolcue::Stroke shot;
    unsigned hits=0;
    float speed=0;
    for(unsigned i=0;i<count;i++){
        float seconds,radius;
        poolcue::V p{},axis{},rear{},ball{};
        std::cin >> seconds >> radius >> p.x >> p.y >> p.z
                 >> axis.x >> axis.y >> axis.z >> rear.x >> rear.y >> rear.z
                 >> ball.x >> ball.y >> ball.z;
        const float v=shot.update(p,axis,ball,seconds,true,radius,&rear);
        if(v>0){++hits;speed=v;}
    }
    std::cout << hits << ' ' << speed << '\n';
}

int main() {
    std::cout << std::setprecision(12);
    std::string action;
    while (std::cin >> action) {
        if (action == "play") simulate(false);
        else if (action == "world") simulate(false,true);
        else if (action == "first") simulate(true);
        else if (action == "pocket") pocket();
        else if (action == "squeeze") squeeze();
        else if (action == "stroke") stroke();
        else if (action == "trace") trace();
        else if (action == "tracked") tracked();
        else if (action == "transfer") {
            float speed, scale;
            std::cin >> speed >> scale;
            std::cout << transfer(speed, scale) << ' '
#ifdef POOLCUE_PHYSICAL_SPEED
                      << 1
#else
                      << 0
#endif
                      << '\n';
        } else return 2;
        if (!std::cin) return 2;
    }
}
