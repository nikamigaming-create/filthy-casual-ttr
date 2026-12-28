// Made by scrap_boxers/layout.py. Change it there.
#pragma once

namespace pinball::scrap_boxers {

enum class Lamp { Temper1, Temper2, Temper3, Temper4, Temper5, Temper6, Beaten1, Beaten2, Beaten3, Count };
enum class Picture { None, Title, Mort, Kettle, Auditor, Headless, Champion, Count };

constexpr float RingHalf = 0.30000f;
constexpr float Size = 1.50000f;
constexpr float Apart = 0.19500f;
constexpr float Axis = 0.78540f;
constexpr float NeckRise = 0.05500f;
constexpr float SpringLength = 0.01600f;
constexpr float Bone = 0.10800f;
constexpr float ShoulderHigh = 0.15200f;
constexpr float LeverX = 0.17000f;
constexpr float LeverY = -0.47500f;
constexpr float LeverZ = -0.03000f;
constexpr float LeverLong = 0.15000f;

// What a boxer is made of, as far as its moves need to know. The first one is the player's.
struct Build { const char* name; float neck, wide; };
constexpr Build Builds[] = {{"Kid", 0.18400f, 0.06400f}, {"Mort", 0.17600f, 0.07400f}, {"Kettle", 0.19000f, 0.05800f}, {"Auditor", 0.18400f, 0.06600f}};

}
