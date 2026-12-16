# TTR 1.2 module checks and control ownership

December 5, 2026. The active headset profile contains Kupo's TTR 1.2, official Medium LOD, Filthy Flashlight and the base dependencies. The running game identified TTR 1.2, build 3E57903B. The installed TTR DLL has SHA-256 `31625212d1d9e9a70f427d18435bdc1cf38b7f7c6c5079795f9b21b3fdfc6950`. The released Filthy package supplies one gameplay DLL. Its 1.2 entry point registers the wrist handler and returns before the full-suite input and message handlers. The published full-suite RC24 targets 1.1.7.

The native comparison uses the installed 1.2 INI, actual stock and Filthy simulator sessions, and the earlier December 5 review of Kupo's official control posts and 1.2 announcement. The current Chrome session requested a Discord sign-in, so later announcement edits could not be checked during this pass. An expansion with no documented equivalent still needs a dependency and coexistence test. [Controls map and primary sources](TTR-CONTROLS-CURRENT.md) · [1.2 announcement](https://discord.com/channels/1570233209462194208/1570238629832564858/1577439471266300037)

### December 5 gameplay candidate

The local candidate adds the weapon wheel, aid wheel, finger animation, both FILTHY Pip-Boy surfaces and saved controls. The separately selected ground-driving module supports Uhmatt's Roadster with the stick and triggers. Every gameplay checkbox ran as the sole option. The entire set ran together in RT and raster. See the current status for the controller, inventory and vehicle outcomes and the stock Data-screen console command issue. [Runtime status](STATUS.md)

## All 21 proposed modules

The following table records the 0.3.0 baseline. Preview 0.4.0 adds ground height, grip pressure, walking response, drink empties and six workbench recipes. See the current field test in STATUS.md. Only row 1 had a playable Filthy 1.2 payload in the 0.3.0 installer. Rows 2–21 record the component exercised or the outstanding test. A component result does not establish in-game availability.

| Module | Current test coverage | Decision about overlap with Kupo |
| --- | --- | --- |
| 1. Flashlight | Installed release in the simulator, raster and active RT, stereo on/off; RT relight and traced-composite log. Stock light also responds without Filthy. | Reuse native power and RT controls. Keep the optional knuckle housing, cord, beam and foliage-shadow treatment. |
| 2. Articulated fingers | Free-hand approach weights, native contact endpoint and invalid-input fallback passed. Native grip and menu interaction with the Filthy finger adapter remain untested on 1.2. | Keep stock held poses. Compare free-hand curls with stock on each actual controller before assigning an option. |
| 3. Seated height | Height sampling, coordinate spaces and settings navigation passed. Saved height changes on the 1.2 devices remain untested. | Keep Kupo's two-arm calibration. Add only persistent offsets by activity. |
| 4. Movement and sprint | Sprint, hold and chord tests passed. | Native left-click sprint, one-second auto-walk and long-hold hand alignment keep priority. Consider opt-in stick zones and AP tuning. |
| 5. Controller profiles | Controls, INI round trip, menu click routing and layer startup passed. | Preserve native bindings and runtime overrides until a player explicitly selects a remap. |
| 6. Weapon wheel | Wheel selection, profile persistence and device preview passed. | Kupo already supplies Favorites and holsters. Offer a separate weapon wheel only for its distinct interaction. |
| 7. Consumables | Aid wheel and held-food logic passed. | Preserve backpack access, A/X use and Live-Stim. Physical mouth use and a dedicated picker are possible additions. |
| 8. Holsters and equipment | Equipment kits, saved links and rollback on busy/missing slots passed. | Kupo supplies eight adjustable holsters, haptics and shoulder fallback. Prioritize named layouts and previews. |
| 9. Reload and ammo | Eject state, recovery accounting and tutorial data/model checks passed. | Keep native reload, magazine insertion, pose training and pouch relocation. Verify any extra round recovery or preset against a stock partial magazine. |
| 10. Bottles and glass | Bottle impact and glass-hit logic passed. | Keep native grab, drop and throw. Add matching empties and impact effects where they differ. |
| 11. HUD and dialogue | Presentation and wrist UI logic passed. | Kupo owns HUD, opacity, wrist pages and dialogue turning. Add optional caption/name placement only. |
| 12. Controls book | Reader logic passed. The new 1.2 PDF/text manual was actually installed via MO2. | Document Kupo's current actions and the active Filthy binding. The physical reader still needs a 1.2 port. |
| 13. Driving | Arcade drive, frame conversion and road-fit logic passed. | Test the external car provider's entry, steering, seat and exit before adding VR steering. Uhmatt is the old baseline. |
| 14. Vertibird flight | Lever neutral, radial limits and invalid-height fallback passed. Flight is excluded from the current feature mask. | Test pilot inputs against the aircraft provider and preserve native controls on exit. |
| 15. Creature riding | Ride challenge component passed. Riding is excluded from the current feature mask. | Bighorner tack and Deathclaw riding need independent mount, dismount and on-foot handoff checks. |
| 16. Saloon pool | Cue, planner, match page and chalkboard logic passed. The older pool plugin requires the verified older host. | Keep table controls local to a match. Return hand input on exit. |
| 17. Physical repair and crafting | No current 1.2 runtime test for ED-E or the bench. Historical simulator checks are recorded separately. | Extend native repair with the physical handoff and recipe; preserve native workbench menus. |
| 18. Settlements and company | Fort message queue, saved choices and remapped references passed. Construction and recruitment remain untested on 1.2. | Keep the external fort provider's rules. Add placement and roster interaction only. |
| 19. Troop command | Shared device routing and Forts message tests passed. Field Kit orders remain untested on 1.2. | Test Enclave Commander ownership, radio selection and dismissal before assigning a grip. |
| 20. RobCo Eyebot | Flight lift and replay/snapshot/save/discard components passed. | Pilot and camera controls should apply only while using the drone. |
| 21. RobCo voice | Voice intent parsing passed for health, equipment, count, lamp on/off and unknown speech. Microphone recognition and execution remain untested on 1.2. | Kupo already supplies spoken dialogue. Keep Filthy queries and commands on an explicit terminal action. |

## Reproduced checks

- Forty x86 component executables were compiled and run, covering controls, fingers, height, wheels, repair-part handling, UI, GPU rendering, vehicles and pool. An outdated wheel test fixture was updated to exercise the current device preview. Additional fresh tests exercised Eyebot replay, voice intent parsing and flight gimbal limits.
- With Filthy on the normal DLSS profile, the 1.2 game logged the native RT composite, knuckle housing and wrist cord; both eyes showed the spot disappear and return. With stock DLSS in the simulator, both eye images were black even though the RT host reported ready. Stock on/off/relit captures became visible in a temporary copy omitting the upscaler helper. This is a simulator diagnostic. The real helper remains installed. The RT request alone in the no-helper fixture does not prove the traced path.
- At native resolution in the same no-helper fixture, a short near-wrist left-trigger tap opened the paused Pip-Boy Items page. A second tap returned to play. Both eyes showed this sequence with stock TTR and with Filthy Flashlight. This checks Kupo’s tap binding alongside the flashlight. The full-suite FILTHY page still needs a 1.2 port.
- MO2 2.5.2 displayed both branches of the new wizard. Next and Back worked. The manual defaulted on and the logger off. Installing the manual alone produced the PDF, text and MO2 metadata. All seven nonempty selections matched their intended bytes. No 1.2 FILTHY-tab latency figure or new headset acceptance is claimed.
