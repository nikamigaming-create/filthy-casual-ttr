# Candidate test record | December 13, 2026

**Release sign-off is pending.** Private TTWVR 1.2 simulator, isolated FC Private Playtest profile. This is a record of the checks run here. A passing local test covers only its assertions. No physical headset, live game-to-game connection or independent review was used for these results.

## Transport follow-up

See [Buttercup](BUTTERCUP.md) for the local overlay, matched call and recall, motion and composed-eye video. See [transport measurements](VEHICLE-QA.md) for the 28-model breakdown. The maximum accepted 5 cm threshold is a test limit. Cabin-relative drift, absolute hand-to-target separation and actual socket contact are separate measurements. The scripted trail and the bucking grip are also scored separately.

## In-game checks

| Path | Observation |
| --- | --- |
| Workshop | Founded the well, saw 16 palettes, selected Shelters 190 and placed exactly one full-scale bungalow at the intended point. Shell built in free mode. |
| Door | Paid mode on. Installed a door on a shell rotated 102.468 degrees. Refused a second connection. Walked to 139.75 units and activated the door. Entered the private room. |
| Furnishing | Refused an outdoor purchase. Inside, saw the table, bed and locker appear in sequence. Each duplicate request returned -4. Net charge for the connection and three pieces was 53 scrap. |
| Return | Walked to the exit and activated it. Returned 115.12 units from the same outdoor door. Backed away, approached and entered again. All three installed flags and visible models remained. A separate restart check follows. |
| Bungalow menu | On the wrist, opened Private bungalow, selected Connect front door, verified Cancel was the default, highlighted confirmation, backed out to the original action, then backed out to Settlements. No purchase made in this menu check. |
| Wrist | Changed category, opened nested ranges, switched between two meshes and back. Checked rotation on the bus cover for 14 distinct time samples and inspected the stereo recording. No catalog-wide visual sweep. |

The simulator stages the player outside for the approach. The harness uses XR input for placement and movement, native script calls for the purchases and Activate on the actual door references. The edit omits loading and preparation. It does not demonstrate every menu press. The outer door has a bright line at the right jamb. The room has three fixed furniture slots. Moving or scrapping the linked shell, following companions, additional homes and storage persistence need separate checks.

### Cold restart

The private run saved the furnished interior in process 13392 and loaded it in process 32596. The fresh process rechecked all three fixtures and the scrap balance at load and after each of three exit and return trips. Door FF002E2D returned the player at 115.165, 115.164 and 115.164 game units. The temporary save pair was removed. This run preceded the later hand, dialogue and transport edits. It establishes one successful session recovery. It does not cover locker contents or multiple homes.

## Local passes

Run tests/check-candidate.ps1 from the repository. The device pointer expectation was corrected against Row6 in general_settings.xml. The projected light compiler now receives the required shadow inputs. The GPU check covers separate far-surface and fully blocked beam cases. Zero stray pixels in both cases.

- check-book
- check-comfort
- check-controls
- check-device-domains
- check-eyebot-playback
- check-features
- check-field-ux
- check-height-menu
- check-layer-startup
- check-presentation
- check-report-hotfix
- check-reported-regressions
- check-shadow-visibility
- check-sprint
- check-sticky-food
- run-finger-unit
- run-settings-unit
- build-arcade-drive
- build-ride-challenge
- build-vehicle-frame
- build-vehicle-road-fit
- wrist-unit
- base-manifest-unit
- cabin-seat-test
- equipment-kits-test

## Additional private runtime checks

On TTWVR 1.2 the combined pass completed 16 caption assertions across conversation and option changes, 57 field tab and height assertions, 38 wheel finger assertions and 16 sticky food assertions. Bottle handoff passed 36 assertions in the last combined run. Two earlier attempts exceeded the 0.75 release error limit at 2.27094 and 0.924839. Treat this as intermittent. Controls remapping saved and worked through activation and release, then failed the finger curl check inside the editor after 21 assertions.

On the subsequent core build, wheel-pages passed 50 assertions across both automatic wheels including wraparound. Center-cap passed the first four checks but the outer selection failed to draw. The older height-menu-runtime and filthy-feature-gate-sweep target a retired menu route. The six current tabs test covers part of that surface. Neither legacy case is accepted.

## Runtime cases still pending

41 of the original 48 registry entries remain unattempted in this pass. The private launcher stages only the named legacy fixtures from the retired profile and removes its copies afterwards. The pool-multiplayer case is local hotseat. Real network verification needs separate game processes.

- bighorner-tack-qa
- bottle-impact-runtime
- build-catalog-devices
- combined-bighorner-smoke
- controls-book-pickup
- controls-book-setdown-recheck.tmp
- equipment-devices
- eyebot-native-capture
- feature-setup-runtime
- film-general-on-wrist
- film-parked-truck
- film-voice-from-save
- filthy-field-handoff
- filthy-full-native-category
- filthy-native-category
- filthy-tabs-and-altitude
- flashlight-native-upscaler.tmp
- flashlight-reach
- flashlight-reported-bridge.tmp
- flight-bespoke-controls
- fort-messages-devices
- magazine-world-pouch
- native-consume
- native-worldmag-runtime
- pool-multiplayer
- pool-native-physical-shot
- pool-sunny-exchange
- pool-tab-full
- pool-tab-wrist
- robco-voice-qa
- screen-tree-full
- screen-tree-wrist
- settlement-company-integration
- settlement-free-building
- settlement-free-founding
- sprint-runtime
- ttr117-road-runtime
- tutorial-visual-smoke
- vehicle-glass-bat
- vehicle-radio-check
- workshop-qa

## Independent UX review requested | no sign-off yet

Have a VR interaction specialist, an accessibility reviewer and a player unfamiliar with the controls each find the bungalow without a walkthrough, read the price, cancel, confirm, walk in, furnish, leave and return. Record the first wrong turn, any accidental spend, legibility in each eye, reach in a seated posture, whether the model is identifiable in motion, whether the player can recover with Back and whether the door is easy to target. Record build, hardware, findings, severity and retest outcome. No reviewer has supplied those observations yet.
