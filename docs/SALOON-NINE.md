# Saloon Nine and EZ-PZ

[Phone video](../outputs/EZ-PZ-vs-Sunny-Mobile.mp4) · [Complete match](../outputs/EZ-PZ-vs-Sunny-Full.mp4) · [Stereo review](../outputs/EZ-PZ-vs-Sunny-Stereo.mp4)

The phone edit keeps the 15 shots and result from one completed match. It cuts to a separate spectator take for the first 14 spoken lines. The second match stalled at the nine. The last stance correction passed the x86 test and awaits gameplay verification. Some shots show part of the headless first-person avatar behind the players. The single-take reproduction commands below make a fresh recording. The original two-take edit used `--replies` with the second camera's local timing and raw recording, which are disposable.

Use the table in the Prospector Saloon in Goodsprings. The normal dialogue and the table use the existing characters. The optional robot renders over the same Easy Pete you meet on the porch. The add-on never places a second Pete.

## Install

Use `outputs/EZ-PZ-Saloon-Nine.zip` in Mod Organizer 2 with the supported x86 TTR 1.2 profile. The package is an overlay for the local Filthy Casual Pool setup, including its prepared equipment and 351 stroke poses. See [compatibility evidence](../adapter-evidence.txt).

1. Keep the working xNVSE, JIP LN, JohnnyGuitar, SUP and kNVSE setup and its three pool plugins enabled. The plugins are `Pool Table Minigame.esp`, `Filthy Casual Pool.esp` and `Filthy Casual Pool Equipment.esp`.
2. Install the ZIP after the pool module. Let its DLL and table activation script win the file conflicts. Enable `FCSaloonNine.esp`.
3. Check **Easy Peasy Robot** for the robot and enable `FCEasyPeasy.esp`. The default keeps human Pete. Use only one copy of this optional layer. The new one supersedes the original porch-only version. Reinstall with **Replace** to switch off. Restart from a pre-test save. The extra robot lines include adult language.
4. Approach the saloon around midmorning. Sunny must be inside. Pete and Chet must be on their ordinary daytime schedules. The table declines a busy guest. Leave room to walk around the rails.

Alternatively use `outputs/Saloon-Nine-Core.zip` by itself over the same pool installation for human Pete only. It contains exactly the checkbox-off files. Build it with `python -B easy-pete/saloon_core.py` after the main ZIP. Install just one version.

## Controls

Aim at the table, press **A**, select with the **left stick** and confirm with **A**. The Pool page during a game can also request a new rack.

| Choice | Who plays | Rule |
|---|---|---|
| Play Sunny Smiles | You and Sunny | Existing eight-ball challenge |
| Play Easy Pete | You and the selected version of Pete | Nine-ball, guest breaks |
| Play Chet | You and Chet | Nine-ball, guest breaks |
| Watch Pete vs Sunny | Pete and Sunny, both controlled by the game | Nine-ball, Sunny breaks |

In nine-ball, contact the lowest ball first. A legal pot of the nine wins, including a combination. A foul gives the other side ball in hand. Use **A** for the head-spot placement when available. Guest games are friendly. They do not pay stakes or change Sunny's challenge rewards.

- For **Easy Shot**, brace the cue with the left hand and hold **left trigger**. Aim, then squeeze and release **right trigger**.
- For **manual**, brace the same way, press **right trigger** to lock, then move the rear hand through the shot.
- **B** backs out of the stance. Use **B** from outside the stance to leave the rack.
- For the porch scene, press **A** on seated Pete. Start with **Pete? I thought they scrapped you.** Choose **Never mind.** to go back to the normal topics.

## What the add-on changes

The guest ESP adds three travel packages, two match lights, 17 topics and their 17 responses. Pete's optional ESP adds nine topics, nine responses and a private speech marker. No master records are replaced. The four normal porch questions remain available. The other robot lines are restricted to scripted calls. Pete can still answer ordinary questions in his original game voice. His original facial animation drives the mechanical grille, even during a stock line.

The game runs the match. A local planner previews the current layout, including cushion routes, and chooses a direction and pace. The guest has to reach a supported position with the travel package. The driver uses the existing pool animations, the live hand transform and the swept cue tip. The original referee still owns the balls, turn, foul, score and winner. A player visits the table through the same tracked cue controls used by the rest of the pool module. The watch mode never forces a spectator camera on the wearer.

When Pete or Chet is outside, the invitation brings the existing character to the inside front aisle. The game then walks the guest to the table. The script removes its own travel package on exit and asks the game to resume the ordinary schedule. It does not teleport the guest back to a specific chair. A busy or unreachable guest can end a rack. Face the shooter if the game stops updating a guest's hand outside the view. A missed contact cannot count as a shot. Avoid saving during a match.

## Art and sound

The [character notes](EASY-PEASY-ROBOT.md) describe the Blender mesh, measurements from the supplied images and the worn finish. The current robot voice replaces the earlier speech experiment. The title shot uses the same authored mesh with a keyed hat tip, wink, flexing arm sections and a new match title. Its Bangers and Kalam font notices are packed into the Blender project.

The three studio recordings were generated from text directions with [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign). No actor recording was supplied for synthesis. The robot mix adds pitch contours, a short metallic resonance, controlled distortion, a performed laugh and two synthesized knocks. New dialogue is spatialized by the game through Say and uses timed native LIP tracks. A jaw movement check and measured audio correlation are separate checks. Neither one establishes how closely a generated voice resembles a particular performer.

The add-on ZIP has no game archives, extracted game dialogue, television samples, downloaded model weights or third-party pool binaries. Game footage is demonstration material and is kept outside the installer. The optional robot intentionally adapts the supplied cartoon references. Original files and a different name do not establish permission to distribute a recognizable likeness or quoted material. Resolve that question before public distribution.

## Rebuild

Use the project x86 toolchain, Python with NumPy, Pillow and PyFFI, FFmpeg on PATH, Blender and the owner's local data. Keep the three authored FLAC masters in `outputs/`. They are the timing references for the LIP data. Only the model build needs to measure the local skeleton. The earlier installer does not need to be rebuilt.

```powershell
.\build.cmd saloon
python -B easy-pete/build_model.py
python -B easy-pete/saloon_voice.py
python -B easy-pete/table_talk.py
python -B easy-pete/saloon.py
python -B easy-pete/saloon_core.py
python -B tests/saloon-package.py
```

For new takes, `easy-pete/voice_tools.py` retrieves a pinned model into the ignored build directory and checks its hashes. Use an isolated CUDA environment with PyTorch, qwen-tts 0.1.1, Transformers 4.57.3 and Hugging Face Hub 0.36.0. The synthesis entry point is `python -B easy-pete/design_voice.py 2/40 sunny/1/624 chet/1/105`. Generated WAVs go into `work/easy-pete/`. Audition and retime new takes before changing the FLAC masters. Runtime and hardware can affect the resulting samples.

## Reproduce the independent camera and player checks

Build the checkout simulator with `xrsim/build.cmd` and the process audio helper with `tests/build-audio.cmd`. Use the existing FC Private Playtest MO2 setup with the FC_Stocked fixture and the private selection. Nothing changes the system OpenXR runtime. Each test restores the selection and verifies both save files. Run one client at a time, inspect the result and run the matching proof command before the next take replaces it.

```powershell
$blender = 'D:\SteamLibrary\steamapps\common\Blender\blender.exe'
& $blender -b --factory-startup outputs/Easy-Peasy-Robot.blend --python-exit-code 1 -P easy-pete/opener.py -- --saloon --bake
& $blender -b --factory-startup outputs/Easy-Peasy-Robot.blend --python-exit-code 1 -P easy-pete/opener.py -- --saloon

$saves = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$qa = @('-B','-u','tests/private-playtest.py',$saves,'--easy-pete','--qa-only','--reduced','--raster','--sound','--compact','--saloon')

python @qa --feature --table --director --pause-quit
python -B easy-pete/saloon_proof.py watch
python -B easy-pete/saloon_movie.py

python @qa --porch --pause-quit
python -B easy-pete/saloon_proof.py porch
& $blender -b --factory-startup outputs/Easy-Peasy-Robot.blend --python-exit-code 1 -P easy-pete/opener.py -- --porch
python -B easy-pete/saloon_movie.py --porch

python @qa --pete --table --play --human --away --pause-quit
python -B easy-pete/saloon_proof.py challenge
python @qa --pete --table --play --pause-quit
python -B easy-pete/saloon_proof.py challenge
python @qa --chet --table --play --manual --board --pause-quit
python -B easy-pete/saloon_proof.py challenge
python @qa --sunny --table --play --pause-quit
python -B easy-pete/saloon_proof.py challenge
```

Each capture uses `tests/record-eyes.py` on the final compositor feed. The two synchronized recordings use the full right eye at 30 fps and side-by-side stereo at 15 fps. The independent spectator is calibrated against the table's rendered equipment. The players receive no scripted score, pocket or hit. No system mouse or keyboard input is used. The camera is separate from the wearer's normal position. The first-person porch sequence uses head and hand poses, stick input and the normal dialogue menu.

The compact spectator cut keeps all contacts and spoken exchanges in order. It removes time between turns, reinforces the measured dialogue using the same voice tracks, holds isolated blank view-change frames for one frame and puts captions outside the right eye. The full recording retains game-process sound. Compare the archive hash and the pass, exit and restoration fields in the QA files. A failed exit must still be reported even if the gameplay finished. Simulator checks do not establish physical headset acceptance.
