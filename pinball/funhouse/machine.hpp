// Astr0's Funhouse as one machine: the game, its little people and their stories.
#pragma once
#include "../pinball_machine.hpp"
#include "film.hpp"
#include "people.hpp"
#include "talk.hpp"

namespace pinball::funhouse {

class Machine final : public PinballMachine {
    Game rules;
    View model;
    Talk voice;
    Story story;
    Company company;
    Film film;

    void tell(Speaker& speaker, Form* here, double now) {
        for (const auto& line : story.lines) voice.later(line.voice, line.length, now);
        for (const auto& shot : story.shots) speaker.shot(here, shot.laser);
        if (story.explosions) speaker.boom(here);
        if (story.nukes) speaker.miniNuke(here);
        if (story.bigNukes) speaker.bigNuke(here);
        story.lines.clear(), story.shots.clear();
        story.explosions = story.nukes = story.bigNukes = 0;
    }

    bool show(const Game& played, const Story& acted, scene::Vec eye, float drawn, float passed) {
        const bool changed = company.show(model, acted);
        model.TableView::show(acted.effects, eye);
        model.show(played, drawn, passed);
        return changed;
    }

public:
    Game& game() override { return rules; }
    TableView& view() override { return model; }
    Talk& talk() override { return voice; }

    // Wardrobe::model also loads on demand if a scene starts before its turn.
    bool readAhead() override { return company.read(); }
    void leave() override { company.leave(), model.leave(); }
    void light() override { model.light(), company.light(); }
    std::vector<std::string> missing() override {
        auto all = model.missing;
        all.insert(all.end(), company.wardrobe.missing.begin(), company.wardrobe.missing.end());
        return all;
    }

    bool show(Speaker& speaker, Form* here, scene::Vec eye, float passed, double now) override {
        hearBalls(speaker, here, now);
        if (Take* const take = film.moment()) return show(take->game, take->story, eye, film.pull, passed);
        story.tick(rules, passed);
        tell(speaker, here, now);
        return show(rules, story, eye, pulled, passed);
    }
};
}
