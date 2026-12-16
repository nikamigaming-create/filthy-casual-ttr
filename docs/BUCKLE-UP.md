# Buckle Up, Buttercup

The share file and full-resolution master are simulator footage from TTWVR 1.2. The complete composed right eye stays in frame. Tracking camera shots use a separate pose and are labelled. The group ride uses a staged formation with the in-game actors. Its path does not establish autonomous companion riding or multiplayer replication.

## Local build and capture

Use the existing private 1.2 QA prerequisites and isolated FC Private Playtest profile. Run build.cmd, vehicle-vr/build.cmd, xrsim/build.cmd and tests/build-audio.cmd. Generate the private pilot record and the original control surfaces locally.

    python vehicle-vr/build_jean_local.py "D:/TTWVR/Filthy Flashlight/mods/Vertibird Player Home 4.18/Player Vertibird.esm"
    python vehicle-vr/build_flight_controls.py build/flight-assets/meshes/FilthyCasual/flight-controls.nif
    python vehicle-vr/build_jean_kit.py

Keep the generated ESP local. The plugin uses a separate FCJeanPropPlane actor and loads Vehicles/NVSmallPropPlane01.nif from the game at run time. The optional flight still uses the installed pilot controller, quest, skeleton, collision and landing system. It has no independent parked vehicle save format. The Jean scenery swap is a private test fixture. It checks the placed reference and installed model, hides it for that run, then enables it before closing without saving. The daylight takeoff and Strip approach are separate game sessions.

Use tests/private-playtest.py with the normal native directory argument and these common switches.

    --compact --reduced --raster --sync-test --wrist-candidate --core-candidate --pool-candidate --candidate --sound

Run the following sets individually.

    --ride-film --herd --buttercup --buttercup-trail --buttercup-mix --buttercup-party
    --drive --road-check --models Jeep,Truck,Pickup --crew --crew-film --portrait --buckle
    --flight --flight-sync --crew --lever-check --yaw-check --park-check --buckle
    --flight --flight-sync --crew --lever-check --yaw-check --park-check --buckle --prop --jean
    --flight --flight-sync --crew --lever-check --yaw-check --park-check --buckle --prop --strip

The film path exits before the full lever and parking regression. Run that separately without --buckle for the standard Vertibird. Flight shots require both named passengers and both grips. The seat trace records hip error and head displacement relative to the target. The engine test compares captured audio with the expected two-blade frequency during steady throttle. These checks supplement inspection of the rendered frames. A small anchor error alone cannot guarantee good posture.

Run python tests/cut-buckle.py and repeat with --share after reviewing the current source takes. The editor uses process audio with level matching and brief fades. No soundtrack or dubbed engine is added. Raw takes are disposable after export.

## Inspect seats and streaming

Run python tests/cut-buckle.py --inspection to join the five cabin inspections. The simulated eye moves close to occupants to inspect the footwells. It can intersect the visible character mesh. These are diagnostic views and do not reproduce the view of a second human player.

Append --seat-audit to the road and flight takes. For the trail use --buttercup-party with --sound. Check the driver-contact.csv samples during the session with tests/passenger_check.py's driver function. It compares hips and spine against the seat, palm positions before and after correction, and changes in individual spine segment lengths. It rejects gaps above 250 ms between samples. These checks measure joint transforms during the sampled window. Review the composed image for skinning, upholstery and camera clearance separately.

Use --seat-audit on the flight and three-car runs to capture the downward views and print cabin-local joint measurements. These are diagnostic views made by moving the simulator eye, including to the vicinity of each passenger. They can pass through a character. They do not represent independent playable cameras. Inspect the rendered hands, boots, back and seat as well. The trace measures bone centers. It cannot certify the shape of every outfit.

The pilot and passenger have different footwells in the plane. In the Vertibird, test the pilot and passenger against the front deck and Rex against the raised rear platform. Use tests/cabin_surfaces.py with a local NIF and X Y pairs to check a particular surface. Use --bird for the installed vertibirdinterior.nif transform. SeatB and the native driver actor origin are not cushion heights. Angles are resolved from the shoulder line before the seated local transforms are held in the carrier frame.

Use --lod-check for the worldspace and position log. The optional --lod-refresh switch on a --prop flight creates an exclusive temporary override for the installed LOD Fixes 1.33 INI in the isolated QA overlay. The override allows engine refresh requests for that run. It does not construct new LOD or load another worldspace. The approach distance check is independent of worldspace entry. No Strip arrival or persistent aircraft transfer is implemented.

## Together and the field guide

Run python tests/cut-together.py for the 70.54 second crew movie. Add --modes for the Quick menu comparison. Keep --guide out of delivery until all source takes are captured and reviewed. The wager is an editorial premise. No dialogue or generated sound was added. All edits use captured game sound. Keep test status and coverage gaps in the written QA report. The editor refuses an incomplete source list. Never substitute a status card or unrelated footage for missing gameplay. These are demonstrations across builds.

The editor requires the local Buckle-Up-Buttercup and Buttercup-Mojave-Ride masters plus the named 1.2 live takes. Regenerate retired source clips before rendering. For the new tracking material add --drive --road-check --handling arcade --crew --crew-film --portrait --buckle --crew-track --sound --bars --bike-local --models Jeep,Pickup,Chopper to the isolated candidate playtest. For the saloon use --shots --rack --match-film --exchange --sound. Use the matching right-eye menu, rider, pool, settlement, field and recorder takes named in the script. Check cuts against camera transitions on every recapture. The edit removes previous title margins and only tightens framing on independent tracking cameras. Original VR frames stay complete.
