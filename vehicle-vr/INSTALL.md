# Optional Filthy Casual Vehicles

The current Filthy Casual TTR candidate includes the vehicle module. Enable
Driving, Flight and Riding separately in feature settings. Pool is not included.

## Required downloads (not bundled)

- Working TTR 1.1.6, exact DLL SHA-256 `503266C4F4C2350B357C8C15021D8BDE28973254745D9302B8E3CFDE66489A27`.
- Cars: [Uhmatt Drivable Cars 8b](https://www.nexusmods.com/newvegas/mods/63890).
- Flight: [Vertibird Player Home 4.18 + TTW patch 4.18c](https://www.nexusmods.com/newvegas/mods/60923) and [Pilot Inside](https://www.nexusmods.com/newvegas/mods/100171).
- kNVSE and the original mods' requirements. Python 3.11 for local preparation.

Install the current Filthy Casual TTR ZIP in MO2 below the original dependency mods. Before driving/flying,
extract another copy of this ZIP to a work folder and prepare your private mesh override:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r vehicle-vr/requirements-local.txt
.\.venv\Scripts\python.exe vehicle-vr/prepare-local.py --game-data "D:\Games\Fallout New Vegas\Data" --cars "D:\MO2\mods\Uhmatt Drivable Cars 8b" --vertibird "D:\MO2\mods\Vertibird Player Home 4.18" --output "D:\MO2\mods\Filthy Casual Vehicles - Local Assets"
```

Use your actual folders. Omit `--cars` or `--vertibird` if you do not use that integration.
Choose a new empty output folder; existing mods are never overwritten. Enable the generated
Local Assets mod below Vehicles. The helper reads your owned files locally and produces the
wheel attachment and fitted classic cockpit. No Fallout 4 installation is needed.
Never distribute the generated Local Assets folder; it contains dependency/game-derived data.

## Play

- Car: right trigger accelerates, left trigger brakes then reverses; left stick steers. Release to coast. Drawing a gun frees both triggers; release them before accelerating again after holstering. Grip either side of the wheel independently. B exits.
- Flight: grip the right cyclic to engage right-stick movement; grip the left collective to engage left-stick turning and climb/descent. The handles also provide physical pitch/bank and lift input. Releasing a handle disengages its flight inputs and frees that hand. B lands. With a gun drawn, A/X and triggers stay with the gun. Aircraft weapon triggers need a fresh press after holstering.
- Free hands can select items, use native weapons and reload. The core's selectors travel with the cabin.
- Hold left-stick click for settings. Ground/car/flight/creature heights save independently.
- Bighorner: both grips at its flank to mount, keep one hand gripping the body through the 30-second challenge, then left stick moves/right stick turns. B dismounts.
- Deathclaw: sneak behind it while undetected, mount and hold on for 60 seconds. Dismount restores hostility.
- ChallengeSeconds is configurable per species in FilthyCasualVehicles.ini; zero unlocks steering after a valid mount.

Home rooms/facilities come from Vertibird Player Home. Visible companion seating and interactive cockpit instruments are not promised by this beta.

Arcade handling is enabled by default. `[Driving] ArcadeHandling=0` retains the
original dependency handling. A changed INI takes effect next launch. Separate
wheel geometry supports physical rim grips; unsplit models use the left stick.
