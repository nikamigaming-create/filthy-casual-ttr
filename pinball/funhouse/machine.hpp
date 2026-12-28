// Astr0's Funhouse as one machine: the game, its little people and their stories.
#pragma once
#include "../machine.hpp"
#include "film.hpp"
#include "people.hpp"
#include "talk.hpp"

namespace pinball::funhouse {

class Machine final : public pinball::Machine {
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

    bool show(const Game& played, const Story& acted, scene::Vec eye, float pulled, float passed) {
        const bool changed = company.show(model, acted);
        model.TableView::show(acted.effects, eye);
        model.show(played, pulled, passed);
        return changed;
    }

public:
    Game& game() override { return rules; }
    TableView& view() override { return model; }
    Talk& talk() override { return voice; }

    void arrive() override { while (company.read()) {} }
    void leave() override { company.leave(), model.leave(); }
    void light() override { model.light(), company.light(); }
    std::vector<std::string> missing() const override {
        auto all = model.missing;
        all.insert(all.end(), company.wardrobe.missing.begin(), company.wardrobe.missing.end());
        return all;
    }

    bool show(Speaker& speaker, Form* here, scene::Vec eye, float pulled, float passed, double now) override {
        if (Take* const take = film.moment()) return show(take->game, take->story, eye, film.pull, passed);
        story.tick(rules, passed);
        tell(speaker, here, now);
        return show(rules, story, eye, pulled, passed);
    }
};
}
