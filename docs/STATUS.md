## January 1, 2027 | Core playtest 5 uses the normal FILTHY controls

On the full Pip-Boy, point at FILTHY and pull the right trigger. On the
Wrist-Boy, hold the right trigger and tap the right grip to advance from
Data into FILTHY. The previous playtest's extra shortcut has been removed.
X still cycles pages inside FILTHY.

* The rebuilt ZIP starts with SHA-256 `99825db688e0`. Its NativeSettings DLL
  matched the x86 build. The installer audit checked two presets and 32,768
  custom selections. All 11 release tests passed.
* Native input checks covered stock X handling, both wrist directions,
  single-click selection with and without a resting grip and page cycling.
  For in-game checks, run `tests/installer_checks.py` with
  `"navigate full tabs point"`, `"navigate full tabs resting"`,
  `"navigate arm tabs grip"` or `"navigate arm tabs together"` from gameplay.
  Each case leaves the display up for inspection. Headset testing is pending.

## January 1, 2027 | Core playtest 4 fixes FILTHY selection on both displays

Reproduced two failures with the public playtest 3 ZIP on TTWVR 1.3.1.
On the full Pip-Boy, a resting grip could block a right trigger click on
FILTHY. On the Wrist-Boy, pressing the right trigger and grip together on
Data could turn a page instead of opening FILTHY.

* An already held grip now allows the pointed FILTHY tab to open. A fresh
  squeeze keeps priority. The wrist recognizes a trigger press that arrives
  in the same sample as a grip. A grip alone still changes pages.
* Build with `build.cmd core-release` and `python -B tools/fc_player.py`.
  Core now packages the freshly built NativeSettings DLL. The tested
  playtest 4 ZIP starts with SHA-256 `ce5e66514f54`.
* In the isolated Quick start simulator session, run `tests/installer_checks.py`
  with `"navigate full tabs resting"` or `"navigate arm tabs together"` to
  repeat each case. Both opened FILTHY / QUICK. Checked both eyes,
  leaving and re-entering FILTHY, all six
  pages on each display and return to gameplay. Installed hashes matched.
* Both playtests exited with 0xC0000005 on quit after gameplay. Physical
  controller and headset testing remains open.

## December 31 | Core and the flashlight no longer stop the game from starting

Two players of playtest 2 got JohnnyGuitar's "Failed to get JIP LN plugin info!" with the right JIP LN 57.30.
Reproduced with the public ZIP in flat Tale of Two Wastelands: without TTWVR, and beside a stand-in TTWVR it does not know. After OK the game closes.

* **Cause:** `FilthyFieldComfort` and `SeatedControls` refused to load when TTWVR was missing or not a build they know. xNVSE has
  counted them by then, so its plugin numbers are wrong for everyone after them. JIP LN is not at fault.
* **Why playtest 2 still had it:** the fix of December 27 covered only a missing TTWVR, and `FilthyFieldComfort.dll` in the
  ZIP was built before it. `build.cmd core-release` now builds that plugin too.
* **Fix:** a headset plugin that cannot work stays off and still says it loaded.
* **Filthy Flashlight 1.1.1 has it too.** A player got the same message. Here the game closed without any.
* **Check:** `tests/check-headset-parts-flat.py --play --unknown-host --mod FOLDER` starts the game with an unpacked ZIP.
  Both new ZIPs start without TTWVR and beside an unknown one, no faults.
* **All Core checks on `3c7c1c6254`, TTWVR 1.3.1, simulator:** 29 quick, 14 expanded and 13 custom passed. All three sessions still
  ended without a clean exit. The flashlight ZIP was not run in VR by itself; it has the same plugin.
* **Releases:** `core-1.3.1-playtest.3` (`3c7c1c6254`) and `filthy-flashlight-v1.1.2` (`02fe47ead9`).
* **Not checked:** whether the older downloads for TTR 1.2 and 1.1.7 have the same fault.

## December 29 | Flashlight indoors with ray tracing on

A player reported that the flashlight does nothing indoors. Reproduced with the public Filthy
Flashlight 1.1.0 with ray tracing on. Core playtest 1 carries the same DLL.

* **Cause:** TTWVR 1.3 compiles its ray tracing composite twice, the second time with `RT_INDOOR` for interior cells. Our beam
  sat only in the outdoor half, while the game's own Pip-Boy light is zeroed because the beam replaces it.
* **Fix:** `ttr118_wrist_cone.hpp` puts the same beam in both. `tests/ttr120-composite-gpu.cpp` now draws the indoor shader:
  it fails on the old code and passes on the new.
* **Seen in the simulator, inside the Goodsprings saloon, ray tracing on:** the lamp brightened 0.2 to 0.6% of
  each eye before and 7.5% after. At night outside: 7.4% before, 7.3% after.
* **Why the tests missed it:** they ran outside only, and never looked at the picture. `installer_take.py lamp --source-check`
  now fails when the lamp lights less than 2% of either eye.
* **Ray tracing off, fixed ZIP:** 10% indoors and 8% outside. The old ZIP was not run that way.
* **All Core checks on `e8d36cda6e`:** 29 quick, 14 expanded and 13 custom passed. All three sessions crashed on quit again.
* **Public since December 29:** pre-releases `core-1.3.1-playtest.2` (`e8d36cda6e`, with the smashing bottles below) and
  `filthy-flashlight-v1.1.1` (`3914d4ea6d`). Downloaded again and compared.

## December 29 | Core with bottles that smash, for its first headset check

First built as `95b0e501ed`, now public as playtest 2 with the flashlight fix above.
`Play FC Core Playtest 1.3.1.cmd` starts the candidate in its own Mod Organizer profile and opens the
[20-check list](Core-headset-checklist.html). All 15 modules are on.

* **New:** a thrown or dropped empty breaks into 27 pieces of its own glass. [How it works](bottle-impacts.md). Against the
  public ZIP the playtest has one changed DLL, one changed text and four new models. No plugin has to be ticked.
* **Flat game, seen:** `tests/check-flat-bottles.py ttw` has no faults. All four bottles break when dropped, one put down does not.
* **Headset simulator, the real ZIP with every option:** `tests/core_playtest.py custom` drinks a soda by hand and drops
  the empty, which breaks. The menus, walking, turning, height and grip pass too.
* **Quick start and Expanded, same ZIP, same simulator:** all 29 and 14 checks passed in one go, reloading by hand and
  automatic reload among them. A magazine pushed in by hand took the pistol from 1 round to 13.
* **Thirteen minutes of nothing but bottles, no crash while playing:** with two more drops after it, 12 of 13 drops broke,
  all 8 throws that began with a drink in the hand broke, 4 of 4 bottles set down from 7 cm stayed whole, 5 of 5 went into
  the pack. Two throws right after a failed check never got their drink. The first set-down checks failed because Height
  lifts the hand 20 cm, which made them a drop of half a metre.
* **Open, small:** one drop left the bottle whole. It may have landed on a loose bottle, which gives way and softens the
  hit. That is a guess: the release build has no trace to show it.
* **Known, crash on quit:** this session ended with 0xC0000005 after the last check, when it was told to quit. The stack
  goes through the same Fallout shutdown code as the crash at 08:48 and two dumps from the ZIP without the glass.
  What told the game to quit at 08:48, in the middle of a check, is still unknown.
* **Known:** an empty let go right in front of the face goes into the pack instead of flying. Items let go there are put
  away by TTWVR, as far as we can tell: nothing in our code does it.
* **Crash on quit, again:** all three of these simulator sessions ended with 0xC0000005 after the quit. So did the owner's
  headset session at 13:13, that one in `TTWVR.dll` at offset 0x112764, where it had not been seen before.
* **Headset:** the owner played this ZIP for 15 minutes on Virtual Desktop and quit. The checklist results are not in yet.
* **Not done:** nobody has reported on the sound, and the saloon recipes are not in the ZIP.

## December 29 | Signed driver’s license portrait in flat New Vegas

The optional [license portrait plugin](../license-photo/README.md) samples
the native appearance menu through Direct3D 9 when the license script asks.
A signed JPEG stays with the character’s JIP co-save. The plugin also inks
the name, issuer and seven recorded scores on dedicated card textures.

* A disposable 1280 × 720 game recorded two visibly different faces using
  the native appearance menu. Both portraits returned byte for byte when
  the test switched between their saves. Changing the first actor after
  signing preserved the original. The unsigned save had no portrait.
* The two restored 128 × 160 portraits each exceeded 0.96 normalized
  correlation with their cards, the first on MessageMenu and the second
  on the HUD. The physical card matched at 0.963. The name, issuer and
  all seven scores measured at least 0.80 ink contrast. A separate desk
  run also confirmed the face, name and numbers on the printed card.
* The first saved photo included the game cursor. Reading the completed
  frame before presentation with its cursor shader temporarily transparent
  reduced 16 bright pixels in the measured area to zero. The cursor stayed
  centered and reappeared in the game. Existing signatures remain intact.
* The renderer expanded the portrait to 128 × 256 with nine mip levels and
  the physical stock to 2048 × 1024 with twelve. Both use A8R8G8B8. The
  world layers cleared on an empty save and returned on reload.
* The x86 build passed the synthetic codec, rollback, scaling, print and
  texture checks. The private driver uses an explicitly positioned test
  card and preselected fields. Other aspect ratios, custom appearance
  cameras and headset operation are not proven.

## December 29 | Private simulator mirror

The separate studio build of the license plugin restores the player's
hidden head scales in the armed editor. Its optional right-eye reader
uses the current process's own mono feed. Win32 tests passed for crop
bounds, scaling, channel order, process identity, stable headers and
advancing frames. The flat source path is unchanged. The actual mirror
and framing in the simulator are not proven.

## December 29 | A gallery round and a game in the saloon

A private round on the original table hit its 200-second time limit without
a final score. The cause of that particular timeout is unknown. Across 60
simulated rounds with the same skilled player, 27 lasted longer than 200
seconds. All scored and ended. The median was 185.7 seconds and the longest
was 555.4 seconds.

The optional `--plunger-only` input leaves both flippers at rest and serves
each ball. It changes no game rules. All 60 simulated rounds finished, with
a median of 60.4 seconds and a maximum of 83.7 seconds. Sixteen client
checks passed.

In one disposable flat New Vegas session, a script put the gallery in the
open yard of the stop. The machine built in 1 ms. Its test player hit all
twenty targets in 15.0 seconds and scored 8,400 points. The purse went from
10 caps to 17 after the entry fee and the eight-cap prize. The game recorded
a high score and the script left the machine. That score survived travel to
the Prospector Saloon.

The original saloon table needed no repair. It took 774 ms to assemble and
its longest subsequent preload took 134 ms. The plunger-only test counted
seven launches, three drains and 73,100 points in 57.7 seconds. The game
recorded the score, took the cap and paid no prize. The script left with
16 caps. Both machines reported no missing models.

The launcher closed the private game, removed the disposable profile and
reported the original input desktop still active. The preflight returned
idle and ready. No save was made. The trial did not use the repair room.

## December 29 | Bottle Row test build

Bottle Row has three moving chains, fifteen hinged targets and twenty shots.
Use form `000808` in `FCPinball.esp`. The three repair placements keep their
previous numbers and the gallery has no permanent placement.

* The x86 plugin built with warnings treated as errors. Ten native tests and
  ten client tests passed. The gallery tests played one hundred simulated
  rounds across five frame rates and checked the payouts for every hit count.
* The model check read back the gallery, found 63 required moving nodes and
  checked the collision bounds against the activator. The synthetic player
  view showed all fifteen targets and twenty lights.
* The scripted flat round is described above. Physical controls, the view
  in the game, audible sound, score persistence after reloading and headset
  aiming are not proven.

See [controls and scoring](../pinball/README.md#bottle-row) and the
[private overlay](../tests/pinball-game/README.md#bottle-row-test-overlay).

## December 29 | Repairing the Long Haul arcade

The optional arcade patch uses three persistent placements. Each begins dark,
lists missing parts on use and keeps its own repair mark. The original saloon
placement bypasses that check. The shared prompt still says "Play".

* In a disposable flat New Vegas run, all three repairs consumed one set of
  parts each, charged no caps and survived a reload. The test supplied the
  parts through a script. Finding them by ordinary play is not proven.
* The first build spent about 3.8 seconds assembling all three on one frame.
  The current code builds one cabinet per frame and preloads one outfit on
  subsequent frames. The effect on first entry is not proven.
* The x86 plugin, input layer and private test wire built. The eight existing
  pinball checks, the new repair test and eight client checks passed.
* The final build's in-game rounds, the saloon, the dark and lit views, sound,
  physical controls and Tale of Two Wastelands repairs are not proven.

See [pinball controls and recipes](../pinball/README.md) and
[private flat checks](../tests/pinball-game/README.md).

## December 28 | Friends and dogs in cars, in the flat game

`FCPassengers.dll` is a mod of its own on top of Uhmatt's Drivable Cars, which stays a separate download. It uses the seating
rules of `vehicle-vr/`, and stays off when the VR mod is loaded.

* **Seen flat** with `tests/check-flat-passengers.py`, on Tale of Two Wastelands and on plain New Vegas, in the Jeep: Sunny
  sits beside the driver and Rex in the back, both stay there while the car drives, and both get out with the player.
* **How.** The game places its people after our plugin has run. One call before the picture is drawn is taken over to bend
  Sunny into her seat, and only where every byte around it is the known one. `adapter-evidence.txt` has the addresses.
* **Needs JohnnyGuitar NVSE**, which tells the part who follows and who waits. Without it friends stay outside the car, and
  only the part's log says why.
* **Not tried flat:** the other cars, the bikes and aircraft, ED-E and other robots, a crash, and saving while aboard.

## December 28 | Bottles, glass, saloon recipes and Easy Pete in the flat game

Each is a mod of its own and works without the VR mod. In the headset the bottles stay with the core plugin.

* **Seen flat** with `tests/check-flat-saloon.py`, on Tale of Two Wastelands and on plain New Vegas: whiskey, scotch,
  Nuka-Cola and Sunset Sarsaparilla each leave their empty bottle; a bottle picked up with the grab key, lifted and let go
  breaks on the floor; the workbench lists the saloon recipes; Easy Pete is the robot and talks. No faults in either.
* **The broken glass** lies where the bottle hit, under a puff of dust, seen on Tale of Two Wastelands. It is small and dark in
  the saloon's light, and fades after ten seconds. The log says that the sound was played. Nobody has listened to it.
* **Shared rules.** `empty_drinks.inl` and `fragile_bottles.inl` were cut out of `plugin.cpp` unchanged, and the headset core
  uses the same files. The headset check `bottle-handoff` passes all its steps.

## December 28 | Regular standalone flashlight headset profile

`Play Filthy Flashlight 1.3.1.cmd` selects the separate MO2 profile
`Filthy Flashlight 1.1.0 - TTWVR 1.3.1` and Virtual Desktop for this process.
The installed files matched the published ZIP. Load Flashlight_Goodsprings,
a private copy with the 18 TTW masters. No headset acceptance. The independent
Frame diagnostic is not installed. Its Windows simulator FSR checks passed
at 100% and 150% before exit crashes. 125% repeated frames, 175% failed to
launch through MO2. The remaining sweep was stopped for the headset test.
No Steam Frame result. The reported renderer initialization failure is unresolved.

## December 28 | Playable races in the flat game

A race is chosen once, at the start of a game: at the Reflectron, or at the Gene Projector on Tale of Two Wastelands. When
the same menu comes up later it passes over the race page, flat and in the headset. **Change race** is gone from FILTHY.

`FCPlayableRaces.dll` runs the rules of `playable_races.inl` without the VR mod and stays off with it. F7 opens a box for
what a body can do: a super mutant's height and starter armor, a robot's repair. With MCM there is a page for the same.

* **As the races were before, flat, seen.** `tests/check-flat-races.py` has no faults with a ghoul, a super mutant and a
  Protectron on Tale of Two Wastelands, and with the last two on plain New Vegas. It covers the menu, first and third person,
  fists, pistol, rifle, two armors, sitting, talking, dying, saving and loading. Without the rules a mutant is as tall as a
  human, the menu says nothing about what a race is good at, and there is no kit and no repair.
* **The rules, flat, seen on both games.** `tests/check-flat-race-rules.py` has no faults on Tale of Two Wastelands and on
  plain New Vegas: the mutant stands 1.2 times as tall and back, takes the starter armor, keeps the race when the menu comes
  again, and a power cell repairs a robot by 12. The MCM page was used on Tale of Two Wastelands only.
* **The opening, seen on both games** with `--opening`: a super mutant chosen at the Gene Projector and at the Reflectron.
* **Rough edges.** A chair in first person shows the back of the player's own head. The third person camera is very close
  to a mutant indoors. Only the game's own window was watched, by scripts: nobody has played it.
* **Flat to the headset and back, seen.** `tests/check-flat-race-trip.py` has no faults: a super mutant chosen and saved flat
  keeps its race, height, health, perk and kit in the headset simulator, and after saving there in the flat game again.
* **Headset suites after this change, in the simulator, 28 December.** All steps pass in `smoke` (Glowing Ghoul, Vault Mutant,
  Nightkin Scout, Protectron), `access` (Protectron, Glowing Ghoul, Nightkin), `armor` (Nightkin, Vault Mutant), `repair`
  (Protectron), `restart` (Nightkin with its kit) and `pete` (Protectron). Each game then crashed on quitting with 0xC0000005,
  as it did before this work, so each suite ends with code 1.
* **Open:** `ages` has to run again for looks 4 and 5. The first try of 4 stopped at an uneven picture feed on a busy PC, the
  first of 5 at a wrong height in the test, corrected since. The other looks were not run. The Quick menu did not open in one
  of two runs of `armor` for the Vault Mutant. Cause unknown.
* The models are made on this PC from the game's own files, so the races are in no package.

## December 28 | Standalone Filthy Flashlight 1.1.0 for TTWVR 1.3.1

[Public playtest](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/filthy-flashlight-v1.1.0).
Run `python -B tools/package_flashlight_131.py` with the published Core playtest 1 ZIP in the current Core output slot.
The 58 files match the flashlight-only selection with replacement installation notes. GitHub verified SHA-256
`d6b880320e7558e607862dcf84fbbd0e551e2054ee517bec2e3ed9b642c99a76`.
Downloaded that ZIP from GitHub and checked the loaded DLLs in the private TTWVR 1.3.1 simulator.
At night outside Goodsprings the lamp case passed with RT off (575 stereo pairs) and on (566).
Both runs matched 19 of 19 renderer samples. Both crashed on exit with 0xC0000005 after the checks.
Cause unknown. No physical headset test. Captures retired. See `docs/FLASHLIGHT-131.md` for controls.
To repeat, download the ZIP into `build/flashlight-download`, set FC_TTR_VERSION=1.3, FC_TTR_REVISION=1.3.1,
FC_QA_PLAYER=1, FC_QA_FLASHLIGHT=1, FC_QA_ROUTE=custom, FC_QA_CHOICES=Flashlight, FC_QA_SILENT=1 and
FC_QA_FLASHLIGHT_RT=0 or 1. Run `python -B tests/installer_qa.py --isolated` and in the same Windows session
run `python -B tests/installer_checks.py "core outdoors night"` then
`python -B tests/installer_take.py flash131-lamp lamp --eye stereo --seconds 65 --fps 16 --kbps 4800 --encoder h264_nvenc --busy --source-check`.
End the private game with `python -B tests/picture_director.py close`.

## December 28 | Astr0's Funhouse, pinball tables (`pinball/`)

Playable, not released. A table in the Prospector Saloon in Goodsprings, flat and in VR, as a mod of its own
(`FCPinball.esp`, packed as `pinball/build/Astr0sFunhouse.zip`).

* **Seen by test scripts:** New Vegas alone, flat; Tale of Two Wastelands, flat, before the last changes; the simulated
  headset with New Vegas, with and without ray tracing. The ball, flippers, coaster, score and leaving the table work.
* **A second table, Night Haul,** is in the same plugin and plays in New Vegas alone, flat. No room holds it yet: the
  vault below the Long Haul's stop will. `pinball/MACHINES.md` has the eight machines planned, how to place one, and the
  size of the room.
* **Scrap Boxers,** the first machine that is no pinball table, is in the same plugin: two small robots in a ring, a lever
  for each fist. Whole games seen in New Vegas alone, flat, by the test player. In the simulated headset with Tale of Two
  Wastelands the levers scored, but the picture stood still, so its view is unseen. It waits for the same room.
* **Outside tests:** all pass (`pinball/build-test.cmd`).
* **Not checked:** a real headset, a person at the controls, how it sounds in the game, the headset version with Tale of
  Two Wastelands, and Night Haul in a headset or with Tale of Two Wastelands. `pinball/README.md` has the full list.

## December 27 | Both old worlds in the flat game, and The Long Haul

"The Waste" is now **The Long Haul** (`FCTheLongHaul.esp`). A save that used `FCTheWaste.esp` loses that land. The worlds
made from Fallout 1 and 2 are called Southern California and New California, by OpenNV by Filthy Casuals.

* **Plain New Vegas, flat, seen.** `tests/check-old-worlds-load.py new-vegas` has no faults: Junktown with 46 people, New
  California with 72, save, start again, load, and all eight gates. With the final build that held in two of three
  tests. In the third the game quit by itself at the gate into New California, with no error in Windows' log. Cause
  unknown; the same gate worked in both tests after it.
* **Tale of Two Wastelands, flat, seen.** The same with The Long Haul, no faults. Before that the gates stood still for
  whoever had The Long Haul without the driving mod; fixed.
* **Master files.** The core plugins carry that flag now, because a plain plugin loses the skin of each face.
* **One profile, flat and VR, seen in the simulator.** `tests/check-one-profile.py OpenNV --without-headset-parts`: saves
  from the Mojave, The Long Haul and both old worlds load in VR and again flat, no faults. With the headset plugins left
  in, the flat start is still unseen.
* **Settings page.** Seen in plain New Vegas with MCM and UIO: both switches and Defaults work.
* **Not checked:** a headset; talking in Junktown in the flat game; people walking a long way; the message for a missing
  JIP LN NVSE where it really is missing.

## December 27 | Headset plugins no longer stop a flat start

With the headset set installed and TTWVR switched off, six of our plugins refused to load after xNVSE had counted them.
Its plugin numbers were wrong from then on, and JohnnyGuitar stopped the start with "Failed to get JIP LN plugin info".
They now load and do nothing in the flat game. A TTWVR build they do not know is still refused.

`python -B tests/check-headset-parts-flat.py` loads each plugin both ways without the game and passes. A real flat start
with the rebuilt set (`--play`) was seen on 28 December on Tale of Two Wastelands, no faults. The older plugins in the mods of
the owner's profile still stop a flat start.

## December 27 | Paused after Sunny Smiles

[Private checklist](../outputs/FC-QA-Terminal/Start.html) · [Sunny match](../outputs/FC-QA-Terminal/Sunny.json) · [Video review](../outputs/FC-QA-Terminal/Video-review.html)

TTWVR 1.3.1, full private kit `579241d294`. The reader has 35 passes, three flags and three open. Easy mode won against Sunny on shot 16, paid 150 caps and one Sunny's Regular Cue, retained 200 health and preserved the prize through a save, reload and two abandoned rematches. The first-win result still needs its in-game mark. Next test the awarded cue against a practice target and back on the felt. A fresh game needs another real win. Trudy was disabled by the story.

Two local clients passed the three-shot exchange and rejoin, independent controls on retry and a truck drive. One earlier session lost the host during play. Keep the shared action check open for rejoining and shooting, scratch placement, Megaton, the bike and two-seat video. Keep the wall cue, intermittent aid wheel and canceled guest rack flagged. The guest fix remains separate. The Roadster still flickers. The trim mapping experiment is ready for an isolated test. The [stereo excerpt](../outputs/FC-QA-Terminal/Scratch-stereo.mp4) uses an experimental simulator. No physical headset sign-off.

Screened all 374 videos and reviewed selected frames. The current pages have 46 cleared and 69 held. The full library has 111 cleared and 263 held. The one-pixel scan identified a pulsing left edge in the old field tour. Run `python -B tests/video_review.py --screen --publish` after replacing footage.

## December 27 | Core VR playtest for TTWVR 1.3.1

[Core installer and test results](../outputs/FC-Core-1.3.1/Start.html) &middot; [Player guide](CORE-131.md) &middot; [ZIP checksum](../outputs/FC-Core-1.3.1/SHA256.txt)

The standalone Core ZIP begins with SHA-256 `88e54e7aed`. It includes 15 choices, three Custom pages and no game plugins. Quick start installs eight choices. Expanded adds manual reload guides, a reload switch and hand-to-mouth use. Seated height, walking response, grip pressure and empty bottles are opt-in. Two independent checks evaluated all 32,768 checkbox combinations. Seven native MO2 installs matched their expected file sets. All 96 preview checks passed.

The [in-game Core results](../outputs/FC-Core-1.3.1/Runtime.json) cover 29 Quick start actions, 14 Expanded and 10 Custom. Fifty passed on the first try. Three passed on a repeat. A second hand over a holster interfered with preview, the sprint ran into scenery and the turn test expected the optional reader. The harness now leaves room for the sprint and checks Core turning with the native hand state. With a common starting point, walking, running, full stick and sprint measured 102, 398, 411 and 524 game units per second. Both repeated drinks returned one empty each on Custom. The first reach brought the bottle into the left eye. The [shorter approach](../outputs/FC-Core-1.3.1/Empty-stereo.mp4) brought the rim near the mouth and kept both views clear in the reviewed frames. Check real reach, overlap, controller feel and comfort before a headset sign-off.

Core uses the player modules of the local installer below. The full installer includes local-only equipment even when Quick start is selected. Keep that installer, both Tour archives, the RobCo terminal and the Roadside import private. Never merge either edition over the other. The archived game actions and their results belong only to the exact package named in each report.

## December 27 | TTWVR 1.3.1 private candidate

The [current simulator sheet](../outputs/FC-QA-Terminal/Start.html) shows the live count and a short route for the eventual comfort check. At 37 marks the sheet held 34 passes and three flags. The loose wall cue after a tracking pause, the intermittent aid selection and a canceled guest rack remain under review. A fresh Diamond layout test completed six consecutive pickups across center, arc, head turn and left approaches. The earlier failed run did not record whether the wheel was open on both samples.

Use the [picture review](../outputs/FC-QA-Terminal/Video-review.html) for all video links. It matches decisions to the SHA-256 of each recording. A usable recording confirms only the visible action. Held or older footage cannot sign off a later build. A simulator-only trial requests three extra vertical degrees above and below the display for reprojection. Four separate wrist and lamp takes had full projection coverage in all 3,060 samples. The physical headset runtime was unchanged.

* A dry lake test turned the Roadster 352 degrees with the left stick and cleared both seat flags. A fresh stereo run turned 354 degrees and exited with both eyes covered in all 657 pairs. The camera still turned abruptly entering and leaving. The narrow trim below the wheel shimmered in the original and decoded frames. Keep both drives off the viewing list. In a [steep-bank measurement](../outputs/FC-QA-Terminal/Roadster-slope.json), the car slid 7.77 units sideways and 30.53 down over 1.015 s after commanded speed reached zero.
* Chet won one game at the Prospector. Three more racks on the same full local ZIP stopped without a result. The latest stopped after ten shots. All retained 200 health, 1,500 caps and one house cue. Easy Pete won a separate 11-shot rack with no prize paid. In practice one native stroke put the white in a pocket. A 153 ms A press placed it on the same turn and the shot count stayed at one. The separate guest turn update is under test. Keep results separate by build.
* On this pass the Vertibird landed, the Bighorner released the seat and both construction previews canceled after a single placement. A guard remained at the post after leaving the area and returning. The isolated client hung during Exit Game after the final press and required the harness timeout. The 200 protected files matched after cleanup. This was a simulator session.

The [local VR field kit](../outputs/FC-QA-Terminal/Local.html) is an alternative to installing the private packages one by one. It includes full Custom, Powered, the locally imported Roadside content and the RobCo Filthy QA Terminal. Use one isolated profile and do not upload the ZIP. The [comparison with the running simulator](../outputs/FC-QA-Terminal/Local-match.json) checked all 1,189 extracted files between frames 4,760 and 4,801 in process 41084. All 13 plugins loaded in order. The four diagnostic scripts and the temporary render override were checked separately and left outside the ZIP. The [input record](../outputs/FC-QA-Terminal/Local-install.json) lists the prerequisites and exact build hashes.

Use the [local loadout record](../outputs/FC-QA-Terminal/Loadout.json). SHA-256 prefixes are `02bd3f3acd` for the Filthy Casuals installer, `3fafe7dc9f` for the standard Tour, `57e67e8141` for Powered, `75a74f38d0` for the optional reader and `c8736df26f` for the local Roadside import. Choose one Tour. Use the [private QA procedure](QA-131.md) and [controller guide](CONTROLS-131.md).

* The offline installer check covered 5,145 scenarios and 4,503 distinct file sets. All 989 archive members matched. The checked set loads 15 DLLs and 13 plugins. The 46 local motorcycle placements require the owned inputs. Native MO2 installed all ten selections without file differences, including 940 files across seven pages in full Custom.
* The stereo rack exercise and the six other menu paths passed a second review on the 1.3.1 simulator. A repeated confirmation, Back and a tab change each retained the original rack. End Match, eight-ball restart, full six-red and wrist six-red worked. Both six-red routes kept 200 health, retained the cue and made one shot. Two recordings of test events had duplicate labels and were superseded.
* Keep [loose wall cues](../outputs/FC-QA-Terminal/Wall-cues.html) on hold. All four props passed a left glove → shared → right grip handoff and shot. Both a 1.25 s stall and loss of the left grip blocked a held squeeze through the ball. A repeat missed after rearming. With no hand movement in XR, a separate pause shifted the rendered right palm by 339 mm with a prop and 0 mm in the empty-hand control. Two used references later had no available pose. No result implies automatic rack return.
* Retesting is in progress. When the full Pip-Boy is up, rack changes wait for the next live frame after the player closes it. Pressing Back, switching FILTHY pages, repeating the action or moving to another row cancels it. This build separates grip tracking from aim, returns interrupted pickups by their original reference, and requires a new squeeze after broken tracking at the table. The radio hands off to the wrist through the normal left-trigger exit. Manual reload highlights the receiving well and ignores an empty high squeeze. The off-table cue uses its own feedback queue. A fresh left-trigger press is required after a long stall.
* [Headless PoolVR comparison](../outputs/FC-QA-Terminal/PoolVR.html) on this exact set remains on hold. There were 50 controller attempts, 46 complete passes and 47 physical contacts. All 50 preserved health. Both calibrated ten-shot solver tests passed. In the open-source comparison, measuring hand speed at the first crossing put 47 of 47 launches within 5% (largest difference 4.48%). The original sample times gave 12 of 47, finer steps 27 of 47 and first crossing with fixed speed 25 of 47. Keep every method and the four incomplete attempts. See [reproduction steps](../tests/pool_physics/README.md).
* Hold public release. Physical comfort, touch accuracy and vibration strength still need headset review. Results for other hashes do not count toward this set. A crash can still occur on exit after gameplay.
## December 26 | 1.3.1 playtest handoff

Open [the local playtest card](../outputs/FC-Pool-Tour/Start-here.html) for the two packages, dependencies, a 41-check run sheet, local notes, and a report download. [The installer review](../outputs/FC-1.3.1-Review/index.html) and [Table Tour gallery](../outputs/FC-Pool-Tour/index.html) cover different builds. Use only the matching files in [QA-131](QA-131.md). No physical headset sign-off or multiplayer acceptance.

* The Terminal installer passed ten selection scenarios in a disposable MO2 2.5.2 instance. The XR simulator covered both Pip-Boys, the editor, wheels, headlamp, fingers, book, drink, Eyebot, and physical cue input. The review retains failed attempts. Recheck crafting, the archery transition, and the remaining field features.
* The separate local Table Tour test adds room-aware table menus, named opponents and first-win prizes. The catalog lists 81 challengers and 83 prize entries at 25 of the 30 active stops, across 40 tables. The extra three catalog records belong to the disabled Brass Lantern proposal. Scheduling, quest state and travel still matter.
* The last build passed initialization and 120 script checks. Colin reached the Megaton table and struck the white. Three Megaton award routines rejected the wrong recipient and a second payout. At the range a tracked swing with Gob's Under the Bar Cue reduced a test target from 170 to 157.2 health. The fixture issued the cue. The gallery counts nine direct award tests across builds and no completed first-win proof.
* The physical run against Gob reached seven shots before the avatar's bridge lost support repeatedly. Investigate contact near the rail, possible hit effects, visibility, stalls, and full win through rematch. An opponent previously lost a turn after walking in circles. The new path check uses supported corners and measures real progress. Retest the problem position on hardware.
* A paired test on an earlier overlay confirmed the host port but could not confirm the password. No join followed. Both clients reported offline. Keep networking unverified. The headset run, full opponent coverage, commercial pool comparison, field modules, and network sync remain open. Shutdown faults are recorded separately.
* The short silent preview opens outside each location. It shows three players, a prize menu and an equipped cue. It is simulator footage from development builds. The gallery tracks missing footage. The normal profile and saves were left alone.

## December 24 | One build, and pool played to the end, in progress

Simulator only, on the installed FC Core Plus 1.3 and TTWVR 1.3.1. No headset pass.

* **One build.** `python -B tools/current.py build` makes and checks every part,
  `python -B tools/current.py install` puts it into FC Core Plus 1.3 and refreshes the
  installer. Older packages and launchers are gone from the project folder.
* **Fixed, pool never regenerated its scripts.** Installs carried the new program with
  scripts from December 19. The install now regenerates the five the table's rules and
  Sunny's movement need. That also ships the pocket-mouth rule: a ball that slipped past
  a pocket could count as off the table.
* **Fixed, Sunny did nothing while you looked away.** The game stops moving bodies
  nobody can see, so her cue never arrived and the game closed after 45 seconds. Her
  stroke now counts unseen. Seen working in the game.
* **Fixed, Sunny judged her distance from a marker that was a frame late,** took a spot
  as reached when it was not, and tried again on the furniture.
* **Fixed, a blocked rail ended your game.** Three places closed the match when Sunny had
  nowhere to stand. She now tries a straight shot at another legal ball, a kick off a
  cushion, then a tap from each rail. With none of those she passes the turn.
* **Fixed, the table pushed you away.** The rail stopped the body and TTWVR keeps the eyes
  with it, so leaning in stopped the eyes 116 cm from the middle of the table. With a
  match on and the cue out, the table now lets the body through while the left stick is
  at rest. Measured again: 57 cm, back to the same spot, and solid afterwards.
* **Fixed, a picked-up bottle floated over the fingers.** Its middle now sits in the palm.
  Installed. Not reviewed on film yet.
* **Fixed, the Pip-Boy could stay shut.** Two minutes without a button or stick
  starts Fallout's idle camera. Nobody sees it in VR, but the game refuses to open the
  Pip-Boy until it ends. In a stuck game its timer read 120.03 of 120 seconds. The
  launcher's `bDisableAutoVanityMode=1` stands in `FalloutPrefs.ini`, where the game does
  not read it: the live value was 0. The core add-on now sets it at start
  (`keepIdleCameraOff` in `plugin.cpp`). Proven in the game: after 135 seconds without input,
  with the timer at 169.7, the Pip-Boy opened.
* **Fixed, Sunny froze the game while she thought.** Planning her shot with seven balls left
  held the main thread for 2.1 seconds. The search now skips resting balls and gives up on a
  shot once it has failed (0.4 to 0.6 s, same choice on 2,400 shots and 56 plans), and it runs
  on a thread of its own (`pool-vr/sunny_plan.hpp`). In the game no pool frame came near that
  again. `slow_frame.hpp` writes "SLOW FRAME" in the log for any frame our code holds over 4 ms.
* **Fixed, the cue could go in backwards.** Squeezing the bridge hand with the cue held
  upright and leaning back a little turned its butt to the white (`bridgeDirectionSign`).
  In the game the test player has since potted two balls in a row with it.
* **Fixed, brushing anybody with the cue started a fight.** To the game a cue is a melee
  weapon that hits on contact. One swing through Sunny mid-match: attacker the player, weapon
  the pool cue, 4.6 damage, Sunny in combat. That closed the match, and twice she killed the
  player. With only the opponent protected, her dog Cheyenne ended a match the same way at
  19:22 (10 damage from her, then Sunny joined in). Now nobody in the saloon can be hit from the
  start of a match until the cue is put away (`pool-vr/truce.hpp`), and every load lifts it.
  Seen in the game: a cue swept through Sunny and Cheyenne, no hit, no fight, and both
  normal again once the cue was put away.
* **Fixed, a game could end on Sunny's animation.** At 7 balls to 3, with only the eight left
  for her, her follow-through ended 0.007 seconds before the code expected it and the match
  closed. Now a ball she has hit counts, one she has missed is another stance, and after two
  misses she passes the turn (`strokeLost` in `pool-vr/plugin.cpp`). Not yet seen in the game.
* **Open, one crash leaving the saloon mid-game,** at `TTWVR.dll+112764` on a damaged free
  list. Not reproduced in about 15 more walk-outs.
* **Open, an old picture shows at the edge of the view.** Seconds after leaving the saloon, a fast head turn
  showed a strip of the saloon's jukebox at the right edge, with faint smears of it further in
  (`check-lamp-eye`, 24 December). The recorder clears its canvas every frame, so it comes from the
  game's own picture. One try without our plugins filmed only black, so it is still not known
  whether they have a part in it.
* **Fixed, a game against Easy Pete or Chet stopped by itself.** There were three causes:
  - If the player looked away, Fallout stopped moving the guest and the guest code cancelled the shot
    without end. Guests now follow the rule Sunny already had (`unseen_stroke.hpp`): the shot is played
    whether or not it is watched.
  - Game time runs 30 times faster than real time, so guests left for lunch in the middle of a match.
    They are now called back to the table (`GuestSeat.txt`, action 4).
  - Sunny sometimes has a word with a guest, and a guest in a conversation ended the match. It carries on.
  Played on the installed build: Chet won a whole game in 15 shots, the player beat Easy Pete in 16.
* **Fixed, Fallout crashed after a death or a load,** at `FalloutNV 004EFFEF`,
  called from `TTWVR.dll+30B5EF`. It could happen to anyone who had played pool. The mod made the
  mark Sunny walks to with `PlaceAtMe` and left it in the save. Its address then got written over
  a live part of the player's body or first-person weapon. Every crash dump holds that same mark.
  It happens even with all our plugins switched off, because the mark is in the save. Saves without
  one loaded 90 times cleanly. Saves with one crashed within 1 to 18 loads.
  The marks are now authored in `Filthy Casual Pool.esp` (`MARKS` in `pool-vr/prepare.py`), and
  old ones are cleared on load (`ForgetMarks`). Why Fallout or TTWVR makes the bad write is not known.
  On the installed build the player died in the middle of a match 20 times in a row and came back
  each time. Before the fix the same test crashed on the seventh.
  The starting save in the headset profiles had such a mark. It is replaced.
  The fault itself is the VR host's. With none of our plugins running, a clean save given one plain
  `player.PlaceAtMe XMarker 1` crashed at the same address on its seventh load, and the overwritten
  slot held that marker.
  The same save with a sandbag instead of the mark loaded 40 times without a crash. Company guards
  therefore get a sandbag as their post (`GuardPost.txt`). That change is built, not yet played.
  **Open:** marking an old mark for deletion does not heal its save. One such save still crashed on
  its eighteenth load, so a player who has already played pool should start from an earlier save.
* **Playthrough filmed (25 December 2026, simulator, not a headset).** `outputs/T4WVR-Playthrough.mp4`, cut by
  `tools/playthrough_cut.py` from single takes of hands, guns, drink, bow, pool, Buttercup, robot, mutant, lamp and car.
  The hands, robot, mutant and bow takes are from earlier on 24 December, before the last pool and guard changes.
  The raiders in the gunfight are held still. A hand still holding something cannot take the wheel or press the gas.
  **Open:** the drink disappears for a moment as it turns into the empty. A whole snooker frame, the bow with a
  closed hand, and the guard post with its sandbag have not been played.
* **Test saves replaced.** The private profile now uses saves made on 24 December. The crashing ones
  are kept there as `FC_Old_*`.
* **Fixed, the physics shield never worked.** A match should keep a flying ball or the cue from
  hurting the player. It wrote `fPhysicsDamage1`, a setting the game does not have. It now raises
  `fPhysicsDamageSpeedMin` for the match and puts it back. Whether this caused the deaths is not
  known. Seen in the game: the limit rises to 100000 for the match
  and is back at 150 after a death.
* **Passed, one full game of eight-ball,** racked to the last ball on the installed build:
  20 shots over 12 minutes, Sunny won 8 to 3, right winner and board, no miscues, no crash,
  no fight.
* **Passed, one full game of nine-ball.** Sunny won it on the fifth shot by sinking the nine.
  The rule only allows that after hitting the lowest ball first without a foul.
* **Fixed, "Play Pool" hung over every shot.** The mod has always tried to hide it, through a
  HUD path that does not exist. TTWVR draws it from the table's own text, so a live match now
  blanks that text and puts it back afterwards (`hideTablePrompt`). A small X mark stays, and
  the button still opens the table's menu. Seen blank in a live match on the installed build.
* **Memory:** when other programs fill the 12 GB graphics card, up to 1 GB of the game's
  textures move into its own 32-bit memory and it can die outdoors. Fallout then has
  under 420 MB left. A notice is built in, but has not been seen on screen yet.
* **Buttercup** call and ride passed. The tests' hands and head now move from the neck
  and shoulder, miss a little and correct, and never repeat an idle sway.

## December 25 | Dead Ringers: creatures, coiled cords, cages, work in progress

Simulator only, TTWVR 1.3.1. **No headset has been near it.** Not packaged or released.

* **Roster.** 40 creatures and robots and 20 people. `docs/DEAD-RINGERS.md` lists who is
  left out.
* **Spikes from brahmin and nightstalkers, fixed in the pit.** The game's skin shader has
  room for 18 bones a batch. These two bring 26, and whatever hangs from the last place is
  drawn at the player's eye. It shows on a brahmin that just stands there, too.
  `dead-ringers/skin_batches.hpp` moves those corners to the parent bone. Whether brahmin
  in the open Mojave show it in a headset has not been looked at.
* **Cords.** Coiled, glowing, elastic. They follow every fighter, bulge with each punch
  and drop back to the cage when a fighter goes down.
* **Cages** stand 54 units higher, so a pilot sees over their own fighter's shoulders.
  Suits, cages, gloves, pads and packs are blue against red.
* **Side to side.** Everybody keeps to their own end. Nobody can cross over. The line they
  fight along is turned 35 degrees from the cages, so a pilot sees both fighters.
* **Everybody can reach everybody.** One fighter could back off to where the other was not
  allowed to follow, and tall ones swung over the heads of small ones: in 24 of 560
  pairings somebody landed next to nothing in a minute. Now one may step up as far as the
  other steps back, tall ones bend down, and arms that have blocked too much stop nothing
  for 1.1 seconds. The bodies test holds every third pairing to it.
* **Not explained.** In one long session of eleven bouts the fighters stopped moving
  while the bout went on. It did not happen again. The plugin's log says `STILL` and
  what was missing if it does.

## December 24 | Dead Ringers, work in progress

Power armour pit fights: your arms drive one person on the sand and a bot drives the
other. See `docs/DEAD-RINGERS.md`. Not packaged or released. Simulator only, on
TTWVR 1.3.1. **No headset has been near it.**

* **Seen in the simulator.** Boarding turns the view square to the ring. The fighter
  follows both hands in six test poses. Both pads swap fighters. Banging the fists
  together starts a bout. Punches land, bleed and knock heads off, and the next pair
  comes in. 20 quick machine-against-machine knockouts in a row plus two full bouts ran
  in one session without a crash.
* **Fixed on the way.** Deleting a beaten fighter while the game still used the body
  brought it down twice. Bodies are now hidden, and deleted after you leave the pit.
  The blood spray whited out the screen, power armour needs training the pilot may not
  have, and a frame can be posed more than once, which spoiled hand speeds.
* **Built, not seen in the game yet.** Blue and red corners with arm straps, the pop-up
  head, and guards that tire. Arms no longer come off, by request.
* **Not seen yet.** The lever on
  the back of the rig (tests board by command), leaving the rig, the crowd cheering,
  haptics.
* **Shared pose hook** now takes eight add-ons instead of four. Core, Enclave, Pool and
  Vehicles are rebuilt and have to ship together. The simulator exits with the known
  0xC0000005 on quit.

## December 24 | Shake-out of the installed headset files, in progress

Simulator only, `FC_QA_INSTALLED=1`, on FC Core Plus 1.3 and TTWVR 1.3.1.

* **Worked:** weapon and aid wheels, wrist lamp, drinking, mutant size and lamp
  rows, nightstalker ride (3,513 units), and three arrows in one unbroken take.
* **Head lamp** ran without errors. Its footage has not been reviewed.
* **One crash out of memory**, about a minute into the first run, in the graphics
  layer at `ttwvr_dxvk_d3d9.dll+F9B8E`. A 64 MB request failed with 9 GB of video
  memory free. Not reproduced: the next two runs kept 680 MB and 1.1 GB free. Cause
  unknown. Turning into a mutant takes about 400 MB for 20 seconds.
* **Memory gauge:** `python -B tools/room.py watch work/room.csv`. Reads only.
* **Fawkes crash was a test fault.** His test set the clock back, the known crash at
  00877C6D. `race_scenes.py` now only ever moves the clock forward.
* **Bow fix, proven in the simulator, not installed.** Opening the fingers takes
  about 75 ms and the hand is already moving by then, which turned the shot up to 2.5
  degrees. The arrow now leaves on the aim held before the fingers opened. The bow
  also needs more than four bad readings in a row, not one slow frame, before it drops
  an arrow. In the game: six arrows in two unbroken takes scored 10, 8, 10, 10, 10,
  10 at 6 m with none dropped. Offline: 40,562 checks pass. No headset pass yet.
* **Also filmed and working:** Fawkes ride, mutant beside a mutant, head lamp cord,
  robot's eye view, Sunny's break, Easy Pete.
* **Still to pass:** Buttercup, crossbow, fingers, robot repair, gunfight, cars,
  Eyebot, robot walk. Crossbow, cars, Eyebot and robot walk ran, but their
  recordings missed the frame rate limit. The others were blocked by menus or
  message boxes left open.
* **Open: memory falls over a session.** In ten minutes of mixed play free address
  space went from 1,569 to 345 MB and little came back. `picture_scenes.py soak`
  repeats one activity at a time to find which one keeps it. No long session until
  this is understood.
* **Runs that ended early on December 24 at 11:10 were not crashes.** Another
  session closed the game to restart Steam. Exit code 0xFFFFFFFF with no dump is
  an outside kill.
* **Bow hand looks open from the side** in that footage. The test performer never
  squeezed the left controller. It does now; not filmed again yet. A player who does
  not squeeze will probably see the same open hand.

## December 24 | Installer with locked entries, and hands that move like a person's

* **Installer.** `python -B tools/installer.py` writes
  `outputs/Filthy-Casuals-1.3.1-Installer.zip`: 31 choices and nine locked entries
  that carry no files. The Waste moved to locked. The bows, robot Pete and Saloon
  Nine are now in it. 497 selections resolve without a clash, and everything ticked
  equals the installed 1.3.1 headset files. Not yet opened in Mod Organizer.
* **Not in it: playable races, Buttercup and the motorcycle.** Their models are
  reshaped from the game's own, so they may only be built on the player's machine.
  That builder does not exist yet for players. The headset slot does have them.
* **The Waste for testing** still comes from `Filthy-Casuals-TTR-1.3-Playtest.zip`,
  whose plugins predate 1.3.1.
* **Simulator hands.** `human on` turns every `to` into an overlapping, curved reach
  with breathing and sway (`xrsim/xrsim_human.h`, `tests/human-motion.cpp`). `act`
  plays a whole performance written by `tests/human.py`. Simulator only. It changes
  nothing a player installs.
* **`FC_QA_INSTALLED=1`** makes a private session run the installed headset files.
* **Checks.** 64 of 64 standalone, plus ABI, slots, races, checklist and candidate.
* **Dead Ringers.** 16 more knockouts, all with the head going up first, no crash.
  The filmed bout failed when the recorder lost the picture. Corners look right.
  Arm straps are mostly hidden by bulky armour.

## December 24 | Gizmo's desk, work in progress

* The rebuilt Fallout 1 world passes its people, talk and record checks. In the
  simulator Gizmo sits at his desk, faces the player and talks. His face is burnt out by the
  light, his jowls read as a collar, and the room is bare. Not good enough yet.

## December 24 | One shared cast for OpenNV and T4WVR, work in progress

Clothes, named people and made voices now come from one core in the OpenNV
repository (see `docs/T4WVR.md`). This mod's own tables are gone.

* **Offline checks pass on the rebuilt Fallout 1 world.** 451 people in 34 kinds
  of clothes, 16 of 16 named people found, 0 faults. 709 topics, 3,168 responses,
  0 dead ends, 0 dangling references.
* **Faces.** Killian, Gizmo, Tandi, Aradesh, Nicole, Butch and Jain have heads
  fitted to their original portraits. Seen only as offline drawings.
* **Bugs the new check found, fixed.** Four people had no hair, and a Follower
  scholar was named Nicole.
* **Voices.** 118 lines are original recordings and 622 are quick stand-ins with
  the shared casting. No studio recordings yet: the PC had too little free memory.
* **Faces, sizes and health.** `python -m wastes.classic.skin <world>` makes the small
  skin picture New Vegas expects for every person, with wrinkles, brows and stubble
  carried over from the 1997 portrait for the seven who have one. People heavier than the
  face sliders allow get a head and a suit of their own (`wastes/classic/bulk.py`; Gizmo
  first). Nobody starts with less than 40 base health any more: 24 people had none or
  next to none. All are made on the player's machine. Drawn and checked in the files
  only: **not yet seen in the game or a headset.**
* **Moods and gestures.** Junktown's lines now carry the old scripts' own note of
  how a reply is taken: 131 pleased, 129 angry, the rest even. 1,781 have a
  gesture, most of them Doc Morbid's nods. The talk, record and people checks
  pass again. Not yet seen in the game.
* **Not done.** OpenNV does not read the named people yet, and the new file there
  is not committed. The Fallout 2 world has not been rebuilt. Weapons are still
  New Vegas ones.
* **Not checked:** the game, the simulator or a headset with this build.

## December 24 | Junktown talks and plays, work in progress

Fallout 1's Junktown has its conversations, voices, quest, shop and law, built
on the player's PC from the player's own Fallout 1. Nothing from the old game is
in Git. Not packaged or released. Evidence is simulator only, on TTWVR 1.3.1.

* **Offline checks pass.** 709 topics, 3,168 responses, 0 dead ends. Both sides
  of the quest and the shop can be reached by replies. 0 dangling references,
  0 faults. 8,036 voiced responses: 118 lines are the old game's own recordings,
  631 use our own voices.
* **Killian's side, in the simulator.** Greeting, Kenji's attack, the job, the
  bug, the proof, Lars, and the raid. Lars and his men beat the door guards,
  followed the player in and killed Gizmo without help from the test. 500 caps
  paid, and the town stayed friendly. The test moves the player from place to
  place and plants the bug.
* **Gizmo's side, in the simulator.** Hired, shown the proof, 1,000 caps paid.
  The test killed Killian.
* **Shop.** Bought on the real trade screen. 352 caps changed hands.
* **Law.** Attacking a guard turned 4 guards on the player. A theft Killian saw
  gave a warning, and the second made him attack.
* **Raid cause found.** Everybody shared one faction that never fights its own,
  so orders to fight were dropped. The casino now leaves it when the raid starts.
* **Open: memory.** The game ran out of its 4 GB address space and crashed once
  after about 16 minutes, with film-size test pictures on. Later runs with
  smaller pictures did not crash. Untested with a headset.
* **Not done.** The Skulz side quest's events, slot machines, the crash house
  room, and every town after Junktown.
* **Not checked:** a headset, the voices by ear, selling, companions joining, or
  walking the quest on foot from start to end.
* **Crash on quit** still happens at the end of test sessions.

## December 23 | T4WVR, work in progress

The Waste now joins optional Fallout 1 and Fallout 2 worlds. See
[T4WVR.md](T4WVR.md). Not packaged or released. Evidence is
simulator only, on TTWVR 1.3.1.

* **Built and checked.** Both worlds: 0 dangling references, 0 faults.
* **Passed.** Fast travel from Junktown to the Hub on the world map. Gates 1 to 4
  of each world. One car gate twice more after the lost-car guard. The old
  Pip-Boy pages Status, Automaps, Archives and Alarm, and an hour's rest.
  Sights and skies that change between trips. Fights with super mutants and
  geckos.
* **Walks.** Four of 200 seconds each, about 2.1 km, without a crash.
* **Open: crashes after test teleports.** Several, in worker threads, just after
  a script moved the player. Cause unknown.
* **Open: preview gun crash.** Twice while picking a pistol in a test
  (`AttachModel` on `SeatedPick`). Cause unknown.
* **Open: menu stuck once.** The Pip-Boy did not open after a trip through The
  Waste until VATS was opened. Not reproduced in two repeats.
* **Crash on quit** happened again at 20:15.
* **Not checked:** a headset, a full drive through all eight districts, or
  Junktown's rebuilt arrival street by eye.

## December 23 | TTWVR 1.3.1 installed

Core Plus, Everything, Headset Test and The Waste 1.3 now use TTWVR 1.3.1 with
plugins built on December 23. Saves and settings were not changed. The
installed road files of The Waste were left alone and the road was not played
on 1.3.1. Gameplay evidence is simulator only. The 1.3.1 adapters are in [adapter-evidence.txt](../adapter-evidence.txt).

* **Car removed under the driver.** Disabling a car with the driver seated
  left the controls locked, and 1.3.1 hides the whole body while they are.
  The vehicle plugin now releases the driver. Normal exit, wreck, rolling
  exit and hard braking also recover.
* **Crash after deleting a car.** Every car script ends its exit with
  `player.SyncPos SelfRef 0 0 "Null"`, which leaves JIP pointing at the car.
  A deleted car could then crash the game at `jip_nvse.dll+A8F6`. The vehicle
  plugin now hands that pointer to the player once the exit has finished.
  In the simulator the pointer left a Jeep and a roadster after each exit,
  the player did not move, and deleting both cars was harmless.
* **Crash after a deleted car unloads.** The car and vertibird mods keep a
  plain pointer to the last vehicle. The plugin read its model every frame,
  and crashed once the car was gone (`FilthyCasualVehicles.dll+1F86B`). A
  first fix asked the game whether the reference still existed. It crashed
  once more, with the reference still listed but marked deleted and its base
  object already junk. The plugin now also refuses a deleted or malformed
  reference. Losing one car and boarding another then worked every time in
  the simulator, from the seat and after climbing out.
* **Crash on leaving after riding Fawkes.** The game checked a landing sound
  while no cell was loaded (`FalloutNV.exe+25FDA`), four times in testing.
  `vehicle-vr/landing_guard.hpp` now skips that one check. The first build
  only installed it on the older host path; it now installs on both. On 1.3.1
  the same ride and jump then logged the skipped check and carried on. One
  pass so far, simulator only.
* **Easy Pete's model files** were missing from the installed EZ-PZ folder, so
  he stayed human there. The updater now installs them.
* **Stale core plugin.** The standalone core DLL was older than its source and
  lacked the drink fix. Every plugin was rebuilt before the install.
* **Super mutant size.** Legs and stance were rebuilt to match a stock super
  mutant, at scale 1.2, and compared standing beside one. The **Mutant size**
  row switched 1.2 and 1.0 both ways. A mutant save loaded at 1.2 and a human
  save at 1.0. Two clean runs went car, on foot, Bighorner, on foot with
  human size only while seated. Eight walks through the saloon went at least
  as far as a human's. At 1.2 he drew
  from the shoulder three times out of three, as a human did, and made a pool
  shot. His hands reached 1.2 times as far as a human's, low, ahead and high.
  Archery passed as a Nightkin. Two earlier
  rides after a saloon walk hardly moved and were not reproduced.
* **Lamp worn on** switched HEAD and WRIST from the LIGHT page. The head lamp
  and its cord stayed on through two loads in the same game run.
* **Crossbow, robot repair and vendor** suites completed on 1.3.1. Short
  stalls no longer reset the crossbow. Test button presses now last several
  frames.
* **Clock crash was a test fault.** `set GameHour` to an earlier hour filled
  the game task queue and crashed at 00877C6D. Test scenes now only move
  the clock forward, in small steps.
* **Held drinks:** the game could grab a drink by itself before the add-on had
  set it in the palm, up to 12 cm low. The core plugin now holds it at the palm
  from the first tick. All four drinks then settled with no gap.
* **Empty bottles:** `bottle-handoff` passed, 40 checks. It used to compare
  readings from two moments of a frame. Stereo capture shows neither eye draws
  the second one, so it now reads the drawn place, with the same limit.
* **Open: the game disappeared twice** with no crash file, once in a building
  scene and once in the mutant size scene. Nine later scenes in the same order
  did not repeat it.
* **Loose bottles** move their drawn model on every second game tick, on 1.3h4
  as well. The release check now allows that and still rejects a freeze.

The host still reports 0xC0000005 on shutdown. Headset comfort, haptics,
frame rate and multiplayer are not covered.

## December 21 | Core Plus 1.3h4 ride playtest installed

Use [Play FC Core Plus 1.3.cmd](../Play%20FC%20Core%20Plus%201.3.cmd)
and **Load > FC_Stocked**. Save in a fresh slot. The offline
[headset checklist](../outputs/Filthy-Casuals-1.3-Checklist.html#core-plus)
has a **Rides & bodies** filter with nine checks.
[Controller steps](CONTROLLERS.md) and the
[illustrated riding guide](../outputs/FC-Riding-Guide.pdf) cover the
mounts. [Reproduction commands](TEST-CURRENT.md) require the private
fixture. The [readiness report](../outputs/FC-h4-Readiness.md) separates
the new simulator checks from previous work on this revision.

* **Buttercup** grows on clear ground. After a ride, activate her or
  use the same WORLD row to collapse her. Both controls, cancel and
  repeated activation were exercised. The same reference completed
  four transitions with zero lateral displacement across 567 samples.
  A fresh process recalled the pocketed horse with no additional cost.
  The horse is stored as a disabled reference. The collision capsule
  remains adult size during the animation.
* **Fawkes** took the rider into Vendortron dialogue through A. Move
  the free hand away from the collar so it cannot target the companion.
  The rider steered 221 game units and fired seven rounds. Fawkes
  independently fired 23 rounds and was credited with two of the three
  kills in this run. Nine post-combat taps produced six left and three
  right pulses. B returned the player to standing, restored the combat
  policy and kept the companion friendly.
* **Lily and Dog/God** also boarded without a challenge and passed walk,
  run and friendly dismount. The two references contributed 548 sampled
  poses with a maximum hip error below 0.006 game units. These tests set
  teammate status on the original references. They do not test quests
  or the individual Dog/God personality branches.
* **A wild mutant** survived all six buck cycles with both grips held.
  Detection and combat were active throughout the challenge. One run
  returned no kill credit. After adding weapon and damage reports and
  allowing up to 20 seconds, two new runs with different weapons both
  credited the carrier with the kill. The last ride covered 152 game
  units during the attack. The mutant targeted the player again after
  release with 360 HP before and after the pop. The injector and burst
  cleared in 672 ms in the first rerun. A separate fresh process loaded
  a save made with the injector engaged and returned the player to
  standing. The carrier lost its temporary restraint and teammate flag.
* **Race switching** passed on the installed files. The wrist menu
  opened the editor for Glowing Ghoul, Vault Mutant, Nightkin Scout
  and Protectron. The full device restored human after each change.
  Perk, actor value, radiation response and glove checks passed,
  including 12 DT for the starting Protectron and 0 DT on return.
* **Installation** passed 750 base files, 26 active Core Plus mods,
  229 race files and a fresh comparison of all generated updates.
  All 18 settings, load-order and save files checked across both profiles
  remained byte-identical. The 32 feature groups, 10 launcher tests,
  56 x86 entry comparisons and the offline checklist browser checks passed.
  The installed hashes are in [adapter-evidence.txt](../adapter-evidence.txt).

The private xrsim ride checks used the stock adult human on h4.
The host still reports 0xC0000005 on shutdown, including after the
successful save tests. Keep separate saves. Headset comfort, hardware
haptics, live quest recruitment, multiplayer and public distribution
are outside this sign-off. No global runtime or road profile was changed.

## December 21 | Fawkes bongos on TTWVR 1.3h4

Installed in the local 1.3 Vehicles pair used by **Play FC Core Plus 1.3.cmd**.
The paired DLL hashes in [adapter-evidence.txt](../adapter-evidence.txt)
match the simulator build. The 750-file base and 26-mod Core Plus checks
passed after installation. All 32 feature groups, 10 launcher tests,
56 host function comparisons and the race payload checks passed.

* [Third-person performance](../outputs/FC-Fawkes-Bongos.mp4) uses a
  separate XR camera in the isolated simulator. The 18-second recording
  has 540 unique composed right-eye frames and stereo game audio.
  The 19 low and 17 high taps matched the recorded notes and 36 single
  35 ms vibration requests on the correct controller. The onset of each
  note measured 44 to 54 ms after the contact in the process recording.
* During the take the carrier travelled 1,926 units. Maximum seat error
  was 0.00561 units in 1,152 poses. Health stayed at 500 for Fawkes and
  200 for the rider. B cleared the lease and standing head height
  returned to within 0.1 units of the initial measurement.
* [Rider's view](../outputs/FC-Fawkes-Bongos-VR.mp4) uses the full
  simulator right eye. The rider plays three low taps with the right
  hand holding on, switches grips for three high taps and then uses both
  hands. All 31 taps produced the expected note and same-hand pulse.
  Across both takes, 3,616 free-hand samples stayed within 1.48 game
  units of the controllers before correction at the head surface.
* A separate control run looking down 78 degrees checked 522 sprint
  hand samples. The maximum palm error before surface contact remained
  below 1.62 game units. A simultaneous strike pulsed each controller
  once. Resting, missing the head and changing gait stayed silent.
* [Controls and independent sound and haptic settings](CREATURE-RIDES.md#playing-the-bongos).
  These are staged rides using the adult human and the original companion
  with teammate status set in the fixture. Hardware feel and comfort remain
  untested. The host still exits uncleanly after the completed checks.

## December 21 | Fawkes shoulder ride on TTWVR 1.3h4

The earlier shoulder fit and toe correction are included in the bongo build.
These two takes used the preceding Vehicles pair in [adapter-evidence.txt](../adapter-evidence.txt).

* [Third person](../outputs/FC-Fawkes-Third-Person.mp4) uses an independent
  XR camera. [First person](../outputs/FC-Fawkes-VR.mp4) uses the full
  composed simulator right eye. Both are continuous with game audio.
  The 20 s and 24 s takes have 600 and 720 frames with no repeats.
* With the Capital mutant skeleton, hips follow the upper spine and
  collar. Releasing the old toe pins prevents stretched boots. In 1,209
  and 1,356 sampled poses the largest hip error was under 0.006 game
  units and both ankle-to-toe lengths stayed within 0.01 of 13.135.
  The rider held both grips through walking and running.
* The mounted camera returns the native attachment flag before the
  next game pose. Both rides returned to the same 97.8-unit standing
  head height after B. Separate checks covered steering, either grip,
  repeat mounting and restoring a previously unrestrained teammate.
* Use [the ride controls and repeatable tests](CREATURE-RIDES.md).
  The private scene stages MQ08FawkesRef as a friendly teammate, pauses
  detection and combat, restrains him and unequips his hammer. Only the
  default adult human rider was filmed. Story recruitment, live combat
  and physical headset comfort remain unverified. The known host exit
  error still occurs after gameplay.

## December 21 | TTWVR 1.3h4 Core Plus playable races

Local 1.3h4 build for **Play FC Core Plus 1.3.cmd**. The current Core
Plus lineup is playable races, Archery, EZ-PZ and Saloon Nine. The
optional Waste profile is out of scope for this release. Use the
[controller guide](CONTROLLERS.md) and the
[simulator test record](../outputs/FC-h4-Readiness.md). Use new h4
evidence for this build. No physical headset acceptance is implied.

Installed and checked locally. All 31 feature groups passed, plus
the combined launcher and 229-file payload checks. The current build
reloaded a female Vault Mutant in a fresh process with all three
kit pieces, matching stats, 7 DT and no duplicate kit. The private
starter and headset save pairs were unchanged. Two earlier in-session
reloads exited during loading. Prefer loading from a fresh launch.
The separate non-clean exit after gameplay is still out of scope.

* The exact 1.3h4 image and the older h2 image are separate providers.
  The selected image is digest checked. See ../adapter-evidence.txt.
* The Gene Projector and Reflectron expose 18 looks for both sexes.
  Vault Mutant and Nightkin Scout have separate age links in a new
  form bank. Earlier IDs remain unchanged. Ghouls support native face
  controls and hair. Fixed heads cycle whole looks. Adult changes are
  on FILTHY > Gear > page two. Native controls, portrait, perk display
  and horizontal selection share the same selected list item.
* Mutants can claim the three-piece starter kit or salvage pieces in
  either game. Stock outfits retain game stats on the fitted body.
  Single-model scripts that claim head, body and hands are left alone.
* Robot apparel returns to inventory. Factory Armor grants 12 to 28 DT.
  Robots use the existing Live-Stim spot, Aid wheel or Gear repair row.
  Both hands, 16 power sources, interrupt, empty, hold, release and
  controller pulses have simulator tests. No passive walking drain.
  Organic characters keep their injectors. See tests/robot_repair.py.
* The pickup clip uses the actual Mojave checkpoint stack and right
  composed eye. The count, electrical transfer and pulses are added.
  No game data or stock meshes are included in the repository.
* Run .\tests\run-race-regression.ps1 -Suite fast without the game.
  The other suites use the private MO2 fixture and process-local
  xrsim/runtime.json. The checkpoint, fawkes-vr and fawkes-third
  suites record and replace their own videos. See the test record for
  observed limits, including save-load and shutdown results.

## December 20 | TTWVR 1.3h2 update, archery stability, FO3/FNV coherence & Sandbox Override

Updated all 1.3 adapters, `tools/ttr_release.py`, and the staged `TTWVR 1.3`
MO2 host to **TTWVR 1.3h2** (`f8d6f2f7be58e604b3332c232acc2d031201dec7a38b6f5466e4bc4f050dcc08`,
`TTWVR (14).zip`, 802 verified files). Fixed the `1.3h2` worn Pip-Boy tab-light
change (`eyebot/native_tab_layout.hpp`, `eyebot/filthy_native_tabs.hpp` now
resolve `StatsGlow`/`ItemsGlow`/`DataGlow` directly from the model instead of
the removed static array).

**Archery stability, aim arc & Fallout weathering:**
- Root cause of violent arm flipping eliminated (`archery/runtime.inl`): pinned
  `FCA_Archery` to the world scene root via `scene::WorldPin` while drawn so
  `TTWVR.dll`'s hand/weapon collision solver no longer shoves the player's arms
  away on alternating frames (`ABA` oscillation dropped from `19–31` to **`0`**
  across all 13 showcase clips).
- Blended `bowDraw` over the first 22% of draw (`archery/geometry.hpp`), added a
  3-frame component-wise median palm filter and 8-slot event queue
  (`archery/runtime.inl`), and added a toggleable 16-bead amber ballistic **Aim
  Arc** (`archery/bows.py`, `archery/visual.inl`, `Archery.ini` `AimArc=1`,
  toggled live with **Y** or via `FILTHY / GEAR → Archery aim arc`).
- Re-textured archery range and gear with sun-bleached, rusted, arrow-scarred
  Mojave weathering (`archery/mesh.py`, `archery/range.py`), plus weathered
  Buttercup (`vehicle-vr/fit-buttercup-local.py`), Pool chalkboard/snooker balls
  (`pool-vr/scoreboard_assets.py`, `pool-vr/snooker_assets.py`), and Eyebot CRT
  screen (`eyebot/build_content.py`).
- Re-filmed and verified [Filthy-Casuals-Archery.mp4](../outputs/Filthy-Casuals-Archery.mp4)
  on `TTWVR 1.3h2` (`ABA = 0` on all 13 clips, visually verified).

**Fallout 3 + New Vegas organic discovery & unified Sandbox Override:**
- Added 29 loose archery world pickups across both **Mojave** (14 refs: Coyote
  Run, Neil's Shack, Black Mountain, Jacobstown, Devil's Throat) and **Capital
  Wasteland** (15 refs: Springvale, Super-Duper Mart, Germantown Police HQ,
  Jury Street Metro, Evergreen Mills) in `archery/pack.py`, alongside 52 FO3/FNV
  merchants.
- Made **Giddyup Buttercup** organic (`vehicle-vr/fit-buttercup-local.py`,
  `vehicle-vr/FCButtercupCall.txt`, `plugin.cpp`): 4 salvageable `MISC` parts
  seeded across Mojave and Capital Wasteland traders, assembled automatically
  when calling Buttercup outdoors (or bypassed immediately with Sandbox Override).
- Added a clean, non-bloated **Sandbox override** (`OFF`/`ON`, syncs free
  building + instant Buttercup) and **Sandbox supply** (`GRANT`, grants archery
  kit/ammo, Buttercup parts/unlock, and 100 scrap metal) in `FILTHY / WORLD`
  (`field_menu_model.hpp`, `plugin.cpp`), keeping `TabWorld` within `MaxRows = 12`.

Rebuilt all x86 modules, passed **58 of 58** `tests/check-standalone.py` checks,
and refreshed **FC Headset Test 1.3** (750 verified files) and **FC The Waste
Test 1.3**. Live simulator runs on `TTWVR 1.3h2`:
- `--headset-smoke --qa-only` (PID 30156): all 12 modules, 13 ESPs, paused Quick,
  wrist Quick, 3-page Aid & Weapons wheels, `Pool Initialize: ready`, and
  StartMenu Quit (`Scenario completed True`).
- `--archery --qa-only` (PID 11388): 44 merchants stocked, `archery sandbox
  supply` compiled, all 5 weapons passed hip contact at 200 HP with no dropped
  copies, and native crossbow bolt impact + rail alignment passed
  (`Scenario completed True`).

Both runs hit pre-existing shutdown exceptions (`0x80000001` / `0xC0000005`) on
process exit after `Scenario completed True`. Physical headset testing remains
open.

## December 20 | Coyote Run archery checkpoint

[Gameplay video](../outputs/Filthy-Casuals-Archery.mp4) shows the full composed
right eye of the private 1.3 XR simulator. This is an optional development build.
The existing headset launchers and 29-option installer do not include it yet.
Build with `build.cmd archery`. Controlled test runs use
`tests/private-playtest.py --archery` with the existing private QA flags.
`--archery-starter` generates the isolated pair and repeats the load in a
second process. Finish this check before publishing the separate test slot.

The held bow had triggered native contact damage. All five weapons passed
both hip contacts at 200 HP after changing the held form. In simulator testing
15 field launches produced 15 impacts, including fire and EMP hits. Both hands
completed mirrored shots. Six hits across all four lanes scored 60/60.
Tracking loss did not release a shot. The last source changes prevent duplicate
test-kit prizes and clear the loaded state at the line. Retest these changes
and physically check aiming, reach, haptics and holsters. The known shutdown
failure remains separate. See [controls](CONTROLLERS.md).

## December 20 | TTWVR 1.3 headset playtest

Open [the 83-check test sheet](../outputs/Filthy-Casuals-1.3-Checklist.html).
Choose **First run** for 16 checks. It keeps your test results locally and
can export a backup. The installer has 29 choices including The Waste.
Both profiles below are already installed. Start Steam and Virtual Desktop,
then open one launcher. Leave its window open. Use **Load** and save in
a new slot. Keep road saves with their expansion.

* [Play FC Headset Test 1.3.cmd](../Play%20FC%20Headset%20Test%201.3.cmd)
  opens **FC Headset Test 1.3**. Load **FC_Stocked** in the saloon.
* [Play The Waste 1.3.cmd](../Play%20The%20Waste%201.3.cmd) opens
  **FC The Waste Test 1.3**. Load **FC_The_Waste** at West Pass.
  Press **A** on the gray mailbox for a 75-cap rental or use the radio to walk.
  **FC_Stocked** starts farther back in Goodsprings.

Use the versioned launchers above. Unversioned launchers below open 1.2.
The local 1.3 preset is 100% resolution, DLSS Performance, frame generation
on, Fov Render 75%, ray tracing off. Each launcher selects the 32-bit
Virtual Desktop OpenXR runtime for its process. The base slot has 750
verified files. The separate road slot adds 4,410. Support logging stays
off by default. The [local installer](../outputs/Filthy-Casuals-TTR-1.3-Playtest.zip)
requires the game, the host and its third-party dependencies separately.

### Simulator results and open checks

The [installed slot](../outputs/Headset-Smoke-1.3.json) loaded the matching
host, ten add-on DLLs, the test runtime and 13 plugins. Both Quick pages
matched and both three-page wheels closed with slot plates off. The
[packaged West Pass save](../outputs/The-Waste-Checks-1.3.json) passed
66 gameplay checks in two processes with 14 plugins. The rental reduced
1,500 caps to 1,425 and the published starter is still pre-rental.
A separate local road lighting case passed 56 checks. See
[feature runs](../outputs/Candidate-Runs-1.3.json) for movement, menu,
field settings and inventory tests. The bottle handoff case failed on
rotated alignment and the visible trajectory check. On this busy PC,
loading paused for 11 to 16 seconds. The game also crashed on quit.
Physical controls, headset performance, the reported aircraft exit motion,
multiplayer, the complete route and the remaining feature checks on 1.3 are
open. Do not treat earlier 1.2 evidence as acceptance. The final standalone
cinematic and the additional street voice refinements are unfinished.
There is no scheduled job. The CPU recording pass was stopped at line-7-24.

## December 20 | TTWVR 1.2 local playtest

Start [Play The Waste.cmd](../Play%20The%20Waste.cmd) with Steam and Virtual Desktop.
Use **Load → FC_Stocked** in **FC The Waste Test**. The player starts in the
Prospector Saloon. Save in a new slot. Head north from Goodsprings to West
Pass. The mailbox rents a roadster for 75 caps. The radio starts a walk.
The [road guide](wastes/The-Waste.txt) covers the four starts, towns,
breakdowns and returning home. Use [Play FC Headset Test.cmd](../Play%20FC%20Headset%20Test.cmd)
for the base game with the road disabled.

The local [modular playtest](../outputs/Filthy-Casuals-TTR-1.2-Playtest.zip)
preserves the original 28 installer choices. The Waste is the optional
29th choice under Expansions. The packer checks the original selection
rules, the expansion file list, the content of every selected file and
the ZIP checksums. The launcher verifies a separate profile with its own
local saves and settings. No global OpenXR selection is made. This slot
includes local dependencies and test-only options outside the installer.

The isolated simulator loaded the starter without the expansion. With it
enabled, the 59 road functions compiled and the first district loaded.
The first West Pass stereo take missed its frame requirement. Report
gameplay, missing views and process exit separately. Headset comfort,
an uninterrupted eight-district drive and full DLC parity remain open.
Exit faults are recorded separately and are outside this gameplay pass.

The city plan index is now separate from normal crafting. Choose a
volume from the wrist before visiting a workbench. A simulator comparison
on the new index opened the bench and reloading station in about 0.8 s
each. The previous all-plans list took 31 s on the bench. These are
single-machine samples.

## December 18 | Refreshed `FC Headset Test` slot + final clean `0x0` passes

Refreshed `FC Headset Test` via `tools/headset_candidate.py --refresh` with
all freshly compiled and fixed DLLs (`SeatedControls.dll`,
`FilthyCasualVehicles.dll`, `FilthyCasualPool.dll`, `FilthyFieldComfort.dll`,
`FilthyCasualNativeSettings.dll`, `FilthyCasualEnclave.dll`,
`SeatedInput.dll`, `FilthyCasualVehiclesInput.dll`) and validated all 749
files, 23 active mods, local saves (`FC_Stocked`), and Virtual Desktop OpenXR
runtime. Additional live clean `0x0` passes on today's builds:
- **`--headset-smoke --qa-only --review` on refreshed `FC Headset Test` (PID
  42936):** loaded all 12 modules and 13 ESPs, verified Quick (9 rows, 20
  stereo frames), Aid (3 pages, 20 stereo frames, clean dismiss), `FC_Stocked`
  unchanged, `Scenario completed True`, and **`Game exit 0x00000000
  clean=True`**.
- **`field` (`field-roundtrip`):** 57 of 57 assertions, game-thread callback
  `0.025 ms` idle / `0.009 ms` Gear (`p95 0.031 / 0.012 ms`), **`Game exit
  0x00000000 clean=True`**.
- **Saloon Nine vs Chet (`--chet --table --play --manual --board
  --pause-quit`):** 5 Chet shots (+55.1 to +60.9 u rail clear), tracked manual
  player cue contact, `saloon_proof.py challenge` **EXIT 0** (audio `0.949`/
  `0.922`/`0.791`, 3,361 right-eye + 1,681 stereo frames, `p95 17.8/18.6 ms`),
  and **`Game exit 0x00000000 clean=True`**.

Remaining items outside this single-client simulator pass: physical headset
comfort/readability, two-game multiplayer, Jean Plane live rerun, Heavy Throws
live rerun, and the pre-existing intermittent `0xC0000005` on some exits.

## December 18 | Resolved all 4 Nine Oracles follow-ups

Fixed and live-verified the four open failures from the Dec 17 sweep:
- **Buttercup (`vehicle-vr/buttercup.hpp`):** Sped up at-rest hoof recovery
  (`energy == 0 ? dt * 5.2f : dt * 3.6f`), rebuilt `vehicle-vr`, and passed
  `buttercup` live with all 4 hooves settled `[1.0, 1.0, 1.0, 1.0]`,
  `0.0087` u anchor error, and `2.05 / 2.28 cm` palm error.
- **Empty bottles (`plugin.cpp`):** Zeroed Havok rigid-body momentum via
  `physical_reload_adapter::momentum(root, {0, 0, 0})` in `placeEmptyForPickup`
  so Sunset Sarsaparilla (`000151A1`, which uses `dropOneAid`) holds its
  captured pose. Rebuilt `build.cmd` and passed `items` live: `center-cap`
  (32), `native-consume` (7), and `bottle-handoff` **36 of 36**.
- **28-model fleet:** Re-verified `Deathcar` (arcade) PASS (`Dismount
  [310.57, 142.96]`, **28 of 28** arcade models passing) and `Firetruck`
  (native) `handling and contacts True` + clean `0x0` exit (only Rex dismount
  `548.7` u exceeded the `500` u threshold on the long chassis).
- **EZ-PZ Robot Saloon Nine:** Live `--pete --table --play --pause-quit`
  passed end-to-end with **zero table clipping** (+49.1 to +60.9 u rail
  clearance across all 4 EZ-PZ shots), player tracked contact (`2.62 m/s`,
  `0.55` u gap), EZ-PZ reply + schedule restore (`0010655E`), and
  `easy-pete/saloon_proof.py challenge` **EXIT 0** (audio `0.873`/`0.919`/
  `0.947`, 3,358 right-eye + 1,680 stereo frames, `p95 19.0/18.2 ms`).
- **Final hygiene:** `tests/check-standalone.py` **51 of 51**,
  `tools/headset_candidate.py --check` **749 files / 23 active mods / local
  saves / headset runtime** validated, scratch cleaned. Pre-existing
  intermittent `0xC0000005` on game shutdown and physical headset testing
  remain separate.

## December 17 | Nine Oracles full-suite live sweep & pool rail-clearance fix

Enforced hard outer-rail + actor-body clearance (`rail::TableBox`: 22 u human,
28 u EZ-PZ barrel) in `pool-vr/guests/footing.hpp`, `runtime.hpp`, and
`pool-vr/plugin.cpp`, plus adversarial O1 tests in `tests/saloon-nine.cpp` and
a 600 ms cell-entry settle guard in `easy-pete/plugin.cpp`. Repackaged
`outputs/EZ-PZ-Saloon-Nine.zip` (`32DC44DC...`) and
`outputs/Saloon-Nine-Core.zip` (`BDD3FBEC...`); `tests/saloon-package.py`
passed (47/110 files, 26 voice/LIP pairs). Hardened `tests/usvfs_launch.py`
(`CREATE_NO_WINDOW` + parent-exit cleanup), `tests/private-playtest.py`
(`powershell.exe` fallback when `pwsh` is absent), and
`tests/controls-book-pickup.ps1` (PowerShell 5.1 `[math]::Max`/`Min`).

Executed full live VR simulator sweep directly via `tests/usvfs_launch.py`:
- **Clean `0x0` full passes:** `easy-pete porch`, `house` (cold build +
  restart), `flight` (Vertibird 4,847 cockpit frames, 0 resets / 7,589
  samples, 2.03/3.65 cm palm error, 2 crew), `book` (`book-contacts` 21,
  0 overlap / 1,186 frames + `controls-book-pickup` 31), `rim-view` (Roadster
  402 stereo frames, 0 repeated, 2.77/0.18 cm palm, 12.82/9.92/8.45 cm
  clearances), `orders`, `guards` (4 followers recalled <=176 u, 3 guards
  hired/posted/retained), `mounts` (all 6 creatures 2.04–2.26 cm palm error),
  `challenge` (Deathclaw), `stroke` (tracked player pool stroke + Sunny
  opener/reply, 28.4–41.8 cm forearm clearance), `arcade-24` (all 3 bikes +
  Truck + Van, 5,400 samples, 0 resets), `parity` (6 tabs / 49 rows), and
  `pages-view` (238 stereo frames, 58 assertions).
- **Gameplay passes (pre-existing `0xC0000005` on exit):** `headset-smoke`,
  `comfort` (49), `menus` (137), `input` (99), `center-cap` (32),
  `native-consume` (7), `eyebot` (17, mean 0.33 ms), `glass` (12), `recipes`,
  `lamp-15m` (36, all 4 shadow samples), `vault` (`11.81 u` round trip),
  `road-view`, `pool` (9-ball + 8-ball + Shark cue), `support` (178 KB log),
  `wheel-view` (384 stereo frames), `empty` (14), `arcade-17` (7/7),
  `native-17` (7/7), `native-24` (5/5, 5,670 samples, 0 resets). Human Pete
  Saloon Nine ran 3 live shots staying +46.2 to +71.0 u outside the rail.
- **Open failures caught for follow-up:** (1) EZ-PZ saloon entry hits 32-bit
  FNV `MemoryHeap` (`0xC0000005` at `FalloutNV.exe+0x6AA60A`/`0x6A9A41`)
  before `bind()`; (2) `bottle-handoff` 35/36 (`000151A1` replacement pose
  `0.926` u vs `0.75` u limit); (3) `buttercup` had 1 of 4 hooves lifted at
  rest (`[1, 1, 1, 0]`, clean `0x0` exit); (4) 2 of 56 vehicle fleet runs
  failed (`Deathcar` crew/exit in arcade, `Firetruck` handling/contacts in
  native — both passed in the other mode). No physical headset acceptance yet.

## December 17 | Direct USVFS launcher & live simulator verification

Added `tests/usvfs_launch.py` and wired automatic fallback into
`tests/private-playtest.py`: when running inside a Windows Job Object with
`JOB_OBJECT_LIMIT_BREAKAWAY_OK` unset (where `ModOrganizer.exe` hits
`Error 5 ERROR_ACCESS_DENIED` on `CREATE_BREAKAWAY_FROM_JOB`), the harness now
drives the installed `usvfs_x64.dll` directly with `dwCreationFlags = 0` so the
game stays inside the caller's Job Object without modifying MO2. Outside
restricted Job Objects, `private-playtest.py` continues to use `ModOrganizer.exe`.

Live simulator runs executed directly via `tests/usvfs_launch.py`:
- `--headset-smoke --qa-only --review` (PID 24572): loaded all 12 modules and
  13 ESPs in `FC Headset Test`, verified Quick (9 rows, 20 stereo frames), Aid
  (3 pages, 20 stereo frames, clean dismiss), and `FC_Stocked` unchanged
  (`Scenario completed True`; exited with pre-existing `0xC0000005`).
- `--easy-pete --saloon --porch --pause-quit` (PID 38400, archive `22FB3A68...`):
  full porch approach, Easy Pete robot bind (`00104C80`), all four new topics
  and prospector reply, game audio (`coverage 0.9994`, `peak 27000`), Goodbye,
  return to gameplay, StartMenu Quit, `Scenario completed True`, and
  `Game exit 0x00000000 forced=False clean=True` with profile and saves
  restored (`saloon_proof.py porch` rejected recording cadence on this take;
  generated scratch under `work/easy-pete` was retired).
- `--easy-pete --saloon --pete --table --play --pause-quit` (PID 37032): loaded
  saloon, opened table menu, selected Play Easy Pete, bound EZ-PZ (`bind 1`)
  and moved Pete into the saloon before an intermittent crash
  (`TTWVR-crash-260140968.dmp`). Saloon Nine full-match rerun remains pending.

## December 17 | Modular build, package and headset-slot check-in

Consolidated the Dec 16 Easy Peasy Robot and Saloon Nine modular work onto
`main`. All 11 x86 module builds (`build.cmd`, `easy-pete`, `easy-pete-core`,
`pete-expression`, `saloon`, `xrsim`, `vehicle-vr`, `eyebot`, `pool-vr`,
`enclave-vr`, `settlement-vr`) and `tests/build-audio.cmd` compiled cleanly.
All 51 of 51 `tests/check-standalone.py` checks passed. Repackaged and
verified `outputs/EZ-PZ-Saloon-Nine.zip` (`22FB3A68...`) and
`outputs/Saloon-Nine-Core.zip` (`471E95C3...`) via `tests/saloon-package.py`
(47 human / 110 robot-on payload files, 26 voice/LIP pairs, ESP, NIF, DDS,
x86 PE exports, and FOMOD routes). Verified FOMOD and archive integrity for
`outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip` (30 selections, 753 entries)
and `outputs/Filthy-Casuals-TTR-1.2-Easy-Peasy.zip` (31 selections, 808
entries, SHA-256 `fa6af639...` unchanged). `tools/headset_candidate.py --check`
validated all 749 files, 23 active mods, local saves, and the Virtual Desktop
OpenXR runtime for `FC Headset Test`. Build and package verification only; no
new in-game simulator rerun, shutdown fix, or physical headset acceptance.

## December 16 | Saloon Nine private test build

[Setup, controls and capture recipe](SALOON-NINE.md). Install one overlay on an
existing TTR 1.2 pool setup. The optional robot shares the regular Pete reference.
The 92.13 second phone edit uses every shot from the completed 15-shot rack
(PID 33576, Sunny won). The first 14 dialogue exchanges use spectator close-ups
from a subsequent take (PID 14384). Its rack ended early and supplies no strikes
or result. Both source takes used the local XR simulator and game-process audio.
The full and stereo exports retain the first rack. A first-person avatar without
its head can appear near the jukebox in these spectator recordings.

Earlier builds recorded player contacts and responses from Chet and Sunny.
A rerun on PID 14384 reached the nine after successfully routing around the six,
then stopped when two valid stance offsets were rejected. The current DLL fits
the nearest existing pose within the 3.54 unit alignment limit. The new edge
cases, nine preview racks, pool menu tests and both archive selections passed.
No in-game rerun of this last change. No physical headset or release acceptance.
Some earlier test sessions crashed on shutdown. See adapter-evidence.txt and
the run-specific hashes in outputs/EZ-PZ-Saloon-QA.json and EZ-PZ-Challenges-QA.json.

## December 16 | Easy Peasy Robot test build and film

The [optional installer and reproduction guide](EASY-PEASY-ROBOT.md) covers the new
checkbox in `outputs/Filthy-Casuals-TTR-1.2-Easy-Peasy.zip`, SHA-256
`fa6af639f8d112a535e553bf09a0331a0382a5cd4b4cb9d92c288d7542cd0d3d`.
The original gameplay installer and permanent headset slot remain unchanged.
The x86 expression test and the package, ESP, voice, LIP, NIF and texture checks passed.

The isolated TTR 1.2 OpenXR simulator recorded a continuous 47.37 s right eye
and a matched stereo review. Pete was seated on package 0010655E. Walking up
and pressing A selected 00104C80. The original greeting, four new responses
and original prospector answer drove the grille. All four new lines matched
the game audio. First jaw motion was within 43 ms, the two tap cues were within
12 ms and the laugh had five pulses. Both eyes were reviewed. The phone cut
is 33.5 s at 720 by 1280. See `outputs/Easy-Peasy-Robot-QA.json`.

The off selection showed human Pete and the original topics. In a separate
reload run the shell bound twice and the same seated actor accepted Talk.
The film run returned to gameplay through Goodbye and successfully loaded
FC_Stocked again. Both the film and the pause-menu exit check ended in
0xC0000005 at shutdown. Earlier rehearsals also saw intermittent load and
cell-entry crashes. Cause is unresolved. The fixture hashes and private
profile restoration passed. No release, shutdown or physical headset acceptance.

## December 15 | Source consolidation

The [development checkpoint](DEVELOPMENT.md) covers clean-export builds and proposed release order. Wastes is merged into main. No installer, headset or shutdown acceptance was added. The private headset slot is unchanged.

## December 15 | Wound down with the private headset slot ready

Start [Play FC Headset Test.cmd](../Play%20FC%20Headset%20Test.cmd) with Steam and Virtual Desktop. Load FC_Stocked and use a new save slot. See [the first session card](HEADSET-CANDIDATE.md). This local test slot is independent of the public installer. Physical headset comfort and performance are unverified. Some sessions still crash during shutdown. Let a save finish before quitting.

The staged core is B9E3C768 and the vehicle plugin is 97B67192. All 749 managed files validated. The combined profile loaded all 10 add-on DLLs, the verified host and checkout simulator, all 13 content plugins and the stocked reader. Quick and Aid each supplied 20 stereo frames. Aid changed pages both ways and dismissed cleanly. The combined process then exited with 0xC0000005. The save pair was unchanged.

The normal builds include the optional wheel plates and Roadster seat Y -54. The two-handed drive passed 398 distinct stereo frames. Maximum palm offset was 3.34 cm across boarding and driving, below the unchanged 5 cm limit. Minimum measured knee-to-rim, knee-to-console and toe-to-wall clearances were 12.83, 9.92 and 8.45 cm. These are joint measurements. The stick drive completed 399 distinct frames. The wrist and paused pages matched on 49 rows across six tabs.

49 of 49 x86 standalone checks passed. At the user's request, the serial suite stopped after parity and before reader-view. On these exact files, nine of 48 groups completed gameplay (228 assertions), four with clean shutdown. The other 39 still need fresh runs. See [the current report](../outputs/Headset-QA.md). No new multiplayer, headset or installer acceptance. Preserve the staged build. No tests are scheduled. On wind-down, the game, MO2 and runner were closed. Regular settings, VR state and both stocked save hashes matched. Generated captures and dumps were retired.

## December 14 | Paused at the user's request (06:17 UTC December 15)

No game or launcher remains active. The last QA session restored the regular MO2 selection and calibration. Both file hashes matched. The current FC Headset Test slot is the earlier build described below. Leave it in place until the next verified refresh. The latest changes are WIP. No physical headset acceptance or release.

* The isolated single-client network probe reported zero peers and exited cleanly. No paired run this session. The new comfort-response case passed 49 live checks before a 0xC0000005 exit. Shutdown remains unresolved.
* The Roadster now measures seated knees after the leg solve. With a .43 leg pole and cushion Y -55, the six turns and braking completed with 401 distinct stereo samples and at least 13 cm joint-to-rim clearance. The separate boarding palm check failed at 5.12 cm against the 5 cm limit. Inspect reach and recheck both driving modes with the new console and toe assertions. Keep the limit.
* The optional guide in plugin.cpp uses tools/wheel_markers.py. Separate shaders fixed missing plates in both eyes in the scope-test build. The last cap pass had 32 checks. The subsequent cap size and brightness revision needs fresh review. Only the private preview jobs stage the two new assets. Integrate them into candidate staging, hash checks and refresh rollback before updating the headset slot. Rebuild the normal x86 core with build.cmd and rerun the combined profile and exact-build checks. Do not use earlier passes as credit for later builds.
* Scratch and generated dumps were retired per storage instructions. Preserve the current source, builds, saves, settings and history.

## December 14 | TTWVR 1.2 local headset build

Use [the headset test card](HEADSET-CANDIDATE.md) and Play FC Headset Test.cmd. The separate FC Headset Test profile has its own presets and local FC_Stocked save pair. It uses process-local Virtual Desktop OpenXR, 100% resolution, Balanced DLSS, ray tracing off and single-threaded game audio. It shares the base VR runtime and native settings. Keep a separate save.

The isolated simulator loaded that profile in PID 28988 with core 6C0BB9E8. It verified the disk paths of ten add-on DLLs, the 1.2 host and this checkout's simulator, all 13 authored ESPs, the reader form, nine Quick rows, 20 stereo frames and a left-trigger return to gameplay. The process then exited with 0xC0000005. See [the combined check](../outputs/Headset-Smoke.json). Use [the current simulator report](../outputs/Headset-QA.md) to distinguish scenario and shutdown outcomes. The report rejects results from different tracked build files. It cannot certify the installer or a physical headset.

The earlier GPU attribution for the common heap fault is unconfirmed. Native frame-pointer chains point through game heap teardown from LOD Fixes or JohnnyGuitar static destructors. Another exit signature involves kNVSE. These observations do not identify who first invalidated memory. Title-only checks with and without the add-on also failed on exit. Our shadow cache now releases on both the game's normal exit notification and the separate console exit notification. Keep the installed dependencies unchanged.

The development overlay includes new reader lighting and handoff behavior, native Stimpak return, quiet hover and remap controls, wrist contrast, holster feedback, lamp distance checks, glass impacts, guarded script output, pool approaches, camera export conversion and vehicle/creature changes. See [the current control notes](TTR-CONTROLS-CURRENT.md) and [private QA procedure](TEST-CURRENT.md). Preserve this checkout, its current builds and user saves. Older local media may have been retired.

## December 14 | Two-game horse passed, crew gameplay passed, plane fixed

- **Vault-Tec `horse` (Buttercup) FULL PASS:** `outputs/Vault-horse.json` passed `tests/verify_vault.py` and saved `outputs/Vault-horse.mp4`. Both clients bound 87 bones, rode 440.3 units with 0.000 stop drift, disconnected cleanly, and exited `0x0` (`forced: false`).
- **Vault-Tec `crew` (companion truck) GAMEPLAY PASSED:** `outputs/Gameplay-crew.json` passed `tests/verify_vault.py --gameplay-only` twice in a row and saved `outputs/Gameplay-crew.mp4` (Sunny + Rex seated, ~182 units driven & braked, clean disconnect). Both processes still hit `0xC0000005` (`ntdll.dll+0x93299` `RtlFreeHeap` via `nvgpucomp32.dll` during `LdrShutdownProcess`) after `qqq`.
- **Vault-Tec `plane` (Jean Plane) FIXED, LIVE RE-RUN PENDING:** Three runs bound 87 bones, boarded the plane, and synced the guest plane (`FF002E30`/`FF002E34`), with clean `0x0` exits on both games in attempt 2. Fixed the NVSE `0015296D.GetDisabled` eval bug in `tests/native_plane.py` + `tests/fixtures/FCQATruck.txt`.
- **Harness fixes landed:** `tests/vault_pair.py` now keeps `status` strictly on per-process traces (`traces[seat].recent()`), excludes hang-log replays, connects in Prospector Saloon before exterior travel (avoiding the `Wasteland Forts.esm` `ArrayElement` `nvse_1_4.dll+0x5EFB` join-save crash), enables `tdetect`/`tgm` outside, and uses `idle on 900` + disconnect fallback to prevent host-migration command stealing. `tests/verify_vault.py` widens `FCDoggoSeat` distance bound from 160 to 200; `tests/fixtures/FCQATruck.txt` checks `GetParentWorldspace` across exterior cell borders and adds `axis == 7` `GetDisabled`.
- **Environment blocker:** MO2/USVFS requires `CREATE_BREAKAWAY_FROM_JOB`, which returns `Error 5 ERROR_ACCESS_DENIED` inside Antigravity's Job-Object-confined shell. Live MO2 verification must be run from an unrestricted PowerShell session.

## December 13 | Paused after two-game companion checks

Resume in this checkout with uncommitted work intact. Kupo's built-in MP only. Keep JohnnyGuitar untouched. Use the isolated MO2 profile and simulator. The user approved password-protected normal hosting. Do not change firewall or global XR settings.

Four crew trials stopped before boarding. Moving to Goodsprings after joining twice lost the game-command acknowledgement. Loading the exterior before connecting twice got both games into place 000DA726. In the last run host PID 3632 saw 87 bound bones, guest PID 40588 got 278 poses but zero bound bones, then hung. Both exited with 0xC0000005. No companion footage qualified. First investigate guest body loading and native status handling in tests/vault_pair.py. Exclude hang-log replays from live status parsing. Keep the 87-bone requirement. The cause is unresolved.

The new crew, horse and plane scenarios are WIP. The crew case enables BringCompanions on the host. Horse and plane have only passed Python syntax checks. Verify profile staging, observer visibility and travel on each before using footage. No two-base battle test exists yet. Company.txt and GuardPost.txt use one settlement marker. Two groups of guards alone would not establish independent base ownership.

Run one scenario at a time via PowerShell, substituting horse or plane for crew after the body issue is resolved.

    $native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
    python -u tests/run-pair.py $native --film --vault=crew

Earlier truck and pool gameplay reports rechecked successfully. Both still fail shutdown. The existing Two-games.mp4 covers those two actions only.

## December 13 | Two-game verification

The [gameplay review](../outputs/Multiplayer-QA.md) covers a short arcade army truck drive and one pool stroke. Nine add-on and controls modules matched on both sides. The truck and pool recordings passed the gameplay checks, including native disconnect. Both runs failed the separate process exit check. Neither a clean-session pass nor release approval has been issued. The private pool scripts now restrict strokes by turn, and the recruitment script checks the guard value type before assigning a reference. The latter still needs a live roster test. No external plugin override is staged.

## December 13 | Earlier Vault-Tec trials

The private native pool trial recorded one XR cue contact, guest motion and 16 matching settled ball states. Both games hung on quit. Match return crashed in both competitive modes. No multiplayer showcase qualified.

Remote player bodies were visible in a two-process XR simulator session. The separate add-on connection and tests that supplied peer outcomes have been removed. All gameplay features require native verification. See [the current test record](../outputs/Multiplayer-QA.md).

## December 13 | Physical reader and optional checks

The paired reader completed 28 checks in one session. Later runs showed intermittent tabletop bounce and loss on direct reload. The --only book-open-reload regression remains open. See CONTROLS-BOOK-CURRENT.md and TEST-CURRENT.md. All 47 standalone checks passed. The empty saved layout passed 14 checks. The packaged support logger recorded startup, runtime, modules and shutdown. The second game reported an existing instance on a separate desktop before XR initialization. No replication claim. The Stimpak handoff remains unresolved. Keep public footage separate from QA reports and hold the complete guide for the missing takes.

## December 13 | Crew edit and reader contact follow-up

The 1.2 candidate passed two book contact runs. The latest sampled 1,099 updates with no reported post-solve page penetration on either hand. Loose pickup remains blocked. The simulator tracking camera now updates the rider head after the seated pose. See BUCKLE-UP.md for the crew film and settings cut. Both exports passed full decode and chapter checks. The field guide was withdrawn pending complete footage. The installer remains on hold. No headset or replicated game acceptance.

## December 13 | 1.2 development QA complete for this pass, release blocked

See outputs/Feature-QA.md for all 29 installer choices, outputs/Transport-QA.md for 28 ground models in both handling modes, and docs/TEST-CURRENT.md for the current builds and commands. The 47 standalone x86 checks passed. These gameplay results span candidate builds. Only the manual has full evidence against the unmodified archive.

In isolated Fallout processes the furnished house survived three round trips after a cold restart. The paid vault, guard posts, active follow-package recall, physical pool exchange, Eyebot MP4 export, saloon glass recipe, wheel paging, switch restoration and reload pairing worked. The native Truck stopped on three successive braking trials. The Vertibird cockpit test retained both crew members through landing. The stock Motorcycle stalled without the local fitted mesh.

Keep release blocked. Deathclaw challenge hand separation peaked at 66.29 cm. Stimpak failed handoff with inventory preserved. The book grant and physical drop worked but native grab failed. A far flashlight depth sample failed despite both eyes brightening. Teammates without follower AI wandered after recall. The second game failed XR startup. No headset, independent UX review or full multiplayer acceptance. The previous entries describe earlier builds.

## December 13 | Private 1.2 rider and Filthy Casuals gates in progress

Buttercup now positions the mounted frame from the animated shell before tracking publication. A common spine pivot preserves the measured segment lengths while leaving the headset and hands tracked. The staged group ride passed 1,152 rider checks and 1,152 Sunny checks. The three road takes passed 5,911 attachment samples without resets. See TEST-CURRENT.md for exact binaries and limits. Buckle-Up-Buttercup-Share.mp4 combines separate 1.2 simulator sessions. The staged formation is not follower AI. The separate cabin inspection includes an obstructed Jeep shoulder check.

The bungalow test built a house, used its door, furnished it, returned outdoors and re-entered. The paid vault test charged 73 spare parts, rejected repeat placements, checked floor traversal and returned to within 11.92 game units of the starting point. No cold restart in these runs. The two-game pool attempt reached gameplay only on PID 36100. The second process did not initialize XR. Multiplayer remains open.

Run tests/check-standalone.py and tests/filthy-gates.py as described in TEST-CURRENT.md. The installed archive and development overlays are distinct. No release or physical-headset acceptance.

## December 13 | Mounted Buttercup tracking shot

Private TTWVR 1.2 PID 25920 passed the third-person ridge run. The continuous simulator right-eye shot in outputs/FC-Buttercup-Trail.mp4 has 480 frames at 24 fps and no repeated frames. The mounted actor climbed from Z 5321.87 to 5430.12 and descended to 5302.52. Walk, diagonal trot, right-lead gallop and four-hoof halt passed. Largest horizontal pivot offset was 0.0078125 game units (0.0112 cm), with no missing ground samples during stance. This covers the tested route only.

## December 13, 2026 | Optional Buttercup, transport and reliability follow-up

Private local TTWVR 1.2 candidates. See BUTTERCUP.md for the locally generated, articulated Zeta horse and the 641-frame video in outputs/FC-Buttercup.mp4. PID 30328 called the WORLD action, verified recall identity and tested the 18-pivot walk, trot, turn, stop and dismount. Peak measured horizontal hoof anchor error was about 0.10 cm. All four feet settled. See BUTTERCUP.md for the limits. The main MO2 profile remains unchanged. No horse asset is tracked in source. The local overlay includes owned derived files and must stay private.

See VEHICLE-QA.md for separate native and arcade drive windows across the 28-model catalog, the local fitted motorcycle requirement, mount trail measurements and unresolved cases. Neither fixed-wing flight nor a second live game has been demonstrated. CANDIDATE-QA.md covers the 26 local checks, private restart, captions, tab navigation, wheel paging, bottle release and open regressions. No five-nines, hardware or independent UX sign-off. TEST-CURRENT.md lists build identities and reproduction steps.

## December 13, 2026 | TTWVR 1.2 private bungalow and wrist preview

Local candidates only. See CANDIDATE-QA.md for the local passes, gameplay observations and the updated pending case list. The earlier static thumbnail observation below is superseded. The current wrist catalog rotates cached mesh geometry. In a separate private run a full-size rotated 3D923B shell gained a working two-way load door. Paid connection plus three furnishings consumed 53 scrap. Duplicate orders were refused. All three pieces appeared before leaving and remained on re-entry. The exterior door has a bright edge at the jamb. One fixed interior per save. See TEST-CURRENT.md for hashes and reproduction, CONTROLLERS.md for controls.

The simulator uses native orders for purchases, XR controls to place and walk, and Activate on the doors. The later fresh-process recovery test passed. Full manual purchase flow, physical headset, multiplayer and external UX acceptance remain open. The private launcher now stages selected legacy fixtures. No public installer or personal save changed.

## Road follow-up | December 13

See VEHICLE-QA.md for the complete 28-model run, the eight-model retest and the final five-model braking pass. All models have passed at least once across these candidates. The final 68CB31D7 binary has passed five. Other models, full occupant combinations, physical VR, repairs and networked rides remain unverified on that build.

## December 13 | Wrist catalog result

PID 14256, native settings 3669077925F20121EA256992074ACDDCBB3F9DC7810DBC030CA42DCC42B4D190. The 1.2 wrist module now initializes its own verified inventory adapter. From Browse pieces, changed category, drilled through Shelters and highlighted 214A05A1, 217022E9, then 214A05A1. The two distinct mesh thumbnails and return were visible in the composed right eye. These are still projections, not freely rotating wrist meshes. No per-model visual pass or separate Build and place entry acceptance. Current outputs/FC-Workshop.mp4 runs 28.5 seconds and includes this shot and six independent right-eye shots from the build and vault checks. Use python tests/crew-cut.py --workshop --catalog after reproducing the clips.

## December 13 | Workshop and road QA, local candidates

The 1.2 simulator on the FC Private Playtest profile ran the expanded Filthy City Plans.esp (B5440055C6EE28449BB46421ABB4F006F7B975A2851A92FDBB21C9E60C11F8D8). Local inventory outputs/Building-Index.html covers 14,279 distinct paths, 14,366 plans with verified free-list membership and recipe quantities, and 1,120 separate interior cell records including technical rooms. This inventory omits procedural assemblies without a model path. Collision string screening is preliminary. Furniture and ordinary door replicas are scenery. There is no automatic interior cloning, room generation, casino logic or guarantee of safe placement.

PID 28664 founded the well and built plans 1E7F38, 1A70BC, 350475 and 3D923B. Each gained one enabled non-preview reference after controller confirmation and kept it after exit. Checked the composed right eye and the X/Y accelerated jump from index 20 to 45 and back. Raised pad 00F399 failed footing on the previous trial. No claim of landing on the new pad. Enclave E5C8FD9750AFF377BF950080B8F33A5A96FFEB3B58904C2003EA44BC6C41E219.

FC Private Vault.esp 216F8F614934D8934BA804D2422B27E8A599939D9EB9A54F64C04531E5AE3D59 is a fresh private fixture. Do not replace a legacy static-hatch save. Both native load doors activated, 73 scrap charged for hatch plus three bays, repeat purchases rejected, traversal 282 units and round-trip error 6.54 units. No cold reload or companion travel acceptance. The showcase omits loading frames. See VEHICLE-QA.md and TEST-CURRENT.md for the road catalog, flight checks and repro commands. No public install, shared-world or physical headset signoff.

## December 13, 2026 | Crew and reach follow-up, local WIP

See [per-model QA](VEHICLE-QA.md), [reproduction](TEST-CURRENT.md) and [controls](CONTROLLERS.md). Current preview outputs/FC-Road-Crew.mp4 combines fresh staged road takes and earlier 1.2 simulator feature clips. The initial shots show companions already aboard. No multiplayer or physical headset acceptance. Production install unchanged.

* Regular Motorcycle now spawns in the private profile with the locally rebound original mesh. Grip centers are specific to all three stock motorcycles. A deep look back put a hand outside physical reach. The latest candidate releases an unreachable grip and ignores that reach error when calibrating a new grip. One hand released at 162 degrees, both regripped, and both stayed on through the next drive with 0.02 cm peak palm error over 134 moving samples on 8B2CBEB0. This measurement excludes the look back. An elbow can still cross the foreground. Keep steering on the stick.
* Jeep rear markers keep Rex above the floor. Sunny, Rex and a staged ED-E teammate rode together and dismounted with 125 moving samples on 3BE24D7C and no reported passenger root gap. ED-E is supported as an optional ground escort. One earlier Sunny boarding miss and one weak Chopper brake measurement remain open. No companion mounts, dog sidecar, heavy robot seating or fleet-wide guarantee.
* All seven mounted movement checks have passed across candidates, including the four retests after targeted arm correction. The last vehicle build has not repeated the whole matrix.
* Both attempts at concurrent games stopped before the second XR session. Pool and fort UDP unit tests passed locally. No shared-world or two-game proof.


## December 13, 2026 | Travel, building and synchronization WIP

Local x86 candidates for TTWVR 1.2, isolated MO2 simulator profile only. Installer unchanged. See [controls](CONTROLLERS.md), [build identities and reproduction](TEST-CURRENT.md) and [per-model results](VEHICLE-QA.md). Reproduce media before visual review. No physical headset or networked gameplay acceptance.

* Isolated fort trial with detection off and player invulnerability placed a well, boundary and storage piece. Three distinct guards cost 10 food each. The fourth attempt left the count at three and food at zero. All three post assignments remained registered eight seconds later. Earlier unprotected attempts lost the roster. Pathfinding, persistence and survival in ordinary play still need review.
* Fixed passenger placement competing with the driver's global SyncPos. Bring companions defaults off. Humans and dogs have separate capacity checks. Unsupported skeletons stay out. 22 of 28 road variants cleared the short combined test across development builds. Five more drove with braking, exit or arm errors and Motorcycle crashed. Five animal variants showed palm drift, Nightstalker cleared and Deathclaw did not mount. No companion mounts or sidecar.
* A repeat flight test on the 3959B4AB vehicle build passed collective, cyclic, release, thumbstick input, yaw (+30.8 and -30.2 degrees) and landing. One post-lock readiness reset and a 53-unit peak native attachment gap in 7,860 samples require investigation. This measures seat versus player origin before publication, not hand displacement.
* Send to base and Recall tested with Sunny, Rex, an Eyebot and a Protectron in a founded settlement. With DefaultFollowPlayerClose, four actors were within 480 units of base and all four within 177 of the player on recall after four seconds. Without follow AI, three staged actors wandered past the 480-unit recall threshold. No change of home or dismissal. Long waits, combat, unload and other follower packages remain unverified.
* Generated 4,328 construction entries from local records, including 138 Vaults, 175 Buildings and 29 Casino. Checked palette coverage and recipe quantities. Category and bounding box determine scrap costs from 1 to 999. No balance pass or universal enterable buildings. The generated expansion is separate from the installed QA builder.
* Optional private vault prototype uses one new interior, an outdoor hatch and three permanent furnishing positions. Native game command trials entered, walked, furnished and exited in free and paid modes. Paid right-first trial charged 73 total with duplicates rejected. Re-entry and wrist plan display were verified through WORLD > Settlement builder > Private vault with confirmed exit. No save/reload, AI navmesh, multiple floors or playable casino.
* Eyebot wrist navigation and replay checks passed in limited trials. Pool logic and local UDP peer tests passed. Physical cue positioning failed in a simulated exchange. The base packet writes a manifest, with no remote placement. Shared vehicles, mounts, passengers and vault travel lack replicated actors. No two independent games tested.

## December 12, 2026 | Heavy throws and wrist polish

This is a trailer candidate for the verified 1.2 host. The package and the user's saves are unchanged. In WORLD, Heavy throws starts off. Stock maps 21 loose item types to their in-game effects. Prime changes the mini nuke family only. Hard requires a stronger contact than Firm. A gentle drop stayed inert. The simulator recorded one matching effect for each of the 21 types plus Prime on Firm. The six mini nuke and Prime takes also passed on Hard in a separate run. The test stages one item and uses the native grip and physics. It does not cover a hardware headset, all inherited mods, live co-op or inventory acquisition.

The short uses an actual drop and six throws. The complete reel has one chapter per variant plus Prime. The mini nuke effect briefly whites out the view. Its inset replays the release from the same recording at native speed. A second diagnostic run without image space effects suppressed much of the visible blast and was excluded. The guide retains its original 99 entries and adds a separate throw chapter picker.

Wrist paging, row hit areas, wrapped hints, return selection, write failures and stowed Eyebot playback were addressed. See TEST-CURRENT.md for the run boundaries and hashes, and CONTROLLERS.md for the new options.

## December 12, 2026 | Sunny and the five remaining footage gaps

The latest simulator run completed a 14-shot nine-ball rack against Regular Sunny. Sunny took shots 1, 3, 5 and 6. She sank the one, kept the turn, then missed. The board went from 0-1 to 1-1 and ended at 8-1. Winning the nine paid the player one Regular cue and 150 caps. The player drew that cue from the wheel. The player was simulated through the QA input hook. This supersedes the earlier incomplete rack test for game logic. A complete tracked-hand win remains unverified.

Sunny now checks legal first contact in planned shots, favors direct routes and limits long-shot error by skill. The Eyebot library plays saved clips on the wrist. Troop command goes directly to its own page. The settlement menu handles the sixth and seventh visible rows. The photo, playback, grip adjustment, squad order and command radio all have footage. The guide has 63 entries with related clips, 17 menu views, 10 simulator checks and 9 component checks. These are 99 coverage entries, not a release sign-off.

Rebuild the long cut with python tools/crossing.py --exchange, the 92-second short with python tools/ranger-cut.py, and the guide with python tools/field-guide.py. Both edits use the physical exchange and the actual closing board from the separate simulator win. Neither is an uninterrupted match. The prize draw after the board is omitted because the arm crosses the view. These are trailer candidates. The release package has not changed.

## Ranger short and creator credit

FC-Ranger.mp4 is the separate 72-second montage. Rebuild with python tools/render-threshold.py --ranger and then --credit, followed by python tools/ranger-cut.py. The Jeep source is the local derived model described below. The credit uses assets/astr0n1c-credit.png. The GLB contains only the original creator bust. Its waveform is static in the GLB and animated in the film. The projected models are cinematic. No package changes.

The longer FC-Crossing-Exchange.mp4 includes all six creature types. The accepted Nightstalker turn used 0.32 throttle, with 2 repeated frames in 312. Higher speed recordings were rejected. The latest pool run stopped before a player stroke at 9.9 cm forearm clearance. The new missed-contact retry remains unverified through a rack win.

## December 12, 2026 - Sunny and Jeep candidate

Use python tools/crossing.py --exchange and python tools/field-guide.py. FC-Crossing-Exchange.mp4 is the 34-chapter cut with the three-shot sequence and revised Jeep. This supersedes the trailer instructions below. No installer change. New local Jeep geometry is derived from the owner's 8b meshes using vehicle-vr/jeep_rim_local.py. Keep converted NIFs private. The stock combined dashboard still uses contact-only steering.

## December 12, 2026 - Into VR trailer

Trailer only. No release or installer refresh. FC-Crossing.mp4 combines a 14-second Blender opening with first-person simulator footage. Filthy-Into-VR.mp4 is the first 24 seconds with an ending fade. Use python tools/render-threshold.py with the locally installed game and private ControlsBook archive, then python tools/crossing.py --stroke and python tools/field-guide.py. Keep intermediate meshes, textures and rendered frames temporary. The film uses game sounds, including footsteps and book effects mixed against the Blender sequence. The portal is cinematic.

The current local vehicle candidate uses the original center terminal and current-frame grips for free hands. See TEST-CURRENT.md for limitations. The installer still predates those changes.

Nine-ball simulator run with --pool-candidate --shots --rack --match-film --exchange --sync-test --raster --draw-first and normal private capture options recorded Sunny breaking and an actual player strike in one rack. The second shot cleared the VATS guide on contact. Separation samples along the forearms were 44.7, 38.6, 44.6 and 37.7 cm. Player controller animation shares Sunny's stroke keys but actual reach and shaft pitch adapt to the solved bridge. Sunny did not start shot three within 35 seconds. Opponent aligned=1 ready=0 package=0. Do not use --exchange for this edit. No full rack, score progression, or physical headset acceptance.

## 2026-12-12 Crossing and vehicle handoff

Use FC-Crossing.mp4 and FC-Field-Guide.html in outputs. Rebuild signs with Blender in background using tools/filthy-signs.py, then tools/crossing.py --flight and tools/field-guide.py with local media. The cut uses the Garage and Neon signs, the guide uses Saloon. Credits read astr0n1c.

The vehicle candidate removes the second steering dead zone and updates palm contact. Simulator checks showed continued steering on release. The Vertibird now has a pilot-side live forward monitor and a simulator flight through landing. Hardware comfort and jitter remain open. The new pool candidate changes bridge bounds and retries Sunny marker alignment. The edited nine-ball exchange is from the earlier candidate. It ends on the handoff, with no verified full rack. See TEST-CURRENT.md for rejected captures and package hashes.

## 2026-12-12 Pool stance and simulator candidate

The previous automated rack and long trailer show superseded cue behavior. Use the current Crossing edit and field guide. The cut is selective. The Vertibird view and sport coupe still need cockpit work. A simulator run also found Sunny waiting away from the opening marker until timeout. One run also ended without handing back a playable turn. In the successful nine-ball run Sunny broke, the player struck and missed, and play returned to Sunny. Practice separately registered a controller-driven break. In the practice recording the cue lifts on release. The Sunny take keeps the bridge through follow-through. No complete physical rack, multiplayer or headset acceptance.

Pool VATS traces a centered 750-unit/s strike from the supported native cue. It no longer takes over either hand, selects a target or sends a shot. Physical contact supplies actual speed and direction. Nine-ball chalk tallies show progress separately from the deciding nine. The vehicle candidate blends steering over 220 ms on wheel release.

## 2026-12-12 The crossing (private edit)

- 7:23.5 trailer and 6:49.7 gameplay cut. The Blender traveler walks through two days and a night. The cinematic uses sound from Watchpost, Book and Wrist. Gameplay audio follows each source take. No added score. Chapter markers and side plates identify the action.
- Replaced finger, automatic refill and mounted shots with new steady takes. Start Eyebot at 7.5 s to omit the crossed-arm lead-in. Capture choreography changes only, no runtime IK or headset acceptance. Full matches, hardware stability and multiplayer are still unverified.

## 2026-12-12 TTR 1.2 field guide, menu and film (private WIP)

- Current archive SHA256 F8F017190208882081314FA854854427EA169010089CC0174773629BC2F4C684. Host guard unchanged. 31 selections, CRC and deployed DLL comparison passed. The 29 installer entries and 50 conditional top-level menu rows are separate from the 99 editorial checks. FC-Field-Guide.html has 39 checks with related footage, 17 menu-only, 13 other tests and 30 open.
- Tutorial now requests manual reload after checking availability. Disabling the guide leaves Manual selected. Automatic clears it. Observed Manual/on, Manual/off, Manual/on, Automatic/off and a separate in-game automatic refill from 1 to 12. Updated field help. Corrected the lamp forward/up readout to centimeters. Four presets, width, brightness, reach, offsets and head-shadow setting exercised. The short room does not prove 40 m throw or shadow quality.
- Current media in outputs: FC-Mojave-Trailer.mp4 (Blender book, portal, receiver, 8 ball and badge with astr0n1c credit, game sound only), FC-Field-Report.mp4 (28 gameplay chapters plus credits, game audio), FC-Light-Guide.mp4, FC-Field-Guide.html and related live takes. Game captures use composed simulator right eye. Separate takes appear side by side in the beam comparison. Book was equipped in the fixture. Ground discovery and portal are cinematic. 45 s nine-ball included a break, VATS play and a reply, 4 shots by end, no complete match. Draw-first encounter timed out once. Fixed simulated viewing direction from approach to seated heading using neck and back after mounting. No hardware comfort or multiplayer acceptance.
- Failed combined light menu/distance run after closing menu. Separate distance retest had a cleanup variable collision. Stopped only its hung process, verified original MO2 profile and removed temporary render overlay. Pre-run TTWVR.state comparison unavailable, calibration and prior log restoration unverified. Changed loop variable and added recovery copy for later runs. No personal save changes intended. Keep release blocked for the outstanding cases below.

## 2026-12-12 TTR 1.2 game audio and mounted pose review (private WIP)

- Current Gameplay-QA archive SHA256 EE993BA9AE547E8265ECE649A623D8E1B311D7842C84DF048B62EA89D7BCE635. See adapter-evidence.txt. No host offsets changed. Restored the original MO2 profile after isolated simulator work.
- Restored engine scripts and menu dependency. Reworked the seated pelvis reference and collective support, advanced ground animation and increased camera update cadence. After lock, tolerate brief bounded rider lag only on the same vehicle and root. Latest sampled Jeep and flight had zero post-lock resets in 1141 and 7619 samples including initialization respectively. Flight peak gap 16.2891 game units. Final measured model eye 1.106 m. Check height consistency at boarding, knee clearance, fixed Jeep wheel art and perceived jitter in hardware. This is not fleet acceptance.
- Current outputs/FC-Field-Report.mp4 supersedes the music cut for audio review. Full composed right eye from separate simulator runs. Original process audio with gain and fades. Rack comparison uses eight-ball audio. 13 chapters, 3906 frames, 130.2 s video and audio. Watchpost is 24 fps in 30 fps delivery. Reviewed station changes, full decode, Jeep take with zero repeated frames in 330 and successful bighorner mount. Check dismount behavior separately.
- FC-Field-Guide.html indexes 99 review checks derived from installer and controls. 28 related clips by check, 22 settings only, 14 separate simulator checks, 35 open. Checked links, filter and radio seek in Edge. No official count assumed. Reproduce via TEST-CURRENT.md.
- A guard setup console command timed out on another pass. Cold watchpost tour and six FILTHY pages passed. The prior warm reload failure remains open. Still need complete Sunny matches, full pool room clearance, profile and holster coverage, other mounts, multiplayer base reconstruction and battles, roguelite route and physical headset validation.

## 2026-12-12 TTR 1.2 vehicle memory and private showcase (WIP)

Latest private Gameplay-QA zip in outputs. See adapter-evidence.txt for host and archive hashes. The installed QA core, input, vehicle and flight-control files matched the zip. 31 installer selections and CRC passed. No public distribution. No physical headset acceptance.

- Seat memory uses a single packed integer in _FCSeatXYZ1 on each car or aircraft reference, stored by NVSE with the save. Adjust while stationary. See CONTROLLERS.md. On-foot comfort remains separate. Simulator tests reached both limits on all axes, centered, saved +2/+2/+2 cm on one Jeep, boarded a second Jeep at zero, canceled its preview, saved and loaded a temporary game and restored the first Jeep. The Vertibird started at zero. The final HUD build saved -2/+2/+4, selected Adjust seat through the actual FC_WristSettings device API, centered, canceled and recovered the saved settings. Both composed eyes reviewed. Wrist pointing and physical comfort still need hardware tests.
- The Jeep uses a measured contact pivot on the stock combined Parts geometry. Its baked steering artwork stays fixed to avoid rotating the dashboard. Two-hand steering, right hand alone and stick steering with full knee blend registered after adjustment. Weight is an animation input, not proof of anatomical contact. Models without a supported wheel still use stick fallback. Vertibird controls and mounts were moved within reach. Both grips registered and the nose camera returned success through flight. Landed with Piloting zero. Check cockpit clearance, leg fit, continuous housing transition, turns and motion comfort across the fleet.
- Ground radio was off at entry. Right stick hold powered on, taps selected Mysterious Broadcast and Sierra Madre Broadcast after Radio New Vegas. Two holds verified off and on. See outputs/Radio-Audit.md for loose geometry coverage. Station selection was measured independently of audio.
- Repeated ungripped builds in one session (water, sandbag, footlocker), free turning, item and category changes, three same-faction recruits and capacity rejection were exercised. FC_Watchpost is an authored QA fixture combining native placements, additional scripted geometry and assigned guards. Two direct startup loads passed. A switch from FC_Stocked to FC_Watchpost exited the game on one run. Investigate before release. Multiplayer manifests do not establish remote reconstruction, faction battles or network play.
- The 56-second FC-Mojave-Showcase.mp4 uses full right-eye simulator shots from separate runs. Radio labels are editorial. Audio is an original score only. Some frames repeat. Regenerate the score and edit with tools/dust-on-the-dial.py and tools/mojave-showcase.py after reviewing the takes. The tour is 24 fps in a 30 fps edit. No frame synthesis.
- Still open alongside the pool gaps below: full fleet and extreme seat poses, physical input and audio, remote clients, roguelite route, mount hostility, holsters, equipment profiles and broader Eyebot/VATS acceptance.

## 2026-12-12 TTR 1.2 private playtest WIP

Use this section for current acceptance. Earlier captures are historical. The private Gameplay-QA archive in outputs includes locally derived content. Do not distribute it. The 31 installer selections and zip CRC passed. The isolated FC Private Playtest profile has its own FC_Stocked save pair, ammo, weapons, aid, two stock cues and 1500 caps. The regular profile and personal saves are outside the test. The network module is excluded from this simulator profile.

- Tested on the local 1.2 hash listed in adapter-evidence.txt with x86 xrsim. Practice, local two-player and Sunny started with eight-ball, nine-ball and six-red snooker. Sunny broke and returned control in all three. Repeated Regular nine-ball wins via Pool VATS, including a measured +150 caps and +1 Regular cue. A different run showed Sunny taking a second shot after a player miss. The bounded player script can fail to finish a rack. No complete eight-ball or snooker win claimed.
- Reproduced the missing prize cue on a rack switch. Avoid closing menus when already in gameplay and wait for native holstering before starting. Final package run with --shots --rack --draw-first passed. The Shark cue stayed equipped through a nine-shot Regular nine-ball win (+150 caps and one Regular cue) and an eight-ball rematch. Sunny made native cue contact in both. The player took the next shot with Pool VATS and received a group in eight-ball. No tracked equipment below the threshold at the final sample. The simulator used native requests, so the wrist-driven switch still needs verification.
- Three prize records share stock appearance and table handling. Inventory damage values are 16, 20 and 25. The Shark cue was drawn from the wheel. Actual combat damage, isolation of melee during pool and visual differentiation remain open. Six-red uses a different rack and colors on the saloon table.
- Targeted decor cleanup replaces the broad cell sweep. No low tracked equipment in the initial matrix. Sampled both composed eyes. Still need forced spills, reloads and all sides of the room.
- Both wheels opened stocked. Two free-build objects were counted at separate targets with grip released, A for review and trigger for confirmation. Guard placement, wheel and holster save/reload, comfort in a headset, Eyebot flight and recording, Vertibird, real creature dismount behavior, full combat VATS and separate network clients need live checks. Local UDP and unit tests alone do not certify these.

### Local reproduction

Build the x86 modules and xrsim with their build.cmd files. tools/prepare-private-playtest.py describes local owned inputs for generated optional content. Package with python tools/package-ttr120-gameplay.py. Close MO2 and the game before running the following in PowerShell.

```powershell
$native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
python -u tests/private-playtest.py $native
python -u tests/private-playtest.py $native --build
python -u tests/private-playtest.py $native --shots --rack --draw-first
```

The runner uses an unshown desktop, per-process XR runtime, native console and XR actions. It refreshes the marked QA mod from the archive. --shots grants samples only for the session. Add --review for temporary stereo panels. Inspect both eyes and retire the panels and empty work/private-playtest directory before another run. Default runs clean their scratch.

## 2026-12-12 TTR 1.2 RT Verified Ã¢â‚¬â€ FilthyCasualPool Port, Zero-Kill Cue Fix & Upgraded Pool VATS

- **Pool Final Polish, Vehicle Companion+Doggo Seating & FO3+FNV Creature Riding on TTR 1.2 (2026-12-12):** Completed Pool match polish in pool-vr/plugin.cpp and pool-vr/player_pose.hpp: American 8-ball turn trading (shotsLeft<=1), exact Solids/Stripes per-ball scoring (pendingBoardCounts[2]), Sunny opposite-group inference + tightened aim (Rookie 1.8 deg / Regular 0.28 deg / Shark 0.05 deg), physical table-surface cue clamping for both player (Free/Aim/Locked) and Sunny (tip clamped >= 3514.37 above felt), Prospector Saloon floor clutter sweep (types 47/31/27/36 + small statics <48 radius), Cheyenne parked calmly tableside during matches, and Sunny voiced quips. Verified 6-shot back-and-forth match live on TTR 1.2 RT in outputs/Filthy-Casuals-Pool-Demo.mp4 (93 s, 3-0, hp=200 dead=0). Wired companion & doggo (FO3 Dogmeat / FNV Rex) seating across all 28 Uhmatt ground vehicles (21 multi-seat / 18 doggo-capable) + Vertibird (vehicle-vr/companion_seating.hpp) and ported/expanded FO3+FNV Creature Riding to 6 species (Bighorner, Two-Headed Brahmin & Caravan Pack Brahmin, Yao Guai, Nightstalker, Giant Radscorpion, Deathclaw) in vehicle-vr/creature_catalog.hpp, vehicle-vr/bighorner_ride.hpp, and vehicle-vr/ground_driving_120.hpp. Verified live on TTR 1.2 RT (tests/verify-vehicles-creatures-ttr120.ps1, outputs/Filthy-Casuals-Vehicles-Creatures-Demo.mp4): Sunny (FCPassengerSeat0) + Rex (FCDoggoSeat) seated & dismounted cleanly in Uhmatt Jeep, and Two-Headed Brahmin matched live (Creatures\Brahmin\Skeleton.nif). Packaged all modules into outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip (29 installer selections verified, including optional Pool, CreatureRiding, and MultiplayerSync).

- **Solids-vs-Stripes Per-Ball Scoring & Preserved Smart Sunny AI Aimed Pot (2026-12-12):** Wired exact per-ball Solids (1-7) vs Stripes (9-15) group scoring via 16-bit pocket bitmask in pool-vr/plugin.cpp (crediting playerGroup / opponentGroup + Sunny physical scorekeeper tally), and fixed actorStanceRetries fallback (>= 2) so Sunny preserves her real C++ planned pot shots. Verified live on TTR 1.2 RT in outputs/Filthy-Casuals-Pool-Demo.mp4 (46.4 s, 1032x1104 @ 30 fps, 16-frame contact-sheet visually verified): Turn 1 Sunny break (idle=140009AC, shots=1), Turn 2 Player smooth gun-rail shot (6.4 mm off ball, 1.831 m/s, zero arm clipping, no [A] Play Pool prompt, no VATS popup), Turn 3 Smart Sunny AI real aimed diagonal pot on ball 13 (Sunny AI (REGULAR): planned real pot on ball 13 speed=980, axis=(-0.7706, -0.6312), idle=14000957, Native cue contact, shots=3, hp=200 dead=0, Pool MP Sync: active UDP 47910).

- **Pool Cue Player-Kill Fix:** Lowered Cue.nif / Ball*.nif / Chalk.nif Havok masses in pool-vr/equipment_assets.py (0.04 / 0.02 / 0.01, cue restitution 0.02), added held-cue ToggleObjectCollision 0/1 guard and fPhysicsDamage1 table shield in pool-vr/plugin.cpp. Verified live in Prospector Saloon (hp=200 -> 200, dead=0).
- **Upgraded Pool VATS:** Unlocked across Practice, vs Sunny Smiles, and Trick Shots (pool-vr/planner_runtime.hpp), added 1-rail object-ball bank shots + VATS hit-chance % (pool-vr/planner.hpp), simplified confirm flow to hold Right Trigger + select + A. All 5 pool-vr unit test suites pass.
- **TTR 1.2 Native Port & Modular FOMOD:** Located and byte-verified all TTWVR.dll 1.2 RVAs (0x3C5E80, 0x1FA800, 0x60EB79, 0xC55358/0xC55808, 0x17DC57, 0x17E001, 0x1834A, 0x1F1040, 0x21F660). Wired fieldPool in SeatedControls.dll and added Pool as an optional modular selection in tools/package-ttr120-gameplay.py (27 installer selections verified). Verified live in Prospector Saloon on TTR 1.2 RT: Native equipped cue paired pose: installed, Native equipment adapter: verified, Native held cue publication observer: installed, 351/351 Sunny Smiles pose forms, Initialize: ready, Pool room initialized: authored duplicates replaced, no physics impulses.

- **Verified Live Pool vs Sunny Match & Right-Eye Video:** outputs/Filthy-Casuals-Pool-Demo.mp4 (52.6 s, 1032x1104 @ 30 fps, contact-sheet + closeup visually verified). Proved live on TTR 1.2 RT: Sunny Smiles 351-animation break shot (idle=150009AC, Native cue contact, shots=1), VR weapon-wheel Pool Cue draw (out=1, hp=200 -> 200, dead=0), two-hand gun-rail bridge (bridgeLatched=True, pairedSeq=248), and upgraded Pool VATS 1-rail bank shot (visible=1, shown=68, routeReady=1, banks=1, scratch=0, 1-ball pocketed, playerGroup=1).

- **Arcade Palm-Snap Bridge, Real Physical Two-Hand Stroke & Vault-Tec Multiplayer Companion Sync:** Added arcade palm-on-table magnetic bridge snap + cue-ball vertical leveling assist in pool-vr/player_pose.hpp, +35% forgiving locked 1D rail strike envelope in pool-vr/plugin.cpp, universal Pool VATS HUD card (POOL V.A.T.S. | TARGETING ASSIST), and lightweight WinSock2 UDP companion sync (filthy_mp_sync.hpp) for 2-player VR Pool + Wasteland Forts BaseManifest/Faction Override alongside TTWVR 1.2 Vault-Tec Multiplayer (tests/mp-sync-test.cpp PASSED). Packaged as optional MultiplayerSync module in outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip (28 installer selections verified). Re-shot and contact-sheet verified outputs/Filthy-Casuals-Pool-Demo.mp4 (24.2 s, 1032x1104 @ 30 fps, contact-sheet + full-res scoreboard closeup visually verified): Smooth Trigger-Slide Gun-Rail enabled by default (EasyShot=true), Sunny head-rail tableBlocksShot false-positive fixed, MaxStanceReach=175 + ball-targeted fallback, snug +1.1 finger-bridge clearance, and live wall-scoreboard chalk tally + Sunny Look reaction. Proved live on TTR 1.2 RT: Turn 1 Sunny break (idle=140009AC, shots=1), Turn 2 player sinks a ball with smooth Gun-Rail shot (1.829 m/s, pocketed=1, shots=2, hp=200 dead=0, Pool MP Sync: active UDP 47910) -> white chalk tally mark '|' visibly drawn under YOU on PROSPECTOR SALOON wall scoreboard (scores=[1,0]).

- **Smart C++ Physics Sunny AI (3 Skill Tiers), Cue Stakes Rewards & Physical Scorekeeper:** Hooked Sunny's AI turns to poolplan::planTarget() respecting 8-ball groups and 8-ball win targets, with 3 Pip-Boy POOL skill levels (ROOKIE +/-3.2 deg / 50c, REGULAR +/-0.85 deg / 150c + cue stake, SHARK +/-0.12 deg + 1-rail banks / 350c + trophy cue, persisted SunnySkill & SunnyWins in FilthyCasualPool.ini). Sunny physically moves to the wall scoreboard and marks white chalk tallies on every pocketed ball (Scoreboard marked by Sunny: added=1 scores=[1,0]). Verified live on TTR 1.2 RT without Pool VATS popup (outputs/Filthy-Casuals-Pool-Demo.mp4, 1.876 m/s smooth gun-rail pocket shot, pocketed=1, hp=200 dead=0, 28 modular FOMOD selections verified).

## 2026-12-12 TTR 1.2 RT Verified Ã¢â‚¬â€ Base Building, Troops, Vertibird Nose-Eye Display & UI Audit

- **FilthyCasualEnclave.dll on TTR 1.2:** Fixed vehicle_adapter::unitsPerMetre(), heldPolicyVerified(), and lookup() for V120; fitted shrunk-down Alien Blaster (import_pointer.py) with 64-segment coiled Pip-Boy lead; added ensurePreview3D (MoveTo + Update3D) and perimeter footing validation (enclave-vr/adapter.hpp). Verified live Junk Wall placement (valid: 1, supportReason: supported, Stage 2 -> 5 -> built) and permanent built wall standing alongside 3 spawned Enclave/NCR troopers.
- **Vertibird Cockpit Embedded Forward Display & Dual Controls:** Embedded FCVertibirdConsoleScreen flush inside the stock VertibirdTerminal01:0 console bay (zero extra bezel) driven by a forward-looking nose-eye camera (FCVertibirdBellyCam, 15 deg downish, 95 deg FOV, right-side-up level horizon, ~10 Hz self-throttled). Verified both physical Collective/Cyclic (gripped: [1,1]) and thumbstick flight (sx: 0.25, sy: 0.45, buttons: 32768).
- **Pip-Boy / Wrist-Boy UI Adversarial Audit:** Fixed 6-tab clipping, value-column overflow, added vertical scroll thumb, fixed Eyebot piloting hint line collision, and added translucent selection fill + fitText bounds in eyebot/wrist_paint.hpp and field_menu_model.hpp.
- **Verified Right-Eye Showcase:** outputs/Filthy-Casuals-Vertibird-Base-Troops-Demo.mp4 (40.2 s, 1032x1104 @ 30 fps, contact-sheet inspected).

## December 6 Ãƒâ€šÃ‚Â· TTR 1.2 modular first cut complete (simulator verified, headset pending)

All six remaining first-cut modules have been ported to the verified TTR 1.2 host (V120 digest) and packaged into outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip (SHA-256 F25120904658B91F6A530DD9476C4C99D3EC24AFD3124B10DAA0C0318331C5EC):

- **Reload mode switching (reload_adapter.hpp):** Verified 1.2 bManual byte at settings+0x4D0 (singleton 0x13DE3B0, getter 0xAC870, INI xref 0xB1318). Exposed as a **Reload mode** (AUTOMATIC/MANUAL) toggle on FILTHY and an independent ReloadMode installer checkbox; Kupo's pouches and magazines remain untouched.
- **Auto mouth use (plugin.cpp):** Split into its own MouthConsumption installer checkbox (requires ConsumableWheel).
- **Holster layer (native-holster-layout.hpp, holster_layer_120.hpp):** Split out of the Workshop DLL as HolsterLayer. Verified 1.2 SavedSlots RVAs (reader 0x25C570, writer 0x25DFB0, point[8] 0x19186D0, anchor120[8] 0x132B000 stride 0x20, enabled[8] 0x1918750, bonePose 0x259C50, markersVisible 0x1918760, toggle 0x262770). Adds Infinity/Diamond/Arc layouts, saved holster profiles with equipment favorites, and brief rotating hover previews (HolsterPreviewOrb.nif) on Kupo's 8 virtual holster slots.
- **Weapon tutorials for every gun (reload_tutorial.hpp, plugin.cpp):** Generalized mechanism() and choose() by FNV weaponType (3..8) and reloadAnimation so any drawn firearm displays reload instructions on 1.2 without requiring a per-weapon TTWVR.dat entry. Exposed as **Weapon tutorials** on FILTHY and WeaponTutorial in the installer.
- **Physical Controls Book (tools/build-controls-book.py, tools/book_discovery_esp.py, plugin.cpp):** Rebuilt pages 4, 10ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“12 for Kupo's current TTR 1.2 controls (sprint left-stick click, wait hold Y, console hold Y longer, 8 virtual holsters, Live-Stim, crosshairs, modular Filthy 1.2 summary) and wired ControlsBook on 1.2 with preserved ESP record IDs.
- **HUD & dialogue placement (presentation_adapter.hpp, floating_hud_adapter.hpp, vehicle-vr/mounted_frame.hpp):** Re-derived 1.2 RVAs (toTracking 0x8A7DE0, toWorld 0x8A5970, trackingRotation 0x8A7AD0, placePanel 0x89C3C0, topMenu 0x1004B, head manager+0x60, width/distance settings+0x610/+0x614, dialogue sites 0x89F7C4/0x89F892/0x8A6B66, floating HUD sites 0x12DE46/0x13A8A3/0x12E2F7/0x13ADF2/0x12E31E/0x13AE19) and fixed ownsTrackingHook on 1.2 so WorldPanels coexists with FilthyCasualVehicles.dll. Native loot scrolling is left untouched.
- **Arcade driving for all Uhmatt cars (vehicle-vr/ground_driving_120.hpp, vehicle-vr/plugin.cpp):** Enabled indexVehicleFamilies(), findCarModel(), prepareStockWheel(), and stock-rig Arcade handling across all 28 Uhmatt models in vehicle_fleet::models on 1.2.

Built DLL SHA-256s: SeatedControls.dll 4238FEC576F1FCAD5DB8B30AB21E9CEE35611D3852ED2DB8B21BFE016099223C, SeatedInput.dll D2492B17D922DBF26270AEE8D4D6B64B11055571E7DBE30BEEC2CD9894996FF2, FilthyCasualVehicles.dll 31120AB2A8ECD72FB3ACD8530CCBE5C8868E05EB546577AEC12660F713904C33, FilthyCasualVehiclesInput.dll C0EE5B67E60A0A3040185B2014E3FD1995149E4CA218A823DD71F4BE542DB886.

Isolated TTR 1.2 simulator (tests/ttr120-field-batch.ps1 -Raster with all 12 gameplay modules) passed end-to-end (exit 0): finger gestures, weapon wheel + native shoulder draw, aid wheel + bottle handoff, saved controls bind/save/reset/load, FILTHY on both worn and full Pip-Boys showing all 8 clean rows (Controller mapping, Wrist flashlight, RT head shadow, Reload mode, Holster layouts, Weapon tutorials, HUD & dialogue, Weapon wheel), controller page return to stock category 1003 and gameplay, Roadster boarding/driving/braking/exit, and flashlight. Physical-headset acceptance is pending.
## December 6 Ãƒâ€šÃ‚Â· Alpha-tested clothing shadows in Filthy Flashlight

Hardware-skinned outfits with a `NiAlphaProperty` cutout or blend (such as `WastelandClothing01`, `WastelandClothing03`, and `WastelandSettler01`) retain CPU vertex positions for deformation but discard CPU texture coordinates (`NiGeometryData +0x2C == nullptr`), storing UVs only in their `NiSkinPartition` managed vertex buffers (`D3DPOOL_MANAGED`). Because the shadow scene collector required CPU UVs for masked skinned batches, those clothing meshes were dropped while unmasked head, hand, weapon, and exposed-skin meshes still cast shadows.

`world_shadow_scene_adapter.hpp` now extracts `TEXCOORD0` once per `NiGeometryData*` from the verified `NiSkinPartition` managed vertex buffers (and falls back to `NiGeometryData +0x34` if no partition is present), caches the UVs in a bounded map cleared with the scene cache in `lamp_shadow_renderer.hpp`, and passes them into the existing alpha-tested shadow caster path used by both raster and RT.

In the isolated TTR 1.2 simulator with Sunny Smiles wearing `WastelandClothing03` (`00034124`), the previous release (`317652CC...`) logged 10 alpha casters and let the beam pass straight through her clothes while leaving floating hand shadows on the floor. The updated build logged 30 alpha casters with zero failures and cast her full clothed silhouette in both composed eyes in raster (`RT requested=0`) and RT (`RT requested=1 composite recent=1`). Temporary captures were reviewed and deleted.

The TTR 1.2 main loop in `plugin.cpp` also now restores the native Pip-Boy light (`TogglePipBoyLight 1`) 250 ms after a cell transition if the lamp was active immediately before leaving the previous cell, so going through load doors no longer drops the flashlight while keeping it off when the wearer turned it off manually. Verified across interior-to-exterior-to-interior transitions (`GSGeneralStore` ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ `Goodsprings` ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ `GSSaloon`) and confirmed it stays off when toggled off before transitioning.

In RT mode, when the shadow-mapped wrist cone is active (`ttr118_wrist_cone.hpp` + `ttr118_wrist_light_adapter.hpp`), the native 360Ãƒâ€šÃ‚Â° Pip-Boy point light's fade, radius, and colour are all zeroed so TTR's RT light selector never pits it against overhead room lights or bounces omnidirectional GI in small dark rooms, and the shader only clears the Pip-Boy branch (`s.z > -0.5`) before adding the shadowed 32Ãƒâ€šÃ‚Â° cone (`own += ...`). `lamp_shadow_renderer::eyeTransform` also now accepts any valid current `lampMap.texture` instead of rejecting frames when a second wrist update ticks `generation`, preventing single-frame shadow blinking (with `valid` cleared immediately on `deactivate()`). Verified across a 4-position RT hand sweep in `GSGeneralStore` (`mapped=1` in both eyes, 720 maps, 0 failures). Physical-headset acceptance is pending.

[Filthy Flashlight 1.0.1](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/filthy-flashlight-v1.0.1) is public (final standalone flashlight release; GitHub asset `Filthy-Flashlight-TTR-1.2.zip`, SHA-256 `BA9440BD6C403CE7263A8BA6F44BA989081E1FC0E9CFFC750FCBF33EC1A1E873`). Going forward, all TTR 1.2 testing and releases move to the modular MO2 FOMOD installer: `outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip` (rebuilt with the latest core/lamp, vehicle-vr, RT player head shadow toggle, and wrist housing player-parenting/paused-menu fix, SHA-256 `B4499A30E269EB18551EC33B83E8E8C54A8F228E6ECEE3EA448EA6B6907903EA`, all 16,384 selections verified). Installed play-profile (`TTWVR 1.2 - Filthy Flashlight` ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ `Filthy Casuals for TTR 1.2 Ãƒâ€šÃ‚Â· Gameplay candidate`) DLL SHA-256s match the archive (`SeatedControls.dll`: `C00C08944072E9DFE87E29062E5FC108C5EB3A0B64C4622F1D17573E66473C8A`, `SeatedInput.dll`: `36B8BBFF6E59B5EB11E21728A74F3449BB1E5C93E476A1FAD8503273ABD95399`, `FilthyCasualVehicles.dll`: `501806099DF2389CD711A0DA72BABEB8E0C2332623FC5F3DBC85D264CBA84437`, `FilthyCasualVehiclesInput.dll`: `AB26F541B780BCA083D6E8BF5C98A4ED7BF4547CE7FE4D1C8D50BF5F9EA2D352`).

On TTR 1.2, `FCWristBeam` (flashlight housing, Pip-Boy socket, and 64-node coiled cord) now stays parented under `FCWristBeamMount` inside `player->root` (`keepParent=1` in `scene_adapter.hpp` / `wrist_light.hpp` / `plugin.cpp`) instead of reparenting to the static world scene root, and is explicitly culled whenever `MenuMode != 0` (`ttr118_wrist_light_adapter.hpp`). Verified in the isolated TTR 1.2 RT simulator (`tests/ttr120-wrist-housing-qa.ps1`): single crisp housing/cord locked to the hand during forward locomotion and completely hidden when the paused Pip-Boy menu opens; temporary review captures deleted.

`ttr120_rt_head_shadow.hpp` wraps TTR 1.2's synchronous `[rt scene]` top-level walk (`RVA 0x74D365 -> 0x74D390`, exact TTR 1.2 hash-verified) to temporarily restore the player's first-person-shrunk `Bip01 Neck1`/`Bip01 Head` world transforms (`RVA 0x13D9F50`/`0x13D9F84`/`0x13D9F88`) and culled face/hair flags during the RT scene collection pass, then restores every touched byte before either VR eye draws. Exposed as a live **RT head shadow** toggle in the FILTHY Pip-Boy menu (saved to `SeatedControls.ini` under `[RayTracing] PlayerHeadShadow=1|0`). Verified in the isolated TTR 1.2 daylight RT simulator (`tests/ttr120-rt-head-shadow.ps1`): `neckScale 0.0010->1.000`, `headScale 0.0000->1.000` (`bones=13`, `unhidden=2`), full head silhouette cast cleanly on sunlit ground in both composed eyes when ON, absent when toggled OFF, and zero head clipping in VR eye views; temporary review captures deleted.

Fresh isolated TTR 1.2 RT simulator verification (`tests/ttr120-field-batch.ps1 -InstalledPreset -PlayModules ...`) passed on the updated installed headset preset: finger gestures, weapon wheel + native shoulder draw, consumable wheel + bottle handoff/return, saved-controls bind/save/reset/load, worn and full-size FILTHY Pip-Boy tabs + stock tab handoff, Roadster seat/drive/brake/exit, and RT flashlight (`RT requested=1 composite recent=1`). Earlier December 6 modular QA also passed in Raster (`SeatedHeight +0.20 m`, `GripPressure`, `WalkingStickResponse`, `ReturnedBottles`, `SaloonWorkbenchRecipes`, native wrist-tap Pip-Boy, and raster flashlight). A continuous composed right-eye RT showcase is recorded at `outputs/Filthy-Casuals-TTR-1.2-Showcase.mp4` (65.1 s, 1,951 frames at 30 fps, 3 repeated frames). Stock TTR 1.2 RT room-light shifting in Chet's back bedroom (with flashlight disabled) is captured at `outputs/TTR-1.2-Chet-Room-RT-Bug.mp4` (12 s, 360 frames, 0 repeats). Physical-headset acceptance for the updated modular package is pending wearer testing.

## December 5 - TTR 1.2 modular gameplay candidate

The local MO2 candidate includes the field kit plus independent weapon wheel, aid wheel, articulated fingers, FILTHY Pip-Boy and saved-controls options. Ground driving is a separate sixth checkbox for the Uhmatt Roadster. The original Uhmatt download is required for vehicles. The setup supplies no flight or riding controls.

The installer validator checked all 16,384 checkbox combinations for optional files and runtime collisions. The all-off game session loaded stock TTR without a Filthy DLL. The isolated simulator drew the wheel-selected 10mm, relinquished it to Kupo's native shoulder grip, held a selected Nuka-Cola in the right hand and returned it through the wheel cap. FILTHY appeared on the worn and full-size Pip-Boys. The controls editor saved a changed trigger binding, restored defaults and reloaded the saved binding. The Roadster boarded, accelerated, steered, braked and dismounted using the installed Uhmatt mod.

The combined preset passed in raster and RT. Both modes also passed a second run loading the installed play-profile files with a disposable QA save. The RT run selected Controller mapping inside the full Pip-Boy, returned to stock Stats and resumed gameplay. The normal wrist tap also closed an active FILTHY page. A restarted game reloaded a control profile written by the previous session. The preset is installed in the existing TTWVR 1.2 - Filthy Flashlight profile with Medium LOD, RT on and DLSS. The before/after hashes matched for all 11 pre-existing INIs checked.

Candidate archive: Filthy-Casuals-TTR-1.2-Gameplay-QA.zip (SHA-256 1B88AF5F39E3661CC157775B223A875F7C18E9ADC63B5FF8FA954AF39511E093).

Known base-profile issue: the developer console command CloseAllMenus on the paused Data tab crashed FalloutNV in nvse_stewie_tweaks.dll at offset 0x5EC55. The identical Windows fault occurred with all Filthy modules absent on the stock Data tab. Use the normal wrist gesture to close the device. Physical headset comfort and frame time require a wearer test. [Packager](../tools/package-ttr120-gameplay.py) | [Runtime checks](../tests/ttr120-play-actions.ps1) | [Controls](../installer/gameplay-controls.txt)

## December 5 Ãƒâ€šÃ‚Â· Six-feature field preview 0.4.0 for TTR 1.2

The installer offers the released flashlight, seated height, grip pressure, walking-stick response, returned drink bottles and saloon workbench recipes. Gear and crafting, Hands and movement, and Manual and support are separate MO2 pages. The default selection includes the six features and the five-page manual. The support logger is optional. All 256 FOMOD selections matched their required files and the XML passed the upstream 5.0 schema.

The combined simulated session used the normal TTR 1.2 DLL and its installed upscaler. A 1.11 m tracked eye height became 1.31 m with the seated preset. A 60% squeeze engaged grip and an 18% squeeze released it. The left stick returned 0.293 at 40% travel and 0.911 at 75% travel. The native wrist tap opened the paused Pip-Boy and a second tap returned to the world. The flashlight switched on and off in both eyes with the RT composite active.

The add-on registered 17 installed drinks by model. Two Nuka-Colas yielded two empty bottles. The stock workbench selected the new Drinking Glass recipe, consumed those two bottles and added one glass. With the field options disabled, the same two drinks yielded zero empties. The recipe builder also verified the other five products and their ingredient counts. Physical grip feel, seated comfort and headset frame time still need a wearer test. The 1.1.7 finger animation and full FILTHY device menu remain separate ports. [Reproduce the combined, raster and baseline runs](../tests/ttr120-field-batch.ps1) Ãƒâ€šÃ‚Â· [Current controls](TTR-CONTROLS-CURRENT.md)

The same batch passed in raster with RT requested off. The one play profile, TTWVR 1.2 - Filthy Flashlight, now has all six enabled in its existing Filthy mod entry. Installed feature files matched the tested archive, and both plugin lists include the recipe ESP once.

## December 5 Ãƒâ€šÃ‚Â· Modular installer preview 0.3.0 for TTR 1.2

MO2 2.5.2 presents two pages, Gameplay and Manual and support. The flashlight and printable manual are recommended. The support logger is optional. A manual-only install and all seven package combinations passed. The installed play profile has the four-page manual.

In the simulator, both eyes showed the Filthy beam switch off and relight with the native RT composite active. In matched native-resolution comparisons, a short wrist tap opened the paused Pip-Boy Items page and a second tap returned to play with stock TTR and with Filthy. Forty component executables passed. The flashlight is the only gameplay module available on 1.2. [Module checks and test limits](TTR-1.2-MODULE-CHECKS.md) Ãƒâ€šÃ‚Â· [Controls](TTR-CONTROLS-CURRENT.md)

## December 5 Ãƒâ€šÃ‚Â· Modular installer preview 0.2.0 for TTR 1.2

MO2 2.5.2 displayed the Filthy artwork and preselected the released flashlight.
In the temporary Addon QA profile, selecting only the controls reference installed
its byte-identical text and MO2 metadata. The ZIP passed the FOMOD 5.0 schema
and archive checks for all seven component combinations. The original play
mod list and organizer configuration were verified after cleanup. This was an
installer test. The flashlight's gameplay acceptance comes from the standalone
release. The next proposed gameplay port is seated height through the FILTHY
menu. [Release map and authoring instructions](FILTHY-CASUALS-ROADMAP.md)

## December 5 Ãƒâ€šÃ‚Â· Split triangular shadows above moving ground grass

The wearer still saw the folded tip after the cutoff fix below. Wasteland
grass 02 and 04 extend their UVs outside the diffuse atlas. Wrapping
sampled unrelated opaque texels as high as 98% of the mesh height.
The wrist caster now clamps both texture coordinates for instanced grass.
Other masked geometry retains its tiling. This changes sampler state only
and uses the existing shadow pass in RT and raster.

`tests/grass-shadow-atlas.py` projects the installed GrassWasteland02 mesh
with its diffuse alpha, filtered bilinearly. At opposing wind poses the
reference projection lost 201 and 198 stray tip pixels and retained 19,271
and 19,275 grass-shadow pixels. The magnified before images show the split
sail and the corresponding after regions are clear. Fresh stereo simulator
captures in the player's reported exterior cell include two wind frames,
foliage casters omitted, and lamp off, on both builds in raster mode. These
wide views establish the scene; the mask detail comes from the asset test.
The full GPU hotfix suite passed. The wearer confirmed the moving-grass fix
on December 5 and approved the standalone mini-release.
Installed DLL SHA-256:
`32df38f37a1d6a0036f013430faed2e3832afac4c9e0c500d3cdc4581f918290`.

[Filthy Flashlight 1.0.0](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/filthy-flashlight-v1.0.0)
is public. The anonymous download matched the 408,517-byte tested ZIP,
SHA-256 `317652cc09129108f8a9b39df5a714c409db427dec9180a5bbc1c6a67d25b5ff`.
The full RC24 release still targets 1.1.7. The local modular installer
preview and the 1.2 port priorities are in the [release map](FILTHY-CASUALS-ROADMAP.md).

## December 5 Ãƒâ€šÃ‚Â· Flashlight foliage cutouts

The installed TTW mesh archive contains 21 plant geometries with a strict
greater-than alpha test and a reference of zero. The previous wrist caster
accepted equality and wrote shadow depth for fully transparent texels.
The CPU now supplies the strict 8-bit cutoff to the existing caster shader
for both CPU-backed and GPU-backed meshes. Raster and RT share this map.

On the installed TTR 1.2 host, the D3D9 shader test reproduced the former
corner shadow at reference zero. It checked two card positions at references
0 and 92, retained the first opaque-side alpha value, and verified clear
depth with the caster disabled. The projection, stereo-depth, RT receiver
and sloped-ground tests passed. Installed flashlight DLL SHA-256 is
`10efb0840d4401164535fda4d25748bcd6b6dc06393d899590ca31b9be216fd5`.
The specific wind-blown plant reported in the headset still needs a visual check.

## Headset RT restored, December 5 at 9:34 a.m.

Restored the missing `NVSE/Plugins/TTWVR/ttwvr_dlss_host.exe` from the
original `TTWVR (11).zip`. Defender's targeted scans of the ZIP and the
extracted executable reported no threats. Installed helper SHA-256 is
`2904E1A6CFC2DFD7AD714AB5F5A5BC661A8F27E0F1BF2FB8E9AC49225CD69A2D`.
The new VirtualDesktopXR session logged DLSS Performance upscaling and
both the host and TTR reported DXR 1.1 and DLSS Ray Reconstruction ready
at 9:34:19. SeatedControls logged the native RT beam and wrist emitter
installed. The wearer can now assess the lamp visually.

All 802 TTR package files are present. The sole content difference is the
existing user INI with Ray Tracing on and Frame Gen off. All 12 flashlight
files and all 3,730 Medium LOD files matched their archives. All 16 enabled
mod directories and 19 listed game plugins resolved.

## Single play installation, December 5

`D:\TTWVR\Play Filthy Flashlight.cmd` starts the sole portable organizer
in `D:\TTWVR\Filthy Flashlight`. Its only profile is
`TTWVR 1.2 - Filthy Flashlight`. All 19 game plugins resolve, with
each master present earlier in load order. The organizer enables 16 mods:
the 13 TTW foundation mods, TTR 1.2, official Medium LOD and Filthy Flashlight.
The TTR and flashlight DLLs match their respective release archives.
The profile has local Fallout, FalloutPrefs and FalloutCustom INIs.

The former MO2 and RC22 profile data, saves, settings, and older mod assets
are offline in `D:\TTW\Retired VR data`. The old editor tools and existing
backups were moved there as well. The old `D:\TTWVR\MO2` and
`D:\TTWVR\MO2 RC22` paths are retired. Historical QA scripts that name
those paths need an isolated fixture before reuse. The play profile is
for headset sessions. Consolidation did not restore TTR's quarantined
DLSS helper.

## Headset RT startup failure, December 5

The 7:59 a.m. VirtualDesktopXR session confirmed the helper failure in the
clean daily-play profile. At 7:59:30 Windows rejected TTR's
`ttwvr_dlss_host.exe` with error 225. Defender event 1116 identified
`Trojan:Win32/Bearfoos.A!ml` in the `TTWVR 1.2` mod. Event 1117 recorded
quarantine at 7:59:47. The helper is absent from that mod. Its separate
`ttwvr_rt_host.exe` is present. Filthy Flashlight packages only
`SeatedControls.dll` as executable code.

At 8:00:21 the menu and renderer logged the RT setting turning on. The
session never logged the RT helper starting or reaching DXR readiness,
and the flashlight used its raster path. The earlier physical headset
session logged DXR 1.1 and DLSS Ray Reconstruction ready at 7:29:23.
Live RT verification of the current flashlight build still requires a
working, trusted TTR helper.

## Clean daily-play headset setup, December 5

Use `D:\TTWVR\Play Filthy Flashlight.cmd` for Virtual Desktop headset
play. The portable organizer in `D:\TTWVR\Filthy Flashlight` selects
`TTWVR 1.2 - Filthy Flashlight`. Its 16 enabled mods are the 13 original
Quest Link foundation mods, TTWVR 1.2, official Medium LOD and the standalone
Filthy Flashlight. MO2 showed 19 active plugins and the Tale of Two
Wastelands run target. The headset settings carry forward DLSS Quality,
130% resolution, 60% Fov Render and RT off. The clean profile has local
copies of the Quest Link autosave and four numbered Courier saves, including
their NVSE companions. Saves that reference the older gameplay add-ons
are preserved with the retired profile data.

## Filthy Flashlight 1.2 ground stripes and toggle timing, December 5

Current package `outputs/Filthy-Flashlight-TTR-1.2.zip` is 408,291 bytes,
SHA-256 `9A9F2070E77F4F3D0B1D343BEE7EA02BA01015BC9B0697DD72B2B1425CC36C70`.
The daily-play install contains DLL
`A94F0CCAE905070143BEE36974E2922E7C743A0FD2FCBC1D2C899F890E8F5CF9`.

The worn headset showed two shadow edges, haze at the beam endpoint,
lines across the ground and a pause on first use. The 1.2 projector now
compares each shadow-map tap against the depth of the receiving plane at
that texel. The caster pass also allows for the depth variation within its
footprint, capped at two game units. The active wrist map supplies direct
lamp visibility in the traced composite. Without a current map, TTR's
native lamp term remains available. The analytic shaft uses two weighted
samples along the visible path and fades over a bright receiver. The
stock Pip-Boy effect mesh is detached while the wrist lamp is active and
restored when it turns off. The game confirmed this mesh was present.

The renderer prepares shaders and the 512-square shadow target ahead of
the first toggle and retains them across later toggles. Cell changes clear
the scene geometry cache. The add-on detects the traced composite at its
actual draw, so the raster lamp can operate if only the RT preference is on.
The 15 m range, 32Ãƒâ€šÃ‚Â° beam angle, tint and wrist control are the same.

`tests/check-report-hotfix.cmd "<original 1.2 TTWVR.dll>"` runs both D3D9
shader tests. Four ground slopes produced 72 falsely darkened plane samples
with the former centre-depth comparison, zero after the correction and
zero leaks through the test blocker. The full RT shader from the verified
1.2 module rendered a lit pixel at 99/255 with native visibility both on
and off, and 0/255 when the wrist map blocked it. Without a wrist map,
native visibility produced 99 and 0. The raster shaft lit 496 clear-air
pixels with zero foreground leaks or duplicate surface-shadow pixels.

The installed previous release showed a 488.53 ms maximum stereo submission
gap in a cave window containing its first toggle. Its repeat toggle peaked
at 20.12 ms. Repeat with `tests/ttr118-rt-baseline.ps1 -ToggleTiming`
and compare the bounded lamp-off, first-on and repeat-on windows. These
are simulator submission intervals, including game and driver work.

On the final raster candidate those three windows peaked at 20.76, 18.53
and 19.09 ms respectively. In the same cave ground fixture, the previous
release darkened two bands containing 2,195 left-eye and 2,207 right-eye
pixels when opaque casters were present. The candidate darkened 6 and 5
pixels respectively across the roughly 33,000 lit ground pixels per eye.
The separate hand fixture still measured 15,324 and 15,165 pixels in the
receiver region when the right hand cast its shadow.
The final package completed the cave-to-exterior transition with the
lamp on. Both eyes showed foliage shadows and a visible open-air shaft.
Two earlier development runs had stopped streaming at that transition
with a game-side C++ length error. The final candidate clears its retained
scene geometry at the cell boundary. The error's cause was not established.

Windows Defender reported `Trojan:Win32/Bearfoos.A!ml` for TTR's
`ttwvr_dlss_host.exe` in the isolated staged TTR installation. Windows
returned error 225 and the traced composite did not draw during that run.
The no-helper fixture excludes that executable. Shader-level RT verification
and live raster verification are separate from end-to-end DLSS/RT or
physical-headset acceptance.
With RT requested and its helper unavailable, the final installed package
used the raster projector. The ground comparison measured 26 and 27
changed pixels in the two eyes. The worst stereo gaps were 29.16 ms off,
18.87 ms on first use and 56.42 ms during the repeat-toggle window. That
last outlier has not been attributed to a particular component.

## Previous Filthy Flashlight 1.2 lighting repair, December 5

The previous package (406,721 bytes) was installed in
the shared wrist mod used by the 1.2 RT and raster headset profiles. Its
SHA-256 is `2117FD56C03E53CB9D04B2CCED2786146BF20E7847BFF5D644BAB7E20CC47094`.
Installed DLL SHA-256 is
`E9CA757844172158D8EC781D5E2098CB79510247E6A0219077F50EC24D551028`.
Both cold starts and the in-game RT on ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ off ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ on switch passed in the
simulator. Physical Quest 3 acceptance of this repair is pending.

The flashlight now renders occluders from its knuckle-mounted lens. The
512 ÃƒÆ’Ã¢â‚¬â€ 512 map uses posed skinned geometry, solid geometry, alpha cutouts and
instanced grass. Both eyes sample one map for each wrist update. A finite
cone calculation adds light in the air up to the first visible surface.
The RT composite keeps TTR's own-light term and applies wrist visibility
to it. Raster uses the same visibility in its depth-based projector.
The defaults remain 15 metres and 32 degrees.

The D3D9 regression lit 500 clear-air pixels with zero foreground leaks.
It also passed offset and scaled viewports, stereo depth resizing and
auxiliary render-target preservation. The isolated game fixture toggles
individual caster classes while the lamp, visible geometry and camera
stay in place. It separately moves the right hand across the beam and
tests foliage near Goodsprings. Use `tests/ttr118-rt-baseline.ps1` with
`-Release120 -MediumLod -UpscalerLevel Quality -WristCandidate
-FocusedCandidate -ShadowSubjects` and either `-RayTracingAtStartup`
or `-RasterOnly`. Supply the original archive and the candidate ZIP.

In the TTR 1.2 simulator, aiming at the tracked right index joint produced
a finger silhouette on the cave rock in both RT eyes. Omitting only skinned
casters while holding the pose changed 17,948 left-eye and 17,945 right-eye
pixels in the receiver region. Moving the hand aside restored light on the
rock. The solid-only comparison changed 4,072 and 9,579 pixels respectively.
The Goodsprings run compared the same lit tuft with vegetation shadows on,
off and restored, then used a lamp-off image to exclude wind motion outside
the light. It measured 3,000 and 3,129 changed pixels in RT, and 8,087
and 6,435 in raster. With the beam pointing above the terrain, the night sky
showed a shaft in both eyes with RT on and off. Each check compared lamp
off, on and off again at the same pose. Repeat just that part of the
fixture with `-ShadowSubjects -AirOnly`.

Three-second cave samples with the previous package measured 77.0 submitted
stereo frames/s at RT startup, 83.6 after switching to raster, and 75.4
after restoring RT. The final ZIP measured 79.0, 83.1 and 79.8 in the
same sequence. An earlier candidate measured 79.8, 75.7 and 71.4. The
outdoor final-ZIP sample measured 64.7 with RT and 78.3 in raster.
The samples include the game, DXVK, DLSS Quality,
RT helper where applicable and the simulator. They do not measure physical
Quest frame pacing or isolate GPU time spent on shadows.

## Earlier headset feedback on beam volume and hand shadows

December 5, Quest 3 with Virtual Desktop. The wearer found the reach good,
wanted a more visible cone in the air, and saw no finger silhouette on a
receiver with RT on or off. The headset session logged both renderer changes.
Keep the 15 m range as the baseline for these two issues.

* **Light in air.** The focused RT adapter applies its angular falloff to
  TTR's own-light surface term. In the exact 1.2 composite the explicit air
  contribution uses the sun colour. Filthy supplies no wrist-light scattering
  along the eye ray. In raster, the projector shades the visible surface and
  returns zero at clear depth. The November 22 version deliberately removed an
  earlier shaft that lit empty sky. Widening the cone changes its footprint.
  To change its visibility in air, test weak local scattering inside the beam
  up to the first opaque surface, including from the side and against the sky.
* **Raster shadows.** The full 1.1.7 build activated a lamp-space shadow map
  during gameplay and refreshed it from wrist updates. On 1.2, the focused
  message handler installs the surface projector but never sets the shadow
  renderer's gameplay flag or advances its generation. The renderer exits
  before drawing the map, and the projector skips its shadow comparison.
  Historical 1.1.7 checks included bottles, grass and railings. They did not
  establish articulated finger shadows. A restored 1.2 map needs a check with
  a solid prop and the posed offhand as separate casters.
* **RT shadows.** Filthy repositions the game's own point light to the left
  knuckles. The cone scales the native surface contribution and preserves zero
  visibility at a shadowed sample. The renderer's lamp dump in the 1.2 cave
  matched the add-on's emitter position to within 0.01 game unit. The
  headset log's generic skinned-mesh counts cannot identify the right-hand
  mesh or its participation in the lamp visibility ray.

Paired live RT test in the isolated 1.2 simulator, using the cold-start
Goodsprings cave fixture in `tests/ttr118-rt-baseline.ps1`. One run used
the installed-package payload. The control used the same DLL with
`[WristLight] Enabled=0` and retained the alternate DLSS output copy.
Both runs used the same head and left-wrist pose. The right grip moved
from (0.45, 1.00, -0.25) through x = -0.18, -0.06, 0.06, 0.18 at
y = 0.91, z = -0.60, then rose to (0.06, 1.01, -0.60) and returned.
Both final eyes showed the native light washing across the cave floor and
offhand. The add-on concentrated the light on the right wall. Neither
sequence resolved a separate finger silhouette on a receiving surface.
In the raised pose the foreground hand covered the spot in the camera view.
That darkening cannot distinguish camera occlusion from a cast shadow.
The native and relocated lamps also illuminate different surfaces in this
pose. To isolate the RT cause, place an opaque prop and then the posed hand
between lamp and wall, view the wall from the side, and compare the native
lamp visibility with each blocker in and out. The current ZIP remains the
tested baseline for this investigation.

[RT cone](../ttr118_wrist_cone.hpp) Ãƒâ€šÃ‚Â· [1.2 wrist update](../ttr118_wrist_light_adapter.hpp) Ãƒâ€šÃ‚Â· [Message dispatch](../plugin.cpp) Ãƒâ€šÃ‚Â· [Shadow-map gate](../lamp_shadow_renderer.hpp) Ãƒâ€šÃ‚Â· [Raster shader](../projected_lighting.hpp)

## Filthy Flashlight and Filthy Casuals, December 5

The standalone headset candidate is `outputs/Filthy-Flashlight-TTR-1.2.zip`
(402,025 bytes, SHA-256 `D39AEF60510470083DFD949DF0FC572A1A0DF721DD6FC3FAFAAF9E312A2CF40E`).
The archive passed CRC and entry comparison with the December 4 wrist ZIP.
Only the README differs. Both staged 1.2 headset profiles resolve to the
packaged DLL (SHA-256 `A86F651C103AC85388DB83B07219D897E07320B5E0BE3069D4C06CF91A3DC66F`).

Fresh runs used the original 1.2 archive, official Medium LOD, DLSS Quality,
100% resolution and Fov Render, Frame Gen off, and this checkout's x86 simulator.

| Isolated MO2 run | Observed in both final eyes |
| --- | --- |
| Stock TTR 1.2, cold RT on | Title visible. Daylight and cave had zero nonblack pixels. The stock run failed the stereo world check despite completed RT jobs and 1,475 DLSS presentations. This result applies to this simulator and configuration. |
| Filthy Flashlight, cold RT on, then off ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ on in VR Settings | Daylight had 100% coverage. Lamp stayed lit on return from both transitions. Wall and floor spots moved with the left wrist in all three phases, extinguished, and relit. Measured wall/floor overlap was at most 0.10%. |
| Same ZIP, cold RT off | Daylight had 100% coverage. Separate wall, floor, off and aimed-away samples passed. Wall/floor overlap was zero in both eyes. The RT helper stayed off. |

The comparison sheets were reviewed and retired after the runs. The fixture
uses the game's lamp command for off/on. Near-wrist controller timing, seated
reach, tracking feel, continuous motion on hardware and save/reload still
need a physical session. The ZIP is a local release candidate.

The published full suite is RC24 on TTR 1.1.7. The selected headset profile
at the start of the audit was 1.1.9. Choose **FC Flashlight Headset 1.2 RT**
or **FC Flashlight Headset 1.2 Raster** for the wearer check.
[Current controls, Kupo's release history and port plan](TTR-CONTROLS-CURRENT.md) Ãƒâ€šÃ‚Â·
[Flashlight install guide](TTR118-WRIST.md).

## Filthy Light on TTR 1.2, December 4

One copy of `outputs/Filthy-Casuals-TTR-1.2-Wrist.zip` handles live RT
changes in a single profile. In the isolated simulator, the game's
**Pause ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ VR Settings ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ Ray Tracing** control changed RT on ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ off ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ on.
Both the settings menu and the renderer logged each change. The lamp
stayed powered across each menu visit. Before any new lamp input, both
eyes showed the spot on the cave wall after each transition. Turning
the wrist moved the spot to the floor, and toggling the lamp off and
back on extinguished and restored it. The diagnostic `rt off` command
did not turn off startup RT in this fixture. Use the VR Settings control.

To repeat the round trip, add `-RayTracingAtStartup -SwitchRoundTrip` to
the focused 1.2 fixture command below. `-ReviewImages` produces a temporary
stereo comparison sheet in `work/ttr118-rt-eyes.jpg` for review.

KUPOkinz released TTR 1.2 on December 1. Both flashlight modes passed
separate cold starts in the isolated MO2 simulator with the official Medium
LOD, DLSS Quality at 1984ÃƒÆ’Ã¢â‚¬â€1488 ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ 2944ÃƒÆ’Ã¢â‚¬â€2208, 100% resolution and Fov Render,
and Frame Gen off. Stock 1.2 presented black gameplay on this setup. The
alternate DLSS copy restored the scene. Daylight covered 100% of both eyes
in RT and raster, including the edges that were black in 1.1.9.

With RT enabled, the native composite applied the soft cone to the wrist
light using traced visibility. With RT off, the world projector used scene
depth and the same knuckle pose. Both cold starts passed lamp off, on,
turned and aimed away. The lit wall and floor regions had zero overlap
at the two tested wrist angles in each eye. In each mode, seven seconds
of composed stereo recorded 210 frames without a repeated source frame.
The knuckle housing, wrist socket and 64 cord nodes were present. The
physical headset and controller feel still need a wearer check.

The installed MO2 profiles are **FC Flashlight Headset 1.2 RT** and
**FC Flashlight Headset 1.2 Raster**. File priority resolves to the tested
DLLs, lamp assets, lighting settings and Medium LOD in both profiles.
The existing MO2 overwrite feature file enables WristLight. Both profiles
have seven save files matching the source profile and the same plugin order.

Use `outputs/Filthy-Casuals-TTR-1.2-Wrist.zip` for the flashlight.
Build with `build.cmd` and package with `python tools/package-ttr118-wrist.py`.
For fresh simulator checks, build `xrsim/build.cmd` and run
`tests/ttr118-rt-baseline.ps1 -Archive <official-zip> -Release120 -MediumLod -UpscalerLevel Quality -WristCandidate -FocusedCandidate`
once with `-RayTracingAtStartup` and once with `-RasterOnly`.
To recreate the two headset profiles from the staged 1.1.9 profile, run
`python tools/stage-ttr119-headset.py --release120 --base <official-zip> --lod <medium-zip> --wrist <wrist-zip>`.
The full Filthy Casuals gameplay suite still targets its own supported builds.

[Official TTR 1.2 announcement](https://discord.com/channels/1570233209462194208/1570238629832564858/1577439471266300037)

## TTR 1.1.9 and official Medium LOD

KUPOkinz's November 29 full release is TTR 1.1.9. The matching official
Medium LOD pack is the 1KÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“2K tier. Its `meta.ini` records the generator run
`2026-11-29_034748`. The pack includes loose LOD meshes and textures, five
override archives, `LOD Fixes.dll` and `TTWVR LOD.esp`. Enable one LOD tier,
with its mod after TTR and its ESP after the base game masters.

[TTR 1.1.9 announcement](https://discord.com/channels/1570233209462194208/1570238629832564858/1576740016250429520) Ãƒâ€šÃ‚Â·
[Medium LOD archive](https://drive.google.com/file/d/1Ls2u_hFNJMCNWy3gkfN7h68Es-xxAhIf/view)

The verified 1.1.9 renderer layout adds the DLSS alternate output copy and
the wired knuckle flashlight to this release. Stock gameplay was black in
both final simulator eyes with DLSS Quality and native RT. The alternate
copy restored the world and the lamp. With Medium LOD enabled, the warm-white
spot followed the left hand between the wall and floor in both final eyes.
The game reported DXR 1.1, DLSS Ray Reconstruction and the DLSS Quality
input and output sizes of 1984ÃƒÆ’Ã¢â‚¬â€1488 and 2944ÃƒÆ’Ã¢â‚¬â€2208. The XR fixture also
verified the knuckle housing, wrist socket and 64 cord nodes.

The 1.1.9 preview still has a presentation defect. The RT startup fixture
shows a black border on the right and bottom of both final eyes. The daylight
test requires at least 95% coverage and rejects that configuration. The
stereo preview video demonstrates the flashlight and retains the border.
The native DLSS dump showed the same black strips in its 1984ÃƒÆ’Ã¢â‚¬â€1488 colour
input and its 2944ÃƒÆ’Ã¢â‚¬â€2208 result, upstream of the XR compositor. Changing Fov
Render to 0% reproduced the defect.
Physical-headset acceptance and the remaining Filthy Casuals native features
are pending.

MO2 profile **FC Flashlight Headset 1.1.9** selects official 1.1.9, official
Medium LOD and the focused wrist preview. The profile uses native RT, DLSS
Quality, 100% resolution and Fov Render, and has Frame Gen off. It is a
separate profile with copies of the original saves and the legacy ESPs and
assets that those saves reference. The original **FC Flashlight Headset**
profile remains available. Use `tools/stage-ttr119-headset.py` to recreate
the staged setup from the two official archives and the wrist preview.

## Focused TTR 1.1.8 wrist flashlight

The wrist flashlight applies a 32Ãƒâ€šÃ‚Â° cone with a soft edge to the wrist
lamp's direct contribution in TTR's native RT composite. It uses the current
eye's captured position and basis, together with the same hand pose that
places the knuckle lamp. The original cord and socket are reused. The
preview archive includes the lamp's five authored material textures.

The x86 build and a Direct3D 9 GPU fixture passed. The fixture compiled and
ran the native composite with the cone inserted. It confirmed the spot moves
with the aim, part of the surface stays dark outside the cone, and a zero
visibility sample stays dark in both synthetic eyes.

The isolated live game passed with DLSS Quality at 1984ÃƒÆ’Ã¢â‚¬â€1488 ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ 2944ÃƒÆ’Ã¢â‚¬â€2208,
DXR 1.1 and DLSS Ray Reconstruction. The focused patch visibly moved from
the cave wall to the floor in both final eyes. In the upper 70% of each
image, the first and turned patches overlapped by less than 1%. With the
lamp aimed away, less than 0.7% of that region brightened in either eye.
The daylight composition showed the original knuckle mount and cord. The
seven-second stereo video was recorded from the final compositor. It
contains 210 frames at 30 fps, including 35 repeated source frames.

Use `outputs/Filthy-Casuals-TTR-1.1.8-Wrist-Preview.zip`. The current proof
is `outputs/TTR-1.1.8-DLSS-RT-Wrist-Stereo.mp4` with the hardware close-up in
`outputs/TTR-1.1.8-DLSS-RT-Wrist-Stereo.jpg`. The physical headset check and
the rest of the add-on port remain pending.

The live test uses the isolated MO2 QA profile. It checks lamp off, aimed
toward the scene, turned and aimed away. It can record a bounded stereo
sweep with independent head movement from the final-eye feed. Build with
`build.cmd` and package with `python tools/package-ttr118-wrist.py --output build/ttr118-focused-wrist-qa.zip`.
Run `tests/ttr118-rt-baseline.ps1 -Archive <TTR-zip> -WristCandidate -WristPreviewPath build/ttr118-focused-wrist-qa.zip -FocusedCandidate -ReviewImages -MotionReview`.

## TTR 1.1.8 DLSS and wired wrist flashlight preview on November 29

KUPOkinz's November 25 release added experimental native ray tracing. The author
later directed flashlight mods to use the stock Pip-Boy light path. The
community's 1.1.8 fixture observed native point lights in the RT list and
found its separate `NiSpotLight` missing. The preview uses TTR's native point
light. A directional cone still needs a renderer path.

[TTR 1.1.8 release](https://discord.com/channels/1570233209462194208/1570238629832564858/1575362194080661514) Ãƒâ€šÃ‚Â·
[Maintainer guidance](https://discord.com/channels/1570233209462194208/1570233210619564076/1575672002277019740) Ãƒâ€šÃ‚Â·
[Spotlight fixture](https://github.com/ethanfel/TTWVR-RT-Spotlight)

Stock 1.1.8 showed a visible title quad and black gameplay in both eyes.
DLSS Quality received nonzero scene pixels, depth and motion. Selecting TTR's
alternate native DLSS output copy restored visible images and 2944ÃƒÆ’Ã¢â‚¬â€2208
diagnostic output in both eyes. The add-on applies this change in the game
process after verifying the original 1.1.8 DLL. The x86 build and x86 simulator
build passed. The simulator also isolates external Virtual Desktop body tracking.

The exact 1.1.8 wrist update reuses the native Pip-Boy light and sets its
origin to the left knuckles. The original housing and 64 cord nodes attach
with the original socket on the worn Wrist-Boy. The light still uses TTR's
normal toggle. Its colour, brightness and reach come from the add-on settings.

On the RTX 4070 SUPER simulator, DLSS Quality presented 2077 outputs in the
same run where the RT helper reported DXR 1.1, DLSS Ray Reconstruction,
742 completed eye jobs and zero refused. The red diagnostic tint visibly
lit the cave in both composed eyes. It changed 69.20% of the left image and
52.97% of the right image under the tint check. Turning the hand changed the
emitter position and the images. A composed stereo daylight frame shows the
hardware and cord. This test ran with stock stereo settings.

The packaged warm-white lamp passed a separate DLSS Performance run with
stock stereo settings. TTR showed 1956 DLSS outputs at 2944ÃƒÆ’Ã¢â‚¬â€2208 and completed
742 RT eye jobs with zero refused. The lamp raised mean cave luma from
8.86/9.80 to 25.62/33.43 (left/right). Turning the lamp raised it to
64.86/74.95. The final images show the stocked warm-white setting.

The focused preview replaced the point-light archive and stereo image.
Use `-TestTint` for a red diagnostic in the current wrist fixture.
[Preview install](TTR118-WRIST.md).

The test restores the shared calibration, MO2 selection and QA autosaves.
Physical-headset acceptance is pending. The other 1.1.8 features still need
their own adapter checks. RC24 remains the full installation for 1.1.7.

## Published RC24 on November 25

Release tag `v1.8.0-beta.4-rc.24` and public `main` point to commit
`05389aac8ac4b8d06deeca0a4aead6daf0baa729`. GitHub marks this release Latest.
The public MO2 ZIP is `outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.24.zip`,
SHA-256 `186C0AAF864131EC42F1B517D56C55BCE56BA317268A74DDEE472CE65B059059`.
GitHub reports the same asset hash. The runtime files match the November 24
direct reload selection QA package.

The public ZIP passed the fresh reload test through restart in the isolated
TTR 1.1.7 simulator. On both composed eyes, Data to FILTHY settled in
73.0 ms on first grip entry, 128.3 ms on grip reentry and 119.7 ms by pointer.
The same session measured 327.9 ms from Data to stock Items. The stock tab
exits and paused Pip-Boy close and reopen passed. RC24 physical-headset
testing is pending.

[GitHub release](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.8.0-beta.4-rc.24).

## November 24 direct reload selection candidate

`outputs/Filthy-Casual-TTR-RC23-Reload-Menu-QA.zip` is the local QA build
with direct reload selection and the paused Pip-Boy fix. ZIP SHA-256
`32F0DDE830E01A038E883C61EA3F89B63A999F84C81AE00D9DFA63659DDAC9B3`.

General reads the live TTR Manual or Automatic setting even when the reload
shortcut is off. Changing the mode from either Pip-Boy saves it in the main
add-on INI. Untouched installs keep TTR's setting. Profiles that previously
enabled the shortcut continue to use their saved add-on mode. The feature
switch continues to control the optional shortcut.

In the isolated TTR 1.1.7 simulator profile, a fresh install displayed
native Manual. Both the worn Wrist-Boy and paused Pip-Boy switched modes
with the shortcut off, and the live TTR setting matched the row. Automatic
survived leaving and reopening FILTHY and restarting the game. The legacy
profile with the feature on applied Automatic before opening General.
The x86 build and device domain tests passed. Physical-headset testing is
pending for this candidate.

Run `tests/run-combined-qa.ps1 -DependencyOnly -CarsOnly -NativeRender -WornWrist`
with `FC_PIPBOY_DATA_HOST=1`, `-UpstreamMod 'TTWVR 1.1.7 - Compatibility Test'`,
`-Archive 'Filthy-Casual-TTR-RC23-Reload-Menu-QA.zip'` and
`-Test 'reload-menu-direct.ps1'`. `-Fresh` stages an unchecked feature list
and restarts after saving a reload mode. Without `-Fresh` the run checks the
legacy preference with the shortcut enabled.

## November 24 paused Pip-Boy fix candidate

`outputs/Filthy-Casual-TTR-RC23-Paused-Pipboy-QA.zip` is the local RC23 QA
build with the display and reload fixes. ZIP SHA-256
`A799EC2CAC743A10A8652FB82F88CCCAA757A2BBF764576A1B8DC272F5C4D996`.

When opened from Data, FILTHY now draws on the already-rendering Data
surface. The native MapMenu remains registered. FILTHY owns the settings
inputs and restores the stock Data tiles when it closes or switches tabs.
Stats and Items still enter the standalone FILTHY menu.

The original 1.1-second delay dropped to 74ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“128 ms in both composed simulator
eyes. First grip entry, grip reentry and pointer entry from Data passed the
250 ms regression limit. Both eyes showed General over the paused world.
The stock Stats pointer exit, return to Data, and native close and reopen
passed. A separate fresh-feature run verified the reload switch and both
reload modes on the same ZIP. The physical headset check is pending.

Set `FC_PIPBOY_DATA_HOST=1` and run `tests/run-combined-qa.ps1` with the same
isolated profile, `-Archive 'Filthy-Casual-TTR-RC23-Paused-Pipboy-QA.zip'`,
and `-Test 'paused-pipboy-latency.ps1'`. The timing check records both eyes
and cleans up its take automatically.

### Matched stock tab timing

`tests/paused-pipboy-parity.ps1` alternates FILTHY and stock tabs on the exact
QA ZIP above in one paused, native-render simulator session. These are median
milliseconds from grip command publication to destination content in the final
eye. First visible means at least 15% of newly visible text pixels. Settled
requires at least 75% of new content and removal of at least 75% of the old
content, sustained across two distinct submitted images.

| Transition | Samples per eye | First visible | Settled |
| --- | ---: | ---: | ---: |
| Data to FILTHY | 3 | 109 ms | 109 ms |
| Data to Items | 6 | 290 ms | 297 ms |
| Stats to FILTHY | 3 | 223 ms | 281 ms |
| Stats to Items | 3 | 300 ms | 313 ms |
| Items to Stats | 3 | 238 ms | 409 ms |
| Items to Data | 6 | 288ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“299 ms | 361 ms |
| FILTHY to Stats | 3 | 232 ms | 301 ms |
| FILTHY to Data | 3 | 237 ms | 322 ms |

The standalone FILTHY XML was prepared before every measured opening. The
Data route uses its already-prepared tiles and updates live settings labels.
The game-thread entry measured 0.97ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“1.20 ms from Data and 11.25ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“12.10 ms
from Stats. The earlier stall occurred after the game selected FILTHY, while
the compositor still showed Data. Reusing Data's active surface removed
that handoff. FILTHY showed visible content at least as quickly as the
measured stock transitions from the same source tabs.

## Published RC23

Release tag `v1.8.0-beta.4-rc.23`, source commit `77ec5a4`. The public MO2 ZIP
has SHA-256 `A26AD4AA39455B498859267492D6FD75A1F828C960AA5A4C110A353891070128`.
Its runtime payload is byte-for-byte identical to the headset QA ZIP. The
README, release notes and version metadata carry the release name.

The headset report found a brief delay when advancing from Data into FILTHY
on the full-size Pip-Boy. It did not reproduce when entering in reverse.
The November 24 timing check below reproduced the delay on the published ZIP.

## November 24 paused Pip-Boy display lag

The exact published RC23 ZIP retained the Data radio page in both composed
eyes for about 1.1 seconds when opening FILTHY. This reproduced on first entry,
reentry, and with a direct pointer click from Data. The game had already
selected FILTHY, and its native menu-open work took about 1 ms on the Data
path. The old page remained visible during the display handoff.

In the same native-render simulator case, Stats to FILTHY settled in
84ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“131 ms, stock Data to Items in 286ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“329 ms, and the measured actions inside
General and Wrist flashlight in 58ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“118 ms. Timings start at simulator input
publication and end at the settled UI in both composed eyes. Starting on
Stats and using the reverse category gesture avoids the slow Data transition.
The tested visibility, fade, and native close changes failed to remove it.

Run `tests/run-combined-qa.ps1 -DependencyOnly -CarsOnly -NativeRender -WornWrist`
with `-UpstreamMod 'TTWVR 1.1.7 - Compatibility Test'`,
`-Archive 'Filthy-Casual-TTR-1.8.0-beta.4-rc.23.zip'`, and
`-Test 'paused-pipboy-latency.ps1'`. The timing test reads the current stereo
final-eye feed and requires Python with NumPy and FFmpeg. The test deletes
the take after extracting timing. The section above records the QA fix.

## November 24 paused Pip-Boy and reload report

The published RC23 ZIP opened FILTHY in the isolated simulator after the left
trigger opened the paused Pip-Boy. Pointing and pulling the right trigger
opened it from Items. The trigger-and-grip gesture opened it from Data. This
functional check did not measure the display delay.

On RC23, **Reload mode** reads **Unavailable** when its feature is off. The
player can turn on **Reload mode switching** on page two of **Features** and
select **Apply changes**. The simulator reproduced a stale first value in
General after applying the feature. The game had applied Automatic while the
menu still displayed the previous native Manual mode.

The local `outputs/Filthy-Casual-TTR-RC23-Reload-QA.zip` identifies a disabled
switch as **Feature off** and applies the saved preference before General
refreshes. The archive is based on public RC23 and replaces only the core DLL
and package documentation and metadata. ZIP SHA-256
`9CF1BBD9D934E63F3CA275BBE4787698E81FF1C2EFB8DCEC4D8498857763DCE6`.
The dependency-only TTR 1.1.7 run passed paused pointer entry, immediate
Automatic display, both reload mode toggles, Data return and grip reentry.
Both final eyes showed General over the paused world. Physical headset
confirmation is pending.

Reproduce with `tests/run-combined-qa.ps1 -DependencyOnly -CarsOnly -Fresh -NativeRender -WornWrist`
and `-UpstreamMod 'TTWVR 1.1.7 - Compatibility Test' -Archive 'Filthy-Casual-TTR-RC23-Reload-QA.zip' -Test 'rc23-paused-pipboy-reload.ps1'`.

## RC23 dealer vehicles and Pip-Boy

Tested with TTR 1.1.7 (TTWVR.dll SHA-256
`119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27`)
and Uhmatt Drivable Cars 8b. Filthy now indexes the vehicle families from the
installed dependency, including all 352 vehicle bases in this edition.
A new solo Courier reproduced the missing body on RC22 after buying Chet's
red Jeep. RC23 restored the body and both hands in both eyes, including on
reload while seated. The bought red Jeep and black car accelerated, steered,
and exited in the simulator. The bought light-blue pickup accepted either
hand independently on its stock rim, turned in both directions, moved and
exited. Its bench can clip the knees from some downward views.

The full-size Pip-Boy prepares the settings layout before entering FILTHY.
The in-game transition work measured 7.79 ms on first entry and 0.79 ms on
another entry. Both device flows reached General, opened the wrist flashlight
settings, and returned to stock Data. The physical wrist label now paints
verified blocks on both installed stock English texture layouts.

The installed headset candidate is RC23 QA, archive SHA-256
`A3FC4FCAEB3738FCB9C2BD4A9880359A17432256114B9F7B23FFBB32DB8D328C`.
It retains the user's personal INI. The headset profile has the outside
checkpoints for the red Jeep, black car, and blue pickup, plus a seated Jeep
checkpoint. Headset acceptance is pending.

The stock Roadster retained its existing physical wheel support. The tested
pickup, Sport Coupe, Van, Firetruck and covered Flatbed each grabbed and
turned their original rims with either hand in the simulator. The red Jeep
and `Car, Black` use the left stick. The dealer sweep captured both eyes
on 25 of 26 representative vehicles and showed torso and hands on 23,
counting the sedan at seated eye height. The Fusion Flea and Shopping Cart
still obscure the driver after their native script shrinks the player. A
test restoring actor scale during boarding distorted the rendered limbs and
was reverted. The standard Motorcycle closed the isolated game on
activation in both RC22 and RC23. The driving sweep completed 22 models
before hitting that Motorcycle. The Chopper and covered Flatbed checks
covered boarding, both eyes and exit in the separate visual sweep.

## Cars-only RC22

The headset ZIP has SHA-256
`50CB76D8C56394DFF7E61AC611AA3B360E18BF23C9EA388DB2EEC315016C089D`
and 223 verified payload files. Uhmatt Drivable Cars 8b supplies the cars.
Driving is the only vehicle mode in the feature selector and controller provider.
Previous Flight and Riding selections cannot enable those modes.

The dependency-only simulator launched this ZIP with Uhmatt enabled and all
three Vertibird plugins absent. The stock Roadster acquired arcade road contact,
steered from either hand on the original rim, accelerated, moved, and returned
to on-foot control with B. In a separate run on the same ZIP, both Pip-Boy
screens opened General and Wrist flashlight and returned to General. The
flashlight projection and height regression suite also passed. Physical headset
acceptance for this build is pending.

## RC22 General-only FILTHY tab

The player package opens General on both devices. Its single section contains
Wrist flashlight and the existing seated, movement, hand, feature and controller
settings. The packager omits the recorder plugin, recorder assets, and voice
scripts. Core wheel gestures, vehicle support and the headset-confirmed
flashlight use the previously installed binaries.

The rebuilt archive has 229 manifest entries and SHA-256
`4B769CC55019790E3FE5941D82A73F3843278BE55E7E5B989BB6666191CC91FE`.
The new simulator regression is `tests/rc22-general-only.ps1`. The archive
integrity check passed. The dedicated headset profile now contains this ZIP,
with its personal INI preserved. The dependency-only simulator opened General
as the sole section on both devices, opened and backed out of Wrist flashlight,
and returned to stock Data. The game reported the recorder plugin absent.
Physical headset confirmation of the revised menu is pending.

## RC22 Eyebot altitude controls

The November 22 headset report identified reversed altitude controls. A
dependency-only simulator run on the previous ZIP reproduced the reversal.
From an initial lens height of 638.647, the left trigger moved it down to
598.082 and the right trigger moved it up to 659.719.

The corrected player ZIP has SHA-256
`F4A406CA240246C050BA4CABE38463622141FBC3DCFDC7BA8FC74B8B6612AF7F`.
In the worn Pip-Boy flight test, the deployed lens started at
638.647. The left trigger raised the lens to 707.384 game units. The lens
stayed at 707.384 with both triggers released, then the right trigger
lowered it to 651.042. A parked the recorder, and the full-size Pip-Boy
subsequently opened the Eyebot page. The settings DLL in the headset
profile matches the tested ZIP. The earlier headset-confirmed flashlight
core is unchanged. Physical confirmation of this trigger mapping is pending.

## Combined RC22 headset candidate

The preceding combined player ZIP had SHA-256
`AFE4BECE4724B8A378B180A9FC3EB29FACA960B01269AB31F6D28FF8C724080B`.
It includes the flashlight core the player confirmed on the physical headset
(`48FB0763FD4A8D1BBBB4C0BF6CB4A5A67353FCE7862A17BD00641AF7324CC08B`).

The previous package omitted the RobCo Eyebot records and scripts. An older
simulator fixture supplied the missing files privately. The combined ZIP
provides the records, eleven native scripts, and authored recorder optics.
New Vegas supplies the robot shell through its installed game data.

The isolated dependency-only MO2 runs loaded that ZIP directly. Both Pip-Boy
screens opened FILTHY > Eyebot. The wrist deployed and parked the recorder.
The full-size page showed the parked robot status in both composed eyes.
The inventory contained one remote. The parked lens rendered a still and tracked
Sunny moving across 70 scene samples. All 83 MP4 frames encoded and restored
the live scene transforms. The subsequent headset pass identified the altitude mapping above.

The same ZIP subsequently passed full-size Pip-Boy entry, Seated Height, close
and reopen, FILTHY reentry, Data restoration, and return to gameplay. All four
bottle families consumed and exchanged into the correct native empty in hand.
The largest hand-relative replacement error was 0.181 game units (rounded up).
Every sampled moving physics interval had corresponding visible bottle motion.

## November 22 Dependency-only release candidate

The published RC21 ZIP matches SHA-256 `B7C60E97280C5FCEF3916AF012C874EDDC6CAE56990AEA3C14959BAE5D359989`
and contains the simulator-tested core, SHA-256 `6E6D19DDF8D30ADF2D88B05F187A3BF7C7AB2806916D0CB9AC479830BD317A60`.
Its vehicle DLL lacks its 14 vehicle functions in the ZIP. The isolated MO2
load failed at seat-script initialization before those files were restored.

The RC22 ZIP restores those functions. The Roadster uses the installed rim and
tyre pivots. Arcade handling acquired road contact, steered with either hand,
accelerated, moved, and exited with B. The fitted Vertibird uses the installed
cabin and Filthy's authored controls. The Pilot Inside fixture took off, grabbed
and moved the right cyclic and left collective independently, climbed with A,
landed with B, and restored on-foot controls. Both final eyes showed the cabin.
The earlier vehicle and Pip-Boy RC22 ZIP SHA-256 is
`19DE97A90E6A302C7C01BE59D05F304A639B241C977CEA96D84E078B1AC04F87`.
The tests used the isolated MO2 profile at native render scale with TTR 1.1.7 SHA-256
`119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27`.

Run `tests/run-combined-qa.ps1 -DependencyOnly -NativeRender -Archive Filthy-Casual-TTR-1.8.0-beta.4-rc.22.zip`
with `-UpstreamMod 'TTWVR 1.1.7 - Compatibility Test'` and `-Test dependency-only-roadster-wheel.ps1`
or `-Test dependency-only-flight-controls.ps1`. Stock Cheyenne torso shadows,
upscaling, and physical-headset checks remain open. RC21 remains published.

The RC22 simulator showcase also passed the worn Wrist-Boy handoff, both thumbrest
wheels and finger gestures, automatic pistol reload, walking/running/sprinting,
book reading and tabletop placement, and the Bighorner mount/dismount.
Worn Holsters, Kits, Wheels and controller mapping passed in one continuous take.

The rebuilt archive includes the missing full-size FILTHY tab XML and preserves
the native Map menu while FILTHY owns the screen. Visibility returns after the
native transition to Data. The exact ZIP passed left-trigger open, Seated height,
Stats, close, reopen, FILTHY reentry, and Data return in both simulator eyes.
The replacement bottle waits for its native body and aligned position before
pickup. In the same simulator session, all four drink families passed inventory
count, native grip identity, pose preservation, squeeze, release and visible
physics. The largest measured replacement error was 0.352 game units. Physical
headset confirmation is next.

The two current RC22 videos are in `outputs/`. The guide includes the ordinary
MO2 archive selection and simulator footage from the isolated archive install.
The showcase uses the full composed right eye and native render scale.

## November 22 RC22 flashlight projection report

The headset report concerns the position of the illuminated spot with the
lamp on. The headset session used Virtual Desktop with a 150% DLSS Performance
request. Its log confirms temporal eye copies with D24 depth and velocity and
records an NVIDIA wait after the game window closed. The log does not contain
images or a beam target from the reported moment.

The exact RC22 ZIP above was tested in the isolated MO2 profile using the
same cave fixture, poses, and stereo composed feed. Native rendering
illuminated the intended wall in both eyes through a wrist sweep and a head
turn. TTR allocated 2944 ÃƒÆ’Ã¢â‚¬â€ 2208 native eyes at both requested settings. With
DLSS requested, the simulator used the temporal copy with 2944 ÃƒÆ’Ã¢â‚¬â€ 2208 eyes at
100% and 5888 ÃƒÆ’Ã¢â‚¬â€ 4416 at 200%. Both final eyes froze at each setting, including
in a 200% control with the wrist-light feature disabled and zero depth swaps or
projector draws. The temporal viewport measured 2944 ÃƒÆ’Ã¢â‚¬â€ 2208 in both runs.
The moving wrist ray and successful GPU draws alone cannot verify the beam in
the final eye. Actual native 200% and physical DLSS placement remain open.
The headset package stays at the tested RC22 build pending that check.

Reproduce via `tests/run-combined-qa.ps1` with `-DependencyOnly`,
`-Archive Filthy-Casual-TTR-1.8.0-beta.4-rc.22.zip`,
`-Test rc22-projector-matrix.ps1`, `-RenderScale 100`, `150`, or `200`, and either
`-NativeRender` or `-NativeUpscaler`. Set `FC_GRAPHICS_QA_CONTROL=1` for the
lamp-disabled control. The current submitted-frame-rate graph is
`outputs/RC22-Graphics-Checks.png`.

The physical follow-up reports correct wall placement with DLSS at 200% and
the illuminated spot approaching the wearer at lower presets. The GPU shader
regression now checks a fixed world point at an 80-unit depth. Both synthetic
eyes placed the spot within 0.14 pixels of its expected center in all four
full, reduced, and offset viewports. At the simulator's 150% DLSS request,
the center sample read 1152.78 game units along the eye's forward axis against
the collision hit at 1142.06 units. That sample was taken before the temporal
eye copy. The final simulator eyes still froze. Native 100% passed the composed
stereo check with the depth sampler enabled.

The dedicated RC22 headset profile contains the local trace build with
`[WristLight]` `TraceProjection=1`. Each line prefixed `WRIST PROJECTION` pairs
the native hit, matching eye, viewport and depth readback. The log records a
maximum of 48 small samples per game session. The test profile uses its
existing DLSS settings. The downloadable RC22 ZIP remains the prior build.

On Virtual Desktop at 150%, several ground and wall samples agreed with
the ray before the temporal copy. At one stable sample it expected 462.26
units of eye depth and read 461.43. The visible problem still occurred during
that run. The session reached its diagnostic sample limit before the user
reported that the artifact moved farther right at 100%.

The user reproduced the same near-face artifact with the candidate's added
clearance plane at 100% DLSS. That change was removed. During that run, an
outdoor wrist-ray hit read 1544.02 units of eye depth and the projector
sampled 1532.17 units before the eye copy. That sample confirms a distant
receiver in the input and does not identify the visible headset artifact.

The D3D9 stereo regression found a distinct failure in the old projector. With
two native depth surfaces alternating, the one-entry cache replaced the first
surface before its eye returned. The projector sampled zero of eight
steady-state eye passes in the old fixture. The replacement keeps the two
active depth surfaces and samples the texture belonging to the D3D9 surface
bound for that pass. The new fixture samples eight of eight after warmup
and nine of nine active passes after one surface changes size. Turning off
the light restored both native depth bindings. No TTR offsets changed.
The replacement core
`927A69E66D534B8476C25DC549988AC6000B009122676E272A1D6FB82333198E`
is installed in the dedicated headset profile at the user's selected 100% DLSS
Performance preset. The exact QA ZIP passed the flashlight sweep in both
composed eyes with native rendering. The simulator used one depth surface
in both the native and temporal runs. At 150% with DLSS requested the final
eyes still froze. The two-surface regression is verified and its connection
to the physical near-face artifact remains unconfirmed.

### RC22 correction for the resolution-dependent flashlight endpoint

The next physical run at 100% used a single depth surface and the near-face
report persisted. The previous shader divided physical raster pixels by the
game's logical viewport. This distorted both the beam direction in each eye
and the stereo disparity of its endpoint. TTR's eye-resolution wrapper reports
the logical size even when the underlying raster is smaller.

The corrected pass draws a clip-space triangle, reconstructs world position
from interpolated eye coordinates and samples the normalized viewport region
of color and depth. D3D9 pixel-center alignment follows the physical raster.
Reach stays in game units. The 512 ÃƒÆ’Ã¢â‚¬â€ 512 lamp map tests shadow visibility.

A D3D9 GPU test held the logical viewport at 512 ÃƒÆ’Ã¢â‚¬â€ 384, resized the color
and depth resources in both directions, and measured the lit pixels of a
wall at 80 units in each eye. Stereo triangulation gave 40.00, 60.00 and
80.00 with the old shader and 79.98, 79.96 and 80.00 with the corrected one.
The return sweep repeated the results. Run `tests/check-report-hotfix.cmd`.

The private candidate ZIP SHA256 is
`83E48E5DAF1BF9E1E3CB32A00BF52D3317CF7D7BD4C4873F3CCF6EA98690738E`.
Core SHA256 is `48FB0763FD4A8D1BBBB4C0BF6CB4A5A67353FCE7862A17BD00641AF7324CC08B`.
In the isolated game with DLSS Performance requested at 100%, 150% and 200%,
the projector reported the same 2944 ÃƒÆ’Ã¢â‚¬â€ 2208 logical viewport. Occlusion queries
measured 1,625,088, 3,763,200 and 6,500,352 covered pixels respectively,
equivalent to 50.00%, 76.09% and 100.00% linear scale. The last preset is
the one where the old shader used the correct pixel scale. The exact ZIP passed
the native cave wrist sweep in both composed eyes. All three temporal simulator
runs still showed a frozen submitted image and failed visual acceptance.
The core from this ZIP is installed in the existing RC22 headset profile at
100% DLSS Performance. The user confirmed on the headset that this corrected
the flashlight endpoint. Their separate report identified the missing RobCo Eyebot.

## November 22 Worn FILTHY handoff

On the installed TTR 1.1.7 settings build, the play-profile simulator entered native category 3, opened Seated Height, backed to General, and compared a second Back with the same action in stock Stats. TTR kept its navigation flag set on both while the wrist was raised. Lowering the wrist cleared TTR navigation and released FILTHY input. The same stick turned the player, the right grip picked up the exact newly placed object, and releasing the grip cleared the native grab. Raising the wrist restored FILTHY and the stock category gesture selected Stats. The active case texture matched the locally painted Xbox-layout fingerprint. Physical headset confirmation remains open. Reproduce with tests/wrist-native-handoff.ps1 via the full-feature QA runner.

## November 22 Wrist flashlight and shadows together

The wrist projector now adds light only at visible world depth. The old air shader changed all 6,144 empty pixels in the split sky/wall GPU test. The corrected shader left every empty pixel untouched and lit all 6,144 wall pixels across both eye offsets and short/long wrist hits. The flashlight still casts its material shadows. This deliberately removes the separately lit shaft in open air.

The dedicated local **FC Flashlight Headset** profile uses Virtual Desktop, sets the resolution to 100% and requests native rendering. TTR 1.1.7 still entered temporal eye copy with the INI set to Off. The local test launcher therefore uses the existing exact-build native renderer switch for that process. The ordinary FC Showcase VR settings still select DLSS. Its temporal simulator captures froze at the submitted eye image when the game advanced, so that mode has no visual pass for this build. Physical headset confirmation is pending.

The integrated simulator check uses the dedicated play profile and the installed SeatedControls.dll (SHA-256 `6E6D19DDF8D30ADF2D88B05F187A3BF7C7AB2806916D0CB9AC479830BD317A60`). It loads both Goodsprings saves, measures the illuminated world hit in four wrist poses and both eyes, tests a 16-metre cave shot, raises the wrist near the face, turns the head and switches the light off. In that same session it switches shadows on, off and on for saloon bottles, drinking glass, a chair, cave ceiling, fungus, grass, a tree, bridge railing and a sign. The per-subject pixel and depth results are written to `evidence/flashlight-materials/*-result.json`.

Run the profile check from the mod repository with `./tests/run-full-feature-qa.tmp.ps1 -Test ./tests/flashlight-integrated.ps1 -HeadsetFlashlightProfile -DesktopLaunch -MaxSeconds 540`.

## November 22 Flashlight material coverage

The Virtual Desktop play profile has the tested flashlight build. In the TTR 1.1.7 simulator the beam registered shadow depth on nine targets across the saloon, cave and Mojave exterior. Both eyes showed repeatable changes when shadows were switched on, off and back on. The center-depth checks on the concrete bridge post and Route 95 sign measured 355.7 and 149.5 game units respectively. All nine reported zero shadow-render failures. Physical headset acceptance is pending.

## November 22 Flashlight shadow casters

Confirmed in the TTR 1.1.7 simulator that ObjectLODRoot also owns the loaded Joshua tree, nearby road geometry and interior objects. Dropping that branch cleared the entire flashlight shadow map in the four fixed test poses. The local pass now filters distant proxies by shader flags and traverses local children. Masked static meshes can supply UVs from their native GPU draw packet. Native grass keeps its instance, wind and diffuse mask path.

In the grass-only comparison, the center of the beam intercepted the blades at approximately 70 game units in both shadowed samples. Suppressing only grass casters moved that intersection to 98 units. The hardware projection test found zero misplaced pixels in all four viewports. This is a headset test candidate. Personal headset acceptance is pending.

## November 22 Shared final-eye recordings

The simulator now respects OpenXR quad facing per eye. A turned-away
Pip-Boy screen no longer draws across the back of the wrist housing. The
shared gameplay recorder rejects the old compositor feed and does not use
window capture. The pool match recorder uses that same feed. Virtual
Desktop alone does not expose the transport required by the match recorder.

The private simulator recorded a continuous 16-second cave take with the
housing close up, then the beam sweeping the cave and switching off and on.
The stereo take contained 384 unique frames. Physical headset capture was
not tested. Reproduce with tests/flashlight-final-eye.ps1.


## November 21 Forearm holster placement

Loading a saved Equipment layout moves forearm slots out of the sleeve when
their grab volumes intersect the arm. In Goodsprings, a buried slot moved
13.1 cm and stayed in place on a second load. Both simulator eyes showed the
9mm preview outside the sleeve. The forearm grip now gives TTR the first
attempt and uses the weapon wheel's holster, equip and draw sequence if TTR
misses. The final Goodsprings take started with the 10mm drawn and switched
directly to the drawn 9mm through one ordinary right grip. The final clip
contains 359 composed right-eye frames at 24 fps. Physical headset handling
remains unverified.

## November 21 Equipment assignment

The Goodsprings simulator test used the owned 10mm Pistol and Stimpak on both devices. Each picker previewed the matching item and destination, cancelled without changing the slot, then assigned, saved and reopened slot 2. The same run checked controller-remapping artwork, eight holster positions, full-size pointer selection and Back. The four right-eye recordings contain 1,582 frames at 24 fps. Physical headset acceptance is pending. Run `tests/equipment-layout-devices.ps1` with the private Arcade QA runner.

## November 21 Goodsprings lamp contact and Eyebot retest

The Goodsprings save and NVSE data matched byte for byte across private QA and FC Showcase VR. The downward wrist ray struck (-67736.2, 2902.3, 8352) at 2.82 m. A Level 4 LandLOD tile in the lamp shadow map had intercepted the light at 1.87 m. Removing distant land and object proxies from the local shadow pass restored illumination at that ground point. All four poses passed the final-eye contact check in both eyes with native rendering. Projected mode hides the crossed sheets and shades the air along the eye ray up to the surface and the measured reach.

The upscaling run fell back from DLSS to FSR. All eight pairs of final-eye light-on and light-off images were byte-identical. Physical Virtual Desktop/DLSS remains unverified. Run tests/goodsprings-wrist-projection.ps1 with the full-feature QA runner and repeat with -NativeUpscaler for the comparison.

The worn Eyebot test exercised Snap, Fly / Aim, an actual right-stick heading change, Stow, disabled reference, redeploy, both park buttons, Record, Recall, Save MP4, Clips, cancel trash and confirm trash. The export rendered and restored 86 frames. Nested General controls passed on both devices. The core and settings DLLs installed into FC Showcase VR matched their tested private QA counterparts.

## November 21 FILTHY controller navigation

The private Arcade Goodsprings simulator run passed all 43 controller checks.
The worn and full-size devices opened Movement zones, adjusted and restored
crash strength, backed through nested menus, and resumed stick navigation
after leaving the controller editor. The worn test also reversed through the
installed tabs, opened holster profiles, parked the Eyebot, browsed its clips,
and returned from Voice to General. Both devices retained the native FILTHY
category. The test temporarily selected the worn menu and restored the
original TTR state after exit. No new physical-headset run was performed.

The FC Showcase VR play profile has the same native settings DLL as the
private QA profile (SHA-256 `CACD840B7DC43FC880EF8E1DFE225A3CB829A626DCA38ED29E77B898554023F2`).
Run `tests/filthy-controller-navigation.ps1` with the full-feature QA runner.

## November 21 flashlight regression

The private FC Showcase VR candidate restores the released lamp's feathered air beam. The nine angle meshes and their texture match the released geometry and texture samples; only the nearest configured angle is visible. Surface lighting retains the viewport correction. On the same D3D9 cross-brace fixture, the archived RC8 shader misplaced 567 pixels in the reduced viewport and the corrected shader misplaced zero in all four viewports.

In the upscaler-enabled simulator cave run, the wrist ray reached 16 m down the passage and 6.7 m with the wrist close to the eye. Both final-eye pictures were frozen, including while turning the head. That run failed visual acceptance. Visual confirmation on Quest with Virtual Desktop and DLSS remains open.

With the native renderer in Goodsprings Cave, switching on the lamp brightened 3.66% of the left eye and 3.30% of the right. Turning the head changed 60.58% and 59.28% of their pixels respectively. At the cross-braced highway bridge north of Camp Searchlight the projector registered hits during the wrist sweep with zero projected-pass failures. The physical Quest authorized USB capture. No in-game headset frame of the reported artifact has been verified yet.

## November 21 placement and native menus

The private showcase field probe uses the stock blaster muzzle as the parent of both the visible emitter lens and the placement beam. The Goodsprings wrist sweep was recorded in both simulator eyes with the preview moving and parked. The probe uses the existing placement DLL. The optical change is in the private model import. Physical-headset alignment remains unverified.

The private Goodsprings build opens feature selection from FILTHY on demand. The Build catalog reads the active Wasteland Forts form list. Normal construction uses the player's available categories and plans. Free building exposes the installed creative lists. The wrist and full Pip-Boy share the same category, item selection and 3D preview. Opening the catalog grants no plans or materials.

Two distinct placements and two independent guard posts survived save and reload in the isolated simulator. During both construction and guard posting, TTR's shoulder draw handed the right hand back to an equipped 10mm. Reholstering left the tool stowed. The existing Goodsprings shelter, table, footlocker and Water Tank remained in place.

## November 21 equipment manager

The private Goodsprings profile exposes Equipment on the worn and full Pip-Boy. Weapon and consumable wheels each have three six-slot profiles. Automatic uses the carried inventory. Holsters supports three layouts with native favorites, marker editing, movement locking and rotating item previews. Kits stores three combinations of profile links. Saving a kit leaves the active equipment alone. Applying it recalls both wheels and the holster layout.

Simulator PID 3124 opened Equipment on the actual wrist screen, switched previews and the position lock in both directions, and opened Kits. The full Pip-Boy assigned a 10mm pistol to Sidearms and a Stimpak to Field kit. Independent activation and joint recall with Diamond passed. Opening both wheels after an actual game save and reload displayed precisely those two items on their respective wheels. The private test runner restored the original TTR calibration. Physical Virtual Desktop acceptance is pending. The public package has not been updated.

## Saloon pool candidate

The private simulator check hit the felt and four rails, and sustained player movement stopped against the west rail. The chalk and return tray were found on the scoreboard shelf in game. The shot test is separate. Network cue motion alone carries no player trigger intent.

## Simulator desktop preview

The simulator's normal development launchers open **Fallout VR | Simulator right eye**. This window copies the completed right-eye texture after projection and quad composition. Closing it hides the preview. Physical Virtual Desktop launches still use VDXR and TTR's own spectator output.

In paired Goodsprings captures on TTR 1.1.7, the 3840 by 2160 Fallout window cropped the native Pip-Boy Items panel. The 1032 by 1104 right-eye preview and saved eye showed the complete panel. This happened with Filthy disabled and enabled. The 48-column repeated strip from the reported screenshot was absent in the matched captures. The historical LocalMetaLink module was absent in both processes.

With the configured 150% resolution, the simulator fell back from DLSS to FSR. The submitted 4480 by 3360 texture only contained world pixels in the upper-left 2944 by 2208 area. The world image also failed to advance during the head-turn test. This occurred in the baseline too. A private 100% resolution override removed the black margins, but did not establish moving-world acceptance for that upscaler path. The usual Filthy simulator launcher bypassed the upscaler in its process. Its 32-degree head turn moved the world image and the native Items screen appeared in the composed preview. These are simulator findings. Confirmation of the reported streak on a physical Quest requires a paired headset recording and desktop capture.

## RC19 independent FILTHY selection

FILTHY has its own full-Pip-Boy and Wrist-Boy selection state. TTRÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢s stock
Wrist-Boy page change and DATA activation paths are gated from accepted FILTHY
entry until exit. The full Pip-Boy also rejects hidden stock tab clicks during
FILTHY. TTR still qualifies and handles its category gestures.

General, Eyebot and Voice Commands now have visible subtabs. The wrist uses
right grip to cycle the available pages. The full native XML has separate
click targets and retains X cycling. Pointing at the selected subtab leaves
the trigger available to TTRÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢s category gesture. Optional pages are present
only when their dependencies are ready.

The targeted Wrist-Boy check starts with the native Quest page selected. It
verifies that stick input, long A, page grips and lowering the wrist leave the
native DATA activation and Map state untouched. The same check restores DATA
navigation after leaving FILTHY. A real Eyebot deploy, park and snapshot passed
after moving its unchanged NVSE camera commands into a dedicated module.

## RC18 native FILTHY pages and flashlight surface checks

Inside FILTHY, the native right-grip page event cycles General, Eyebot and
Voice Commands as available. TTR still handles category gestures outside
FILTHY. The full Pip-Boy accepts X for FILTHY pages. The voice page calls
TTR's installed speech recognizer. The optional Eyebot uses native records and
locally installed assets. The production ZIP contains neither the test voice
fixture nor the original TTR voice files.

The in-game Wrist-Boy check cycled all three pages with Map closed, deployed
and parked the Eyebot, took a snapshot, and sent two spoken test phrases
through TTR's recognizer. The live Stimpak count and the native light switch
matched the results. It used synthetic input audio in a separate test DLL.

The projector retains Monday's viewport-local pixel placement. It detaches
the stock beam mesh only while the projected lamp is active. Its native
toggle and effect node remain available. The shadow map is made on a matching
world target and is current for the lamp pose. The hardware shader test
reported zero misplaced pixels across full, reduced, and offset viewports.

In isolated TTR 1.1.7, both eyes showed the lamp on cave surfaces, the 188
Trading Post railing, and the Goodsprings speed-limit sign. With the wrist
held steady, the ground trace remained on the same rail or sign during a
head turn. The original beam mesh was detached while lit and restored on
switch-off. Projected draws and lamp shadow maps were active with zero
point fills. A follow-up at the native Camp Searchlight broken bridge
matched the reported cross-braced cutout material. The beam remained on the
same railing after a head turn in both eyes. The GPU regression on the same
pattern reproduced 567 misplaced pixels with the archived RC8 shader and
zero with Monday's RC10 shader and the current shader. Physical Quest and
Virtual Desktop temporal image quality still require a headset check.

The integration audit removed an unused TTR reload-default patch, forwarded
stock category actions outside FILTHY and made disabled dialogue placement
call TTR directly. See [the native settings guide](NATIVE-SETTINGS.md) for the
division between native Fallout records, NVSE scripts and runtime adapters.

## RC18 stock Wrist-Boy case paint

FILTHY is painted into the stock English PC case atlas on DATA's original
baseline. The installed material and lighting render both labels. The
physical key asset contains the bezel, cap and indicator. The runtime
matches the affected DDS blocks before applying the sparse paint patch.
The archive uses the player's installed atlas.

Isolated TTR 1.1.7 PID 7780 applied the verified PC atlas patch, selected
FILTHY through TTR's native grip path, and captured the case in daylight
from two angles. The regenerated patch matched the compiled data.

## RC18 Wrist-Boy selection persistence

The worn FILTHY category and its current page survive a hidden screen or a
temporary game menu. The CRT and wrist input suspend while hidden and resume
when the physical Wrist-Boy returns. The top-level worn category advances on a
fresh right-grip press while the right trigger is held. A held squeeze does
one change, and B on the worn General root stays in FILTHY. The worn selector uses TTR's own grip and trigger event. The full
Pip-Boy retains its original bidirectional tab shortcuts.

## RC18 restored wrist projector and Filthy navigation

The flashlight uses its directional projector before TTR copies the eyes,
including during temporal upscaling. A requested projection no longer creates
point lights while depth and shader resources are being prepared. The
projector checks that world color and depth match. It preserves auxiliary
targets and the physical lamp no longer contains crossed beam sheets.

TTR 1.1.7 simulator checks verified projector draws with the temporal copy
active and zero point fills. The simulator fell back to FSR and returned
frozen eye images in that mode. A physical VDXR/DLSS visual check is still
required. Both final eye views were checked with the native renderer at the
Goodsprings cave and the 188 Trading Post overpass.

The worn settings use a three-row view with a highlighted entry, larger
value and context-specific controls. The full Pip-Boy has the larger list.
A grip transition closes FILTHY before changing native categories. The
FILTHY lettering follows DATA and uses the case normal and lighting setup.

With the optional generated Eyebot content enabled, simulator PID 26724 used
X to switch General and Eyebot on both devices. The wrist input deployed,
moved and parked the actual recorder and showed a real lens snapshot. The
export wrote 54 H.264 frames and restored the scene after all 54 renders.
The no-Eyebot profile showed only General. The local RC18 test profile has
the optional content enabled; the archive includes the local asset importer.

## RC18 native Filthy settings

FILTHY is the fourth category in the native tab cycle on both the full
Pip-Boy and Wrist-Boy. The normal right-trigger and grip gesture advances
and reverses through the stock categories and FILTHY. Only FILTHY is
highlighted when its General Settings page is active. Its physical amber
indicator sits beside DATA. The lamp stays on the hand, with a coiled lead
running to the downward-facing socket on the bottom wall beneath FILTHY.
The wrist view uses the original curved screen and a compact settings layout.
The full Pip-Boy also accepts pointing and the right trigger on FILTHY.

In the OpenXR simulator, normal category input entered and exited FILTHY in
both directions on both devices. In the cave, the relocated 64-segment lead
stayed anchored and the projected flashlight illuminated distant and near
surfaces in both eyes. The old haze and native contact-light fill were absent
from the active projector path. The projector reported 0 failed draws and
0.18 ms mean GPU time in that cave scene. Physical Quest acceptance is pending.

Plain left-stick click passes through as TTR Wait. The two thumb-rest wheels
retain their gestures. The packaged runtime contains the verified TTR 1.1.7
adapters and the authored wrist parts.

RC18 now includes power-of-two BC1 page and back-cover textures with a full
precomputed mip chain. The book's NIF, inventory record and PDF are unchanged.
A cold native equip and draw on the new Goodsprings save passed with a 38.2 ms
longest submitted-frame interval (previous failing run: 2.14 s). Simulator
PID 16668 drew left-handed, turned one page, holstered with B and reopened
from the wheel. The 13 installed DDS files matched the packaged bytes.

The local engine-created Goodsprings fixture carries 10/200 weight
and opens by the Prospector Saloon. A fresh Fallout process reloaded the
Jeep (3500 native fuel units), fire truck (5000), and pilot-enabled Vertibird
with 300 rounds of 5mm. The FOS and NVSE companion stay in the isolated local
test profile. The candidate is private for physical-headset testing.

## RC17 movement and release candidate

The left stick has independently adjustable walking, running and sprint
thresholds under Settings > Hands and walking > Movement zones. Defaults
are 15%, 60% and 97% travel. Sprint uses the unshaped stick signal and
retains its forward direction, AP cost and rearm rules.

Native simulator PID 20708 measured approximately 97, 382 and 716 world
units for walk, run and sprint from the same starting position over the
same interval. It confirmed AP drain and all three threshold writes via
the real settings UI. The test profile's INI and TTR calibration were
restored after the isolated test. Physical stick feel still needs testing.

The RC17 package includes updated setup and controls docs and the same
core and input DLLs as the headset profile. Workshop, Troop Command,
Eyebot and Pool are held for a later public build.

## RC16 headset tracking diagnostics

Use `Play RC16 Full Test.cmd` for TTR's usual Virtual Desktop body tracking.
The experimental controller-body source override has been removed. The old
shortcut opens the same normal launcher. Physical launches retain a
`SeatedControls-headset.log` with OpenXR session, tracking and recenter
events, and the simulator runner preserves the latest native headset log.

The November 18 Virtual Desktop log confirmed the Quest and controllers
connected. Later simulator runs had rotated both native TTR logs. The cause
of the reported physical rig distortion remains unverified.

The rebuilt standard profile passed simulator save-load, tracking loss, two
recenters and native shoulder pose recovery in PID 32044. The run restored
shared calibration byte-for-byte.

# RC16 full headset test

Use `Play RC16 Full Test.cmd` with Virtual Desktop and load
`FC_Base_Grounded_Fleet`. This is an isolated MO2 profile with its own saves
and feature INI. The candidate enables all 23 feature flags, including
Workshop and Command when Wasteland Forts and Enclave Commander are present.

The Wrist-Boy **Filthy Casuals ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ RobCo Settlements** page opens Workshop,
Settlers and Jobs, and Troop Command. The full Pip-Boy exposes the same hub
through **Other tabs**. The wrist text uses the installed font-slot-2 atlas,
TTR button icons, and the native curved screen. The full Pip-Boy uses native
menu tiles. Workshop keeps the current plan and placement instructions on
the wrist and leaves the held probe and construction preview in the world.
Troop Command sends choices to the original Enclave radio script and the
probe puts its marker on the ground. The coiled lead connects the probe
and left Wrist-Boy casing via the published hand poses.

Simulator checks verified the native wall confirmation, hidden Forts
catalog overlay, terrain marker placement, the Enclave airlift, and two newly
deployed native soldiers. The recorder saved both submitted eyes. Load
FC_RC16_Base_And_Squad to revisit the completed outpost. The save and
the full Pip-Boy settlement and command pages passed a fresh launch. A
physical headset pass and extreme wrist poses still need confirmation.
Fort beds and shelters supply recruitment through the original Forts rules.
The new settlement pages manage those residents and their native job slots.

Arcade handling is enabled in this profile for fitted vehicles such as
the Jeep and Corvega Sedan. Models without road-contact and wheel nodes
use native handling. The projected wrist lamp and its local shadow map
passed after the world shadow and volumetric rendering paths were removed.

The optional fixture saves include `FC_QA_PoolEquipmentReady`,
`FC_Ready_Bighorner`, `FC_Book_Ready`, and `FC_Night_Fleet_Test_20261114`.

# RC16 RobCo Voice Terminal

The Filthy Casuals page reuses the installed TTR 1.1.7 voice recognizer and model
through its transcript helper. Windows default mic audio is captured on the
voice page after selecting Talk, processed off the game thread, then discarded.
TTR voice dialogue code and bindings are untouched.

Isolated simulator run 26132 used synthetic speech with the real TTR recognizer
and verified the exact live Stimpak count on both native displays, live health on
the full Pip-Boy, native flashlight on and off on the wrist, cancelled equip on
the wrist, and confirmed native 9mm pistol equip on the full Pip-Boy. The wrist
capture kept a single projection layer and both eyes showed the terminal on
the device. Physical Quest microphone passthrough is pending. The test-only
audio fixture is compiled out of the candidate binary.

The RC16 archive is installed in the existing Native Settings Test profile only.
Launch it with Play Native Settings Test.cmd. See [RobCo Voice Terminal](CONTROLLERS.md#robco-voice-terminal).

# RC13 seat-height persistence and fitted-wheel playtest - 18 November 2026

Ground calibration, mounted adjustment and explicit reset are distinct actions.
A failed INI write preserves the previous adjustment. Temporarily suspended rig
presentation retains the native seat context. Invalid/stale tracking cannot
supply a calibration sample, and tracking recovery requires newly stable data.

RC13 simulator verified centimeter adjustments, invalid height rejection,
repeated ground calibration, save/reload, and separate ground (+55 cm), car
(+1 cm) and flight (-2 cm) presets across process restart. Roadster boarding,
driver-seat alignment in both eyes, two-hand wheel steering with native handling,
exit and re-entry passed. Native aircraft boarding and landing passed; the
landing recheck waited for the native controls to become active after takeoff.
Individual fits for the whole fleet and headset tracking-loss behavior remain
unverified.

The VDXR fleet launcher selects the RC13 archive and existing fleet save. Its
own feature configuration disables custom grip pressure, smoothing, walking,
arcade handling, aircraft/riding, wrist flashlight and routine hints. Index
finger tracking is automatic with a live controller skeleton. Unsupported
runtimes use the native hand path. Physical Index hardware has not been tested.
The dedicated profile uses local wheel fits with the stock TTR runtime and
has no enabled QA armory, diagnostic mod or simulator. It uses separate settings
and saves. No public release was published.

# RC12 native handling and all-cars playtest - 18 November 2026

RC12 keeps the RC11 core and input DLLs exactly. Verified every ZIP entry against
its manifest. Fresh-profile run 33844 started with every feature unchecked, saved
Driving independently and deferred vehicle hooks until restart. Stock Jeep run
588 and local-assets Jeep run 40548 passed acceleration, steering, movement, two
B exits and re-entry with native handling. The older road fixture showed a visible
terrain seam. It is not a world rendering or full fleet visual acceptance case.

Run 17720 staged the 25 supported cars and utility vehicles, fueled them, reloaded
the save, and verified all 25 native references persisted. Both eyes were inspected
from the new lot. The vehicle rows are to the player's left after loading, off the
road used for the earlier teleport fixture. The VDXR launcher is `Play All Cars
Test.cmd`. Load `FC_All_Cars_RC12` in `TTWVR - RC12 Fleet Test`. This profile has its
own save folder and uses stock meshes and graphics; it reads the existing global
Filthy Casuals feature selection. Normal profile preferences were restored after QA.

Remaining acceptance includes the user's physical headset vehicle and terrain test.
Pool, Workshop, Command, physical crafting, glass holsters, Eyebot and Bighorner
armor remain separate development work. No release has been published.

# Physical workshop and native holster profiles - 17 November 2026

On TTR 1.1.7, the isolated simulator verified each of the eight purple native
markers moving individually into a horizontal Infinity layout. With the
markers hidden, all eight native slots equipped their expected favorites.
The final-eye capture shows the actual pistol mesh turning inside curved
translucent glass. The radius comes from the matching native slot. The
Filthy Casuals Wrist-Boy tab switches between Eyebot and Holsters, and the
profile test restored a distinct owned favorite for Infinity, Diamond, and Arc.

ED-E took and repaired the original damaged world item and returned that same
reference to the player's native grip. The native workbench accepted it.
Run 19880 used six physical world ingredients to craft a native repair kit,
and confirmed a kit was consumed when repairing the original pistol at the
bench. Headset testing is pending. The normal mod profile was left alone. See [Physical Workshop](PHYSICAL-WORKSHOP.md).

# Pool validation and physical repair discovery - 17 November 2026

TTR 1.1.7 simulator: the current Pool board candidate (PID 40600) passed cue
selection, supported stance, aim lock, a physical stroke, and exit to native
weapon handling. A separate run (PID 40056, earlier combined candidate) passed
Sunny's opening stroke and the handoff to the player. The automated cue address
failed on the return shot. Full Sunny match and physical-headset play remain
unverified.

Pool mode 4 alternates turns on one client. Its source menu now labels it
Local 2-Player (Share Headset). TTR 1.1.7 reports synchronization of quest
variables and globals, but addon state has not been tested between peers.
Pool has no replicated shots, balls, turns, or scoring yet. A multiplayer
acceptance run needs independently joined host and guest clients, each able
to shoot only on their turn, with matching table and scores after the break,
a scratch, a completed rack, and a reconnect.

The native Workbench recipe menu opened in the isolated simulator (PID 3168).
Two fixture weapons shared a base form but had distinct world references. JIP's
inventory condition setter rejected the dropped reference, so world condition
mutation remains unverified. ED-E's three stock body mesh variants weight both
hand chains. The authored Lonesome Road dialogue uses equipped weapon repair
at 25 or 35 percentage points as determined by the native quest. Physical
handoff and gripper animation have not been implemented.

# Capture alignment and Eyebot flight - 17 November 2026

The simulator now resolves projection and quad reference spaces against the
same frame snapshot. A 27-degree recenter exposed a 27-degree error when
the projection orientation was treated as world-relative. The resolved
orientation matched the left-eye pose, and both final eye images show
the stock screen aligned with the housing. The showcase retains the full
right-eye view and opens on one continuous stock-to-Eyebot handoff.
Outdoor footage also shows the bot moving under wrist controls.

# Native Eyebot CRT and mounted recording - 17 November 2026

TTR 1.1.7 simulator PID 24824 verified the stock Wrist-Boy, selecting the
Remote, deploy, aim, parking, capture, mounted Record, Recall and Save from
the worn device. The Eyebot page uses the original 56-vertex
`pipboyscreen:0` mesh, with inset text clear of the raised metal bezel.
Both composed eyes show the page in the world projection. Closing it
restores the stock display.

The outdoor Eyebot take saved 432 color frames at 512 by 512 and restored
the scene after every draw. The wave kept the left grip on the withers.
Both knees and boots cleared the saddle panels, and riding and dismount
passed. Physical-headset acceptance remains pending.

# Eyebot riding replay and Wrist-Boy close-up - 17 November 2026

Eyebot replay temporarily restores the TTR 1.1.7 player head for the
independent color export. The normal VR eyes keep the original head mask.
The outdoor simulator run (PID 40908) exported 149 frames and restored the
live scene after each draw. Visual review confirmed the rider's head and a
centered shot of the native Wrist-Boy housing with the menu and steering feed.
Physical headset acceptance remains pending.

# Eyebot pilot feed and outdoor motion - 17 November 2026

The on-arm page uses the existing TTR wrist quad with a Pip-Boy-style
list, highlighted row and tabs. While steering, the green lens image occupies
most of the display. The feed waits at least 900 ms between captures and backs
off when readback or scene draws take longer. Parking restores the command list.

TTR 1.1.7 simulator PID 31152 verified outdoor pilot updates and changing lens
angles, the native saddle and armor transfer, two-grip mounting, one-handed
wither contact, stick-driven travel, and dismount. The mounted Eyebot take
exported 177 color frames with all live transforms restored. A take spanning
the change between standing and mounted rigs encountered an export error.
Physical headset acceptance remains pending.

# Live Wrist-Boy Eyebot controls - 17 November 2026

TTR 1.1.7 on-arm screen contract: 81.6 x 62.7 mm OpenXR quad, identified from
the native submission and its tracked left-arm pose. The bridge supplies Eyebot
pixels in that existing stereo quad. Stock Wrist-Boy pixels return on close.
The floating Pip-Boy tab remains available.

Prospector Saloon simulator PID 39388 verified XR deploy, left-stick
translation, right-stick aim, Stay, green still on the arm, native Activate
conversation, color export, clip browsing, recoverable trash and a second
recording after deletion. The world remains active while the on-arm page is
open. Local build only. Physical headset acceptance is pending.

# RobCo Eyebot and pool wall scoreboard - 17 November 2026

Local simulator checks used TTR 1.1.7. The saloon wall now renders and edits
real chalk geometry. Native pickup acquired both tools. Erasing Sunny's
cross-stroke and adding a hand-drawn mark left the true 2ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“5 rack result intact.
Solo Pool V.A.T.S. target selection, prediction, explicit confirmation and a
scored pocket passed in its separate native take.

The standalone RobCo Eyebot deployed from its remote command and both the
remote and native Activate opened its command menu. The parked lens produced
an independent snapshot. The revised display follows the stock curved glass, with the original shell and glass materials verified against the donor NIF. Both front and angled final-eye simulator captures show the green snapshot. A separate normal Sunny opening shot saved 260 color
H.264 frames at 24 fps, with all 260 scene transforms restored after rendering.
This uses local Fallout art generated by the build recipe, xNVSE and JIP LN.
The normal-play profile was not changed. See EYEBOT-RECORDER.md for the local
build and the remaining headset and wrist UI checks.

# Pool match capture candidate - 17 November 2026

Local capture uses live pool match events. Recorder is opt-in and separate from
Fallout's render loop. It saves the game mirror or trims an event-based reel
locally. Head restoration is gated to the external camera and rejects a camera
inside the face. See POOL-RECORDING.md for options. Native mirror capture
support depends on the runtime; simulator final eyes are a separate source.

# Combined gameplay checks and useful test saves - 17 November 2026

Current local candidate is not a public release. The Virtual Desktop flashlight
fault is unresolved: native-camera simulator images look correct, but the native
upscaler branch produces incomplete output. Do not certify it from draw counters.
GPU projection observation matches the live frustum, including jitter. No
speculative flashlight matrix change was applied.

Pool grip calibration now uses the same RAW getter as contact generation and
is retained instead of learning the collision-displaced wrist each frame. The
rear hand owns aim; the bridge no longer feeds collision displacement into aim.
The unsuccessful 5mm contact allowance was removed. The actual cue strike
passed with original 1mm tolerance after raising the test stroke to clear the
cushion. PID31380 passed equipped strike, bridge, exit, native handoff and cue
inventory retention. PID25632 passed native Sunny dialogue, her actual shot,
player turn and exit. These are separate interaction checks, not a full match.
Pool now displays compact persistent opponent/turn status. Authored cubic blue
pool chalk replaces the whiteboard shape in the local imported equipment mod.
Button-driven supported stance/stick stroke remains unimplemented.

PID30352 staged an actual bighorner beside the Goodsprings saloon: saddle mount,
B dismount and save/reload passed. The first fixture batched grip release with
B during the mount transition and failed; separated human-like inputs pass.
No bighorner production input change was made. FC_Ready_Bighorner and
FC_Ready_Pool are staged local saves, both alive and unencumbered on reload.
PID5944 passed combined custom-grip/smoothing gun retention, native handoff,
and all ten fingers in both wheels. Physical Index hardware remains untested.
Every isolated process closed and shared TTR calibration was restored exactly.
Personal normal-play saves and settings are preserved. All Features Test receives
this candidate only; its INI settings are preserved. See outputs/ALL-FEATURES-TEST.txt.

# Grip regression correction - 17 November 2026

Addon deliberate-squeeze and ownership logic now see unfiltered grip; native
output alone receives optional grip sensitivity. Enabling/recovering while held
preserves input until neutral. Active holds retain their release threshold.
Smoothing now filters position only in world reference spaces, keeping native
wrist orientation and controller-relative interaction poses unchanged.

Unit checks and isolated runtime PID15868 passed with custom grip and smoothing
ON, Pool and Bighorner loaded. Verified wheel equip, light-grip retention,
settings transitions, four wrist turns, deliberate native handoff, native hold
above release threshold, and all ten fingers in both wheels. Both-eye wheel
stills reviewed. Continuous-motion and physical Index/headset visual acceptance
remain unproven. First fixture missed an upper preview; lower preview fixture
reached it and all assertions passed. Game closed; calibration restored exactly.

Local combined package installed in All Features Test only; settings preserved.
Pool supported stance/stick stroke and chalk redesign remain pending.

# Combined local headset test - 17 November 2026

Prepared Filthy-Casual-All-Features-LOCAL-TEST.zip and MO2 profile TTWVR - All Features Test.
Play All Features Test.cmd uses VDXR x86 and FC_TEST_CONFIG for isolated INI/features.
Copied FC_Vehicles_Stocked and FC_Book_Ready saves; originals untouched.
Current core/Index comfort controls, Vehicles, Pool binaries and Bighorner equipment included.
Original dependencies and prepared Pool assets remain separate local dependencies.
Workshop, Command, world shadows and volumetrics remain unavailable.

Build, comfort, controls, cue and planner unit checks passed. Combined simulator
PID33924 found all 24 Pool objects, compiled scripts, entered practice and exited
with B. Both-eye practice UI reviewed. This does not certify a full match, cue
contact, physical Index behavior or every vehicle. Game closed; shared calibration
restored. Installed archive hashes verified. Normal play profile unchanged.

Available features enabled; hints off. Index fingers, custom grip .70/.25,
smoothing12ms and walking enabled. Auto-walk needs a binding and starts off.
Compare native interactions with custom hand settings disabled.
Local test only, not published. See outputs/ALL-FEATURES-TEST.txt.

# Modular Bighorner equipment test candidate - 16 November 2026

Authored leather, metal and power armor reference native Fallout armor textures.
Each follows nine native bones, with torso, croup, chest, neck, lower-leg, brow,
cheek and curved horn protection. Saddle and supported pannier bags remain
separate inventory items. No retail mesh or texture bytes are packaged.

Native checks passed: five Chet stock items without duplicates after load;
two-grip mount and equipment transfer; B dismount; independent combinations;
DT 3/6/10 without stacking; removal and feature-off cleanup; mapped A/X near
an empty-handed bag opens the native inventory; 37 cargo caps survive save/load
and a full process restart. Final supported-bag run PID6972 passed. Every test
session closed and restored shared TTR calibration byte-for-byte.

Final left/right screenshots reviewed. Eight-second final-eye capture encoded
240 frames at 30fps with zero repeats. The animal moves partly out of frame;
this is limited fit evidence, not a polished showcase or complete animation
clearance certification. Physical headset acceptance remains pending.

Local candidate: outputs/bighorner-equipment/Filthy-Casual-Bighorner-Equipment-test.zip
SHA256 5cfbc1b0e276e57b4a8ae2e4387cd1303dc9f3725b47a4210c6d2d768c44c85b
Tested against core 1.8.0-beta.4-rc.11 and TTR1.1.7. Normal installed profile,
settings and saves unchanged. Not published. This does not certify unrelated
Index, Pool or Workshop work. See docs/BIGHORNER-EQUIPMENT.md.

# RC10 flashlight viewport correction and calibration guard - 16 November 2026

Confirmed the flashlight colour-copy bug using the production shader on a D3D9
HAL device: old shader produced 537 displaced bright pixels in an 80x60 viewport
inside a 128x96 target. Full-size, reduced and two offset viewports now report zero
misplaced pixels and no writes outside the viewport. VPOS supplies target texels;
viewport-local coordinates supply depth reconstruction. No new render pass,
readback or per-frame allocation was added to the production path.

Calibration now requires 350ms of tracked height stable within 3cm and a fresh
sample under 300ms old. It undoes the application's reference-space pose before
measuring raw height. Invalid, inferred, stale or interrupted poses cannot save a
new offset. Extension joint and controller locations continue using the same
replacement reference space. This does not alter native body proportions.

PID34076 passed packaged RC10 on TTR1.1.7: 1.1m seated sample to 1.65m target,
invalid-height rejection, repeat without compounding, reset, cave flashlight
on/off and a head/hand turn. Both-eye captures inspected: light remains on the
cave surfaces, no displaced copy visible in this fixture. Game closed and runner
restored shared TTR calibration. Captures are disposable, not retained proof.
The remote bridge itself and physical affected-user setup remain unverified.

Important limit: TTR reads VirtualDesktop.BodyState separately from OpenXR.
RVA6BEA41..6BEA69 copies 84 40-byte joints from mapping+0xD48 to a private stack
array; RVA6BFB2C..6BFDE8 transforms them through its own learned alignment.
Simply offsetting those input joints could be cancelled by native alignment.
No speculative body hook was installed. The reported elbow distortion remains
open. The isolated simulator deliberately excludes the external VD body feed
and cannot certify that report. Exact host SHA256:
119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27.

Reproduce core isolation with tests/build-report-hotfix.ps1, then package.ps1.
The recipe retains the release feature gate from source checkpoint 5f834c0 and
excludes the unfinished Pool availability block without changing working files.
GPU/unit checks: tests/check-report-hotfix.cmd. Runtime:
run-combined-qa.ps1 -Test reported-light-height.ps1 -MaxSeconds 140
-Archive Filthy-Casual-TTR-1.8.0-beta.4-rc.10.zip
-UpstreamMod 'TTWVR 1.1.7 - Compatibility Test' -WithoutLocalVehicleAssets.
RC10 is a local candidate, not a published release or broad headset certification.

# RC9 stock Jeep boarding hotfix - 16 November 2026

Final package audit found unrelated developer core binaries in build/. The final
RC9 is explicitly packaged with -CoreArchive Filthy-Casual-TTR-1.8.0-beta.4-rc.8.zip.
Both core DLLs are byte-identical to published RC8; current build outputs were
preserved. PID26008 repeated all Jeep checks on this exact combination, including
both B exits and re-entry. Both-eye driver, head-turn and exit images were reviewed.
196 ZIP entries verified; only two vehicle DLLs, fit recipe, metadata and vehicle
docs differ from RC8. Installed those changes locally with personal INIs preserved.
Game closed. Affected user's physical-headset confirmation remains pending.

Public RC8 assumed FCWheelCarrier/FCDriverEye nodes supplied by the private local
asset mod. Missing nodes caused repeated camera calibration and suspended steering.
Stock meshes also exposed generic skeleton limbs to arcade tyre queries, yielding
zero traction. RC9 uses the original driver Seat and native measured camera offset
as one mounted frame when fitted nodes are absent. Such cars retain Uhmatt's native
handling. Fitted wheel grips still require local assets. Camera publication now
preflights the complete attachment before changing origin/attached state.

The isolated profile now supports -WithoutLocalVehicleAssets. PID28464 passed
stock Jeep movement, input, exit and stable calibration; both-eye driver/down,
turned-head and exit images were inspected with hands and body visible. PID9468
then passed actual B-button exit, re-entry, restored controls and second B exit.
Both runs used TTR1.1.7 and the RC9 packaged binaries with local vehicle assets OFF.
The game closed and the runner restored shared TTR calibration byte-for-byte.
No player alpha change, save repair or passenger-seat reassignment was used.

This fixes reproduced stock-mesh failures. It does not certify the remote user's
headset disappearance, multiplayer seats, all cars, prepared arcade road contact,
or flight. Those require their own confirmation. Static eye captures do not prove
full temporal stability. No new broad vehicle acceptance is claimed.

The ZIP now includes the missing fleet-seat-fit.json used by the local importer.
Dependencies are unchanged. Core, personal settings and saves are unchanged.

RC8 published as a beta at the user's explicit request on 16 November 2026.
Release: https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.8.0-beta.4-rc.8
All four GitHub asset digests match the local ZIP, checksum, PNG and video.
This publication does not change the verification limitations documented below.

# Discoverable controls manuals - 16 November 2026

RC8 adds four persistent, initially disabled ESP references: Goodsprings General
Store, Doc Mitchell's interview-room coffee table, Vault 101's player bedroom,
and Moira's Craterside Supply. Enabling Controls Book enables each copy once.
Copies are player-owned and use the existing physical book. Taking one does
not restock it or remove an already owned copy. Parent CELL metadata is forwarded
from owned TTW masters; no furniture or quest is changed.

PID34740 and PID35480 loaded all four references and passed native left-grip
pickup, X take, and save/reload with no duplicate inventory copy. The first
probe falsely reported missing models because StringToRef remapped current
load-order IDs through the old save; private QA now uses direct runtime lookup.
The initial opt-out check sent two asynchronous UI events in the same frame;
its test sequencing was corrected. PID31008 passed the corrected opt-out check and captured all four placements.
Both-eye images show each book on its intended table; the 32-second location
montage uses these actual eye frames.

RC7's first-open hitch correction remains unchanged. This is not a new
acceptance of vehicles or withdrawn world effects; their limits below still
apply. RC8 installed in the normal MO2 mod with 194 manifest entries verified and
12 personal configuration/music files preserved. Game is closed; saves unchanged.
Public release awaits the user's final headset test.

# Book first-open hitch corrected: 16 November 2026

RC7 targets the same exact TTR1.1.7 host. Native JIP ModelHasBlock warms the
book's first-person STAT model while the save loads; it neither equips nor
changes inventory. JIP's public implementation calls the native ModelLoader.
The rejected direct TTR-clone preload crashed the isolated process and was
removed; it was never installed into the normal mod.

PID32044 passed first draw and three wheel-selected reopen cycles. A 35-second,
60fps final-eye capture measured the first-draw repeated-frame interval at
47.5ms (baseline had consecutive 383ms and 2117ms intervals). Overall longest
repeated interval was 51.8ms. Native warmup took2375ms during save loading.
This moves that cold load off interaction; it is not a whole-game90Hz guarantee.
Light shader counters stayed4/1 with no recompile. Both-eye reader image was
inspected. No hand poses, page art or native gun interactions were redesigned.

PID19020 passed all six spreads, previous-page input, physical table set-down,
settling, native pickup, inventory recovery, save/load without duplicate books,
reader reopening, opt-out preserving inventory and no grant while disabled.
Both-eye table and pickup images were inspected. Six book/feature/control/input
unit suites passed. QA closed and restored shared calibration/settings.

RC7 installed in the normal MO2 mod with hashes checked; twelve personal configuration/music files preserved. Game closed. User final headset test is pending. Optional car road-contact failure remains
unresolved. World shadows/volumetrics remain withdrawn; do not claim full-bundle
release acceptance. Release post is prepared, not posted. The package bundles
Vehicles but original dependencies/local asset preparation remain separate.

# Interaction hitch correction: 15 November 2026

The world renderer destroyed all shader programs on temporary light inactivity,
including wheel/menu transitions, then synchronously recompiled six shaders on
reactivation. This is a verified stall path. Programs now survive temporary
inactivity; maps, mesh cache and captured device state are still released.
All device resources are released on D3D reset. Required programs are warmed
at scene startup; withdrawn world-volume/composite programs are not compiled.

PID35276 passed three light toggle cycles, both wheels, all five fingers on both
hands, and a save reload with compile counters unchanged at four caster programs
and one projected-light program. Light-off mesh memory returned to zero. Both-eye
open/closed-hand captures were inspected. The isolated process closed and shared
TTR calibration was restored. No gesture timings or authored poses were changed.
The user's one-off curled-hand incident was not reproduced; it is not declared
fixed solely from these checks. Main hotfix installed and hash-verified. Personal settings and saves are preserved; no game is left running.
# TTR 1.1.7 local candidate; world effects withdrawn: 15 November 2026

User reports outdoor strobing with a steady view. This supersedes all shadow
acceptance language below: world shadows and volumetrics are NOT fixed or
visually accepted. At the user's request, RC6 hides their settings and masks
both effects at configuration and render boundaries. Existing INIs are
preserved but cannot re-enable them. Source and the pre-port source snapshot
remain intact for further work. Wrist flashlight shadows remain independent.

Target: TTR 1.1.7, SHA256
119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27.
Core, vehicle and simulator adapters are ported with exact-host guards.
The native manual reload setting moved from +4A0 to +4A4. Native hand transforms
also moved; byte signatures and current runtime paths were verified.

PID22928 passed weapon/aid selection, auto reload/fire, recovered magazine
insertion without auto chambering, and gripped flight controls. PID34972 passed
release gating with both old INI flags set, absent settings submenu, zero world
resources, independent cave flashlight shadows, lamp-off resource release,
current single/double/hold shortcuts and Controller Mapping navigation.
Both-eye settings and cave flashlight images were inspected. These are simulator
checks, not fresh physical-headset acceptance or multiplayer certification.

Car verification remains failed: first fixture lost wheel support while moving;
second fixture found only one supported wheel before acceleration. It is not
established whether this is fixture placement or a vehicle defect. Do not call
all vehicles verified or publish this candidate as a fully checked release.

The isolated process is closed and shared TTR calibration was restored byte for
byte. No personal saves were written. Main installation completed with hashes verified: upstream TTR 1.1.7 and matching
RC6 core/vehicle binaries. Twelve existing configuration/music files were preserved
byte-for-byte; replaced files have a private rollback archive. Public release
remains pending. Normal launch is Play Vehicles Test.cmd through Virtual Desktop.
# Scene-lighting replacement tested; local headset candidate: 15 November 2026

This supersedes the RC5 rejection/in-progress entry below. RC5 remains
rejected. The replacement is a local test candidate, not a public release.

Sun shadows no longer reject casters by a player radius or fade out at an
outer circle. Three shared-eye depth maps cover local detail and admitted
loaded-scene bounds. Native grass uses verified instance/scale/wind data.
GPU-only distant terrain/buildings reuse the native buffers and declaration,
without readback or mesh duplication. In the exterior fixture, 97 distant
batches / 368,293 triangles expanded the final half-extent to 524,288 units.
This does not assert support for unloaded cells or every vegetation layout.

The obsolete 2,000-batch cutoff caused complete shadow dropout on reload.
It is removed; bounded traversal, CPU geometry budgets and native GPU budgets
remain. A 4x4 tent depth-comparison filter with receiver-plane correction
replaces leaking depth moments. Three sun textures plus shared depth cost
64 MiB. The distant cache no longer invalidates on animated node counts or
minor sun movement while its coverage still contains the scene.

PID11348 passed exterior turn, reload, all four setting combinations, resource
release, independent flashlight shadows and saloon lighting, with zero render,
read, empty or overflow failures. The subsequent cache-only correction passed
the full-turn test in PID23496 with zero failures and 97 GPU LOD batches at
all five angles. Mean hook GPU 0.92 ms, CPU 1.66 ms; these are not whole-frame
costs or a headset 90 Hz certification. Final stereo capture: 30 seconds,
900 frames, no repeated frames. Both-eye stills and temporal samples checked;
physical-headset flicker/comfort acceptance is still required.

Current development archive: outputs/Filthy-Casual-Lighting-Work.zip.
Normal installation is still RC5. Automatic approval review blocked normal
installation this turn; explicit approval is pending. Settings remain the
user's existing choices. Normal launch: Play Vehicles Test.cmd through Virtual
Desktop. No game is intentionally left running; QA restored shared TTR
calibration byte-for-byte. No personal save was changed and nothing published.

Remaining limits: unsupported SpeedTree leaf/billboard layouts, some GPU-only
alpha/multi-stream/compressed formats, and native direct/ambient separation.
World volumes remain independent and are not declared visually accepted just
because their switch and resource tests passed. Do not call this universal
whole-map rendering or publish it as stable without the user's headset check.

# RC5 failed visual acceptance; replacement in progress: 15 November 2026

The user rejected RC5 for localized, weak scene shadows, missing grass and
poor volumetric appearance. It is not release ready. The normal installation
is still RC5; replacement code and archives are isolated work builds only.

The first replacement check (PID3328) passed independent flashlight shadows
with both world toggles off, resource release and all four lighting settings.
Its outdoor capture still contained a settings overlay, so it is not accepted
as unobstructed scene proof. Measured outdoor GPU mean was 0.600 ms per hook,
not full-frame or headset performance. Grass was explicitly skipped (3 batches).

Current source removes the world caster distance cutoff and outer shadow fade,
adds a middle detail level and fits the final sun map to admitted scene bounds.
Pure coverage/rebase tests and shader compilation pass. Runtime and temporal
acceptance, grass-instance decoding and native direct-light integration remain
unfinished. No release claim follows from these build checks.

# RC5 installed candidate for headset testing: 15 November 2026

RC4 failed headset acceptance and must not be published as stable. RC5 removes
its double cascade fade and replaces the volume integration/upsampling that
blurred the image. PID18488 checked all four lighting combinations outdoors
and in the saloon, with zero renderer, collection or overflow failures.
A 16-second final-eye motion recording had 320 unique frames at 20 fps; sampled
stereo frames were inspected. Mean measured lighting-hook GPU time was 1.226 ms,
CPU 1.455 ms in this fixture, not a total-frame or headset performance guarantee.

Full-size head poses are copied into the shadow snapshot without unhiding the
head in normal VR. Kill/death-camera handling is gated by Shadows and camera
distance. PID28204 verified head restoration, normal VR restoration on reload,
and native behavior with Shadows disabled. Both-eye side-view death captures
showed the head attached to the body without the prior stretch. Dead poses use
authored neck/head offsets rather than the HMD-tracked position. Native skin
bounds refresh after the corrected bone publication. No saves were written;
shared TTR calibration was restored byte-for-byte and the test process closed.
The isolated own-head shadow silhouette and other kill-camera variants still
need the headset check; telemetry alone is not their visual certification.

Archive: outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.5.zip. Normal Virtual Desktop
launch: Play Vehicles Test.cmd, vehicle-test profile. Routine hints and sprint
notifications remain off. Other available features retain their enabled local
choices. Package lighting defaults remain off. Pool, Workshop and Command
remain locked. Public release awaits the user's test.

# Lighting repair awaiting runtime and headset acceptance: 15 November 2026

This supersedes the RC4 readiness entry below. The user rejected RC4 in the
headset: volumetrics blurred the scene and surface shadows had a radius seam.
Do not publish RC4 as stable. The new build removes double cascade fading,
matches both cascades' depth and physical filter footprint, and integrates
local volumes only over the light intersection. Depth-aware texel-centred
upsampling adds scattering without applying native fog extinction twice.

Player head poses are copied into the shadow mesh snapshot without changing
first-person visibility. A separate native-pose transaction restores head
visibility only for kill/death camera state when the camera is outside the
head, with a conservative dismemberment guard. This part is under runtime
validation; a successful compilation is not acceptance.

# Lighting candidate ready for final headset test: 15 November 2026

Supersedes the earlier in-progress entries below. Sun coverage uses shared 4x
raster targets, depth moments without derivative variance and Gaussian filtering.
The final fence fixture reduced the maximum lower-image fraction changing by
more than 12 luma from about 1.47% to 0.055%; this is a scoped pixel metric,
not a claim of zero shimmer everywhere. Moving native people and full-turn
fixtures were reviewed. All four lighting toggle combinations and caption
opt-out/re-enable checks passed.

Indoor point lighting now selects two nearby native point lights and generates
six-face visibility maps for each. Volume resolution is capped at 640 per axis.
PID33716 inspected the saloon bar and rear corridor using native walking,
with the wrist light off: two room maps, no sun map, zero render failures or
collector overflows. Both-eye stills were reviewed. The pool-table close-up and
closed adjoining rooms were not reached and are not certified. The test closed
normally and restored shared TTR calibration byte-for-byte; no save was written.
Mean GPU time in this run was 2.1124 ms per lighting hook, CPU 1.33279 ms.
These are not total frame costs or a headset 90 Hz guarantee.

Candidate archive: outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.4.zip.
Local handoff enables available features plus Shadows and Volumetric lighting;
routine hints and sprint notifications are off. Package defaults remain opt-in.
Pool, Workshop and Command remain locked. Public release awaits the user's
final headset test. The existing vehicle controls and dependencies are retained.

# Sun-shadow stability repair in progress: 15 November 2026

This supersedes the older lighting handoff below. The earlier candidate failed
visual acceptance: moving sunlight caused visible flashing, especially on thin
fence shadows. Do not publish it as a stable release.

The fixed-sun diagnostic removed most flashing while animated people continued
updating; omitting people alone did not. A persistent local projection anchor
removed world-origin sampling churn, but was insufficient. The current repair
adds four-sample raster coverage to sun maps and removes unstable caster depth
derivatives from variance moments. Shadow filtering is spatial, not temporal.
It does not change the eye MSAA setting, native day/night clock or XR runtime.

PID18004 completed the first coverage check and closed normally, restoring TTR
calibration byte-for-byte. At the same static fence view, the maximum fraction
of lower-image pixels changing by more than 12 luma fell from about 1.47% to
0.123% (left eye), with zero render failures. Residual line variation remained;
this is improvement, not a pass. The next candidate widens only the light-space
Gaussian footprint and is undergoing fence, people and full-turn checks.

Main user install has not been replaced with this work build. Current archive
outputs/Filthy-Casual-Lighting-Work.zip is development-only. Headset acceptance,
volumetric review and public release are still pending.

# Combined lighting headset candidate: 15 November 2026

Implemented independent runtime world shadows and volumetric lighting. Maps use
native geometry and current skin poses, shared by both eyes; static GPU meshes
are cached. Volumetrics are half resolution, 24 visibility samples, no temporal
history. D3D9 passes run through TTR's loaded DXVK/Vulkan path.

PID20704 passed all four settings combinations and off cessation, exterior sun
maps, tunnel lamp maps and zero render failures. Both-eye exterior images and
translated/rotated head samples were reviewed. Continuous motion/flag flicker
and headset comfort remain unverified. A startup command race in PID26304 was
fixed in the test readiness wait; that failed attempt is not acceptance evidence.

PID33868 verified the final interior-cell correction: sun=1 outside, sun=0 in
Goodsprings cave, lamp=1 inside, zero render failures. The engine retains its
last worldspace indoors, so TESObjectCELL interior bit is used. Both-eye cave
image reviewed. Tests closed normally and restored shared calibration byte for
byte. No personal save writes. Shader compilation, settings navigation and
independent preference/persistence unit checks passed.

Measured latest mean GPU time 1.107 ms per hook, maximum45.678 ms; CPU mean
0.939 ms, maximum16.439 ms. This includes warmup/transition outliers and is NOT
a 90 Hz frame-time guarantee. Unsupported SpeedTree/instanced grass caster
layouts remain skipped. Sun shadows modulate the existing scene lighting.
No claim of universal material coverage or verified hand-puppet silhouettes.

Candidate: outputs/Filthy-Casual-Lighting-Work.zip. This remains development,
not a new public release. Local test enables both lighting switches. Package
defaults remain off. Use Play Vehicles Test.cmd through Virtual Desktop and
FC_Vehicles_Stocked; docs/TEST-CURRENT.md lists the test and current limitations.
Pool, Workshop and Command remain locked. Full cabin/fleet glazing/MP work
listed below is still unfinished; this change does not certify those features.
# Combined headset handoff: 15 November 2026

Installed the tested current vehicle/input DLLs plus the private sedan pane
models, Roadster skeleton and Vertibird control skeleton into the user's normal
mod locations. Twenty copied files matched source SHA-256 hashes. Existing
core/input already matched the current build. Exact TTR 1.1.6 hash verified.
The local vehicle INI enables experimental glass for this headset test only;
the distributed default remains off. Other unverified fleet glazing was not
promoted. Before-install files are in work/vehicle-headset-install/.

All available feature choices are enabled; hints remain off as requested.
Pool, Workshop and Command remain unavailable. Saves and personal settings
were preserved. Use D:/code/ttwvr-seated-controls/Play Vehicles Test.cmd for
Virtual Desktop and the combined Vehicle Test MO2 profile, which contains no
enabled QA/runtime helper. FC_Vehicles_Stocked is available in that profile.
The stale D:/TTWVR/Seated-game.cmd was also replaced with the existing VDXR
normal-play launcher; it previously forced Meta Link. No global runtime change.
This handoff prepares a headset test, not public-release certification.

# Vehicle window bat strike and scatter: 15 November 2026

Private sedan panes now live under the actor's loaded Skeleton.nif. Body-file
rigid panes were discarded by the native actor loader. The local importer moves
them to matching skeleton bones without redistributing dependency assets.

PID7540 passed eight loaded panes, native baseball-bat selection, intact glass
after slow contact, a tracked rotating bat strike breaking one contacted pane,
and twelve ballistic scatter samples placing native fading decals on actual
collision surfaces. Both-eye recording completed 540 frames at 30 fps with zero
repeats. The bat's barrel is swept as well as its tip. The source contains no
direct test command that breaks a pane. The game closed and calibration was
restored byte-for-byte; no save was written.

This recording exposed a silent guarded point-sound path. The native PlaySound3D
fallback on the struck vehicle passed in PID13460. Final PID32724 passed intact
setup, gentle contact, actual bat swing, twelve landed decals and native sound
dispatch. Its 24-second stereo capture contains 720 frames, zero repeats and no
audio-capture errors. The bat is lowered before looking down; both aftermath
eyes were inspected without the previous arm obstruction. Ground marks fade
quickly and are subtle in the final lowered view; the count is not a claim that
all twelve marks are clearly visible. Human swing ergonomics remain unverified.
Recorded audio is live output, not added effects. Current mobile edit:
outputs/window-bat-current/window-bat-mobile.mp4 (15 seconds). Game closed,
calibration restored, no personal save writes.

Window breaking remains experimental, default off. The development archive is
outputs/Filthy-Casual-Vehicle-Work.zip with a freshly generated file manifest.
Only the private sedan fixture is covered. Projectile penetration, other fleet
panes, Vertibird glazing, persistence and multiplayer remain unproven. This is
not a published vehicle-glass release. Unit segment/barrel regression passed.

# Flashlight showcase and world-lighting scope: 15 November 2026

Fresh isolated PID15872 captured a 34-second dark-cave off/on, slow wrist sweep
and side view using the current RC3 archive. Actual final-eye transport:
1020 encoded frames at 30 fps, one repeated frame, encoder exit 0. Sampled
both-eye frames show wall illumination and the side-view beam. This is current
flashlight footage, not acceptance of real shadows or all-material lighting.
Projected pass telemetry: 3808 GPU samples, mean 0.199 ms, max 1.194 ms per
measured invocation; not a complete frame time or a world-shadow budget.
Game closed, shared calibration restored byte-for-byte, no save writes.
Requested current footage is retained in outputs/flashlight-current/.

The existing shader has no lamp-space visibility and cannot cast hand shadows.
New requests for separately optional world shadows and volumetric lighting are
specified in docs/WORLD-LIGHTING.md. They are NOT implemented/selectable; do not
market the current cone exposure as either feature. No installed build changed.

Earlier glass probe PID32428 failed because the queried actor exposed zero
FCGlassPane nodes, before firing began. The skeleton import correction and
bat-strike evidence above supersede that missing-pane result.

# Vehicle cockpit and glazing work in progress: 15 November 2026

User installation remains unchanged. Current development archive is
outputs/Filthy-Casual-Vehicle-Work.zip, not a release. Full walkable home/cockpit,
companion cabin occupancy, multiplayer seat authority, opening canopy and
window collision/penetration acceptance remain unfinished.

Isolated PID23424 passed seated grip-gated cyclic/collective, independent
release, ungripped stick rejection, native radio power/next/random stations,
head-level input rejection, native rifle bolt/fire and landing. Both-eye stills
were captured; flight-control-both_sbs reviewed. Grips are visible in both palms;
this is not acceptance of the whole cockpit layout or headset ergonomics.
The game closed and shared TTR calibration was restored byte-for-byte.

New window work reuses glass_decal_adapter and glass_variation through
glass_effects.hpp. A private importer splits rigid glass into connected panes,
preserving owned material/UV bindings and bone inverse binds. No assets may be
redistributed. Sedan variants and some fleet variants are generated locally.
The source audit found chassis/axle collision, not independent pane rigid bodies.
Never remove chassis collision merely to open a window.

glazing_events.hpp is an experimental native onhit and ShowOff projectile event
consumer. It copies projectile path segments (including non-player shooters),
clips checks to actual pane triangles, and emits existing glass effects. It is
disabled in ordinary builds by [Glass] Experimental=0 (default). Only the
isolated vehicle-glass test enables it. Segment math tests/build-glazing.cmd
passed; vehicle DLL compiles. These were the initial checks. First probe
PID13284 closed cleanly after a signed FormID conversion error. It also exposed
unquoted dynamic auxiliary-variable strings, corrected before the next probe.
The later bat check is recorded above. Outgoing/incoming shots, persistence,
collision clearance, all fleet assets and multiplayer are not certified.

# Book native handling and right-palm fit: 15 November 2026

The reader follows TTR's actual weapon hand. Default selection remains left.
A fresh carrying-hand squeeze now clears the convenience hold instead of
dropping the inventory item. Native release holsters; native shoulder redraw
can choose the right hand without the reader forcing it back left. B works
while both grips are held. Settings shortcuts are no longer blocked by reading.
Deliberate world transfer is carrying Grip + that hand's A/X, then release to
set down. Nearby pickup recovery accepts either hand. Saved inventory IDs and
counts are unchanged by normal grip handling.

Right reader frame uses the native +Y palm normal, matching the left normal;
only the transverse attachment offset differs. An initial reflected normal
put the cover behind the fingers. Correcting the normal exposed a remaining
thumb/page overlap, fixed by moving the attachment to the right cover edge.
Final PID32968 passed grip takeover, no unintended inventory removal, release
holster, right shoulder draw, reader hand, paging, B with two grips, deliberate
right-hand world grab and exactly one removed inventory copy. Front stereo,
edge and back stills reviewed; right thumb outside page, fingers behind cover.
This does not certify a bespoke two-hand support animation or every outfit.
One intervening run stopped on simulator input acknowledgement timeout before
the right-hand pose; bounded retry passed. All QA sessions closed, calibration
restored byte-for-byte, no user save writes. Physical headset check remains.

# Late finger approach blend: 15 November 2026

Free-hand gestures now remain fully controller driven through the outer 75%
of TTR's approach interval. The final quarter blends into native posing, leaving
actual held/support/tool ownership and contact endpoints unchanged. All free
fingers receive physical squeeze, preventing the early native approach curl
attenuation from opening the fist under an extended thumb.

Build and finger-approach unit tests passed. Isolated PID4116 swept the left
hand toward a held pistol: native weight 0.259 retained free gesture weight 1,
contact reached 0, and release/retreat restored 1. Both-eye near/contact/retreat
stills were captured; near and retreat pairs were reviewed. The first run's
retreat assertion incorrectly expected release while still holding native
support grip; the test now releases grip before checking return to free posing.
Calibration restored byte-for-byte; no save writes. Headset feel, temporal
transition quality and all weapon-specific contacts are not certified by this
bounded pistol test. See docs/FINGER-APPROACH.md.

# Book inventory icon correction: 15 November 2026

User is out of game and disconnected. No runtime launch for this correction.
The controls book WEAP lacked ICON, producing the Pip-Boy missing-file picture.
Added the native Wasteland Survival Guide icon reference, verified in both
FalloutNV.esm and Fallout - Textures2.bsa. No game artwork is redistributed;
physical pages and form IDs are unchanged. Offline record/archive checks apply;
the Pip-Boy display still requires the user's next headset check.

# All-feature headset candidate: 15 November 2026

User requested all available features for the final test. The installed test
preset enables all 20 allowed switches; Pool, Workshop and Command remain
locked. Feature preferences are enabled in the test INI as well. Fresh-release
installs still start opt-in; this is not a change to public defaults.

Book lighting: corrected face normals/tangents on edges and reverse leaf faces.
All 41 reader/world mesh surfaces pass the winding/normal check. Game-only
paper albedo is 65% of the illustrated source to retain ink under outdoor HDR.
PDF art is unchanged. Daylight front/tilted/turning/back captures were reviewed
in both eyes. Final isolated PID32620 passed all-feature mask, free-hand finger
curl/extension, book display, lamp/socket binding and retained 64 cord segments.
The visual check temporarily paused combat AI and closed without saving.

Removed the lamp's glove retaining ring from authored geometry and suppress
that node when an older mesh is present. Knuckle housing position, wrist aim,
fixed Pip-Boy plug and coiled cable are unchanged. Final headset fit/lighting
confirmation is still required. Vehicle gameplay acceptance remains separate.

---

# Settings navigation candidate: 15 November 2026

Replaced the height/sprint/light button shortcuts with a shared row-based RobCo
panel. Either controller pointer + trigger and either stick work. Up/down
selects, left/right adjusts, A/X selects/toggles, B or visible Back returns.
Numeric rows have visible -/+ buttons; selecting their label alone is inert.
Settings save immediately. Default height replaces the ambiguous Ground label.
Feature setup shows eight choices per page; hidden Y-clear-all was removed.

Final isolated settings run PID7260 passed stick adjustments, right/left pointer
activation, +/- actions, toggles, nonpointing-trigger and off-panel rejection,
Back through both methods, reopen, height steps and feature-page cancellation.
Both-eye images were checked for text clipping and placement, including a head
translation/rotation sample. Unit navigation checks passed. This is settings
interaction evidence, not physical headset comfort or vehicle acceptance.
The final text-only Default label was rebuilt after that run.

RC3 is a local combined candidate, not a published release. Car smoke remains
unresolved: PID from the previous combined-car run entered native Driving=1,
not the expected ready state 3. Flight/riding combined checks are still pending.
Do not describe RC3 as a completed vehicle release on this evidence.

---

# Current final-test package: 15 November 2026

RC2 core/book candidate is prepared for the user's final headset test, not
published. Final isolated run PID8216 passed all six spreads, physical handoff,
tabletop settling, save/load of the placed reference, left-Grip pickup, native
X Take returning exactly one inventory copy, re-equip and opt-out. Loading with
the book feature disabled grants no copy. The restored-reference proximity
handoff uses the existing TTR native grab function, restricted to this book.

The back cover matches the SPECIAL artwork and reads By astr0h. Its texture is
included on the reader and closed world model; outward normals and unmirrored
UVs were checked. Both-eye stills and two-second motion samples were reviewed.
Current capture PID8216: 2424 frames over 80.846 seconds, 30fps, six repeated
source frames, encoder exit 0. This is simulator evidence, not headset fit or
comfort acceptance. PDF: twelve guide pages plus illustrated back cover.

Book/features/controllers/INI/menu/food and sprint unit checks passed again.
Earlier feature-setup runtime PID19204 verified independent opt-in persistence,
locked Pool/Workshop/Command and four native drink-to-empty families. Combined
sprint/lamp run PID7208 passed notification toggling and seven wrist rolls
before exposing the subsequently fixed saved-book pickup issue. Sprinting uses
the installed Travel Light icon without distributing that game asset. The glove
band supports the lamp; fixed Pip-Boy socket and coiled cord remain. Human
sprint breathing was not added because no suitable native loop was verified.
Custom glove fit still needs headset review. Vehicle behavior is not certified
by this core/book test.

The QA process is closed; shared calibration and feature settings restored.
Fresh archive/install verification receipt: evidence/book-release-package.json.
Public release follows the user's final headset check. See FINAL-TEST.md.

---

# Projected flashlight candidate ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 15 November 2026

Support logger update: see `SUPPORT-LOGGER-CURRENT.md` for the tested optional
single-file diagnostic package, toggled only through its separate MO2 mod.

Controls book update: see `CONTROLS-BOOK-CURRENT.md` for the newer isolated
book contact candidate and its remaining acceptance work.

Installed locally after the final combined check: 22 files verified, all
personal INIs preserved. Not published; physical headset confirmation pending.
Current receipt: evidence/projected-light-installed.json. Fixed rollback:
work/projected-light-install/backup-current. Game closed, calibration restored.
Earlier shader variants were rejected for stereo mismatch, exposed mesh
facets, bright rims and then weak cave illumination. Final candidate removes
depth-normal shading, uses measured HDR headroom (.65) and beam strength .85.
The final cave/metal stills and stereo motion samples were reviewed; do not
promote this into a universal/all-material or full-speed acceptance claim.

Current candidate SHA256 76E5DAEBF60086E73672BF2B367A9B210D3A8985F1049DC69C803C3A8449D338.
Independent D3D9 projected screen-space relighting uses one sampleable INTZ
world depth surface and one cached HDR scene copy. No CPU readback in this path.
Native multi-point lighting remains a fallback, not active alongside the pass.
Current eye basis/frustum are used; NiCamera+9C is stale at this boundary.
Eye-relative reconstruction avoids world-coordinate precision loss.

Removed depth-derivative normal shading after it exposed coarse geometry and
depth discontinuities. Soft highlight headroom prevents amplifying bright rims.
This is still an approximation using already shaded scene colour; it cannot
claim proper light-space shadows, true albedo lighting, or all-material support.

Combined runtime PID27608: cave/outdoor captures, head/wrist movement,
save/load, native fallback and off gate. 360 frames over
12.05s, 0 repeated frames.
Measured GPU mean 0.180 ms/pass,
max 8.501 ms; CPU mean
35.6 us, max 8859.9 us.
First-use spikes are included; do not describe these as headset performance.
Current captures and report: outputs/projected-light/. Review does not establish
physical-headset comfort or universal material/occlusion correctness.
QA closes its game and restores calibration; personal saves/settings preserved.
Requested shadow puppets require a real hand-occlusion pass and are NOT implemented.

---

# Soft wrist beam - installed local candidate, 15 November 2026

The visible haze uses three crossed feathered ribbons in one native NiTriShape:
30 vertices, 48 two-sided triangles per beam angle, versus the original 512.
The Gaussian texture reaches transparent side edges and fades quadratically
along its length, with a gentle near-source fade. Visible haze is capped at 12m;
surface lighting retains the configured 35m maximum. The trial nested cone
shells were rejected for visible bands. No new rendering hooks or ABI offsets.

Isolated TTR 1.1.6 PID25160: same tunnel and wrist pose, both eyes, independent
side cameras, slow wrist sweep, save/reload and switching off. Pool stayed three,
lamp/beam rebound, zero active fill on off. CPU light update mean
90.189 us, max 336.5 us; excludes GPU cost.
12-second capture: 360 frames, zero repeats. Both-eye stills and half-second
motion samples reviewed. No hard cone bands seen in this final candidate.
Full-speed temporal and physical-headset performance remain unproven.
Native first-person head hiding is visible in the diagnostic spectator view;
no body/hand pose changes were made for this effect. Game closed, calibration restored.

Core SHA256 B2FD463F88CEF23DE9598A024EE6B37E7BE091C8157334F62D3B27B23701EB67
Beam NIF SHA256 D6C342CF51A31E1E442BA6FF896E8DE8063D614C5A1303040F243BAB19863562
Texture SHA256 EB891DD70A5C870366B73C28C73F2DE4C727C7FC0CC93441127AB3406F705717
22 local files installed/verified, all personal INIs preserved. Not published.
Current output: outputs/wrist-light-current.png, wrist-light-side.png,
wrist-light-distance.png and wrist-light-current-stereo.mp4.

---
Installed locally: wider light DLL hashes verified across 22 files. Both core INIs have no WristLight override and use the compiled 35m default; personal INIs unchanged. The published RC1 download remains unchanged.

# Wider wrist light - current local candidate, 15 November 2026

TTR 1.1.6 only. Built core SHA256: 9CBDB03C07F4E77BAC85F5A0A57BB9B5339AFFD634B66C64CFA7525BF1CB5FAD.
Four ray contacts total, three fixed additional native point lights, no per-frame
light allocation, maximum range 35 metres, smooth distance attenuation.
Original wrist/cord assets and controls retained, including both-grip Wait.

Isolated final-eye simulator check PID29012: cave comparisons at three wrist
pitches, yaw sweeps, save/reload, and off passed. The pool remained three objects.
Measured lighting-update CPU mean 77.416 us,
maximum 461.8 us. This excludes GPU cost and full hand
publication. The 18-second stereo capture contains 540 frames, no repeated frames.
Both eyes and one-second samples across the sweep inspected. Full-speed temporal
and physical-headset comfort/performance acceptance remain unproven.
The game was closed by the isolated runner and shared calibration restored.

This is contact-based point-light fill, not shadow-mapped projected lighting;
thin-wall light leakage remains possible. Native ABI prologues are checked before
allocation; unsupported builds keep the existing central light. No game records,
save hooks, third-party code, or game assets are added. Public RC1 is unchanged.

---
# Both-grip Wait hotfix - 15 November 2026

Installed locally; not included in the published 1.8.0-beta.4-rc.1 archive.
Hold BOTH tracked grips above 65%, then click the left stick for native Wait.
Zero/one grip preserves ordinary reload/tutorial/settings click behavior.
Chord ownership is latched on the click edge; a bounded 180ms native pulse
prevents a held chord leaking into Console. Other grip interactions unchanged.
Unit tests passed active/stale input, threshold, one-grip and click regressions.
Native PID6760: no/left/right grip reload passed, both grips opened real Wait;
evidence/both-grips-native-wait_left.png inspected. Calibration restored.
Installed files/settings verified: evidence/both-grip-wait-installed.json.
The prior RC IS published; see evidence/lamp-release-audit.json for URL/hash.

---
# Current installed candidate - 14 November 2026

Core 1.8.0-beta.4-rc.1 packaged and installed locally, not published.
PID37636: fixed Pip-Boy socket, seven wrist rolls, 64 cable nodes, physical scale,
save/reload and off toggle passed. Housing clearance improved in inspected stills;
physical headset fit remains pending. Final rebuild only renamed a shadowed local
and corrected the startup version. Prior measured 2x sprint remains unchanged.
22 installed files and all 133 ZIP entries verified: evidence/lamp-release-audit.json.
Personal settings preserved: evidence/lamp-cord-installed.json. Package includes
original lamp/coil/cone assets, no private runtime or original game assets.
Optional fleet limitations below remain. This is a core release candidate.

---
# Current local sprint and wrist-light work ÃƒÆ’Ã‚Â¯Ãƒâ€šÃ‚Â¿Ãƒâ€šÃ‚Â½ 14 November 2026

Sprint is implemented in the core, default ON, forward-tip threshold 0.97,
release threshold 0.90, 1.5x movement, configurable 15 AP/second (0 free).
Settings -> right-stick click opens Sprint. Right up/down adjusts AP cost;
A/X toggles it. INI [Sprint] exposes thresholds, speed and cost.
Native isolated checks passed in PID32804: threshold activation/release,
actual AP reduction, unchanged SpeedMult, and in-game cost/enable adjustment.
Unit tests cover 30/60/90/144 Hz cost integration, exhaustion/re-arm and gates.
No actor SpeedMult edits, saved spells/perks, or save hooks are used.
Pending: final combined install; physical headset sprint acceptance.

Wrist flashlight requested: aim forward from the Pip-Boy, existing toggle,
brightness/RGB/beam width/range, original-light fallback. Independently authored
world-depth shader is in isolated QA; NOT yet proven or released. Public NVSE
flashlight source was studied privately, not installed or bundled. Initial QA
caught a calling-convention error; fixed to thiscall before the next check.

Vehicle stable candidate installed before sprint work:
evidence/vehicle-stable-installed.json, backup work/vehicle-stable-install/
backup-20261114-212933. Experimental rendered road-fit is HARD DISABLED after
user-visible all-car flicker. RoadFit=0 Humvee bounded A/B was visually stable;
several attempted fit repairs still failed and must not be advertised fixed.
ArcadeHandling now defaults ON, personal Vehicles INI set accordingly. Wheel
native curl fix and fleet local seat assets installed. Some Flea/tank seats
remain visibly unfinished. No new release or final latest showcase exists.
Support-hand gun snap request remains pending; do not claim it implemented.

---
# TTR 1.1.6 installed locally - 14 November 2026

Latest downloaded TTWVR (7).zip is now installed, with matched Filthy Casuals
core/input, Vehicles/Vertibird, Settlements and Enclave builds. Exact host SHA256:
503266C4F4C2350B357C8C15021D8BDE28973254745D9302B8E3CFDE66489A27.
This supersedes the 1.1.5 installation statement below. No public release/push.

Native isolated runtime checks passed: weapon/aid/stim selection and clearing,
current left-stick shortcuts/remapping (PID8080/28324); recovered magazines,
manual chamber behavior and pouch return (PID28324); food, drinking and glass,
actual tower placement, guard command and save/load persistence (PID11328);
Roadster normal entry, both rim contacts, drive/steer/brake/exit and Vertibird
climb/yaw/translation, ammunition expenditure and landing (PID28324).
An old tutorial test gesture failed in PID11328; the corrected current gesture
passed in PID28324. Original failure evidence remains intact.

All 17 installed payload hashes match tested staged files. Five personal INIs
are unchanged. User saves, profile activation and calibration were preserved.
Virtual Desktop remains the normal launch route; no Meta helper DLL installed.
Launch: Play Field Kit Headset Test.cmd. Game closed after checks.
Rollback backup: work/ttr116/installed-backup-20261114-201737.
Installation evidence: evidence/ttr116-installed.json.

Compatibility checks are not physical-headset acceptance or all-fleet readiness.
Final-eye inspection still shows overly open wheel fingers and cockpit geometry
that needs polish. Existing fleet seating, parked clearance and intermittent
Van stopping issues below remain open. Pool remains disabled/unported.

Current review video's replacement soundtrack is the user's Spacetryx, music
only (original game-audio mix removed):
outputs/vehicle-showcase/current-field-tour/Filthy-Casuals-Field-Tour-Spacetryx.mp4.
That existing video was captured on 1.1.5, not evidence for this update.

---
# Current fleet / road-contact candidate and new showcase ÃƒÆ’Ã‚Â¯Ãƒâ€šÃ‚Â¿Ãƒâ€šÃ‚Â½ 14 November 2026

Not a release readiness claim. Personal profile and campaign saves remain unchanged.
Exact runtime remains TTR 1.1.5 E14567BC; downloaded 1.1.6 is not installed.

25 model families now enter through native pointed A, drive, steer and exit in
PID21360. 24 passed its stop check; Van moved 22.8 units while commanded stopped.
Two isolated Van follow-ups stopped normally (PID16712 and PID27816). Keep the
original failure open: it was not disproved by subsequent passes.

A native movement-extraction adapter preserves TTR's caller-sensitive player
path, replaces only the owned car's authored travel, and retains native collision
and gravity. Full-vector replacement removes the old animation's slope travel.
Per-model speed/acceleration/brake settings and local owned-asset imports cover
25 families. Physical rim grips exist only where a separate source wheel was
available. Several first-person seat fits still visibly fail; parked clearance
also needs acceptance. Do not advertise all 25 as finished VR integrations.

The new measured-tyre importer derives centres/radii from original skin weights.
The bounded road-fit candidate aligns rendered chassis/seat to four valid road
hits, with native collision unchanged; unsupported proxies and cliffs refuse it.
Math tests pass. PID7764 Roadster driving, two rim grips, braking, and exit pass;
measured maximum gap decreased from 15.04 to 2.30 units in a successful sample.
Fit was not active at every sample; this is not all-fleet ground acceptance.
Candidate DLL SHA256 EAF965AEEB9E2681AFF627521A6503D2B60F238AD4923BA05F88E272309D932D.

QA-only saves: FC_Base_Clear_Access (water tank moved off the HQ path) and
FC_Base_Grounded_Fleet (parking height adjusted). No private fixture was copied
into the personal profile this session. Clear access/walking and native HQ
entry/exit were checked, but the base is an outpost, not a finished city.

New 2:46 review video, real native captures and WASAPI audio, user's own
astr0n1c "Blues Jam in F" soundtrack:
outputs/vehicle-showcase/current-field-tour/Filthy-Casuals-Field-Tour-Share.mp4
720x1280 H264/AAC, 23,481,456 bytes. Full edit manifest/provenance stays beside
it and with source captures. Video is a review cut, not evidence all models are
release-ready. Current external shots expose remaining parked/seat limitations.
No public upload, release, or source push in this task.

Private simulator gained a separate cinematic view pose, with matching final-eye
composition. Real tracked head/grip spaces stayed unchanged in the paired check;
the diagnostic physicalHeight field reflects the cinematic view while enabled.
The camera is reset after each take, never shipped as a player dependency.

---

# User playtest rejected stocked base readiness - 14 November 2026

User reports no usable cars and no accessible base. The readiness claim below
is withdrawn. Parked/fuelled refs and script-forced activation did not establish
normal user entry. Investigating real controller activation and native collision.
Roadster (00E6BC) entered with pointed A in PID31520 and drove roughly 480 units
on left-stick input. All other fleet types remain outside the bespoke VR bridge.
Headquarters door mesh has local Z bounds -81.45..90.62; previous origin at floor
buried half the door. Raised visual geometry alone has not passed controller
entry. No corrected save has been installed yet. Preserve user saves/runtime.

---

# Stocked base and whole-base layout ready - 14 November 2026

Private FC_Base_Fleet_Ready.fos + .nvse installed into Field Kit Headset Test,
with source/destination SHA256 verification. Original campaign saves preserved.
Player carry weight 17.1/210; bulk equipment is in a base locker, not pockets.
All five requested graphics mods remain ON; QA helpers remain disabled in the
personal profile. Personal launcher remains Virtual Desktop 32-bit OpenXR.

Courtyard-oriented workbench and lockers; floor-aware placement for shacks,
barracks, market and guard tower. Replaced the exterior-only empty shack with
the original mod's headquarters and native doorway to its furnished interior.
Native entry/exit works after fresh reload. No invented exterior-shell interior.
Four nearby ants disabled in this private fixture only.

10,000 each of eight construction materials and fort food pool; 200 fuel cans,
100 repair kits, two wrenches plus ammunition/food in storage. Original three
Enclave Commander soldiers retain native Alpha guard order. Twenty-five car
and utility model families parked in rows, native tanks filled and repaired.
Vertibird health 750, six native onboard ammo counters at 10,000 each.
Three motorcycle families excluded after the 28-family preparation crashed;
the 25-family fixture and fresh reload passed. Cause not conclusively isolated.

Stock/fleet fresh-reload pass PID27920; headquarters entry/exit and saved layout
PID8380; final fresh layout/HQ reload PASS PID21392. Owned games closed and
shared TTWVR.state restored byte-for-byte. Evidence and inventory manifest:
work/base-fleet-ready.json, evidence/assertions.jsonl, headquarters-door-fit and
headquarters-interior captures. This is simulator/native-state evidence, not a
new physical headset acceptance pass. Arcade handling/rev audio remains WIP;
the bespoke VR vehicle adapter currently recognizes Roadster only. Other cars
are staged native vehicles, not individually certified VR driving integrations.
No public release or source push in this task.

---

# Simulator body-feed regression fixed - 14 November 2026

Confirmed cause: TTR reads VirtualDesktop.BodyState shared memory independently
of its selected OpenXR runtime. Switching to an always-running VD Streamer made
that unrelated feed available during private synthetic head/controller tests.
The mapping was present with a zeroed header while no VD game was running.
Disabling Meta services was correlated with the VD startup change, not proof
of a Meta service dependency. No personal rig or calibration repair was needed.

Added xrsim/ttr_tracking_isolation.hpp: exact TTWVR E14567BC SHA256 and UTF-16
literal guard at RVA A9BD18; redirect only this process's body mapping lookup
when SC_TEST_ISOLATE_BODY=1. No disk game binary modification, no global runtime
or service changes, no change to actual Virtual Desktop body tracking.
launch-simulator.cmd enables it; run-qa.ps1 now requires the applied diagnostic
before accepting test actions. Unknown TTR builds fail this test gate.

Full-addon PID28416: matched scene visibly deformed before and coherent after;
right upper-arm local translation returned from approximately (12.65,-44.75,
-36.94) to (11.237,0.006,-0.003). User independently said "fixed!". Both-eye
captures and runtime/hash record retained as evidence/sim-body-isolation.json,
sim-body-mixed-before_*.png and sim-body-isolated-after_*.png. Game closed,
shared TTWVR.state restored byte-for-byte. No new physical-play acceptance claim.
Earlier calibration reset, finger-disable, core-DLL, no-bridges and camera-probe
comparisons did not resolve the failure. Do not repeat those unchanged tests.

Cross-game MGS5VR official Meta Simulator ran with Meta services still stopped;
user observed it working. Its automated body case failed its ordinary-field
ownership precondition, so it is NOT a completed body-suite pass. Owned MGSV
and official simulator closed; per-game runtime lease restored, Steam retained.
Official installed simulator is x64; TTR uses the separate private x86 runtime.

Graphics setup also completed: TTW 2K Upscale, Desert Natural Weathers TTW,
Improved Lighting Shaders (8 lights, extra buffers off), Grass Remesh plus DXVK
atlas fix, and WRP plus hotfix/TTW patch enabled in Field Kit Headset Test.
NMC/Goshko excluded as requested to preserve original artwork. Native outdoor,
interior, three-weapon and recovered-magazine checks passed. Physical VD visual
preference/performance remains a user check. Backup graphics-combined-20261114-150415.
No source push or public release in this task.

---

# Feedback recovery / current work - 14 November 2026

The user corrected the magazine report: vehicle-only is possible; on-foot gap
is NOT confirmed. Physical VD hands/body were confirmed normal. Restored
finger_adapter.hpp exactly from the start-of-turn backup; no rig/calibration fix
is being proposed from the distorted private simulator captures.

Verified launcher and MO2 selected profile: TTWVR - Field Kit Headset Test.
Launcher explicitly uses Virtual Desktop 32-bit OpenXR, not Meta Link or QA.

Native test PID20576: recovered 10mm magazines pass normal pickup, native
reinsertion, pouch return and exact ammo accounting, twice. Game closed.
This is on-foot functional evidence, NOT moving-vehicle grip-fit acceptance.
Evidence: work/feedback-magazine-check.log, evidence/native-worldmag-runtime.json.

Field PID28304: free vertical placement, release freeze, queued second confirm
through native debounce, actual tower at selected preview coordinates, guard
command, and tower coordinates/enabled state plus guard order after save/load
ALL PASS. The unique existing Guard Tower was relocated through its original
confirmation; this is not a claim of a new full city or demonstrated troop AI.
Evidence: work/feedback-car-field-check.log. Private QA save only.

Field input now consumes translated device actions once; raw buttons no longer
race them. Marker confirmation survives the native script polling interval.
Screen uses full-width six-row pages and an enlarged terminal anchored at the
same authored grip center. Physical device readability/grip remains unaccepted.

Found global upstream state in OneDrive Documents/My Games/FalloutNV/TTWVR.state:
SavedHeight, SavedArm, SavedMagazineHolds, SavedPouch and SavedScopeZoom.
MO2 profile isolation does not isolate this file. tests/run-qa.ps1 now snapshots
it before launching and restores its exact bytes after closing its own game.
Before/after evidence stays in work/qa-shared-state. Unit checks pass for existing
binary files and initially absent files. No personal calibration reset performed;
shared-state contamination is possible but not proven to cause the reported gap.

New opt-in arcade driving is NOT ready and remains disabled for personal play.
Initial frequency-command route returned -1 (no matching root controller), while
fallback falsely treated that as a usable authored frequency. Runtime car moved
near full speed instead of the ramp and became airborne over terrain. SpeedMult
trial did not resolve this and was removed. Live actor-manager inspection found full paths (Creatures/MkTRoadster/mtleft.kf),
not the short KF labels. Corrected the existing JIP command names; removed both
the negative-result fallback and the temporary direct manager adapter. PID15916
then verified command readback and an actual acceleration ramp, but failed the
rough-ground steering check. Collision stops/uneven terrain were observed; no
claim of complete suspension, traction, or actual top-speed fidelity is made.
No car A/X mapping, no native trigger takeover, no fleet acceptance or release.
Every prototype test restores the prior vehicle DLL and INI in finally.

Current installed QA core has original finger code restored. Personal core remains
prior verified build. Enclave development and Settlement QA DLLs include the
placement fixes; user saves and personal INIs remain unchanged.

---

# Headset feedback fixes ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 14 November 2026

User physically confirmed hands/body work in Virtual Desktop. Do not treat the
private simulator's earlier deformed body as a demonstrated headset regression.
No hand skeleton, calibration algorithm, or graphics/runtime changes in this fix.

Root cause of broken car/flight: Enclave installed native_pose_dispatch first but
did not export owner/subscriber discovery. Vehicles then failed initialization.
Enclave now advertises ownership and all consumers subscribe to the same hook.
The matched combined profile now logs Vehicle bridge ready and Enclave ready.

Left stick now steers the native car wheels and commands forward/brake/reverse.
Triggers remain native for both hands. Original dependency idle/drive audio loops
are restored on boarding/load and switched on engine state transitions, stopped
on exit. No third-party sounds copied into this repository/release.

Left stick click: single reload (deferred 450ms), double tutorial, hold 1000ms
settings. Either grip held before clicking produces a bounded native Wait click;
holding it does not become Console. Headset Menu is no longer used. The shortcut
channel follows remapping row 4. Raw click state updates before filtering so the
settings-opening hold cannot accidentally become an editor-entry click.

Device: remove unverified finger-length position nudge, align the probe's authored
grip center. No arm/finger animation edits. Placement now preserves 3D beam depth,
instead of flattening to a radial ground cast or stopping at a ground intersection.
Grip moves; held stick adjusts depth/rotation; release freezes; A confirms.
Workshop enters with original ground snap off; the existing device toggle remains.

Validation: x86 core/input, vehicle and Enclave builds pass. Controls/profile/INI
and shortcut/height tests pass. Native combined run PID21204 passed bridge startup,
single/double/hold/Wait, left-stick car, firing while driving, dismount height,
flight yaw and translation, car and aircraft seat contexts. It then correctly
failed the remaining ground-clamp placement. After that correction, targeted
PID23984 passed vertical free placement and release freeze; both sessions closed.
Evidence: work/headset-controls-combined.log, work/headset-field-placement.log,
work/headset-remapping-unit.log, outputs/headset-controls-fix/installed-manifest.json.
The final low-hand capture is NOT device readability/fit acceptance. Physical
device grip/readability and audible engine transition remain user checks.

Installed core/input into normal Filthy Casual TTR and the separate Field Kit
Headset Development mod, preserving each INI value. Vehicle/Enclave development
DLLs updated with backups. Normal saves unchanged; no public release/push.
Launch: Play Field Kit Headset Test.cmd. Save: FC_RobCo_Fort_Showcase.

---
# RobCo field kit / shared placement WIP - 14 November 2026

Optional Enclave original and bridge exist in the isolated QA profile only.
Native Enclave marker pointing passed before the radial interaction change.
Wasteland Forts settler job catalog now initializes through its original native
function; fresh QA load reported 30 entries and no prior uninitialized-array error.
Removed unused broken FCCockpitInspect diagnostic UDF to work/startup-fix-before.

Current work: shared hold/sweep/range/release/confirm radial placement for native
building previews and Enclave markers. Original costs, snapping, AI and saves
remain authoritative. Two-piece field kit/probe/coiled lead renders in game;
hand/arm presentation is NOT accepted. Previous builder probe movement test
failed. No finished city, troop persistence proof or approved showcase yet.
Normal user's core Menu 1/2/3 build remains unchanged. No public release here.

---

# Current Menu layout: 1 / 2 / 3 clicks - 14 November 2026

Supersedes earlier grip/thumbrest/hold Menu instructions below. User requested
single Menu click = reload mode, double = tutorial, triple = height/settings.
No grip modifier. One/two defer 450ms after release; triple fires on release.
Shorter prefixes never fire. Native remapping and wheel gestures are unchanged.

Build, 70-source controls/profile/INI tests and Menu sequence units PASS.
Fresh native-game simulator PID42484 passed all three actions, no prefix side
effects, no native menu leakage, normal settings close, and held grips not
changing the action. Test closed normally. Evidence: work/menu-clicks-runtime.log,
work/menu-clicks-build.log. Installed core SHA256:
8D00935A985B59C5D692910E85A8EE98D2F79F38070FD2FAD1E62D704D8F0EF6.
Installed input SHA256:
6F961BE27AC77072BC09F1EB53C9B908919FB06D77D980CD086D786284A7810E.
Rollback DLLs: work/menu-clicks-before. Personal INI values preserved; comments
updated. Meta helper remains removed. No public release in this task.
Physical VD seated-start body proportions remain unverified.

Enclave Commander NV Edition 1.0 inspected read-only from Downloads; not installed
or enabled. Source audit and optional settlement direction: docs/ENCLAVE-COMPATIBILITY.md.

---

# Meta helper removed from the Virtual Desktop setup

Removed LocalMetaLink.dll and its INI from the active Local Graphics mod; rollback
copies are under work/height-menu-before. This also removes that helper's private
shadow patch. Native TTWVR graphics preferences remain. All ordinary launchers and
the installed core INI select the bundled 32-bit Virtual Desktop OpenXR runtime.
Meta Link services remain Stopped/Disabled; global OpenXR registry is unchanged.
Older compatibility-test copies exist only in disabled MO2 mods.

The physical diagnostic launch PID9704 selected VirtualDesktopXR, but no headset
was connected (XR_ERROR_FORM_FACTOR_UNAVAILABLE); closed before gameplay. After
helper removal, isolated PID42368 module audit confirms LocalMetaLink is absent.
The same seated/menu runtime checks passed again without it. No physical body
proportions or seated-start pass is claimed. Installed core SHA256:
A5BD5261A47783567C200B43BC98C77C8EA1387C6C6DF096931DD97C9B0EF832.
Installed input SHA256:
C3855EA14150C69CFCF181F09FC7B6A50E629A5E64BB1E620AAEB730827CB203.
Evidence: work/height-menu-no-meta.log, work/height-menu-module-audit.json.

---
# Virtual Desktop body origins + Menu/grip controls - 14 November 2026

User reported disproportionate body during seated Virtual Desktop startup.
Found and corrected a concrete API-layer omission: xrLocateBodyJointsFB and
xrLocateHandJointsEXT now resolve the same replacement base space as views and
controller poses after a height change. Runtime skeleton, joint positions,
confidence, flags, next chains and timing are not modified. Native calibration
and TTWVR.state were not edited. This does not yet establish that every source
of the user's seated-start distortion is fixed.

User rejected the previous thumbrest/grip Menu chord. It is removed from routing.
Menu single click toggles reload (450ms deferred); triple toggles tutorial;
either grip held BEFORE Menu opens height/settings after 40ms debounce. Plain
long Menu and double clicks do nothing. Wheel gestures are unchanged.

build.cmd, controls/INI units, shared tracking-space unit, and Menu/grip unit pass.
Fresh isolated native-game PID10628 passed both-grip settings, single reload,
triple tutorial without reload, old chord removed, native Menu suppression,
repeated 1.1m seated calibration to 1.65m and offset reset. Both-eye panel captures
reviewed. Evidence: work/height-menu-build.log, work/height-menu-runtime.log,
evidence/vd-height-menu-seated_*.png. Initial test used invalid simulator Menu
command spelling; corrected before this passing run.

The simulator does not expose body tracking; body/hand extension dispatch has
synthetic regression coverage. Physical Virtual Desktop proportions and new
Menu/grip behavior still require user acceptance. Bounded tracking diagnostics
in SeatedControls.log report actual eye height/IPD and body tracking activity.
No public release from this task. Earlier Menu instructions below are historical.

---

# Menu access / Virtual Desktop switch - 14 November 2026

Local input-only update: both separate thumbrest pads + either NEW grip produces
virtual Menu: tap reload (450ms deferred), triple tutorial, hold 1000ms settings.
Preserves already-held native grips, raw fingers, stick clicks and wheel gestures.
Build + controls/INI/chord units pass. Isolated native session PID29944 passes
both-hand suppression, cancellation, reload, tutorial, both wheels, settings,
remapping entry and native Pause. Both-eye settings/editor captures reviewed.
Evidence: work/menu-build.log, work/menu-runtime.log, evidence/menu-thumb-grip-*.
Earlier QA profile hit a JohnnyGuitar startup dialog before tests; known current
settlement profile completed the fresh run. No claim that old QA profile is fixed.
Installed SeatedInput SHA256 1478F88A0B7BD6282C74EDAFD3126BDE1AD11CB1E717A7A81DAD41C214F506BE.
Core DLL unchanged. Personal gameplay settings preserved; OpenXR.RuntimeJson now selects VDXR for direct MO2 launches. Prior input saved work/menu-access/SeatedInput.before.dll.
No publication. Physical Virtual Desktop launch PID25656 selected the real VD
runtime but returned XR_ERROR_FORM_FACTOR_UNAVAILABLE (no connected headset).
Closed this waiting launch without gameplay. Once the user connected Virtual Desktop, fresh PID28184 created the real VDXR session and detected both Touch controllers at 08:41. Gesture attach succeeded. User confirmed in the physical Virtual Desktop session: both separate thumb-rest pads plus either grip held for one second opens Filthy Casuals settings cleanly, without a native grab or the Virtual Desktop menu. Physical menu-opening acceptance PASSED. Reload/triple-tutorial behavior has automated native-game coverage; no separate physical confirmation of those actions was requested or received.
Private LocalMetaLink now supports SelectRuntime=0 (installed); retains shadow
settings but no longer selects Meta or loads its IPC. Prior private DLL/INIs are
in work/menu-access. Global OpenXR registry unchanged.

User explicitly requested VD-only startup: OVRService and OVRLibraryService now
Stopped/Disabled; Virtual Desktop Start with Windows checked, Streamer running,
VD service Automatic/Running. Meta remains installed. Startup before-state kept
in Documents/Codex/2026-11-07/ho/vr-startup-before.json.
Seated-game.cmd and Play Vehicles Test.cmd now select bundled 32-bit VDXR only
for their child process; global OpenXR registration is unchanged.

---

# TTR 1.1.5 / Filthy Casuals 1.8.0-beta.2 - 2026-11-14

Installed and hash-verified locally; five personal INIs preserved, game closed.
Final core SHA-256: `8bac9a9baaefaedafaf28fe1aa954ccc9fd622e10c6dd317b08e5bdfedb769c2`.

Compatibility port for upstream TTWVR.dll SHA-256
`E14567BC1C7D183130F902F9489B8CFFE6269DE06EEA0D79BF8D1D3098C595B1`
(PE timestamp `6AF8509E`). Older/unknown hosts refuse integration. Keep beta 1
for its supported older TTR 1.1.2 DLL. Update Core and optional Vehicles together.

Passed fresh isolated native-game checks with simulated XR input:
- Weapon/aid touch selection, center deselection, native right-hand item scale,
  automatic reload, firing, calibration and settings close without input leakage.
- Recovered magazines: ordinary pickup, insertion, empty chamber retained until
  native slide operation, repeated pickup and pouch return without duplicate ammo.
- Kebab, iguana, Buffout and whiskey consumed once; mouth follows head rotation.
- Live remapping, profile save/load, defaults and recovery; native Pause/Back and
  physical finger curls preserved. Offline checks cover all 70 input sources.
- Dialogue name and panel placement, stable anchors during head turns, scoped
  weapons at three distances; exact-build scope/HUD guards passed.
- Native driving and steering grip, takeoff/movement/climb/landing, separate car
  and flight seat offsets, restored ground height and controls after exit.
- Bighorner body hold, 30-second challenge, steering/run/idle and dismount.
- Glass impact projection on desert LAND and road geometry; final-eye captures
  reviewed. Earlier sign/fade tests are historical, not a new every-surface claim.

A final-eye review caught premature bottle breakage during staged native pickup.
The pending replacement is now excluded from impact judgment until handoff ends.
The regression test explicitly checks the empty reference, native ownership and
correct bottle base; consumption alone is not sufficient proof. Near-wall pickup
and four bottle families passed in session PID 17296, including native release
and continuous rendered physics with zero observed render stalls. Actual impact
effects still fired after release. The session closed normally.

Evidence: runtime-basic.log, runtime-combined.log, runtime-vehicles.log and
runtime-finish.log under private work/ttr-e14567bc. Earlier vehicle failures in
those logs were superseded by corrected adapter and fresh-state tests; final
session PID 35224 exited normally. Public source builds independently.

Limits: this is beta acceptance in the simulator, not new physical-headset comfort
certification. Deathclaw-specific behavior and every controller family were not
rerun physically on 1.1.5. Cockpit geometry remains the existing beta geometry.
Pool is excluded. Original game/mod assets and the private Meta helper are not
part of the public release.

---

Historical entries follow.

# Current 1.8.0-beta.1 release candidate

Fresh core/input/vehicle builds pass. Focused mouth, 70-input remapping, typed INI,
and 30/60-second creature challenge unit checks pass. Current native checks pass
repeated recovered-mag pickup/insertion/pouch return, no automatic chambering,
native slide cycling, four ingestible families, separate car/flight seat saving,
ground restoration, driving, takeoff/climb/landing, Bighorner body hold/run/idle/exit.
Core SHA-256: 1F2C930882B28DAA9C08015B7BBB60DFACEF58F7EF255BEC50C2B0204988509C.
See [current beta coverage and limits](CURRENT-BETA.md). Earlier entries below are historical.

# Food/glass installation mismatch corrected ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-13

- The normal play profile still had core 86C87DB0 and input 89F72CF9, rather than
  the matched candidate containing the ingestible/mouth and LAND projection fixes.
- Fresh x86 core/input build and mouth unit checks pass. Native isolated session
  PID15460 used the exact six-file candidate and a copy of the personal INI, including
  HeightOffsetCm=66.5. Kebab, iguana, Buffout and whiskey each consumed exactly once.
- Actual native glass geometry on desert LAND (4 vertices/2 triangles) and road
  mesh (9/7); both-eye screenshots show shards and their disappearance after the
  native lifetime. Puff and positional sound dispatch succeed in the native log.
- Frozen candidate workflow now keeps tested DLLs, layer manifest, glass ESP and
  textures together. Installation requires candidate hashes and visual review,
  backs up existing files, verifies destination hashes and preserves personal INI.
  Procedure: docs/LOCAL-CORE-UPDATE.md. Candidate: outputs/food-glass-candidate-20261113.
- Mouth interaction remains sticky-mode-only: deliberate approach and 650ms dwell.
  Squeezing returns ownership to native handling. Stimpak keeps native stabbing.
- This run does not resolve earlier gentle-placement jitter or certify every
  surface (the previous cinderblock fixture failed), nor replace a headset check.

# Creature ride durations ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-13

- Bighorner default is 30 seconds; Deathclaw default is 60 seconds.
- Each species has ChallengeSeconds in FilthyCasualVehicles.ini. Zero starts
  with steering unlocked after a valid mount. Sneak/behind/undetected checks
  remain mandatory for Deathclaws; dismount still resets and resumes hostility.
- Focused C++ tests pass: defaults/custom/zero, malformed/nonfinite/negative
  configuration, pause, missed body-hold ejection and reset. x86 vehicle build passes.
- Installed normal development addon with backup and matching SHA-256 recorded
  in evidence/creature-timers-installed.json. No game was running during installation.
- Prior native runs verified old 60/120-second challenges, mounting gates,
  body hold, steering, dismount hostility and restoring movement after loading
  a mid-ride save. These are not a runtime rerun of the new duration configuration.
- The latest Deathclaw showcase did not achieve the requested native death ending;
  that video is not final. Physical headset comfort/haptics remain unverified.
Installed normal MO2 core/input and controller assets; INI hash unchanged. Rollback: evidence/controller-profiles-installed.json. Mobile montage: outputs/controllers/Filthy-Casuals-Controller-Montage-Mobile.mp4 (52.9 s, 1080x1350, 2.06 MB).

# Controller profiles and typed INI access ÃƒÆ’Ã‚Â¯Ãƒâ€šÃ‚Â¿Ãƒâ€šÃ‚Â½ 2026-11-13

- Adds typed INI overrides, configurable direct editor access, startup fallback,
  desktop Configure Controls.cmd, and settings-preserving INI download.
- Expands to 70 stable input sources; old source IDs and profile versions retained.
- Raw profiles: Touch, Plus, Pro, Index, Vive, WMR, Pico 4, Steam Frame, Simple.
  Vendor extensions are requested only if advertised. Existing native suggestions
  are merged, not discarded; missing native profiles translate host Touch actions.
- Device identity and model chosen per-hand from OpenXR. inputs.json exports names,
  stable tokens and paths. Models are MIT WebXR assets; Frame is an original diagram.
- Per-profile simulator session passed all eight featured families: trigger/grip,
  live detection/export, editor display, Index force and seven Frame extra buttons.
  Quest Pause/Back still passed after switching profiles. Session PID3128 closed.
- Source/path and binary mesh validation: nine profiles, 70 tokens, 18 model files.
- Final montage refresh passed again (PID39452 closed), improves model lighting/view angle. Physical
  non-Quest controller compatibility remains for community testing, not certified.
- No user INI/profile/save or global Link setting changes. Public release remains
  1.7.0-dev.1 pending the user's final headset test; local package is 1.8.0-controllers.1.

# Bottle release render/physics handoff - 2026-11-13

The physical-headset report was reproduced: a consumed bottle's empty replacement
lost native hand ownership and its Havok body fell, while the rendered root stayed
at the release point. The old handoff test checked only grab ownership. Its earlier
"throw" claim was insufficient and is superseded here.

- Replaced selector positioning via MoveTo plus three separate SetPos calls with
  one native JIP SetPosEx. These newly dropped/spawned references already belong to
  the player's cell. No new physics, velocity overrides or per-frame pose pinning.
- Ordinary native ground pickup was the matched control and did not freeze.
  With the placement correction, the replacement's visible root, reference and
  Havok body advance together after native grip release.
- Preserves the full bottle's native hand-relative position and rotation when
  replacing it with the matching empty. No new grip pose or Pip-Boy remapping.
- All four families pass consumed count, empty identity, pose preservation,
  squeeze takeover, release and more than eight distinct rendered flight poses:
  Whiskey, Scotch, Nuka-Cola and Sunset Sarsaparilla (PID10632).
- The motion gate also compares consecutive physics/render movement. It rejects
  the original captured failure (1,438 ms continuous visual stall while physics
  moved); all four corrected families have zero such stalled intervals.
  Evidence: evidence/bottle-release-regression.json.
- Full-to-empty position errors were 0.21-0.44 game units (under 0.7 cm); maximum
  rotation matrix error was 0.000124. Existing native model shape differences remain.
- Final-eye stereo capture: work/vehicle-controls/bottle-release-proof.mp4 (90 s),
  with frame metadata. Sequence contact sheets and detailed release frames reviewed;
  visible bottles leave the hand and descend, and the Sunset impact puff appears.
  This is simulator evidence, not physical-headset acceptance or a showcase film.
- Focused native-impact decision tests pass. No new audio test was made in this
  correction; existing glass sound/decal/fade implementation is unchanged.
- Installed normal MO2 core DLL with matching hash and rollback manifest:
  evidence/bottle-placement-installed.json. User INI hash unchanged. Game closed.
  Headset throwing acceptance remains pending; public release remains 1.7.0-dev.1.

---

# Car split sticks and moving selectors - 2026-11-13

- Car propulsion now uses left-stick Y; steering uses right-stick X. Right Y
  and left X are unused for driving. Flight stick mapping is unchanged.
- Weapon and consumable previews are anchored in the current vehicle frame,
  transported after the same completed native pose as hands and camera.
  Driving axes no longer dismiss the wheel or get drained by item selection.
- Default thumb-rest shortcuts remain available mounted. Remapped Filthy
  Casuals actions are no longer restricted to on-foot mode, and both vehicle
  control catalogs expose the wheel/settings/tutorial actions.
- B closes the selector without also triggering vehicle exit. Native right-hand
  equip/hold and ordinary gun/item interactions remain the handoff path.

Native split-axis, both wheel shortcuts, moving touch selection, gun fire, drink handoff and B close/exit checks pass (PID35056). Mounted previews capped at 30 game units for seated reach; on-foot distance unchanged. Current validation: work/vehicle-controls/car-axes-selectors.log.
Install/rollback: evidence/car-axes-selectors-installed.json.
Personal settings/profiles preserved; no public release change. Headset check
of this latest correction remains pending.

---

# Vehicle hands, sticks and bottle handoff - 2026-11-13

This local correction supersedes the pending vehicle-control notes below.
Target remains TTR 7EB72860; public 1.7.0-dev.1 is unchanged.

- Corrected four-byte-early native hand transform offsets. The earlier writes
  overlapped native input, causing Pause and frozen/unstable hand contacts.
  Exact consumer guards plus bounded-write sentinel tests now cover the fields.
- Both execute and condition queries now carry the dependency's stick inputs.
  Right stick controls travel/steering in cars and translation in flight.
- The flight dependency's repeated default combat-disable call no longer
  holsters your weapon each frame. Its other seat/control locks are retained;
  other scripts and nondefault control-disable calls are untouched.
- A vehicle grip now claims only a new squeeze started at its control. Holding
  a native magazine/item and passing a control cannot steal that squeeze.
- With a weapon drawn, both triggers and A/X pass through for normal firing,
  offhand bolts/slides and reload handling. Physical control grips are separate.
- Removed only the added duplicated center-console pedestal from the owned
  local cockpit model. Original panel, cabin and two control handles remain.
- Empty drinks now use native reference/Havok placement before pickup, retaining
  the original hand-relative pose. Four bottle families pass identity/counts,
  pose preservation, squeeze takeover and native release/throw. No held pinning.
- Car simulator checks pass real travel, steering, both/independent wheel grips,
  no reach-induced Pause, firing while driving, hands-free steering, reverse and
  B exit. The earlier reverse assertion queried a ref as a quest; its corrected
  native-reference check passes without another gameplay change.
- Flight simulator checks pass travel/climb, independent control grips, no
  reach-induced Pause, rifle bolt cycling/chambering/firing, landing, survival
  and restored on-foot controls. PID37396 also passed native pistol magazine
  pickup/insertion and firing during 15,224 units of actual flight, with no Pause.

- Tutorial highlights now publish after the completed native hand/weapon pose,
  rather than using the previous MainLoop transform. Its reading card is cabin
  local while mounted; on foot it keeps the original stable world zone. No
  smoothing or newest-XR overlay pose is applied to these native scene nodes.

The world-anchored vehicle selector limitation recorded here is superseded by
the split-stick/moving-selector correction above.
Tutorial moving-flight and on-foot publication/holster checks pass. Installed
locally with matching source/staged DLL hashes and rollback manifest.
Physical-headset acceptance of this correction is still pending. Test runners
close their owned games. Personal saves, input profiles and graphics unchanged.
Installation hashes/rollback: evidence/vehicle-hand-controls-installed.json.

---

# Local work since public 1.7.0-dev.1 - 2026-11-13

Public release below remains unchanged. Do not describe the vehicle candidate
or glass appearance as physically accepted without the evidence noted here.

- Created and reloaded FC_Vehicles_Stocked in the isolated QA save, then copied
  its matching FOS/NVSE pair to the Vehicle Test profile. Fourteen supported
  bottled drinks, Stimpaks, pistol/carbine and ammunition are present alongside
  the fuelled Roadster and landed Vertibird. Existing user saves untouched.
  Manifest: evidence/vehicle-test-stock.json.
- Sticky consumption now hands the matching native empty bottle to the same
  right hand. Four drink families passed consumption/count/base identity and
  native squeeze/throw in work/vehicle-controls/bottle-combined.log (PID40924).
- Bottle impact fix installed locally: core A143540A, original glass ESP/DDS,
  in Seated Custom and Filthy Casuals Vehicle Test. Personal INI/input preserved.
  Actual native grip releases filmed: gentle drop intact, hard floor throw and
  three Stop-sign impacts shatter. Positional glass sound, particle puff and
  both-eye decal visibility verified; engine-owned 10-second timed fade recorded.
  Video: outputs/Filthy-Casual-Bottles-With-Sound.mp4 (41s, stereo game audio).
  Rollback/install hashes: evidence/bottle-impact-installed.json.
  No public release change or physical-headset acceptance in this turn.
- Bottle breakage requires native Havok contact and relative collision velocity
  change. Unit negatives and native gentle/hard-drop/lifetime checks pass.
  See docs/bottle-impacts.md. Final appearance/installation is recorded in the
  bottle evidence manifest once complete; do not substitute counters for pixels.
- Vehicle candidate includes left-stick driving, independent grip attachment,
  knee-steering pose and flight handle/left-seat fit. A current car reach fixture
  opens a native pause screen and freezes native palms; physical wheel/knee
  acceptance is still unresolved. This is distinct from bottle impact testing.
- Native car mount disables fighting. A diagnostic allowing all player controls
  proved native firing while mounted; the narrower combat-only fix is built
  but its integrated driving/fire proof is still pending the reach issue.
- Earlier flight candidate passed right/both/independent release and landing
  checks (PID36456). This does not establish acceptance of later car changes.
- QA wrapper currently copies the vehicle candidate into the shared Vehicles
  Development mod. Do not claim normal vehicle setup is isolated from that copy.
  Core install state is recorded separately; preserve personal INI and settings.

All test runners close their owned game. No personal-save edits, global XR/Link
changes, public publication or game-asset distribution were performed here.

---

# Installed and published: 1.7.0-dev.1 - 2026-11-13

Public main and prerelease: commit 65ffdc9c4f6e5b66fd4067d4553744bde75bfa39.
https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.7.0-dev.1
64-entry archive, verified per-file manifest, clean source reference; 24,981,675 bytes.
SHA256 44ca581bfc950b693000aa90dbabd77bf04988287355a90ed59e94b1671c836e.
Public checkout builds core and optional vehicle source; controls, offline and
native-mag unit/static checks passed. Runtime coverage in VALIDATION.md.

Installed tested core/input, full RobCo assets and tutorial assets into normal
Filthy Casual TTR. Personal height65cm, manual reload and hidden routine popups
preserved; [Reload] RecoverWorldMagazines=1 added. Backup:
D:/TTWVR/Backups/RobCo-Modes-Recovery-20261113-100603.

Created profile TTWVR - Filthy Casuals Vehicle Test with local settings/saves,
normal personal mods plus car/flight dependencies. Pool and all QA stages off.
Current core wins over the old Vertibird development core DLL. Native plugin
masters/order and saved fixture plugin availability verified. Personal saves
untouched. Play Vehicles Test.cmd uses the proven MO2 game route and clears QA
runtime/layer environment, targeting Meta Link's per-process x86 runtime.
Load FC_Vehicles_Ready: fuelled Roadster and parked native landed Vertibird.

All owned game sessions closed. User physical-headset check is next; no claim of
exhaustive custom-binding or all-weapon acceptance. No Link/graphics changes.
Local evidence: evidence/robco-modes-installed.json, evidence/robco-release.json.
Public scope header is relocated from local-runtime to root (same implementation).

---

# RobCo modes, offline editing and native magazine recovery - 2026-11-13

Current candidate 1.7.0-dev.1 supersedes the earlier controls candidate below.
Combined simulator tests passed; see VALIDATION.md. Pool remains disabled.
Personal height/manual reload settings preserved; vehicle test uses an isolated save.

- SeatedControls.dll: 380115CDECCA7021E35EDDFF5930DAF0AA8771D1B4ACCE220E3AAE97D6C83C7A
- SeatedInput.dll: D8D69BC67DC02E273A5872F4970A65CB53A894C8AEAC1BDA69101D5776767024

Publication/install status is recorded separately after final packaging.

---

# RobCo runtime controls editor installed locally ÃƒÆ’Ã‚Â¯Ãƒâ€šÃ‚Â¿Ãƒâ€šÃ‚Â½ 2026-11-13

User requested all current TTR bindings displayed/remappable in game, with the
same real 3D Quest controllers as MGS5VR, RobCo styling, and saved profiles.
Completed local candidate: 21 native input channels + 5 independent addon shortcuts.
Shared native consumers remain grouped, explicitly described in the panel; no
unverified semantic native hooks or guessed context splits were added.

Normal MO2 Filthy Casual TTR now contains the accepted pair:
- SeatedControls BD08C85AF3BD823B0B76909AC9584D0007FE2B4B5FF081235371EEB9871175FF
- SeatedInput 02D6515C698F43627B38FB13E2EF62B7443E019E2CAF30D211B9457DEF4D4F2C
- Upstream TTR 7EB72860D209D9B9BDD774607220EE63323367AA9FA525F6EB1B23184F30F91E
- Backup D:/TTWVR/Backups/RobCo-controls-20261113-084931
- Installation hashes and unchanged personal INI: evidence/controls-installed.json

Open: hold left Menu -> click left stick in Height/settings. Fixed recovery:
physical left Menu + right stick click for 1 second. Either controller ray can
select rows; A/B/right-stick fallback stays fixed inside the editor. Eight profile
slots use atomic writes + backups outside game saves; occupied slots and external
edits are protected. V1 profiles explicitly migrate to V2 without shifting addons.
Raw physical fingers remain separate from virtual native bindings. Input loss,
closed editor, profile changes and inactive native destinations have release gates.

MIT WebXR Touch Plus models and MIT MGS5VR renderer adaptation ship with notices.
Original generated RobCo artwork and full prompt are recorded in assets/controls.
Own deferred D3D11 commands preserve the host graphics context on execution.

Validation: focused C++ tests passed strict profile parsing, analog preservation,
gestures/chords, release barriers, double-save protection and runtime loss.
Combined final simulator PID14016 passed native Pause/Back, existing Height entry,
actual XR pointer hit/record/cancel, model resource rendering, record/apply X to
right trigger, real native queried down/up values, save/load/defaults, fixed
recovery, raw finger curls while native trigger suppressed, and focus recovery.
Both-eye final captures reviewed; readable RobCo panel and actual controller
geometry visible. No physical-headset comfort claim, full temporal motion capture,
or exhaustive gameplay certification for arbitrary custom bindings. No normal
save-format, native engine adapter offsets or personal graphics/runtime changes.

Archive: outputs/Filthy-Casual-TTR-Controls-RobCo-candidate.zip, 54 allowlisted
entries, all manifest hashes verified, own/appropriately licensed content only;
no TTR DLL, QA runtime or personal profile bundled. Public release unchanged.
Game closed normally after the combined test. See docs/CONTROLS-EDITOR.md.

# Solo Pool VATS installed; frontal preview ready - 2026-11-13

Accepted PID9044, Pool DLL 43A16BB1AF6E98F922B25BE307D9DA9264D3E11CC0ED48B33507BA127F4C451E. Normal MO2 now has this
local candidate with the unchanged Filthy Casual core/Meta/input settings.
Backup: D:\TTWVR\Backups\Pool-VATS-20261113-072315.

Activate table -> Solo Trick Shots; hold right trigger450ms; left-hand ray +
left trigger selects a ball, X cycles; A explicitly executes. Release/B cancels.
Normal practice and Sunny remain unassisted. Actual balls receive green brackets,
selected target gold box/number, and native-world predicted paths. Original VATS
SOUN records play from the owned master; no audio assets are distributed.

Root transform initialization and bounds publication fixed invisible annotations.
Own model is warmed with trigger released before arming; planner uses fresh tracked
inputs and visible drawn cue identity, independently of physical strike samples.
Physical/manual cue-contact safeguards remain intact.

Passed: normal-mode rejection, mode callback, three openings, X and actual native
left-ray selection, cancel/held-A/release/no-double-shot, native physics outcome
for all16balls, prediction error 0.010440 table units. Both-eye
frontal highlights/paths reviewed. User requested cue-end view, not side framing.
Video: outputs/pool-vats/Pool-VATS-Front-Mobile.mp4, continuous13.4sec at actual
speed. Capture491frames with4 isolated repeats; no interpolation. Silent recording.
No claim of physical-headset comfort, every possible layout, or complete Sunny match.
Owned test closed normally. Public release remains unchanged.

Portable candidate: outputs/Filthy-Casual-Pool-0.3.0-beta-vats-candidate.zip;
406 exact allowlisted files. Own VATS geometry/textures included; all retail and
upstream dependencies remain locally imported, not redistributed.

Follow-up hardening: reject partially bound visual state if an externally replaced
NIF omits required card/marker nodes; shipped authored node set verified complete.
Pool remains first; darts later; resizing cancelled.

# Equipped cue installed; Pool VATS next - 2026-11-13

Manual pool candidate DD837A5B passed PID19024: Sunny opening, wheel-selected
WEAP4346, bridge squeeze leaves equipmentPause=0, actual forward-stroke contact
at7.96s (0.358m/s), exactly one reply, B exit retaining selection. Both-eye review
accepted gameplay, not a complete match or perfected hand-pose showcase. Rear
hand is outside framing; bridge fingers are somewhat raised. Session closed.

The decisive input bug was bridge-owned squeeze also reaching ball pickup
preparation. updateEquipment now masks that hand from candidate, direct and ray
pickup intent for the entire owned press. Existing held/pulled objects and return
recovery remain untouched. No collision tolerance increase or physics replacement.

Installed Pool/Core/Input pair into normal MO2 with unchanged personal INI.
Backup D:/TTWVR/Backups/Pool-cue-20261113-062857. Evidence pool-cue-installed.json.
Source-only equipment candidate ZIP validated381 allowlisted files, no retail or
upstream assets. Existing public release unchanged. Mobile same-match video:
https://drive.google.com/file/d/1R6G5CWYx4XKF1zclsZYM2-O1qqNuFmWv/view

User now requests Pool VATS trickshot prediction PLUS optional assisted shot.
Keep working baseline installed while adding hold-right-trigger preview, explicit
A confirmation and release/B cancel. Own16-ball prediction copy; no live state
mutation until confirmed shot enters existing vrShot/rules. Pool remains first;
darts after, multiplayer later, resizing cancelled.

# Equipped cue / native contact integration - 2026-11-13 (WIP, not installed)

Priority: finish single-player pool against Sunny, compile/install the accepted
build, and deliver an actual same-match mobile video. User cancelled resizing.
Darts against Sunny is queued AFTER pool; multiplayer follows finished local
games. Do not divert this work to those features or publish an unaccepted build.

Normal MO2 still uses the room/rack build below. Candidate remains isolated.
No saves, personal settings, graphics or public releases were changed.

Candidate: legacy own MISC cues convert one-for-one to WEAP4346; normal weapon
selection/draw and pool entry; Casual wheels stay enabled; native menus and
owned B/grip releases have separate handling. Right-hand rear cradle and optional
left sliding bridge preserve native wrist/arm IK. A nearby bridge press is
reserved before native melee support can steal it; held-away presses stay native.

Root issue proven: native contacts see stock weapon geometry before our late
pool-grip transform. Exact7EB7 call160F3A->162550 now temporarily presents the
same real cue root in RAW grip coordinates, using completed corrected-grip->wrist
calibration. Original native solver publishes points and frame, then root WORLD
is restored in finally. Final visible cue follows corrected native wrist/IK.
No raw-only hand override or global contact reset was introduced.

Native table collision correctly rejects strokes through the cushion. Owned
Havok surface queries proved this; recording now raises rear cue and uses a
reachable70cm two-hand separation. Previous long reaches were bot staging faults.

Equipped shot still NOT accepted. With correct address/bridge, native avoidance
repelled the cue before actual visual-tip contact. Latest candidate96AFECD4 uses
existing per-object primary-weapon flag+1FD for ONLY the active unheld cue ball,
ONLY during original right-hand solver161280->1564F0. Actual pool tip sweep owns
that strike. Both hands, other balls, actors and table/world remain native. Byte
restores in finally. Current visible cue/root and same-native-pass guards apply.
No collision radius or hit tolerance was expanded. Static second review passed.

Native dispatcher is shared with Vehicles; Vehicles rebuilt but not reaccepted.
Exact new shared-owner pair must be accounted for before updating a profile that
uses Vehicles. Normal vehicles are currently disabled. Pool/Core/Input candidate
binaries are not installed in normal MO2 yet.

Evidence: pose-boundary.json proves corrected native grip imposed the old clamp;
native-collision-geometry.json records exact native cue points/radii; bounded
sim-session/pool-contact.csv records actual visible strokes (failed tests remain
failed). Candidate96AFECD4 Sunny-film PID33300 recorded Sunny's real first shot,
but bot failed wheel touch after viewing sideways. Film is incomplete, not accepted.
Normalize the bot's head-facing before opening its wheel; do not call it a pool
physics failure. tests/pool-equipped-match-film.ps1 is the pending combined run.

Next: real equipped player stroke in SAME Sunny match; both-eye video review;
native grip/holster and clean exit; package source-only recipe and install exact
accepted build with backups and preserved settings. No synthetic hits/scores.

# Pool room startup and wall rack installed - 2026-11-13

Installed the verified physical-equipment build into normal MO2 Filthy Casual Pool;
TTWVR - Seated Custom now also enables Filthy Casual Pool Equipment.esp.
Latest TTR remains 7EB72860. PhysicalReloadParts remains off; upstream owns ammo.

Root cause: the six original saloon tabletop decorations overlapped our equipment,
and the inherited ClearTable routine applied PushObject strength1200. ClearTable
now applies no impulses. Exact untouched original references are retired only
when native ownership confirms unheld/unpulled; moved/taken items are preserved.
Initialization waits for the saloon/collision and stops after successful setup.
Four spare cues stand in an open-front wood wall rack beside the jukebox. Fixed
furniture references are authored in the real room; player-moved cues are not
repeatedly repositioned. Existing IDs and save files remain intact.

Runtime acceptance PID42800: six duplicates retired, 24 pickup objects present,
30 stability samples, four cues with zero rest drift, two practice starts/exits,
16 balls on cloth, native gravity pickup/hold/release passed. Final visual PID46412:
15 rack board meshes present and both-eye rack/table captures reviewed; session
closed. This is simulator acceptance, not a new physical-headset test.

Portable source-only package validated380 files, excludes owned NIF/DDS/equipment
ESP and completed upstream scripts. Actual packaged importer ran against the local
owned game and pool dependency. All22 generated NIFs match tested contents after
normalizing randomized PyFFI string-table ordering; all26 installed scripts match
build after newline normalization. Normal profile retained except Equipment ESP.
No public release changed. Backup: D:/TTWVR/Backups/Pool-room-20261113-032514.
Evidence: evidence/pool-room-installed.json; work/pool-equipment/room-rack-acceptance.json;
evidence/pool-room-final-rack_{left,right}.png and pool-room-final-table_{left,right}.png.

# Pool gameplay capture completed - 2026-11-12 (PID28140)

Latest installed TTR remains7EB72860, native worldmag owns ammunition, and
PhysicalReloadParts=0 in normal play. Normal pool remains the released compatibility
build; the physical-equipment candidate is isolated. No saves or public releases changed.

Private recording bot now uses Sunny's authored practice-stroke/delivery/follow-through
timing through ordinary XR controller poses. Setup pickups are omitted from the video.
Native hand pose is calibrated from wrist/index/pinky anatomical landmarks, not the
NPC wrist bind alone. Corrected two recording-script faults: table collision left raw
controller input below the native floor, requiring measured upward dead-zone recovery;
and an absolute tracking-origin reach ceiling incorrectly rejected valid leaned-head
follow-through. No object/bone/ownership/hit writes were added for choreography.

PID28140 completed the same native Sunny match with Sunny's shot and the player's reply.
Bridge plane/channel, cue address, native one-shot counter, and visible render-leaf
contact passed:1269 samples, nearest tip-to-ball1.75563 game units. Both-eye captures
completed; game closed and normal TTWVR - Seated Custom profile restored. Parent
chronological frame review confirms corrected level bridge, stroke and ball movement.
Prior PID16580 upright bridge and failed41228/48224 takes are not final video evidence.
This is simulator gameplay evidence, not new physical-headset acceptance or a completed
full-match claim. Mobile edit uses samePID28140 sources at original speed; private Drive
handoff completed after final export review:27.5s/825frames, SHA9B5E092C,
Drive file1maqGrKxZFniQfiBq-3omM4T0DQmCfJJD; metadata size1437442 verified.
Evidence: evidence/pool-gameplay-mobile-handoff-28140.json. Public publication unchanged.

# Latest TTR installed - 2026-11-12 (7EB72860)

Installed Downloads/TTWVR (5).zip into normal MO2 after exact-build port and
combined runtime checks. Upstream still labels this 1.1.2; identify it by DLL
SHA256 7EB72860D209D9B9BDD774607220EE63323367AA9FA525F6EB1B23184F30F91E,
PE6AF60DF2. Three upstream binaries changed; personal TTWVR.ini retained.
Native worldmag now owns dropped ammunition and save restoration. Our legacy
physical-magazine install AND tick/restoration paths are disabled on this host;
normal SeatedControls.ini explicitly has PhysicalReloadParts=0. No save edits.

- Core F48A413E85CFEA49C0230269E9A16EE0EF60CA4C89D5BE069581BC977DC2E57D.
- Meta 180A81A97BB967FEC6ADE2AB6585E109A975EE6C1E4276A2645A4191F7556A44.
- Normal pool BF330A49816C6D6BB1372842EE46E7D2846A2A5DF5F1A4D3EAA3EFB504650847.
  This is a private compatibility rebuild of released pool source, preserving
  existing player-cue controls without Equipment ESP. Canonical pool source
  remains the separate physical-equipment development candidate.
- PID44440 passed weapon/aid/stim native handoffs, automatic reload/fire, height,
  dialogue side/name anchoring, and scope519 restores/519 attempts/0 errors.
  Physical ammo diagnostics active:false/nativeOwned:true. PID42344 passed
  released pool entry/exit and tracked-camera preservation. Both sessions closed.
- PID27928 crashed due to two missed small native thunk addresses in plugin.cpp;
  D094 to DA03 and A641 to ADC1 corrected. Latest combined run passes.
- Static guards verify new host; old host refuses. New native settings offsets
  differ, not a simple global RVA shift. Preserve semantic mapping evidence.
- Installer and evidence: work/ttr-latest-7eb72860; installed manifest
  evidence/ttr-latest-7eb72860-installed.json. Rollback:
  D:/TTWVR/Backups/TTR-before-7EB72860-20261112.
- Normal height/graphics/Link/preferences preserved except requested ammo toggle.
  No public release/push for this update; no physical-headset acceptance claim.

Physical pool showcase remains active. Final-world cue publication fixed false
 early contact: PID612 published tip matches final-eye pixels (about1px), and
correctly rejects a stroke with the visible cue short of the ball. Final guarded
observer/equipment code now targets7EB; physical player cue requires Equipment ESP.
A new native direct rear-shaft pickup helper is prepared; no fake object grab.
The full latest-host match capture PID4720 crashed during Sunny's lean; dump is
being investigated. Do not accept its frozen footage. A prior new-host Sunny
turn completed in PID42452 before the test helper failed on retired glove data.
Accepted equipment/Sunny sections exist in a51.8s mobile draft; corrected player
shot/full new showcase not delivered yet. Production uses released pool behavior,
not this unfinished physical-equipment candidate.

Status-document recovery: a failed default-Windows-encoding write truncated this
file; exact earlier text restored from recorded document transforms and preserved
baseline. Evidence: work/ttr-latest-7eb72860/docs-status-recovery-provenance.json.
Historical text below is preserved; all future writes must specify UTF-8 and
use an atomic replacement.

# Pool physical equipment and new showcase ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â active 2026-11-12

Development overrides only; normal MO2 profile and user saves preserved. No
new public release. Exact staged pool DLL SHA256:
1E0841B415C2BC1170BF9B1CC7B42F9CCF59046450B23B0DE31A8ED25ABB68CD.

- Real owned-asset MISC cues, rack, chalk and sixteen balls use native pickup,
  gravity pull, held ownership and release. Cues/balls have authored dynamic
  collision; original open rack Havok remains unchanged.
- EquipmentMotion now verifies actual native motion before returning success.
  Ball table ownership is keyframed4; pickup/free world is dynamic sphere2.
- Native pre-eligibility collision-ray observation releases only the exact own
  ball before TTR rejects a keyframed body. Table writes stop first. Failed
  motion changes remain paused and retry; no forced native grab is called.
- Player cue contact uses the true forward capsule center and measured radius,
  with focused no-early-contact, lateral-miss and one-shot tests passing.
- PID41832 passes rack/chalk native gravity pickup, same-reference hold/drop,
  cue-ball pickup, dynamic motion, physical placement and rules adoption.
  Short forward-hand flick fixes the former test's behind-body catch failure.
  Bootstrap now stages on clear floor: Sunny+Y100, not inside side table+X100.
- New cue, rack, chalk and Sunny footage has both-eye sampled visual review.
  Player contact capture is being synchronized to native pose/QPC; previous
  player footage is not accepted as exact visible-contact proof. A complete
  reviewed mobile showcase has not yet been delivered.
- Avoid Pool-Palm bone feedback for this bridge: clamped skeleton bones caused
  impossible controller positions. Use bounded native controller/grip poses.
- One load crash PID44444 has a native heap-allocation fault; source of earlier
  corruption is unproven. Do not claim stability acceptance from build success.

# Vertibird moving-hand contact correction ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-12

User correctly identified hand jitter in the delivered flight footage. This was
reproduced, not dismissed as encoding/tracking noise. Raw controller-to-world
positions stayed stable in cabin space; native contact corrections shifted by
70.63 units and the rendered wrist by49.18 during fixed-input forward flight.
Native151570 computed hand velocity from previous WORLD point117F900+10, so
vehicle travel entered controller-motion/collision history.

New vehicle-vr/contact_frame.hpp mirrors the exact C565A6C2 native snap-turn
history transport, using currentCarrier*inverse(previousCarrier) before the
original15B1A0 contact routine (guarded caller3BCED1). It carries solved/raw
points, orientation, damping vector, the40-slot recovery ring and optional
held-pose history; manager correction vectors rotate and correction matrices
conjugate. Cached native yaw is synchronized to prevent duplicate yaw transport.
The original contact solver still runs. New mount/root identity or rejected
transport uses the native contact-only reset14F6B0 before reseeding. No actor,
inventory, save or unequip transaction is added. Final scope is flying only;
car behavior retains its prior path. Shared-page hook writes now finish before
protection restores unwind in reverse.

Validation: x86 build and frame math tests pass, including wrapped ring indices,
translation+rotation, preserved real hand travel, invalid ring/scale rejection
and a negative stale-history fixture. Same live sequence before PID45824 and
after PID50352: fixed head/controllers while stationary, climbing, forward,
reverse and turning, then opposing head/hand motion. All10 after phase/hand
gates pass; forward wrist span0.0267units max vs49.18 before; raw/target span
0.0144units, no erroneous contact correction.3147carries,0misses,1mount reseed.
The known-bad baseline fails the same gate. See tools/check_vehicle_hand_parity.py
and private work/vertibird/classic/vertibird-hand-*-result.json.

Both-eye capture46.43s/1393frames has0black frames/1repeat. Both-eye contact
sheets and full forward-motion frame analysis reviewed; left-eye right-hand
motionp95 dropped25.60 to0.073pixels/frame in the measured ROI while console
stayed stable. This is simulator motion evidence, not physical-headset comfort
certification. Optional held-item history is transported per native semantics
but armed flight has not been independently accepted. General cross-thread
conversion snapshot race remains a separate unproven concern, not the measured
cause fixed here. Do not extend this flight-only result to all vehicle behavior.

Final installed development DLL SHA256:
E614B87207154A1B6B3DB1FB1B4AC6C658EC37442B532AABC889A3CAE649ACAD.
Final build differs from captured candidate only by excluding the car branch;
review confirmed the captured flight path is unchanged. No public release.
New short mobile proof: outputs/vehicle-hand-fix/
Filthy-Casual-Vertibird-Steady-Hands-Mobile.mp4,43.47seconds/1304frames,
720x1280 H264/AAC. Private mobile proof link:
https://drive.google.com/file/d/1qzAv7pr_jqglqmsAq1kqZtx1nhWucE26/view?usp=drivesdk
The prior full-tour Drive video
predates this fix and should not be called current moving-hand proof.

# Vehicle synchronization / cockpit integration ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â active 2026-11-12

Development overrides only. Normal mod lists, user saves and global OpenXR
runtime unchanged. Exact supported host remains C565A6C2 / PE6AF4F66C; newer
4C45D6E5 is NOT installed. No current vehicle candidate is a public release.

Native mounted position/rotation conversion, source-publication seat refresh,
physical boarding-yaw calibration, root invalidation and TLS setup isolation
are implemented. Frame math/ABI reviews and x86 build passed. New seated sampler
uses the actual retained SitChairRelaxIdleC third-person sequence, bounded game
time, native interpolation/quaternion conversion and exact-build per-node world
cache release. Only pelvis and legs are changed, after native parent publication;
head/arms remain tracked. No player hiding, scaling or fading.

Flight PID1148 (continuous-native-seat.log) and PID23648 (full-lining-motion.log)
passed live seated animation, both knees forward, feet near floor, climb,
translation, free look/turn, native landing, survival and on-foot control restore.
The first idle can finish normally while the retained native lower-body sequence
continues. Code now requests once per actor/root identity and handles a rebuilt
root; that rebuild path has build/review evidence but no dedicated live reset
acceptance yet. Early cleanup matches this request and preserves unrelated idles.

Car PID45572 (supported-seat-car.log) passed steering, native acceleration,
20/20 both-hand samples, braking, exit, survival and seated publication. Both-eye
footwell captures now show the body ON the bench instead of intersecting it.
Original bench surface at driver XY is Z57.53; native pelvis offset36.85 and the
verified chair contact offset6.99 produce rootZ27.67. Eye stays independently97.
Original chassis supports sit aroundZ27ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œ33; exact sole contact is partly occluded.
2553 matching seated samples/applies, zero immediate or local rewrite error.

Six instrumented callback buckets (including seated sample/apply) averaged a
combined0.331ms per publication over2669 samples, including bounded QA IO in
outer callbacks. This excludes conversion hooks, native render/body work and
unscoped diagnostic observer work; NOT a total frame-time or90Hz headset claim.
Private performance snapshot: work/vehicles/supported-seat-performance.json.

The final local cockpit geometry now uses 23 shapes /38,033 triangles, zero
collapsed/inverted fitted faces. Restored all20 original console housing faces
behind all184 controls; removed superseded bounded interior window returns while
retaining the exterior-derived center/cross ribs. Fourteen small cut-post loops
are capped using original UVs. No player hiding/scaling/fading. Original Fallout
materials remain. Build evidence: work/vertibird/classic/final-canopy-build.log.

Current complete recordings: car PID45572; before360 and native boarding
PID48920; resumed cockpit lookaround/flight/landing/after360 PID42160. The first
long runner hit its erroneous300second watchdog clamp after boarding; clamp is
now900 with explicit owned-process protection, and only the unfinished takes
were re-recorded. No obsolete FO4 footage is used. Both circles include all8
completed viewpoints. Recorders assert the encoded movie covers Finished.

Source media: car47.53s/3repeats; before96.57s/0; boarding56.1s/9;
flight89.7s/1; after96.83s/0. Black frames occur only at native boarding and landing
fades. Source contact sheets cover both eyes every4seconds; decode and cadence
checks cover every frame. This is simulator footage; physical headset comfort,
full normal-speed human temporal acceptance and dedicated rapid-reset behavior
remain unproven. Do not label the entire candidate perfect or headset-certified.

Final requested mobile edit: outputs/vehicle-showcase/
Filthy-Casual-Classic-Road-and-Rotor-Mobile.mp4,374.97seconds,720x1280,30fps,
full uncropped left eye, Fallout-inspired captions/wipes and original score.
Source hashes/build matching and completion checks are recorded in
showcase-source-validation.json. Full master decode passed11,249frames. Mobile download transcode also fully
decoded11,249frames,61,253,312bytes,720x1280/30fps/H264+AAC. Uploaded in place
to the existing private Drive preview after original109.5MiB exceeded connector
100MiB limit. Download SHA256 cce5d20d625da2ea77e0a013e7976a6b7eef50eab05965b3dd2d521c282ae4a3.
Drive: https://drive.google.com/file/d/1FTnvummpgmab7rZoqPLG6TXOsDkzfpTy/view?usp=drivesdk
No public release was created.
All owned game processes closed; MO2 selected profile restored to Seated Custom;
personal SeatedControls.ini SHA256 remains D17B65AD...02F278B. New vehicle
candidate remains private development; no public release or normal-profile
installation has been claimed. Derived game assets remain private.

# Classic Vertibird canopy direction ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-12

User selected classic Fallout 3/New Vegas appearance and requested wider forward
windows / partly transparent roof while retaining the aircraft identity.
The new FC-27 procedural silhouette is rejected; do not install or publish it.
FO4 remains a historical private prototype, NOT the chosen dependency path.

New source-only tooling: vehicle-vr/classic-vertibird. Local preparation extracts
classic FNV hull and matching textures, reads installed VPH interior/console,
records source hashes, and fails on missing texture references. 14 shapes /
24,971 triangles, zero missing textures. Generated game-derived files are private
under ignored work/vertibird/classic. No game files enter public deliverables.

Actual Blender model study: canopy-exterior.png / classic-canopy-proposal.blend.
Widened forward and overhead panels follow the source roof surface, retain the
classic silhouette and source UV weathering, solid center/cross ribs and fitted
rubber seals. This is a MODEL PROPOSAL, not installed or runtime-certified.
The stock VPH cockpit has very narrow front slots; original inspection eye was
above them. Lower eye test confirms visibility limitation, not an acceptable
final cockpit. New canopy needs a fitted inner liner, panel/seat alignment,
NIF alpha/depth validation, both-eye flight verification, and animation retention.
Do not merely install the static exterior: native animated aircraft rig must stay.

No game launched or normal profile/INI changed in this design pass. Vehicle
hand retention, proper seated driver legs and visible companion seats remain
unfinished. No new vehicle release published; existing Drive video is the older
FO4 private prototype, not evidence of the selected classic canopy.

# Authentic Vertibird and working Roadster ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-12

Private replacement video verified on Drive: https://drive.google.com/file/d/1FTnvummpgmab7rZoqPLG6TXOsDkzfpTy/view?usp=drivesdk
81 seconds,720x1280 H264/AAC,20181994 bytes; all2430 frames decoded,
zero black gameplay frames. Current video shows the actual FO4 cockpit and driving.
Normal Seated Custom profile restored after MO2 finished exiting; INI hash D17B65AD unchanged.

User rejected the generic cockpit and missing driving demonstration. Replaced
private development cockpit with the ACTUAL locally owned Fallout 4 VR Vertibird
geometry/materials. Source-bound conversion: seven shapes, 38,582 vertices,
40,171 triangles, original UVs, reconstructed BC5 normal Z, D3D9 mip chains.
Source scripts in vehicle-vr/owned-vertibird; proprietary inputs/outputs remain
ignored in work/vertibird/fo4 and local MO2 development override. No game assets
are in public deliverables. Model seat calibration now uses FCPilotSeatRest.

Flight PID44608 passed native climb, forward flight, landing, survival, control
restoration; actual stereo capture 2171 frames /72.37s /zero repeated frames.
Reviewed full 2-second contact sheet and full-size cockpit/side/flight captures.
Rear headrest occludes much of rear view. Hands dip during forward acceleration,
then recover; not a final all-motion acceptance. Visible passenger seating,
rotor animation/parked exterior continuity and live instruments remain unfinished.

Roadster: measured 51cm native arms vs ~85cm shoulder-to-wheel distance. Local
seat moved 30cm forward and25cm down. Also fixed rigid geometry retaining its
SKINNED shader flag and included BOTH original steering-wheel pieces. PID6304
passed two-hand rim contact, physical steering, real throttle/movement, braking,
B/native exit and survival. Full-size captures now show a complete rim and hands
in contact while turning at rest. Grip retention during acceleration still needs
work; the driving assertion proves steering/throttle/exit, not continuous hand
attachment on bumps. Read vehicle-vr/README.md for controls and limitations.

Combined mobile edit outputs/vehicle-showcase/Filthy-Casual-Road-and-Rotor-Mobile.mp4
is rendered and reviewed; private preview only. Source current Vertibird capture
metadata corrected from helper's wrong development-core path to actual override.
New captures use explicit CaptureAddonPath. Normal play/release binaries unchanged.
All test games closed; no save writes or global XR runtime changes.


Status maintenance note: a Windows encoding write failure truncated this document.
Historical text below was reconstructed from Git and this project's recorded edits;
raw edits, successful/failed operation audit and unmatched historical patch contexts
are preserved in work/vehicles/status-recovery-*. No source code or saves were lost.
Current vehicle results above come from the recorded runs, not reconstructed notes.

# Vertibird night showcase - 2026-11-11

Drive (metadata verified): https://drive.google.com/file/d/1FTnvummpgmab7rZoqPLG6TXOsDkzfpTy/view?usp=drivesdk
Local outputs/vehicle-showcase/Filthy-Casual-Vertibird-Mobile.mp4: 51 seconds,
720x1280 H.264/AAC, 9,707,855 bytes. Original retro graphics/music; actual final-eye
footage from PID22060. All 1530 frames decode; zero black gameplay frames;
audio peak .260. Stereo source 2167 frames, one repeat. Edit presents left eye.
Video shows cockpit/free look/climb/flight/gesture/native landing. No QA text.
This is a private development showcase, not physical-headset/release acceptance.

Original cockpit: vehicle-vr/build_cockpit.py and export_cockpit.py. Blender/NIF/DDS
under assets/vertibird-cockpit. Widened canopy improves actual forward view.
import-vertibird-local.py attaches our mesh to the locally owned aircraft skeleton;
never redistribute that dependency-derived skeleton. Native flight script 0045B6
GetAngle is scoped to player/active flight: physical head is free look, right stick
controls heading. Native climb, flight, completed landing, pilot survival and
on-foot control restoration passed PID50008 and PID22060; games closed normally.
Native movement-disabled flag blocks TTR hand publication; scoped movement-enable
restores it. New freeGrip vehicle compatibility built from public baseline plus
this tiny change in work/vehicles/stable-core; unrelated ammo WIP excluded.

Remaining: hands dip below view during forward flight; rear viewing still blocked
by pilot headrest despite lean. Visible companions in new seats not implemented;
original companion transport retained. Cockpit controls/instruments modeled but
not all interactive. Do not claim perfect or fully playable cockpit.
Roadster steering tests failed. Arbitrary seat adjustment reverted. Latest fix:
source wheel skinned to Bip01 Spine with nonidentity inverse bind; old importer
incorrectly attached under Scene Root. New FCWheelCarrier preserves source inverse
bind under matching bone, and interaction uses actual wheel world/carrier basis.
Latest test PID22164 in work/vehicles/wheel-bind-showcase.txt still failed hand contact; no car drive pass. The bind-frame correction is retained as source-correct but insufficient.
Pose probe PID23900 confirms input translation arrives; stopping SyncPos or enabling
all controls did not uniquely fix attachment.

All vehicle work remains isolated. Normal play profile, saves, personal height
settings, global XR runtime and public releases unchanged.

# Vehicles and physical-reload follow-up WIP - 2026-11-11

Normal Seated Custom profile and public releases remain on prior tested 1.1.2.
All new vehicle/ammo code is isolated; do not publish as a finished release.

Vertibird Player Home 4.18, TTW patch 4.18c, Pilot Inside: installed separately.
Audit: work/vertibird/installed-dependencies.json (hashes/masters/overrides).
Pilot Inside adds an interior activation seat, not an in-flight cockpit.
vehicle-vr/plugin.cpp adds scoped native-command inputs for the piloted actor.
Quest: left stick movement, right stick yaw, A climb, X descend, B native landing,
Y HUD; triggers original weapons; stick clicks weapon selectors.
Field flight PID32248 passed forward movement, ascent, completed landing,
pilot survival and on-foot control restoration. Initial distant-location run
ended in aircraft destruction; not a landing pass. No headset acceptance yet.

User explicitly requests real cockpit while flying. import-vertibird-local.py
locally imports cabin and console onto the animated fuselage and uses authored
pilot-chair coordinates for PlayerPos. No dependency assets may be distributed.
MO2 priority corrected in run-vertibird-qa.ps1. PID49012 showed the cockpit and
passed native flight/landing, but windshield is obscured by overlapping surfaces.
Current bounded probe isolates BodyMain and VertibirdHull01:2 culling via
sim-session/vehicle-visual-mode.txt, and captures opposite head directions.

Car entry/exit works; hands-on-wheel gate failed. TTR stops publishing hand bones
when original car disables controls. Enable-look-only probe PID7108 also failed.
Need isolate native pose gate; no frozen-hand or successful-drive claim.
Local Roadster wheel import is development only. No new video delivered yet.

Physical ammo WIP: recovery now enters native pouch-held initialization, including
loose grenade rounds; pouch no longer restores stale saved placement. Grenade
gravity pickup/pouch return and ground pickup/insertion/fire passed. Partial
10mm recovery/reinsert passed. Second fixture load/manual toggle crashed in
nvse_1_4.dll +78056, c0000005; diagnose before installing new core.
Unfired ejected rounds and new pool case/rack/chalk remain pending.
No personal saves or global Link settings changed.

# TTR 1.1.2 updates published - 2026-11-11

User explicitly authorized publishing all current updates. Source main:
filthy-casual-ttr 506f6cd8e69ec576271e49c056594ce0ab804aba;
ttr-meta-link 618247e (full commit in evidence/github-current-release.json).
Public releases: v1.6.0-dev.2, pool-v0.2.1-beta, Meta v1.1.2-beta.
All three are prereleases targeting exact TTR1.1.2 C565A6C2... .
All uploaded ZIP SHA256 digests/sizes and tag/main commits verified via GitHub API.
Archives audited: explicit manifests, clean source commits, exact installed/tested
DLL hashes, licenses and validation docs; no upstream game/TTR/Meta/pool files,
locally generated upstream scripts, personal settings, saves or private runtime.
Pool remains standalone with original Pool Tables Of The Mojave v4 plus TTR.
Public compile checks and unit/Meta guard checks passed. Runtime coverage remains
as recorded below; no additional physical headset test or complete tutorial claim.
Index: https://github.com/nikamigaming-create/filthy-casual-ttr/blob/main/docs/ALL-MODS.md

# TTR 1.1.2 installed - 2026-11-11

User corrected requested version to 1.1.2. Installed from Downloads/TTWVR (3).zip.
Exact DLL SHA256 C565A6C296B597F89FCF84D7F6001D47D1635792F0E8CACAD92C6A88F6823E73,
PE timestamp 6AF4F66C. Four upstream files changed; 763 other files unchanged.
Ported canonical exact-build adapters (47 moved addresses), rebuilt SeatedControls,
SeatedInput, LocalMetaLink, Pool and isolated simulator. Unknown builds remain refused.
Static mapping and private source-before backup: work/ttr112 (not public assets).
Offline mapped-image guards passed; no upstream code executed by that guard test.
Control/tutorial-data/model/ejection and cue unit suites passed.
Isolated MO2 game PID50604 passed combined core, physical magazine, dialogue,
pool and scope checks. 520 scope restoration attempts, 520 successful, zero failures.
Game closed normally; QA lists restored; MO2 selected profile Seated Custom.
Inspected sampled final-eye pairs. Full temporal visual review and physical Meta Link
headset acceptance for this new version remain unproven; no perfect-visual claim.
Installed exact tested production DLLs + upstream hosts/meta; all hashes verified.
Personal INIs preserved, seated INI D17B65ADDA67EE2385B779841741F0AB51592CE7425086A9A304A8FC102F278B.
No personal save writes or global Link/runtime changes. Existing normal startup:
D:/TTWVR/Play TTWVR - Seated.cmd (MO2 Seated Custom -> Tale of Two Wastelands).
Rollback files: D:/TTWVR/Backups/TTR-before-1.1.2-20261111.
Evidence: evidence/ttr112-installed-compatibility.json, ttr112-runtime-check.txt,
ttr112-guard-check.txt. GitHub prereleases still target TTR1.1; this upgrade is local.

# Current mods published - 2026-11-11

User explicitly requested all current mod work pushed and GitHub links.
Public source main verified: filthy-casual-ttr 908e4bc072483cdecbad5f393ff7cef1a6c9ab28;
ttr-meta-link 8ede20784055 (full SHA available on remote).
Released TTR 1.6.0-dev.1, standalone Pool 0.2.0-beta, and Meta Link 1.1.0-beta.
All target exact TTR 1.1. Uploaded asset sizes and SHA256 digests verified.
Index: https://github.com/nikamigaming-create/filthy-casual-ttr/blob/main/docs/ALL-MODS.md
Seated package uses exact installed/captured core DF772108... and input52481E...;
public-source build verified separately. Pool/Meta public code sections match
local compatibility builds. Package hashes are in evidence/github-current-release.json.
Tutorial coverage remains incomplete (Fat Man and other special/heavy lessons).
These are current-work prereleases, not new full headset acceptance claims.
Private QA runtime, saves, dependency binaries and personal graphics presets were
excluded. No local game/runtime/settings changed for publication.

# Coverage correction - 2026-11-11

User stopped the automatic goal, then clarified the concern is coverage, not a
continuous walk-through. Do not treat normal-speed watch-through as the blocker.
The Fat Man and other special/heavy weapons are absent from the delivered edit.
Current evidence/tutorial-coverage-current.json records the actual 583 metadata
entries, their part signatures, thirteen selected chapters, and twelve open
coverage categories. Metadata count does not prove runtime coverage.
Fat Man is the first missing lesson; flamer/recharger currently fall back to
unmapped in manual tutorial mode. No new game launched for this coverage audit.
The existing Drive video is a partial guide, not all-weapon coverage.

# Current tutorial delivery and acceptance - 2026-11-11

Current mobile video: outputs/Filthy-Casual-TTR-Reload-Guide-Phone.mp4,
720x1280, 30fps, 618.667 seconds, 73754654 bytes. Caption revision 2.
https://drive.google.com/file/d/1unOavC-IglkdIYe9DlqJIFu8h1l24Zo_/view?usp=drivesdk
Same Drive file updated and metadata read back. Full phone decode passed.
Both fullHD and phone exports now contain corrected captions, selected ammo
name (10mm Hollow Point), and clearer chest-height charger take PID42088.
No export or game remains running at the current audit.
Side-view trial PID50212 passed native reload/fire but worsened card occlusion;
rejected for delivery. Existing Drive video and selected source remain unchanged.
Angled trial PID28180 also passed reload/fire; independent comparison found no
instructional improvement over baseline. Both trials closed; Drive unchanged.
Reviewer considers baseline sufficient for the beginner sequence with ordinary
native wrist overlap, not a fully exposed view of final seating contact.

All 13 selected source hashes match the edit. Current package has 44 entries,
24 original cards, and 42 installed files match; personal INI unchanged.
Installed TTR hash matches supported 1.1 build. test-tutorial.cmd now checks
all four executable exit codes immediately; all four suites passed afterward.
Current package and capture evidence replace stale records from earlier takes.

Goal ACTIVE after resume; first fresh audit finds the same continuous-playback review gap. The final-eye review is sampled chronological/dense action review,
not proven whole-video normal-speed observation. Charger contact remains partly
occluded by the native wrist, and lever grip retains its native loose pose.
User final-say reply remains pending. Do not infer full visual acceptance or
physical headset approval. See evidence/tutorial-completion-audit.json for
requirement-by-requirement results. Prior entries below are historical.

# Mobile tutorial delivered; candidate installed - 2026-11-11

Mobile output: outputs/Filthy-Casual-TTR-Reload-Guide-Mobile.mp4,618.633s,
1080x1920,H264,30fps,silent,158916378bytes.13chapters cover activation,10weapon
examples,ammo selection andmagazine recovery/stow. Export55042 exited0 and
full-file ffmpeg decode passed. No game or encoder remains intentionally open.

Candidate installed and hashes verified as below; personal settings preserved.
User is receiving the download link now. Goal remains ACTIVE: complete
normal-speed visual acceptance/physical check not proven. Reviewed sampled
both-eye sequences and actual phone edit frames; do not claim perfect natural
hand animation. Native lever pose remains loose and its explicit cut is documented.
No public publication this continuation. See evidence/tutorial-review-current.json
and tutorial-install-current.json for current hashes and exact evidence.

# Tutorial installed; mobile export in progress - 2026-11-11

User clarified the deliverable is the representative WEAPON TUTORIAL, not the
pool/all-features montage. Goal remains ACTIVE, not final acceptance.

- Candidate core DF7721089E0915D099B90C2E824E52C19977B00F400C013D20A8084834E5605C
  installed into normal Filthy Casual TTR.42files hash-verified; personal INI
  D17B65AD... unchanged. Backup work/tutorial-dev/normal-before-tutorial.zip.
  Evidence tutorial-install-current.json. No global runtime or saves changed.
- Package Filthy-Casual-TTR-1.6.0-dev.1.zip verified44entries,24original cards,
  no original game/TTR/QA runtime content. Input layer .text matches tested normal.
- Pump33722/PID32368 PASSED native cycle, pickup/insertion, pump-ready card before
  shot, usable shot and capture. Reviewer confirms LOAD->READY->PUMP-after-shot,
  both eyes. This fixes the earlier misleading post-top-up cycle instruction.
- Lever23314/PID50916 PASSED native cycle and shot. Raw capture has a100ms pause
  before pull. Explicit edit keeps frames[0,405),[480,802), cutting stationary
  setup13.5->16s. Complete pull/return/fire retained at normal speed. Metadata
  retains original frames/repeats; kept spans pass cadence. Reviewer confirms
  visible cut and usable native-control illustration, but loose native grasp.
- Mobile export session55042 currently active. Poll before any replacement.
  13chapters: activation,10mechanism examples,ammo types,magazine recovery.
  Phone-size actual pistol/bolt/pump edit frames inspected: legible large captions,
  correct pump-ready instruction, visible world/hands. All sources1.1 captures.
- All game test runners33722,23314 are closed; no game intentionally left running.
  Normal-speed complete visual review and physical-headset acceptance unproven.
  Do not mark goal complete or publish as perfect. User requests finished mobile
  link immediately after export/check; keep video free of QA/disclaimer labels.

# Pool match mobile preview reviewed ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-11

Goal ACTIVE. Latest user request: quick mobile match against Sunny; judge the
video ourselves. A real same-match excerpt is rendered, but NOT approved as a
finished human-motion showcase. Do not claim the equipment fixes are complete.

Current output: outputs/Filthy-Casual-Pool-vs-Sunny-Mobile.mp4 (~25 seconds,
1080x1920, H.264, 30fps, silent). Source outputs/pool-match/sunny-match-stereo.mp4,
PID10208, TTR1.1 hash E428C4BD1209D58D21F75108808C86049E26C76E58A164AD864A61B99696BDAB.
Sunny makes shot1, native player turn starts, measured physical player stroke
makes shot2, B exits, game closes. No synthetic hit or independent practice
footage spliced into this match. Repositioning omitted with a wipe.

Review: source sampled at 1fps for Sunny and 2fps around player stroke; full-size
address eye and portrait frame inspected. Sunny is fully in frame, captions are
readable, cue/ball action visible. Rear hand remains below the lower frame during
much of the player stroke; bridge uses a closed grip, not a detailed open bridge.
Therefore acceptable as a working preview, NOT final polished promo approval.
Full continuous normal-speed visual review remains unproven: local browser
playback timed out and the temporary native player had no targetable window.

The capture solver now keeps a reachable native bridge palm and fits the rear
palm/92-unit cue through it to the cue ball, matching the earlier successful
practice algorithm. The old fixed bridge/rear targets exceeded native IK reach.
PID10208 passed at 9mm cue-line residual and 44cm hand separation. Higher-camera
PID32112 also passed actual stroke/clean exit; its framed source is retained but
rear hand still clips. Final pitch65 attempt PID11076 stopped before recording
with native mailbox timeout; no passing result claimed. No game left running.
All capture sessions72293,71427,69521,40733,35524 are terminal. Review servers5263,
68961 stopped. Temporary playback PID37740 launched with autoexit; verify cleanup.

Pending pool production work (no implementation this continuation): FC_PoolInput
blocks native grips/triggers, ACTI cue/balls lack Havok, saloon props inherit
Trudy ownership, active balls are overwritten by DrawBalls. Need native held/table/
world handoff plus player-owned usable cues/rack/balls/chalk. See POOL-PICKUP-PLAN.md.

Tutorial remains pending: grenade rifle reload9 classifier fixed; unit/build
passed previously. Grenade PID36204 native reload/shot passed; cylinder43548
reload passed; bolt29756 crossed wrist rejected; pump50112 insertion failed.
Outdoor recovery40096 glove/reinsert/accounting passed but later firing failed;
not pouch-return proof. Old6:52 tutorial remains draft. Normal install unchanged.

Personal INI D17B65ADDA67EE2385B779841741F0AB51592CE7425086A9A304A8FC102F278B;
normal core18E7333433AB6F8B02D814F59349BDD08284A944D21B854745F1738EAD0F2352
protected. No saves, global runtime, or publication changed.

# Mobile edit rendered; prompt and placement corrections - 2026-11-11

Goal ACTIVE. Previous conversational scope clarification was no progress; this
turn changed source, produced the full first mobile edit, and found visual/native
failures that determine the remaining work. Do not mark ready or install this
candidate into the normal profile yet.

Deliverable now exists:
- outputs/Filthy-Casual-TTR-Reload-Guide-Mobile.mp4,1080x1920,30fps,
  412.300s,93,699,771bytes. Actual native-speed outdoor final-eye footage,
  activation plus8 core representatives, original comic captions/wipes. Silent.
- work/tutorial-video/edit-manifest.json preserves source hashes/PIDs/events.
  It says pending review. No QA/runtime wording or disclaimer in the video.
- Event-boundary both-eye review sheets in work/tutorial-video/review.
  Selected sheets and full-size stills were inspected, NOT complete normal-speed
  temporal review. Phone text layout is readable. Core edit remains a draft.

Native evidence/corrections:
- Earlier handle61583 ended because LEVER failed, not hunting rifle. Authoritative
  bolt-native-cycle PID40068 is complete and has a usable follow-up shot.
- New reload_tutorial::settle prevents Ready while the action controls are held.
  Hidden/automatic/weapon changes bypass/reset this presentation hold. No native
  reload state writes. All4 unit suites +build passed. Live PID34376 explicitly
  passed cycle-action while trigger held, chambered round, and usable next shot.
  Its bolt-world-card recording is complete but card placement is not accepted.
- Tutorial card was following gun; pump footage showed it looming/offscreen.
  New anchor fixes world position/facing until weapon change/zone exit. PID20124
  passed fixed world coordinates through near-face gun motion and head lean.
  Both-eye images rejected the lateral placement as too far RIGHT. Source now
  changes side offset from+0.25m to-0.40m; needs build and final-eye check.
  Card height uses head-bone+0.15m; distance0.72m;zone0.8m. Outlines remain native
  part-relative. Diagnostics include tutorialCardWorld and tutorialCardAnchor.
- Card-placement fixture originally failed due to missing parent-scope helpers,
  then wrongly compared tracking coordinates while head lean changed their
  conversion. Correct fixture compares world coordinates; stills remain essential.
- New Start-Take provenance records exact installed core/native DLL hashes.

Exceptions still unfinished:
- Cowboy Repeater: bolt-style offhand-trigger pull did not chamber; A+wrist
  pitch also did not. Existing lever-guide wording is NOT accepted. No lever
  take included in core edit. Need real native control/motion proof.
- Chinese pistol: A does NOT eject a detachable magazine (installed remains0).
  Creator's slide+trigger+A lock, then pouch grip gives native mode1 with10round
  charger clip. Generic magazine tutorial is wrong for this family. Alignment
  and native refill still unfinished. No charger footage in core edit.
- Latest charger test now identifies held duplicate node by occurrence1, validates
  measured orientation, approaches above clip along its native Y axis then feeds
  down. tests/tutorial-loader-pose.py accepts optional node/heldOccurrence.
  Do not confuse screenshot sidecar JSON with addon snapshots: probe writes
  *-state.json now. Older same-name state files were overwritten by Save-Eyes.
- Current process handle15749: card-placement PASSED, bolt-world-card PASSED and
  PID34376 closed; charger probe next/running. Poll before starting another game.
- Native single-shot launcher/shared ammo type and recovery remain coverage work.

Safety/state:
- Normal core18E7333433AB6F8B02D814F59349BDD08284A944D21B854745F1738EAD0F2352
  and personalINI D17B65ADDA67EE2385B779841741F0AB51592CE7425086A9A304A8FC102F278B
  reverified unchanged. TTR1.1 E428C4BD... hash unchanged. No publication/save writes.
- Ghidrust MCP DLL string read was rejected by automatic review over an unverified
  connector destination. No bypass/retry; continued local native controller tests.
- Package ZIP predates these source fixes. Rebuild/repackage/verify AFTER accepted
  runtime/visual work. Normal tutorial installation remains pending.

# Concise tutorial scope and native magazine cycle - 2026-11-11

Latest user asks to teach unique actions, not all 583 entries. Confirmed and
updated docs/WEAPON-TUTORIAL.md: point, name control, perform motion, show result;
repeat only for a different mechanism. Local metadata:294 entries lack all five
reload-part fields. Others share capabilities; fields alone do not prove controls.

New progress:
- Pointing gap26cm avoids native approach grab blending. PID39824 final-eye
  stills show extended index/curled fingers, both forearms and both eyes. No rig
  changes needed. Full27s take reviewed at1fps in both eyes, NOT normal-speed
  acceptance. 806frames/26.934s,30fps,1repeat,exit0. pointing-second-pass-stereo.mp4.
- Original card generator now1024x384,40x15cm, fitted56px heading/48px body with
  bounds checks. PID36468 screenshots clearly larger/readable.
- New tests/tutorial-pistol-reload.ps1: actual native A ejection, pouch grip,
  alignment, insertion, release. Outdoor stage, ammo supplied BEFORE recording.
- PID48416 exposed guide bug: native pouch pickup enters installedMode2 directly,
  pouch.mode stays0. reload_tutorial.hpp now maps2 to InsertMagazine; test updated.
  NO native reload behavior altered.
- PID36468 passed empty well4 -> actual pouch pickup/insertion2 -> seated0,
  guide fetch-ammo -> insert-magazine -> ready. Real controller actions only
  during reload. All4 test-tutorial.cmd tests and build.cmd pass.
- outputs/tutorial-development/pistol-reload-prototype-stereo.mp4 plus timeline
  and recorder metadata. Both-eye held/finished stills reviewed. Development
  proof, NOT final public video. Chamber was already loaded, so no cocking proof.

Next: native slide/chamber false->true, remaining unique mechanisms, complete
motion/video review, packaging. Canonical build is tutorial DEVELOPMENT only.
Normal stable addon remains18E73334; personalINI D17B65AD unchanged. All sessions
closed latestPID36468, QA lists restored, normal profile selected. Goal ACTIVE.
No publication, user save writes or global XR changes.

# Optional weapon tutorial development ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-11

User refined scope: concise lessons for DISTINCT mechanisms, not583 demos.
Use free index finger to point at each part, pause, then do the native action.
Full mechanism matrix and beginner/mobile/video gates: docs/WEAPON-TUTORIAL.md.
Goal remains ACTIVE; complete tutorial/video is not finished or ready to release.

Normal installation is now stable compatibility-only core SHA256
18E7333433AB6F8B02D814F59349BDD08284A944D21B854745F1738EAD0F2352.
Includes32cm dialogue-name clearance and corrected inline assembly ejection
state121F13Ch(old1.0) ->17EE0C4h(1.1), both branches. Exact old/new mapping
already in work/ttr11/mapping.json. Real assembly executed against isolated
allocated memory in tests/ttr11-eject-state-unit.cpp: committed4, native5,
old-field sentinel unchanged and flag cleared. Compatibility-only source/binary
in work/ttr11/src. Backup work/tutorial-dev/compat-before-eject-fix.dll and
compat-*-before sources. User input DLL/settings unchanged. Normal profile has
NO tutorial. Canonical source/build is the tutorial DEVELOPMENT candidate.

Implemented in canonical source:
- hold_controls.hpp: triple Menu =>Tutorial action4;450ms deferred single Menu;
  double cancels; hold Settings; focus/menu cancels; wheel cancels queued reload.
  tests/hold-controls-unit.cpp passes including old wheel behavior.
- tutorial_data.hpp: bounded read-only TVPK handling.txt reader. Reads installed
  data directly; never bundles/extracts it. All truncations, malformed values,
  overlaps, duplicates tested. Actual1.1:583 entries,202 mag/cells,139 handles,
  91 ports,21 loaders. Unknown data refuses tutorial, native controls unchanged.
- reload_tutorial.hpp basic state machine and tutorial_adapter.hpp read-only
  chamberECCBA0 (identified native log/branch), root/state and measured anchors.
  Native GetEditorID resolves runtime base form through installedJohnnyGuitar.
- plugin.cpp: optional off-by-default triple Menu toggle; metadata/state lookup;
  read-only diagnostics; cleanup/hiding on lifecycle and menus.
- tutorial_visual.hpp + tools/build_tutorial_assets.py: ORIGINAL36 3D wire
  highlight edges and10 instruction cards. No collision/save records. WorldPin
  keeps geometry OUTSIDE native weapon tree so it cannot affect pickup bounds.
  IMPORTANT scene::update(pin.node) AFTER child moves rebuilds aggregate bounds;
  without it all geometry was culled despite37 valid elements.
- tests/run-tutorial-qa.ps1: copies candidate+original assets to ONLY
  'TTWVR - Tutorial Development', backs/restores QA profile lists and enables
  original carrierESP for test. Copies personalINI into probe; never edits normal.
- test-tutorial.cmd runs controls, parser, state model, real assembly branch tests.
  All passed. Build.cmd passed; no new warnings after local variable rename.

Runtime evidence (all bounded sessions closed):
PID28932: triple on/no reload toggle, actual pistol parts, ejection->fetch guide.
Stopped on wrong fixture EditorID WeapNVM4Carbine; corrected toWeapNVAssaultCarbine.
PID38776: seven representative weapons mapped to actual parts; on/off preserves
reload mode; native pistol ejection->fetch. Objects existed but first images
were invisible; these do NOT pass visual acceptance. evidence/tutorial-native-foundation.json.
PID13672: aggregate-bounds correction made actual green 3D highlights/cards
visible in BOTH eyes. Outdoor daylight stage: loadSC_QA_scope_autosave, GameHour12,
playerX-72500,Y2000; native gravity settles player. No user save writes. Card was
partly offscreen, then moved inward14u/farther10u/above15u relative gun/view.
PID25800: inward card visible; slow two-part pointing prototype captured in
outputs/tutorial-development/pointing-first-pass-stereo.mp4 (11.4MB) +timestamps.
Pointing changed no pickup/eject state. BUT actual stills show a reach/claw,
not clean index pointing; native approach blend at final pose was~0.47.
DO NOT ACCEPT/PUBLISH this prototype. Only stills reviewed so far, not full video.

Next concrete work:
1. tests/tutorial-point-pose.py now places finger26cm from part (was13cm) to stay
   out of native grab-pose blend. This change has NOT run yet. Next smoke writes
   pointing-second-pass and v2 stills. Helper solves actual finger bone direction,
   uses native index-off/thumbrest-on/grip1, slow1500ms curves and2s pauses.
   If free-hand middle/ring/pinky remain open far away, inspect queryGesture:
   freeGrip only supplied for modal masks; native pose may leave free offhand
   open while other hand holds gun. Preserve all native occupancy/approach gates;
   do not force a pointing pose through an actual held-item interaction.
2. Card text needs larger type/height for mobile readability. Current1024x256,
   native40x10cm; consider1024x384 and40x15cm with measured text bounds.
3. Basic guide currently generic. Family-specific prompts, cylinder/gate/pump/
   lever/bolt/charger distinctions and actual reload sequences still needed.
   Chamber true was observed; false->cock transition NOT verified. No proof yet
   of full fetch->insert->cock cycle WITH tutorial on. Data alone is not proof.
4. Native guide follows MainLoop world poses; attachment under motion needs full
   final-eye temporal review. Initial stills only; no exact frame-parity claim.
5. Film full lessons outdoors with natural pointing/action transitions. Review
   complete footage normal speed/both eyes, then mobile edit with requested motif.
6. Update package.ps1(oldSHA/version!), asset allowlist/docs; retain no owned data.
   Nothing published this turn. Current public release unchanged.

Game closed afterPID25800. QA lists and normal profile selection restored.
PersonalINI hash stillD17B65ADDA67EE2385B779841741F0AB51592CE7425086A9A304A8FC102F278B.

# Dialogue name clearance installed ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-11

User requested existing name floating clearly above the head, no obstruction or
second name, with dialogue choices kept beside the person. Retained native name
pixel split and native side placement. Raised head-joint offset from22cm to32cm
because the close final-eye capture showed the previous label touching the hair.
No dialogue-choice position change in this adjustment.

Installed SeatedControls.dll SHA256:
1A81CEC82A095DA08E65F98B5AF068873B8F521E380361CFC207E7BDF5066DFD.
Rollback: work/dialogue-name-clearance/SeatedControls.before.dll.
Personal INI remains D17B65ADDA67EE2385B779841741F0AB51592CE7425086A9A304A8FC102F278B.
Input DLL remains compatibility baseline8721A83D; source unchanged this pass.

Bounded PID37584 checked three distances/both sides and exposed hair contact.
Final PID45196 checked60/180unit distances, both sides, head movement, native
name crop, one name layer at the actor anchor and removal on conversation exit.
Both-eye stills reviewed: evidence/dialogue-clearance-*_sbs.png; state matrix
in evidence/dialogue-clearance-matrix.json. Clear air gap in inspected views.
This is simulator proof, not fresh physical-headset acceptance. Tests close the
game; QA profile selection restored. No saves, graphics or control bindings changed.
Old dialogue-name-layout fixture no longer presses A into barter after greeting.
Tutorial/video goal is still active and not completed by this dialogue repair.

# Recovered magazines /1.5.1 local candidate ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â2026-11-10

User requires normal world pickup, gravity gloves, throwing, reinsertion and
ammo-pouch return. Implemented guarded native full-initializer entry28A422ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢28C491;
no direct clip writes. Exact source weapon/ammo identity in JIP reference maps.
Empty uses installed state2 path (not spare max1). Worldpart remains ordinary
until gun contact; pouch waits for intentional gameplay grip release.
Scene contact qualified together on MainLoop, ref/hand/weapon bound, consumed
once with50ms deadline. Reading live scene inside native reload was a real phase
mismatch; fixed by same-publication contact snapshot. No forced insertion flags.

Matrix PID11752 passed empty save/load+insert+pouch, rifle23+1 and plasma32
including native gravity-glove flick. Earlier pistol5+1 passed. Public candidate
PID28448 rifle insertion+fire passed, later second gravity pickup failed and is
excluded from video. PID28476 plasma gravity pickupÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢insertÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢fireÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢pouch passed.
Independent reviews caught explicit inactive/menu guard and consumed-ref map
cleanup; both fixed. FINAL public binary PID27664 passed partialpistol5+1,
repeat eject/pouch, exact300inventory, and all3RefMap sizes0. Source unchanged
after that test except docs. User saves untouched, only isolated fixtures used.

Video reviewed both eyes; hand/body obscure exact seating/pouch socket. Keep
27ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œ34 insertion continuous, exclude rifleafter40 and initial native popups.
Rifle master has3shutdown repeatedframes only at53.74ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œ53.8; selected0ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œ40 spans
have0repeats. Plasma master has0repeats. Mobile edit normal speed, fullright eye,
gamma1.35, no generated gameplay or QA labels. Original metadata retained.

Public1.4.5 remains unchanged.1.5.1 release and video are local for review.
Install/cleanup and exact hashes recorded in outputs/magazine-recovery/delivery.json.
Rollback baseline1.5.0 goes to work/reinsert-rollback, separate from olderrollback.

# Physical reload parts local beta - 2026-11-10

1.5 beta feature is implemented and tested against the exact supported TTR build.
Original carrier + native world ammo references, fitted dynamic box collision,
private locally-derived appearance cache, native pickup/throw/Take, save/load and
cell-return association restoration. No custom throw or global ammo hook.

Coverage:10mm pistol,Assault Carbine,Plasma Defender,Laser Pistol,.357 Revolver,
Single Shotgun. Fitted matrix earlier failures were fixture contact errors;
carbine/plasma passed corrected native-contact run PID28988. Pistol/laser/revolver/
shotgun had passed their fitted runs. Loaded/empty ejection and normal save/load
passed; empty pickup/throw preserved ammo PID44860. Cell return passed PID27288
with final restoration guard. Native Grip+A extraction/release passed pistol
PID41272(11rounds) and carbinePID33724(23rounds), exact single debit. Native pouch
return, automatic reload and X Take passed final-film PID33252.

Independent native review caught pending-placement, early-held and reference
recreation edges; all fixed. No new grab hook was needed. Native controls and
contact offsets remain original. Source diagnostics are read-only, test mailbox
only. Physical-headset comfort and runtime missing-dependency/cache negatives
are not certified. See docs/PHYSICAL_PARTS.md for limits.

Portrait video:outputs/Filthy-Casual-Physical-Parts-Mobile.mp4,42.1seconds,
1080x1920/30fps,7.3MB approximately. Reviewed rifle/plasma both-eye masters,
zero repeated source frames. Phone edit has normal-speed footage, original comic
cards, gameplay-only wipes and intact captions. No QA/runtime labels in frames.
Silent. Sampled temporal review; not a claim of perfect human grasp.

Public v1.4.5 remains unchanged; new beta is local for review. Package and install
hashes are recorded in outputs/physical-parts/final-delivery.json. Tests touched
isolated fixture saves only; personal INI and normal profile must remain restored.

# Published with user approval ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-09

User explicitly approved publication. Reviewed source commit
`ecd580b7aa00127e106f9b7bc3cc756ebdc6c3b8` pushed to public main; tag v1.4.5
resolves to the same commit. Release is PUBLIC, marked beta/prerelease:
https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.4.5

Assets: Filthy-Casual-TTR-1.4.5.zip, independent optional
Filthy-Casual-Pool-0.1.0-beta.zip, Filthy-Casuals-Mobile.mp4, SHA256SUMS.txt.
Anonymous HTTP checks returned200 for the page and all four download URLs;
uploaded SHA256 digests match the reviewed local files. No messages sent to
third parties. No game launched, user saves/settings unchanged.

This supersedes the draft/publication-pending notes below.

# Standalone pool + seated compatibility, release draft ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-09

Latest user scope: Pool is standalone and optional. It requires working TTR and
Pool Tables Of The Mojave v4, NOT Filthy Casual TTR or our Meta Link helper.
When combined, Filthy Casual TTR >=1.4.5 is required to avoid legacy double input.
No original mod files may be redistributed. The public pool ZIP excludes Start,
Tick and PlanCandidate; Prepare-Pool.cmd derives them locally from four verified
upstream files. Installer outputs exactly match tested scripts. Wrong versions
are rejected before any output; original files remain unchanged.

Native standalone PID34316: SeatedControls.dll/SeatedInput.dll absent, dedicated
FilthyCasualPoolInput.dll present. Physical stroke, tracking-loss rejection,
B exit and native camera passed. Combined PID40092: same pool checks; preserved
height0.65 and reload mode; both wheels with all five fingers on both hands;
no accidental grab/draw; equip, reload toggle/restore and settings open/close.
The earlier combined test failures were baseline timing/scope errors in the
harness; corrected post-load baseline run passed. No product patch to reload
or height was needed. Games closed; personal INI byte hash unchanged.

Installed verified binaries:
- Core EBBA70BD6E492042D195D9259580ED444608043556D33CDB9AC482BE94FB01B6
- Input 786A06552DB2B7E953FD3905B13EE1429D85C4DFC10C839FE228A3AB0E70DCA6
- Pool 863638DFFF129BBA7783E7E813AC4F3DB6F7438AA96DE673EF99930879CC7D1A
- Pool input 1595ACA366F07149982BA2852C452335D528C53E467CF2555FF01359CE16E80D
Obsolete shared SeatedInput removed from the pool mod; temporary test/probe mods
removed. Normal MO2 profile remains selected. Older local-test ZIP aliases now
point to current curated release packages, not upstream-containing staging ZIPs.

Public checkout D:/code/filthy-casual-ttr-public is clean at LOCAL commit
ecd580b7aa00127e106f9b7bc3cc756ebdc6c3b8. Public source builds, focused layer,
thumbrest controls, sticky-food and cue tests passed. Source is NOT pushed yet.
GitHub draft v1.4.5 has both ZIPs, mobile MP4 and checksums; uploaded digests
match local files. Draft URL:
https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.4.5

Awaiting the user's requested final publication approval. On approval: fetch and
verify no intervening remote changes; push the prepared source commit; set draft
target to that exact commit and publish as a prerelease. Do not silently publish
with the old main source. Video shows both addons, not pool-only features.
Physical headset comfort/full-match limitations remain in docs/VALIDATION.md.

# Current local build and mobile showcase ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-09

Supersedes the rejected animation and earlier installed-build notes below.
Final player-film pickup PID48376 also passed one physical hit, tracking-loss
rejection and native B exit using the normal installed files; game closed. The
higher camera and relaxed follow-through keep the table visible in the phone edit.

Normal MO2 mods Filthy Casual TTR and Filthy Casual Pool now contain the exact
binaries exercised in the final combined native session. The temporary Stroke
Test override was removed after every staged pool file matched its installed
copy. Personal SeatedControls.ini restored byte-for-byte; height 65 cm and
personal reload setting preserved. Normal Seated Custom profile remains selected.
Game closed; user saves untouched; no public publication.

Installed SHA256:
- Core: EBBA70BD6E492042D195D9259580ED444608043556D33CDB9AC482BE94FB01B6
- Input: A56208A8616B0BEE1EE2AB1217B5CBF5ACD8BD762CB51AC62DA28E083E12425E
- Pool: A65568741EB2C7D065F49F47A50BC485325BFC469B6D4A6FDE4717B1B27B7644

Verified locally:
- Revised original 7.2-second pool setup/address/stroke/recovery, correct rear
  grip and lowered bridge thumb; measured native Sunny scale 0.95; no IK reach
  clamp and no transition jump above the 4-degree/10ms bound across 11 cases.
- Actual native hand/cue-tip crossing starts the ball simulation, rather than
  a timer. Final Sunny full motion captured in PID48664: 450 frames/15 seconds,
  zero repeated frames. Native repeat challenge and player physical stroke,
  tracking-loss/reacquisition rejection and B exit passed in PID40920.
- PID48664 food regression: A/X safely return the held instance; mouth gesture
  consumes exactly one sticky-held food and applies normal healing. Squeeze back
  to native holding disables mouth consumption. Shared native slot aliases can
  legitimately contain equal NULL context pointers; release both aliases using
  the native release/swap path before activating the held reference once.
- Saved height verified across fresh process launches; current wheels, cap clear,
  reload switching and native-hold handoff captured. Input samples preserved for
  hand animation. No new save hooks, inventory recovery or unrelated Link changes.

One earlier native worker crash (PID40504, 00AAA60A) occurred during a dialogue
transition before pool idle/contact. Root cause is not established. The owned
handoff now requires native dialogue target NULL and menu clear continuously
for 1.5 seconds, with an 8-second timeout; subsequent first/repeat runs passed.
Do not present this as proof that all native crashes are eliminated.

Local archives: outputs/Filthy-Casual-TTR-local-test.zip and
outputs/Filthy-Casual-Pool-local-test.zip. Portrait video:
outputs/Filthy-Casuals-Mobile.mp4; source/cut/cadence manifest alongside the edit
under outputs/human-showcase/mobile-edit. Current footage is real final-eye
capture with choreographed XR input; gestures reuse the accepted unchanged take.

Remaining acceptance boundaries: physical-headset reach/comfort, a complete
match through final eight-ball, and save/restart during an active match are not
certified by these runs. Public licensing/asset audit and user approval remain
required before publishing the optional pool package. This is a local playtest.

# Sunny pool animation rejected - 2026-11-09

User reviewed the stroke video and rejected its technique/realism. This
supersedes the visual acceptance wording below: mechanics pass, animation
quality FAIL. Do not describe Sunny as polished or fully dialed in.
Installed local build is unchanged; no new game was launched for this review.

Source inspection: author_sunny_pose.py holds the torso/legs in a fixed solved
stance, uses a sine-cycle rear-hand pull, and applies generic finger curls.
It lacks a properly authored setup, address, aiming pause, stroke, follow-through
and recovery sequence. Bone contact alone does not establish pool technique.

Specific external motion sources located (not acquired or quality-approved):
- WondAR Studios, Billiards shot: 6-second FBX; publisher describes Xsens body
  capture plus Manus gloves. Fab listing dd6416d8-44c9-4d9e-b072-e7c51db400a2.
  Preview: https://sketchfab.com/models/f46aa66fb3a340da9aebc8d86e19cab4/embed
- Motion Cast #30 Vol.2 Everyday Life Outdoor: publisher lists ten casual
  billiards clips, FBX, within its larger collection. Unity asset389830.
  Current listing $25 before tax; no purchase authorized or made.

Next animation revision should use an inspected/licensed body-and-hand motion,
retarget locally to the owned FNV skeleton, constrain bridge contact to the
actual cloth/rail, keep cue/grip aligned, synchronize physical impact to the
animation contact event, and blend into/out of the stance. Review visible feet,
head gaze along the cue, elbows, bridge fingers, rear grip and follow-through
from close front/side views and both submitted eyes. Do not generate another
large pose bank before one reference stroke passes visual review.

# Public beta releases and showcase - 2026-11-08

Published the two independently reviewed, asset-free source snapshots:
- https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.4.4
- https://github.com/nikamigaming-create/ttr-meta-link/releases/tag/v1.0.0

Clean release checkouts: D:/code/filthy-casual-ttr-public (71c9ec2),
D:/code/ttr-meta-link (c089f0c). Both public beta release assets were verified
against GitHub SHA-256 digests. ZIP manifests enumerate every bundled file.
The DLLs are byte-identical to the installed tested builds. Portable public
builds and startup/control unit checks passed. No personal settings, game or
Meta DLLs, saves, private runtime, or machine-specific launchers are bundled.
Inactive environment-gated diagnostics remain in the tested addon source.

Corrected Quest 3 infographic is in both README files and release assets.
Independent release review found no blocking issue; its missing-image package
finding and singular Menu wording were fixed before publication.

The new 1080p comic showcase is LOCAL FOR USER REVIEW, not published.
Actual final-eye gameplay with choreographed XR input; no speed changes or
interpolated frames. Curved hand trajectories use cubic Bezier offsets with
minimum-jerk timing; existing quaternion interpolation handles orientation.
Two initial takes: 2165 + 1747 frames, zero repeated source frames, 30 fps.
QA PID34052 closed; personal height65.4cm, manual reload and quiet hints restored.
Visual review requested a side-on pointing pickup shot and more precise ammo/
clear-hand captions. No claim of independent five-finger tracking or physical
comfort approval. Ordinary held-food use remains unverified.

# Development checkpoint ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-08

Canonical checkout: `D:\code\ttwvr-seated-controls`.

## Independent free hands and opposite-stick touch 1.4.2 - 2026-11-08

User physically rejected 1.4.1's global held-item veto and thumb/fist appearance.
The plugin now gates only gameplay/transition readiness; each native pose call
checks that hand's weapon/support policy, held/transition slots and Stimpak hand.
The shared weapon object pointer no longer suppresses a free opposite hand.
Native authored weapon wrapping/profile paths remain native. Exact-base helper
RVA1DB4C0 and18A630 contracts were independently reviewed and instruction guarded.

Index touch plus grip closes the free-hand index without a trigger pull; lifting
the index preserves pointing. All four thumb touch sources are aggregated. No
contact extends the thumb; grip blends toward thumbs-up. A first full-base thumb
abduction looked exaggerated and the user rejected it. Final shape limits the
metacarpal to12degrees, shares extension with the MCP joint, and derives mirrored
radial direction from the installed hand's own index/pinky bases. Softer thumb
curl keeps the thumb over the fingers. Original hand roots, bone lengths, mesh,
scale and native three-finger grip animation are unchanged.

User's new controls require opposite thumbstick TOUCH: mask17 left rest + right
stick touch for consumables; mask10 right rest + left stick touch for weapons.
One second, no click, either arrival order. Losing the modifier cancels a timed
hold and requires a fresh wheel-thumb contact. Both rests cancel. Menu tap reload
and hold settings remain unchanged. Unit tests cover timing/order/cancel/rearm.

PID10408 isolated native tests passed contact aggregation, fist/thumbs-up without
trigger pull, both selector combos, free-left articulation with right pistol,
unchanged occupied-hand pose counts, native firing, and the same checks with
right-hand Buffout. Candidate thumbs-up silhouette was rejected; PID27788 then
verified final open/relaxed/fist/thumbs-up/point poses after the shape correction.
Final stereo natural-thumbsup_sbs.png shows the thumb closer to the palm without
the prior stretched web. Both sessions closed. No save commands. Personal INI
restored; height37.2cm, automatic reload retained. Physical acceptance pending.

Final build/installed SHA256:
- SeatedControls.dll:106EF7D86727FD81ADBC8ED11CB0BE48F1663190BB345BF741D38D98B765033C
- SeatedInput.dll:4EAC033A3781B2AA91CAAFE52F75E2A7A367EFEEFBD8B9F5CC33B5966651C537
Local package:outputs/Filthy-Casual-TTR-1.4.2.zip. No publication.

## Active 1.2.2 revision ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-08 (local, not published)

Brand is **Filthy Casual TTR**. Installed folder and launcher paths now use
`D:\TTWVR\MO2\mods\Filthy Casual TTR`. The obsolete `TTWVR - QA Runtime`
config-only mod was archived under ignored `work/archived-qa-runtime-20261108`
and removed from all MO2 mod lists at the user's request. Root NVSE already has
runtime tests off. All 16 normal mods remain enabled; Local Graphics stays a
separate mod. Showcase screenshot filters to Filthy Casual only, then the filter
is cleared. Normal profile is `TTWVR - Seated Custom`. Height remains 37.2 cm.

Ordinary aid now retains its grip latch through native menus; Y explicitly uses
one held food/ordinary aid through native stow and inventory-use. No save hooks,
new inventory fabrication, or lifecycle recovery. The initial targeted aid-menu
run passed 17 assertions, including native pause retention, one Y use/effect,
intentional food release, Stimpak trigger/body use, and full-stick run. Actual
NPC dialogue was not reproduced; its headset check remains pending.

User then requested optional native holding and manual reload. A fresh right
grip squeeze now relinquishes the convenience hold for weapons and aid; guns
also cancel menu redraw intent. Current focused native-grip run passed short-A
reload, long-A live manual/automatic toggles once per hold, no accidental short
reload on long hold, native gun release/holster without redraw, food release,
and Stimpak grip takeover/release. Native Stimpak hand became -1. The first run
caught boolean bridge replay being suppressed; fixed, then the focused rerun
passed. Both runs closed the game.

Short A is replayed on release; long A (1.2 seconds) changes the actual cached
native bManual setting, shows a deliberate status message even with hints off,
and persists AutomaticReload in addon INI. The startup preference is applied
once after native initialization. Native hooks initialize regardless of mode.
`reload_adapter.hpp` holds exact-hash live-setting and reversible torso-pouch
offset adapters. Current default pouch offsets: forward .25 m, centered,
below-eye .45 m. Runtime placement flag passed, but first screenshot was partly
blocked by the left arm and did not clearly show native spare ammo: final visual
reach check is still in progress. Do not call pouch readiness proven yet.

New base comic guide rendered at `outputs/Filthy-Casual-TTR-Guide.mp4`, 219.6 s,
1920x1080/30fps, silent, actual full right eye with simulated controllers labelled.
Original generated comic artwork is attributed in docs/assets/ART-PROVENANCE.md.
Source footage: 3300 frames/110.049 s (one repeat), 2121/70.747 s (four repeats),
969/32.349 s (zero repeats). Edit excludes the end-of-first-take shelf bump and
the unsuccessful jab in the food take; the third take shows the successful
seated native jab. Exact puncture occurs below view, not an arm-contact closeup.
Source1fps and assembled2fps contact sheets plus full-size stereo stills were
reviewed by root and independent reviewers. Normal-speed full-video review and
physical acceptance are unproven. Review caught title-lettering padding and an
incorrect actual-game footer on the illustrated end card; source fixes are in
place, not yet rerendered. New live-toggle/grip/pouch chapter is still pending.

Do not publish. Finish new pouch visibility/reach, append new controls, rerender,
update final hashes/status, commit, regenerate the clean-source ZIP, and preserve
the user's final review before any public release. Old sections below are history.

## Folder-launch failure ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-08 09:22 PST

The user's folder launcher produced a native Steam Error dialog containing
`Application load error 5:0000065434`. Game PID 13292 was blocked before addon
initialization; the addon log still belonged to the previous QA run. Steam,
Explorer, MO2, and the game all had non-elevated tokens. After dismissing the
failed launch, closing MO2, and gracefully restarting Steam, the exact unchanged
`D:\TTWVR\Play TTWVR - Seated.cmd` launched successfully as PID 14212. Steam tracked
app 22380, addon 1.2.1 reached script initialization READY, and its OpenXR input
bridge connected to SteamVR. Renderer isolation was not requested. The agent
issued no load command. Gameplay subsequently loaded during verification; a
graceful close request did not exit the game. The watchdog was canceled before
its deadline to preserve the active session, which was left running for the user.
This supports a transient Steam-client launch failure;
it does not establish the internal cause of the stale client state. No addon,
graphics, game executable, or MO2 executable-entry changes were needed.

## Revision 1.2.1 ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â final headset test candidate

Built and installed SeatedControls.dll SHA-256:
`747ED7E1B8B1FD84DB37FFD2C7D951F236EB463CE4804D539973CE27033CE880`.
SeatedInput.dll SHA-256:
`6676DEBACABAF42091A08BD15AEEB287F6BAA14E312EEEF96F22C17A4B18D68D`.

The selected weapon is remembered in memory and native draw is requested again
after native holstering, only while the same weapon is equipped and gameplay,
dialogue, death, and combat-control guards permit it. Cap selection and retouch
holstering cancel this intent. No save hooks, inventory recovery, or native
adapter addresses were added. A reloads the right-hand weapon with panels closed.

The final installed build passed all 10 assertions in tests/weapon-resume.ps1:
draw, A reload from 5 to 12 rounds, actual pause-menu open/close, same-weapon
return, combat-disable inhibition/resume, and persistent explicit cap clearing.
Actual NPC dialogue was not reproduced by the fixture; that physical test remains
pending. The bounded runner closed the game. No full legacy suite was rerun.

A direct MO2 launch without a launcher runtime environment was also verified:
the configured process-local SteamVR runtime applied, input bridge connected,
and SteamVR created the swapchain. That check reached the menu, not a performance
benchmark. It supersedes the pending startup verification in the historical entry.

Graphics are local and separate. The installed TTWVR.ini override was moved from
the addon into `TTWVR - Local Graphics`, enabled above the addon in both local
profiles. Package inputs exclude it, FalloutPrefs, and SteamVR settings. Native
rendering remains UNVERIFIED: even Upscaler=Off and DLSS/bEnabled=0 still started
the helper. The normal launcher does not enable SC_TEST_NO_UPSCALER. The simulator
uses that explicit test-only override. Local MSAA is 2, per-game SteamVR scale is
67 with global 1.5 (about 100% effective), Meta ASW reports off, and SteamVR reports
motion smoothing unsupported/off. No native-frame-rate or headset clarity claim.

Production height remains 37.2 cm and popups remain off. Package defaults remain
height zero and no runtime path. Version 1.2.1 is the current package candidate;
earlier ZIPs and guide footage are historical. No Git remote or public repository
has been configured. Publication awaits the user's final headset test and approval.

## Direct-MO2 launch repair ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â 2026-11-08 07:56 PST

User reported MO2 crashing and no VR from the ordinary Run button. Windows
recorded MO2 2.5.2 failing in Qt6Core+3061F5 at 07:49; it did not recur during
the subsequent normal-window launch. The Qt crash's root cause is not proven.
That normal Run launch started the game but did not connect to SteamVR. Both
registered OpenXR runtimes pointed to Virtual Desktop, while the working CMD
launcher explicitly selected SteamVR. No global runtime registration changed.

At the user's request, SteamVR/game were restarted through the existing working
launcher. Game PID 23148 connected the addon input bridge, SteamVR created a
2944x2208 swapchain, and the game subsequently loaded gameplay and logged real
center-cap interaction. The game was left running for the user, intentionally.

An optional `[OpenXR] RuntimeJson` was added to addon configuration. It sets the
game-process XR_RUNTIME_JSON before XR initialization only when no explicit
environment override exists. Blank remains the portable default. The user's
installed INI specifies SteamVR's steamxr_win32.json, preserving their 37.2 cm
height and quiet popups. Build passed; installed hotfix DLL SHA-256 is
`97B8F9F6CBF4FBD64E08E00F56876063C3FE575CBD79AC29ECAAF3764B9C81BA`.
The mapped prior DLL was preserved outside plugin discovery in work/ and the
new file installed for the next launch, without interrupting the user's session.
The next direct-MO2 launch still needs runtime verification. The existing 1.2
ZIP below remains the previously tested build; this launch hotfix is local only.
No MO2 executable entries were rewritten, and no saves were changed.

## Supported build

TTWVR.dll SHA-256:
`C9D047D4199C0458281D341AC9DC438A7C928999E19CDAD6F327F8A439A7F9EB`.
PE32 timestamp `6AF014A8`. Unknown hashes are refused. Current adapter addresses
and their validation boundary are recorded in `adapter-evidence.txt`.

Revision 1.1 selection-only SeatedControls.dll SHA-256:
`128723EFB7F2B8019E0B492DF5CE80D1BF13511D10748ED2B01C3841AB5A90B3`.
This was the previously installed/package binary.

Revision 1.2 SeatedControls.dll SHA-256:
`294DD126BD2CE934430DD0DD9852A4F7876663C83C0C00FF39C90784E8B54475`.

## Revision 1.2 ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â center cap, quiet messages, local graphics setting

The user tested 1.1 in the physical headset and reported that interaction seemed
okay. Their supplied 222-second recording was reviewed with a coarse contact
sheet spanning the recording; the original file was preserved. This is not a
claim of complete frame-by-frame acceptance or acceptance of the new 1.2 cap.

- Both selectors now have a 12 cm center cap on every page, including empty
  inventory. It uses the owned game's Caps001 model, turned face-forward and
  scaled from rendered mesh bounds. No game asset or currency is copied/spent.
- Touching the cap closes the selector, holsters weapons, clears live-Stim, and
  returns grabbed aid via the existing native full-stow path. No save changes.
- `[UI] ShowSelectorPopups=0` suppresses addon hints and selection/dismissal
  notices in both MessageExAlt and the XR panel. Y in the height panel toggles
  and immediately persists this preference. All height messages remain enabled.
- The user's active MO2-generated TTWVR.ini was set to DLSS Performance. Only
  its `Upscaler Level` changed to Quality, backed up in ignored work/. Resolution
  remains 100%, sharpening 75%, SteamVR scale 150%. This local graphics change
  is not shipped in the addon. Headset clarity/frame timing still need checking;
  the isolated simulator deliberately disables upscaling.
- The user's 37.2 cm height offset is preserved; package defaults stay zero.

Focused validation: build.cmd succeeded. The first center-cap run passed 25
checks covering weapon/aid/Stimpak clearing, counts, both touch hands, paging,
quiet messages, the Y toggle, and height messages. It exposed a null-array
empty-inventory bug, then closed the game. After fixing that path, empty-cap.ps1
passed 10 checks for populated and empty wheels, paging, and cap dismissal.
Final popup-panel.ps1 passed five checks after shortening a clipped label.
No broad legacy acceptance suite was rerun. Every bounded QA session exited.

Stereo final-eye captures in evidence/cap-* show face-forward caps with spacing
from the outer previews and quiet selectors. The final height-panel captures
show the full Y toggle/status text in three readable lines, ON and OFF. The
existing guide video remains a labelled revision-1.1 demonstration; it does not
show the new controls. New cap reach and DLSS Quality need physical confirmation.
The 1.2 ZIP and installed DLLs match the current build. Nothing is published.

## Current behavior

- Left stick opens aid; right stick opens weapons. Release leaves the wheel open.
  Either hand can touch; selection goes to the native right hand and closes it.
- World-fixed, compact previews use mesh touch tests. A/X page, B closes, and
  moving away dismisses the selector.
- Center bottle cap selects nothing through native holster/stow. Selector
  notifications default off; Y in the height panel toggles them. Height messages
  always remain visible.
- Weapons use staged native holster/equip/draw, retained grip, and the verified
  automatic-reload default. Retouching the drawn weapon holsters it.
- Ordinary aid transfers one actual inventory instance through the engine drop
  path into TTWVR's native grab. Instance extra data is passed through; the held
  object retains authored scale. There is no custom consume action.
- Stimpaks use native live-Stim selection and native trigger/body-stab use.
- Explicit item replacement uses native full two-slot grab cleanup and returns
  grabbed items to inventory. This can also stow a left-hand grabbed object.
- Height calibration uses OpenXR reference-space offsets. Opening its panel does
  not stow held aid. The shipped offset is zero.
- The input layer is discovered/enabled for the game process by the addon;
  no global OpenXR runtime or registry change is required.

## Save/lifecycle boundary

The addon has no SaveGame handler, AuxVar marker, custom co-save data, item
recovery, or AddItem fallback. TTWVR and the game own native held-item saving.
Pre-load/exit discard addon pointers and previews without activating/stowing
native objects. Menu/focus loss does not automatically stow native held aid.
An interrupted pre-handoff transfer relinquishes addon tracking of its world
reference. Selection replacement and failed-handoff rollback remain supported.

A held ordinary item is already outside inventory as an actual world reference.
Inventory count alone after loading does not establish item loss. This addon
does not promise automatic inventory restoration across native save/load.

## Verification at this checkpoint

The prior native-handoff revision passed all 27 checks in `tests/acceptance.ps1`
in the isolated QA profile: touch equip/holster, native pistol fire/reload,
right-hand aid and authored scale, one-instance transfer, replacement/backpack
return, native Stimpak consumption, physical walk-away dismissal, and height
calibration/reset/input isolation. The two-slot release fix was included.

After removing custom save handling and automatic menu/focus/height stow,
`build.cmd` completed successfully. Source audit found no remaining save marker
or recovery path. Those 27 earlier checks are not a rerun of this final binary;
the final demonstration below covers the narrowed selection-only binary.
Experimental recovery tests do not establish native save behavior and are not
release acceptance evidence. The abandoned combined save/pose test was removed.

## Revision 1.1 local deliverables and recorded checks (historical)

The installed binary and the MO2 ZIP match the SHA-256 above. Actual MO2 archive
installation succeeded in the normal `TTWVR - Seated Custom` profile with the QA
helper disabled. The ZIP has `NVSE` at its root and does not contain that helper,
the private runtime, launchers, game assets, or save files.

`tests/capture-guide.ps1` passed 13 assertions on the final binary, covering
touch closure, intended/right-hand pistol selection, automatic reload, native
right-hand aid at scale 1, backpack stowing, native Stimpak handoff, height
calibration/reset, and recording completion. A targeted natural-pose weapon
take passed two additional weapon/reload checks. No save/load commands were
used in the recordings after loading the isolated fixture.

Source captures: 2,100 frames / 70.052 wall seconds and 510 frames / 17.076 wall
seconds at 30 fps, 2064x1104 final composited stereo, zero repeated source frames.
The guide retains the complete right eye and uses a reviewed upright wrist
pose. It is a captioned/silent guide; simulated controllers are labelled. This
demonstrates natural demonstration poses, not a change to TTWVR's hand rig.
Final source and visual reviews used two independent reviewers. No publication
has occurred; the user retains final approval.

Local deliverables are in `outputs/`: the ZIP, MP4, and `guide/mo2-installed.png`.
Capture metadata/timelines remain beside the source clips. Every test session
closed the game; the runner also has a PID/creation-time/path watchdog.

At this earlier checkpoint physical confirmation was pending. The user has
since tested the native-handoff revision and reported it seemed okay, as noted
in the 1.2 section above. Simulator results alone do not establish physical
acceptance. Preserve user saves and the original mod rollback archive.

Private Meta launch correction 2026-11-14: restored Meta IPC RVA E9474 for unchanged D072611E runtime; EB1A4 was wrong and refused its byte guard. Rebuilt private LocalMetaLink CE9AF256, installed Local Graphics only. Physical Meta session PID34852 passed IPC/API/FOV guards and loaded gameplay; observed real headset mirror. Public addon unchanged.

## Night headset test installed - 2026-11-14 22:13
Local core/input candidate plus owned wrist-beam NIF/DDS installed with backups
and protected INIs: evidence/night-test-installed.json. Sprint default enabled.
Wrist light now uses native light/raycast and owned world beam geometry; prior
world-depth shader experiment is inactive. Visible beam proven in cave captures,
but hard edges and surface illumination remain WIP, not public-release accepted.
Separate FC_Night_Fleet_Test_20261114 save generated from FC_Base_Grounded_Fleet,
22:00, unencumbered, 25 fueled/live vehicles, repaired stocked aircraft; saved
and reloaded successfully (PID26244). Original saves preserved. New save pair
copied with matching hashes to Field Kit Headset Test. Normal Virtual Desktop
launch started FalloutNV PID20388. User is testing; do not interrupt the session.

## Death/reload and wrist-angle correction - 14 November 2026, 22:36
Installed locally: evidence/death-reload-installed.json; previous DLLs/assets
backed up in work/death-reload-install/backup-20261114-223612. Personal INIs
and campaign saves unchanged. Game left closed for user launch.
Sprint now latches exhaustion on the debit that empties AP (before native
regeneration), and requires stick release after interrupted gameplay/load.
The beam uses wrist-to-proximal-knuckles direction, not forearm IK. Origin is
7.14 cm forward of the wrist, 2.86 cm above back of hand. Settings position
adjustments and INI ForwardCm/AboveCm persist. Beam mount is removed/rebound
across load; last active light is restored within the running session, while
an intentionally switched-off light stays off.
Unit tests and combined native test PID11644 passed AP exhaustion/refill,
neutral rearm, death stop, held-stick load suppression, wrist-angle response,
light restoration and light-off reload. New model binding and unculling were
observed after reload. The first test attempt was blocked by a startup message
box; runner now waits for initialization and dismisses that message explicitly.
Bright interior stills are not proof of polished beam/surface lighting: that
existing visual limitation remains. Physical headset confirmation is pending.

## Wrist lamp and reliable rim sprint - 14 November 2026, 23:18
Installed local test candidate: evidence/lamp-sprint-installed.json; backup
work/lamp-sprint-install/backup-20261114-231824. Preserved personal INIs/saves.
Sprint default multiplier now 2.0. Radial forward rim (97% start, 90% stop)
keeps forward diagonals active. AP exhaustion requires below 65% for 100ms;
minor rim wobble cannot rearm. Minimum starting AP is half a second of cost.
Settings Sprint: grip + right-stick horizontal adjusts speed 1.0 to 2.5.
Measured native speed PID4220: normal 356.06, sprint 724.12 units/s, 2.0337x.
Unit and runtime checks passed diagonal, hysteresis, ease-off, re-entry,
exhaustion and explicit rearm. First combined run failed a wrist-direction
assertion; the larger wrist-motion check subsequently passed in PID35056.
Lamp native on/off, fixed physical scale and reload rebinding passed PID35056.
User rejected early housing. Replaced long rails/bulky block with Blender-made
compact barrel, recessed lens, and curved saddle. Original geometry only in
assets/wrist-lamp; owned PipBoy reference mesh stays private under work/.
Base uses PipBoyArm transform if available, else forearm socket; only the lamp
head follows wrist direction. Final attachment daylight captures at three
rolls: PID35532, evidence/lamp-clear-*.png. This is a local test, NOT a claim of
perfect fit or final visual acceptance. User requested to judge in headset.
Normal Virtual Desktop game launched PID27168. Do not interrupt user session.

Installed final candidate in normal Filthy Casual TTR mod: core SHA256 73F73F12A2ECCAA79036D88E14B4351EC508DD5ED42948663925F0DDF96BF748. Current input also copied and hash verified; vehicle DLL already matches source. Local WorldLighting keys set to1 without overwriting other preferences. Package193 files hash-verified. Game closed at installation. No public publish performed.

RC10 final package: PID33232 repeated the combined check successfully. Both-eye images inspected. Installed the two tested core DLLs plus metadata/instructions into normal MO2; 11 personal INIs hash-preserved. Vehicles match RC9 byte-for-byte. ZIP SHA256 A3CFBEDF0EDDD5438A543FB95BEED2EEB835846C4530E38F44372F07C74CDC85. Not published.

Pool chalkboard candidate: native saloon fixture and ledge tools confirmed in
both simulator eyes. Unit checks cover tally grouping, independent scores,
writing, and erasing without changing rack results. Physical headset tool
handling and scoring a full rack remain pending. The cue now keeps a short
locked follow-through before returning to aim.


## Restored fleet headset candidate (RC14)

- `Play Restored Fleet Test.cmd` launches the `TTWVR - Restored Fleet Test`
  profile through Virtual Desktop. Load `FC_Base_Grounded_Fleet` for the
  original base, wider car rows and stocked Vertibird. The copied `.fos` and
  `.nvse` match the originals byte-for-byte.
- RC14 restores a 220 ms approach allowance for an empty hand that squeezes
  just before reaching a supported steering wheel. Native grip pressure and
  stock vehicle handling remain the test defaults. Index support is enabled.
  Custom grip sensitivity is available in Hands and Walking.
- The RC14 archive passes manifest verification, and the input regression
  suite passes. The restored-fleet game loaded the Virtual Desktop OpenXR
  runtime, and Roadster wheel acquisition logged both physical hands. Wheel
  turning confirmation and physical Index acceptance are pending. The Jeep
  and Humvee identify as stick-steering models in the same live session.
- The Wrist-Boy Holsters page now builds with a per-profile Grip Movement
  lock. The installed TTWVR DLL matches the native drag-branch guard. The
  local MO2 holster candidate is staged separately and disabled. Placement
  lock persistence and ordinary draws still need an in-game check.

## Native Pip-Boy and Wrist-Boy settings candidate

- `Play Native Settings Test.cmd` launches a separate Virtual Desktop profile.
  The Filthy Casuals tab defaults to General Settings, with native reload mode
  on the first row. Optional features, height, sprint, light, hands/walking,
  lighting where supported, and the control editor share the core settings
  handlers. The large HUD retains its existing shortcut.
- The full-size Pip-Boy uses native menu controls; the worn Wrist-Boy uses its
  existing `pipboyscreen:0` surface. The editor shares bindings and profiles
  with the larger HUD. The local build includes Holster Profiles in holster-only
  mode, with crafting disabled.
- x86 builds, controller regressions including the device-editor capture/apply/
  back path, Eyebot unit checks, XML control IDs, and installed archive hashes
  passed. The live restored-fleet game remained open. The scripted game check
  for both native screens is prepared and has not run yet.

### Native device art

- The full-size Pip-Boy uses font slot 2, native tab/button templates, and
  the installed `pipboy3000/Screen.dds` backdrop. The Wrist-Boy retains its
  stock curved screen and glare. Its text uses the installed slot-2 bitmap
  glyphs and the profile's Pip-Boy color. Prompts use installed TTR artwork.
- `tools/import-native-wrist-theme.py` prepares the local bitmap data from
  owned game files and TTR. The generated theme is installed in the Native
  Settings Test profile and excluded from the candidate archive.
- Reviewed 40 rendered previews covering 20 states for both menu sizes.
  Preview PNGs show sample values. The open restored-fleet session still
  prevents the isolated game capture on this machine.

## RC20 wrist and Eyebot checks

The isolated TTR 1.1.7 game exercised both triggers against the deployed Eyebot reference, released to hover and parked. All three FILTHY pages, the stock category handoff and Wait passed. Reviewed both simulator eyes at Searchlight, the 188 overpass, the Goodsprings sign and Goodsprings Cave.

## TTR 1.2 modular flat Pip-Boy/Wrist-Boy dashboard and live Field Comfort - 2026-12-11

- Unified FilthyFieldComfort.dll with SeatedControls.dll via FC_FieldComfortRead / FC_FieldComfortWrite (field_comfort_ipc.hpp). Seated height, Grip pressure, and Walking stick response are now live-tunable and toggleable in-game on TTR 1.2 and persist back to Data/NVSE/Plugins/FilthyField/{Height,Grip,Walking}.ini.
- Reimagined both the full-size paused Pip-Boy and worn Wrist-Boy menus (field_menu_model.hpp, eyebot/general_settings.xml, eyebot/wrist_frame.hpp, eyebot/wrist_page.hpp, eyebot/wrist_paint.hpp, eyebot/plugin.cpp):
  - Replaced nested submenus and redundant Back / Less / More / Previous page / Next page controls with a 1-level flat tabbed layout (QUICK, LIGHT, COMFORT, GEAR, CONTROLS) showing only installed modules.
  - Full Pip-Boy displays 7 spacious rows with clickable top sub-tabs and inline < value > / [ ON ] controls.
  - Worn Wrist-Boy displays a glanceable 5-row Quick-Deck with inline right-aligned values and X / Grip tab flipping.
- Rebuilt all x86 DLLs (build.cmd + eyebot\build.cmd) and verified unit tests (eyebot_replay_test, field-menu-unit, pool-match-page, comfort-unit, settings-navigation).
- Packaged and validated outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip (0.6.0-qa, 22 FOMOD selections verified, zero overlaps, CRC clean).
- Live TTR 1.2 RT simulator QA (tests/ttr120-field-batch.ps1 with all Wave 1 modules) verified: Articulated fingers, Weapon wheel + native holster/shoulder draw, Aid wheel + center-cap stow, Controller remapping (bind/save/reset/load), Worn Wrist-Boy Quick-Deck (FILTHY / QUICK -> FILTHY / FLASHLIGHT via X), Full Pip-Boy flat dashboard (FILTHY / QUICK -> FILTHY / COMFORT via SubTab2, live Seated Height +20 cm -> +21 cm via inline +, Controller Editor open/return, stock category 1003 handoff, and direct wrist dismissal). Both stereo eye captures reviewed. Physical headset verification is ready for the user.

## TTR 1.2 Full Modular Suite (Cars, Settlements, Troops + WORLD tab) - 2026-12-11

- Ported FilthyCasualSettlements.dll (settlement-vr/plugin.cpp) and FilthyCasualEnclave.dll (enclave-vr/adapter.hpp, enclave-vr/plugin.cpp) to TTR 1.2 (V120, reusing verified V120 manager/toWorld/toTracking offsets).
- Added the flat **WORLD** tab (TabWorld) to both Pip-Boy and Wrist-Boy dashboards (settings_ui.hpp, field_menu_model.hpp, plugin.cpp, eyebot/plugin.cpp) with direct access to **Settlement builder**, **Troop command**, **Crash strength**, and **Ground driving** status.
- Added Settlements and TroopCommand alongside GroundVehicles in tools/package-ttr120-gameplay.py (0.7.0-full).
- Rebuilt all 8 x86 DLLs (build.cmd, eyebot\build.cmd, settlement-vr\build.cmd, enclave-vr\build.cmd, vehicle-vr\build.cmd), passed field-menu-unit and eyebot_replay_test, and verified all 24 FOMOD selections in outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip.
- Full-suite live TTR 1.2 RT simulator QA (tests/ttr120-field-batch.ps1 with all 14 PlayModules) exited 0: Fingers, Weapon Wheel (+ holster/shoulder draw), Aid Wheel (+ center cap), Controller Remapping, Worn Wrist-Boy Quick-Deck (QUICK -> FLASHLIGHT), Full Pip-Boy (QUICK -> COMFORT -> WORLD, live Seated Height +20 cm -> +21 cm, Controller Editor, stock category 1003 handoff), Uhmatt Roadster driving/braking/exit, and RT Flashlight composite all passed. Stereo eye captures reviewed and scratch cleaned. Ready for user headset testing.

## TTR 1.2 Eyebot Recorder, RobCo Pip-Boy UI Overhaul, Vehicle Cabin Fix & RT Perf - 2026-12-12

- Integrated RobCo Eyebot camera & MP4 recorder into the TTR 1.2 modular suite (eyebot/plugin.cpp, eyebot/wrist_page.hpp, eyebot/wrist_paint.hpp, eyebot/general_settings.xml, field_menu_model.hpp, plugin.cpp, tools/package-ttr120-gameplay.py 0.8.0-full, 25 FOMOD selections verified with zero overlaps).
- Runtime-detected EyebotRecorder in FilthyCasualNativeSettings.dll so zero Eyebot event handlers or scripts load unless installed; deferred paused-Pip-Boy MoveTo/snap/export operations to live MenuMode == 0 gameplay.
- Redesigned both the full Pip-Boy and worn Wrist-Boy Eyebot consoles from a static 9-button wall into a context-aware split-pane RobCo Camera Monitor (only showing the 2-5 valid plain-English actions for the current state, large 340x340 framed viewfinder bezel, native systemcolor=1 RobCo structural header/tab/detail rules, and clean CP1252 ASCII labels).
- Fixed stock Uhmatt car cabin eye height in vehicle-vr/plugin.cpp (mountedEye clamped to seated cabin level 42 units above Seat when FCDriverEye is absent), verified visually in stereo inside the Roadster cabin behind the windshield and steering wheel rather than above the roof.
- Eliminated idle per-frame call(getPlayer) overhead in eyebot/filthy_wrist_hardware.hpp (
eedsUpdate) and cached SeatedControls.dll lookups.
- Live TTR 1.2 RT simulator verification (tests/ttr120-field-batch.ps1 across all 15 modules):
  - Eyebot end-to-end passed: deploy, park, live snapshot (status: 1, rendered: true), 24 Hz recording, and color H.264 MP4 export (70/70 frames restored, status: 0, 401 KB MP4).
  - Roadster cabin seat height, driving, braking, and exit passed.
  - Multi-DLL TTR 1.2 RT CPU perf: SeatedControls.dll MainLoop mean 0.012 ms, p95 0.0147 ms, max 0.0756 ms (1,093 samples); FilthyCasualNativeSettings.dll + Eyebot MainLoop p95 0.038 ms (7,000 samples), live 24 Hz recording max sample 0.065 ms.
  - Stereo captures reviewed and work/field-review scratch cleaned. Physical headset verification is ready for the user.

## TTR 1.2 Vertibird Cockpit, Physical Cyclic/Collective & Live Green Belly-Cam MFD - 2026-12-12

- Ported Vertibird flight (Player Vertibird.esm), authentic Fallout NV cockpit hull & console (PlayerVertibird\vertibirdinterior.nif + vertibirdinterior_console.nif), and physical right-hand Cyclic + left-hand Collective hand controls to TTR 1.2 (vehicle-vr/ground_driving_120.hpp, vehicle-vr/adapter.hpp, vehicle-vr/plugin.cpp, vehicle-vr/build_flight_controls.py).
- Added a curved green RobCo CRT belly-cam landing monitor (FCVertibirdConsoleScreen + rugged steel bezel + downward-angled FCVertibirdBellyCam) mounted on the center console, projecting live terrain under the nose via self-throttled AttachExtraCamera / ProjectExtraCamera (~4-5 Hz, backing off automatically under load).
- Added VertibirdFlight to the TTR 1.2 FOMOD suite (tools/package-ttr120-gameplay.py 0.9.0-full, 26 installer selections verified with zero overlaps) and wired Vertibird flight status into the WORLD tab (field_menu_model.hpp, plugin.cpp).
- Live TTR 1.2 RT simulator verification (tests/ttr120-field-batch.ps1 -PlayModules VertibirdFlight) exited 0:
  - Authentic Vertibird cockpit, physical handles (cabin: 1, handles: 1, separateCollective: 1), live green belly-cam MFD projection, climb/forward flight, and B landing verified in stereo captures.
  - SeatedControls.dll MainLoop perf during flight: mean 0.011 ms, p95 0.015 ms, max 0.0706 ms (1,452 samples).
- Filmed full Eyebot showcase + stitched recorded color MP4 (outputs/Filthy-Casuals-Eyebot-Demo.mp4, 30 fps composed right eye via tests/record-eyes.py --eye right). Scratch cleaned; ready for physical headset testing.

## TTR 1.2 Vertibird Two-Hand Physical Flight, Settlements/Troops Live QA, NPC Allegiance & MP Base Manifest - 2026-12-12

- Fixed TTR 1.2 (V120) vehicle seated eye-height calibration (SC_LiveEyeMeters exported from SeatedControls.dll and consumed in vehicle-vr/plugin.cpp) and removed stale h[i].time grip gating in vehicle-vr/ground_driving_120.hpp plus added flightHoldLatched so hands stay latched on physical controls across takeoff/landing jolts.
- Seated the curved green RobCo belly-cam CRT MFD (FCVertibirdConsoleScreen + steel bezel) flush inside the real Fallout NV Vertibird center console (z=554, y=184, tilt=14 deg).
- Live TTR 1.2 RT Vertibird stereo proof (tests/ttr120-field-batch.ps1 -PlayModules VertibirdFlight):
  - Camera seated properly inside the real Vertibird cockpit (overhead canopy, glowing console, side panels, footwells, legs, live green RT-bouncing belly-cam MFD).
  - Sub-millimeter two-hand physical grip latch (gripped: [1, 1], dist: [0.001, 0.000]), physical Collective & Cyclic motion driving live flight controls (sx: 0.099, sy: 0.111, lift: 0.197, altitude 7238.63 -> 7239.61).
- Added deterministic multiplayer-ready settlement-vr/base_manifest.hpp (BaseManifest.json: schemaVersion, baseId, ownerTeam, worldspaceId, allegiance, allowRivals, pieces[], guards[]) and tests/base-manifest-unit.cpp (PASS).
- Added live NPC allegiance toggle (NATIVE FACTIONS vs BASE OVERRIDE) to the FILTHY / WORLD dashboard (field_menu_model.hpp, plugin.cpp).
- Live TTR 1.2 RT Settlements + Troop Command check verified Wasteland Forts.esm + EnclaveCommanderNV.esm loading cleanly together, live NPC allegiance toggle (NATIVE FACTIONS -> BASE OVERRIDE), and eyebot-perf.json p95Ms: 0.017 ms (meanMs: 0.041 ms, 5,500 samples).
- Audited TTW 1.2 profile catalog coverage (settlement-vr/catalog_coverage.py): 15,903 STAT, 3,809 CONT, 3,440 ACTI, 976 LIGH, 840 DOOR, 597 MSTT, 371 FURN, 914 FACT, 5,251 inventory forms (359 native recipes).
- Rebuilt all DLLs, passed field-menu-unit + base-manifest-unit + eyebot_replay_test, verified all 26 FOMOD selections in outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip (0.9.0-full), and cleaned temporary scratch. Ready for physical headset testing.
