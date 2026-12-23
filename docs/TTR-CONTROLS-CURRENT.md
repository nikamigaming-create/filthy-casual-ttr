# TTR controls and the Filthy Casuals port

## Saloon Nine / TTR 1.2 add-on

In Goodsprings, aim at the Prospector Saloon table and press **A**. Use the **left stick** and **A** for **Play Sunny Smiles** (eight-ball), **Play Easy Pete** or **Play Chet** (nine-ball). Pick **Watch Pete vs Sunny** to stand at the rail while the two guests play. The **Easy Peasy Robot** installer checkbox changes Pete in all of these scenes, including the porch. Leave it off for human Pete.

For a player turn, brace with **left trigger**. In Easy Shot, squeeze and release **right trigger**. In manual mode, lock with **right trigger** and move the back hand forward. Look back toward a shooter if the rack pauses. **B** leaves an active stance and **B** outside the stance ends the rack. See the [setup and controls](SALOON-NINE.md).

## Easy Peasy Robot / optional test installer

On the Prospector Saloon porch in Goodsprings, aim at Easy Pete and press **A**.
Move the **left stick** to highlight **Pete? I thought they scrapped you.** and press **A**.
The next question sets up the 40% joke. Choose **Never mind.** for the usual topics,
or **Goodbye.** to end the conversation. See [installation and controls](EASY-PEASY-ROBOT.md).

## FC Headset Test / 1.2 local development build

Start with the [test card](HEADSET-CANDIDATE.md). **Quick**, **Light**, **Comfort**, **Gear**, **Controls** and **World** use the same list on the wrist and the paused Pip-Boy. Hold right trigger and cycle forward with right grip or back with left grip. The highlighted band marks the selected row. Use the paused panel for larger text.

For Aid, hold the right thumbrest and double-tap the left. For Weapons, hold the left thumbrest and double-tap the right. A moves forward, X moves back and B closes the wheel. Touch the center cap to return a held selection. A selected Stimpak goes back through the game's own return action. Check the count before and after.

The wheel shows items and the center cap without plates by default. Touch the items or the cap directly. Optional slot markers require `WheelMarkers=1` under `[Selector]` in the profile SeatedControls.ini and the guide assets. They leave touch targets and popups unchanged.

Equip **Kupo's Controls** with both hands away from the holsters. The reader follows the holding palm and can tip slightly as the other hand brushes a corner. Right trigger turns forward and left trigger turns back. Press B to put the reader away before loading another save.

Bring a drink to your mouth with your right hand. After you drink, the empty should stay in the same grip as you turn your wrist. Release it over a clear surface to set it down, or throw it to test an impact.

In the Roadster, squeeze both grips at the sides of the steering wheel to steer. Release to use the stick. The knees rise for hands-free steering and lower to clear your grip when you take the rim. Adjust the seat only while stopped. The initial pose change leaves the camera and saved adjustments intact.

**Gear** distinguishes the Infinity, Diamond and Arc presets from saved layouts. Move out of a holster before approaching again to refresh its preview. Save current replaces the selected layout. Check the slot before confirming. The test launcher keeps the add-on's settings, remaps, saved layouts and pool preferences in its own profile. The native game still owns calibration and character inventory.

## Vault-Tec multiplayer on the 1.2 candidate

Use Multiplayer and Host This Game for co-op. Set a password before hosting. Normal hosting can list the session online and attempt router discovery. Gamemodes offers Team Deathmatch and Free For All. Joining a session supplies the remote player body. No extra multiplayer connection or configuration is used. In the private multiplayer test only, the host starts the Prospector rack and shoots first. The guest observes the opening shot. Full turn exchange remains unverified. The ordinary package still uses local pool rules. Launching two separate saves alone does not connect them.

Checked December 5, 2026 against KUPOkinz's announcements, both posts in the controls channel, the installed MO2 profiles and the RC24 package. The latest announced base game mod is **TTR 1.2**. **Filthy Flashlight** is the standalone wrist light. **Filthy Casuals** is the wider gameplay add-on. Its published RC24 targets **TTR 1.1.7**. [Announcements](https://discord.com/channels/1570233209462194208/1570238629832564858) · [Filthy Casuals RC24](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.8.0-beta.4-rc.24)

## Private two-game controls / December 13

[Pair testing](../outputs/Multiplayer-QA.md) uses simulator commands and separate process mailboxes. No new controller binding or player menu is required. The site fixture is available only in a dedicated QA build. Normal single-player preferences are unchanged.

## Current play profile

The single play profile is **TTWVR 1.2 - Filthy Flashlight**. It uses Kupo's native 1.2 controls with the six-feature field preview enabled. Ground height, grip and walking use the presets in the field manual. The left-trigger wrist light, drink returns and saloon workbench recipes share the existing Filthy mod entry. The physical headset check accepted the latest moving-grass shadow fix. The earlier profile names in the following table document the comparison that preceded consolidation. [Standalone release](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/filthy-flashlight-v1.0.0) · [Full-mod release map](FILTHY-CASUALS-ROADMAP.md)

### TTR 1.2 gameplay candidate

Hold the left thumbrest and double-tap the right for weapons. Reverse hands for aid. Touch a model to select it or touch the center cap to stow it. Kupo owns the shoulder draw and Favorites. Hold the right trigger and cycle with a grip to reach FILTHY on either Pip-Boy. Controller mapping offers eight saved slots. Ground driving requires the original Uhmatt download. [Gameplay controls](../installer/gameplay-controls.txt)

### Current controls manual

The MO2 **Player manual** option installs `docs/Kupos-Controls-TTR-1.2.pdf` and `docs/TTR-1.2-controls.txt`. The five-page field edition includes native controls, the flashlight gesture, the earlier Filthy scheme, the reference profile settings and the field defaults. Grip pressure and walking response apply during gameplay. The Pip-Boy retains native inputs. The illustrated RC24 physical book and its reader still target 1.1.7. Future control changes belong in the editable text before rebuilding the ZIP. [Editable 1.2 manual](../installer/TTR-1.2-controls.txt) � [Module checks](TTR-1.2-MODULE-CHECKS.md)

## Profiles compared before consolidation

| Setup | Effective controls and settings |
| --- | --- |
| Selected in MO2 at the start of this review — FC Flashlight Headset 1.1.9 | Native 1.1.9 controls plus the wrist lamp. Left-stick click sprints. Hold Y to wait, longer for console. Hold left trigger near the Wrist-Boy for the light. Smooth turn at 50, loot from both hands, full body on, voice off. DLSS Quality, RT on, Frame Gen off. The physical backpack and one-second auto-walk arrive with 1.2. |
| FC Flashlight Headset 1.2 RT / FC Flashlight Headset 1.2 Raster | Same 1.2 base DLL, same flashlight DLL and lamp INI. The two profiles start on opposite sides of the Ray Tracing setting. Both have Drop Weapons on, Camera Tracking off, smooth turn at 50, both-hand loot and voice off. Use the 1.2 map below in either. |
| Full Filthy Casuals RC24 on 1.1.7 | Native left-stick click is Wait. With wheels enabled, hold left thumbrest and double-tap right for weapons. Reverse hands for consumables. Touch the center cap to clear, B to close, squeeze right grip to return a held selection to native handling. Movement zones and rim sprint are optional. On the worn device, hold right trigger and squeeze right grip to reach FILTHY, then use right grip to cycle pages. On the full Pip-Boy, point and right-trigger FILTHY, or hold right trigger and squeeze right/left grip to advance/go back. General contains reload mode. Features controls the optional shortcuts. [Device controls](NATIVE-SETTINGS.md) · [Full-suite bindings](../README.md) · [Vehicles](../vehicle-vr/INSTALL.md) |

The three flashlight profiles resolve their core DLL and lamp INI from the corresponding wrist mod. MO2 overwrite supplies a shared feature file with WristLight **and other historical features** enabled. The focused adapter on these builds supplies the light. A feature flag alone does not establish a working remapper, vehicle or settings menu. The personal Controls directory contained Touch/Quest input and action catalogs, with no saved profile slot or active-slot file. The runtime identity is compatible with several physical controllers. This inventory establishes MO2's disk configuration. Headset runtime or SteamVR user rebindings still need a button walk-through.

## Kupo's native 1.2 controls

Filthy Flashlight uses the native left-trigger hold near the Wrist-Boy.
Aim from the left knuckles and move the right hand into the light to cast
a shadow. Use **Pause → VR Settings → Ray Tracing** to compare the same
pose with RT on and off.

**Which Filthy features carry forward?** The standalone package contains one core DLL, the lamp mesh, textures, settings, README and license. On 1.2 the focused adapter provides the knuckle lamp and presentation support. The full 1.1.7 suite adds seated height/pouch, weapons and consumables wheels, hand comfort, optional movement zones and sprint, reload/tutorial settings, the FILTHY device pages, controller remapping, physical item interactions, the controls book and optional vehicles/riding. Fresh RC24 installs select features on the device. Historical headset shortcut sheets and a shared MO2 feature file do not describe the active bindings on the focused 1.2 build. Pool has a separate package. Workshop and Command remain outside this port's first milestone. [Suite features](../README.md) · [Vehicle requirements and status](../vehicle-vr/INSTALL.md)

A/B are the right controller's face buttons and X/Y the left controller's in the published layout. A/X below means use the acting hand. The controls posts predate 1.2. For physical backpack, weapon pickup and limb healing, use the later release instructions. [Calibration, movement and firearms](https://discord.com/channels/1570233209462194208/1570243281382670581/1576759184307781685) · [Melee, holsters, wrist and advanced controls](https://discord.com/channels/1570233209462194208/1570243281382670581/1576759186748866781) · [1.2 changes](https://discord.com/channels/1570233209462194208/1570238629832564858/1577439471266300037)

| Situation | Input and effect |
| --- | --- |
| Calibration | Kupo's guide starts standing upright when opening Virtual Desktop or SteamVR on Frame. It describes enabling Forward Tracking Data in Virtual Desktop for Quest. In game, sit or stand at the desired height, extend both arms forward and hold both triggers. Repeat to recalibrate. In 1.2, spatial full-body tracking is the default. Camera Tracking on selects IOBT through Virtual Desktop. |
| Move and turn | Left stick moves. Click to sprint. Click and hold for one second to auto-walk at the chosen speed. Right stick left/right turns, down crouches or sneaks, up jumps. Right-stick turning also works in dialogue. |
| Interaction and menus | Point and press A/X to activate. Grip picks up an item. Scroll loot with the right stick. B opens V.A.T.S. Y pauses, a hold waits, a longer hold opens console. In competitive matches the pause action opens the browser/scoreboard. Triggers select pointed prompts. Console pointers select a world object or entity. In dialogue hold A to speak and release to finish when voice is enabled. |
| Favorites and virtual holsters | Click right stick, choose direction and release for Favorites. On the wheel, trigger a numbered slot to enable/disable it, or trigger empty space to change holster visibility. Up to eight slots. Grip for three seconds to move a slot. Pull with the other grip to resize. Cycle a slot off/on to reset it. Holster entry gives haptic feedback. Place an item directly in a slot, grip to draw, and return it, swap to an empty slot, pack it or drop it. |
| Draw, aim and pick up a weapon | Grip at a shoulder for an unassigned weapon. With Drop Weapons on, maintain grip to retain an equipped weapon. A physical or gravity-glove pickup equips temporarily. While one-handing, hold A/X to assign to the shoulder or place in an empty virtual holster. Wrist/Pip-Boy equipment can replace the previous shoulder weapon. Dual wield from holsters and reload one weapon at a time. Hold A/X to toggle that hand's crosshair. |
| Firearms | Weapon-hand trigger fires. Trigger on the relevant part operates bolts, slides or scopes. Hold trigger for smoothing. Retract the bolt/slide and press A/X to lock it. Hold A/X and pump with the other grip on a pump-action. A/X then flick the wrist for a gate. A weapon swing bashes. An empty offhand can punch while the other hand holds a weapon. |
| Ammunition | A/X ejects. To retain a partial magazine, grip it, press A/X and return it to the pouch. Hold trigger at pouch for one second to choose ammo type. Hold grip there three seconds to reposition. For an untrained magazine, take it from the weapon and hold A/X for one second to save a pose. Standard magazines have authored poses from 1.1.9. In 1.2, physically pick up or gravity-glove loose ammo or a magazine and insert it. Check remaining rounds in game before promising what a dropped partial retains. |
| Melee and throwing | Draw at a shoulder with grip. Swing for a melee hit. Trigger is contextual for heavy attack/block. Add directional movement for a special attack. Grip an empty hand to punch. For a throwable, draw with grip, pull with the opposite grip to prime, then release the carrying grip to throw. |
| Inventory and backpack | Release an item over either shoulder to stow virtually. Reach behind either shoulder with trigger to pull the physical pack. It tracks carried weight and stacks, holds items where placed and has five exterior weapon surfaces. Grip opposite sides and stretch using the triggers to resize. It returns to the body beyond one metre. Point, grip and flick toward yourself for gravity gloves. Draw food, drugs or healing items and hold A/X to use. |
| Live-Stim | Grip at the neck for a stim, hold trigger and inject. For a limb, hold A/X together with trigger while injecting. Hardcore can consume a Doctor's Bag. The older controls post uses a different sequence. |
| Worn and paused devices | Right trigger near the wrist opens/closes the worn screen. While there, hold right trigger and squeeze grip to change category. Grip changes page. Follow each screen's prompts. Tap left trigger near the wrist for paused Pip-Boy. **Hold left trigger near the wrist for flashlight power**, then aim with the left hand. |
| Hand alignment | Hold either stick click over three seconds and use the opposite stick while holding. Test this independently of the shorter sprint, auto-walk and favorites gestures. |

## Release history from the first local build

The first post in this server's announcements channel is 1.1.3. For earlier builds the version labels and settings below come from the local original ZIPs. No separate 1.1.1 archive or first-party change list was identified. The archive number in Downloads is not a version.

| Base | Changes that matter to play, testing or the port |
| --- | --- |
| 1.0.0 | Two local archives bear this label, with DLL hash prefixes 924eca21 and c9d047d4. The former ships smooth turning, full body and DLSS Performance at 165%. Per-build control changes between them are undocumented here. |
| 1.1.0 / 1.1.2 | 1.1.0 archive e428c4bd ships 150% resolution. Three archives label themselves 1.1.2, with DLL prefixes c565a6c2, 4c45d6e5 and 7eb72860. The checkout records native dropped-ammo and save restoration on the last. Keep the binary identity alongside the release name. [Build history](STATUS.md) |
| [1.1.3 · Nov 12](https://discord.com/channels/1570233209462194208/1570238629832564858/1570399897046356140) | VR Settings moved under Pause/Settings. Trigger pointers confirm prompts. Fixed paused Pip-Boy perks, hands after death, co-op vault intro, pickup/body sync, XP and host difficulty/hardcore sync. |
| [1.1.4 · Nov 12](https://discord.com/channels/1570233209462194208/1570238629832564858/1570515912820265081) | Hold A/X to use or equip a held item. Seated calibration improved. Added turn speed and loot-hand selection, physical dropped ammo, movable body inventory spheres and real-time multiplayer V.A.T.S. |
| [1.1.5 · Nov 14](https://discord.com/channels/1570233209462194208/1570238629832564858/1571149761212321864) | Eight configurable holsters on the Favorites wheel, adjustable size/position/visibility and shoulder fallback. Custom MP3 radio, corpse interaction fix, server browser and multiplayer name, fast-travel, NPC, door and lock sync fixes. |
| [1.1.6 · Nov 14](https://discord.com/channels/1570233209462194208/1570238629832564858/1571334152991670432) | Instant equip, dual wield from holsters with an accuracy penalty, left-hand alignment and limb stims. Added experimental team deathmatch/free-for-all, classes, bots, lobby and timed Megaton rounds. |
| [1.1.7 · Nov 15](https://discord.com/channels/1570233209462194208/1570238629832564858/1571768659221946418) | Dialogue turning, music folders and additional audio formats. Competitive damage, hitboxes, limb damage, player wounds/self-hits, scoreboard and multiplayer menu/death sync changed. RC24's full-suite reference. |
| [1.1.8 · Nov 25](https://discord.com/channels/1570233209462194208/1570238629832564858/1575362194080661514) | Native sprint moved to left click, wait/console to Y holds. Stick holds adjust hands. Stock wrist light gained directional RT shadows. Experimental RT lighting, DLSS and dithering changed. Hand smoothing, Steam Frame controls, terminal pointers, pouch persistence, holster reach/visibility, weapon-state retention, duplicate favorites, held-object physics, muzzle flashes and multiplayer ragdolls changed. |
| [1.1.9 · Nov 29](https://discord.com/channels/1570233209462194208/1570238629832564858/1576740016250429520) | Authored reload poses and a one-second override. Added Fill frame generation, adjustable foveated rendering, up to 275% resolution, Windows 10 RT and FSR/RT improvements. Optional LOD tiers and MO2 LOD builder. Local RT flashlight preview showed black eye borders. |
| [1.2 · Dec 1](https://discord.com/channels/1570233209462194208/1570238629832564858/1577439471266300037) | Auto-walk, physical pack, grip-to-retain weapons, temporary equip, dynamic holsters and haptics, loose ammo insertion and revised stims. New tracking default, console selection, scope fixes, restored recommended defaults, RT border and ghosting fixes. |

## Changes to plan

The Filthy Casuals beta thread records the standalone promise and a December 3 player asking for the flashlight. The wearer approved the moving-grass fix and Filthy Flashlight 1.0.0 is released. GitHub still lists RC24 as the latest public suite. [Standalone discussion](https://discord.com/channels/1570233209462194208/1571060785801855126/1577343121610637487) · [Player follow-up](https://discord.com/channels/1570233209462194208/1571060785801855126/1578188702541287547)

1. **Standalone light release regression checklist.** Use one install and the native wrist gesture for RT and raster. Test the final ZIP from cold starts in each mode and switch RT on → off → on while lit using Pause → VR Settings. In both final eyes check daylight borders, a localized wall spot, movement to the floor, darkness with the lamp off or aimed away, and relighting. In a headset, repeat near-wrist tap versus hold, slow/fast wrist aim while turning the head, seated reach, cable/housing alignment, occlusion, menu return and save/reload. Record headset/runtime, settings and package hash. Release to players after the wearer check or explicitly label a test build. [Install and compatibility](TTR118-WRIST.md)
2. **Take a stock 1.2 control pass before assigning new shortcuts.** Use the same QA save and post-calibration pose with stock, flashlight-only and each proposed Filthy feature. Log tap/hold/release, hand, duration, context, native result and any extra action. Prioritize left-click sprint/auto-walk/hand adjust, Y pause/wait/console, wrist tap/hold and shoulder grip versus trigger. Try Drop Weapons both ways. Check menus, full and partial magazines, backpack and holsters with an occupied and a free hand. Record installed MO2 and runtime overrides for any disagreement.
3. **Port Filthy Casuals in small groups.** Start with one shared flashlight implementation and one winning core DLL. Preserve settings and save-dependent data when moving from standalone to suite. Next bring back FILTHY and feature selection on both devices, then seated height, wheel gestures and remap profiles. Keep stock behavior with features off. Compare Kupo's sprint, auto-walk, smoothing, ammo recovery, pouch and holsters before enabling any equivalent add-on by default. Test an occupied grip with weapons, stims and the backpack. Vehicles, riding, book and other optional providers follow their own compatibility and regression checks. Verify the exact 1.2 hash and calling convention for each adapter. [Compatibility evidence](../adapter-evidence.txt)
4. **Port the illustrated physical controls book to 1.2.** The printable 1.2 manual is available in the modular installer. Keep the 1.1.7 edition with RC24. Page 4 currently illustrates left-click Wait. Page 11 illustrates left-stick console. Page 10 shows virtual shoulder storage only. Page 12 shows the old reload/tutorial/settings/Wait shortcuts. Update pages 4, 10–12, review pages 5–7 for retained grips, authored mag poses and loose ammo, and retain page 9's correct flashlight gesture. Add the version to the cover and identify optional add-on actions on their own page. The builder embeds illustrated spread PNGs for many pages. Update their visible text as well as the page definitions, regenerate both PDF and world textures, then read each spread in game. [Book builder](../tools/build-controls-book.py) · [Book controls](CONTROLS-BOOK.md)
