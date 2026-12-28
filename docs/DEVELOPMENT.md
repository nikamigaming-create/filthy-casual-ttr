# TTR 1.2 development checkpoint

The [headset session](HEADSET-CANDIDATE.md) uses a separately staged local profile. The public downloads remain the standalone flashlight for TTR 1.2 and RC24 for TTR 1.1.7. Do not install a development source archive in MO2.

## Release order

1. **Comfort and device menus.** Test seated height, grip and movement thresholds, then confirm wrist and paused settings match after reload and restart. Include only the shared components these controls require. Keep the standalone lamp available separately.
2. **Selection wheels.** Check paging, cancel, selection, return and inventory counts with both hands. Verify the optional markers in both eyes. Test the reader and hand poses independently before bundling them.
3. **Ground travel preview.** Start with the Roadster. Verify reach, sustained turns, braking, recentering and exit in both steering modes. Make the external dependency explicit.
4. **Keep experimental features separate.** Leave expanded vehicle and creature support, multiplayer, pool, building, recording, crafting, glass, physical interactions and the Wastes prototype out of the first package.

For each increment, build a minimal installer and test its exact files on an isolated profile. Check clean installation, upgrade, disable, save and reload, and regular exits through both menus. Compare repeated exits against the same base without the add-on. Investigate crashes before promotion. Require physical headset checks for readability, latency, reach and comfort. Recheck every included option on the final package.

## Building from source

Run the following from the source root on Windows with Visual Studio C++ x86 build tools.

```bat
build.cmd
xrsim\build.cmd
vehicle-vr\build.cmd
eyebot\build.cmd
pool-vr\build.cmd
enclave-vr\build.cmd
settlement-vr\build.cmd
```

These commands compiled from a clean Git export on December 15. This checks compilation only. Local test launchers assume prepared MO2 profiles, owned game data, dependencies and machine-specific paths. Generated meshes, textures, builds, captures and saves are excluded. To rebuild book art, supply Bangers-Regular.ttf and Kalam-Bold.ttf in assets/controls-book/fonts under the included OFL notices. See [the control guide](TTR-CONTROLS-CURRENT.md) and [test procedure](TEST-CURRENT.md).

## The flat game

Three small plugins play in New Vegas without the VR mod what is not about hands. Each stays off when `TTWVR.dll` is loaded,
because the headset plugins do the same there. They share the rules, so change a rule once.

| Part | Build | Rules it shares with the headset |
| --- | --- | --- |
| `FCPlayableRaces.dll` | `build.cmd races` | `playable_races.inl`, `robot_repair_rules.inl` |
| `FCBottles.dll` | `bottles\build.cmd` | `empty_drinks.inl`, `fragile_bottles.inl` |
| `FCPassengers.dll` | `passengers\build.cmd` | `vehicle-vr/companion_seating.hpp`, `vehicle-vr/passenger_ik.hpp` |

`FCEasyPeasy.dll` is one plugin for both games. `flat_script.hpp` holds what the flat parts need from the script engine.
The saloon recipes are a plugin file alone: `settlement-vr/saloon_recipes.py --output "build/recipes/Filthy Saloon Supplies.esp"`.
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
