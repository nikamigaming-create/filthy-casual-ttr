// Astr0's Funhouse in New Vegas: use the table, play it, leave it. The rules are in game.hpp, what is seen in table_view.hpp.
#include "../flat_script.hpp"
#include "../workshop-native-adapter.hpp"
#undef near                                    // Windows still has these two words from its first days
#undef far
#include "forms.hpp"
#include <filesystem>
#include <memory>
#include <sstream>
#include "../layer_discovery.hpp"
#include "headset.hpp"
#include "people.hpp"
#include "table_view.hpp"
#include "trial.hpp"
#include "voice.hpp"

namespace {
using namespace flat;
using pinball::Game;
using pinball::Voice;
using Phase = Game::Phase;

std::string settingsFile;
std::unique_ptr<Game> game = std::make_unique<Game>();

pinball::TableView view;
pinball::Story story;
pinball::Company company;
pinball::Speaker speaker;

struct Settings {
    bool fiveBalls = false, voices = true, closer = true;
} settings;

// ---------------------------------------------------------------- what the game's scripts do for us

struct Calls {
    Script *menu, *pauseMenu, *form, *watch, *asked, *hands, *sit, *sitWorn, *stand, *tell, *pay, *caps, *playerName, *zoom, *readScore, *readName, *joinMcm, *lamp, *quiet, *inviting;
} calls{};
Script* mcmPage = nullptr;

// The game's own explosions, by their numbers in FalloutNV.esm.
constexpr unsigned MiniNuke = 0x01BD5F, BigNuke = 0x0224EB;

enum Button { FlipLeft, FlipRight, Plunge, Start, Leave, ShoveUp, ShoveLeft, ShoveRight };

void compileCalls() {
    calls.menu = compile("menu", "MenuMode", true);
    calls.pauseMenu = compile("pause menu", "MenuMode 1013", true);
    calls.form = compile("form", "int number\nbegin function {number}\nSetFunctionValue (BuildRef (GetModIndex \"FCPinball.esp\") number)\nend");
    calls.watch = compile("watch", R"FC(ref thing
ref handler
begin function {thing}
 let handler := (begin function {ref what, ref who}
  if eval who == player
   player.AuxVarSetFlt "*_FCPinballUse" 1
  endif
 end)
 SetEventHandler "OnActivate" handler "first"::thing
end)FC");
    calls.asked = compile("asked", "begin function {}\nSetFunctionValue (player.AuxVarGetFlt \"*_FCPinballUse\")\nplayer.AuxVarSetFlt \"*_FCPinballUse\" 0\nend");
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
    calls.readScore = compile("read score", "int rank\nbegin function {rank}\nSetFunctionValue (player.AuxVarGetFlt \"_FCPinballScore\" rank)\nend");
    calls.readName = compile("read name", "int rank\nbegin function {rank}\nSetFunctionValue (player.AuxVarGetStr \"_FCPinballName\" rank)\nend");
    calls.lamp = compile("lamp", R"FC(int which
int on
ref lamp
begin function {which, on}
 let lamp := BuildRef (GetModIndex "FCPinball.esp") which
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

Form* ownForm(unsigned number) {
    Element found;
    return call(calls.form, found, int(number)) && found.type == 2 ? found.value.form : nullptr;
}

// ---------------------------------------------------------------- standing at the table

unsigned tableId = 0;
bool loaded = false, playing = false, leaveHeld = true;
float pulled = 0;
std::unique_ptr<pinball::Player> selfPlayer;      // plays by itself when a test asks for it
pinball::trial::Film film;
int before = 0;
double shoveAt = 0;

// A lamp looks for the shapes it shines on when it is switched on, and misses what is hung on the table later. So there
// are two in the same place that take turns: when something new hangs there, the other one goes on, then the old one off.
class Lamps {
    static constexpr int Both[2] = {0x804, 0x805};
    static constexpr double Settled = .1, Overlap = .15;             // seconds
    int burning = 0;
    double lightAt = 0, darkAt = 0;

public:
    void change(double now) { lightAt = now + Settled; }
    void tick(double now) {
        if (lightAt && now > lightAt && !darkAt) burning = 1 - burning, number(calls.lamp, Both[burning], 1), lightAt = 0, darkAt = now + Overlap;
        if (darkAt && now > darkAt) number(calls.lamp, Both[1 - burning], 0), darkAt = 0;
    }
} lamps;

bool worn = false;                              // the game runs in a headset
std::string headsetSettings;

// The headset program can trace the light. Its menu keeps that choice in its settings.
bool raysAreTraced() {
    char said[8];
    GetPrivateProfileStringA("VR", "Ray Tracing", "Off", said, sizeof said, headsetSettings.c_str());
    return worn && !_stricmp(said, "On");
}
void lightTheTable(double now) {
    pinball::native::glowShare = raysAreTraced() ? pinball::native::GlowUnderRays : 1;
    view.light(), company.light();
    lamps.change(now);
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

struct Standing {
    float x, y, z, yaw, pitch;
};
Standing playersPlace(Form* table) {
    constexpr float Down = 29;                      // degrees below level: the middle between the front rail and the score
    const float back = worn ? 30.f : 43.f;          // units in front of the table: in a headset an arm must reach the plunger
    const auto at = scene::field<scene::Vec>(table, 0x30);
    const float yaw = scene::field<scene::Vec>(table, 0x24).z;
    return {at.x - back * std::sin(yaw), at.y - back * std::cos(yaw), at.z, yaw / pinball::Radians, Down};
}

// A script takes every number as four bytes; a float given as it is would arrive as eight.
int bits(float value) {
    int out;
    std::memcpy(&out, &value, sizeof out);
    return out;
}

void sit(Form* table) {
    selfPlayer.reset();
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
    playing = true, leaveHeld = true, pulled = 0;
    game->player = string(calls.playerName);
    if (game->player.empty() || game->player == "<no name>") game->player = "COURIER";
    game->ballsPerGame = settings.fiveBalls ? 5 : 3;
    number(calls.tell, worn ? "Triggers flip. Take the plunger with your right hand, pull and let go. Push the cabinet to shove it. A starts, B leaves."
                            : "A and D flip. Hold and let go Space for the plunger. W, Q and R shove. E leaves.");
    lightTheTable(seconds());
    log("At the table.");
}

void stand() {
    if (!playing) return;
    playing = false;
    pinball::headset::atTable = false;
    number(worn ? calls.inviting : calls.stand);
    if (!worn && settings.closer) number(calls.zoom, bits(usualView));
    log("Left the table with %.0f points.", game->score);
}

pinball::Controls readHands(float passed, double now) {
    const auto test = pinball::trial::keys();
    const int all = test ? *test : int(number(calls.hands)), pressed = all & ~before;
    const auto down = [&](Button what) { return (all >> what & 1) != 0; };
    const auto fresh = [&](Button what) { return (pressed >> what & 1) != 0; };
    pinball::Controls hands;
    hands.left = down(FlipLeft), hands.right = down(FlipRight);
    const bool idle = game->phase == Phase::Attract || game->phase == Phase::Over;
    if (idle) hands.start = fresh(Start) && !leaveHeld;
    if (!idle && down(Plunge) && game->table.ballWaits() && !leaveHeld) pulled = std::min(1.f, pulled + passed / 1.1f);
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

void keepRecords() {
    // The game's scripts take a name only as it stands in the script, so each new list gets a script of its own.
    std::ostringstream lines;
    lines << "begin function {}\n";
    for (int k = 0; k < pinball::RecordCount; ++k) {
        const auto& record = game->records[std::size_t(k)];
        std::string name;
        std::copy_if(record.name.begin(), record.name.end(), std::back_inserter(name), [](char c) { return c != '"' && c != '%' && c != '\n'; });
        if (name.empty()) continue;
        lines << "player.AuxVarSetFlt \"_FCPinballScore\" " << static_cast<long long>(record.score) << " " << k << "\n";
        lines << "player.AuxVarSetStr \"_FCPinballName\" \"" << name << "\" " << k << "\n";
    }
    lines << "SetFunctionValue 1\nend";
    if (Script* script = compile("records", lines.str().c_str())) number(script);
}
void readRecords() {
    for (int k = 0; k < pinball::RecordCount; ++k) game->records[std::size_t(k)] = {string(calls.readName, k), number(calls.readScore, k)};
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
    std::string best;
    for (const auto& record : game->records) if (record.score > 0) best += "  " + record.name + " " + std::to_string((long long)record.score);
    best = "High scores:" + (best.empty() ? " none yet" : best);
    const int asked = int(number(mcmPage, int(settings.fiveBalls), int(settings.voices), int(settings.closer), best.c_str()));
    if (asked / 1000 == Defaults) for (const Setting& what : Page) remember(what, Settings{}.*what.value);
    else if (asked >= 1000) remember(Page[asked / 1000 - 1], asked % 1000 != 0);
}

// ---------------------------------------------------------------- the game's life

void begin() {
    loaded = true, playing = false;
    tableId = 0;
    if (const auto table = ownForm(pinball::forms::InSaloon)) {
        tableId = table->id;
        number(calls.watch, table);
    }
    speaker.learn(ownForm);
    game = std::make_unique<Game>();
    story = {};
    readRecords();
    if (number(calls.joinMcm) && !mcmPage) mcmPage = fc::nvse::loadFunction(*scripts, "Pinball/McmPage");
    if (worn) number(calls.inviting);              // a game may be loaded in the middle of another
    log("Game loaded. Table %08X, MCM page %s.", tableId, mcmPage ? "added" : "absent");
}
void end() {
    loaded = playing = false;
    company.leave();
    view.leave();
}

// Where the player looks from, in metres on the table.
scene::Vec eye() {
    const auto field = scene::world(view.field());
    const auto graph = *reinterpret_cast<void**>(0x11DEB7C);           // the game's main scene, with its camera
    void* const camera = graph ? scene::field<void*>(graph, 0xAC) : nullptr;
    if (!camera) return {.35f, -.6f, .9f};
    return scene::inverseRotate(field, scene::world(camera).p - field.p) * (1 / (field.scale * pinball::Units));
}

pinball::Controls readWorn(float passed) {
    const auto field = scene::world(view.field());
    void* const body = scene::root(*reinterpret_cast<Form**>(0x11DEA3C));           // the player
    std::array<scene::Vec, 2> palms;
    for (int hand = 0; hand < 2; ++hand) palms[std::size_t(hand)] = scene::inverseRotate(field, scene::palm(body, hand) - field.p) * (1 / (field.scale * pinball::Units));
    const auto controls = wornHands.read(palms, *game, passed);
    pulled = wornHands.pulled;
    const auto head = eye();
    const bool atHand = head.y > -1.6f && head.y < 2.8f && std::abs(head.x - .375f) < 1.7f;
    if (atHand) arrived = true;                       // the game takes a moment to bring the player here
    if (wornHands.wantsToLeave() || (arrived && !atHand)) stand();
    return controls;
}

void showPeople(const pinball::Story& acted, double now) {
    if (company.show(view, acted)) lamps.change(now);
    lamps.tick(now);
    view.show(acted.effects, eye());
}

void tellStory(Form* table, float passed, double now) {
    story.tick(*game, passed);
    for (const auto& line : story.lines) speaker.talk.later(line.voice, line.length, now);
    for (const auto& shot : story.shots) speaker.shot(table, shot.laser);
    if (story.explosions) speaker.boom(table);
    if (story.nukes) speaker.explode(table, workshop_native::lookup(MiniNuke));
    if (story.bigNukes) speaker.explode(table, workshop_native::lookup(BigNuke));
    story.lines.clear(), story.shots.clear();
    story.explosions = story.nukes = story.bigNukes = 0;
    showPeople(story, now);
}

void frame() {
    static double last = seconds();
    const double now = seconds();
    const float passed = float(std::min(now - last, .05));
    last = now;
    if (!tableId) return;
    const auto table = workshop_native::lookup(tableId);
    void* const model = scene::root(table);
    if (view.ready() && view.isOther(model)) company.leave();
    if (view.attach(model)) {
        while (company.read()) {}
        log("The table is here. %u models missing, %.0f ms.", unsigned(view.missing.size()), (seconds() - now) * 1000);
        for (const auto& name : view.missing) log("  missing: %s", name.c_str());
        for (const auto& name : company.wardrobe.missing) log("  missing: %s", name.c_str());
        last = seconds();
        lightTheTable(last);
    }
    if (!view.ready()) return;
    if (view.lostItsLight()) lightTheTable(now), log("The room was built anew. The table has its light back.");
    if (number(calls.menu)) {
        if (number(calls.pauseMenu)) readMcm();
        return;
    }
    if (number(calls.asked) && !playing) sit(table);
    if (pinball::Take* const take = film.moment()) {
        showPeople(take->story, now);
        view.show(take->game, film.pull, passed);
        return;
    }
    const auto was = game->phase;
    pinball::Controls hands;
    if (playing) hands = worn ? readWorn(passed) : readHands(passed, now);
    if (playing && !selfPlayer) selfPlayer = pinball::trial::self();
    if (playing && selfPlayer) hands = selfPlayer->play(*game, now);
    game->tick(hands, passed);
    if (was != Phase::Playing && game->phase == Phase::Playing && game->ballNumber == 1) payForGame();
    if (was != Phase::Over && game->phase == Phase::Over) {
        keepRecords();
        if (game->capsWon > 0) number(calls.pay, game->capsWon);
        log("Game over with %.0f points, %d caps won.", game->score, game->capsWon);
    }
    tellStory(table, passed, now);
    speaker.play(table, *game, settings.voices, now);
    view.show(*game, pulled, passed);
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
