# Easy Peasy Robot

This optional add-on puts the weathered cowboy robot on Easy Pete's original reference outside the Prospector Saloon. The actor keeps his schedule, chair, interactions and quest dialogue. The new branch contains adult language.

## Try it in Goodsprings

1. Use the private TTR 1.2 test installer `outputs/Filthy-Casuals-TTR-1.2-Easy-Peasy.zip` in Mod Organizer 2. Use one copy of the suite and keep a save from before the test.
2. Under **Wheels, hands and Pip-Boy → Camera, vehicles & world**, check **Easy Peasy Robot**. The default is off. Pick **Stable HUD & beside-speaker dialogue** for the layout in the film.
3. Enable **FCEasyPeasy.esp** after FalloutNV.esm in the Plugins pane. Use the supported x86 game and TTR 1.2 with xNVSE and JIP LN. See [compatibility evidence](../adapter-evidence.txt).
4. Go to the saloon porch during the day. Approach Pete, press **A** to talk, move the **left stick** to a topic and press **A**. Start with **Pete? I thought they scrapped you.** Choose **Never mind.** to leave the new branch. Use **Goodbye.** to finish talking.

| Courier | Easy Pete |
|---|---|
| Pete? I thought they scrapped you. | I’m back, baby! |
| How much of you is still Easy Pete? | I’m 40% Pete! *Two knocks on the barrel.* |
| What’s your big plan now? | I’ll build my own Strip! With blackjack! And hookers! *Laughs.* |
| You haven’t even left that chair. | Bite my shiny metal ass! |

For human Pete, quit the game, reinstall with the box clear and choose **Replace** in MO2. Reopen your pre-test save. No permanent change to the headset profile is needed for private QA.

## Art and performance

The mesh is authored in Blender from the two supplied images. The [studio drawing guide](https://www.cartoonbrew.com/interviews/futurama-drawing-rules-fry-bender-leela-267174.html) and its [Bender sheet](https://www.cartoonbrew.com/wp-content/uploads/2026/09/claudia-katz-FuturamaDrawingTips_Bender-scaled.jpg) informed the silhouette, lower taper, seams, grille and shoes. The observed head-to-upper-chest measurements are about 119 to 200 pixels and 245 to 428 pixels in the two perspective views. These are working proportions, with some allowance for clothing and pose.

| Part | Game units | Relative to bare head width |
|---|---:|---:|
| Head | 21.8 | 1.00 |
| Upper barrel | 36.96 | 1.70 |
| Lower barrel | 28.5 | 1.31 |
| Arm tube | 6.11 | 0.28 |
| Shoulder height | 12.24 | 0.56 |

The blue enamel has 0.77 Blender roughness. The game textures use low specular masks, fine pits, worn edges, oxidized chips and dust. Denim, woven straps, felt and the red scarf have separate materials. The body NIF contains 21 attachments, curved arm sections and independent controls for the eyes, lids, brows and three-row grille. The original actor supplies the wrist and elbow poses. Two hand contacts are timed to the sounds in the 40% reply.

The game evaluates the actor's original face behind the robot. The add-on follows mouth and lower-teeth motion, including base-game lines. The ESP adds four topics, four responses and one private line marker. Each new response has an Ogg and a matching native LIP track. The new audio uses local Microsoft Mark speech, pitch shaping, resonator effects, five laugh pulses and synthesized barrel knocks. Native Pete lines still play their original recordings. No show audio or game voice files are bundled with the add-on.

## Reproduce from the checkout

Use Windows with the repository's x86 MSVC environment, Blender, Python with NumPy, Pillow and PyFFI, a working Microsoft Mark desktop SAPI voice, FFmpeg and ffprobe. The model builder reads pivot measurements from the owned FNV skeleton. The standard private installer must already exist at `outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip`. Keep that source package intact.

```powershell
.\build.cmd easy-pete
.\build.cmd easy-pete-core
.\build.cmd pete-expression
python -B easy-pete/build_model.py
.\easy-pete\speak.ps1
python -B easy-pete/voice.py
$blender = 'D:\SteamLibrary\steamapps\common\Blender\blender.exe'
& $blender -b --factory-startup outputs/Easy-Peasy-Robot.blend --python-exit-code 1 -P easy-pete/opener.py -- --bake
& $blender -b --factory-startup outputs/Easy-Peasy-Robot.blend --python-exit-code 1 -P easy-pete/opener.py --
python -B easy-pete/installer.py
python -B tests/pete-package.py
```

`Easy-Peasy-Robot.blend` contains the model and materials. `Easy-Peasy-Title.blend` contains the 78-frame hat tip with packed Bangers and Kalam fonts and their OFL notices. The 2.6-second opener uses an original guitar cue.

Run these separately in the prepared **FC Private Playtest** profile with its local FC_Stocked fixture, checkout simulator built by `xrsim/build.cmd` and game-audio helper. Leave the physical headset profile, saves and system XR selection alone.

The default checks compare the installer with the local build. If the build directory has since been rebuilt, test the recorded December 16 archive with `python -B tests/pete-package.py --packaged`. Append `--pete-packaged` to the stock and reload commands below for the corresponding live tests. This mode requires the recorded SHA-256 of the entire ZIP and both packaged DLLs. It leaves the local build and archive in place. Saloon Nine has its own package.

```powershell
$saves = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$qa = @('-B','-u','tests/private-playtest.py',$saves,'--easy-pete','--qa-only','--reduced','--raster','--sound')
python @qa --pete-stock --compact
python @qa --pete-reload --compact
python @qa --pete-film --pete-return
python -B easy-pete/movie.py
python -B easy-pete/mobile.py
```

The harness stages the installer files temporarily, checks the live actor and chair, uses simulated controller inputs and verifies restoration. The optional `--pete-return` reloads FC_Stocked after Goodbye. An abnormal exit still fails the run even when previously recorded gameplay is usable. Inspect any failure before using capture data.

The first-person take comes from `tests/record-eyes.py --eye right` on the checkout's final composed OpenXR feed at 30 fps. The simultaneous stereo review is 15 fps. The only gameplay audio comes from the game process. The phone edit uses an uncropped eye, with the graphic and dialogue captions outside it. Check the current outputs and delete generated intermediate media under `work/easy-pete` after review. The JSON report records the tested archive, capture clocks, actuator and audio timing, and delivery hashes. Physical headset comfort, other mod lists and exhaustive dialogue coverage remain unverified.
