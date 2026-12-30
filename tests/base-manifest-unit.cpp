#include "../settlement-vr/base_manifest.hpp"
#include <cassert>
#include <cstdio>

int main() {
    using namespace fc_base;
    Manifest m;
    m.baseId = "goodsprings_fort";
    m.ownerTeam = "alpha_squad";
    m.worldspaceId = 0x000DA726;
    m.allegiance = Allegiance::UnifiedBaseTeam;
    m.allowRivals = true;
    m.pieces.push_back({0x01001234, -64200.f, -11660.f, 7320.f, 0.f, 0.f, 90.f, 1.f});
    m.guards.push_back({0x01005678, 0x0001B2A4, "Fort guard", -64180.f, -11650.f, 7320.f, Allegiance::UnifiedBaseTeam});

    const std::string json = m.toJson();
    assert(json.find("\"schemaVersion\": 1") != std::string::npos);
    assert(json.find("\"ownerTeam\": \"alpha_squad\"") != std::string::npos);
    assert(json.find("\"allegianceLabel\": \"BASE OVERRIDE\"") != std::string::npos);
    assert(json.find("\"formId\":16781876") != std::string::npos);
    assert(json.find("\"role\":\"Fort guard\"") != std::string::npos);

    const std::string tmp = "build\\base-manifest-unit.tmp.json";
    assert(m.save(tmp));
    Allegiance loaded = Allegiance::NativeFactions;
    assert(Manifest::loadAllegiance(tmp, loaded));
    assert(loaded == Allegiance::UnifiedBaseTeam);
    std::remove(tmp.c_str());

    puts("PASS base-manifest-unit: deterministic MP-ready manifest JSON & allegiance persistence");
    return 0;
}
