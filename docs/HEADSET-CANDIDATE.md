## December 23 | TTWVR 1.3.1 headset playtest

Open [the 90-check test sheet](../outputs/Filthy-Casuals-1.3-Checklist.html).
Choose **First run** for 16 checks. It keeps your test results locally and
can export a backup. The installer has 29 choices including The Waste.
The profiles below are installed on TTWVR 1.3.1. Start Steam and Virtual Desktop,
then open one launcher. Leave its window open. Use **Load** and save in
a new slot. Keep road saves with their expansion.

* [Play FC Core Plus 1.3.cmd](../Play%20FC%20Core%20Plus%201.3.cmd)
  opens **FC Core Plus 1.3**. Choose **Load > FC_Stocked** in the saloon.
  The [Rides & bodies filter](../outputs/Filthy-Casuals-1.3-Checklist.html#core-plus)
  has nine checks. Use this slot for the rides, races and big mutants.
  The starter is a normal human. It does not pre-recruit a companion.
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

The game can pause on loading or crash during shutdown. Wait for each save
to finish. The **Lamp worn on** row on the LIGHT page puts the flashlight on
your head, with its cord running to the Wrist-Boy.
[Current results and open questions](STATUS.md) include the simulator limits.

# TTWVR 1.2 private headset test

## Choose your session

* [Play The Waste.cmd](../Play%20The%20Waste.cmd) opens **FC The Waste Test**.
  This profile adds the road and keeps its own save folder. Start with
  **Load → FC_Stocked**, leave the Prospector Saloon, then head north
  to **The Waste - Goodsprings - West Pass**. At the fire, point at the
  mailbox and press **A** to rent a roadster. Confirm the 75 caps. Aim at
  the car and press **A** to board. Follow the road past the dispatch.
  Use the radio instead to travel on foot. See the [road guide](wastes/The-Waste.txt).
* [Play FC Headset Test.cmd](../Play%20FC%20Headset%20Test.cmd) opens **FC Headset Test**
  without the expansion. Both launchers wait for the active simulator
  case to finish. Leave the launch window open. Use a fresh save slot
  in each profile and let the save finish before quitting.

**Use a separate test save.** Some simulator sessions crash while the game closes, including sessions without the add-on. Save in a new slot and wait for the save to finish before quitting. Keep the original `FC_Stocked` pair intact. This local build is for testing. The [simulator results](../outputs/Headset-QA.md) track shutdown separately.

## First session

1. Connect the headset to Virtual Desktop and start Steam. Close any personal MO2 and Fallout sessions.
2. Run [Play FC Headset Test.cmd](../Play%20FC%20Headset%20Test.cmd) in this checkout. If the private simulator is running a batch, the launcher waits for the current case and takes priority over the next one. Leave the launcher open. It uses Virtual Desktop's 32-bit OpenXR runtime for this process and leaves the system default alone.
3. Choose **Load → FC_Stocked** in **FC Headset Test**. Save to a new slot. Avoid Continue when switching profiles.
4. Raise the left wrist and turn the screen toward you. Bring your right hand near the screen. Hold the right trigger and squeeze and release the right grip until **FILTHY** appears. With the wrist still raised and your hands close, briefly tap the left trigger to open the paused Pip-Boy. Tap again to close. Holding the trigger near the wrist operates the light. Check seated height under **Comfort**. Try **Gear** and **World** and return to **Quick** in both views.
5. Hold the right thumbrest and tap the left twice to open Aid. Use A for next, X for previous, B to cancel. Check that items and the center cap appear without backing plates. Empty spaces should stay clear. Touch Stimpak, then open the wheel and touch the center cap. Check that the count is unchanged. Reverse the thumbrests to open the weapon wheel.
6. Equip **Kupo's Controls** from the inventory's Weapons page with your hands at reading height. Right trigger turns forward and left trigger turns back. Press **B** to stow it **before loading another save**. Keep a separate save before testing [table placement](CONTROLS-BOOK-CURRENT.md).
7. Save to a new slot. Quit through the game. Report a crash during shutdown separately from problems during play.

If something goes wrong, note the tab or action, which hand you used, what you saw in each eye and whether it repeats after loading. Avoid overwriting presets or existing favorites. The base game and native VR plugins can share settings outside MO2.

## Longer test

| Feature | Try this | Check |
|---|---|---|
| Movement | In an open area, ease the left stick forward, push it fully, then click it. Release and try reversing. Use right stick down twice, then up. | Check for walking, running, sprint, a clean stop, sneaking, standing and a jump. Keep the first stick click short to avoid auto-walk. |
| Visibility | Compare the weapon wheel facing a dark wall and facing the lit part of the saloon. Turn your wrist toward your face and try the paused panel as well. | Some weapon silhouettes blend into shadows. The wrist uses small type. Note the item, lighting and viewing distance if either eye has trouble. |
| Reading | Turn several pages near a lamp, then outside. Try the [closed book](CONTROLS-BOOK-CURRENT.md) over a clear tabletop. | Read the small print with either eye. The cover should rest on the surface. Picking it up once should restore one copy. |
| Gear | With hands empty, open **Gear → Holster layout**. Try an unused preset, approach a slot, hold for three seconds, then pull away. | The preview stays visible while hovering. Loading a preset should never overwrite a saved layout. |
| Mapping | Open **Controls**. Check bindings, then back out without saving. | Both controller icons appear and the active row follows your input. |
| Light | Hold the left trigger by the wrist. Sweep a wall, a nearby object and a distant surface. | Look for doubled edges, flickering or a missing eye. Shadow distance starts at 15 m. |
| Bottle | Put a used bottle down gently. Then try a firm in-game impact with the same empty. | Check for one break, a positional sound and brief particles. A crowded surface can omit the mark. |
| Pool | At the Prospector Saloon table, try Easy before Physical. Use left trigger for the bridge and right trigger to shoot in Easy. | Check seated reach, whether your hand stays attached and whether Sunny takes her turn. |
| Travel | Try the Roadster with both hands on the rim, then release and use the left stick. Accelerate with right trigger and brake with left trigger. Stop and press B. | Your knees should clear the grips while holding the wheel. They rise during hands-free steering. Check the horizon and passenger exits. Press X at first boarding to adjust the seat, A to save or B to cancel. |
| Building | Outdoors, choose **World → Settlement builder**. Aim at level ground. X and Y step through pieces, B backs out. | Try rotating with the right stick. Verify the cost before you confirm any placement. |
| Recorder | Open Eyebot under **World**. Park it, start a short recording and stop before saving. | Check that control returns after export. The clip is the Eyebot camera's own view. |
| Restart | After saving and closing the game, start the same launcher again and choose **Load**. Pick the new slot you made. | Check where you are and what you’re carrying. Open and cancel Aid, then check the inventory again. |

For flight, mounting, additional construction and controller details, see the [controls reference](TTR-CONTROLS-CURRENT.md). Test multiplayer only with an intended partner. Normal hosting can list your session online.

## What the test slot changes

The test slot has local saves, its own add-on presets and an independent MO2 mod. It starts at 100% resolution with Balanced DLSS, ray tracing and frame generation off, and single-threaded game audio. Voice input is off. These choices keep the first test close to the simulator setup. Select **TTWVR 1.2 - Filthy Flashlight** in MO2 to return to the regular profile.

The Aid and weapon wheels default to the plain view. Touch the items themselves. The center cap returns the held item. Optional slot decorations require an explicit `WheelMarkers=1` under `[Selector]` in the profile’s `SeatedControls.ini`. They do not change touch targets.

Run `python tools/headset_candidate.py --check` to verify the local build and save pair without launching. With MO2 and the game closed, `--refresh` updates only known code, menu, reader mesh, wheel assets and pool script files from the local build. It stops if a managed file was locally edited. It leaves existing settings and saves in place.

## Plan

1. Check the host digest, local saves, x86 builds, candidate modules and archive separately.
2. Test wheel ownership, book reload, holster persistence and menu navigation in the private simulator. Measure the game-thread callback with gameplay idle and Gear open.
3. Exercise the content groups on the same candidate. Treat an unavailable fixture, a failed assertion and a crash during shutdown as separate failures.
4. Prepare an independent MO2 profile with the matching reader, candidate plugins, local dependencies and a copy of the stocked save. Verify it before launch.
5. Check reach, text size, movement, audio and frame pacing in the physical headset. Keep the installer on hold pending independent tests against its exact files.

## Visual review criteria

| Scenario | Motion and minimum interval | Required observations | Failure examples |
|---|---|---|---|
| Gear | Two seconds of head translation and yaw | Current composed stereo pair for each sample, changing poses, matching menu and selected row, readable note | Missing eye, repeated frames, missing text, overlapping labels |
| Reader | At least ten seconds, page turns and opposing hand movement | Same book in both eyes, both hands connected and outside pages, stable cover, visible page changes | Detached hand, page overlap, flicker, blank world |
| Wheel | Open, page both ways, select, stow over ten seconds | Matching slot and item in each eye, correct native owner and inventory counts | Wrong hand, duplicate, missing item or world |
| Travel | At least thirty seconds of turns and braking | Both arms reach controls, coherent horizon, no unrequested recenter | Camera clipping, hand separation, reset |

Use the checkout simulator and final-eye feed for simulator review. Reject absent or stale frames. Sampled frames alone cannot establish smooth playback. Require separate physical feedback for visual comfort and hand alignment.
