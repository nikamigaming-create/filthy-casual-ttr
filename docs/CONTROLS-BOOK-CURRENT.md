# Controls book RC2: 15 November 2026

Twelve illustrated guide pages, six spreads and matching front/back cover art.
The back credits By astr0h, with native controls separately credited to KUPOkinz.
The PDF includes the twelve guide pages and the back cover as page thirteen.
The closed world mesh has a front, back, spine, page edges and native collision.
Both the reader and closed item use the same illustrated back-cover texture.
Cover UVs face outward with corrected back normals and unmirrored lettering.

Native pickup after save/load passed in isolated PID3620. The addon remembers
its placed book reference using JIP's normal saved auxiliary variables and
routes a nearby grip squeeze from either hand into TTR's existing native grab function.
TTR then owns holding, release, physics and Take. This recovery is restricted
to the book feature and this exact book; it does not change other pickups.
The grant marker is saved per character. Loading an earlier save grants one
copy; loading a placed book preserves that reference without another inventory
copy. Opting out closes reading and preserves owned inventory.

Supporting native hand curl is 0.08 for reading and physical holding. No arm/IK
roots are repositioned. Existing table collision, actual grip input, native X
Take, re-equip and feature-off behavior are checked by controls-book-pickup.ps1.

Final artwork run PID8216 passed. Capture: 2424 frames, 80.846 seconds, 30fps,
six repeats, encoder exit 0. Both eyes and sampled motion reviewed; see STATUS.md.
Current outputs: controls-book-mobile.mp4, controls-book-stereo.mp4, and
Kupos-Controls.pdf. Captures are choreographed simulator footage. Physical
headset fit, readability and comfort still require the user's final test.

Read CONTROLS-BOOK.md for controls and FINAL-TEST.md for headset checks.
