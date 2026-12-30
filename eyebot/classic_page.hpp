#pragma once
#include "../nvse_function.hpp"
#include "classic_view.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

// The old Pip-Boy's four pages, in the worlds that had one. The world add-on brings its own list of places and maps,
// made on the player's computer from the player's games. Without one of those worlds nothing here is reachable.
namespace classic {
class Pip {
    struct Place { std::string name; float x{}, y{}; std::vector<unsigned char> tiles; };
    struct World { const char* key; Script* here{}; std::string title; int year{}, month{}, day{}; float middle[2]{}, half[2]{}; std::vector<Place> places; };
    World worlds[2]{{"FCF1"}, {"FCF2"}};
    World* world{};
    Scripts* api{};
    Script *hour{}, *passed{}, *health{}, *healthy{}, *rads{}, *fight{}, *rest{};
    View view_{};
    int shown = -1;            // The place whose automap fills the screen.
    double started = -1;       // Days on the game's clock when this world was first seen.
    float left = 0;            // Hours still to rest.
    uint64_t nextRest = 0, nextLook = 0;
    std::string said;
    static constexpr const char* choices[]{"Rest ten minutes", "Rest thirty minutes", "Rest one hour", "Rest two hours", "Rest four hours", "Rest until morning", "Rest until noon", "Rest until evening", "Rest until midnight", "Rest until healed"};

    float number(Script* s, float other = 0) const {
        Element e{};
        if (!s) return other;
        api->call(s, nullptr, nullptr, &e, 0);
        return e.type == 1 && std::isfinite(e.value.number) ? float(e.value.number) : other;
    }
    bool load(World& w) const {
        std::ifstream file("Data\\NVSE\\Plugins\\FilthyClassic\\" + std::string(w.key) + ".txt");
        std::string line;
        if (!std::getline(file, line) || line.rfind("fc-classic 1", 0)) return false;
        while (std::getline(file, line)) {
            std::istringstream in(line);
            std::string kind;
            in >> kind;
            if (kind == "title") w.title = line.substr(6);
            else if (kind == "opens") in >> w.year >> w.month >> w.day;
            else if (kind == "middle") in >> w.middle[0] >> w.middle[1];
            else if (kind == "half") in >> w.half[0] >> w.half[1];
            else if (kind == "place" && w.places.size() < 40) {
                Place p;
                std::string map;
                in >> p.x >> p.y >> map >> std::ws;
                std::getline(in, p.name);
                if (!in && p.name.empty()) continue;
                if (map.find_first_of("/\\:") != std::string::npos) continue;
                std::ifstream tiles("Data\\NVSE\\Plugins\\FilthyClassic\\" + map, std::ios::binary);
                p.tiles.resize(40000);
                if (!tiles.read(reinterpret_cast<char*>(p.tiles.data()), 40000)) p.tiles.clear();
                w.places.push_back(std::move(p));
            }
        }
        return !w.places.empty();
    }
    int inside(float x, float y) const {
        for (size_t i = 0; i < world->places.size(); ++i)
            if (std::abs(x - world->places[i].x) < world->half[0] + 350 && std::abs(y - world->places[i].y) < world->half[1] + 350) return int(i);
        return -1;
    }
    void date() {
        const double now = number(passed) ;
        if (started < 0) started = std::floor(now);
        constexpr int length[]{31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
        constexpr const char* months[]{"JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"};
        int y = world->year, m = std::clamp(world->month, 1, 12) - 1, d = world->day + int(std::floor(now) - started);
        for (;;) {
            const int most = length[m] + (m == 1 && y % 4 == 0 && (y % 100 || y % 400 == 0));
            if (d <= most) break;
            d -= most;
            if (++m == 12) { m = 0; ++y; }
        }
        sprintf_s(view_.date, "%s %02d %d", months[m], d, y);
        const float h = number(hour);
        const int minutes = std::clamp(int(h * 60), 0, 1439);
        sprintf_s(view_.clock, "%02d:%02d", minutes / 60, minutes % 60);
    }
    void row(const std::string& label, const std::string& value = {}) {
        if (view_.count >= int(sizeof(view_.rows) / sizeof(view_.rows[0]))) return;
        auto& r = view_.rows[view_.count++];
        strncpy_s(r.label, label.c_str(), _TRUNCATE);
        strncpy_s(r.value, value.c_str(), _TRUNCATE);
    }
    void begin(float hours) {
        if (number(fight) != 0) { said = "Not while enemies are near."; return; }
        left = std::clamp(hours, 0.f, 24.f);
        nextRest = 0;
        said = "Resting...  B stops";
    }

public:
    bool compile(Scripts& source) {
        api = &source;
        bool any = false;
        for (auto& w : worlds) {
            if (!load(w)) continue;
            w.here = source.expression((std::string("player.GetInWorldspace ") + w.key).c_str());
            any |= w.here != nullptr;
        }
        if (!any) return false;
        hour = source.expression("GameHour");
        passed = source.expression("GameDaysPassed");
        health = source.expression("player.GetAV Health");
        healthy = source.expression("player.GetPermanentActorValue Health");
        rads = source.expression("player.GetAV RadiationRads");
        fight = source.expression("player.IsInCombat");
        rest = fc::nvse::loadFunction(source, "Classic/Rest");
        return hour && health;
    }
    // Which of the old worlds the player stands in. Looks twice a second.
    bool present(uint64_t now) {
        if (!hour) return false;
        if (now >= nextLook) {
            nextLook = now + 500;
            World* found{};
            for (auto& w : worlds) if (w.here && number(w.here) != 0) { found = &w; break; }
            if (found != world) { world = found; shown = -1; started = -1; left = 0; view_ = {}; said.clear(); }
        }
        return world != nullptr;
    }
    // Which way the sticks and buttons moved. Returns false when the page has no more pages that way.
    bool turn(int direction) {
        const int to = view_.page + direction;
        if (to < 0 || to >= Pages) return false;
        view_.page = to;
        view_.selected = view_.first = 0;
        shown = -1;
        said.clear();
        return true;
    }
    void open(int page) { view_.page = std::clamp(page, 0, Pages - 1); view_.selected = view_.first = 0; shown = -1; said.clear(); }
    void move(int by) {
        if (view_.page == Automaps && shown >= 0) return;
        if (view_.count > 0) view_.selected = (view_.selected + by + view_.count) % view_.count;
    }
    // Returns true when there was something to go back from.
    bool back() {
        if (left > 0) { left = 0; said = "You wake up."; return true; }
        if (view_.page == Automaps && shown >= 0) { shown = -2; return true; }
        return false;
    }
    void choose() {
        if (!world) return;
        if (view_.page == Automaps) { if (shown >= 0) shown = -2; else if (view_.selected < int(world->places.size())) shown = view_.selected; }
        else if (view_.page == Rest && left <= 0) {
            const float h = number(hour);
            const auto until = [&](float to) { const float d = to - h; return d > .05f ? d : d + 24; };
            const float hours[]{1.f / 6, .5f, 1, 2, 4, until(8), until(12), until(18), until(24), 0};
            const int i = std::clamp(view_.selected, 0, 9);
            if (i < 9) begin(hours[i]);
            else {
                const float hurt = number(healthy) - number(health);
                if (hurt < 1) said = "You are already healed."; else begin(std::ceil(hurt / 12 * 4) / 4);
            }
        }
    }
    // Rest passes in quarter hours, always forward, so the game keeps up with its own clock.
    bool tick(uint64_t now) {
        if (left <= 0 || now < nextRest) return false;
        nextRest = now + 250;
        if (number(fight) != 0) { left = 0; said = "Something woke you."; return true; }
        const float step = std::min(left, .25f);
        Element result{};
        // The script reads each number as four bytes. A plain float would be widened to eight on the way.
        void* passing{};
        std::memcpy(&passing, &step, sizeof(step));
        if (!rest || !api->call(rest, nullptr, nullptr, &result, 1, passing)) { left = 0; said = "The alarm clock is not working."; return true; }
        left -= step;
        if (left <= .001f) { left = 0; said = "You feel rested."; }
        return true;
    }
    const View& refresh(float x, float y, float heading) {
        view_.on = world != nullptr;
        if (!world) return view_;
        date();
        const int page = view_.page, at = inside(x, y);
        view_.count = 0;
        view_.map = nullptr;
        view_.tileX = view_.tileY = -1;
        view_.heading = heading;
        view_.health = int(number(health));
        view_.healthy = int(number(healthy));
        view_.rads = int(number(rads));
        view_.working = left > 0;
        strncpy_s(view_.place, at >= 0 ? world->places[at].name.c_str() : "The wasteland", _TRUNCATE);
        std::string note = said;
        if (page == Status) {
            strncpy_s(view_.title, "STATUS", _TRUNCATE);
            row("Location", view_.place);
            row("Hit points", std::to_string(view_.health) + "/" + std::to_string(view_.healthy));
            row("Radiation", std::to_string(view_.rads));
            std::vector<std::pair<float, size_t>> near_;
            for (size_t i = 0; i < world->places.size(); ++i) if (int(i) != at) near_.push_back({std::hypot(world->places[i].x - x, world->places[i].y - y) / 70, i});
            std::sort(near_.begin(), near_.end());
            for (const auto& [far_, i] : near_) {
                char d[24];
                if (far_ < 1000) sprintf_s(d, "%d m", int(far_ / 10) * 10); else sprintf_s(d, "%.1f km", far_ / 1000);
                row(world->places[i].name, d);
            }
            if (note.empty()) note = world->title;
        } else if (page == Automaps) {
            if (shown == -1) { shown = at >= 0 && !world->places[at].tiles.empty() ? at : -2; view_.selected = std::max(0, at); }
            for (size_t i = 0; i < world->places.size(); ++i) row(world->places[i].name, int(i) == at ? "HERE" : "");
            if (shown >= 0 && !world->places[shown].tiles.empty()) {
                const auto& p = world->places[shown];
                strncpy_s(view_.title, p.name.c_str(), _TRUNCATE);
                view_.map = p.tiles.data();
                if (shown == at) {
                    // Back through the turn the world was built with, onto the old six-sided tiles.
                    const float px = (x - p.x) / 70, py = (y - p.y) / 70;
                    const float sx = px * .8660254f + py * .5f + world->middle[0], sz = px * .5f - py * .8660254f + world->middle[1];
                    view_.tileX = std::clamp(int(std::lround(-sx / .8660254f)), 0, 199);
                    view_.tileY = std::clamp(int(std::lround(sz + .5f * (view_.tileX % 2))), 0, 199);
                }
                note = "A all maps";
            } else { strncpy_s(view_.title, "AUTOMAPS", _TRUNCATE); note = "A shows the map"; }
        } else if (page == Archives) {
            strncpy_s(view_.title, "ARCHIVES", _TRUNCATE);
            row("No holodisks loaded.");
            note = "Holodisks you find are kept here.";
        } else {
            strncpy_s(view_.title, "ALARM CLOCK", _TRUNCATE);
            for (auto c : choices) row(c);
            if (note.empty()) note = "A rest";
        }
        view_.selected = std::clamp(view_.selected, 0, std::max(0, view_.count - 1));
        view_.first = std::clamp(view_.first, std::max(0, view_.selected - 7), view_.selected);
        view_.first = std::clamp(view_.first, 0, std::max(0, view_.count - 8));
        strncpy_s(view_.note, note.c_str(), _TRUNCATE);
        return view_;
    }
};
}
