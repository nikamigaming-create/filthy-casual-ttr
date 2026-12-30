# Filthy Casuals | Powered Table Tour

**Local VR playtest for TTWVR 1.3.1.** The tour adds first-win stakes and telescoping prize cues. Use a spare profile and fresh local saves. Keep all of the same plugins enabled throughout that playthrough.

[Find an opponent and prize](../outputs/FC-QA-Terminal/Prizes.html) · [Spreadsheet](../outputs/FC-QA-Terminal/Opponents.csv) · [Watch the mechanism](../outputs/FC-QA-Terminal/Power-Up.mp4) · [Three-target drill](../outputs/FC-QA-Terminal/Drill.mp4)

## Set up the test profile

1. Enable the TTW setup with Fallout3.esm and Pool Tables of the Mojave with Pool Table Minigame.esp. Use the [Terminal installer](../outputs/Filthy%20Casuals%20TTWVR%201.3.1%20-%20Terminal.zip) with the pool module, its input companion and Saloon Nine guests. Enable the pool plugins and FCSaloonNine.esp.
2. Install [Powered QA](../outputs/FC-Pool-Tour/FC%20Table%20Tour%20-%20Powered%20QA.zip) as a separate MO2 mod below Terminal. Use **one** tour package. Disable the original Table Tour QA mod in this new profile. Powered replaces its contents and includes the updated Sunny stakes plugin.
3. Let Powered win the pool scripts, DLLs, meshes and stakes plugin conflicts. Enable FC Table Tour.esp last among the pool plugins. Start a fresh local playtest. Keep test saves separate from ongoing characters.

## At the table

* Try the Prospector Saloon in Goodsprings, Moriarty's Saloon in Megaton or the Ninth Circle in Underworld. Activate the table and choose **Opponents and prizes**, a name and the game. Schedules, quests, combat and conversations can make a challenger unavailable. Each of Sunny's three difficulties has a different prize.
* Hold the cue near the butt with the right hand. Place the left palm under the shaft and squeeze the left trigger halfway. With a clear line, stroke with the right hand. Squeeze the left trigger fully to lock the line in Physical. Tap B to unlock. Release the left trigger before changing position.
* **Easy** is under **FILTHY → WORLD → Pool match → Shot mode**. Keep the bridge in place. Start the tip about a hand's width from the white. Pull the right trigger to set the pace and release to shoot. If **OUT OF REACH** appears, bring the tip closer. If no line appears with the guide on, check where both hands and the tip actually are. Lift clear of the cushion and approach again.
* First wins award caps and one named cue. Leave with B once the stance and menus are closed. Check inventory before and after a rematch. For local turns choose **Two players → Pass the headset**. Host and Join require both players on matching TTWVR builds at the same table. Treat those two options as experimental.

## In the field

1. Select a prize cue in Weapons and draw it with the right hand. Leave room in front. Keep hold of the grip. The handle stays in hand while seven sleeves extend in sequence. The last lock at about 1.22 seconds switches on the live effect. The compact length is about 25 cm and the playing length is about 147 cm.
2. A glass laser, green plasma bottle, brass air hammer, retractable spurs, caged burner or violet arc tube fits each prize. In the field these are melee weapons. Damage and critical bonuses belong to each weapon record. Actual health lost also depends on condition, skill and target. The effects are visual. There are no shots, fuel costs, extra damage scripts or crafting menu. The house cue keeps its original model.
3. While playing, leave the cue extended. The striking effects go cold. Some models retain a dim guide. The table pins the cue grip and temporarily guards the player. Check health and inventory on leaving. Use a disposable save until the fit has been confirmed with your controllers.
4. Away from the table, bring your free left palm within about 10 cm of the **rear cap**. Start squeezing the left trigger while your hand is there and hold it past halfway for about half a second. Keep the hand still until the cue folds away. A brief tap leaves it open. The same inventory item should remain.

## Reading the evidence

The [field book](../outputs/FC-QA-Terminal/Prizes.html) separates a loaded record, a physical opponent break, a direct payout script check, a completed win and a credited melee hit. A script check tests one payment, a mismatched opponent and a duplicate request. It cannot show that a challenger reaches the table. A supplied range sample cannot show that a win issued the cue. A practice robot is a disposable game actor. No score, turn, ball or winner is assigned to finish a match.

Build the x86 pool component with `pool-vr\build.cmd` after the main build. Use `python -B tools/powered_cues.py` to stage against the matching parent archives. Run `python -B tools/powered_cues.py --verify` before testing. In the isolated profile select `FC_TOUR_POWERED=1`, `FC_TOUR_QA` equal to the staged SHA-256 and the matching bike and terminal manifests. Use the repository's xrsim runtime and current final eyes. Launch the packages with `tests/installer_qa.py`.

Use `tests/installer_checks.py` to run `tour lab verify`, visit a room and run `tour full 3 22` for Chet. The fixture places the player's feet at the rail. It uses controller poses to play shots. After a win run `tour rematch 3`, `tour restore 3`, another rematch and `tour lab real 5` at the range. Use a separate fixture for `tour pay` and `tests/cue_batch.py`. Check `tests/prize_guide.py` and `tests/addon_evidence.py cues --plan` before publishing. Only local game recordings from the selected builds qualify. No physical headset fit or haptic quality can be inferred from them.
