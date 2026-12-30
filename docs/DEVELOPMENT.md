# Development

The target is TTWVR **1.3.1**. The installed developer profile **FC Core Plus 1.3** also has private content. For a distribution test, use the packaged files in a separate profile. See [STATUS.md](STATUS.md) and the [private test procedure](QA-131.md).

## Build and install

Windows, with the Visual Studio C++ x86 build tools.

```bat
python -B tools/current.py candidate
python -B tools/terminal_installer.py --verify
```

The `candidate` command builds the x86 plugins and simulator, runs the offline tests and writes the checked Terminal ZIP to `outputs/`. It leaves the installed mod alone. Use `build` for just the build and offline checks. Run `python -B tools/current.py install` only when intentionally replacing **FC Core Plus 1.3** with the game closed. Running `current.py` without arguments produces a candidate. An explicit install rebuilds, checks the package, deploys, then checks the slot and the same ZIP again.

For individual builds use `build.cmd` for the core and `<part>\build.cmd` for
`pool-vr`, `vehicle-vr`, `eyebot`, `enclave-vr`, `settlement-vr`, `dead-ringers` and `xrsim`.

Generated meshes, textures, builds, captures and saves are not in Git. The scripts expect
owned game data and a prepared Mod Organizer profile, with paths of this PC. To rebuild the
book art, supply Bangers-Regular.ttf and Kalam-Bold.ttf in `assets/controls-book/fonts`
under the included OFL notices.

## Play it without a headset

`xrsim` stands in for the headset and the controllers. The game runs as it does for a player.

| File | What it does |
| --- | --- |
| `tests/private-playtest.py` | Starts the game in its own profile, reads its state, puts everything back afterwards |
| `tests/picture_director.py` | Opens a session, plays scenes in it one by one, closes it |
| `tests/picture_scenes.py` | The scenes |
| `tests/human.py` | A person's hands and head: reaches overlap, miss a little and correct, never repeat |
| `tests/pool_scenes.py`, `pool_person.py`, `pool_table.py` | Whole games of pool: the match, the person, the choice of shot |
| `tests/playthrough.py`, `tools/playthrough_cut.py` | The long playthrough: its takes, and the cut with the voice |
| `tests/ringers_qa.py` | Dead Ringers in the test profile |
| `tests/old_heads.py`, `tests/versus.py` | A 1997 talk screen from the player's own files, beside ours |

Reading a scene's result matters as much as running it. A scene checks what the game reports,
such as a score, a health value or a distance, and fails when that did not change.

## The headset check of Core

`Play FC Core Playtest 1.3.1.cmd` opens the [checklist](Core-headset-checklist.html) and starts the Core ZIP in `outputs`, Quick start and the bottles,
in a Mod Organizer profile of its own with Virtual Desktop. Each start first compares the installed files with the ZIP.
After a change to the bottles: `build.cmd core-release`, `python -B tools/fc_player.py`, and the new hash in `tools/core_headset.py`.
To set the playtest up again: `python -B tools/core_headset.py --install`, then `python -B tests/make-core-saves.py` from an ordinary terminal.

## The flat game

Three small plugins play in New Vegas without the VR mod what is not about hands. Each stays off when `TTWVR.dll` is loaded,
because the headset plugins do the same there. They share the rules, so change a rule once.

| Part | Build | Rules it shares with the headset |
| --- | --- | --- |
| `FCPlayableRaces.dll` | `build.cmd races` | `playable_races.inl`, `robot_repair_rules.inl` |
| `FCBottles.dll` | `bottles\build.cmd` | `empty_drinks.inl`, `fragile_bottles.inl` |
| `FCPassengers.dll` | `passengers\build.cmd` | `vehicle-vr/companion_seating.hpp`, `vehicle-vr/passenger_ik.hpp` |

`FCEasyPeasy.dll` is one plugin for both games. `flat_script.hpp` holds what the flat parts need from the script engine.
The saloon recipes are a plugin file alone: `settlement-vr/saloon_recipes.py --master <FalloutNV.esm> --output "build/recipes/Filthy Saloon Supplies.esp"`.
`tools/package_flat_parts.py` packs bottles, recipes, Easy Pete and passengers, each as a mod of its own in `outputs/Flat parts`.

The game keeps the editor names of cells, worlds, globals and topics, and forgets the others. Some script plugins bring them back,
but a flat player may not have those. Write `GetFormFromMod "FalloutNV.esm" "025B83"`, not `PipBoyGlove`.

A plugin for the headset must answer yes when `TTWVR.dll` is absent, and then do nothing: ask `build_adapter::headsetLoaded()`
first in `NVSEPlugin_Load`. After a refusal xNVSE's plugin numbers are wrong, and JohnnyGuitar stops the flat start with a
message. `tests/check-headset-parts-flat.py` checks all six.

A function that a plugin compiles has no form number, so it cannot be handed to a script as a `ref`. Write the answer to a
message box inside the script that opens it.

The `tests/check-flat-*.py` checks start the real game in a folder of its own, with its window beside every screen. Start them
from an ordinary terminal: from inside another packaged app the game does not find Steam. `tests/flat-picture.cpp` takes the
pictures, gives the game the keys of the test and keeps the real keyboard and mouse out. `--keep` leaves the pictures in
`work/flat-<check>-<game>/shots`; `clean` removes them. `check-flat-race-trip.py` takes a race to the headset simulator and back.

## When something breaks

* `python -B tools/crash.py 4 --frames` shows the exception address and x86 frame-pointer chains for the four newest crashes. Treat unlinked stack words from the default scan as leads only.
* `python -B tools/room.py watch work/room.csv` logs how much of the game's 4 GB is left.
* `SLOW FRAME` in a plugin's log is a frame that our own code held for more than 4 ms.
* The session puts the game's old logs back when it closes. Read them while it runs.

## Before a release

Install on a clean profile, upgrade over the last version, disable, save and reload, and quit
through both menus. Then a physical headset pass of everything on the list. The simulator
cannot judge reach, comfort, latency or readability.
