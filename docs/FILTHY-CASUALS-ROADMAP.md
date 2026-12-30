# Filthy Casuals release map

December 5, 2026. Two downloads serve different installed games. The flashlight is the first reviewed gameplay component for 1.2. Players on the full RC24 suite should keep their 1.1.7 profile and its save-dependent plugins while the suite is ported.

| Available today | Host | What a player gets |
| --- | --- | --- |
| [Filthy Flashlight 1.0.0](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/filthy-flashlight-v1.0.0) | TTR 1.2 | Left-hand lamp, visible beam, moving hand and foliage shadows, adjustable tint, width, brightness and reach. One ZIP covers RT and raster. The wearer accepted the moving-grass fix. |
| [Full Filthy Casuals RC24](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.8.0-beta.4-rc.24) | TTR 1.1.7 | Core, native FILTHY settings, controller layer/editor, physical gameplay assets and the car integration. The archive has 224 entries and three ESPs. RC24 was tested in the simulator. |
| Local modular installer preview 0.4.0 | TTR 1.2 | Six gameplay choices across Gear and crafting and Hands and movement. The third page offers the manual and optional logger. The builder checks all 256 selections, including the shared runtime dependency. |

## How many modules?

The original first-cut proposal targeted three gameplay modules. The 0.4.0 field preview also offers grip pressure, walking response, returned empties and saloon crafting. Ground height is configurable by INI. Articulated fingers and the FILTHY device UI are still pending. Filthy Flashlight is available on TTR 1.2. Articulated Fingers and the on-device Seated Height controls are the next ports. Share one FILTHY entry on the worn Wrist-Boy and paused Pip-Boy, and show controls only for installed features. Install the menu with features that use it. A player who takes the released flashlight alone can keep using its existing wrist control.

| First cut | What the player chooses | First check in the game |
| --- | --- | --- |
| 1. Filthy Flashlight | The released left-hand lamp | Open and close the menu with the beam on; toggle it again from the wrist in raster and RT. |
| 2. Articulated Fingers | Free-hand pointing and curling, with native poses for held items | Point at a FILTHY row, activate it once, back out, grasp an item and release. Repeat with the other hand occupied. |
| 3. Seated Height | A persistent seated adjustment alongside native calibration | Change height from either device, confirm both show the same value, restart and check pointer alignment. |

### Proposed full installer lineup

The proposed lineup has 21 optional modules across three stages. The source defines 23 feature switches; several belong together inside a module, and some projects have their own source or package outside that switch list. Keep subfeatures individually adjustable where they change native controls. Show only installed modules on the shared FILTHY device page. The printable quick guide and support logger are installer extras.

| Stage | Proposed choices |
| --- | --- |
| First integration | **1. Filthy Flashlight**, **2. Articulated Fingers** (free poses and supported skeletal input), **3. Seated Height** (calibration and saved offsets by activity). |
| Everyday play | **4. Movement and Sprint** (zones, speed and AP), **5. Controller Profiles** (remapping, grip thresholds and smoothing), **6. Weapon Wheel**, **7. Consumables** (aid wheel and optional mouth use), **8. Holsters and Equipment** (slot assignment, previews and saved layouts), **9. Reload and Ammo** (manual/automatic selection, reachable pouch, compatible magazine recovery and tutorials), **10. Bottles and Glass** (matching empties, throwing and breakage), **11. HUD and Dialogue** (caption placement and optional hints), **12. Kupo’s Controls Book** (physical illustrated manual). |
| Optional expansions | **13. Driving** (stick and physical steering), **14. Vertibird Flight**, **15. Creature Riding** (Bighorner, tack and Deathclaw), **16. Saloon Pool** (Sunny, hotseat, practice and Pool V.A.T.S.), **17. Physical Repair and Crafting** (ED-E and workbench), **18. Settlement Building and Company** (fort placement, settlers, faction recruits), **19. Troop Command** (Field Kit radio and orders), **20. RobCo Eyebot** (piloting, camera and clip library), **21. RobCo Voice Terminal** (spoken queries and confirmed equipment commands). |

Only Filthy Flashlight has a standalone 1.2 gameplay release. The everyday group draws on earlier builds. The expansions have varying package, prototype and dependency status; the current source excludes flight and creature riding from its selectable mask. [Feature switches](../feature_setup.hpp) · [Holsters and physical repair](PHYSICAL-WORKSHOP.md) · [Fort factions](SETTLEMENT-COMPANY.md) · [Eyebot](EYEBOT-RECORDER.md) · [Development history](STATUS.md)

**MO2 navigation as the suite grows.** The current pages are Gear and crafting, Hands and movement, and Manual and support. Add Travel or Activities when those ports have playable payloads. Show provider-specific choices only after a player selects the parent feature; keep dependencies next to the choice that needs them. In the Pip-Boy, show only installed settings. [Current module tests and overlap decisions](TTR-1.2-MODULE-CHECKS.md)

For the first integration pass, run fingers and height alone, each with the lamp, then all three together. Compare first entry, repeat entry and Back against the stock Data tab on the same host. Count command dispatches per press and measure the first visible response and settled content in each final eye. Exercise the flashlight toggle near the wrist, focus loss, close and reopen, and settings persistence. The 1.2 male and female shell meshes both contain the Items and Data button nodes and reference the Xbox English case atlas used by the existing paint patch. In-game lettering, command routing and measured 1.2 latency remain open.

## What is in the full release?

| Area | What RC24 contains | Decision for 1.2 |
| --- | --- | --- |
| Device settings | FILTHY on the worn Wrist-Boy and paused Pip-Boy, feature selection, reload preference and wrist settings. | Port first. Prove both surfaces, pointing, back navigation, persistence and stock behavior with Filthy off. |
| Seated comfort and controls | Height calibration, separate seat contexts, grip settings, hand poses, movement zones, optional sprint, controller model/editor, nine supplied controller preset INIs and up to eight saved mappings. | Bring back seated height first. Reconcile left-click sprint/auto-walk, Y hold, tracking, and grip ownership before restoring shortcut overrides. |
| Inventory and items | Weapon and consumable wheels, pouch interactions, stimpaks and food handling. | Compare each action with native 1.2 Favorites, physical backpack and holsters. Test either hand, an occupied grip, and return to stock handling. |
| Weapons and physical effects | Reload settings, weapon tutorials, recovered magazine parts, bottle/glass effects and accompanying data. | Keep per-character preferences. Check native ammo swap and partial-magazine behavior before enabling any override. Port parts and glass as separately selectable content. |
| Controls book | Physical book, placed references, reader, twelve illustrated pages and PDF. | Revise pages 4 and 10–12 for 1.2 before shipping the book. The installer preview includes a five-page manual in PDF and text. |
| Vehicles | RC24 documents Uhmatt 8b cars, trigger throttle/brake, stick or physical rim steering and exit. Vehicle and vehicle-input DLLs ship. | Retain Uhmatt as the first regression target. Give other vehicle frameworks independent adapters and install choices once tested. |
| Other experiments | Flight, creature riding, pool, physical workshop, command and Eyebot have differing histories. RC24 ships a workshop DLL. Pool has its own package. The public RC24 car release does not establish all these features as playable. | Keep experiments off the public 1.2 selection screen until their dependencies, operation and exit paths are proven. Track each separately. |

The save-dependent plugins are `Filthy Casual Controls Book.esp`, `Filthy Casual Glass.esp` and `Filthy Casual Reload Parts.esp`. Preserve their names and record identities on upgrade. A standalone flashlight install introduces none of them. [RC24 package and notes](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.8.0-beta.4-rc.24)

## First-cut scope for TTR 1.2 (decided December 6, 2026)

Rule: add only what Kupo's 1.2 does not do, and never override a native control. Every option must leave stock behavior unchanged when off.

**A. Built, ship after verification**

| Module | Check before shipping |
| --- | --- |
| Filthy Flashlight | Compare against stock 1.2 for a native flashlight. |
| Articulated Fingers | Coexists with Kupo's reload and grip poses. |
| Seated Height (default keep) | Saved per-activity offsets alongside native recalibration. |
| Grip pressure, Walking response | None beyond the off/on check. |
| Weapon wheel, Aid wheel (custom layouts, saved profiles) | Profiles create, switch, save and survive restart. Favorites still works. |
| Auto mouth use | Own checkbox. Test backpack, holster and world items. Must not fire alongside Kupo's hold-A/X use. |
| Empty bottles and glass | None beyond the off/on check. |
| Saved controls | Default off. Never override his bindings without a player choice. |
| FILTHY Pip-Boy menu | Worn and paused Pip-Boy. Only installed modules appear. |
| Player manual | Update to match Kupo's current controls list. |

**B. Needs a 1.2 port (first-cut commitments)**

| Module | Work |
| --- | --- |
| Reload mode switching | Locate the 1.2 `bManual` byte. Add a V120 adapter. Pip-Boy on/off toggle, assignable to a control later. Keep Kupo's pouches and magazines as they are. |
| Weapon tutorials for every gun | Extend the 1.1.7 tutorial to all weapons on 1.2. |
| Holster layer | Layouts (Infinity, Diamond, Arc), saved holster profiles and hover previews. Split from the Workshop DLL. Uses Kupo's markers and never replaces them. |
| HUD and Dialogue | Re-derive offsets from the verified 1.2 binary, then port. |
| Physical Controls Book | Revise pages 4 and 10-12 for 1.2 and port the book. |
| Driving, all cars with Arcade handling | Vehicle adapters for each framework (Uhmatt first, then New Vegas Drivables and others). Record original mod version and car per result. Experimental until proven. |

**C. Cut, because Kupo's 1.2 covers it:** sprint and movement zones, his holsters, backpack and Favorites, pouches and magazines, Live-Stim.

**D. Deferred:** Vertibird, creature riding, saloon pool, physical repair and crafting (including workbench recipes unless needed), settlement building, troop command, RobCo Eyebot, RobCo voice terminal.
## Why merging the archives fails

Both downloads provide `NVSE/Plugins/SeatedControls.dll`. MO2 resolves one winning file. On TTR 1.2 the current loader registers the focused wrist handler and returns before the full input layer and full-suite message handler start. Copying RC24 settings, the DLLs or a historical feature file into a 1.2 profile cannot activate the missing code paths. The native settings, input and vehicle modules also need individual host checks. The implementation should share the released lamp and register each additional feature only when its 1.2 adapter is ready. [Plugin entry point](../plugin.cpp) · [TTR control comparison](TTR-CONTROLS-CURRENT.md)

## Community and vehicle comparison

| Project or request | What the evidence says | First useful test |
| --- | --- | --- |
| Uhmatt Drivable Cars 8b | The documented RC24 provider. Its author warns that other mods toggling player controls can interfere while driving. | One stock Roadster, seat entry, rim grip, throttle/brake, draw/holster, exit and regained on-foot controls. [Author’s page](https://www.nexusmods.com/newvegas/mods/63890) |
| New Vegas Drivables | A player linked this specific framework in the Filthy thread on December 2. It targets FNV and TTW and covers several vehicle classes. That gives us a concrete compatibility candidate. | Start with one car and a clean dependency list. Test the provider's native entry and movement before binding Filthy's seat and wheel. Treat other vehicle classes as separate work. [Filthy forum thread](https://discord.com/channels/1570233209462194208/1571060785801855126) · [Author’s page](https://www.nexusmods.com/newvegas/mods/100007) |
| The Frontier | December 3–4 server posts asked about an interior driving view and VR vehicle support. The search also found a personal use remark without a build, load order or repeatable driving test. Compatibility remains unverified. | Identify the precise release and car; record entry, stereo interior, driving, collision, exit and save/reload in an isolated profile. A result for the full mod will not establish a standalone car pack. [TTR community](https://discord.com/channels/1570233209462194208) |
| XRE Cars | Another published vehicle engine. It is a separate provider from the one RC24 documents. | Lower priority unless a player supplies a specific request or test setup. [Author’s page](https://www.nexusmods.com/newvegas/mods/49042) |

The same forum currently lists Natural Locomotion, Hands-On Activators, Dynamic Ammo Swap, Gun Rattling and an RT Lighting Intensity Slider. These are useful coexistence checks for our movement thresholds, grip interactions, reload shortcuts, controller feedback and flashlight lighting. Their presence is evidence of overlap, not proof of a conflict. Kupo also asked for the flashlight in the Filthy thread on December 3. [Filthy thread](https://discord.com/channels/1570233209462194208/1571060785801855126)

## Proposed order of work

1. **Now — keep the public downloads clear.** Standalone on 1.2, full RC24 on 1.1.7. Use one winning flashlight DLL. Keep the released lamp bytes as the regression reference. The modular preview and the official standalone can each install the same lamp.
2. **Next playable milestone — on-device height and settings.** Compare stock TTR 1.2 inputs in the isolated profile. Verify the exact host and calling conventions for each device and height adapter. Open FILTHY on both devices, change and save one setting, restart, and demonstrate that disabling it restores native behavior. Repeat the flashlight shadow/RT check alongside it.
3. **Next installer milestone — genuine gameplay choices.** The field preview offers ground height, grip and walking response. Add wheels and remapping when their device routes pass. A shared core owns the 1.2 dispatcher; feature choices supply assets and defaults. Keep the on-device menu limited to installed modules. Cover flashlight-only, one optional feature, the combined set and an RC24 save migration. Keep personal settings, controller slots and required ESPs through reinstall.
4. **Then — physical content and vehicles.** Rework book, reload parts and glass independently. Validate Uhmatt first and New Vegas Drivables second. Record the original mod version and exact vehicle for every result. Make flight and riding their own choices with distinct dependencies.
5. **Longer term — publish the reviewed modular suite.** Add illustrated installer pages and an author-editable description per component. Keep a small standalone flashlight download for players who asked for it. Promote pool, workshop, command or other experiments individually after reviewing the feature with the wearer.

## Editing and trying the installer

Edit each question, checkbox label, description and default selection in [ModuleConfig.xml](../installer/fomod/ModuleConfig.xml). Edit the name, version and website in [info.xml](../installer/fomod/info.xml). The [art layout](../installer/render_art.py) uses the original recliner illustration and controls-book lettering. Run `python installer/render_art.py` after changing a card. Run `build.cmd`, then `python tools/package-modular-preview.py --master "PATH/TO/FalloutNV.esm"` to rebuild the ZIP and check the packaged selections. [Installer builder](../tools/package-modular-preview.py)

In MO2, choose **Install a new mod from an archive** and open `outputs/Filthy-Casuals-TTR-1.2-Modular-Preview.zip`. Hover over an option for its illustration and description. If Filthy Flashlight is already enabled, clear **Filthy Flashlight** on **Gear and crafting** to keep the standalone copy. To test a different combination, install it under a new name and enable only the desired entry. Merging selections into an existing entry can leave files from a previously checked option.

For the next gameplay module, check a fresh install, a changed selection and an existing save. On the headset, exercise the feature alone and with the flashlight, restart, then disable it and check Kupo's native controls again. Record the host version and results before adding the new choice to the public download.
