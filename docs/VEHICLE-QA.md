## December 13 | Vertibird crew follow-up

PID 4744 with vehicle module F6E26751B409170274BD7F8B5669038F72CB4E672DB594B126E226A499738818 passed the local flight, lever, yaw, parking and crew check. Sunny and Rex rode on exterior seats with measured pilot distances 52.00 and 61.55 game units. Two crew in the sampled roster, 7530 motion samples, zero readiness resets after lock. Of 4878 cockpit frames, 2023 had held grips with peak palm offsets 2.04 and 2.78 cm rounded up. The test counts grips only through release. The separate Tractor retry on PID 31640 failed the full road check despite ending three brake holds at 0.303, 0.158 and 0.121 m/s. Keep it open.

## December 13 | Ground and mount coverage by run

Native PID 31748 on 68CB31D74C7E7FC288A2D5771BAE3801ED16CC8D0779C9BA55AC8BAA98D88DC3 exercised all 28 road models. All expected passengers present in the sampled moving windows, 3318 moving samples, worst relative joint excursion 1.33 cm. The 27 apparent readiness resets in this aggregate were at new boardings. Two one-frame boarding errors outside these windows measured 21.81 cm on the Corvega Coupe and 31.8 cm on the Fusion Flea. Free hands now get a reach correction, and steering calibration ignores large palm misses. Native brake holds no longer automatically reverse the vehicle. The follow-up nat2 run, PID 28492 on 0543C02023DF61499B8D2B6E0DDA18AEDD82B08D6E35934167267F617923D3A3, passed the Coupe, Flea, Rocket Cart and Chopper. The Tractor still rolled at 0.306 and 0.448 m/s on two of three attempts. It subsequently gained a low-speed brake limit.

Arcade PID 35760 on 3FE5A28D13FB96FE0D92711B616F2D584FBEFD6E0ED07D5E7FA58891C652EEC4 completed 19 model measurements, then lost the next scale query. Five ran in native mode. The revised arc2 run on 9466269CF461E99F8848E164959ECA0CB911C1B8DDFA29F01967592AD504DD6C, PID 35512, covered those five, the Frontloader and the nine unfinished models. It passed all 15 with 5011 mount samples and no loss of readiness after each seat locked. The two runs together measured all 28 in arcade mode. The Arcade setting does not control the Vertibird or animal rides. No fixed-wing aircraft adapter was found in this profile.

Each result lists the run, short drive outcome, moving and braking speeds in m/s, then peak joint excursion in cm. Boarding shows maximum palm offset in the arcade run. The gap is from passenger root to seat in cm, rounded to two decimals. Exit shows the furthest sampled distance in game units one second after dismount. Zero passengers means no boarding test for that model. These are individual windows across candidate builds. No single uninterrupted final-build sweep, outdoor endurance, physical headset or multiplayer acceptance.

| Model | Riders | Native | Arcade | Boarding cm | Rider gap cm | Exit |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| Roadster | 0 | native pass 2.49 1.92 0.11 | arcade pass 8.77 0.74 0.06 | 2.03 | 0 | 0.0 |
| Beetle | 2 | native pass 3.29 3.27 0.21 | arcade pass 5.91 2.41 0.39 | 2.03 | 0 | 378.1 |
| Bradley | 2 | native pass 1.36 0.0 0.08 | arc2 pass 3.25 0.01 0.13 | 2.03 | 0 | 87.3 |
| BTR-80 | 2 | native pass 2.67 0.65 0.15 | arc2 pass 5.13 2.0 0.14 | 2.03 | 0 | 87.6 |
| Elderville | 2 | native pass 3.02 2.36 0.06 | arcade pass 7.96 0.06 0.26 | 3.39 | 0 | 361.1 |
| Deathcar | 2 | native pass 2.87 1.68 0.16 | arcade pass 6.95 0.13 0.27 | 2.04 | 0 | 310.2 |
| Carriage | 2 | native pass 2.97 0.03 0.33 | arcade pass 4.2 0.02 0.06 | 2.03 | 0 | 153.5 |
| Corvega Coupe | 2 | nat2 pass 2.51 1.15 0.14 | arcade pass 7.98 0.02 1.06 | 3.39 | 0 | 300.2 |
| Corvega Sedan | 2 | native pass 2.87 1.6 0.07 | arcade pass 5.2 0.0 0.06 | 3.39 | 0 | 310.0 |
| Firetruck | 2 | native pass 2.72 2.51 0.06 | arcade pass 3.72 0.0 0.04 | 2.03 | 0 | 399.6 |
| Floor Buffer | 0 | native pass 1.42 0.52 0.08 | arcade pass 2.96 0.03 0.04 | 2.04 | 0 | 0.0 |
| Frontloader | 0 | native pass 2.62 1.93 0.08 | arc2 pass 2.9 0.0 0.06 | 2.03 | 0 | 0.0 |
| Fusion Flea | 0 | nat2 pass 2.54 1.87 0.13 | arc2 pass 7.03 0.03 0.25 | 3.39 | 0 | 0.0 |
| Golf Cart | 2 | native pass 1.71 0.0 0.1 | arc2 pass 3.96 0.03 0.09 | 2.03 | 0 | 190.0 |
| Humvee | 2 | native pass 2.99 1.8 0.06 | arcade pass 5.47 0.02 0.14 | 2.03 | 0 | 366.1 |
| Jeep | 2 | native pass 2.43 2.31 0.07 | arcade pass 7.46 0.41 0.07 | 2.03 | 0 | 310.1 |
| LAV-25 | 2 | native pass 1.36 0.0 0.08 | arc2 pass 3.64 0.03 0.07 | 2.03 | 0 | 93.6 |
| Pickup | 2 | native pass 2.66 1.9 0.06 | arcade pass 6.46 0.02 0.1 | 2.03 | 0 | 207.0 |
| Rocket Cart | 0 | nat2 pass 5.49 3.72 0.99 | arcade pass 7.3 0.0 0.44 | 3.38 | 0 | 0.0 |
| Sherman | 2 | native pass 1.47 0.0 0.15 | arc2 pass 2.29 0.04 0.2 | 2.03 | 0 | 86.5 |
| Sport Coupe | 2 | native pass 2.85 2.16 0.16 | arc2 pass 8.61 0.17 0.05 | 3.39 | 0 | 311.2 |
| Street Cleaner | 0 | native pass 2.47 0.01 0.16 | arc2 pass 2.77 0.02 0.14 | 2.03 | 0 | 0.0 |
| Tractor | 0 | nat2 check 2.77 0.3 0.09 | arc2 pass 2.08 0.1 0.12 | 2.03 | 0 | 0.0 |
| Motorcycle | 1 | native pass 2.82 1.17 0.11 | arc2 pass 6.85 0.01 0.07 | 2.04 | 0 | 272.1 |
| Classic Motorcycle | 1 | native pass 2.85 1.92 0.07 | arc2 pass 5.77 0.0 0.09 | 2.03 | 0 | 260.0 |
| Chopper | 1 | nat2 pass 2.83 1.74 0.04 | arc2 pass 5.47 0.03 0.08 | 2.03 | 0 | 269.5 |
| Truck | 2 | native pass 2.47 2.28 0.07 | arc2 pass 3.62 0.02 0.05 | 2.03 | 0 | 396.1 |
| Van | 2 | native pass 2.52 2.45 0.07 | arc2 pass 6.6 0.02 0.07 | 2.04 | 0 | 350.2 |

### Creature trail and attachment checks

PID 29004 on B9B402E22CE8F4330E85C734EFB938376326D4E6AFBE0346A7CCDDE46E7F1153. Every trail completed its travel, steering input, stop and dismount sequence. Values below cover the moving trail after mounting. Both targets were active.

| Creature | Frames | Peak palm to target cm |
| --- | ---: | ---: |
| Brahmin | 696 | 2.19 |
| Pack Brahmin | 708 | 2.25 |
| Nightstalker | 684 | 2.08 |
| Giant Radscorpion | 696 | 2.09 |
| Yao Guai | 672 | 2.35 |
| Bighorner | 648 | 2.29 |
| Deathclaw | 672 | 2.33 |

The first mount inherited the standing height conversion. The new attached conversion brought the initial saddle offset from -36.67 to 2.80 units on the next Brahmin run. Transition reach is still a separate risk. The Deathclaw grip during bucking failed the stricter test on PID 34324 even with the nearer spine contact. Peak held palm errors were 107.91 and 102.52 cm. The free-hand trail cannot accept this grip. The game has no general companion pack train in these tests.

### Air

PID 2232 passed the controls and parking checks but lost pilot readiness once. PID 27880 measured both cockpit palms within 2.77 cm while held, with 3092 held frames. The roster was empty, the exit check failed and the first aligned sample was followed by a 52.96-unit seat mismatch. This stricter flight test failed. See TEST-CURRENT.md for the suffixes.

## December 13 | Final targeted braking pass

PID 19568, 68CB31D74C7E7FC288A2D5771BAE3801ED16CC8D0779C9BA55AC8BAA98D88DC3. Reproduce with --drive --road-check --crew --follow-check --qa-only --bike-local --bars --brake-series --models "Bradley,BTR-80,LAV-25,Sherman,Chopper". The held stop passes after three cycles per model, maximum endpoint 0.017 m/s. All expected riders remained during each measurement. Four readiness resets in 5,100 samples across five boarding sequences. The preceding shared low-speed change left BTR-80 moving at 1.84 to 2.08 m/s. It now uses its native ramp. Bradley, LAV-25 and Sherman keep the early low-speed limit. This is a targeted test, not a new 28-model sweep.

| Model | Riders | Moving m/s | Brake sample m/s | Driver scale | Peak joint cm | Passenger gap cm | Furthest exit units | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Bradley | 2 | 1.38 | 0.13 | 1.0 | 0.1 | 0.0 | 89 | Pass |
| BTR-80 | 2 | 2.81 | 0.52 | 1.0 | 0.11 | 0.0 | 86 | Pass |
| LAV-25 | 2 | 1.56 | 0.0 | 1.0 | 0.12 | 0.0 | 92 | Pass |
| Sherman | 2 | 1.37 | 0.02 | 1.0 | 0.11 | 0.0 | 94 | Pass |
| Chopper | 1 | 2.69 | 1.43 | 1.0 | 0.07 | 0.0 | 261 | Pass |

## December 13 | Targeted seat and scale retest

PID 17820, 3E07A96E15E3FFE7F49A55E68343B78CB62ED00293036855B5B68B2DDE93C7E5. One startup attempt exited while loading the fixture. The completed retest used the same scale, joint, passenger, exit and brake criteria as the 28-model run. All four previously missing passenger measurements stayed valid after preventing the competing native holding-cell transfer. All three scale failures returned to 1.0 after restoring the dependency's saved scale. Chopper held-brake endpoints were 0.007, 0.003, 0.002 m/s with Sunny. The LAV-25 short braking window still failed.

| Model | Riders | Moving m/s | Brake sample m/s | Driver scale | Peak joint cm | Passenger gap cm | Furthest exit units | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Bradley | 2 | 1.35 | 1.23 | 1.0 | 0.09 | 0.0 | 93 | Pass |
| BTR-80 | 2 | 2.94 | 0.56 | 1.0 | 0.12 | 0.0 | 88 | Pass |
| Elderville | 2 | 7.12 | 1.94 | 1.0 | 0.06 | 0.0 | 363 | Pass |
| Corvega Sedan | 2 | 7.19 | 1.94 | 1.0 | 0.2 | 0.0 | 313 | Pass |
| LAV-25 | 2 | 1.34 | 1.46 | 1.0 | 0.07 | 0.0 | 88 | Failed |
| Sherman | 2 | 1.44 | 1.37 | 1.0 | 0.05 | 0.0 | 90 | Pass |
| Sport Coupe | 2 | 10.4 | 1.96 | 1.0 | 0.14 | 0.0 | 310 | Pass |
| Chopper | 1 | 3.05 | 2.04 | 1.0 | 0.07 | 0.0 | 197 | Pass |

## December 13 | Complete road catalog, simulator

PID 4500, vehicle plugin 3CBEDF8FDB9037DF30B619B35D18851061DC74F43190BEE55CACD440F409B00B. Short in-game drives in a single process. Fixed simulated hands, no full rear turns. Dismount distances are sampled one second after exit. The passenger test used Sunny for motorcycles, Sunny and Rex for larger cabins and nobody for single-seat vehicles. The local Motorcycle conversion was enabled. Missing indicates a lost seat or actor node. These vehicles can report correct companion IDs even with a missing passenger mesh.

| Model | Riders | Moving m/s | Brake sample m/s | Driver scale | Peak joint cm | Passenger gap cm | Furthest exit units | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Roadster | 0 | 9.96 | 0.95 | 1.0 | 0.07 | 0.0 | - | Pass |
| Beetle | 2 | 5.94 | 2.61 | 1.0 | 0.32 | 0.0 | 378 | Pass |
| Bradley | 2 | 1.46 | 1.43 | 1.0 | 0.06 | Missing | 401 | Failed |
| BTR-80 | 2 | 2.47 | 1.93 | 1.0 | 0.11 | Missing | 433 | Failed |
| Elderville | 2 | 3.3 | 1.39 | 0.8 | 0.07 | 0.0 | 360 | Failed |
| Deathcar | 2 | 5.63 | 0.71 | 1.0 | 0.26 | 0.0 | 310 | Pass |
| Carriage | 2 | 3.42 | 0.99 | 1.0 | 0.19 | 0.0 | 79 | Pass |
| Corvega Coupe | 2 | 7.53 | 2.01 | 1.0 | 1.5 | 0.0 | 300 | Pass |
| Corvega Sedan | 2 | 6.17 | 1.53 | 0.8 | 0.04 | 0.0 | 310 | Failed |
| Firetruck | 2 | 3.7 | 1.37 | 1.0 | 0.05 | 0.0 | 389 | Pass |
| Floor Buffer | 0 | 2.61 | 0.88 | 1.0 | 0.05 | 0.0 | - | Pass |
| Frontloader | 0 | 2.77 | 1.06 | 1.0 | 0.11 | 0.0 | - | Pass |
| Fusion Flea | 0 | 2.65 | 2.19 | 1.0 | 0.3 | 0.0 | - | Pass |
| Golf Cart | 2 | 1.84 | 0.02 | 1.0 | 0.13 | 0.0 | 190 | Pass |
| Humvee | 2 | 6.16 | 1.41 | 1.0 | 0.11 | 0.0 | 365 | Pass |
| Jeep | 2 | 8.58 | 0.48 | 1.0 | 0.07 | 0.0 | 310 | Pass |
| LAV-25 | 2 | 1.42 | 1.16 | 1.0 | 0.06 | Missing | 349 | Failed |
| Pickup | 2 | 5.2 | 1.46 | 1.0 | 0.1 | 0.0 | 206 | Pass |
| Rocket Cart | 0 | 6.61 | 1.87 | 1.0 | 1.76 | 0.0 | - | Pass |
| Sherman | 2 | 1.24 | 1.32 | 1.0 | 0.08 | Missing | 248 | Failed |
| Sport Coupe | 2 | 8.81 | 1.9 | 0.8 | 0.07 | 0.0 | 310 | Failed |
| Street Cleaner | 0 | 2.95 | 0.02 | 1.0 | 0.19 | 0.0 | - | Pass |
| Tractor | 0 | 3.09 | 1.12 | 1.0 | 0.07 | 0.0 | - | Pass |
| Motorcycle | 1 | 2.94 | 2.16 | 1.0 | 0.13 | 0.0 | 269 | Pass |
| Classic Motorcycle | 1 | 2.78 | 2.26 | 1.0 | 0.06 | 0.0 | 264 | Pass |
| Chopper | 1 | 2.54 | 2.67 | 1.0 | 0.05 | 0.0 | 194 | Failed |
| Truck | 2 | 3.69 | 1.92 | 1.0 | 0.06 | 0.0 | 396 | Pass |
| Van | 2 | 5.41 | 1.61 | 1.0 | 0.08 | 0.0 | 350 | Pass |

The separate three-stop tests with Sunny and ED-E ended below 0.01 m/s on each motorcycle, including the Chopper. That longer hold does not rule out the Chopper short-window acceleration above. A separate run starting Sunny at 1,080 units with DefaultFollowPlayerClose passed on both Motorcycle and Chopper. The three-rider Jeep check included Rex and ED-E. Capacity permutations are synthetic.

Vertibird on 3E07A96E15E3FFE7F49A55E68343B78CB62ED00293036855B5B68B2DDE93C7E5 passed the lever, grip, release, display, yaw (+25.25, -26.28 degrees), landing and parked-reference checks. State was 1 and enabled. Position [-52092.4, -78135.8, 5275.14] remained constant over four seconds. One readiness reset, peak pre-camera seat to actor distance 53.0469 units in 7,440 samples. The guard rejects this separation. This test does not identify the cause of the lag, certify hand contact, validate repairs, or prove a saved parking location.

## Ground vehicles | December 13, five-model repeat

0095B2EB, local QA, detection off. Spawned the NV companion Eyebot base 0010C769 and set teammates and close-follow packages in the test session. This tests the actual skeleton and game actors, not recruitment quests or a persistent party. The Eyebot occupies an exterior position. No unsupported heavy robot was forced into a seat.

| Model | Crew | Moving frames | Peak joint deviation cm | Peak palm to bar cm |
| --- | --- | ---: | ---: | ---: |
| Jeep | Sunny, Rex, ED-E | 123 | 0.06 | - |
| Rocket Cart | ED-E | 114 | 0.65 | - |
| Motorcycle | Sunny, ED-E | 125 | 0.10 | 0.03 |
| Classic Motorcycle | Sunny, ED-E | 122 | 0.08 | 0.02 |
| Chopper | Sunny, ED-E | 117 | 0.10 | 0.02 |

All five passed the short drive, brake and dismount checks. During sampled movement maximum reported passenger root separation rounded to 0 cm. Zero root separation does not measure skin clipping, gestures, or safe navigation. Four readiness resets across five vehicles. Both grips held through each bike turn and released. Handle positions use measured points from the stock skins, the bar is rigid, steering remains on the stick.

Repeated filming exposed limitations. In one run Sunny missed the regular bike and was 858 units away after dismount. The Chopper went from 2.52 to 2.65 m/s in the short brake window after an additional drive. The full look back at Sunny on FE1BA343 then showed up to 15.52 cm of palm error despite steady joints. These results preclude a blanket fleet pass.


## December 13 follow-up | TTWVR 1.2, simulator, private profile

The earlier table below is a baseline on multiple candidates. It predates these changes. No production install or physical headset test.

* Stock Motorcycle 00ABE5 crashed during spawn. Local 8b conversion keeps all four original geometry groups and binds them to the Classic hip with the matching skeleton and animation set. Original meshes are untouched. Use the recipe in vehicle-vr/INSTALL.md and the private --bike-local option. The generated Motorcycle.nif SHA256 was 37E2A22B48EBB068F639CEDBE3BB55ACE1690506F2F31D61EE84DBFF744AE35D.
* Bradley's repeat on 3194580F dropped from 1.46 to 1.23 m/s in the brake window. That's a marginal slowdown. Carriage placed Sunny and Rex about 59 and 88 game units from the player on exit with the close-follow package on 429F50C1. Earlier Jeep runs showed Rex can walk away without a follow package.
* The Coupe, Flea and Rocket Cart dependency can set the driver to 0.3 scale. Restoring its saved PScale stopped the large arm displacement. Separate eye checks caught occlusion even with low joint drift. A tracked free palm does not prove contact with a wheel.
* Controlled mount test used the native game with scripted XR input, fixed hands during movement, acceleration, steering, braking, and an exit. Maximum displacement from each palm's median in carrier space, in cm. Acceptance threshold 5 cm. This excludes boarding, reaching and the bucking challenge. No claim about mount companions.

| Mount | Samples | Peak palm cm | Vehicle DLL |
| --- | ---: | ---: | --- |
| Scorpion | 660 | 0.02 | 64769CC9 |
| Yao Guai | 720 | 0.02 | 64769CC9 |
| Deathclaw | 708 | 4.16 | 64769CC9 |
| Brahmin | 708 | 1.21 | ED3A601A |
| Pack Brahmin | 708 | 1.19 | ED3A601A |
| Nightstalker | 708 | 1.16 | ED3A601A |
| Bighorner | 660 | 1.25 | ED3A601A |

On 64769CC9 the last four failed at 12.62, 13.31, 11.78 and 13.49 cm respectively. The retest used a targeted release of native arm overrides before the shoulder and elbow solve. A single Bighorner trial before that change also passed, so approach and repeatability matter.


# TTWVR 1.2 vehicle checks

## Simulator findings, December 13

Follow-up on 3959B4AB with --park-dog, separate from the table below. Sunny boarded Jeep and Van while nearby Rex had the waiting flag and stayed out of both. The 116 Jeep and 114 Van cabin samples showed a maximum screened joint deviation of 0.06 cm and zero reported passenger root gap. Both dismounted. The native trace across the two trials included one readiness reset.

Short scripted road trials across development builds. Last measured sample set per model. Distance in game units, speed in m/s, turn in degrees. The passenger column lists staged actors. The largest cabins still need full occupancy trials.

| Vehicle | Distance | Speed | Turn | After brake | Crew | Result | Build |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| BTR-80 | 303.71 | 2.69 | 9.0 | 1.07 | Sunny + Rex | Passed | A |
| Beetle | 584.98 | 5.99 | 10.36 | 3.2 | Sunny + Rex | Passed | A |
| Bradley | 159.12 | 1.41 | 14.18 | 1.43 | Sunny + Rex | Brake | A |
| Carriage | 291.9 | 3.47 | 6.23 | 1.66 | Sunny + Rex | Exit | A |
| Chopper | 322.3 | 3.18 | 10.73 | 2.17 | Sunny | Passed | C |
| Classic Motorcycle | 308.83 | 2.74 | 10.57 | 1.63 | Sunny | Passed | C |
| Corvega Coupe | 627.98 | 8.38 | 18.47 | 1.13 | Sunny + Rex | Arm | C |
| Corvega Sedan | 522.27 | 6.12 | 11.27 | 2.79 | Sunny + Rex | Passed | B |
| Deathcar | 549.81 | 7.05 | 19.09 | 1.72 | Sunny + Rex | Passed | A |
| Elderville | 686.75 | 8.13 | 16.06 | 1.61 | Sunny + Rex | Passed | A |
| Firetruck | 485.6 | 4.84 | 5.45 | 3.44 | Sunny + Rex | Passed | B |
| Floor Buffer | 166.32 | 2.22 | 18.78 | 0.36 | Solo | Passed | B |
| Frontloader | 231.88 | 2.79 | 8.78 | 1.09 | Solo | Passed | B |
| Fusion Flea | 301.34 | 2.59 | 8.44 | 1.96 | Solo | Arm | C |
| Golf Cart | 213.21 | 1.84 | 6.2 | 0.01 | Sunny + Rex | Passed | B |
| Humvee | 426.76 | 5.66 | 11.67 | 1.78 | Sunny + Rex | Passed | B |
| Jeep | 695.43 | 9.13 | 29.31 | 2.38 | Sunny + Rex | Passed | A |
| LAV-25 | 169.66 | 1.49 | 11.78 | 1.43 | Sunny + Rex | Passed | B |
| Pickup | 627.65 | 7.79 | 20.17 | 2.19 | Sunny + Rex | Passed | B |
| Roadster | 725.6 | 9.36 | 19.77 | 0.31 | Solo | Passed | A |
| Rocket Cart | 571.33 | 7.82 | 59.74 | 0.62 | Solo | Arm | C |
| Sherman | 172.55 | 2.26 | 11.56 | 1.14 | Sunny + Rex | Passed | B |
| Sport Coupe | 827.07 | 10.71 | 29.61 | 0.64 | Sunny + Rex | Passed | B |
| Street Cleaner | 296.42 | 2.82 | 9.45 | 0.02 | Solo | Passed | B |
| Tractor | 188.74 | 2.3 | 2.8 | 1.11 | Solo | Passed | A |
| Truck | 239.68 | 3.29 | 5.0 | 1.18 | Sunny + Rex | Passed | C |
| Van | 468.2 | 6.02 | 17.65 | 1.31 | Sunny + Rex | Passed | C |
| Motorcycle | - | - | - | - | - | Crash during spawn, including solo | C |

* A = A9ADEB18DD4ACFE97B78955C7DBA98CD4074EC29224EC44DB671A86770E23B23
* B = CDEA8F047644F5E08E329F057D7B9D3040D7255EFE13172707C8464CA0B34FEC
* C = 77A5EF39176345712259D68665857BD88C3F8739900167D7DB75ACBC2DECF5DE

Arm means stable palms with excessive forearm and upper-arm movement during the seated animation. Exit means Rex reached about 568 units from the player after dismount. Brake means speed failed to fall in the measured window. Keep Motorcycle 00ABE5 isolated until the repeatable failure is understood.

On build B, Nightstalker cleared the ride check. Brahmin, Pack Brahmin, Radscorpion, Yao Guai and Bighorner moved, turned and stopped, with 13.1 to 13.8 cm right palm excursions. The Deathclaw fixture missed the approach condition and never registered a ride.

A separate aircraft check on F1F4BA8017A6FCEFE16CC09D31A1660B62EDEF17C6DBF45F196B342CE5E400F7 verified both lift directions and four cyclic directions with sticks centered, plus release. The aircraft rose from Z 5313 to 5651.5 and descended to 5353. A composed stereo still showed both hands at the controls.

For mod compatibility, test the unlimited and creature recruitment options in [JIP Companions Command and Control](https://www.nexusmods.com/newvegas/mods/50468) and the robots in [RobCo Certified](https://www.nexusmods.com/newvegas/mods/43331) separately. Neither was in these trials. The seating classifier excludes unrecognized skeletons. The ordered group test covers 7,602,176 combinations of category and capacity in code only.

This is local candidate work. Only the private MO2 profile should receive the staged actors. No installer refresh.

## What moves

The game owns the vehicle actor and its collision. When there are suitable wheel nodes and contacts, the add-on samples ground support, integrates acceleration, rolling resistance and drag, then computes yaw from speed, wheelbase and the steering angle. The opposite pedal brakes before reverse. It feeds motion to the game before collision. Other rigs retain their original driving script. A moving speed gauge alone cannot prove travel.

For comparison, [Unity WheelCollider](https://docs.unity3d.com/kr/6000.0/ScriptReference/WheelCollider.html) models spring and damper suspension and tire slip forces. Our handling is an arcade approximation. Road fitting adjusts the visible body. There is no independent slip curve or per-corner spring force simulation in this path. [Unity's XR movement modes](https://docs.unity3d.com/ja/Packages/com.unity.xr.interaction.toolkit%402.0/api/UnityEngine.XR.Interaction.Toolkit.XRBaseInteractable.MovementType.html) illustrate the latency tradeoff when a physics object follows a tracked hand.

The cockpit uses the current mounted tracking transform. A grabbed wheel carries a local grip offset. Free hands use the latest valid controller pose, except when occupied or in menus or seat editing. On the aircraft the right hand pushes the cyclic in two dimensions. The left hand rotates a separate collective around its hinge. Thumbstick yaw remains separate. The collective produces up or down commands past a threshold, so this is not a continuous rotor simulation.

JIP SyncPos controls the player globally. Calling it on an NPC replaced the driver's attachment. The candidate uses SetPosEx on each actor at seat publication, after suspension updates. Passenger collision is suspended during travel and restored on exit only when the ride disabled it. Test with ordinary teammates in disposable QA sessions. Saving in motion, long-distance cell transitions, interrupted dismounts, unloaded actors and other mods changing actor state still need coverage.

## Acceptance checks

Run tests/private-playtest.py with the private QA arguments in TEST-CURRENT.md. For road checks the default is all 28 catalog entries. Use --models with comma-separated catalog names to repeat a subset.

* Use --flight --lever-check for a neutral grip, both directions of lift, cyclic left, right, forward and back, then release. Reject a dropped grip, wrong sign, missing lift button or residual input. Inspect the composed stereo cockpit for both hands, controls, outside view and screen. Separate head turns, yaw, landing, focus loss and physical reach need their own checks.
* Use --drive --road-check --crew for a controlled two-second throttle and turn followed by braking and exit. Confirm a fresh vehicle reference, displacement over 40 units, measured speed above 1 m/s, heading change over one degree and reduced speed under braking. A held brake can engage reverse. Compare world samples from the same actor even on original handling.
* Keep both simulated controllers fixed. Compare each target, palm, forearm, upper arm, seat and available wheel pivot in the moving cabin. The diagnostic flags peak displacement of 5 cm or more from the median or a missing hand target. Compare passenger root to the assigned seat on each sampled publication. Require the expected identities and cleared seats after exit. A 5 cm threshold is a screening limit, not a perceptual guarantee.
* A model without a physical steering frame can still pass stick driving. Separate gripping, steering under load, releasing, regripping and seat adjustment from the fixed-hand test. Check both eyes in motion before claiming visual continuity. A stable palm does not establish that every skinned mesh, loose object or passenger limb stayed attached.
* For multiplayer, start two independent games with matching plugins and separate profiles. Alternate legal pool shots, compare turns, all ball positions, scores and end state after each shot, then repeat across rack reset and interruption. A local packet round trip only checks transport. A received base manifest is a diagnostic file. Verify actual remote construction and actors independently before describing shared bases or rides.
