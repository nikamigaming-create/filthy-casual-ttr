# Pool native equipment work

User acceptance: several accessible cues, chalk, rack and balls; no theft required;
native gravity glove pickup, carry, drop/throw and re-pickup; playable against Sunny;
actual human-looking demonstration, with the optional seated addon or standalone.

Observed causes (read-only review): FC_PoolInput blanket input capture;
ACTI gameplay ball/cue models lack collision; vanilla saloon equipment inherits
Trudy's ownership. Current automatic two-grip cue is not a native picked-up cue.

Implementation requirements:
- Separate player-owned equipment references, not blanket cell ownership edits.
- Only B exit and an actively owned placement action may consume controls.
- Genuine MISC bodies, sphere/capsule/open-rack collision, original chalk asset.
- Native grabbedItem/grabbedHand are available via the exact1.1 build adapter;
  simultaneous items need both verified native grab paths.
- Derive cue tip from its real held root. Never release native ownership just
  to substitute another cue visual. Respect the actual support-hand contact.
- Explicit ball ownership: table-driven, native-held, free-world. Suppress the
  table writer while held; pause match progression while manipulating, then
  reconcile release or off-table outcome. Avoid two transform writers.
- Exclude addon equipment from upstream ClearTable. Preserve original rules.
- Keep runtime and generated setup templates/recipe hashes in agreement. No
  upstream meshes or completed upstream-derived scripts in release archives.

Verified vanilla bases: PoolCue00004346, Triangle0002C5F6, cueball0002B41F,
numbered balls0002B415/417/419/41B/41D. No chalk base found. Existing saloon refs
00107D75/76–7A inherit cell00106185 owner00104C6C.

Room/rack equipment is installed (see docs/STATUS.md). Equipped-cue inventory, paired grip, and wheel coexistence are in the current candidate; the latest acceptance and installation evidence is recorded in STATUS.md.
