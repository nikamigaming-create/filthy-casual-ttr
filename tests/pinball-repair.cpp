// No game required. Exercise the exact placement gate and the inventory transaction.
#include "../pinball/repair.hpp"
#include <cstdio>
#include <map>

namespace {
using namespace pinball::repair;
int failures = 0;

void check(bool good, const char* what) {
    if (!good) ++failures, std::printf("FAILED %s\n", what);
}

struct Inventory {
    std::map<unsigned, int> items;
    int working = 0, attempts = 0;
    unsigned refuse = 0, unreadable = 0;
    bool saveFails = false, refundFails = false;

    int repaired() const { return working; }
    bool markRepaired() {
        if (saveFails) return false;
        working = 1;
        return true;
    }
    int count(unsigned part) { return part == unreadable ? -1 : items[part]; }
    void take(unsigned part) {
        ++attempts;
        if (part != refuse) --items[part];
    }
    void putBack(unsigned part) { if (!refundFails) ++items[part]; }
};

void exercise(const Recipe& recipe) {
    const unsigned ref = 0x3C000000 | recipe.placement;
    check(forMachine(ref, recipe.base, 0x3C) == &recipe, "the room's original placement is broken");
    check(!forMachine(ref, recipe.base, 0x3D), "same number in another mod still works");
    check(!forMachine(ref, 0, 0x3C), "a replacement base does not inherit a repair");
    check(!forMachine(ref + 0x100, recipe.base, 0x3C), "other cabinets of that kind still work");
    check(!forMachine(0xFF000000 | recipe.placement, recipe.base, 255), "missing room never breaks dynamic references");
    check(!forMachine(recipe.placement, recipe.base, 0), "missing index never breaks a base game reference");
    check(forMachine(0xFE000000 | recipe.placement, recipe.base, 254) == &recipe, "high load indices also work");

    for (unsigned mask = 1; mask < 8; ++mask) {
        Inventory inventory;
        for (std::size_t k = 0; k < recipe.parts.size(); ++k) inventory.items[recipe.parts[k]] = mask & (1u << k) ? 0 : 1;
        const auto before = inventory.items;
        const auto attempt = install(recipe, inventory);
        check(attempt.result == Result::Missing && attempt.missing == mask, "list exactly the missing pieces");
        check(!inventory.working && inventory.attempts == 0 && inventory.items == before, "never take an incomplete set");
    }

    Inventory full;
    for (auto part : recipe.parts) full.items[part] = 2;
    check(full.items.size() == 3, "each recipe needs three distinct parts");
    full.items[0xF] = 20;
    for (auto part : recipe.parts) {
        Inventory blocked = full;
        blocked.refuse = part;
        check(install(recipe, blocked).result == Result::Failed && blocked.items == full.items && !blocked.working, "a blocked part returns earlier parts");
        Inventory unknown = full;
        unknown.unreadable = part;
        check(install(recipe, unknown).result == Result::Failed && !unknown.attempts, "missing form or count cannot start repair");
    }
    Inventory broken = full;
    broken.saveFails = true;
    check(install(recipe, broken).result == Result::Failed && broken.items == full.items && !broken.working, "a failed mark returns all parts");
    broken.refundFails = true;
    check(install(recipe, broken).result == Result::RefundFailed, "a failed refund must be reported");
    Inventory unknown = full;
    unknown.working = -1;
    check(install(recipe, unknown).result == Result::Failed && !unknown.attempts, "unreadable save mark does not risk a second debit");

    Inventory ready = full;
    check(install(recipe, ready).result == Result::Repaired && ready.working == 1, "full set repairs one placement");
    for (auto part : recipe.parts) check(ready.count(part) == 1, "take exactly one of a stack");
    check(ready.count(0xF) == 20 && !full.working, "no cap charge or change to any other machine");
    const auto after = ready.items;
    check(install(recipe, ready).result == Result::AlreadyWorking && ready.items == after, "a repeated activation cannot pay twice");
}
}

int main() {
    using namespace pinball;
    check(!repair::forMachine(0x3C000801, forms::Funhouse, 0x3C), "the saloon machine stays playable");
    check(repair::forMachine(0x3C000810, forms::Funhouse, 0x3C) == &repair::recipes[0], "Funhouse first");
    check(repair::forMachine(0x3C000811, forms::NightHaul, 0x3C) == &repair::recipes[1], "Night Haul second");
    check(repair::forMachine(0x3C000812, forms::ScrapBoxers, 0x3C) == &repair::recipes[2], "Scrap Boxers third");
    for (const auto& recipe : repair::recipes) exercise(recipe);
    std::printf("Cabinet repairs: %s\n", failures ? "FAILED" : "good");
    return failures != 0;
}
