#pragma once
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

namespace fc_base {

// Controls whether recruited base guards/troops keep their original Fallout
// faction hostilities (NativeFactions) or unite under the fort's team
// regardless of vanilla rivalries (UnifiedBaseTeam).
enum class Allegiance : uint8_t {
    NativeFactions = 0,
    UnifiedBaseTeam = 1
};

struct PlacedPiece {
    uint32_t formId = 0;
    float x = 0, y = 0, z = 0;
    float rx = 0, ry = 0, rz = 0;
    float scale = 1.f;
};

struct GuardEntry {
    uint32_t refId = 0;
    uint32_t factionId = 0;
    std::string role;
    float x = 0, y = 0, z = 0;
    Allegiance allegiance = Allegiance::NativeFactions;
};

// Deterministic, multiplayer-ready base snapshot. Designed to be replicated
// directly across clients so bases, team ownership, placed structures, and
// NPC allegiance/posts stay in sync without relying on opaque local co-saves.
struct Manifest {
    uint32_t schemaVersion = 1;
    std::string baseId = "fort_primary";
    std::string ownerTeam = "player_team";
    uint32_t worldspaceId = 0;
    Allegiance allegiance = Allegiance::NativeFactions;
    bool allowRivals = false;
    std::vector<PlacedPiece> pieces;
    std::vector<GuardEntry> guards;

    static const char* allegianceName(Allegiance a) {
        return a == Allegiance::UnifiedBaseTeam ? "BASE OVERRIDE" : "NATIVE FACTIONS";
    }

    static std::string escape(const std::string& s) {
        std::string out;
        out.reserve(s.size() + 4);
        for (char c : s) {
            if (c == '"' || c == '\\') out.push_back('\\');
            out.push_back(c);
        }
        return out;
    }

    std::string toJson() const {
        std::ostringstream o;
        o << "{\n"
          << "  \"schemaVersion\": " << schemaVersion << ",\n"
          << "  \"baseId\": \"" << escape(baseId) << "\",\n"
          << "  \"ownerTeam\": \"" << escape(ownerTeam) << "\",\n"
          << "  \"worldspaceId\": " << worldspaceId << ",\n"
          << "  \"allegiance\": " << int(allegiance) << ",\n"
          << "  \"allegianceLabel\": \"" << allegianceName(allegiance) << "\",\n"
          << "  \"allowRivals\": " << (allowRivals ? "true" : "false") << ",\n"
          << "  \"pieces\": [";
        for (size_t i = 0; i < pieces.size(); ++i) {
            const auto& p = pieces[i];
            if (i) o << ",";
            o << "\n    {\"formId\":" << p.formId
              << ",\"pos\":[" << p.x << "," << p.y << "," << p.z << "]"
              << ",\"rot\":[" << p.rx << "," << p.ry << "," << p.rz << "]"
              << ",\"scale\":" << p.scale << "}";
        }
        if (!pieces.empty()) o << "\n  ";
        o << "],\n  \"guards\": [";
        for (size_t i = 0; i < guards.size(); ++i) {
            const auto& g = guards[i];
            if (i) o << ",";
            o << "\n    {\"refId\":" << g.refId
              << ",\"factionId\":" << g.factionId
              << ",\"role\":\"" << escape(g.role) << "\""
              << ",\"post\":[" << g.x << "," << g.y << "," << g.z << "]"
              << ",\"allegiance\":" << int(g.allegiance) << "}";
        }
        if (!guards.empty()) o << "\n  ";
        o << "]\n}\n";
        return o.str();
    }

    bool save(const std::string& path) const {
        std::ofstream f(path, std::ios::trunc);
        if (!f) return false;
        f << toJson();
        return f.good();
    }

    static bool loadAllegiance(const std::string& path, Allegiance& out) {
        std::ifstream f(path);
        if (!f) return false;
        std::string text((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
        const auto pos = text.find("\"allegiance\":");
        if (pos == std::string::npos) return false;
        const auto valPos = text.find_first_of("01", pos + 13);
        if (valPos == std::string::npos) return false;
        out = text[valPos] == '1' ? Allegiance::UnifiedBaseTeam : Allegiance::NativeFactions;
        return true;
    }
};

} // namespace fc_base
