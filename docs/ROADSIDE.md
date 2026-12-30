# Filthy Casuals | Roadside motorcycles

**Local VR playtest for TTWVR 1.3.1.** Use a separate MO2 profile with local test saves. The dependency is the installed Uhmatt Drivable Cars 8b with UmDrivingVIIIb.esp. Keep the ordinary install and existing playthrough separate. The fitted meshes belong to this local setup. Keep them out of archives and Git.

[Watch the ride](../outputs/FC-QA-Terminal/Road-Test.mp4) · [Review both eyes](../outputs/FC-QA-Terminal/Road-test-stereo.mp4) · [Measurements](../outputs/FC-QA-Terminal/Road-Test.json)

## Try it

1. Enable the current Terminal installer with Ground Vehicles and the 8b dependency. In a separate MO2 test profile add the **contents** of [roadside-local](../build/vehicle-vr/roadside-local) as a separate mod named FC Roadside Local. Its top level should contain Meshes and NVSE. Let this win the vehicle DLL and motorcycle model conflicts. Keep the matching vehicle input layer enabled. There is no extra ESP.
2. Start with the parked bike by the windows of the Prospector Saloon in Goodsprings. Holster, leave combat and approach on foot with one 8b gas can. Crouch beside the bike, aim at its body and hold X for about three quarters of a second. **Leave it** is the default and spends nothing. For a first fill, tap down on the left stick to highlight **Use 1 gas can**, then press A. An obstructed site, poor ground or a rider too close to the wheels can prevent an offer.
3. Stand, point at the saddle and press A. At the first seat prompt, tap X and release all controls. Use the left stick for side and fore/aft position, the right stick for height. Adjust in centimetres. A saves, X resets, B cancels. Taking the bars accepts the default seat. Each bike remembers its own setting.
4. Sit upright with loose shoulders. Rest your hands where the grips are and squeeze. The initial right-hand angle becomes neutral. Push one grip forward and pull the other one back to turn. The left stick also steers. The tank banks and pitches with the road test while the camera stays with your head. Reach and comfort require a headset check.
5. Brake to rest and press B to dismount. Return near the original parking place before choosing storage. Crouch there and hold X, then choose **Return bike**. The original prop returns. Later, crouch and hold X to retrieve the same bike with its remaining fuel, cargo and seat. Normal 8b refuelling is separate from return and retrieval.

## Ride modes

At rest with both grips held, centre the sticks, release both levers, relax the twist and hold the left stick click for about a second. Release and repeat to cycle. Auto is the starting mode on each mount.

| Mode | Drive | Brake | Gear selection |
| --- | --- | --- | --- |
| Auto | Roll the right grip gently back. First response after about 4 degrees | Either trigger | Four forward gears. Hold the left stick back from rest for reverse |
| Manual | Roll the right grip with both grips held | Right trigger | Squeeze the left trigger fully as a clutch. Flick left stick up or down one step and re-centre. Reverse, neutral, 1 to 4 |
| Trigger | Right trigger | Left trigger | Automatic. Use this if wrist rotation is uncomfortable |

In Auto release the reverse stick to stop. Return the grip to neutral before setting off again. In manual stop to select neutral or reverse. The system refuses a shift without the clutch. After a tracking interruption, relax controls before trying again.

## Evidence and limits

The [right-eye film](../outputs/FC-QA-Terminal/Road-Test.mp4) uses the final composited eye at normal speed, with edits between chapters. The [stereo take](../outputs/FC-QA-Terminal/Road-test-stereo.mp4) is a separate standard-bike run. The rider is driven by the test runtime. No physical headset, human comfort, passenger or network result is implied.

* On the Goodsprings bike the simulator used X to request the action, the left stick to select and A to confirm. Leaving it untouched kept the gas can. Repair spent one can for 1,000 fuel units. Both mounts used the controller A button on the actual bike under the reticle. Adjusting the seat moved it 1 cm forward and 1 cm up. The same bike returned after storage and a separate save, clock change and reload. It kept the 989 remaining fuel units, eleven test caps and the seat coordinates. The second mount skipped the first-time adjustment prompt. The private test moved the player to the site and provided the can and cargo.
* Separate open-road tests used disposable 8b vehicles positioned on a measured pad. These used the game's activation command to mount. The hands used XR controls for the actual riding. Maximum palm-to-grip gaps on the three filmed rider turns were 0.2 mm on the Standard, 0.2 mm on the Classic and 5.7 mm on the Chopper. The 8 mm regression threshold checks model alignment. It cannot measure how a rider's wrist feels.
* The [test record](../outputs/FC-QA-Terminal/Road-Test.json) includes rejected setups. One Chopper settled about 33 cm above the measured ground. The drive test stopped at the placement check. The next Chopper started on a clear pad. Driving tests require both wheels supported at departure. Cell loads and transitions can stall.
* The local registry has 46 candidates across the installed masters, five in the Mojave and 41 in the Capital Wasteland. It excludes damaged variants and filters placements with ownership, links, unusual scale or tilt. Runtime checks are still required at each site. One complete conversion is proven. This is not a claim about 46 successful repairs.

## Reproduce

Build the main package and the x86 test runtime with the repository build scripts. Build the vehicle component with `vehicle-vr\build.cmd`. It also runs `tests/motorcycle-drive.cpp`. Then run `python -B tools/roadside_bikes.py`. This uses the locally installed 8b models, verifies the dependency and host hashes and emits the fitted rig, its site list and a manifest in the fixed build slot.

In the private installer fixture set `FC_BIKE_QA` to the printed manifest hash. Use the full route, the verified reader and the matching powered Table Tour hash with `FC_TOUR_POWERED=1`. Use this checkout's xrsim/runtime.json. Leave global XR settings unchanged. Start with a clean disposable exterior before populating the road with multiple trial vehicles.

Run each operation through `tests/installer_checks.py "field motorcycle <operation>" --label <unique-name>`. For recordings use `tests/installer_take.py` with the same case, a fixed time budget and the final eye. Use the following operations in order.

* Garage — `site 0 1`, `can`, `accept keep`, `accept repair`, `seatxr`, `exit`, `cargo 0`, `site 0 1`, `accept store`, `reload 0`, `site 0 1`, `accept restore`, `boardxr`, `exit`.
* Road — `pad 1 1000 0`, `upright`, `twist`, `modes`, `twist 12`, `modes`, `twist`, `modes`, `exit`. Repeat the upright test on frames 2 and 3. Exercise `reverse` and `release` from rest in Auto. For no fuel use a new pad and `pad 2 0 1`, `dry 23`, `exit`.
* Verify with `python -B tests/roadside_report.py --publish`. The report requires all three frame types and modes, a matched garage save and retrieval, an empty-tank trial and both safety actions. For a fresh cut, choose reviewed frame ranges in the current work directory and run `python -B tests/addon_evidence.py bikes --plan` then the same command without `--plan` before clearing raw takes.
