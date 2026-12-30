# Bighorner equipment

Optional content for Filthy Casuals Riding. Requires Fallout: New Vegas, a working
TTR installation and the Filthy Casuals vehicle/riding plugin. The content ESP
has only FalloutNV.esm as its master. No car, Vertibird or pool plugin is needed
for these five inventory items.

| Item | Base caps | Weight | Protection |
| --- | ---: | ---: | --- |
| Saddle | 250 | 6 | Keeps the ridden Bighorner parked after dismount |
| Leather armor | 500 | 8 | +3 DT |
| Metal armor | 1,000 | 14 | +6 DT |
| Power armor | 2,000 | 22 | +10 DT |
| Saddlebags | 350 | 4 | Native persistent inventory access |

Buy equipment from Chet. Native barter modifies the base prices. One of each is
stocked when absent, no more than once per three game days. On your next valid
two-grip mount, carried equipment transfers to that animal. The highest carried
armor upgrade is selected. Saddle, armor and bags are independent inventory items;
the armor does not contain a saddle mesh. Each armor includes torso, croup, chest,
neck, lower-leg, brow, cheek and curved horn protection, following nine native bones.

With saddlebags fitted, bring an empty hand near either bag and press its normal
A/X activate input. This uses the existing remapping path and opens the normal
game inventory. Stored items and fitted equipment remain in the animal inventory
through saves. Taking equipment back removes that part; lower armor remaining in
the inventory becomes active. The largest armor bonus applies once, never stacks.
If you remove the bags, re-fit them on a subsequent mount to reopen cargo access.

Turning Riding off removes our visible attachments and our DT contribution and
releases only a restraint owned by this mod. Purchased gear and cargo are retained.
Saddles preserve the existing parking behavior. Wild unsaddled riding and Deathclaw
rules remain unchanged. Power armor is protective equipment, not a new powered
movement or fuel mechanic.

## Assets and build

Meshes are authored locally. Armor NIFs reference the game's existing leather,
metal and power-armor texture paths. Retail meshes, textures and animations are
not included. The private owned Bighorner mesh/skeleton are fitting references.
Run tools/prepare-bighorner-armor-reference.py, Blender background with
tools/build-bighorner-models.py, then tools/build-bighorner-tack.py and
vehicle-vr/build.cmd. Authored saddle texture provenance is in
assets/bighorner-tack/materials/source and LICENSE.txt.

## Validation

Native runtime fixtures: bighorner-tack-qa.ps1, tack-modular-qa.ps1,
tack-disabled-qa.ps1. Visual movement and physical-headset results must be
reported separately from model counts or compilation. Blender renders are
model previews using game textures, not screenshots of the running game.
