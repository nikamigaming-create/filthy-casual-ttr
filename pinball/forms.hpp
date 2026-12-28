// Made by build.py.
#pragma once

namespace pinball::forms {

constexpr char Plugin[] = "FCPinball.esp", Title[] = "Astro's Funhouse";
constexpr unsigned Table = 0x800, InSaloon = 0x801, Mcm = 0x802, FirstSound = 0x900, FirstVoice = 0xA00;

enum class Voice { GoodsLook, GoodsGang1, GoodsGang2, GoodsGang3, GoodsWin, StripWelcome, StripBenny, StripWin, StripLost, HeliosWelcome, HeliosWin, HeliosOld, PrimmAsk, PrimmRobot1, PrimmRobot2, PrimmWin, NovacReady, NovacBoone, NovacWin, DamStart, DamYesMan, DamLanius1, DamLanius2, DamLanius3, DamLost, DamWin, Welcome1, Welcome2, Welcome3, Yeehaw, Jackpot, Goner, NuclearWinter, Roar, VaultLock, Watch1, Watch2, Tilt, Lost1, Lost2, GameOver, Record, NiceShot, Nuka, Combo, Count };

}
