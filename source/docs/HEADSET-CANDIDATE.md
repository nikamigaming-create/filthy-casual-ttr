# TTWVR 1.2 private headset test

**Use a separate test save.** Some simulator sessions crash while the game closes, including sessions without the add-on. Save in a new slot and wait for the save to finish before quitting. Keep the original `FC_Stocked` pair intact. This local build is for testing. The [simulator results](../outputs/Headset-QA.md) track shutdown separately.

## First session

1. Connect the headset to Virtual Desktop and start Steam. Close any personal MO2 and Fallout sessions.
2. Run [Play FC Headset Test.cmd](../Play%20FC%20Headset%20Test.cmd) in this checkout. If the private simulator is running a batch, the launcher waits for the current case and takes priority over the next one. Leave the launcher open. It uses Virtual Desktop's 32-bit OpenXR runtime for this process and leaves the system default alone.
3. Choose **Load → FC_Stocked** in **FC Headset Test**. Save to a new slot. Avoid Continue when switching profiles.
4. Raise the left wrist and turn the screen toward you. Hold the right trigger and squeeze and release the right grip until **FILTHY** appears. A short left trigger tap toggles the paused Pip-Boy. Holding it near the wrist operates the light. Check seated height under **Comfort**. Try **Gear** and **World** and return to **Quick** in both views.
5. Hold the right thumbrest and tap the left twice to open Aid. Use A for next, X for previous, B to cancel. Look for a brass plate behind each item and the center cap. Empty spaces should stay clear. Touch Stimpak, then open the wheel and touch the center cap. Check that the count is unchanged. Reverse the thumbrests to open the weapon wheel.
6. Equip **Kupo's Controls** from the inventory's Weapons page with your hands at reading height. Right trigger turns forward and left trigger turns back. Press **B** to stow it **before loading another save**. Keep a separate save before testing [table placement](CONTROLS-BOOK-CURRENT.md).
7. Save to a new slot. Quit through the game. Report a crash during shutdown separately from problems during play.

If something goes wrong, note the tab or action, which hand you used, what you saw in each eye and whether it repeats after loading. Avoid overwriting presets or existing favorites. The base game and native VR plugins can share settings outside MO2.

## Longer test

| Feature | Try this | Check |
|---|---|---|
| Reading | Turn several pages near a lamp, then outside. Try the [closed book](CONTROLS-BOOK-CURRENT.md) over a clear tabletop. | Read the small print with either eye. The cover should rest on the surface. Picking it up once should restore one copy. |
| Gear | With hands empty, open **Gear → Holster layout**. Try an unused preset, approach a slot, hold for three seconds, then pull away. | The preview stays visible while hovering. Loading a preset should never overwrite a saved layout. |
| Mapping | Open **Controls**. Check bindings, then back out without saving. | Both controller icons appear and the active row follows your input. |
| Light | Hold the left trigger by the wrist. Sweep a wall, a nearby object and a distant surface. | Look for doubled edges, flickering or a missing eye. Shadow distance starts at 15 m. |
| Bottle | Put a used bottle down gently. Then try a firm in-game impact with the same empty. | Check for one break, a positional sound and brief particles. A crowded surface can omit the mark. |
| Pool | At the Prospector Saloon table, try Easy before Physical. Use left trigger for the bridge and right trigger to shoot in Easy. | Check seated reach, whether your hand stays attached and whether Sunny takes her turn. |
| Travel | Try the Roadster with both hands on the rim, then release and use the left stick. Accelerate with right trigger and brake with left trigger. Stop and press B. | Your knees should clear the grips while holding the wheel. They rise during hands-free steering. Check the horizon and passenger exits. Press X at first boarding to adjust the seat, A to save or B to cancel. |
| Building | Outdoors, choose **World → Settlement builder**. Aim at level ground. X and Y step through pieces, B backs out. | Try rotating with the right stick. Verify the cost before you confirm any placement. |
| Recorder | Open Eyebot under **World**. Park it, start a short recording and stop before saving. | Check that control returns after export. The clip is the Eyebot camera's own view. |

For flight, mounting, additional construction and controller details, see the [controls reference](TTR-CONTROLS-CURRENT.md). Test multiplayer only with an intended partner. Normal hosting can list your session online.

## What the test slot changes

The test slot has local saves, its own add-on presets and an independent MO2 mod. It starts at 100% resolution with Balanced DLSS, ray tracing and frame generation off, and single-threaded game audio. Voice input is off. These choices keep the first test close to the simulator setup. Select **TTWVR 1.2 - Filthy Flashlight** in MO2 to return to the regular profile.

For the original plain wheel, close the game and set `WheelMarkers=0` under `[Selector]` in `D:\TTWVR\Filthy Flashlight\profiles\FC Headset Test\SeatedControls.ini`. Add the section if absent. Set it to `1` to bring the guides back. This changes only the decoration. The items themselves are the touch targets.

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
