// The machines of Astr0's Funhouse in New Vegas: use one, play it, leave it. What each of them is lies in a folder of its own.
// Any number of them may stand anywhere: this file finds them, gives each its light, and hands the player's hands to the one in use.
#include "../flat_script.hpp"
#include "../workshop-native-adapter.hpp"
#undef near                                    // Windows still has these two words from its first days
#undef far
#include "forms.hpp"
#include "repair.hpp"
#include <filesystem>
#include <memory>
#include <sstream>
#include "../layer_discovery.hpp"
#include "funhouse/machine.hpp"
#include "night_haul/machine.hpp"
#include "scrap_boxers/machine.hpp"
#include "bottle_row/machine.hpp"
#include "trial.hpp"

namespace {
using namespace flat;
using pinball::Arcade;
using pinball::Buttons;
using Phase = Arcade::Phase;

std::string settingsFile;
pinball::Speaker speaker;

struct Settings {
    bool fiveBalls = false, voices = true, closer = true;
} settings;

// ---------------------------------------------------------------- what the game's scripts do for us

struct Calls {
    Script *menu, *pauseMenu, *form, *watch, *asked, *look, *found, *hands, *sit, *sitWorn, *stand, *tell, *pay, *caps, *playerName, *zoom, *joinMcm, *lampAt, *lamp, *glow, *quiet, *inviting;
    Script *arcadeIndex, *repaired, *markRepaired, *partName, *partCount, *takePart, *putPartBack;
} calls{};
Script* mcmPage = nullptr;

void compileCalls() {
    calls.menu = compile("menu", "MenuMode", true);
    calls.pauseMenu = compile("pause menu", "MenuMode 1013", true);
    calls.form = compile("form", "int number\nbegin function {number}\nSetFunctionValue (BuildRef (GetModIndex \"FCPinball.esp\") number)\nend");
    calls.arcadeIndex = compile("arcade index", "GetModIndex \"FCArcade.esp\"", true);
    calls.repaired = compile("read repair", R"FC(ref machine
begin function {machine}
 SetFunctionValue (machine.AuxVarGetFlt "_FCPinballRepaired")
end)FC");
    calls.markRepaired = compile("save repair", R"FC(ref machine
begin function {machine}
 machine.AuxVarSetFlt "_FCPinballRepaired" 1
 SetFunctionValue (machine.AuxVarGetFlt "_FCPinballRepaired")
end)FC");
    calls.partName = compile("part name", "ref item\nbegin function {item}\nSetFunctionValue (GetName item)\nend");
    calls.partCount = compile("part count", "ref item\nbegin function {item}\nSetFunctionValue (player.GetItemCount item)\nend");
    calls.takePart = compile("take part", "ref item\nbegin function {item}\nplayer.RemoveItem item 1 1\nend");
    calls.putPartBack = compile("return part", "ref item\nbegin function {item}\nplayer.AddItem item 1 1\nend");
    // Remembers what the player used last. Whether it is one of our machines is seen here, not there.
    calls.watch = compile("watch", R"FC(ref handler
begin function {}
 let handler := (begin function {ref what, ref who}
  if eval who == player
   player.AuxVarSetRef "*_FCPinballUse" what
  endif
 end)
 SetEventHandler "OnActivate" handler
end)FC");
    calls.asked = compile("asked", R"FC(ref what
begin function {}
 let what := player.AuxVarGetRef "*_FCPinballUse"
 if what
  player.AuxVarErase "*_FCPinballUse"
  SetFunctionValue what
 endif
end)FC");
    // Lists every machine around the player and says how many there are. ``found`` gives them one by one.
    calls.look = compile("look", R"FC(int ours
int many
ref thing
ref kind
begin function {}
 let ours := GetModIndex "FCPinball.esp"
 let many := 0
 let thing := GetFirstRef 21 1 0
 while thing
  let kind := thing.GetBaseObject
  if eval (GetSourceModIndex kind) == ours
   player.AuxVarSetRef "*_FCPinballHere" thing many
   let many += 1
  endif
  let thing := GetNextRef
 loop
 SetFunctionValue many
end)FC");
    calls.found = compile("found", "int which\nbegin function {which}\nSetFunctionValue (player.AuxVarGetRef \"*_FCPinballHere\" which)\nend");
    // One number with a bit for each thing the hands can do, from keys, mouse and gamepad, in the order of Button.
    calls.hands = compile("hands", R"FC(int all
begin function {}
 let all := 0
 if (IsKeyPressed 30) || (IsKeyPressed 42) || (IsKeyPressed 203) || (IsKeyPressed 256) || (GetLeftTrigger > 60) || (IsButtonPressed 256)
  let all += 1
 endif
 if (IsKeyPressed 32) || (IsKeyPressed 54) || (IsKeyPressed 205) || (IsKeyPressed 257) || (GetRightTrigger > 60) || (IsButtonPressed 512)
  let all += 2
 endif
 if (IsKeyPressed 57) || (IsKeyPressed 31) || (IsKeyPressed 208) || (IsButtonPressed 4096)
  let all += 4
 endif
 if (IsKeyPressed 57) || (IsKeyPressed 28) || (IsButtonPressed 4096)
  let all += 8
 endif
 if (IsKeyPressed 18) || (IsButtonPressed 8192)
  let all += 16
 endif
 if (IsKeyPressed 17) || (IsKeyPressed 200) || (IsButtonPressed 1)
  let all += 32
 endif
 if (IsKeyPressed 16) || (IsButtonPressed 4)
  let all += 64
 endif
 if (IsKeyPressed 19) || (IsButtonPressed 8)
  let all += 128
 endif
 SetFunctionValue all
end)FC");
    calls.sit = compile("sit", R"FC(float x
float y
float z
float yaw
float pitch
begin function {x,y,z,yaw,pitch}
 player.SetWeaponOut 0
 if IsPC1stPerson == 0
  ToggleFirstPerson 1
 endif
 DisablePlayerControls 1 1 1 1 1 1 1
 player.SetPos X x
 player.SetPos Y y
 player.SetPos Z z
 player.SetAngle Z yaw
 player.SetAngle X pitch
end)FC");
    calls.sitWorn = compile("sit in a headset", "float x\nfloat y\nfloat z\nbegin function {x,y,z}\nplayer.SetPos X x\nplayer.SetPos Y y\nplayer.SetPos Z z\nend");
    // In a headset the game would go on offering to use the table that is already in use.
    calls.quiet = compile("no invitation", "begin function {}\nDisablePlayerControls 0 0 0 0 0 1 0\nend");
    calls.inviting = compile("invitation", "begin function {}\nEnablePlayerControls 0 0 0 0 0 1 0\nend");
    calls.stand = compile("stand", "begin function {}\nEnablePlayerControls 1 1 1 1 1 1 1\nend");
    calls.tell = compile("tell", "string_var text\nbegin function {text}\nMessageExAlt 6 \"%z\" text\nSetFunctionValue 1\nend");
    calls.caps = compile("caps", "ref cap\nbegin function {}\nlet cap := GetFormFromMod \"FalloutNV.esm\" \"00000F\"\nSetFunctionValue (player.GetItemCount cap)\nend");
    calls.pay = compile("pay", R"FC(int many
ref cap
begin function {many}
 let cap := GetFormFromMod "FalloutNV.esm" "00000F"
 if many > 0
  player.AddItem cap many
 else
  let many := 0 - many
  player.RemoveItem cap many
 endif
end)FC");
    calls.playerName = compile("name", "begin function {}\nSetFunctionValue (player.GetName)\nend");
    calls.zoom = compile("zoom", "float wide\nbegin function {wide}\nSetCameraFOV wide\nend");
    // Gives one of the two lamps that belong to a machine, and hangs it there if the machine has none yet. The machine
    // remembers its lamps in the player's save.
    calls.lampAt = compile("lamp at", R"FC(ref machine
int which
float x
float y
float z
ref kind
ref lamp
begin function {machine, which, x, y, z}
 let lamp := machine.AuxVarGetRef "_FCPinballLamp" which
 if eval !lamp
  let kind := BuildRef (GetModIndex "FCPinball.esp") 2051
  let lamp := machine.PlaceAtMe kind 1 0 0
  machine.AuxVarSetRef "_FCPinballLamp" lamp which
  lamp.Disable
 endif
 lamp.SetPos X x
 lamp.SetPos Y y
 lamp.SetPos Z z
 SetFunctionValue lamp
end)FC");
    // How strongly this room makes everything glow that shines by itself.
    calls.glow = compile("glow", R"FC(ref cell
ref space
begin function {}
 let cell := player.GetParentCell
 let space := GetCellImageSpace cell
 if space
  SetFunctionValue (GetImageSpaceTrait space 3)
 endif
end)FC");
    calls.lamp = compile("lamp", R"FC(ref lamp
int on
begin function {lamp, on}
 if on
  lamp.Enable
 else
  lamp.Disable
 endif
end)FC");
    calls.joinMcm = compile("join MCM", R"FC(begin function {}
 ref mods
 ref ours
 if IsModLoaded "The Mod Configuration Menu.esp"
  let mods := GetFormFromMod "The Mod Configuration Menu.esp" "000AE6"
  let ours := GetFormFromMod "FCPinball.esp" "000802"
  if eval mods && ours
   if (ListGetFormIndex mods ours) < 0
    ListAddForm mods ours
   endif
   SetFunctionValue 1
  endif
 endif
end)FC");
}

template<typename... Args> Form* thing(Script* script, Args... args) {
    Element found;
    return call(script, found, args...) && found.type == 2 ? found.value.form : nullptr;
}
Form* ownForm(unsigned number) { return thing(calls.form, int(number)); }

// A script takes every number as four bytes; a float given as it is would arrive as eight.
int bits(float value) {
    int out;
    std::memcpy(&out, &value, sizeof out);
    return out;
}

// ---------------------------------------------------------------- the kinds of machines, and those that stand here

template<class Machine> std::unique_ptr<pinball::Machine> make() { return std::make_unique<Machine>(); }

struct Kind {
    unsigned form;
    const char* name;
    const char* list;                           // of its high scores, in the player's own save
    std::unique_ptr<pinball::Machine> (*make)();
};
constexpr Kind Kinds[] = {
    {pinball::forms::Funhouse, "Astr0's Funhouse", "_FCPinball", make<pinball::funhouse::Machine>},
    {pinball::forms::NightHaul, "Night Haul", "_FCPinballHaul", make<pinball::night_haul::Machine>},
    {pinball::forms::ScrapBoxers, "Scrap Boxers", "_FCPinballBox", make<pinball::scrap_boxers::Machine>},
    {pinball::forms::BottleRow, "Bottle Row", "_FCPinballBottle", make<pinball::bottle_row::Machine>},
};

struct Place { scene::Vec at; float yaw; };
Place placeOf(Form* thing) { return {scene::field<scene::Vec>(thing, 0x30), scene::field<scene::Vec>(thing, 0x24).z}; }

// A lamp looks for the shapes it shines on when it is switched on, and misses what is hung on the table later. So there
// are two in the same place that take turns: when something new hangs there, the other one goes on, then the old one off.
class Lamps {
    static constexpr double Settled = .1, Overlap = .15;             // seconds
    static constexpr float Behind = 20, Above = 150;                 // units from the foot of the machine's front
    unsigned both[2]{};
    int burning = 0;
    double lightAt = 0, darkAt = 0;

    void turn(int which, bool on) const {
        if (Form* const lamp = workshop_native::lookup(both[which])) number(calls.lamp, lamp, int(on));
    }

public:
    void find(Form* machine) {
        const auto [at, yaw] = placeOf(machine);
        for (int k = 0; k < 2; ++k)
            if (Form* const lamp = thing(calls.lampAt, machine, k, bits(at.x + Behind * std::sin(yaw)), bits(at.y + Behind * std::cos(yaw)), bits(at.z + Above))) both[k] = lamp->id;
    }
    void turnOff() const { turn(0, false), turn(1, false); }
    void change(double now) { lightAt = now + Settled; }
    void tick(double now) {
        if (lightAt && now > lightAt && !darkAt) burning = 1 - burning, turn(burning, true), lightAt = 0, darkAt = now + Overlap;
        if (darkAt && now > darkAt) turn(1 - burning, false), darkAt = 0;
    }
};

struct Standing {
    unsigned id;                                // of the reference in the game
    const Kind* kind;
    std::unique_ptr<pinball::Machine> machine;
    Lamps lamps;
    const pinball::repair::Recipe* broken;       // only until this placement has been repaired
    bool reading = false;
    double longestRead = 0;
};
std::vector<Standing> here;
Standing* inUse = nullptr;                      // the one that the player plays; ``here`` keeps its places while somebody plays

bool loaded = false, leaveHeld = true;
bool byItself = false;                          // plays alone, because a test asked for it
int before = 0;

bool worn = false;                              // the game runs in a headset
std::string headsetSettings;

// The headset program can trace the light. Its menu keeps that choice in its settings.
bool raysAreTraced() {
    char said[8];
    GetPrivateProfileStringA("VR", "Ray Tracing", "Off", said, sizeof said, headsetSettings.c_str());
    return worn && !_stricmp(said, "On");
}
// The tables are painted for the Prospector Saloon. Other rooms make what glows much brighter, and it would all turn white.
float roomsShare() {
    constexpr float InTheSaloon = 1.3f;
    const float strength = float(number(calls.glow));
    return strength > InTheSaloon ? InTheSaloon / strength : 1;
}
void lightUp(Standing& one, double now) {
    pinball::native::glowShare = roomsShare() * (raysAreTraced() ? pinball::native::GlowUnderRays : 1);
    one.machine->light();
    one.lamps.change(now);
}

// Calls that fail must be distinguishable from an empty inventory or an unset repair mark.
struct Parts {
    Form* machine;

    static int read(Script* script, Form* form) {
        Element value;
        const int n = form && call(script, value, form) && value.type == 1 ? int(value.value.number) : -1;
        release(value);
        return n;
    }
    int repaired() const { return read(calls.repaired, machine); }
    int count(unsigned part) const { return read(calls.partCount, workshop_native::lookup(part)); }
    void take(unsigned part) const { number(calls.takePart, workshop_native::lookup(part)); }
    void putBack(unsigned part) const { number(calls.putPartBack, workshop_native::lookup(part)); }
    bool markRepaired() const { return number(calls.markRepaired, machine) == 1 || repaired() == 1; }
};

void repair(Standing& one, Form* reference, double now) {
    using namespace pinball::repair;
    const Parts inventory{reference};
    const auto attempt = calls.markRepaired && calls.takePart && calls.putPartBack
        ? install(*one.broken, inventory) : Attempt{Result::Failed};
    if (attempt.result == Result::Missing) {
        std::string message = std::string(one.kind->name) + " needs ";
        bool first = true;
        for (std::size_t k = 0; k < one.broken->parts.size(); ++k) {
            if (!(attempt.missing & (1u << k))) continue;
            if (!first) message += ", ";
            first = false;
            const auto name = string(calls.partName, workshop_native::lookup(one.broken->parts[k]));
            message += name.empty() ? "an unidentified part" : name;
        }
        number(calls.tell, message.c_str());
        log("Repair %08X missing mask %u.", one.id, attempt.missing);
        return;
    }
    if (attempt.result == Result::Failed || attempt.result == Result::RefundFailed) {
        const bool lost = attempt.result == Result::RefundFailed;
        number(calls.tell, lost ? "Repair failed. Check your parts." : "Repair failed. No parts used.");
        log("Repair %08X failed. %s", one.id, lost ? "Inventory could not be restored." : "No parts used.");
        return;
    }
    one.broken = nullptr;
    lightUp(one, now);
    if (attempt.result == Result::Repaired) {
        one.machine->game().sounds.push_back(pinball::Sound::Start);
        number(calls.tell, (std::string(one.kind->name) + " repaired. Use it again to play.").c_str());
        log("Repair %08X complete.", one.id);
    }
}

double seconds() {
    static const LARGE_INTEGER every = [] { LARGE_INTEGER f; QueryPerformanceFrequency(&f); return f; }();
    LARGE_INTEGER now;
    QueryPerformanceCounter(&now);
    return double(now.QuadPart) / double(every.QuadPart);
}

constexpr unsigned PlayerView = 0x65C;          // where the player's body keeps the usual one
float usualView = 75;                           // as the player has set it

bool arrived = false;                           // whoever steps back from the machine afterwards leaves it

struct Stand {
    float x, y, z, yaw, pitch;
};
Stand playersPlace(Form* reference, const pinball::Stance& stance) {
    const float back = worn ? 30.f : stance.back;   // in a headset an arm must reach the machine
    const auto [at, yaw] = placeOf(reference);
    return {at.x - back * std::sin(yaw), at.y - back * std::cos(yaw), at.z, yaw / pinball::Radians, stance.down};
}

pinball::Records readRecords(const Kind& kind);

void sit(Standing& one, Form* reference) {
    inUse = &one, byItself = false;
    const auto stance = one.machine->stance();
    const auto place = playersPlace(reference, stance);
    if (worn) {
        number(calls.sitWorn, bits(place.x), bits(place.y), bits(place.z));
        number(calls.quiet);
        arrived = false;
        pinball::headset::atTable = true;
    } else {
        if (settings.closer) usualView = scene::field<float>(*reinterpret_cast<void**>(0x11DEA3C), PlayerView), number(calls.zoom, bits(stance.wide));
        number(calls.sit, bits(place.x), bits(place.y), bits(place.z), bits(place.yaw), bits(place.pitch));
    }
    leaveHeld = true;
    one.machine->sit(settings.fiveBalls);
    Arcade& game = one.machine->game();
    game.records = readRecords(*one.kind);                   // somebody may have played another machine of this kind
    game.player = string(calls.playerName);
    if (game.player.empty() || game.player == "<no name>") game.player = "COURIER";
    number(calls.tell, one.machine->hint(worn));
    one.lamps.change(seconds());
    log("At %s.", one.kind->name);
}

void stand() {
    if (!inUse) return;
    pinball::headset::atTable = false;
    number(worn ? calls.inviting : calls.stand);
    if (!worn && settings.closer) number(calls.zoom, bits(usualView));
    log("Left %s with %.0f points.", inUse->kind->name, inUse->machine->game().score);
    inUse = nullptr;
}

Buttons readButtons() {
    using namespace pinball;
    const auto test = trial::keys();
    Buttons buttons;
    buttons.all = test ? *test : int(number(calls.hands));
    buttons.pressed = buttons.all & ~before;
    before = buttons.all;
    if (!buttons.down(Leave) && !buttons.down(Start)) leaveHeld = false;
    constexpr int FirstLetGo = 1 << Leave | 1 << Start | 1 << Plunge;       // the key that sat down here does nothing yet
    if (leaveHeld) buttons.all &= ~FirstLetGo, buttons.pressed &= ~FirstLetGo;
    return buttons;
}

// ---------------------------------------------------------------- money, records, settings

void payForGame() {
    if (number(calls.caps) >= 1) number(calls.pay, -1);
}

// The game's scripts take the name of a list and a player's name only as they stand in the script, so each list has its own.
void keepRecords(const Kind& kind, const Arcade& game) {
    std::ostringstream lines;
    lines << "begin function {}\n";
    for (int k = 0; k < pinball::RecordCount; ++k) {
        const auto& record = game.records[std::size_t(k)];
        std::string name;
        std::copy_if(record.name.begin(), record.name.end(), std::back_inserter(name), [](char c) { return c != '"' && c != '%' && c != '\n'; });
        if (name.empty()) continue;
        lines << "player.AuxVarSetFlt \"" << kind.list << "Score\" " << static_cast<long long>(record.score) << " " << k << "\n";
        lines << "player.AuxVarSetStr \"" << kind.list << "Name\" \"" << name << "\" " << k << "\n";
    }
    lines << "SetFunctionValue 1\nend";
    if (Script* script = compile("records", lines.str().c_str())) number(script);
}
Script* recordsReader(const Kind& kind, const char* what, const char* type) {
    const std::string text = std::string("int rank\nbegin function {rank}\nSetFunctionValue (player.AuxVarGet") + type + " \"" + kind.list + what + "\" rank)\nend";
    return compile("read records", text.c_str());
}
pinball::Records readRecords(const Kind& kind) {
    static std::array<Script*, std::size(Kinds)> names{}, scores{};
    const auto which = std::size_t(&kind - Kinds);
    if (!names[which]) names[which] = recordsReader(kind, "Name", "Str"), scores[which] = recordsReader(kind, "Score", "Flt");
    pinball::Records records;
    for (int k = 0; k < pinball::RecordCount; ++k) records[std::size_t(k)] = {string(names[which], k), number(scores[which], k)};
    return records;
}

std::string highScores;                         // of all machines, for the page in the pause menu
void listHighScores() {
    highScores.clear();
    for (const Kind& kind : Kinds) {
        std::string best;
        for (const auto& record : readRecords(kind)) if (record.score > 0) best += "  " + record.name + " " + std::to_string((long long)record.score);
        highScores += std::string(highScores.empty() ? "" : "\n") + kind.name + ":" + (best.empty() ? "  no scores yet" : best);
    }
}

struct Setting {
    const char* name;
    bool Settings::*value;
};
constexpr Setting Page[] = {{"FiveBalls", &Settings::fiveBalls}, {"Voices", &Settings::voices}, {"Closer", &Settings::closer}};      // as McmPage numbers them, from 1
constexpr int Defaults = 4;

void remember(const Setting& what, bool on) {
    settings.*what.value = on;
    WritePrivateProfileStringA("Pinball", what.name, on ? "1" : "0", settingsFile.c_str());
}
void readSettings() {
    for (const Setting& what : Page) settings.*what.value = GetPrivateProfileIntA("Pinball", what.name, Settings{}.*what.value, settingsFile.c_str()) != 0;
}
void readMcm() {
    if (!mcmPage) return;
    const int asked = int(number(mcmPage, int(settings.fiveBalls), int(settings.voices), int(settings.closer), highScores.c_str()));
    if (asked / 1000 == Defaults) for (const Setting& what : Page) remember(what, Settings{}.*what.value);
    else if (asked >= 1000) remember(Page[asked / 1000 - 1], asked % 1000 != 0);
}

// ---------------------------------------------------------------- the game's life

const Kind* kindOf(Form* thing) {
    Form* const base = scene::field<Form*>(thing, 0x20);
    for (const Kind& kind : Kinds) if (base && base == ownForm(kind.form)) return &kind;
    return nullptr;
}

// Looks for machines when the player comes to another place, and about once a second for those that are put there later.
// One that was found is kept, with its game, until another save is loaded.
class Search {
    int arcadeIndex = 0;
    void* cell = nullptr;
    double again = 0;

public:
    void begin() { *this = {}; arcadeIndex = int(number(calls.arcadeIndex)); }
    void tick(double now) {
        constexpr unsigned ParentCell = 0x40;
        void* const around = scene::field<void*>(*reinterpret_cast<Form**>(0x11DEA3C), ParentCell);
        if (inUse || !around || (around == cell && now < again)) return;
        cell = around, again = now + 1;
        const int many = int(number(calls.look));
        for (int k = 0; k < many; ++k) {
            Form* const machine = thing(calls.found, k);
            if (!machine || std::any_of(here.begin(), here.end(), [&](const Standing& one) { return one.id == machine->id; })) continue;
            const Kind* const kind = kindOf(machine);
            if (!kind) continue;
            const auto* broken = pinball::repair::forMachine(machine->id, kind->form, arcadeIndex);
            if (broken && Parts{machine}.repaired() == 1) broken = nullptr;
            Standing& one = here.emplace_back(Standing{machine->id, kind, kind->make(), {}, broken});
            one.machine->game().records = readRecords(*kind);
            one.lamps.find(machine);
            if (one.broken) one.lamps.turnOff();      // including lamps left in an older save
            log("Found %s, %08X. %s", kind->name, one.id, one.broken ? "Broken." : "Working.");
        }
    }
} search;

void begin() {
    loaded = true;
    inUse = nullptr, here.clear(), search.begin();
    number(calls.watch), number(calls.asked);
    speaker.learn(ownForm);
    listHighScores();
    if (number(calls.joinMcm) && !mcmPage) mcmPage = fc::nvse::loadFunction(*scripts, "Pinball/McmPage");
    if (worn) number(calls.inviting);              // a game may be loaded in the middle of another
    log("Game loaded. MCM page %s.", mcmPage ? "added" : "absent");
}
void end() {
    loaded = false;
    pinball::headset::atTable = false;
    inUse = nullptr;
    for (auto& one : here) one.machine->leave();
    here.clear();
}

// Where the player looks from, in metres on the machine's field.
scene::Vec eye(const pinball::ModelView& view) {
    const auto field = scene::world(view.field());
    const auto graph = *reinterpret_cast<void**>(0x11DEB7C);           // the game's main scene, with its camera
    void* const camera = graph ? scene::field<void*>(graph, 0xAC) : nullptr;
    if (!camera) return {.35f, -.6f, .9f};
    return scene::inverseRotate(field, scene::world(camera).p - field.p) * (1 / (field.scale * pinball::Units));
}

pinball::Palms readPalms(const pinball::ModelView& view) {
    const auto field = scene::world(view.field());
    void* const body = scene::root(*reinterpret_cast<Form**>(0x11DEA3C));           // the player
    pinball::Palms palms;
    for (int hand = 0; hand < 2; ++hand) palms[std::size_t(hand)] = scene::inverseRotate(field, scene::palm(body, hand) - field.p) * (1 / (field.scale * pinball::Units));
    return palms;
}

// Hangs the game's own miniatures into a machine whose model has just been built, and lets go of one that is gone.
void meet(Standing& one, void* model, double now, bool& built) {
    auto& view = one.machine->view();
    if (view.ready() && view.isOther(model)) {
        one.machine->leave();
        one.reading = false;
    }
    if (!view.ready() && model && !built) {
        const double started = seconds();
        if (!view.attach(model)) return;
        built = true;
        one.reading = true;
        one.longestRead = 0;
        if (one.broken) view.dark();
        else lightUp(one, seconds());
        log("%s is here. Cabinet built in %.0f ms.", one.kind->name, (seconds() - started) * 1000);
    }
    if (view.ready() && view.lostItsLight()) {
        if (one.broken) view.dark();
        else lightUp(one, now), log("The room was built anew. %s has its light back.", one.kind->name);
    }
}

// A wardrobe can contain dozens of models. Read one outfit on frames that built no cabinet.
void readAhead() {
    for (auto& one : here) {
        if (!one.reading) continue;
        const double started = seconds();
        if (one.machine->readAhead()) {
            one.longestRead = std::max(one.longestRead, seconds() - started);
            return;
        }
        one.reading = false;
        const auto missing = one.machine->missing();
        log("%s ready. %u models missing, longest preload %.0f ms.", one.kind->name, unsigned(missing.size()), one.longestRead * 1000);
        for (const auto& name : missing) log("  missing: %s", name.c_str());
    }
}

// The player's hands at the machine in use, for one frame. They may leave it.
void useHands(pinball::Machine& machine, float passed, double now) {
    if (!byItself) byItself = pinball::trial::byItself();
    if (worn) {
        const bool atHand = machine.within(eye(machine.view()));
        if (atHand) arrived = true;                   // the game takes a moment to bring the player here
        if (byItself) machine.byItself(passed, now);
        else machine.worn(readPalms(machine.view()), passed);
        if (pinball::headset::wantsToLeave() || (arrived && !atHand)) stand();
    } else {
        const Buttons buttons = readButtons();
        if (byItself) machine.byItself(passed, now);
        else machine.flat(buttons, passed, now);
        if (buttons.fresh(pinball::Leave)) stand();
    }
}

void play(Standing& one, Form* reference, float passed, double now) {
    Arcade& game = one.machine->game();
    const auto was = game.phase;
    const int begun = game.gamesBegun;
    if (&one == inUse) useHands(*one.machine, passed, now);
    else one.machine->idle(passed);
    if (game.gamesBegun != begun) payForGame();
    if (was != Phase::Over && game.phase == Phase::Over) {
        keepRecords(*one.kind, game), listHighScores();
        if (game.capsWon > 0) number(calls.pay, game.capsWon);
        log("%s: game over with %.0f points, %d caps won.", one.kind->name, game.score, game.capsWon);
    }
    if (one.machine->show(speaker, reference, eye(one.machine->view()), passed, now)) one.lamps.change(now);
    one.lamps.tick(now);
    speaker.play(reference, game, one.machine->talk(), settings.voices, now);
}

void frame() {
    static double last = seconds();
    const double now = seconds();
    const float passed = float(std::min(now - last, .05));
    last = now;
    search.tick(now);
    bool built = false;
    for (auto& one : here) {
        const auto reference = workshop_native::lookup(one.id);
        meet(one, reference ? scene::root(reference) : nullptr, now, built);
    }
    if (!built) readAhead();
    if (number(calls.menu)) {
        if (number(calls.pauseMenu)) readMcm();
        return;
    }
    Form* const used = inUse ? nullptr : thing(calls.asked);
    for (auto& one : here) {
        if (!one.machine->view().ready()) continue;
        const auto reference = workshop_native::lookup(one.id);
        if (!reference) continue;
        if (one.broken) {
            if (used == reference && !inUse) repair(one, reference, now);
            continue;                  // a repair never seats the player or charges for a game
        }
        if (used == reference && !inUse) sit(one, reference);
        play(one, reference, passed, now);
    }
}

// Whoever goes from the main menu to a place by the console starts no game that we would hear of.
bool inTheWorld() {
    constexpr unsigned PlayerId = 0x14, ParentCell = 0x40;
    const auto player = workshop_native::lookup(PlayerId);
    return player && scene::field<void*>(player, ParentCell) && scene::root(player) && !number(calls.pauseMenu);
}

void __cdecl heard(Message* message) {
    switch (message->type) {
    case DeferredInit:
        worn = headsetLoaded();
        compileCalls();
        readSettings();
        speaker.prepare();
        log("Ready. %s", worn ? "The headset program is loaded." : "Flat game.");
        break;
    case PreLoadGame: case ExitMenu: case ExitGame: case ExitGameConsole: end(); break;
    case NewGame: begin(); break;
    case PostLoadGame: if (message->data) begin(); break;
    case MainLoop:
        if (!loaded && inTheWorld()) begin();
        if (loaded) frame();
        break;
    default: break;
    }
}
}

// Tells the headset's loader, before it starts, about the small library that reads the triggers.
static void joinHeadset(const std::string& folderOfGame) {
    const std::wstring folder = std::filesystem::path(folderOfGame + "Data\\NVSE\\Plugins\\FCPinball").wstring();
    if (GetFileAttributesW((folder + L"\\FCPinballInput.json").c_str()) == INVALID_FILE_ATTRIBUTES) return;
    layer_discovery::append(L"XR_API_LAYER_PATH", folder);
    layer_discovery::append(L"XR_ENABLE_API_LAYERS", L"XR_APILAYER_FILTHY_pinball");
}

extern "C" const fc_interaction::Provider* __cdecl FC_InteractionProviderV1() {
    static const fc_interaction::Provider provider{sizeof(provider), fc_interaction::version, pinball::headset::input, nullptr};
    return &provider;
}
extern "C" bool __cdecl NVSEPlugin_Query(const NVSE* nvse, PluginInfo* info) {
    info->infoVersion = 1, info->name = "FCPinball", info->version = 1;
    return knownRuntime(nvse);
}
extern "C" bool __cdecl NVSEPlugin_Load(const NVSE* nvse) {
    settingsFile = std::string(nvse->runtimeDirectory()) + "Data\\NVSE\\Plugins\\FCPinball.ini";
    headsetSettings = std::string(nvse->runtimeDirectory()) + "Data\\NVSE\\Plugins\\TTWVR\\TTWVR.ini";
    joinHeadset(nvse->runtimeDirectory());
    return start(nvse, "FCPinball", heard);
}
