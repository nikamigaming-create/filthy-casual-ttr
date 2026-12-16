# Report under investigation — 15 November 2026

Reported configuration: Quest 3S, Virtual Desktop, TTR 1.1.6,
Filthy Casuals 1.8.0-beta.4-rc.1. User reports the problem only with
Filthy Casuals enabled. Optional vehicle addon reportedly disabled.

Observed in supplied evidence:

- nvse.log loads SeatedControls.dll and TTWVR.dll successfully.
- SeatedControls.log initializes scripts, reaches a successful PostLoadGame,
  then repeatedly reports inactive controller input.
- No GESTURE XR layer-instance/attach diagnostics appear in that log.
  Registering the layer environment is not proof that the loader loaded it.
- Sampled recording frames show the game reaching VR with misplaced body/view.
  This is not merely a desktop launcher error.
- nvse.log also reports chamber_simple_udf.txt failing precompilation and a
  JohnnyGuitar cosave read-length mismatch. Neither is established as causal.

Current source only selects an explicit runtime when configured in the
installation-local OpenXR/RuntimeJson setting and no XR_RUNTIME_JSON exists.
The distributed default leaves it blank. The supplied log does not show an
explicit runtime being applied. No causal runtime-selection defect has been
confirmed; do not call this fixed or blame calibration/save data.

Prepared tools/Collect-FilthyCasuals-Support.ps1 and docs/SUPPORT-CAPTURE.md.
Fixture test confirms log/report ZIP creation and exclusion of game binaries.
TraceLaunch has not been tested on the reporting user's machine. It launches
nvse_loader once through the user's existing MO2 profile with process-local
XR_LOADER_DEBUG, preserving runtime selection and restoring the collector's
prior environment. Await the resulting enabled/disabled captures to identify
the failed startup boundary before changing production binaries.
