# Pool physics audit

Run from the repository root on Windows with Python and the project's x86 MSVC toolchain.

~~~powershell
python -B tests/pool_physics/run.py
~~~

Exit code 0 means every requested offline comparison passed. The runner builds the probe in ignored scratch, removes its executable and object on exit, and leaves the game and MO2 alone. Use `--headers <pool-vr-directory>` to test another checkout. Older headers lack the cue transfer function, so their output explicitly identifies the mirrored legacy conversion from `plugin.cpp`. Use `--verbose` for individual failures and `--skip-jaws` to isolate physics from the installed side-pocket geometry.

## What the numbers mean

`target.json` contains the numerical results of ten headless shots generated with [jzitelli/poolvr.py at af1b741](https://github.com/jzitelli/poolvr.py/tree/af1b7415daadc21a227372f3ca403244a3ab4e74) and this checkout's `tests/pool_reference.py`. With that upstream revision on `PYTHONPATH` and its dependencies available, pass the generator's JSON output as `--reference <file>` to rerun the comparison against fresh results.

* Both tables use 1000 × 500 simulation units, a radius of 12 and identical initial ball velocities. One unit on the reference cloth is 2.54 mm. Free shots start with zero spin and slide to 5/7 of launch speed before rolling. The runner checks this closed-form prediction independently of the target file.
* Allow 1.5 units of end error on free shots, 3 after impacts, 60 ms of stopping-time error and one 120 Hz tick at the first impact. A 3-unit/s cutoff can truncate about 49 ms of rolling. Require the expected cue-ball bank count and no scratches.
* Vary starting positions across a full high-power step for straight hits and mirrored 15°–75° cuts. Require the intended first contact and departure within 1°. The 24.1-unit near misses must still miss. For example, at 1600 units/s the cue at (201.33, 175) passes the ball at (420, 198.18221983) between ticks 16 and 17. Endpoint distances alone miss this 75° cut.
* The installed script's flat opening requires pocket 1 for a shot from (478, 35) along (0, −1). The old preview's rounded jaw returned pocket 5 at 750 units/s. The pocket checks target that local geometry independently of PoolVR's pockets.
* Physical conversion uses 70 world units per metre, 4.5 table units per world unit at scale 1, a 0.54 kg cue and a 0.1406 kg ball. Require transfer within 2% up to the 1600-unit/s cap. Also require single releases, a distinct slow and fast squeeze, and one physical stroke within 1% of requested speed at 30, 72, 90 and 120 Hz. Endcap paths 1 mm inside and outside the contact envelope must disagree.

* The second set in `saloon.json` uses the installed 315 table units per metre at scale 1. The launch-speed conversion and rolling model must share that scale. The normalized nine-foot table alone cannot establish this.
* `strokes.json` contains short numeric trajectories from earlier simulator runs on the same 1.3.1 host. Four intended strokes must each fire once. Three unintended contacts must never fire. Compare the same stroke under two frame cadences with a 12% tolerance. These are regression inputs. They do not establish the latest DLL loaded in a game.

These are C++ checks. Release acceptance still needs a matching installed solver, live pose and input handling, full rules and wager checks, final stereo review and physical headset play.

## Fresh controller comparison

Use the open-source [PoolVR simulator](https://github.com/jzitelli/poolvr.py) at the pinned revision. Its two-controller transform and game, cue and physics objects run headless. Use the free stroke as the closest comparison. The optional front-trigger lock in Filthy Casuals needs its own tests. This procedure cannot validate comfort, vibration strength, friction against a real table, spin or human play.

In PowerShell at the project root, create a fresh ignored reference directory. Keep the upstream MIT license with the temporary source. No game art, videos or audio are needed.

~~~powershell
$src = 'work/release-audit/poolvr-ref'
if (Test-Path -LiteralPath $src) { throw 'Inspect previous reference work first' }
$id = 'af1b7415daadc21a227372f3ca403244a3ab4e74'
git init $src
git -C $src config core.autocrlf false
git -C $src remote add origin https://github.com/jzitelli/poolvr.py.git
git -C $src fetch --depth=1 --filter=blob:none origin $id
$want = @('LICENSE','requirements.txt','poolvr/__init__.py','poolvr/vr_input.py','poolvr/cue.py','poolvr/game.py','poolvr/table.py','poolvr/gl_rendering.py','poolvr/gl_primitives.py','poolvr/gl_techniques.py','poolvr/decorators.py','poolvr/physics','poolvr/shaders')
git -C $src checkout $id -- $want
uv pip install --no-cache --no-compile-bytecode --only-binary=:all: --target "$src/py" --python-version 3.12 --python-platform x86_64-manylinux_2_28 --no-deps PyOpenGL==4.0.0 openvr==2.18.401 Pillow==13.0.0
~~~

In Ubuntu 24.04 x86-64 with Python 3.12, binutils, EGL and an up-to-date package index, run the following from the same checkout. The helper verifies package digests against the local Ubuntu index and extracts dependencies into the ignored reference directory. It uses no system install. Build the original Fortran routines and generate 13 cue controls and 20 reference shots.

~~~sh
(cd work/release-audit/poolvr-ref && python3 -B ../../../tests/pool_physics/reference_deps.py)
sh tests/pool_physics/run_reference.sh build
~~~

Back in Windows, use the isolated full Powered simulator game with the QA reader and Roadside enabled. Run the probes outside a rack. For the contact group start at the supplied furnished QA save. The group records a free stroke, a trigger lock, both eyes during delivery and a blocked-line recovery. Record any failed setup separately. Keep the game open until collection finishes.

~~~powershell
python -B tests/pool_probe.py ref16-normal.json
python -B tests/pool_probe.py ref16-saloon.json --saloon
python -B tests/qa_terminal_groups.py contact --play --fps 20
python -B tests/qa_terminal_groups.py replant --play
python -B tests/qa_terminal_groups.py cue-input --play --fps 20
python -B tests/qa_terminal_groups.py cue-offsets --play
python -B tests/qa_terminal_groups.py cue-angle --play
python -B tests/qa_terminal_groups.py cue-angle-stereo --play --fps 18
python -B tests/qa_terminal_groups.py settings --play
python -B tests/pool_controller_replay.py collect ref16
~~~

Run `sh tests/pool_physics/run_reference.sh replay ref16` in WSL. Then run `python -B tests/pool_comparison.py --label ref16 --replay ref16 --publish` on Windows. A second process can add another recording via `--replay ref16 another-label`. Collect once per game after the last attempt. The published result retains every accepted physical strike recorded in that process, including reference misses. Keep the private raw hand traces only for the current audit. Inspect the output, retire the reference directory and rebuild it for the next comparison.

Record all attempts in a session. Include both directions of glancing contact, two immediate replants, a rear slip and separate tracking loss on each hand. Repeat with only the grip lost, leaving the aim ray live. Move the hand past the old contact plane while the original trigger is still down. Require no stance, no contact and no shot before a fresh squeeze. Toggle Cue feedback OFF from the wrist, play the quiet trial, then switch it back ON. Confirm Front trigger lock OFF and ON around the free shot in the full menu. Bind each shot to the closest settings markers in that same process. Include glancing hits with free aim and with front lock.

The angle group moves the bridge nearer and farther from the white. It tries both edges with and without front lock. Use the measured pitch, since the height of the rail constrains the shaft. The controller data file is capped at 60,000 rows per process. Start a fresh process and use a separate replay label before that limit.

For a missed shot the audit can retain a gap between consecutive advances of an armed tip over the centre plane. It reports a gap only when the cue stays aligned and the ball stationary, the two samples bracket the plane, the time before the next recorded step exceeds 100 ms and the observer brackets exactly one such interval. The cursor skips the first pose after a reset. The time between two records can therefore exceed the duration of the later step. A gap never supplies a ball velocity or credits a hit.

Every trial recovers velocity from the last 45 ms of measured rear-hand travel. The cue has a 7 mm striking radius. Save its scale separately from the table's ball scale. The level, centered control removes the game's reported pitch and offset correction. Check that correction against the measured contact point before using it. Also replay the actual position, pitch and offset at the original timestamps and with intervals subdivided to at most 1/240 second. The third check narrows the first detected crossing using 18 bisections of that same segment, without extending the stroke. This separates frame-depth sensitivity at the edge of the tip from changes to speed or aim.

The first three methods hold speed at the original frame value. The fourth measures grip speed at the instant of the PoolVR crossing, along the recorded axis. Rebuild the native rounded cap’s crossing independently and report both times. A missing 45 ms history, an intervening release or a gap above 100 ms makes that window unavailable. Never shorten the window to force a result. The rounded cap and the reference tip have different surfaces. No game state is changed by this analysis.

A supplemental timing scan replays the closest-to-centre stroke and every stroke outside the tip radius. The last sample leads the recorded endpoint by 0/8 through 7/8 of the grid period. The grid steps back from there at 72, 80, 90, 120, 240, 480 or 960 Hz. Pose and aim are interpolated within the measured interval. The rear-hand speed is unchanged. No extra sample is inserted at the end. Report a missed crossing when the available data ends before contact. These grids test the effect of timing on contact depth. They are separate from the acceptance tests below.

Every run must include the original samples. Require contact and launch speed within 5% at both sample rates on both paths and at the measured crossing with both velocity windows. Report misses and aborted setups. Keep the full and bare installer sessions separate because their loaded modules differ. The acceptance page is scoped to the full profile. None of these results measures controller feel in a headset.
