# Filthy Casuals for TTWVR

**1.3.1 VR playtest** · [Controls](docs/CONTROLS-131.md) · [Build and test](docs/DEVELOPMENT.md) · [What works](docs/STATUS.md)

**[Download Filthy Casuals Core for TTWVR 1.3.1, playtest 4](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/core-1.3.1-playtest.4)**. Install the ZIP in MO2 in a separate profile with local saves. Choose **Replace** when updating and keep only one copy of Filthy Casuals active.

On the full Pip-Boy, aim at **FILTHY** and pull the right trigger, even with a grip already held. On the Wrist-Boy, keep your right hand near the screen and press the right trigger and right grip together to advance a category. Grip alone changes pages. For a shortcut on either display, aim clear of buttons, hold the right trigger and tap **X** from Stats, Items or Data.

**[Download the flashlight alone for TTWVR 1.3.1](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/filthy-flashlight-v1.1.2)**. Both are playtests. The older downloads below are for the older hosts.

For the Core build and test steps, see [the playtest notes](docs/STATUS.md).

* **Quick start** installs the flashlight, both wheels, holster previews, finger posing, FILTHY, saved controls and the guide. This is the default. Controllers without thumbrests need custom wheel bindings on the CONTROLS tab.
* **Expanded** adds hand-to-mouth use, the reload switch and manual reload guides.
* **Choose my modules** has three pages. The installer includes shared components automatically.

For two-hand pool, [start at the saloon](docs/CONTROLS-131.md#at-the-saloon). The [pool regression tests](tests/pool_physics/README.md) and [private simulator checks](docs/QA-131.md) cover different parts of the experience. Headset comfort and live tracking still need a player.

## Filthy Flashlight for TTR 1.2

Filthy Flashlight is a standalone wrist light for a working TTR 1.2 installation. Install the ZIP as one mod in MO2 and enable it below TTR. Hold the left trigger near the Wrist-Boy to toggle the light, then aim with your left hand. Hands, objects, and swaying grass cast shadows with ray tracing on or off.

[Download Filthy Flashlight 1.0.0 for TTR 1.2](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/download/filthy-flashlight-v1.0.0/Filthy-Flashlight-TTR-1.2.zip)

The local TTR 1.2 field preview offers six independent gameplay options: flashlight, seated height, grip pressure, walking-stick response, empty bottle returns and saloon workbench recipes. MO2 groups them into two gameplay pages followed by the manual and support choices. [Installer and module roadmap](docs/FILTHY-CASUALS-ROADMAP.md) · [Controls and settings](installer/TTR-1.2-controls.txt)

## TTR 1.2 modular gameplay candidate

The local MO2 package adds separate checkboxes for the weapon wheel, aid wheel, articulated fingers, the FILTHY category on both Pip-Boys and saved controls. The optional ground-driving checkbox uses Uhmatt Drivable Cars 8b as a separately installed requirement. Install the options into one Filthy mod entry. The included manual covers Kupo's controls and the add-on gestures. [Gameplay controls](installer/gameplay-controls.txt) | [Build the candidate](tools/package-ttr120-gameplay.py) | [Current test status](docs/STATUS.md)

## Full Filthy Casuals mod for TTR 1.1.7

A comfort and controls add-on for **Tale of Two Realities 1.1.7**. Set up seated play, pick weapons or consumables from VR wheels, and save controller profiles for on-foot play and vehicles.

**[Download the RC24 MO2 ZIP](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.8.0-beta.4-rc.24)** · [Install guide](docs/INSTALL.md) · [Release notes](RELEASE-NOTES.md)

## Install

1. Start with a working **TTR 1.1.7** setup in Mod Organizer 2, including xNVSE and JIP LN NVSE. [Check the supported TTR build](docs/INSTALL.md#supported-base).
2. **Install the Filthy Casual TTR ZIP as one mod in MO2.** Enable it below TTR and any vehicle dependencies. If updating, keep your INI and controller profiles and leave one Filthy core active.
3. Launch your usual TTR entry. Open **FILTHY → Features** on the Pip-Boy or Wrist-Boy and enable what you want to play.

### Optional downloads

- **Cars** require [Uhmatt Drivable Cars 8b](https://www.nexusmods.com/newvegas/mods/63890) and its requirements.
- **Vertibird** requires [Vertibird Player Home 4.18 and its TTW patch 4.18c](https://www.nexusmods.com/newvegas/mods/60923), [Pilot Inside](https://www.nexusmods.com/newvegas/mods/100171) and their requirements.
- **Creature riding** is included with Filthy and uses your TTR setup.

Restart TTR after changing vehicle or riding options. [Vehicle compatibility and controls](vehicle-vr/INSTALL.md).

## Start seated

1. **Do TTR’s zombie pose first.** Sit where you’ll play, with your character on foot. Reach both arms straight forward at shoulder height and hold both triggers until TTR calibrates.
2. With **Seated Height** enabled, open **Filthy → Seated height** on either device. Highlight **Height adjustment** and move the right stick left or right in 1 cm steps. Press **B** to back out. Adjustments save automatically.
3. Adjust again from the driver’s seat and the Vertibird pilot seat. The **DEFAULT**, **CAR**, and **VERTIBIRD** heights are saved separately and restored when you return to each context. Bighorner and Deathclaw riding use their own height settings.

## Walk, run, and sprint

Open **Filthy → Hands and walking → Movement zones** and turn it on. Each threshold is adjustable in-game.

| Default movement | Left-stick travel |
| --- | --- |
| Neutral | Below 15% |
| Walk | 15% to 60% |
| Run | 60% to 97% |
| Sprint | 97% and above, pointed mostly forward |

Turn on **Sprint** in Feature Selection to use the final zone. Sprint speed, AP cost, and the notification are in **Settings → Sprint**. Vehicles use their own input settings.

## Default shortcuts

| Input | Action |
| --- | --- |
| Click left stick | TTR’s native Wait |
| Hold right trigger and squeeze right grip on the Wrist-Boy | Move forward through **STATS**, **ITEMS**, **DATA**, and **FILTHY**. |
| Squeeze right grip inside FILTHY on the Wrist-Boy | Cycle the available FILTHY pages. |
| Hold right trigger and squeeze either grip on the full Pip-Boy | Right goes forward. Left goes back. |
| Point at **FILTHY** in the full Pip-Boy and press right trigger | Open Filthy directly |
| Hold left thumbrest, double-tap right thumbrest | Weapon wheel |
| Hold right thumbrest, double-tap left thumbrest | Consumable wheel |
| Squeeze right grip while holding a selection | Return it to native handling |

Reload mode, the weapon tutorial, height and controller mapping are on the device. [Device controls](docs/NATIVE-SETTINGS.md). The wheel gestures use the separate thumbrest pads. Touch the center cap to clear the selection, or press **B** to close the wheel. [Controls and remapping](docs/CONTROLS-EDITOR.md).

## Features you can enable

- **Seated play and movement** with height presets, a reachable ammo pouch, and optional movement zones and sprint.
- **Weapons and consumables** with selection wheels, compatible recovered magazines, the reload toggle, tutorial cards, and mouth interaction for supported items.
- **Hands and controls** with finger gestures, optional Index input where supported, grip sensitivity, smoothing, and eight remapping profiles. Enable **Controller Remapping** in Feature Selection to apply your bindings.
- **Wrist flashlight and interface options** with adjustable beam, light color and reach, optional dialogue/HUD placement, and routine hints.
- **Empty bottles and glass impacts** with matching empties for supported drinks and effects for hard impacts.
- **Kupo’s Controls** as a twelve-page inventory book with a PDF included in the archive. [Book controls](docs/CONTROLS-BOOK.md).

## Support

Use your normal VR runtime and TTR calibration. If tracking alignment goes wrong, note what you were doing and save `SeatedControls-headset.log` from beside `FalloutNV.exe`. The [install guide](docs/INSTALL.md) covers the supported build and [validation](docs/VALIDATION.md) records test coverage.
