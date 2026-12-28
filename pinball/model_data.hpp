// Made by models.py. Change the models there.
#pragma once

namespace pinball::model {

constexpr char Letters[] = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789,.:'%+-!?";
constexpr int LineCells = 16, ScoreCells = 12, ShownBalls = 6;
constexpr float UnitsPerMetre = 70.0f, FieldHeight = 0.8f;
constexpr int FireCount = 14, SmokeCount = 16, FlashCount = 8;

// New Vegas's own models, by name. The game reads them from the player's files.
struct Miniature { const char* path; float x, y, z, turn, scale; const char* mover; };
constexpr Miniature Miniatures[] = {
    {"architecture\\Strip\\Lucky38_WL.NIF", 0.34506f, 1.47799f, 0.01262f, 0.0f, 0.0017434f, ""},
    {"architecture\\Strip\\NV_TheTops-WL.NIF", 0.24224f, 1.51601f, 0.01501f, 0.0f, 0.0016264f, ""},
    {"architecture\\Strip\\UltraLuxHotel_WL.NIF", 0.46466f, 1.53952f, 0.01819f, 0.0f, 0.0016218f, ""},
    {"architecture\\Strip\\Gamorrah01_WL.NIF", 0.56190f, 1.47800f, 0.01894f, 0.0f, 0.0017095f, ""},
    {"architecture\\Strip\\Lucky38Sign.NIF", 0.40500f, 1.46200f, 0.03100f, 0.0f, 0.0015875f, ""},
    {"architecture\\Strip\\NV_TheTops-Sign.NIF", 0.27000f, 1.46200f, 0.03100f, 0.0f, 0.0018576f, ""},
    {"architecture\\Strip\\NV_Vault21_Sign.NIF", 0.50494f, 1.45500f, 0.03100f, 0.0f, 0.0021150f, ""},
    {"clutter\\SignNV\\BSSign.NIF", 0.15119f, 1.46208f, 0.03100f, 0.0f, 0.0053754f, ""},
    {"architecture\\Strip\\NewVegasSign.nif", 0.08069f, 0.94205f, 0.04600f, 10.0f, 0.0059322f, ""},
    {"clutter\\dinoToy.nif", 0.11700f, 0.89188f, 0.04751f, 180.0f, 0.3533654f, "Dinky"},
    {"architecture\\NoVac\\NoVac_Sign.nif", 0.16800f, 0.90000f, 0.07464f, 90.0f, 0.0087923f, ""},
    {"Architecture\\Wasteland\\WaterTower01.NIF", 0.17800f, 1.05000f, 0.08850f, 0.0f, 0.0029455f, ""},
    {"landscape\\trees\\YuccaANV.NIF", 0.17027f, 0.93486f, 0.04644f, 0.0f, 0.0124113f, ""},
    {"trees\\prickly_pear_cactus\\NV_pricklypearcactus01.NIF", 0.07825f, 0.90926f, 0.04660f, 0.0f, 0.0173913f, ""},
    {"dungeons\\vaultruined\\doors\\vgeardoorr03b.NIF", 0.35617f, 1.00500f, 0.05158f, 0.0f, 0.0291860f, "VaultDoor"},
    {"creatures\\Securitron\\Securitron_STATIC.nif", 0.34487f, 1.07460f, 0.13289f, 180.0f, 0.0102024f, ""},
    {"architecture\\Repcon\\RepRoctoy.nif", 0.57750f, 0.90000f, 0.04600f, 0.0f, 0.2683706f, "Rocket"},
    {"architecture\\HELIOS_One\\proxy_SolarTower.NIF", 0.57126f, 1.01619f, 0.04665f, 0.0f, 0.0014301f, ""},
    {"architecture\\HELIOS_One\\HeliosOne_SolarReflector.NIF", 0.54052f, 1.01119f, 0.04600f, 85.0f, 0.0074667f, "Mirror1"},
    {"architecture\\HELIOS_One\\HeliosOne_SolarReflector.NIF", 0.54700f, 0.98699f, 0.04600f, 125.0f, 0.0074667f, "Mirror2"},
    {"architecture\\HELIOS_One\\HeliosOne_SolarReflector.NIF", 0.56752f, 0.97262f, 0.04600f, 165.0f, 0.0074667f, "Mirror3"},
    {"architecture\\HELIOS_One\\HeliosOne_SolarReflector.NIF", 0.59248f, 0.97481f, 0.04600f, 205.0f, 0.0074667f, "Mirror4"},
    {"architecture\\HELIOS_One\\HeliosOne_SolarReflector.NIF", 0.61019f, 0.99252f, 0.04600f, 245.0f, 0.0074667f, "Mirror5"},
    {"architecture\\Goodsprings\\NV_ProspectorSaloon.nif", 0.11548f, 1.00450f, 0.04675f, 0.0f, 0.0031788f, ""},
    {"clutter\\farm\\windmill_NV.nif", 0.50923f, 0.95459f, 0.04600f, 0.0f, 0.0138751f, ""},
    {"architecture\\Primm\\ElDiabloCar.NIF", 0.64193f, 1.47977f, 0.03355f, 70.0f, 0.0136187f, ""},
    {"Vehicles\\Car03.NIF", 0.11202f, 1.03176f, 0.05317f, 4.0f, 0.0085047f, ""},
    {"Clutter\\QuestItems\\NukaVendingMachineClean01.NIF", 0.00000f, 0.57500f, 0.05200f, 90.0f, 0.0208333f, ""},
    {"Clutter\\QuestItems\\NukaVendingMachineClean01.NIF", 0.00000f, 0.69000f, 0.05200f, 90.0f, 0.0208333f, ""},
    {"Clutter\\Junk\\NukaColaCap.NIF", 0.19000f, 1.19500f, 0.07177f, 0.0f, 1.1038462f, ""},
    {"Clutter\\Junk\\NukaColaCap.NIF", 0.41500f, 1.21500f, 0.07177f, 0.0f, 1.1038462f, ""},
    {"Clutter\\Junk\\NukaColaCap.NIF", 0.30000f, 1.17500f, 0.07177f, 0.0f, 1.1038462f, ""},
    {"architecture\\HooverDam\\NV_HooverDam_Tower.NIF", 0.05500f, 0.10000f, 0.04950f, 0.0f, 0.0021429f, ""},
    {"architecture\\HooverDam\\NV_HooverDam_Tower.NIF", 0.63500f, 0.10000f, 0.04950f, 0.0f, 0.0021429f, ""},
};

}
