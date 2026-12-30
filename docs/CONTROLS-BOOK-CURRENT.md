## December 19 | First draw on the headset candidate

The reader follows the completed hand motion even if weapon tutorials have never opened. Moving your free hand along an edge can tip the book slightly around your grip. The cover and turning page should stay clear of your fingers. Check both eyes while turning forward and back. The private simulator checks both hands against the page surfaces. Actual readability, reach and comfort still need a headset check.

## December 14 | 1.2 headset candidate

Start in [the private headset profile](HEADSET-CANDIDATE.md). Keep both hands clear of the hip slots at reading height when equipping the book. The reader follows the hand chosen by the game. A real grip takes over from the seated hold. Right trigger turns forward and left trigger turns back. Press B to stow the book before changing saves.

To put a copy on a table, squeeze the supporting grip, tap A on the right or X on the left and keep squeezing until the closed copy appears. Lower it flat over the clear part of the table. Release grip to set it down. Pick it up with the left hand and tap X to take it back. Allow the animation to finish before opening it again.

The current reader hands control back to the game when your grip takes over. Loading a save with the guide still open used to lose the new copy during the draw transition. The add-on now leaves the outgoing player alone and briefly supports the next reader draw. Keep your hands above the hip slots. Pressing B before changing saves remains the safest routine. Recover a loose book before removing the plugin.

The 1.2 simulator tested stowing with B, reloading with the guide open and reloading while squeezing. It checked a steady face-up landing on the saloon table, the same reference after a save and reload, pickup on the opposite hand and exactly one inventory copy on return. A separate guide can already lie in the saloon. The inventory check follows the copy you placed. See [the current results](../outputs/Headset-QA.md) for shutdown outcomes. Other surfaces, real reach and physical comfort still need testing.

### Page contrast

The test build adjusts the 22 open and turning page surfaces. No changes to page art, inventory icons, print output or loose-book collision. In the same simulator poses the sampled indoor median rose from 42/43 to 78/78 across the two eyes. Outdoor values changed from 241/242 to 237/238. These are grayscale values on a 0-255 scale from the composed view, independent of the headset display.

Run `python -B tools/reader_paper.py` with the locally prepared original reader in `build/controls-book`. It verifies the original hash, checks a byte-exact round trip and writes the test mesh under `build/reader-paper`. Recheck both poses with `--only reader-stock reader-paper` in the [private runner](TEST-CURRENT.md).

## December 13 | Matched reader update

Work in progress. Direct reload with the reader open can lose the item on the next draw. Holding grip during the draw helped in one trial. Edge impacts can still send the loose copy off the table.

Use only with the matching private 1.2 gameplay QA installation, including the Controls Book option and its meshes. Build with build.cmd and python tools/package-reader-candidate.py. The local overlay FC-Reader-LOCAL.zip supplies the paired DLLs and replacement ESP. Keep the same ESP name and load position. This is an opt-in development build. Keep it on a separate QA save. Recover placed copies before removing it.

Hold grip on the hand supporting the book and tap that hand's primary button. Keep grip down while the reader closes. To put it down, turn the cover flat, lower it just above a clear part of the table and release grip. Grip the book to pick it up again. The left-hand test used X to return it to inventory. Opening the menu puts the reader away before the grip is released.

The 28-check run in PID 22596 verified normal hand ownership, tabletop stability, save and reload, recovery of the same reference, one inventory copy after taking, reopening, preserving that copy on opt-out and suppressing the grant on the next clean fixture. Form 806 is the loose book. Existing reader, model and discovery IDs remain unchanged. The test levels the controller from mesh measurements. Gameplay does not auto-level or pin the book.

## Reader contact check | 1.2 candidate

The reader follows the supporting hand with a clearance offset. When a finger crosses the edge the book can shift to keep the free hand clear. The solve uses hand and finger probes in book space against the cover, page and moving leaf. It cannot certify every glove mesh.

Run the isolated private playtest with --private-cases book-contacts --review using the candidate flags in TEST-CURRENT.md. Examine both eyes on five spreads. The last run covered 99 moving-leaf updates in 1,099 samples, with no missing joints or overlap after correction. The subsequent paired candidate below passed pickup and recovery.

## Earlier December 13 candidate

On load the book now checks the new character's saved grant and placed reference. With the book equipped, use the grip and primary button of the hand holding it to request a physical copy. In this test the reader opened in the right hand. Page turning and spawning a physical book passed, but the native grab did not take ownership. Avoid relying on set-down or pickup in this build. The older results below apply to their original configuration.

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
