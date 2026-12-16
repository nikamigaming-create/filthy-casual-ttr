# Enclave Commander: optional VR integration assessment

December 13, 2026 / Local pair test uses FalloutNV.exe SHA-256 `518c87f58a6c4d9826e9ef8fbb7f4213882fa70822675610d45aea2464502a57` and nvse_loader.exe SHA-256 `da4204a0e940693a553ce0636a0ac7eb91eb1db149289684676093e01cc9a5eb`. The launcher checks both before creating a temporary second executable and verifies the original on exit. No new engine offsets or calling convention changes. The --sites binary uses xNVSE script calls and fixed FalloutNV.esm statics. The optional mirror test maps six temporary Company guards by slot and applies host position, health and death snapshots. It does not bind arbitrary Enclave squads or persist changes.

Inspected 14 November 2026. Download: Enclave Commander NV Edition V1dot0-44657-1-0.zip.
Upstream: https://www.nexusmods.com/newvegas/mods/44657
Original J3X; New Vegas conversion RickerHK. No installation or play-profile changes.

## Evidence and current limit

The master lists only FalloutNV.esm. All 54 script records include source.
Private inspection copies remain in ignored work/enclave-compat, not public Git.
Absence of a TTW master dependency does not prove compatibility with TTW/TTR.

- J3XVertibirdMarkerQuestScript uses IsKeyPressed 264/265 (mouse wheel) for distance.
  Confirmation polls IsControlPressed 5, so native activation reaching this query
  must be tested; pressing a VR Activate action is not yet proof.
- Marker positions are computed from player.GetPos and player.GetAngle with a
  fixed +100 Z offset. There is no tracked-controller ray or surface projection.
- J3XSoldierCommandScript polls IsKeyPressed key (default G) and GetCrosshairRef.
- Radio/options/marker menus use message boxes, GetButtonPressed, and TapControl 14
  to leave Pip-Boy. Those flows need testing in the native VR menus.
- Marker/command scripts modify player-control availability and activation reach.
  A bridge must restore ownership on cancel, menu changes, load and exit.

Current conclusion: full VR marker/command compatibility is NOT established.
The current remapper does not automatically turn these desktop script inputs into
tracked VR actions. No claim of an implemented Enclave integration or raid system.

## Intended optional bridge

Detect the original mod and advertise an Enclave control mode only when present.
Expose radio, options, command target, place/move marker, distance nearer/farther,
confirm and cancel as remappable destinations. Drive marker placement from a
tracked hand and collision-tested surface; keep original squad/transport logic.
No Enclave files in our distribution; any bridge links to and requires the original.
The supplied readme explicitly allows separate plugins requiring its master.

Acceptance needs marker types, troops/air support, command selection, transport
beacons, cancellation, native interaction restoration and save/reload persistence.
Test only in an isolated optional profile before offering it for normal play.

## Settlement direction requested by user

Keep Core, Wasteland Forts and Enclave integrations independently optional.
Bases may use placed guard/rally/landing markers for defenders and reinforcements.
Future regional hostility should use the base worldspace/location and local
factions: scouting, warning, escalation and specialized raiding groups as a base
becomes influential. Provide opt-in raids, configurable frequency/difficulty,
cooldowns and saved progression. Mojave and Capital Wasteland need distinct
territory/faction data. Do not infer arbitrary hostile factions from proximity
alone or spawn attackers into buildings, players, protected quest scenes or saves.
Raids and settlement integration are planned, not implemented or tested here.
