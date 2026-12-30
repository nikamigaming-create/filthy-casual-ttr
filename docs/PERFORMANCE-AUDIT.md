See the [RC20 TTR framework audit](FRAMEWORK-AUDIT.md) for the current runtime boundaries and migration findings.

# RC19 menu and recorder audit

| Domain | Implementation |
| --- | --- |
| Book, reload carriers, glass and optional world objects | Fallout plugin records and native assets |
| Item-use events and recorder camera | NVSE scripts and native game commands |
| Device pages | XML injected into TTR's existing Pip-Boy menu and textures drawn on its existing Wrist-Boy screen |
| Category selection | An exact-build adapter for TTR's fixed three-category dispatcher. FILTHY has its own selection state and owns input until the category changes. |
| Tracking, interaction and flashlight projection | Narrow runtime adapters for operations that need OpenXR, the scene graph or the renderer |

Tab transitions do constant work over the three stock categories. The new
input checks use atomic state and allocate no memory. Recorder camera scripts
compile once and are called only for a snapshot, requested preview, or exported
frame. The camera and its game commands now live together in
`eyebot/recorder_camera.hpp`.

The core and vehicle entry points still contain multiple gameplay domains.
They were reviewed for integration boundaries. Their feature code was not
reorganized in this candidate.

# Performance and toggle audit, 15 November 2026

This audit does not certify every interaction, every controller or 90 Hz.

## Verified feature controls

All 23 feature choices passed individually in the native game, including refusal
of the three unavailable choices. Unit coverage includes every pair of toggle
changes, fresh defaults, missing modules, persistence and failed-write handling.
Vehicle choices are persisted for the next game launch; the current vehicle
session does not unload its DLL when a checkbox changes.

Disabled bottle polling, dialogue speaker lookup and mouth mesh work now skip
their expensive paths. Event enable state is synchronized on feature changes
and after loading. Native drink consumption still produces exactly one matching
empty when enabled after reload, and none when disabled.

## Core idle cost

Measured in isolated PID7940 at a stationary exterior location, 8 seconds each.
Includes core MainLoop work after the test mailbox; excludes pose callbacks,
rendering, input-layer rendering, vehicle DLL and native game cost.

| Configuration | Samples | Mean ms | 95th percentile ms | Maximum ms |
| --- | ---: | ---: | ---: | ---: |
| Optional core features off |489|0.0239941|0.0281|0.0686|
| Available features enabled, idle |490|0.0530327|0.0632|0.1241|

These are idle measurements. They do not cover active book paging, wheel mesh
creation, many simultaneous impacts, driving or flight. No claim of whole-mod
90 Hz performance follows from these numbers.

## CPU complexity and allocation

Scene traversal is bounded to 30,000 nodes, depth 48, 2,000 batches, 1 million triangles
and 1.5 million submitted vertices. Visitation uses a fixed 65,536-slot generation
hash set rather than allocating an unordered_set node for every visited object
on every frame. Membership is expected constant time; worst-case collision
probing is bounded. This is not a claim that every algorithm is strict O(n).

Immutable mesh CPU cache is capped at 96 MiB and 2,048 entries. Static vertex/index
buffers are uploaded once and retained. Skinned geometry still needs current
pose deformation and transient vectors; the renderer is not allocation-free.
The vertex budget bounds snapshot geometry and rejects excess work.

The renderer uses no GPU readback stalls or forced query flush. Sun/lamp maps
are shared between eyes, but each eye retains its own receiver reconstruction.
Volume integration is 24 samples at half resolution. Two blended sun maps are 2048 squared;
lamp maps 512 squared. Unused light maps are not created and are released when
their light goes inactive. Volumetric targets release when volumetrics turn off.
Both effects off releases all owned render resources and the static mesh cache.
With no active sun or lamp, scene traversal is skipped.

Timing queries run only in the private diagnostic environment. No diagnostic
sample vector or per-frame file output is active in normal play.

## Scope and remaining work

Keep rendering, native scene offsets, settings and test diagnostics in separate
small units. No new service framework or speculative abstraction was added.
The compiler shadowed-variable warnings in feature page navigation were removed.
An interrupted GPU mesh upload no longer counts as successfully uploaded.

Pool, Workshop and Command remain unavailable. Full cabin integration, all-fleet
glazing, companion cabin and multiplayer seats are still incomplete. Unsupported
foliage/grass caster layouts remain skipped. A release description must keep
those limitations visible rather than imply they are complete.

Optimized lighting regression PID34724 passed all four combinations, resource release, shadow-only without a volume target, interior sun rejection and zero scene traversal when no sun/lamp is active. Mean GPU 1.18049 ms per hook, max 8.19302 ms; mean CPU 0.878352 ms, max 16.5341 ms. These counters include cold uploads and transitions and are not a full-frame guarantee. Fence temporal stability is being checked separately after a user report.

The wider coverage now gathers casters within 22,000 units. Near/far map extents
are independent of head yaw. Latest timing and full-turn acceptance are recorded
in STATUS.md; older single-map timings above are not the wider-map cost.

## Current lighting candidate measurements

Sun coverage and Gaussian filtering: 1.13 ms mean GPU per hook in the final
fence fixture. Indoor point lights: 1.49 ms in the general store and 1.66 ms
in the initial saloon check; 2.11 ms in the later bar/corridor walk. These are hook costs, not whole-frame timings or
a 90 Hz guarantee. Sun cascades reuse their multisample raster allocation,
saving 192 MiB relative to the first repair. Indoor atlas pairs add 24 MiB.
Volume resolution is capped at 640 per axis with 24 depth samples.

## TTR 1.2 RT multi-DLL MainLoop measurements, 12 December 2026

Measured in isolated TTR 1.2 RT simulator runs (tests/ttr120-field-batch.ps1) with active gameplay, wrist flashlight RT composite, flat Pip-Boy/Wrist-Boy UI, Eyebot recorder, and Roadster driving:

- SeatedControls.dll TTR 1.2 MainLoop (1,093 samples): **mean 0.012 ms**, **p95 0.0147 ms**, **max 0.0756 ms**.
- FilthyCasualNativeSettings.dll + Eyebot MainLoop (7,000 samples, after FilthyWristHardware::needsUpdate idle optimization): **p95 0.038 ms**, **mean 0.208 ms** (mean includes offline MP4 export renderTake frames; max 66.8 ms occurs only during offline MP4 export). Live 24 Hz Eyebot pose sampling (61 samples): **max 0.065 ms**.
- These are CPU MainLoop timings on TTR 1.2 RT, not a whole-game 90 Hz GPU guarantee.
