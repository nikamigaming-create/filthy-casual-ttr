# Filthy Casual Pool

Physical pool at the Prospector Saloon for KUPOkinz's **A Tale of Two Realities (TTR)**. Practice at the table or ask Sunny for a game.

**Equipment development candidate — not a new public release.** The published version remains 0.2.0-beta. Native equipment interactions, a complete Sunny match and the new video are still undergoing acceptance. Local import success does not certify gameplay or headset comfort.

## Taking a shot

Start a rack at the Prospector Saloon table or challenge Sunny. During the match, open **FILTHY → WORLD → Pool match** on the Pip-Boy or Wrist-Boy. Keep the other hand near the wrist screen while using the buttons. The first row shows whose turn it is. Use **Next game** to choose eight-ball, nine-ball or saloon six-red snooker. Use **Play with** to choose practice, Sunny, trick shots, or two people sharing one headset. Select **Start new rack** twice to change games or **End match** twice to leave.

In six-red snooker, pot a red, then a colour. The first colour struck serves as the nomination. After the last red and its bonus colour, clear yellow, green, brown, blue, pink and black in order. The page shows points and the ball on. The saloon game uses the existing table and its ball-in-hand placement. Tournament free-ball and foul-and-miss rulings need a referee and are outside this ruleset.

New profiles default to Physical. Existing preferences stay in effect. The page also has switches for the trick-shot planner and for writing and erasing on the wall board.

Draw the pool cue, keep your right hand at the butt and put your left hand farther forward on the shaft. Pull the left trigger halfway to plant the bridge. Keep it held through impact.

- In **Physical**, aim with both hands and move the rear hand through the white. To hold the angle, squeeze the left trigger fully. B returns to free aim. Ease back to half pressure before squeezing again. Turn **Front trigger lock** off in **Pool match** if you want the full left trigger range for free aim. A right stick click or right trigger tap can also lock the line. Release the left trigger to leave the stance. Leave room for a short forward stroke along the shaft before contact. A stalled frame, a sideways sweep or settling the tip on the white should never add power.
- In **Easy**, aim the tip just behind the cue ball. Squeeze and release the right trigger. A gentle partial pull gives a soft shot. A quick full pull gives a harder shot.

**Cue feedback** is on by default. A short pulse in the left controller signals a lock. The right controller can give a speed-dependent tap on contact. Switch these extra cues off under **WORLD → Pool match**. The game's own vibrations still work either way and can take priority while you lean or swing. It uses an existing two-hand OpenXR vibration action, allows an occupied hand to finish its current pulse within the original 90 ms window, and drops late or interrupted requests. The game still accepts shots with no vibration device.

Release the left trigger to walk around or reposition. The loose rack cue can be equipped from Weapons for the guided stance.

## Requirements

- A working **TTR 1.1.7** installation and its normal xNVSE, JIP LN, JohnnyGuitar, SUP and kNVSE dependencies.
- Your legally owned Fallout: New Vegas installation, including its original **Data** folder.
- Luke2172's [Pool Tables Of The Mojave v4](https://www.nexusmods.com/newvegas/mods/100097), downloaded from its author and installed separately.
- **Python 3.11** is the tested importer version, with NumPy and PyFFI.

Install the Python packages in a terminal if needed:

    py -3 -m pip install numpy PyFFI

**Filthy Casual TTR is optional.** Pool has its own input companion; the seated addon and direct Meta Link helper are not required. Keep using the VR runtime that already works with TTR. If Filthy Casual TTR is installed too, use a compatible build with the Pool input bridge (1.4.5 or newer).

This candidate accepts only this **TTWVR.dll** SHA256:

    119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27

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

## Pool VATS

Turn on Pool VATS under WORLD > Pool match. On your turn, get behind the white ball and bring the tip of your equipped cue close to it. Support the shaft with your left hand and hold the left trigger.

Move your hands to change the angle. The lines on the cloth predict the cue ball and first object ball for a centered, medium-speed strike. A red path warns of a scratch. Releasing the bridge clears the lines.

In Physical mode, pull back and stroke through the white ball. For a fixed line, squeeze the left trigger fully or tap the right trigger or right stick. In Easy mode, squeeze and release the right trigger while braced. Both modes require contact. The guide cannot move the cue or take a shot.

## Playing

- Activate the saloon table for practice, or ask Sunny **Care for a game of pool?** while she is free. Put other weapons away; an equipped Pool Cue can stay drawn.
- **Local 2-Player (Share Headset)** lets two people take turns on one headset under the selected rules. Online TTR matches still need synchronization and testing on two clients.
- Four spare cues stand in a wooden rack against the wall beside the jukebox. Pull one from the open-front slots using normal grab or gravity-glove controls.
- Use TTR's normal **Take** action on a racked cue to put it in **Weapons**. Previously stored miscellaneous cues convert one-for-one to the original Pool Cue weapon. Select it normally or through Filthy Casual TTR's weapon wheel.
- Hold the cue at the rear with your right hand. Rest your left hand on the shaft ahead of the grip and keep its trigger held through impact. You can brace on the felt or rail. Release the left trigger to leave the stance. In **Physical**, slide your right hand forward to strike. A full left trigger pull, right trigger tap or right stick click locks the line. In **Easy**, address the white and squeeze and release the right trigger. The cue holds its follow-through while your bridge stays in place.
- The normal weapon selection and holster state remain owned by TTR. A deliberate right squeeze releases Filthy Casual TTR's convenience hold back to native controls. Leaving pool keeps your selected weapon.
- Filthy Casual TTR's wheels remain available during pool: hold the opposite **thumb-rest sensor** and double-tap the wheel-side thumb rest. Right is weapons, left is consumables. B closes an open wheel before it can leave the match. Native dialogue keeps its own button presses.
- Find the cue chalk and ball-return tray on the lower scoreboard shelf. Cue, chalk, triangle and balls use native equipment pickup. During a match, a disturbed live ball must return to its original spot before play resumes.
- After a scratch on your turn, pick up the cue ball and release it at a clear position on the cloth.
- **B** backs out one step per press: unlock the line, leave stance, then leave the match. If no stance is active, one press leaves the match. Menu remains available. A completed match releases Sunny automatically.

The original mod supplies ball physics and **two-shot house rules**. A foul grants the incoming player two shots; a scratch allows cue-ball placement. Clear your group before potting the eight. There are no wagers.

The saloon uses one playable ball set. The original duplicate table decorations are replaced only if they remain near their authored positions and are not held or being pulled. Starting a game no longer throws table clutter away. Cues still at the old default storage position migrate to the wall rack once; moved or held cues are preserved.

The integration currently targets this saloon and Sunny's supported rig. Loading resets the active match; it does not repeatedly reset equipment you have moved. Physical-headset comfort and the complete equipment flow remain unverified in this candidate.

Credit: KUPOkinz (TTR), Luke2172 (original pool mod), Nikami (VR addon and new animation). Their mods remain separate downloads.

## Wall chalkboard
The Prospector Saloon board records completed racks for **You / Sunny** or
**Player 1 / Player 2**. A fifth mark crosses the previous four. Grab the white
chalk or felt eraser off the board's ledge. Touch the chalk tip to the slate
and drag to draw, or wipe with the felt face. Your edits change the board only.
The board retains scores and manual edits between racks in the current session.
Loading a save starts a clean board. This build tracks two sides.
