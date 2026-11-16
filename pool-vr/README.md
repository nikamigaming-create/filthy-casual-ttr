# Filthy Casual Pool

Physical pool at the Prospector Saloon for KUPOkinz's **A Tale of Two Realities (TTR)**. Practice at the table or ask Sunny for a game.

**Equipment development candidate — not a new public release.** The published version remains 0.2.0-beta. Native equipment interactions, a complete Sunny match and the new video are still undergoing acceptance. Local import success does not certify gameplay or headset comfort.

## Requirements

- A working **TTR 1.1.2** installation and its normal xNVSE, JIP LN, JohnnyGuitar, SUP and kNVSE dependencies.
- Your legally owned Fallout: New Vegas installation, including its original **Data** folder.
- Luke2172's [Pool Tables Of The Mojave v4](https://www.nexusmods.com/newvegas/mods/100097), downloaded from its author and installed separately.
- **Python 3.11** is the tested importer version, with NumPy and PyFFI.

Install the Python packages in a terminal if needed:

    py -3 -m pip install numpy PyFFI

**Filthy Casual TTR is optional.** Pool has its own input companion; the seated addon and direct Meta Link helper are not required. Keep using the VR runtime that already works with TTR. If Filthy Casual TTR is installed too, use a compatible build with the Pool input bridge (1.4.5 or newer).

This candidate accepts only this **TTWVR.dll** SHA256:

    7EB72860D209D9B9BDD774607220EE63323367AA9FA525F6EB1B23184F30F91E

## Install through MO2

1. Install and enable the original **Pool Tables Of The Mojave v4**. Keep **Pool Table Minigame.esp** enabled.
2. Install the supplied **Filthy Casual Pool** candidate ZIP in MO2.
3. Right-click our mod, choose **Open in Explorer**, then run **Prepare-Pool.cmd**.
4. Select the **original pool mod folder** containing **Pool Table Minigame.esp**. Then select the game's **Data folder** containing **FalloutNV.esm** and **Fallout - Meshes.bsa**.
5. Wait for **Setup complete**. Enable our mod below the original pool mod in MO2's left pane. Refresh MO2 if necessary, then enable both **Filthy Casual Pool.esp** and **Filthy Casual Pool Equipment.esp**.
6. Launch your normal TTR executable through MO2.

Run setup again after updating this addon. If setup reports an unsupported original file, stop and check that you selected the verified v4 mod folder. An import failure leaves the original game and original mod untouched.

For an explicit Python installation or noninteractive setup:

    .\Prepare-Pool.ps1 -OriginalModPath "C:\Mods\Pool Tables Of The Mojave" -GameDataPath "C:\Games\Fallout New Vegas\Data" -Python "C:\Python311\python.exe"

## What local setup does

Setup verifies the original pool files, reads the required assets from your own installation, and builds the equipment and integration inside this addon. It downloads nothing, edits neither original installation, and changes no global OpenXR settings.

The candidate must include the Python equipment importer, script generator, verified setup recipe and newly authored Sunny animations. **Game meshes, textures, the equipment plugin and source-derived pool scripts are generated locally.** Keep your prepared addon private; do not redistribute its generated files. **LOCAL-IMPORT.json** records the local outputs.

The portable installer has passed a local import and modified-source rejection check. The current equipped-cue match clip has been reviewed in both eyes. This does not establish physical-headset comfort or every possible equipment handoff.

## Solo Trick Shots / Pool V.A.T.S.

Choose **Solo Trick Shots (Pool VATS)** when activating the table. Normal practice
and Sunny matches do not enable assistance.

1. Draw your Pool Cue and hold **right trigger** for half a second.
2. The real balls receive green brackets. Point with the left hand and press
   **left trigger** to select one, or press **X** to cycle the remaining balls.
3. The selected ball gets a stronger gold box and number. The planner previews
   cushion contacts and ball paths; selecting a ball never takes the shot.
4. When **SHOT QUEUED** appears, press **A** to execute that plan through normal
   table physics. Release right trigger or press **B** to cancel without shooting.
   Release the trigger before opening another plan.

The original game's V.A.T.S. sound records play locally; no game audio is bundled.
The highlights, labels and path geometry are newly authored addon assets.

## Playing

- Activate the saloon table for practice, or ask Sunny **Care for a game of pool?** while she is free. Put other weapons away; an equipped Pool Cue can stay drawn.
- Four spare cues stand in a wooden rack against the wall beside the jukebox. Pull one from the open-front slots using normal grab or gravity-glove controls.
- Use TTR's normal **Take** action on a racked cue to put it in **Weapons**. Previously stored miscellaneous cues convert one-for-one to the original Pool Cue weapon. Select it normally or through Filthy Casual TTR's weapon wheel.
- In pool mode, the right hand cradles the rear of the equipped cue with its thin tip forward. Bring your left hand alongside the shaft with an open-bridge orientation and squeeze to engage the bridge. Stroke with the right hand: the shaft slides through the left bridge. Release the left squeeze or move away to disengage.
- The normal weapon selection and holster state remain owned by TTR. A deliberate right squeeze releases Filthy Casual TTR's convenience hold back to native controls. Leaving pool keeps your selected weapon.
- Filthy Casual TTR's wheels remain available during pool: hold the opposite **thumb-rest sensor** and double-tap the wheel-side thumb rest. Right is weapons, left is consumables. B closes an open wheel before it can leave the match. Native dialogue keeps its own button presses.
- Cue, chalk, triangle and balls use native equipment pickup. During a match, a disturbed live ball must return to its original spot before play resumes.
- After a scratch on your turn, pick up the cue ball and release it at a clear position on the cloth.
- **B** leaves the game. Menu remains available. A completed match releases Sunny automatically.

The original mod supplies ball physics and **two-shot house rules**. A foul grants the incoming player two shots; a scratch allows cue-ball placement. Clear your group before potting the eight. There are no wagers.

The saloon uses one playable ball set. The original duplicate table decorations are replaced only if they remain near their authored positions and are not held or being pulled. Starting a game no longer throws table clutter away. Cues still at the old default storage position migrate to the wall rack once; moved or held cues are preserved.

The integration currently targets this saloon and Sunny's supported rig. Loading resets the active match; it does not repeatedly reset equipment you have moved. Physical-headset comfort and the complete equipment flow remain unverified in this candidate.

Credit: KUPOkinz (TTR), Luke2172 (original pool mod), Nikami (VR addon and new animation). Their mods remain separate downloads.
