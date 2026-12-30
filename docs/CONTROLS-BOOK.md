# Kupo's Controls

The illustrated edition below accompanies the 1.1.7 suite. For TTR 1.2,
use the [current controls and book correction list](TTR-CONTROLS-CURRENT.md).

The book is an optional weapon-class inventory item with twelve illustrated
pages, plus matching illustrated front and back covers, a spine and page edges.
The back cover credits By astr0h. Its native control reference follows the instructions supplied by
KUPOkinz. The final page identifies optional Filthy Casuals controls.

Enable **Kupo's controls book** on the RobCo feature screen and save. Leave
`Filthy Casual Controls Book.esp` enabled in MO2. One copy is granted per
character when the feature is enabled. Disabling it does not delete your book.

Select **Kupo's Controls** under Weapons, through a weapon hotkey, or from the
weapon wheel if that feature is enabled. Selection starts in your left hand.
After a squeeze hands control back to TTR, native holster/draw can use either
hand. The reader follows that hand rather than forcing the book back left.

| Input while reading | Action |
| --- | --- |
| Right trigger | Next spread |
| Left trigger | Previous spread |
| Right stick left/right | Previous/next spread |
| B | Put away |
| Squeeze the carrying Grip | Resume native weapon handling; no inventory drop |
| Hold carrying Grip + A/X on that hand | Close the book and transfer it to a native physical grab |
| Release carrying Grip after the physical transfer | Set down/drop the physical book |

Release each trigger between turns. After the physical transfer, normal TTR
grabbing and release own the item. Grip picks it up again; the native Take action
(X in the left hand, A in the right) returns it to inventory. Select and draw it again to read.
Page controls only apply while the reader is open.

The matching 13-page PDF (12 guide pages plus the back cover) is `docs/Kupos-Controls.pdf` in the archive. Book art, mesh,
collision and item record are included. No extracted game assets are included.

The book option is independent of controller remapping and finger gestures.
Pool, Workshop and Command remain unavailable in this candidate.

The game model uses corrected outward normals and a lower paper albedo for daylight readability. The illustrated PDF keeps the original artwork colours.
# Pip-Boy inventory picture

The weapon entry references New Vegas's built-in Wasteland Survival Guide icon.
The earlier missing ICON field caused the Pip-Boy's "File not found" placeholder.
The image remains in the player's game archive; it is not redistributed. This
does not change the physical book's cover, pages, form ID or saved inventory.


## Find copies in the world

With the book option enabled, one copy is available at each of these locations:

- Goodsprings General Store: the small round table.
- Doc Mitchell's house: the coffee table in the couch/interview room.
- Vault 101: the desk in the player's bedroom, near the Escape starting bed.
- Moira's Craterside Supply in Megaton: the ground-floor table near her service area.

These are ordinary persistent references in the book ESP, owned by the player
so taking one is not theft. They enable once per character, never refill after
taking one, and use normal pickup and save behavior. Existing inventory copies
are preserved. Disabling the reading feature does not delete a collected book.
The book ESP now requires FalloutNV.esm and Fallout3.esm from the normal TTW setup.

The placement ESP forwards the four parent cells from the TTW masters without changing their settings. Mods that also edit those cells may need a conflict patch to preserve their interior lighting/ownership changes.
