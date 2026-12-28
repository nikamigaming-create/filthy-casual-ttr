// The machines of Astr0's Funhouse in New Vegas: use one, play it, leave it. What each of them is lies in a folder of its own.
// Any number of them may stand anywhere: this file finds them, gives each its light, and hands the player's hands to the one in use.
#include "../flat_script.hpp"
#include "../workshop-native-adapter.hpp"
#undef near                                    // Windows still has these two words from its first days
#undef far
#include "forms.hpp"
#include <filesystem>
#include <memory>
#include <sstream>
#include "../layer_discovery.hpp"
#include "funhouse/machine.hpp"
#include "headset.hpp"
#include "night_haul/machine.hpp"
#include "self_player.hpp"
#include "trial.hpp"

namespace {
using namespace flat;
using pinball::Game;
using pinball::Voice;
using Phase = Game::Phase;

std::string settingsFile;
pinball::Speaker speaker;

struct Settings {
    bool fiveBalls = false, voices = true, closer = true;
} settings;

// ---------------------------------------------------------------- what the game's scripts do for us

struct Calls {
    Script *menu, *pauseMenu, *form, *watch, *asked, *look, *found, *hands, *sit, *sitWorn, *stand, *tell, *pay, *caps, *playerName, *zoom, *joinMcm, *lampAt, *lamp, *glow, *quiet, *inviting;
} calls{};
Script* mcmPage = nullptr;

enum Button { FlipLeft, FlipRight, Plunge, Start, Leave, ShoveUp, ShoveLeft, ShoveRight };

void compileCalls() {
    calls.menu = compile("menu", "MenuMode", true);
    calls.pauseMenu = compile("pause menu", "MenuMode 1013", true);
    calls.form = compile("form", "int number\nbegin function {number}\nSetFunctionValue (BuildRef (GetModIndex \"FCPinball.esp\") number)\nend");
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
    // One number with a bit for each thing the hands can do, from keys, mouse and gamepad.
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
};
std::vector<Standing> here;
Standing* inUse = nullptr;                      // the one that the player plays; ``here`` keeps its places while somebody plays

bool loaded = false, leaveHeld = true;
float pulled = 0;
std::unique_ptr<pinball::Player> selfPlayer;    // plays by itself when a test asks for it
int before = 0;
double shoveAt = 0;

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

double seconds() {
    static const LARGE_INTEGER every = [] { LARGE_INTEGER f; QueryPerformanceFrequency(&f); return f; }();
    LARGE_INTEGER now;
    QueryPerformanceCounter(&now);
    return double(now.QuadPart) / double(every.QuadPart);
}

constexpr float CloserView = 64;                // degrees at 4:3; wider screens add to the sides. Holds the table from its front rail to the score
constexpr unsigned PlayerView = 0x65C;          // where the player's body keeps the usual one
float usualView = 75;                           // as the player has set it

pinball::headset::Hands wornHands;
bool arrived = false;                           // whoever steps back from the table afterwards leaves it

struct Stance {
    float x, y, z, yaw, pitch;
};
Stance playersPlace(Form* table) {
    constexpr float Down = 29;                      // degrees below level: the middle between the front rail and the score
    const float back = worn ? 30.f : 43.f;          // units in front of the table: in a headset an arm must reach the plunger
    const auto [at, yaw] = placeOf(table);
    return {at.x - back * std::sin(yaw), at.y - back * std::cos(yaw), at.z, yaw / pinball::Radians, Down};
}

pinball::Records readRecords(const Kind& kind);

void sit(Standing& one, Form* table) {
    selfPlayer.reset();
    inUse = &one;
    const auto place = playersPlace(table);
    if (worn) {
        number(calls.sitWorn, bits(place.x), bits(place.y), bits(place.z));
        number(calls.quiet);
        wornHands.begin(), arrived = false;
        pinball::headset::atTable = true;
    } else {
        if (settings.closer) usualView = scene::field<float>(*reinterpret_cast<void**>(0x11DEA3C), PlayerView), number(calls.zoom, bits(CloserView));
        number(calls.sit, bits(place.x), bits(place.y), bits(place.z), bits(place.yaw), bits(place.pitch));
    }
    leaveHeld = true, pulled = 0;
    Game& game = one.machine->game();
    game.records = readRecords(*one.kind);                   // somebody may have played another machine of this kind
    game.player = string(calls.playerName);
    if (game.player.empty() || game.player == "<no name>") game.player = "COURIER";
    game.ballsPerGame = settings.fiveBalls ? 5 : 3;
    number(calls.tell, worn ? "Triggers flip. Take the plunger with your right hand, pull and let go. Push the cabinet to shove it. A starts, B leaves."
                            : "A and D flip. Hold and let go Space for the plunger. W, Q and R shove. E leaves.");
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

pinball::Controls readHands(const Game& game, float passed, double now) {
    const auto test = pinball::trial::keys();
    const int all = test ? *test : int(number(calls.hands)), pressed = all & ~before;
    const auto down = [&](Button what) { return (all >> what & 1) != 0; };
    const auto fresh = [&](Button what) { return (pressed >> what & 1) != 0; };
    pinball::Controls hands;
    hands.left = down(FlipLeft), hands.right = down(FlipRight);
    const bool idle = game.phase == Phase::Attract || game.phase == Phase::Over;
    if (idle) hands.start = fresh(Start) && !leaveHeld;
    if (!idle && down(Plunge) && game.table.ballWaits() && !leaveHeld) pulled = std::min(1.f, pulled + passed / 1.1f);
    else if (pulled > 0) hands.letGo = true, hands.pulled = pulled, pulled = 0;
    if (now > shoveAt && (fresh(ShoveUp) || fresh(ShoveLeft) || fresh(ShoveRight))) {
        hands.nudge = {fresh(ShoveLeft) ? -.22f : fresh(ShoveRight) ? .22f : 0.f, fresh(ShoveUp) ? .26f : .06f};
        shoveAt = now + .15;
    }
    if (!down(Leave) && !down(Start)) leaveHeld = false;
    if (fresh(Leave) && !leaveHeld) stand();
    before = all;
    return hands;
}

// ---------------------------------------------------------------- money, records, settings

void payForGame() {
    if (number(calls.caps) >= 1) number(calls.pay, -1);
}

// The game's scripts take the name of a list and a player's name only as they stand in the script, so each list has its own.
void keepRecords(const Kind& kind, const Game& game) {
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
    void* cell = nullptr;
    double again = 0;

public:
    void begin() { *this = {}; }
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
            Standing& one = here.emplace_back(Standing{machine->id, kind, kind->make(), {}});
            one.machine->game().records = readRecords(*kind);
            one.lamps.find(machine);
            log("Found %s, %08X.", kind->name, one.id);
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

// Where the player looks from, in metres on the table.
scene::Vec eye(const pinball::TableView& view) {
    const auto field = scene::world(view.field());
    const auto graph = *reinterpret_cast<void**>(0x11DEB7C);           // the game's main scene, with its camera
    void* const camera = graph ? scene::field<void*>(graph, 0xAC) : nullptr;
    if (!camera) return {.35f, -.6f, .9f};
    return scene::inverseRotate(field, scene::world(camera).p - field.p) * (1 / (field.scale * pinball::Units));
}

pinball::Controls readWorn(pinball::Machine& machine, float passed) {
    const auto field = scene::world(machine.view().field());
    void* const body = scene::root(*reinterpret_cast<Form**>(0x11DEA3C));           // the player
    std::array<scene::Vec, 2> palms;
    for (int hand = 0; hand < 2; ++hand) palms[std::size_t(hand)] = scene::inverseRotate(field, scene::palm(body, hand) - field.p) * (1 / (field.scale * pinball::Units));
    const auto controls = wornHands.read(palms, machine.game(), passed);
    pulled = wornHands.pulled;
    const auto head = eye(machine.view());
    const bool atHand = head.y > -1.6f && head.y < 2.8f && std::abs(head.x - .375f) < 1.7f;
    if (atHand) arrived = true;                       // the game takes a moment to bring the player here
    if (wornHands.wantsToLeave() || (arrived && !atHand)) stand();
    return controls;
}

// Hangs the game's own miniatures into a machine whose model has just been built, and lets go of one that is gone.
void meet(Standing& one, void* model, double now) {
    auto& view = one.machine->view();
    if (view.ready() && view.isOther(model)) one.machine->leave();
    if (view.attach(model)) {
        one.machine->arrive();
        const auto missing = one.machine->missing();
        log("%s is here. %u models missing, %.0f ms.", one.kind->name, unsigned(missing.size()), (seconds() - now) * 1000);
        for (const auto& name : missing) log("  missing: %s", name.c_str());
        lightUp(one, seconds());
    }
    if (view.ready() && view.lostItsLight()) lightUp(one, now), log("The room was built anew. %s has its light back.", one.kind->name);
}

pinball::Controls handsAt(Standing& one, float passed, double now) {
    Game& game = one.machine->game();
    const auto hands = worn ? readWorn(*one.machine, passed) : readHands(game, passed, now);
    if (!selfPlayer) selfPlayer = pinball::trial::self();
    return selfPlayer ? selfPlayer->play(game, now) : hands;
}

void play(Standing& one, Form* reference, float passed, double now) {
    Game& game = one.machine->game();
    const auto was = game.phase;
    const bool used = &one == inUse;
    game.tick(used ? handsAt(one, passed, now) : pinball::Controls{}, passed);
    if (was != Phase::Playing && game.phase == Phase::Playing && game.ballNumber == 1) payForGame();
    if (was != Phase::Over && game.phase == Phase::Over) {
        keepRecords(*one.kind, game), listHighScores();
        if (game.capsWon > 0) number(calls.pay, game.capsWon);
        log("%s: game over with %.0f points, %d caps won.", one.kind->name, game.score, game.capsWon);
    }
    if (one.machine->show(speaker, reference, eye(one.machine->view()), used ? pulled : 0, passed, now)) one.lamps.change(now);
    one.lamps.tick(now);
    speaker.play(reference, game, one.machine->talk(), settings.voices, now);
}

void frame() {
    static double last = seconds();
    const double now = seconds();
    const float passed = float(std::min(now - last, .05));
    last = now;
    search.tick(now);
    for (auto& one : here) {
        const auto reference = workshop_native::lookup(one.id);
        meet(one, reference ? scene::root(reference) : nullptr, now);
    }
    if (number(calls.menu)) {
        if (number(calls.pauseMenu)) readMcm();
        return;
    }
    Form* const used = inUse ? nullptr : thing(calls.asked);
    for (auto& one : here) {
        if (!one.machine->view().ready()) continue;
        const auto reference = workshop_native::lookup(one.id);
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
