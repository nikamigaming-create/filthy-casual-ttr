// Dresses the actors of story.hpp in New Vegas's own clothes, heads, hats and guns, and moves their bones.
// The game reads all of it from the player's own files; a person is a few of its models hung together, very small.
#pragma once
#include "story.hpp"
#include "view.hpp"
#include <string>
#include <unordered_map>
#include <vector>

namespace pinball::funhouse {

struct Clothes {
    const char *suit, *head, *hat, *gun;
    bool woman = false, robot = false;         // a robot is one piece and does not bend
    float size = 1;
};

inline const Clothes& clothesOf(Role role) {
    static constexpr const char *Man = "Characters\\Head\\HeadHuman.NIF", *Woman = "Characters\\Head\\HeadFemale.NIF";
    static constexpr const char *Cowboy = "weapons\\2handrifle\\CowboyRepeater.NIF", *Varmint = "weapons\\2handrifle\\VarmintRifle.nif", *Service = "weapons\\2handautomatic\\ServiceRifle.NIF",
                                *Hunting = "weapons\\2handrifle\\huntingrifle.nif", *AntiMateriel = "weapons\\2handrifle\\antimaterialRifle.NIF", *Magnum = "weapons\\1handpistol\\357revolver.NIF",
                                *NineMm = "weapons\\1handpistol\\9mm.NIF", *Maria = "weapons\\1handpistol\\9mmUnique.nif", *Dynamite = "weapons\\1handgrenadethrow\\dynamite.NIF",
                                *Machete = "weapons\\1handmelee\\machete.nif", *Gladius = "weapons\\1handmelee\\gladiusmachete.NIF";
    static const Clothes wardrobe[int(Role::Count)] = {
        {"Armor\\LeatherArmor\\F\\OutfitF.NIF", Woman, "armor\\headgear\\cowboyhat\\CowboyHat2.nif", Varmint, true},                          // Sunny
        {"Armor\\WastelandSettler01\\M\\Outfit.NIF", Man, "armor\\headgear\\cowboyhat\\CowboyHat.nif", Cowboy},                             // Settler
        {"armor\\powdergang\\powdergang01.NIF", Man, "Characters\\Hair\\HairMessy01.NIF", Magnum},                                         // Ganger1
        {"armor\\powdergang\\powdergang02.NIF", Man, "Characters\\Hair\\HairRaiderMid.NIF", NineMm},                                       // Ganger2
        {"armor\\powdergang\\powdergang03.NIF", Man, "Characters\\Hair\\HairRaiderSpike.NIF", Dynamite},                                   // Dynamiter
        {"armor\\vaultsuit\\m\\outfit.nif", Man, "armor\\headgear\\cowboyhat\\Cowboy_hat_05.NIF", NineMm},                                  // Courier
        {"creatures\\NVSecuritron\\NVSecuritron.NIF", nullptr, nullptr, nullptr, false, true, .62f},                                     // Securitron
        {"armor\\1950stylesuit\\m\\NV_Outfit_Benny.NIF", Man, "Characters\\Hair\\HairMessy02.NIF", Maria},                                 // Benny
        {"Armor\\1950StyleSuit\\M\\Outfit.NIF", Man, "Characters\\Hair\\HairMessy03.NIF", NineMm},                                         // Chairman
        {"armor\\troupers\\ArmorNVNCRTrooper.NIF", Man, "armor\\headgear\\TrooperHelmet\\TrooperHelm.NIF", Service},                         // Trooper
        {"Armor\\RaiderArmor01\\M\\Outfit.NIF", Man, "armor\\headgear\\fiendhelmet\\fiendhelmet.NIF", Magnum},                                      // Raider1
        {"Armor\\RaiderArmor02\\outfitM.NIF", Man, "armor\\headgear\\fiendhelmet\\fiendhelmet02.NIF", Hunting},                             // Raider2
        {"Creatures\\Protectron\\protectron.nif", nullptr, nullptr, nullptr, false, true, .95f},                                         // PrimmSlim
        {"armor\\powdergang\\powdergang04.NIF", Man, "Characters\\Hair\\HairMessy02.NIF", Magnum},                                         // Convict
        {"armor\\Boone\\boone01.NIF", Man, "armor\\headgear\\red beret\\red_beret.nif", Hunting},                                           // Boone
        {"armor\\combatranger\\combatranger.NIF", nullptr, "armor\\headgear\\combatrangerhelmet\\combatrangerhelmet.NIF", AntiMateriel},     // Ranger
        {"armor\\legion\\legionRecruit.NIF", Man, "armor\\headgear\\legionhelmets\\legionBandana.NIF", Machete},                            // Legionary1
        {"armor\\legion\\legionPrime.NIF", Man, "armor\\headgear\\legionhelmets\\legionFeatherhead01.NIF", NineMm},                         // Legionary2
        {"armor\\LegateArmor\\LegateArmor.NIF", Man, "armor\\headgear\\Legatehelm\\Legatehelm.NIF", Gladius, false, false, 1.25f},                     // Lanius
    };
    return wardrobe[int(role)];
}

// One read of each file; everybody wears copies of it.
class Wardrobe {
    std::unordered_map<std::string, void*> models;
    std::vector<std::string> wanted;

public:
    std::vector<std::string> missing;
    ~Wardrobe() { clear(); }
    void clear() {
        for (auto& [path, model] : models) scene::release(model);
        models.clear(), wanted.clear(), missing.clear();
    }
    void* model(const char* path) {
        const auto found = models.find(path);
        if (found != models.end()) return found->second;
        void* const made = native::model(path);
        if (made) scene::retain(made);
        else missing.push_back(path);
        return models[path] = made;
    }
    void* copy(const char* path) {
        void* const original = path ? model(path) : nullptr;
        return original ? native::copyOf(original) : nullptr;
    }
};

class Person {
    struct Joint { void* node; int bone; Transform home; };
    void* place = nullptr;                     // carries all the rest: where the person stands, how large, how turned
    std::vector<void*> models;                 // the clothes, each with bones of its own
    std::vector<Joint> joints;
    std::vector<void*> skins;
    void *hat = nullptr, *gun = nullptr;
    bool robot = false;

    static figure::V v(scene::Vec p) { return {p.x, p.y, p.z}; }
    static scene::Vec v(figure::V p) { return {p.x, p.y, p.z}; }
    static Transform transform(const figure::Rigid& r, float scale = 1) {
        Transform t{};
        const figure::V axes[3] = {r.x, r.y, r.z};
        for (int c = 0; c < 3; ++c) t.r[0][c] = axes[c].x, t.r[1][c] = axes[c].y, t.r[2][c] = axes[c].z;
        t.p = v(r.at), t.scale = scale;
        return t;
    }
    static figure::Rigid rigid(const Transform& t) {
        return {{t.r[0][0], t.r[1][0], t.r[2][0]}, {t.r[0][1], t.r[1][1], t.r[2][1]}, {t.r[0][2], t.r[1][2], t.r[2][2]}, v(t.p)};
    }

    // Wounds that only show on a body that has lost a limb. The outfits bring them along.
    static bool isWound(void* node) {
        std::string name = scene::name(node);
        std::transform(name.begin(), name.end(), name.begin(), [](unsigned char letter) { return char(std::tolower(letter)); });
        return name.find("meat") != name.npos || name.find("gorecap") != name.npos || name.find("limbcap") != name.npos || name.find("bodycap") != name.npos;
    }
    void sort(void* node, bool top) {
        if (!node) return;
        if (isWound(node)) native::hide(node, true);
        native::hideWounds(node);
        if (!reinterpret_cast<void*(__thiscall*)(void*)>(scene::field<void**>(node, 0)[3])(node)) return;
        if (!top && !std::strncmp(scene::name(node), "Bip01", 5)) joints.push_back({node, figure::boneOf(scene::name(node)), scene::local(node)});
        const auto children = scene::field<void**>(node, 0xA0);
        for (unsigned k = 0; children && k < scene::field<unsigned short>(node, 0xA6); ++k) sort(children[k], false);
    }
    void light(void* model) {
        native::meetTheLamps(model);
        native::everything(model, [this](void* shape) { native::litByTable(shape, robot || std::find(skins.begin(), skins.end(), shape) != skins.end()); });
    }
    void* wear(Wardrobe& wardrobe, const char* path) {
        void* const model = wardrobe.copy(path);
        if (!model) return nullptr;
        scene::retain(model);
        native::everything(model, native::withoutBody);
        scene::moveParent(model, place);
        scene::release(model);
        native::move(model, transform({}));
        native::everything(model, [this](void* shape) { if (native::plainSkin(shape)) skins.push_back(shape); });
        light(model);
        models.push_back(model);
        return model;
    }

public:
    Role role = Role::Count;

    void dress(Wardrobe& wardrobe, void* where, Role wanted) {
        const Clothes& clothes = clothesOf(wanted);
        role = wanted, place = where, robot = clothes.robot;
        for (const char* const path : {clothes.suit, clothes.head, clothes.head ? clothes.woman ? "Characters\\_Male\\FemaleLeftHand.NIF" : "characters\\_Male\\LeftHand.nif" : nullptr,
                                       clothes.head ? clothes.woman ? "Characters\\_Male\\FemaleRightHand.NIF" : "characters\\_Male\\RightHand.nif" : nullptr})
            if (void* const model = wear(wardrobe, path)) sort(model, true);
        if (void* const model = wear(wardrobe, clothes.hat)) {
            const auto before = joints.size();
            sort(model, true);
            if (joints.size() == before) hat = model;      // most hats have no bones and sit on the head's place
        }
        gun = wear(wardrobe, clothes.gun);
    }
    void undress() {
        for (void* const model : models) scene::moveParent(model, nullptr);
        models.clear(), joints.clear(), skins.clear();
        hat = gun = nullptr, role = Role::Count;
    }

    void light() { for (void* const model : models) light(model); }

    void show(const Actor& a) {
        const bool seen = a.doing != Actor::Doing::Away;
        native::hide(place, !seen);
        if (!seen) return;
        const float scale = PersonScale * clothesOf(role).size, sink = a.doing == Actor::Doing::Lies ? std::max(0.f, a.since - 1.2f) * .02f : 0;
        const bool down = a.doing == Actor::Doing::Falls || a.doing == Actor::Doing::Flies || a.doing == Actor::Doing::Lies;
        Transform to = transform(Story::standing(a, robot), scale);
        to.p = to.p * scale + scene::Vec{a.at.x, a.at.y, a.at.z - sink} * Units;
        scene::local(place) = to;

        if (!robot) {
            const figure::Body body = figure::pose(Story::stance(a));
            for (const auto& joint : joints) {
                const Transform bent = transform(body.bones[std::size_t(joint.bone)] * rigid(joint.home), joint.home.scale);
                scene::local(joint.node) = bent;
            }
            if (hat) scene::local(hat) = transform(body.bones[figure::HeadBone] * figure::shift({0, .4f, 112.8f}));
            if (gun) {
                native::hide(gun, down);
                scene::local(gun) = transform(body.gun);
            }
        }
        scene::update(place);
    }
};

// Everybody on the table.
class Company {
    static constexpr int People = Story::Defenders + Story::Attackers;
    std::array<Person, People> people;
    int nextToRead = 0;

public:
    Wardrobe wardrobe;

    // Reads one person's clothes; says whether more are waiting.
    bool read() {
        if (nextToRead >= int(Role::Count)) return false;
        const Clothes& clothes = clothesOf(Role(nextToRead++));
        for (const char* const path : {clothes.suit, clothes.head, clothes.hat, clothes.gun}) if (path) wardrobe.model(path);
        return true;
    }
    void leave() {
        for (auto& person : people) person.undress(), person = {};
        wardrobe.clear();
        nextToRead = 0;
    }
    void light() { for (auto& person : people) person.light(); }
    // Says whether somebody has just put on other clothes.
    bool show(const TableView& view, const Story& story) {
        bool changed = false;
        for (int k = 0; k < People; ++k) {
            Person& person = people[std::size_t(k)];
            const Actor& actor = story.actors[std::size_t(k)];
            void* const place = view.part("Person" + std::to_string(k));
            if (!place) continue;
            if (person.role != actor.role) {
                if (changed) continue;                 // one a frame, so that none of them takes long
                person.undress();
                person.dress(wardrobe, place, actor.role);
                changed = true;
            }
            person.show(actor);
        }
        return changed;
    }
};
}
