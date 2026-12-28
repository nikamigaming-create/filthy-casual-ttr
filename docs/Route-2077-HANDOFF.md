# Filthy Casuals: Route 2077

The diner sign presents VR first and Pancake (flat screen) second. The roadside clues are Easter eggs. Publish verified campaign support separately.
*One country. Many stories. One wasteland.*  
**VR requires TTW + TTRVR • Pancake requires TTW**

TTW means Tale of Two Wastelands.

Proposed product and engineering handoff • 25 December 2026 • pre-release

## What players would install

Route 2077 should have its own download, installer, version and support page. Credit Filthy Casuals on the cover. Keep the Filthy Casuals suite optional. Use Route 2077 VR for the optional TTRVR integration. The current checkout calls the VR dependency TTWVR 1.3.1. Confirm the supported build by hash before mapping the public TTRVR label to an installer check. Keep existing plugin filenames and FormIDs stable for saves. Check migration before changing any internal IDs.

| Selection | Purpose | Dependency to verify |
| --- | --- | --- |
| Route 2077 Core | The Waste, on-foot travel, shared scripts, standard menus and maps | Working TTW installation including YUPTTW, xNVSE and the plugins required by the scripts |
| Fallout or Fallout 2 | Independent campaigns, each with a generated ESP and BSAs | Core and the player's corresponding original game |
| Route 2077 VR | Wrist UI, tracked controls and physical interactions | Core and a verified TTRVR build |
| Optional integrations | Vehicles and extra Filthy Casuals features | Detect each provider independently |
| Tactics | Future module | Wait for a tested mission export and a separate gameplay assessment |

These are targets. The current builds are development outputs. The road ESP declares 18 masters including TTW and YUPTTW. Both classic ESPs add FCTheWaste.esp. A master list cannot reveal every script or DLL dependency. The current builder reads a private MO2 profile. Replace machine-specific paths with a selected installation and validated load order before shipping.

## Request for the OpenNV team

Please implement a versioned, headless export from the same data readers and authored definitions used by OpenNV. Keep Godot's live path intact. Commit the exporter, schema, test fixtures and build instructions in OpenNV. Recover the existing ClassicLandExport work without discarding uncommitted inputs. Export from one explicit revision and record the revisions of any external dependencies. Expose a command for one module as well as a full export, and a machine-readable validation report.

1. Give each entry a stable identity, source game, provenance, dependencies, content hash and schema version. Preserve distinctions between characters sharing a script using map and instance identity. Reconcile the old 19-person cast with the new 493 rows, including Kenji. Bump incompatible schemas. A revision mismatch must stop the build before replacing any working files.
2. Export geometry and scene hierarchy with local transforms, units, handedness, normals, UVs, vertex colors, material slots, collision, skeletons and binds where present. Document coordinates per asset type. Keep rigid moving parts separate.
3. Resolve material assignments after C# selects finishes and source pictures. Supply the recipe and a local bake of base color, tangent-space normal, roughness, metallic, opacity and emission where used. Identify color spaces, channel packing, UV transforms, alpha mode and vertex-color semantics. Exclude scene lighting. Provide a neutral-light reference and identify effects that cannot be baked. Preserve the original procedural inputs for future improvements.
4. Export weapons with their item and ammo identities, attachment points, moving node names, pivots, axes, travel and event timing. Include default values supplied by C#. Document gameplay rules separately from controller poses. Provide equivalent information for actors, creatures, clothing and gear.
5. Extend the land export to placements, interiors, portals, walkable surfaces and encounters. Include dialogue conditions, quest state changes and persistent identifiers. Export film triggers, camera and actor tracks, event times, skip behavior and source references. Report any logic that still exists only in C#.
6. Keep authored inputs distinct from player-owned data and derivatives. Generate owned-data exports only on the player's machine. Publish tools and permitted resources. Never put retail files, derived archives or saves in the distribution.

Start with Gizmo's desk, the assault rifle and a Junktown visit. Include one conversation, a shared-script character pair and one triggered cinematic transition. Hand over a manifest, reproducible command, expected counts, reference checks and explicit omissions. Validate a clean checkout with no access to auxiliary worktrees. Extend to Fallout 2 and then a Tactics mission independently.

## Route 2077 implementation and acceptance

The local builder consumes the manifest once per changed input. It can invoke a packaged C# helper without running Godot during gameplay. Convert models to New Vegas NIFs, map baked channels to supported DDS texture slots and shader flags, and verify gloss and alpha under game lighting. Compile records into plugins and emit required xNVSE scripts. Pack assets into BSA 104 archives. Keep scripts and plugin records in their required locations. Native game code remains responsible for live state, combat, travel, saves and playback.

The existing desk converter in `wastes/classic/desk.py` is a starting point. It paints its own textures. Do not assume that its finish matches OpenNV. In the inspected OpenNV checkout all 57 gun recipes matched named GLB parts across 48 material names. None contained embedded images or animation clips. See `ClassicMatchedProps.cs`, `weapon-surface.gdshader`, `WorkedGun.cs` and `classic-gun-handling-v1.json`.

| Gate | Evidence needed before claiming support |
| --- | --- |
| Clean build | Two builds from the same inputs agree. Missing or changed sources fail with the affected IDs. Verify archive names, contents, master order, script dependencies and stable FormIDs. |
| Flat first | Isolated TTW QA profile with no TTRVR, OpenXR layer or Filthy Casuals suite. Test core alone, each world alone with core, then both. Check on-foot return, map, inventory, conversation, quest, trade, weapon use, film skip, save, cold restart and reload with keyboard/mouse and controller. |
| Packaged game | Disable loose development meshes and textures. Confirm model, material, face, voice and lip resolution from archives. Compare the rifle and desk under matched lighting. Check memory use and missing-provider behavior. |
| VR | Use the same campaign content with TTRVR and the optional adapter. Verify simulator controls and both composed eyes, then physical headset separately. |
| Release | Test clean install, update, uninstall and rollback while preserving saves. Scan the public installer for owned assets and generated derivatives. List exact tested dependencies and unfinished modules. |

Keep the campaign build separate from the Filthy Casuals installer. No global OpenXR changes. No flat-screen, headset or cross-mode save compatibility claim until separately verified.
