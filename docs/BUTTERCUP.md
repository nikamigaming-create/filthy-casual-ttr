# Giddyup Buttercup | private TTWVR 1.2 add-on

The animated shell supplies the seat position each frame. The saddle follows the shell at a four-unit rear offset and 31 units up in the level riding frame. The view, body and grips share that frame. Lean and reach are still tracked. The torso pivots at the seated spine base and each foot has a separate leg solve. The camera stays level through the gait so the horse cannot force your head to roll.

The mechanical horse is optional. Use the local MO2 overlay with the matching Filthy Casual 1.2 candidate, its creature riding module, the WORLD menu, TTW and Mothership Zeta. Install the overlay after the base package and enable Filthy Casual Buttercup.esp. Leave the overlay disabled to keep the previous menu. Keep a pre-install save. Dismount before saving and retain the same load order when resuming.

## Call and ride

1. Stand outdoors on level, open ground. Open the Pip-Boy and choose FILTHY, WORLD, Giddyup Buttercup, CALL. Close the menu. A second call recalls the horse associated with this save.
2. Approach the body from the side. With hands free, hold both grips near the shell to board. This mechanical mount needs no taming challenge.
3. Use the left stick for speed and the right stick to steer. Center the sticks to stop. Press B to dismount.

The mount has one rider. CALL does not transport followers. No passenger saddle, inventory, network replication or recall across saves has been certified. The horse uses a new creature record. Ordinary Buttercup toys in Zeta remain unchanged.

## Local build

Use build.cmd and vehicle-vr/build.cmd for the native modules. Use Python with the project's PyFFI and NumPy dependencies. From the checkout run

    python -B vehicle-vr/fit-buttercup-local.py "<owned TTW mod folder>" "<Fallout New Vegas Data folder>"

The generator reads the installed Zeta mesh, the TTW Bighorner skeleton and animation files, and the farm Bighorner record in FalloutNV.esm. It creates a separate skeleton and creature in build/vehicle-vr/buttercup. All generated game data is private to the owner. Keep it out of Git and public downloads.

The horse has a 1.34 scale multiplier at the shell root and an actor scale of 1. Its 18 pivots cover the body, neck, head, both ears, tail and three rigid sections per leg. The native creature controller handles terrain and collision. A level carrier keeps head nod out of the rider camera. Each hoof samples ground with the existing native vehicle ray and landscape fallback. Hooves have no independent collision bodies. Abrupt ledges, stairs and steep surfaces remain unverified. The locally generated shell uses a vertex tint on the installed silver metal texture and removes the enlarged chrome reflection.

## Movement

At a walk, a hind hoof lands before the forehoof on the same side. At a trot the diagonal legs work together. Near full forward input, the stride lengthens into a right-lead gallop with a suspension phase. See [Muybridge's illustrated walk](https://archives.upenn.edu/wp-content/uploads/2018/01/muybridge-descriptive-zoopraxography.pdf#page=24) and [Daisy trotting](https://www.nga.gov/artworks/167017-plate-number-598-daisy-trotting-saddled). Timing and stride length are tuned for the mechanical model. There is no captured motion data in the mod.

Travel and turning advance the gait. Each supporting hoof keeps a horizontal world target while the two rigid links bend in opposing directions at the front and rear. The ankle counter-rotates during stance and rolls through the swing. A short corrective step brings an extended leg back under the horse at rest. The head, ears and tail continue to move independently while idle.

The QA fixture compares the updated world transform of each hoof pivot with its anchor after the scene update. The threshold is 1 cm horizontally. The test requires repeated contacts on all four legs and a transition into trot during the ride. It measures points sampled by the native module. It cannot certify terrain clearance, contact between samples, sole rotation or headset appearance.

For the QA prefix see TEST-CURRENT.md. Append --ride-film --herd --buttercup for composed-eye video, or add --qa-only for telemetry. The private launcher stages the plugin and model only while that session is active. The broadside movement is a scripted native velocity pass. The mounted trail uses simulated XR input in the running game.

## In-game sound and mixed camera recording

The vehicle module queues impacts on supported hoof landings and plays them once from the game loop with PlaySound. Front and rear hooves use the installed Brahmin and Bighorner left/right recordings. The local plugin adds two quieter sound forms pointing at the original Protectron foot and Securitron vault servo folders. The metal tap follows the forefeet. The linkage plays every third left foreleg lift. Original robot sound levels stay unchanged. Install the updated ESP, skeleton folder including movement KFs, and vehicle module together. The original movement clips are needed for locomotion. Their template foot events are suppressed on the private copies.

Append --sound --buttercup-mix to the trail command to alternate between the external view and the composed VR right eye. Run python tests/cut-buttercup-trail.py --mix to produce outputs/Buttercup-Ride.mp4. Rebuild tests/build-audio.cmd before recording. The game process supplies stereo audio aligned by performance-counter timestamps. The mixed run uses floating point packets to preserve quiet transients, then normalizes the whole recording before conversion to 16-bit samples. The edit applies overall gain and fades.

## Isolated group shot

Add --buttercup-party to the mixed recording command and use python tests/cut-buttercup-trail.py --party for the shareable export. Use only with the disposable private test session. The command stages SunnyRef and RexRef and a temporary actor from Victor's base record. It places Sunny in a seated animation on a separate horse with independent gait and hoof anchors. The other actors are positioned on terrain beside the moving player for this shot. They do not navigate or avoid obstacles independently. This test does not add permanent followers to saves. It does not demonstrate companion AI or multiplayer.

## Third-person ridge run

Append --ride-film --herd --buttercup --buttercup-trail to the private test command. The fixture stages the player in WastelandNV, calls the horse, boards with both grips, switches to the independent simulator eye and sends forward stick inputs of 0.51, 0.646, 1.0 and zero. Movement uses the existing actor controller throughout the recording. The simulator-only camera flag requests the rider head during the side view. The recording uses the full composed right eye. Run python tests/cut-buttercup-trail.py to label the uninterrupted video. No changes to playback speed.

Private TTWVR 1.2 PID 25920 passed the third-person ridge run. The continuous simulator right-eye shot in outputs/FC-Buttercup-Trail.mp4 has 480 frames at 24 fps and no repeated frames. The mounted actor climbed from Z 5321.87 to 5430.12 and descended to 5302.52. Walk, diagonal trot, right-lead gallop and four-hoof halt passed. Largest horizontal pivot offset was 0.0078125 game units (0.0112 cm), with no missing ground samples during stance. This covers the tested route only.

## Earlier first-person run

Private FalloutNV.exe PID 30328, TTWVR 1.2, simulator right eye, reduced raster settings. The WORLD row summoned FF002E2A and a second call returned that same reference. The broadside walk traveled 254.3 game units. Peak horizontal hoof pivot error at the walk checkpoint was 0.015625 game units. By the end of the mounted turn and stop, the four cumulative maxima were 0.0546875, 0.0703125, 0.046875 and 0.046875 game units. The worst is about 0.10 cm at 0.6999125 units/cm. The four legs registered 33, 33, 33 and 32 contacts including initial placement and settling steps.

The mounted run reached a full trot at reported speed 10.7059, turned 60.97 degrees, stopped at zero with all four hooves down and dismounted. Both hand targets stayed active for 672 sampled trail frames. Peak relative drift was 0.02 cm and maximum palm distance was 2.04 cm on each side. Approach and boarding are outside the measured grip interval. The camera rolls briefly during boarding.

The four right-eye clips had 216, 192, 312 and 96 frames with one repeated frame each in the boarding and riding sources. The 641-frame presentation is a silent 24 fps edit. No physical headset, multiplayer session, persistence test or external reviewer. An earlier attempted run stopped on a Python test helper scope error. The helper now covers all three checkpoints and the full rerun passed.

The Zeta mesh SHA-256 was 65edf91fa01b61ef0d71a8f9a581d84072f9c1d6421fdcd7383978230fa88e82. The local product uses all 5586 triangles. Build the private overlay with python vehicle-vr/package-buttercup-local.py after generating assets and building the matching add-ons. The package includes the native modules and the derived game assets for this installation only. The final-eye video recipe is python tests/cut-buttercup.py after capturing the four shots.

## Film passenger

The optional private party fixture attaches Sunny to the moving shell of the second horse, using its travel direction for knee and hand placement. The rider retains a seat-relative solved pose. See BUCKLE-UP.md for the simulator controls and limitations. This is a staged shot, not a general companion mount system.
