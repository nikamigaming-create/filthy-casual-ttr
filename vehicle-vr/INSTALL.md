# Optional Filthy Casual Vehicles

## TTWVR 1.2 private Motorcycle compatibility test

The regular 8b Motorcycle crashed on spawn with the stock rig in the private
1.2 profile. To build only the local compatibility override, use the Python
environment from requirements-local.txt and an empty destination.

    python fit-motorcycle-local.py "<Uhmatt Drivable Cars 8b folder>" "<empty local override folder>"

The output has a Meshes directory. Enable the override after the original
car mod in the private MO2 profile. It keeps the regular bike's original
geometry and textures, rebinds its single skin joint to the matching Classic
chassis joint and uses the Classic skeleton and movement clips. Disable the
override to revert. The generator checks the two input mesh hashes. Do not
distribute the generated output. The full prepare-local.py route accepts
--motorcycle together with --cars. The standalone route was used for QA.

## Earlier release instructions

The Filthy Casual TTR ZIP includes the vehicle module. Install it as one mod
in MO2, below the dependencies for the vehicles you want. Launch your usual
TTR entry. Enable Driving, Flight or Riding in **FILTHY → Features**, then restart.

## Required downloads (not bundled)

- Working TTR 1.1.7, exact DLL SHA-256 `119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27`.
- Cars: [Uhmatt Drivable Cars 8b](https://www.nexusmods.com/newvegas/mods/63890).
- Flight: [Vertibird Player Home 4.18 + TTW patch 4.18c](https://www.nexusmods.com/newvegas/mods/60923) and [Pilot Inside](https://www.nexusmods.com/newvegas/mods/100171).
- kNVSE and the original mods' requirements. Riding needs only the base TTR setup.

Stock car meshes use the original driver seat, native handling and stick steering.
The fitted cockpit, physical wheel grips and arcade handling still depend on fitted
nodes absent from the original vehicle downloads. Dependency-only flight has not
passed runtime acceptance.

## Play

- Car: right trigger accelerates, left trigger brakes then reverses, and left stick steers. Release to coast. Drawing a gun frees both triggers. After holstering, release the triggers before pressing again. B exits.
- On-foot, car, flight and creature heights save independently.
- Bighorner: both grips at its flank to mount, keep one hand gripping the body through the five-second challenge, then left stick moves/right stick turns. B dismounts.
- Deathclaw: sneak behind it while undetected, mount and hold on for 60 seconds. Dismount restores hostility.
- Set ChallengeSeconds under [Bighorner] or [Deathclaw] in FilthyCasualVehicles.ini. The latter also covers wild super mutants and behemoths. Zero unlocks steering after a valid mount.
- In 1.3h4 a recruited mutant gives immediate control and keeps its own combat decisions. Put the weapon away and tap its head for drums. An eligible wild mutant gets the temporary neck injector only after winning the challenge. Press B to let it go hostile.
- With the optional horse installed, use FILTHY > WORLD > Giddyup Buttercup > CALL. Close the device to grow the horse. Dismount and choose COLLAPSE from the same row or activate the horse on foot. See [Buttercup](../docs/BUTTERCUP.md).
