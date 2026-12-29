// Private flat diagnostic only. The launcher supplies a fresh, empty wire beside
// its disposable game. The ordinary plugin neither loads this code nor needs it.
#include "flat_script.hpp"
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <vector>
namespace fs = std::filesystem;

namespace {
fs::path wire;
Console* console = nullptr;
bool ready = false;

struct Field { const char* name; const char* text; Script* script; };
Field fields[] = {
    {"main_menu", "MenuMode 1013", nullptr}, {"loading", "MenuMode 1007", nullptr}, {"message", "MenuMode 1001", nullptr},
    {"any_menu", "MenuMode", nullptr}, {"race_menu", "MenuMode 1036", nullptr}, {"cell", "player.GetParentCell", nullptr},
    {"world", "player.GetWorldspace", nullptr}, {"x", "player.GetPos X", nullptr}, {"y", "player.GetPos Y", nullptr},
    {"z", "player.GetPos Z", nullptr}, {"facing", "player.GetAngle Z", nullptr}, {"things", "GetNumRefs 32 0", nullptr},
};

std::string shown(Element& e) {
    char text[64] = "nothing";
    if (e.type == 1) snprintf(text, sizeof text, "%.4g", e.value.number);
    else if (e.type == 2) e.value.form ? snprintf(text, sizeof text, "form %08X kind %u", e.value.form->id, e.value.form->type) : snprintf(text, sizeof text, "no form");
    else if (e.type == 3 && e.value.string) { std::string said = e.value.string; flat::release(e); return said; }
    flat::release(e);
    return text;
}

// A file appears whole or not at all, so that a reader never sees half of one.
void put(const fs::path& path, const std::string& text) {
    const fs::path fresh = path.string() + ".new";
    { std::ofstream file(fresh, std::ios::binary); file << text; }
    MoveFileExW(fresh.c_str(), path.c_str(), MOVEFILE_REPLACE_EXISTING);
}

// Controls are scoped to this game process. Never synthesize keyboard or desktop input.
std::string controls(const std::string& line) {
    const auto cut = line.find('=');
    if (cut == std::string::npos) return "missing value";
    const auto name = line.substr(0, cut), value = line.substr(cut + 1);
    if (name == "FC_PINBALL_SELF") {
        if (!value.empty() && value != "1") return "invalid self player";
    } else if (name == "FC_PINBALL_KEYS") {
        if (value.size() > 3 || value.find_first_not_of("0123456789") != std::string::npos ||
            (!value.empty() && std::stoi(value) > 255)) return "invalid buttons";
    } else return "unknown setting";
    return SetEnvironmentVariableA(name.c_str(), value.empty() ? nullptr : value.c_str()) ||
        (value.empty() && GetLastError() == ERROR_ENVVAR_NOT_FOUND) ? "set" : "failed";
}

std::string obey(const std::string& order) {
    std::istringstream lines(order);
    std::string kind, line, said;
    std::getline(lines, kind);
    if (kind == "console") {
        while (std::getline(lines, line)) if (!line.empty()) said += (console->run(line.c_str(), nullptr) ? "done: " : "refused: ") + line + "\n";
        return said;
    }
    if (kind == "surrounding") {
        std::getline(lines, line);
        return controls(line);
    }
    if (kind != "script") return "unknown kind: " + kind;
    std::string body((std::istreambuf_iterator<char>(lines)), {});
    Script* script = flat::compile("order", body.c_str());
    if (!script) return "does not compile";
    Element answer;
    return flat::call(script, answer) ? shown(answer) : "did not run";
}

void orders() {
    std::vector<fs::path> waiting;
    std::error_code error;
    for (auto& entry : fs::directory_iterator(wire / "in", error)) {
        const auto path = entry.path();
        const auto id = path.stem().string();
        if (path.extension() == ".txt" && !id.empty() && id.find_first_not_of("0123456789") == std::string::npos &&
            fs::is_regular_file(entry.symlink_status(error)) && entry.file_size(error) <= 16384)
            waiting.push_back(path);
    }
    std::sort(waiting.begin(), waiting.end());
    for (const auto& path : waiting) {
        std::string order;
        {
            std::ifstream file(path, std::ios::binary);
            if (!file) continue;
            order.assign(std::istreambuf_iterator<char>(file), {});
        }
        if (fs::remove(path, error)) put(wire / "out" / path.filename(), obey(order));
    }
}

double seconds() {
    static const LARGE_INTEGER every = [] { LARGE_INTEGER f; QueryPerformanceFrequency(&f); return f; }();
    LARGE_INTEGER now;
    QueryPerformanceCounter(&now);
    return double(now.QuadPart) / double(every.QuadPart);
}

void frame() {
    static double before = seconds(), told = 0, slowest = 0;
    static unsigned frames = 0, since = 0;
    const double now = seconds();
    slowest = std::max(slowest, now - before);
    before = now;
    ++frames, ++since;
    if (!ready) return;
    orders();
    if (now - told < .25) return;
    std::ostringstream text;
    text << "process " << GetCurrentProcessId() << "\nframe " << frames << "\nfps " << (told ? since / (now - told) : 0) << "\nslowest_ms " << slowest * 1000 << "\n";
    for (auto& field : fields) {
        Element value;
        text << field.name << " " << (field.script && flat::call(field.script, value) ? shown(value) : "unknown") << "\n";
    }
    put(wire / "state.txt", text.str());
    told = now, slowest = 0, since = 0;
}

void __cdecl heard(Message* message) {
    if (message->type == DeferredInit) {
        for (auto& field : fields) field.script = flat::compile(field.name, (std::string("begin function {}\nSetFunctionValue (") + field.text + ")\nend\n").c_str());
        ready = true;
    }
    if (message->type == MainLoop) frame();
}
}

extern "C" bool __cdecl NVSEPlugin_Query(const NVSE* nvse, PluginInfo* info) {
    info->infoVersion = 1, info->name = "OpenNV Wire", info->version = 1;
    return flat::knownRuntime(nvse);
}

extern "C" bool __cdecl NVSEPlugin_Load(const NVSE* nvse) {
    wchar_t enabled[3]{}, folder[MAX_PATH]{};
    if (GetEnvironmentVariableW(L"FC_PRIVATE_WIRE", enabled, 3) != 1 || enabled[0] != L'1') return true;
    const DWORD length = GetEnvironmentVariableW(L"OPENNV_WIRE", folder, MAX_PATH);
    if (!length || length >= MAX_PATH) return false;
    wire = folder;
    std::error_code error;
    if (!wire.is_absolute() || wire.filename() != "wire" ||
        !fs::equivalent(wire.parent_path() / "game", nvse->runtimeDirectory(), error)) return false;
    for (const auto& path : {wire, wire / "in", wire / "out"}) {
        const DWORD attributes = GetFileAttributesW(path.c_str());
        if (attributes == INVALID_FILE_ATTRIBUTES || !(attributes & FILE_ATTRIBUTE_DIRECTORY) ||
            attributes & FILE_ATTRIBUTE_REPARSE_POINT) return false;
    }
    if (!fs::is_empty(wire / "in", error) || !fs::is_empty(wire / "out", error) ||
        fs::exists(wire / "state.txt", error) || error) return false;
    console = static_cast<Console*>(nvse->queryInterface(1));
    flat::scripts = static_cast<Scripts*>(nvse->queryInterface(6));
    auto* messages = static_cast<Messaging*>(nvse->queryInterface(2));
    return console && flat::scripts && messages && messages->listen(nvse->getPluginHandle(), "NVSE", heard);
}
