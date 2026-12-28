## TTWVR 1.3.1 | Core Plus ride checks

Use the **FC Private Playtest** runner from the repository root. Each
gameplay suite uses the local x86 simulator. It verifies the Core Plus
plugin order and keeps the optional road expansion off. The commands
below require no movie recording.

```powershell
.\build.cmd
.\build.cmd archery dlls
.\build.cmd easy-pete
.\vehicle-vr\build.cmd
.\pool-vr\build.cmd
.\eyebot\build.cmd
.\enclave-vr\build.cmd
.\settlement-vr\build.cmd
.\tests\run-race-regression.ps1 -Suite fast
.\tests\run-race-regression.ps1 -Suite access -Looks 4,17,18,3
.\tests\run-race-regression.ps1 -Suite pocket-restart
.\tests\run-race-regression.ps1 -Suite vendor
.\tests\run-race-regression.ps1 -Suite mutant
.\tests\run-race-regression.ps1 -Suite companions
.\tests\run-race-regression.ps1 -Suite ride-restart
.\tests\run-race-regression.ps1 -Suite feature -Feature bottle-handoff -Looks 3
```

Build every plugin before an install. They share headers, so a plugin left
from an earlier build can miss a fix. Then close the game and Mod Organizer
and refresh the installed profiles. Saves and settings are not touched.
**--keep-road** leaves the installed road files of The Long Haul alone.

```powershell
$env:FC_TTR_VERSION='1.3'; $env:FC_TTR_REVISION='1.3.1'
python -B tools/play_everything.py --with-waste --keep-road --update-races
```

**access** opens the editor from the wrist and full device, checks the
Glowing Ghoul, Vault Mutant, Nightkin Scout and Protectron, and returns
to human after each. It verifies the committed perk, stats and glove.

**pocket-restart** includes the **buttercup** exercise. It tests repeated
requests, both collapse paths, cancel, part counts and reference identity.
**vendor** uses native A, checks the dialogue target, independent combat,
controller pulses and dismount. **mutant** checks a native notice during
the full bucking challenge with detection and combat enabled. During
the fight it reports the active target, weapon, rounds and enemy health.
The mutant must earn kill credit within 20 seconds. Release must preserve
health, clear the temporary ally flag and restore hostility.
**companions** stages Lily and Dog/God. **ride-restart** saves while
an injector is engaged and checks the actor and rider in a fresh process.
The host can still fail during shutdown. Read the last successful gameplay
assertion and the separate process result. Never count an exit failure
as a clean run.

## December 19 | Private headset candidate

Follow [the test card](HEADSET-CANDIDATE.md) for personal testing. Use an independent save. Keep each process exit separate from the in-game result.

For isolated regression, close both the game and MO2. Keep the current 1.2 archive, the locally prepared authored reader, flight and city assets, the marked private QA profile and its save fixtures in place. Use this checkout's x86 simulator. Keep global XR settings unchanged.

```powershell
.\build.cmd
.\xrsim\build.cmd
.\eyebot\build.cmd
.\pool-vr\build.cmd
.\vehicle-vr\build.cmd
python -B tools/reader_paper.py
python -B tools/wheel_markers.py
python -B tests/check-standalone.py
python -B tests/check-stereo-window.py
python -B tests/check-peer-positions.py
python -B tests/headset-report-check.py
python -B tests/headset-handoff-check.py
python -B tests/filthy-gates.py --inspect
python -B tests/filthy-candidate.py
$native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
python -u tests/filthy-candidate.py --run --native $native --only field comfort movement save-restart parity wheel-view pages-view pages-daylight markers-on items bottle-view automatic wrist-tour rim-view road-view
```

The last command uses the marked private profile and stages the development DLLs, menu, paired reader and two generated guide files. The wheel tests expect plain items by default. Only markers-on requests the slot decorations. The impact test also stages the glass texture sets. Omit `--only` and all following group names to run the default suite. The launcher has priority between cases. If it requests the slot, the batch stops before another launch. A batch stopped for a handoff returns 2. Never run fixture generation against the headset slot.

For an existing headset slot run `python -B tools/headset_candidate.py --refresh` when everything is closed. Use `--stage` only to create a new slot. Then run `python -B tests/headset-candidate-check.py`. Refresh verifies the installed files and uses an explicit list of changes. It can add the guide mesh and texture together and refuses existing unrelated files. Profile settings, user layouts and saves stay outside the update.

For a combined simulator check use `python -u tests/private-playtest.py $native --headset-smoke --qa-only --review`. Check the loaded module paths, plugins, reader, Quick rows, both wheel gestures, both paging directions, return to gameplay and pause-menu exit. Review both eyes in the temporary Quick, Aid and Weapons sheets in `work/private-playtest`, then retire those sheets and the empty session directory before any further launch. This test compares both stocked save files by hash. It uses the checkout's simulator instead of starting Virtual Desktop. Run `python -B tools/headset_report.py` to regenerate [the local results](../outputs/Headset-QA.md).

`outputs/Candidate-Runs.json` keeps the latest run per group. Compare the build hashes, arguments and start time before combining results. Each `completed` value precedes shutdown. A process failure, forced termination, missing assertion or incomplete run fails that group. The optional `quit-control` and `quit-candidate` checks load no character. They verify the VR host is loaded and the core is present only in the candidate run. The default `quit-pause` and `quit-main` checks exercise native exit menus after loading.

The `movement` group measures character positions in the exterior, heading, jump height, sneak state and action points. The `comfort` group measures the XR values delivered to the game. The `save-restart` group changes a cap count on the private copy in memory and writes a new temporary pair. It checks that both files settle before pause-menu exit, reloads them in another process and checks inventory, cell and Aid cancellation. It also verifies the original pair. A bad shutdown still fails the overall group. Repeated checks carry compact attempt counts while the files, options and eye size match.

Set `$env:FC_REVIEW_SHEETS = "1"` for a run that needs visual inspection. Check the current attempt and timestamp before reviewing any images in `work/eye-review`. These are sampled pairs from the same final-eye stream. Compare `pages-view` in the saloon with `pages-daylight` outdoors at noon. Both use the stocked inventory. The bottle sheet shows the full drink tilted, the handoff and the empty tilted for each drink. The house, vault, guard and flight tests include two-second stereo checks. Buttercup and the mounted challenge sample the ride through the turn and stop. Retire the sheets after review. A screenshot cannot establish frame pacing.

Use the composed stereo feed for simulator review. Historical video links below may have been retired. A local candidate pass gives no installer or physical-headset acceptance.

## Vault-Tec QA

For the current headset build, with permission to advertise a temporary password-protected session, run `python -u tests/run-pair.py "$native" --match-headset --vault=coop`. Other modes include `pool`, `truck`, `crew`, `horse`, `plane`, `tdm` and `ffa`. Verify the resulting `outputs/Candidate-Pair-coop.json` or corresponding mode with `tests/verify_vault.py`. An attempt that stops before disconnect replaces its previous result with an incomplete record.

The paired state checks use a compact 774 × 828 recommendation per eye to fit two engines on this PC. For an exterior travel failure, `--start-outside` tests the same vehicle after moving both clients outside before connection. Keep that result separate from travel while connected. The private multiplayer pool fixture adds temporary synchronization scripts absent from the normal profile. Its two-turn test requires live cue contact from each client, visible movement on the observing peer and the same settled rack in both games after each shot.

Use python tests/verify_vault.py --gameplay-only outputs/Gameplay-pool.json to review a captured exchange including starting racks, guest movement, matching loaded modules and native disconnect. The default check additionally requires clean exits. Gameplay recordings and full session passes have separate output names. Use --vault=truck for the two-game host-only vehicle fixture. Keep the installed dependencies unchanged.

The private runner temporarily sets bMultiThreadAudio to 0 while leaving game audio enabled. It restores FalloutCustom.ini on cleanup. Both local games use the same native TTWVR_MatchReturn name. The host FOS and NVSE co-save are kept in memory before guest join, then restored together after the guest returns. This isolates the test fixture and makes no change to online clients on separate PCs. Keep live play, native disconnect, return load and process exit as separate checks.

The verifier requires clean exits for both PIDs. Use check_samples only for investigating incomplete runs. Pool requires measured contact, movement seen by the guest, and matching settled table states. The private table scripts are staged for the pool test only. See outputs/Multiplayer-QA.md for the failed exit and return checks.

Use the private MO2 fixture with FC_Stocked. Only run with permission for normal hosting, which includes online listing, automatic router discovery and game voice initialization. Use python tests/run-pair.py "$native" --vault=coop --film or substitute pool, tdm or ffa. The runner generates a temporary password, connects the guest over loopback, requests voice off after joining and closes both clients. Use --vault=probe without --film for a single-client status check. Run python tests/verify_vault.py outputs/Vault-coop.json for a saved report. Review the paired right-eye movies separately. See outputs/Multiplayer-QA.md for limitations.

## December 13 | 1.2 development regression

Current x86 SeatedControls.dll SHA-256 is 2C2AE4DC39D88F265C9C3F1698F10153AE344EB5CF815F571ED8DD22A9626DA7. FilthyCasualVehicles.dll is 0ADF41B08090D0948011FC9E6E5E790FC87D30F239E421095659351BF2183EF7. Same host as below. This pair includes reader contact separation and simulator tracking-camera head restoration after the final body pose. The final standalone run passed 47 of 47. The latest book-contacts run passed 19 checks after a prior game exit during loading. The three tracking drives recorded 3,660 seat samples without a post-lock reset. Other results below span earlier builds. The vehicle update applies low-speed braking to the army truck. The core preserves book input edges before the inventory update, resets per-character book state, starts empty-bottle placement when the body becomes available, and uses current tracking for the QA item probe. No adapter offsets changed.

Run the following after building the local candidates. The first command prints the plan without launching. The second runs a selected group in the marked private MO2 profile with the existing FC_Stocked fixture. Leave out --only to run all candidate groups in sequence. The runner reports failures and does not accept an occupied profile. Candidate-Runs.json records group exit codes. Inspect the individual readings and any failed assertions before signing off.

    python tests/filthy-candidate.py
    $native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
    python tests/filthy-candidate.py --run --native $native --only flight pool stroke

Use --only support with the candidate runner to stage the archived support logger exclusively in the private mod. PID 27456 passed all four runtime markers including the exit event. The harness restores the previous log and removes its temporary DLL.

For the book, run --only book. The candidate includes form 806, an ordinary loose copy using the same name, icon and world model as 800. The runner derives it in the private mod from the original ESP. Keep the matching ESP and DLL together. The --only empty case checks an empty saved aid page with six missing entries, independent of the Stimpak test.


The current reports are outputs/Feature-QA.md, outputs/Transport-QA.md and outputs/Feature-Gates.md. The development matrix combines runs across builds. The archive gate is intentionally separate.

## December 13 | Checking the 1.2 feature set

Tested host SHA-256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. Earlier local candidates included core 8A34CAAC28E9FAD77298748533883892BDC5623DD7398B39BACC9FB57DF71A55 and vehicle E7B5F96D05D4B97CEE5BA367E447322B7CDED483DCECD61F17C7072A8E8BC43B. The core tests both orientation and position over two pickup ticks for the empty bottle replacement. The vehicle candidate includes the stock 8b cabin dimensions and a bounded post-exit teammate position check. No game adapter changes.

Run these from the checkout with the local x86 build tools. The manifest test needs temporary hard links. The archive check requires PyMuPDF.

    python tests/check-standalone.py
    ./tests/feature-regression-report.ps1 -OutputDirectory work -ValidateOnly
    python tests/filthy-gates.py --inspect
    python tests/filthy-gates.py --proof path/to/current-proof.json

The first command passed 47 standalone checks in one invocation. The second validated 23 switch definitions against the older regression catalog and found 48 distinct cases. That validates registration only. The installer audit checks each FOMOD option, ZIP integrity, x86 DLL headers and the embedded manual. It writes outputs/Feature-Gates.md. Omit --inspect to fail on incomplete evidence. Proof requires the exact archive SHA-256 as archive, plus a checks object keyed by each outstanding test. Each entry requires status pass, a positive assertions count and a source path to a result file. Verify contents before accepting external results. Do not credit candidate DLL runs to the distribution archive.

Use the existing private-playtest.py baseline with --drive --road-check --crew --driver-check --handling native or arcade. Add --models with comma-separated catalog names for small groups, --roster-check for temporary named actors, --bars for the motorcycles and --bike-local to install the fitted 8b Motorcycle in the disposable slot. Do not combine --review with unattended retries. Review both eyes in work/private-playtest and remove only the generated seated-*.jpg files before reusing the slot. A valid camera requires visual review even if driver contact passes.

## December 13 | Seat-relative rider, private 1.2

Vehicle DLL SHA-256 68A4A141E977D049DA12828E3C9050F34C094C61AD161FB0C9788E488A1FBAD1 with TTWVR.dll SHA-256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. No adapter change. The x86 build-showcase-checks.cmd suite passed all nine programs including Jean motion and travel from 30 through 144 Hz, six blocked probes and missing terrain.

FC Private Playtest with xrsim, PID 18840, captured 480 distinct right-eye frames. The Buttercup group take passed 1,152 driver samples and 1,152 Sunny samples. Maximum reported driver hip and spine-base errors were zero. The largest palm displacement rounded to 0.001 game units and the maximum spine segment change to 0.002. The trace measures the change across the correction in a frame. It does not measure tracking latency or skin deformation.

The prop flight passed 4,200 driver and 4,175 Sunny samples. Maximum palm displacement was 0.008 and maximum spine segment change 0.006. Pilot, Sunny and Rex had minimum measured foot margins of 5.02, 5.83 and 0.67 units. Audio peak 53.0 Hz at 1,594 RPM matched the 53.13 Hz blade rate. The flight advanced from Y 76355 to 92365. Before approach, at approach and after requesting landing the world was still WastelandNV. No continuous Strip entry or landing LOD acceptance. Forward displacement uses speed, heading, terrain checks and short collision probes. This is not a swept airframe collision test.

## December 13 | Earlier passenger and flight diagnostics, private 1.2

Only the supported TTWVR.dll SHA-256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950 was targeted. No new engine offsets or calling conventions. Vehicle candidate FE491655280976A4D0C79B196F4AC717B37601E899563A16F9058E8033B293D1 is a private work in progress. The sitting and flight tests use FC Private Playtest, xrsim and the composed right eye. There is no headset or multiplayer acceptance here.

The earlier 50242279 build recorded 28 arcade motion runs. The aggregate command failed. See outputs/Transport-QA.md for the per-model exit failures and the previous trace buffering defect. The new roster path scopes buffered records to each unique temporary actor. The separate x86 capacity check covered 7,602,176 ordered cases. It only tests allocation logic.

The 0E015822 build's Vertibird clearance run measured minimum foot joint margins of 4.81, 3.44 and 3.24 units on the pilot, Sunny and Rex respectively. Sunny's largest measured joint step was 0.033 units in 3,119 samples. The later FE491655 Buttercup take passed 1,144 staged passenger samples with a maximum joint step under 0.001 in the recorded interval. These are skeleton checks and exclude clothing thickness. See BUCKLE-UP.md.

## December 13 | Mounted Buttercup tracking shot

Private TTWVR 1.2 PID 25920 passed the third-person ridge run. The continuous simulator right-eye shot in outputs/FC-Buttercup-Trail.mp4 has 480 frames at 24 fps and no repeated frames. The mounted actor climbed from Z 5321.87 to 5430.12 and descended to 5302.52. Walk, diagonal trot, right-lead gallop and four-hoof halt passed. Largest horizontal pivot offset was 0.0078125 game units (0.0112 cm), with no missing ground samples during stance. This covers the tested route only. Core 68013A88800C49D4BDC4C62458447976892C8C9FA6FE48B8032D89FE922829A7, input 15D66F9EE737D84640259371CFDAA5591954934F62ED9FC9574A0B2FDC1B8263, vehicle 5705EA3239D69DD93B1ED4C71FD96535A3ACD5B451D8FAAD5990FE3FC437B7A8. See BUTTERCUP.md for the trail command.

## Optional Buttercup run | December 13

The new local overlay uses the same TTWVR 1.2 host and calling conventions. No new addresses. Core 2831FE65A60ADDB72371A57B4549B561E4A9A7F9493CFA232AF004E168AAA3CF, SeatedInput 35B182A01349E8F7854BBFE0D211CDF61F304BA9BE61B64D449E4BA0C1601D66, vehicle 05DB7F2F7A7AE5D1605DB8E105F8906E026CCA40C0304C38A3245396C434DB14. See BUTTERCUP.md for the local generation steps. Append --ride-film --herd --buttercup to the private game command below. The launcher stops on occupied paths, restores the private plugin list and removes only the horse files it staged. The QA helper uses seven visible rows and the two extended slot IDs. Previous five-row selection missed the action.

PID 12140 completed the summon, recall, native walking pass and actual ride using the simulator. The 26 local checks include a conditional menu-row test. The gameplay sample is limited to one unsaved session on the generated rig.

## Transport and wheel checks | December 13

Use the private prefix below through --candidate. Run each suffix separately. The environment must point to this checkout's test XR runtime. No external profile or user saves are needed for a road run.

    --private-cases wheel-pages,center-cap
    --drive --road-check --crew --follow-check --qa-only --bike-local --bars --handling native
    --drive --road-check --crew --follow-check --qa-only --bike-local --bars --handling arcade
    --ride-film --herd --qa-only
    --flight --lever-check --yaw-check --park-check --qa-only --crew --flight-sync

Build the x86 vehicle candidate with vehicle-vr/build.cmd. After tests/build-arcade-drive.cmd, run the following locally with the owned 8b source folder and the private fit from fit-motorcycle-local.py.

    python tests/verify-stock-axles.py "<8b mod folder>" build/vehicle-vr/bike

The checker reads the compiled support map. It found the Frontloader front and rear ordering reversed. After correction, the named nodes existed and both axle order and left/right ordering passed for 28 rigs. Steering pivots, visual tread motion and grip ergonomics require separate checks.

The private road runner restores the original vehicle INI bytes on exit. Require the requested mode at startup, during the turn and under braking. Treat a fallback as missing coverage. The new trace checks include absolute palm errors during boarding and motion. The herd run measures the actual palms as well as the targets. The flight check compares crew identity, seat attachment, dual grip, pilot lock and exit positions. See VEHICLE-QA.md for actual results and revisions.

Wheel paging and the initial flight and road checks used SeatedControls.dll D97DD564F807FCC6987772A85C727DFBB3CE151B2051E4EFF193A4F679AEE180 and SeatedInput.dll AD4CABC03D909C1E7BDDF5D2ABE3F0098C0F36E4BB3275ED6482CB7BE290E2C4 on the same TTWVR 1.2 host. No adapter offsets changed.

## Reliability follow-up | December 13

Use the private-playtest.py prefix in the bungalow recipe through --candidate. Append one of these suffixes per isolated invocation.

    --build --city-check --house-check --house-restart
    --private-cases caption-opt-in-runtime,current-field-tabs,wheel-fingers,sticky-food,controls-runtime,center-cap,bottle-handoff

The restart check skips recording, writes an exclusive random QA slot, closes the first process and opens the second on the saved interior. Require three exit and return trips, the original door reference, exterior position within 20 units, unchanged scrap and all three enabled fixtures. A separate in-session run is still needed for visuals. The private case runner copies its allowlisted .fos and .nvse pairs from the retired FC Full Feature QA profile. Pre-existing destination files stop staging. Each case must have assertions and a successful exit. A case marked unavailable fails the batch. Cases share a game process within one invocation. Run failed cases separately to distinguish shared state.

After the restart check, the combined field run used SeatedControls.dll 82962B0053C64BA0236BD23B9998784451FDFF42FD29DEBBC31C4F56C9E3CE7B, SeatedInput.dll 406004E492ADA691FDB05F87C5079FED403BE7A4009398CB66C486789C9D13D2, FilthyFieldComfort.dll 2396C3D7041681C2AE791F64D1E119ADE901A6116C654F3152D8A469466CCC42, FilthyCasualPool.dll 0A67F9587B163BD4E186897E718996205F420D4927D547BC309EE4466000199C and a separate build of FilthyCasualEnclave.dll 16D4FCB05383DB67A0C6123A4A33C1B8C77E023991CCE3D6114157D166D63FAF. Same TTWVR 1.2 host and adapter offsets. The UDP check is part of tests/check-candidate.ps1 and uses loopback sockets in one executable. It cannot establish game-to-game convergence.

## Bungalow and rotating preview repro | private TTWVR 1.2

Use the catalog, exact host hashes and profile below. Build with build.cmd and eyebot/build.cmd, run tests/check-candidate.ps1 and generate the optional room with python settlement-vr/private_house.py. Run the following separately from the project root with the QA zip and private candidate slots available.

    $native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
    python tests/private-playtest.py $native --compact --reduced --raster --sync-test --wrist-candidate --core-candidate --pool-candidate --candidate --build --city-check --house-check
    python tests/private-playtest.py $native --compact --reduced --raster --sync-test --wrist-candidate --core-candidate --pool-candidate --candidate --build --city-check --house-check --wrist-film --tour-check --workshop-preview --near-wrist --stereo-preview
    python tests/crew-cut.py --house

Inspect both eyes of the stereo check in work and all fresh shots before using the edit. Remove raw takes after review. A menu and a house run are independent. Do not mix old takes into a new run. House placement and approach use XR input. Linking and furnishing call the native order functions. Door transitions use Activate, with no direct relocation into or out of the room. The exit and re-entry checks are in one process.

Candidate SHA-256 values follow. No game adapter offsets changed.

* FC Private House.esp CD08D804E3588CC939C75E1A4BD30BDDD07536186021A2146B16030763039580
* FilthyCasualNativeSettings.dll 160D76593F559BA1ECDCBD7A909A021308834149E2F3FD8795488008DB97BB32
* SeatedInput.dll 5683BF44D92078B4C148D68F2D309D76A26EFF99514EF2A154051ABDAEB91995

## December 13 simulator checks | QA candidates only

Host TTWVR.dll 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. FalloutNV.exe 518C87F58A6C4D9826E9EF8FBB7F4213882FA70822675610D45AEA2464502A57. No address or calling convention changes. Use the private FC_Stocked profile only. Regenerate the catalog outside a playtest, with the existing ledger, and build the x86 modules first.

    python settlement-vr/city_plans.py --profile 'D:/TTWVR/Filthy Flashlight/profiles/FC Private Playtest' --mods 'D:/TTWVR/Filthy Flashlight/mods' --game 'D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data' --dest build/city-qa --ledger build/city-qa/form-ids.json --report build/city-qa/report.json
    python settlement-vr/building_index.py build/city-qa outputs/Building-Index.html
    python settlement-vr/private_vault.py
    vehicle-vr/build.cmd
    enclave-vr/build.cmd
    eyebot/build.cmd

Use the private-playtest.py command below with one suffix at a time.

* --drive --road-check --crew --follow-check --qa-only --bike-local --bars
* --drive --road-check --crew --follow-check --qa-only --bike-local --bars --eyebot-crew --brake-series --models "Motorcycle,Chopper,Classic Motorcycle,Jeep" (append --late-crew for the expanded boarding range)
* --flight --lever-check --yaw-check --park-check --qa-only
* --vault-check --paid --door-film
* --build --city-check (append --raised-pad for the deep-foundation case)
* undefined

Check actual view contents and every placed count after cancellation. The door check uses Activate on both door references, a staged approach to the exit and stick locomotion across the room. The split clips omit loading. Door links must also be checked from a fresh process after saving before claiming persistence. The aircraft check is a four-second observation after landing. A returned brake value lower than the initial speed is only a short-window test. Use --brake-series to check sustained input separately.

For the short edit, include Chopper alongside Jeep in the --crew-film run. The December 13 cut used a separate forward-facing Motorcycle take from 85A01256. When regenerating, the edit script also accepts the forward section of a fresh --portrait Motorcycle take. The raw intermediates are disposable. Review reach and clipping again before using new footage.

### Follow-up grip and bench builds

3BE24D7C14D26E5AB344AEDF954C53F7E2A219AB46E5FC695BAAAA11F241C385 uses the Jeep rear sockets for Rex and drops a motorcycle grip beyond arm reach. 8B2CBEB049E17AED7DD753AEDEEF482896E4A2264690D7F38404694C2EB727E7 also rejects contaminated palm calibration while reaching back. Both use the stock SitChairRelaxA record for human passengers. No installer rebuilt.

For the right-eye edit use the road recipe below, replace --qa-only with --crew-film --sound, and select Jeep. Repeat with --portrait for Jeep and Motorcycle. Review every take before running tests/crew-cut.py against the expected local gameplay clips. The other feature excerpts use December 12 right-eye takes. The edit is a feature preview, not a fresh test of every build or a headset recording.


## December 13 follow-up | x86 candidates, local only

Same TTWVR 1.2 host hash as below. No changes to executable offsets or calling conventions. The local bike recipe validates its inputs. The arm correction uses the existing verified body adapter on 1.2 only.

* SeatedControls.dll 68C2652471CE537226C6BFF24AAC7ABCC1FFC051F5700A93D91C9C2986814C13
* FilthyCasualPool.dll 6A55EC787291AB8362942847E7D102A9FA77D14282F0AF28147198DA77679512
* FilthyCasualVehicles.dll FE1BA343CBA04FF4F360FFC91996690CEA7CDCA1C47D6D27FD9F9E666B8B6C8D includes a QA rider head trace. Combined five-model test before the trace used 0095B2EBE13A155143A5892834AB4D831A59114D8B93C2D4A945F1804881F066.
* Mount builds 64769CC98DBB6F1CDFBDF4A96CF030D69E61C606C2A20978E0DCA50C546A856D and ED3A601A44D98E616D62F285DD8DE8D7E93890815FC1A2B010F0518A52C14079. Results in VEHICLE-QA.md.

Build with build.cmd, vehicle-vr/build.cmd and pool-vr/build.cmd. Run tests/build-showcase-checks.cmd for capacity and loopback unit checks. For the isolated MO2 profile with an existing FC_Stocked fixture, use python tests/private-playtest.py "<My Games/FalloutNV>" --compact --reduced --raster --sync-test --wrist-candidate --core-candidate --pool-candidate --candidate followed by one of these sets of arguments.

* --drive --road-check --crew --follow-check --qa-only --bike-local --bars --eyebot-crew --models "Jeep,Rocket Cart,Motorcycle,Classic Motorcycle,Chopper" requires the generated build/vehicle-vr/bike override.
* --ride-film --herd --qa-only optionally followed by --only Brahmin Pack Nightstalker Bighorner


## December 13, 2026 | Local QA candidates, x86

FalloutNV 1.4.0.525 and TTWVR 1.2 only. Host SHA256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. JIP LN SHA256 9D2779647ED0CE63043390F47FC978E3234AF8E558DC6CB6BCB231478A2D74D4. Checked the JIP collision toggle against its source and unique local byte sequence (fastcall, ECX reference, DL enabled, flag at +5F bit 1). Passenger adapter reads this state only on a recognized build. Calls go through NVSE commands. JIP SyncPos changes the player attachment regardless of caller. SetPosEx addresses the calling actor.

Current local hashes (earlier runs have separate IDs in [vehicle QA](VEHICLE-QA.md))

- SeatedControls.dll BDE401478785AC2B41DF2636C9A905A2F6114700406CD10A6723CC823F21F153
- FilthyCasualVehicles.dll 3959B4ABDB0D1973186CF123D1360222CC8BE8542081D127E6E50127FA77B5F9
- FilthyCasualNativeSettings.dll A2B426890D2E05C4C0CC11F1384BCD4EE0E5C46BC04FC6F0D011359716F581DD
- FilthyCasualPool.dll 4A13553524AF932D0911320551A68A9E18E097ABB9257E7C5FFF24F0FD958B3D
- FC Private Vault.esp 4622B6F5F96528AB9FB17BFFABCEA8432EA1FBC1F90613801CA6B487F2534224
- Filthy City Plans.esp DE4D9F0DF6F2B0AA271989BFD6CC2F4E3759E1BDA666779FA6687F149E2C17B3

Use build.cmd and each affected module's build.cmd, including xrsim/build.cmd. Generate local plugins from the repository root. Preserve the form ID ledger when regenerating City Plans.

    python settlement-vr/private_vault.py
    python settlement-vr/city_plans.py --profile 'D:/TTWVR/Filthy Flashlight/profiles/FC Private Playtest' --mods 'D:/TTWVR/Filthy Flashlight/mods' --game 'D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data' --dest build/city-qa --ledger build/city-qa/form-ids.json --report build/city-qa/report.json
    $native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
    python -u tests/private-playtest.py $native --compact --reduced --raster --sync-test --wrist-candidate --core-candidate --pool-candidate --candidate --qa-only --vault-check --paid

Replace --vault-check --paid with one scenario at a time. The vault and party tests temporarily stage scripts from native-scripts/FilthyCasual/Forts into the private profile's NVSE/user_defined_functions/FilthyCasual/Forts folder. The vault test stages FC Private Vault.esp too. It uses the QA package's City Plans global. Expanded City Plans generation is checked separately.

- --build --party-check --follow-check --guard-check for four staged teammates with a follow package, a three-guard cap, food debits and post retention. Omit --follow-check to expose actor AI overriding recall.
- --vault-check --paid --wrist-film --tour-check --tour-short to place the right bay first, check all three bays, walk, leave, re-enter, inspect the plan and confirm exit on the wrist. Add --wrist-build to exercise the unverified purchase flow for the final bay.
- --flight --lever-check --yaw-check for grip, lift, cyclic, release, yaw and landing
- --drive --road-check --crew --models Jeep,Van for a short road sample. Add --park-dog to test exclusion. Avoid the regular Motorcycle until spawn stability is fixed.
- --ride-film --herd for the seven mount variants
- --wrist-film --tour-check --tour-short for Eyebot navigation

Keep results scoped to this private simulator. The final-eye checks are spot checks. No headset, two-game or installer acceptance.

## December 12, 2026 | Heavy throws and field navigation

Trailer candidate only. No replacement package. The runtime adapter is unchanged. The known TTWVR 1.2 SHA256 is 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950.

- SeatedControls.dll 4C3EC362F7DCA2D3D53CBF21C2DE1EA5A1884E488F1CD3B61BA0987DF758E22D
- FilthyFieldComfort.dll 1B1AFE19BFE86FC1CC64E30ABA8B9841A15C0213784344F2E6E71DAAFBCD5E5F
- SeatedInput.dll C9C96C630E633C423BA81041A3BE9257703FA5A5D4132A5C6F1E3F45820DA05E
- FilthyCasualNativeSettings.dll 68E7C569D16A00020E224A8A077806AB7498351EA040C959ADBFFD003C5ACDA2

Build with build.cmd and eyebot/build.cmd. tests/check-field-ux.cmd covers 512 capability combinations, camera state, number adjustments, paging and the heavy prop tests. tests/build-showcase-checks.cmd covers seats, wheels, kits, pool and fort data exchange on two local peers, creature and vehicle catalogues, orders and handling. tests/check-eyebot-playback.cmd decodes the high and low brightness frames of its MP4. All three checks passed. The two existing C4459 ready warnings remain.

Run these from the checkout in PowerShell with the private QA slot available.

```powershell
$native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
python -u tests/private-playtest.py $native --sound --compact --reduced --raster --sync-test --core-candidate --throws all --drop
```

The throw test exercises the WORLD device API for both strength settings and all three modes. It stages one game item near the simulated hand. Native pickup, grip release and collision run in the game. The quiet drop must cancel with zero effects. Each of 21 throws plus a separate Prime run must report the correct held item, exactly one successful native effect at the registered contact and the expected local effect ID. The recorder uses the composed right eye with game-process audio. The run passed on Firm with at most two repeated frames per take and full audio coverage. These tests do not establish headset comfort, left-hand parity or live multiplayer.

To repeat the Hard check and capture the gentle drop used by the short edit, run the following after the Firm pass. The second command set keeps the raw Firm and Hard recordings separate. The Clear takes temporarily suppress image space effects in the simulator. Only the soft drop recorded before that change is used from the second run.

```powershell
python -u tests/private-playtest.py $native --sound --compact --reduced --raster --sync-test --wrist-candidate --core-candidate --throws Prime,Mini,BigKid,MiniTimed,TinyTots,MiniLow --hard --drop --film-drop --clear-flash
python tools/throw-cut.py --drop
python tools/throw-cut.py --all
python tools/field-guide.py
```

The current outputs are FC-Heavy-Impact.mp4 (40.875 seconds) and FC-Heavy-Throws-All.mp4 (131 seconds). Both passed complete audio and video decoding, chapter checks, 1080p24 and 48 kHz sound checks. The guide has 22 throw links in addition to the existing showcase index. Regenerate raw takes before re-editing.

The earlier wrist pass used --wrist-candidate --core-candidate --wrist-film --tour-check before the throw addition. Prev and Next worked, the settlement page returned to its original row and the stowed Eyebot library returned to its original row. The 65-frame clip saved and decoded during stowed playback. The separate --tour-short stereo check covered 552 frames with three repeats. Reproduce retired raw takes before making new visual claims.

## December 12 final pool rerun

Pool SHA256 4A13553524AF932D0911320551A68A9E18E097ABB9257E7C5FFF24F0FD958B3D. Same TTWVR host and wrist candidate as below. The pool build passed cue, planner, chalkboard and page checks, including tier-specific bounds on angular error.

Add --trade-shots to the --score-run invocation below for a two-sided scoring challenge. Early player inputs try soft straight contacts, then switch to the normal player planner when Sunny scores or 12 shots have passed. A run must clear all nine, include at least one tally for each side, award exactly one Regular cue and 150 caps, and draw the Regular cue. An early legal combination may win under game rules without satisfying this test.

Observed 14 shots, player win, board 8-1. Sunny contact times in her animation were 4.6258, 4.6213, 4.6314 and 4.6219 s. She kept the turn after potting on shot 5. Player inventory started at zero Regular cues. Verified the award and draw of 20000801 in this profile. FC-SplitScore-Live contains the closing board and draw. Do not combine the last moving snapshot with the board to calculate remaining balls. The last moving snapshot can predate the winning nine.

## December 12, 2026 simulator candidates

TTWVR 1.2 SHA256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. Adapter unchanged.
Pool SHA256 3FD875E2452B3FADA2E2034D779AB26DF5C2422EB3E5A61E4C89D2BEC0CB0BF0.
Native settings SHA256 985EC430DB4C40919502B8C23A57BE7EC24D0E82897DBB32A7AE21C009B39390.

Build pool-vr and eyebot with their build.cmd scripts. Run tests/build-pool-player.cmd and tests/check-eyebot-playback.cmd. Use tests/private-playtest.py with the isolated QA profile and --sound --compact --reduced --raster --sync-test. Run each group separately.

- --pool-candidate --shots --rack --match-film --draw-first --score-run uses a temporary player-input hook in the QA profile. Sunny made animated contact on shots 1 and 4. Twelve shots, player won 9-0 on the tally, +1 Regular cue, +150 caps, Regular drawn from wheel. A Shark cue is supplied for play. The player planner provides direction and speed only. This checks game rules and inventory, not human cue tracking.
- --wrist-candidate --wrist-film --media showed a green still, saved 87 of 87 frames and displayed over 72 frames in the wrist library. Native playback test also checks orientation and moving colors.
- --wrist-candidate --build --field-run checked grip rotation and range 250 to 500.92, stable after release. --orders-only checked WORLD > Troop command > Command radio and the Alpha command variable changing from 0 to 1 via Halt. The field run used the candidate immediately before adding the snapshot displayed flag. Menu choices use dispatched wrist events. No follower movement, save persistence or physical headset acceptance inferred.

## Updated simulator candidates, December 12, 2026

Vehicle SHA256 F1F4BA8017A6FCEFE16CC09D31A1660B62EDEF17C6DBF45F196B342CE5E400F7 adds support for the NightStalker skeleton name observed in game. Vehicle catalog, seat and ride checks passed in tests/build-showcase-checks.cmd. Seat controls use stubbed reference storage in tests/cabin-seat-test.cpp. tests/check-controls.cmd passed profile round trips for 70 sources. Its launcher now stops on negative assertion exits.

Pool SHA256 6B1E16EB454D41BB6C60C5C2EAF782C0D7859FE14DFAAC1FBF3CDFE39EA76221 requires the matching SunnyTick from pool-vr/prepare.py. The previous candidate reached eight shots, including five measured Sunny contacts. The approach stopped at about 25.5 units. The next run used the wider dwell check and failed after a later missed stroke. This revision requests a fresh stance on a missed contact, up to twice. No free strike or points. Native pool unit checks passed. A win and payout still require a complete live rack.

Private runs with --cue-tiers drew all three stocked cues by wheel touch and stowed each via the cap. --extra-modes --racks-film checked mode 3 and 4 openings with ten live balls each, not completed games. --candidate --ride-film --herd tested turning, throttle and stopping. The Deathclaw reached control after 60 seconds and stopped after the turn. A console timeout occurred restoring the test position after dismount. No hostile dismount acceptance. Scorpion reached control in six seconds.

## December 12, 2026 - Simulator candidates

TTWVR 1.2 SHA256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. No adapter changes.

* FilthyCasualVehicles.dll 5009BC33524E236CE87F0D32D96BC4F192201A11B22619E606D8858566B26EB8
* FilthyCasualPool.dll EA6D466D32C325FDEDA7BC7FEB252247F743DE98A68204AD3D001FC9E2ED5827

Private XR profile with --sound --compact --reduced --raster --sync-test. Jeep --candidate --drive --engine-only --physical --fast --split-rim. Twenty 8b variants converted and reloaded. One live Jeep at +2 cm on each axis. Both hands gripped, right released first, left released 340 ms later. In the last 700 ms of fixed input at 13.991 m/s, 40 left and 39 right samples. Maximum deviation from cabin-relative medians in cm was 0.023 palm, 0.060 forearm joint and 0.508 shoulder. The 312-frame take repeated one frame. This measures the settled interval only. No headset acceptance or fleet-wide claim.

Pool --pool-candidate --shots --rack --match-film --exchange --draw-first --play-out. Add --continue-rack-test for a fresh unfilmed rack. Sunny broke, player addressed and struck, Sunny replied. Separate run showed 0-2 after shot five, followed by a player stroke. Score counts progress, not racks won. The wheel selected 20000802 by touch from the QA inventory. Prize inventory here was supplied for testing.

tests/build-showcase-checks.cmd runs isolated component tests. Passenger layouts are data checks. Network tests use local peers.

## Trailer simulator candidate, December 12

TTWVR 1.2 SHA256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. No hook addresses or calling conventions changed. This candidate is local. The earlier installer has not been refreshed.

- build/vehicle-vr/FilthyCasualVehicles.dll SHA256 121991ABD60286C9F0774E5C49C1D0011214DE8EDC7BA67AC66597BD04EE9C7C
- build/flight-assets/meshes/FilthyCasual/flight-controls.nif SHA256 99F0DA41F3F77B90E6B6E2C2309A0B7549A230D5762F7E7BAD6E47F2973535BD

Use the isolated private-playtest runner with --sound --compact --reduced --candidate --sync-test --raster. For the Jeep add --drive --engine-only --physical --fast. The trial hit 13.996 m/s, hands released, knee weight 1, positive yaw, no post-lock mounted resets, and one repeated frame in 264. The two free palm centers each stayed within 2 cm of their median relative to the wheel base in the sampled last 700 ms with stationary input. This does not bound absolute hand offset or other cars. For the Vertibird add --flight. Projection on VertibirdTerminal01:1 returned 1. The take had one repeated frame in 696. Landing was checked after recording. The prior ray-traced flight failed cadence. No hardware comfort claim.

Driving review references

- [Gran Turismo 7](https://www.gran-turismo.com/hk/gt7/manual/psvr/01) ties race framing to available interiors. Check actual eye height against the rim, instruments and road independently for each car.
- [BeamNG.drive](https://documentation.beamng.com/support/vr/) separates VR centering and driver view. Repeat after recentering, checking the saved seat and raw tracking independently.
- [FlatOut 4 VR](https://store.steampowered.com/app/3844750/FlatOut_4_Total_Insanity_VR/) supports motion steering and physical controls. For this mod test each input and the changeover at speed. Further checks needed for one hand, uneven roads, re-grab and headset frame timing.

## 2026-12-12 Crossing gameplay QA refresh

TTWVR 1.2 SHA256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. No adapter changes. The private gameplay archive passed 31 installer selection checks. Byte comparison against current build outputs passed for these entries (SHA256).

- FilthyCasualPool.dll 2279EFE7739F460BD73B1A7A336CE8121901704F30F21807BF6FA5F4028235DF
- FilthyCasualVehicles.dll 25F5D4942ABFE8B779D088650E7FF9E63BB9255150D8702D605FD018CCA69EE2
- flight-controls.nif FC0CD398696FAD7300369655DC5B2C39F6DCE0FD80CAD5E1F10DEF5BA4F5F9B8
- SunnyTick.txt 3FCF9D358CED340367EB2860BC0C56ECC30B02253617DD472573D28485B5F627

The isolated --candidate --drive --engine-only --physical --sync-test run logged both grabs released, knee blend reaching 1 and continued yaw. Across 900 mounted samples there were no resets after initialization. Rejected this recording for 47 repeated frames out of 264. The cut uses the earlier 2-repeat drive. Flight capture predates the last wheel contact change. The --exchange test stopped at the cadence gate (68 repeats out of 216). Final pool changes still require a new rack test. Older hashes below describe prior candidates only.

## Pool address QA, 2026-12-12

TTWVR 1.2 SHA256 31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950. No adapter offsets changed for the guide. FilthyCasualPool.dll SHA256 5E87E332DBF2D9566D40C1FFE62960D15C70C86E5B814E2EBEC76F1BAAC19C15 matched the private gameplay QA archive. The x86 pool build and 31 installer selection checks passed.

Use tests/private-playtest.py with the native documents path and --sound --compact --reduced --pool-candidate --shots --rack --match-film. It sets Physical mode only in the isolated profile. Check both native and tracking table axes against the live ball set before aligning the player. Reject mismatches over 12 mm. Only controller movement is allowed to drive the cue. Add --practice-stroke for a separate practice break. The automated full-match flag is retired. Do not treat Sunny opening, a guide appearing or a turn changing alone as proof of contact.

Practice predicted first contact on ball 1, registered one physical shot and cleared the guide on contact. The Sunny rack predicted no object contact, registered shot 2, cleared the guide and returned to turn 1 after motion stopped. The Sunny stroke had one repeated frame of 336. Neither take proves a made shot, complete match or physical headset behavior.

## Latest movie and guide

Use the isolated runner with --sound --compact --reduced and one of --catalog --submenus, --book-film, --steady, --auto-film, --ride-film, --beam-film, --light-menu, or --shots --rack --match-film per process. --reduced temporarily overrides only the private profile's render resolution. --raster also disables ray tracing for that test only. Check restore-TTWVR.state before cleaning up a failed session. Avoid a combined menu and distance run. Reject uneven takes. The distance fixture is not long enough for range acceptance.

Use Blender background factory startup with -P tools/portal-blender.py then logo-blender.py, receiver-blender.py, eight-blender.py and wanderer-blender.py in tools. Current scenes are in outputs. Intermediate renders go in work/portal. Run python tools/mojave-trailer.py --body then python tools/mojave-trailer.py --finish for both cuts. Run python tools/light-guide.py and finally python tools/field-guide.py. The wanderer script animates each shot at render time. The saved scene is a representative pose. Review the actual current takes and timings before reusing cuts. Remove work/portal after verification. Never ship gameplay media with the installer.

# Private in-game audio and pose passes

Build the x86 process audio helper with tests/build-audio.cmd. Rebuild the authored cockpit asset with python vehicle-vr/build_flight_controls.py build/flight-assets/meshes/FilthyCasual/flight-controls.nif before packaging. Use build.cmd, vehicle-vr/build.cmd and xrsim/build.cmd. Run python tools/package-ttr120-gameplay.py and use the approved host only.

    $native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
    python tests/private-playtest.py $native --sound --drive
    python tests/private-playtest.py $native --sound --drive --seat-film
    python tests/private-playtest.py $native --sound --drive --physical --engine-only --flight --review --compact --ride-film
    python tests/private-playtest.py $native --sound --flight --wrist-film
    python tests/private-playtest.py $native --sound --racks-film --inventory-film --film
    python tests/private-playtest.py $native --sound --build --build-film
    python tests/private-playtest.py $native --sound --tour --cold-tour --tabs-film --compact

Run one at a time. Use --compact for a reduced recommended render size under GPU pressure. The final composed eye stays 1032 by 1104. A cold tour needs the isolated FC_Watchpost fixture. Review both eyes of each stereo sheet before clearing generated scratch. Seat and physical runs are independent. During the physical run check hand contact, knee handoff and post-lock reset counts, then look for legs obstructing controls. The raw gap during initial attachment is not a measure of post-lock drift. A console timeout or a final-eye feed interruption fails the test.

The --sound path records only the verified Fallout process tree, pairs WASAPI timestamps to the first composed eye publication using QPC, rejects silent or incomplete audio and replaces the take only after muxing. Do not use desktop loopback for these clips. Review the -Live videos before including in the cut. The older mojave-showcase.py overwrites the current gameplay edit. Use mojave-trailer.py for game audio and no added score. python tools/field-guide.py writes the local companion guide.

# Private simulator checks, 12 December 2026

Use the canonical checkout and x86 builds with the exact approved TTWVR 1.2 DLL. Close MO2 and the game before launching. The isolated runner uses xrsim/runtime.json and FC Private Playtest. Keep personal saves out of the QA profile.

    $native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV'
    python tests/private-playtest.py $native --drive --seat-check --reload-seat --flight
    python tests/private-playtest.py $native --drive --seat-film
    python tests/private-playtest.py $native --tour --cold-tour

The first command uses a transient FC_SeatProbe save pair, tests the two Jeeps and records the flight take. The second captures the first-entry seat adjustment and invokes the Quick row through the menu API. The third needs the authored FC_Watchpost fixture. Use --drive without --seat-check for radio and driving footage. --review retains stereo sheets temporarily. Inspect both eyes and remove those generated sheets before another run. Do not equate the device API with physical wrist navigation. See STATUS.md for known gaps.

## Older headset procedure

# Goodsprings headset test, November 21

Connect the Quest to Virtual Desktop. Run **Start-Goodsprings-Outpost-Virtual-Desktop.cmd** in the local test workspace and choose **Load → FC_New_Goodsprings_Outpost**. The launcher selects the **FC QA City construction** profile and the 32-bit Virtual Desktop OpenXR runtime. Use a new save slot for your test.

Open **FILTHY** yourself on the full Pip-Boy or Wristboy. **General → Features** contains the opt-ins. In **Build**, choose **Browse pieces** for the catalog, **Mod messages** for settlement notices and Enclave Commander startup messages, and **Settlers and jobs** to select a resident.

| What to test | What to do | Evidence going in |
| --- | --- | --- |
| Outpost and storage | Find the Water Tank, shelter, picnic table, footlocker and two guards. Put an item in the footlocker, save, reload and take it back. | The original build, storage contents and two resident identities survived reload. |
| Workshop | Open **FILTHY → Build** on either device. Use **Browse pieces** to choose a category and a piece. For a long list, open a numbered range. Lower the wrist or close the Pip-Boy for the world preview. **Free building** changes the available catalog and material requirements. | With a 10mm equipped and holstered, two different pieces were placed during one session. B exited with the pistol still equipped. Both pieces survived reload. In a separate test, a no-cost Water Tank founded a new fort and remained there after reloading. |
| Residents | In **Build → Who's Who**, inspect a faction and choose **Compare factions** or **Recruit to fort**. Check **Rival factions** before admitting a hostile recruit. | NCR and Kings coexisted. In a separate unsaved trial with rivals allowed, NCR and Legion targeted and damaged each other. |
| Draw during placement | With the 10mm equipped, reach to your shoulder and grip during guard posting or while a building preview is out. Reholster normally. | In the simulator, TTR drew the 10mm into the right hand and the field tool cleared its placement. Both guard posts, the existing shelter, picnic table, footlocker and founding tank survived. |
| Pool | In the Prospector Saloon, draw the cue and select a shot mode in **FILTHY → Pool** during a match. Put your left hand on the shaft and hold the left trigger. Stroke with your right hand in Physical, or squeeze and release the right trigger in Easy. B exits the stance. | Both methods passed in practice with unchanged player health. Sunny broke the rack and handed over the turn. Her legs cleared the rail across all 120 samples. The final player setup required a 1.02 m bridge reach, so a full exchange with Sunny is still open. |
| Placement ray gun | Holster your weapon. Open **Build and place**, or open **Build → Settlers and jobs**, select a fort guard and choose **Place guard post**. The wired ray gun appears in your right hand. Point to aim and tap right trigger to post the guard. Buildings take two taps to review and place. X/Y select the previous or next guard or piece. Hold left trigger with X/Y to change building categories. B backs out. | Both modes use the barrel ray. Two guards received separate posts in one session. Repositioning one preserved the other’s post, and both assignments survived save and reload. |
| Equipment | Open **FILTHY → Equipment** on the Pip-Boy or Wristboy. In **Holsters**, try Previews and Grip movement. In **Wheels**, save a weapon to Sidearms and an aid item to Field kit. Each wheel has six slots per profile. In **Kits**, choose both wheel profiles and a holster layout, save the kit, switch gear, then apply it. | Check that the assigned items appear on the actual wheels and that the holsters occupy the saved positions after reloading. Use Automatic on a wheel to see the full carried inventory. |
| TTR controls and light | Calibrate seated by extending both arms forward and holding both triggers. Check fingers, wheel, native Wait and reload mode. In a dark area, sweep the wrist lamp across a railing or sign in each eye. | Earlier builds have isolated input, shader and both-eye checks. These still need a headset pass with the combined profile. |
| Other enabled features | Check walking, running and sprint zones, book draw and pickup, bottle effects, driver seat and wheel grip, Vertibird seat height, and riding. | Enabled in the private preset. Each needs its own headset result for this candidate. This outpost save contains the fort. Its vehicle fleet and mounts have not been verified. |

The settlement catalog contains thousands of pieces sourced from the installed game. Three generated pieces were individually placed in the original outpost. The simulator tests cover a sample of faction behavior. Two-headset pool, companion passenger seats, every vehicle model and the full crafting and repair flow still need separate verification.
