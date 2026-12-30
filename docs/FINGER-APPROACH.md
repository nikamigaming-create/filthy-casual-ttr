# Finger gestures near weapons

With Finger gestures enabled, the free hand keeps its controller-driven thumb,
index and remaining fingers through the outer 75% of TTR's approach interval.
The final quarter smoothly blends into the native interaction pose. This uses
the existing per-hand approach weight, not a sphere around the whole gun.

The native contact endpoint and pickup distances are unchanged. Once the hand
actually grips a weapon, supports it, operates a part or holds an item, TTR owns
that pose. Release the grip to return to free gestures. Disabling Finger gestures
leaves native posing in control. No held item, wrist or arm transform is moved.

Implementation: TTR 1.1.6 SHA-256
503266C4F4C2350B357C8C15021D8BDE28973254745D9302B8E3CFDE66489A27.
The guarded pose call supplies a smoothstep approach weight. The additive fade
maps [0, smoothstep(0.25)] to [0, 1] with another smoothstep and clamps beyond it.
Both native endpoints remain exact. All free fingers receive physical squeeze;
the native per-hand ownership checks run before any additive bone edit.

Validation: tests/run-finger-unit.cmd checks endpoints, monotonicity, continuity
near endpoints, invalid values and the fully free outer interval.
tests/finger-late-approach.ps1 sweeps a free hand toward the held pistol, captures
both eye views and checks free gestures, contact and release. Physical headset
feel and other weapon-specific contact poses still require user confirmation.
