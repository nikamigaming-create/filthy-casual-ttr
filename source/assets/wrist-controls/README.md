# Filthy Casual wrist controls

Original procedural geometry and textures for this addon. No game meshes,
textures, lettering fonts or third-party asset libraries are included.

The approved curved cuff has a 7 x 5 cm housing, two 24 mm selector wells and
two 18 mm control wells. It fits the dorsal forearm with an integrated thin
cuff, side hardware and underside clasp. Pistol, supply cross, gear and A/M
symbols are physical inlay geometry. The olive/brass finish has restrained
edge wear and original DDS surface variation. Preview lighting is illustrative,
not in-game evidence. The neutral anatomical proxy appears only in preview
renders and the Blender project; it is absent from the runtime NIF files.

## Runtime files

Copy `meshes/` and `textures/` into the MO2 mod root. Load
`meshes\FilthyCasual\wrist-controls-auto.nif`. Both variants include both mode
branches; the manual file simply changes their default hidden flags.

- Root: `FC_WristControls`
- Selectors: `FC_Weapons`, `FC_Consumables`
- Mode branches: `FC_Reload_Auto`, `FC_Reload_Manual`
- Gear: `FC_Settings`
- Body and strap: `FC_Plate`
- Moving children: `FC_Weapons_Press`, `FC_Consumables_Press`,
  `FC_Reload_Auto_Press`, `FC_Reload_Manual_Press`, `FC_Settings_Press`

Each moving child is under the matching button group, with identity transform
at rest. Move only its local Z translation from 0 to -0.111986 game units for
1.6 mm maximum travel. The collar, well floor and fasteners remain stationary.
The broad contact faces are at root Z=0.48 cm for selectors and 0.46 cm for the
smaller controls; the contact normal is root +Z. Suggested activation depth is
1.2 mm. `attachment.json` is the authoritative numerical contract.

Toggle only bit 0 (APP_CULLED) of the mode branch flags. Show exactly one branch.
Amber A means automatic; ivory M on a dark cap means manual. The caller must
choose this from the actual native reload state, not a cached visual preference.

`attachment.json` records the axes, local centers and physical radii. One metre
is 69.99125 game units. X runs across the wrist, Y toward the elbow, Z outward
from the dorsal wrist.
The NIF root transform is identity; coordinates are already in game units.

## Rebuild and validation

1. Run Blender headless with `tools/build_wrist_cuff.py`.
2. Run Python 3.11 with `tools/export_wrist_nif.py` (PyFFI 2.2.3 and Pillow).

The generated intermediate `geometry.json` is intentionally ignored. The blend
file and PNG previews are authoring/review assets and are not runtime files.
The old `build_wrist_asset.py` and `filthy-casual-wrist.blend` describe the earlier
rejected plate; they are not the current source. `filthy-casual-cuff.blend` and
the four `cuff-*.png` views represent the approved design.
Export creates little-endian NIF 20.2.0.7, user version 11, Bethesda version 34,
with NiTriShape, NiMaterialProperty and BSShaderPPLightingProperty blocks.

Both NIFs passed independent readback with checks for indices, finite positions,
unit normals, texture coordinates, physical size, default mode visibility,
press-child routing, contact planes, travel, texture references and proxy
exclusion. The analytical custom normals used in the approved renders are
preserved in native geometry. Each file has 29 shapes and 20,712 triangles
including the hidden alternate mode; each is 2,040,748 bytes. Each shape owns
its own shader and material property objects; shared DDS paths are reused
without sharing native per-geometry renderer state. This identity separation
is checked again after NIF readback.
`validation.json` contains hashes and exact bounds.
Native runtime loading, lighting, wrist fit and touch behavior still require
integration verification; the Blender previews do not establish those results.

These original source and runtime assets use the repository's license.
