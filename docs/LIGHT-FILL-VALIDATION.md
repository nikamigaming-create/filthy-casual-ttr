# Wider wrist light - current local candidate, 15 November 2026

TTR 1.1.6 only. Built core SHA256: 9CBDB03C07F4E77BAC85F5A0A57BB9B5339AFFD634B66C64CFA7525BF1CB5FAD.
Four ray contacts total, three fixed additional native point lights, no per-frame
light allocation, maximum range 35 metres, smooth distance attenuation.
Original wrist/cord assets and controls retained, including both-grip Wait.

Isolated final-eye simulator check PID29012: cave comparisons at three wrist
pitches, yaw sweeps, save/reload, and off passed. The pool remained three objects.
Measured lighting-update CPU mean 77.416 us,
maximum 461.8 us. This excludes GPU cost and full hand
publication. The 18-second stereo capture contains 540 frames, no repeated frames.
Both eyes and one-second samples across the sweep inspected. Full-speed temporal
and physical-headset comfort/performance acceptance remain unproven.
The game was closed by the isolated runner and shared calibration restored.

This is contact-based point-light fill, not shadow-mapped projected lighting;
thin-wall light leakage remains possible. Native ABI prologues are checked before
allocation; unsupported builds keep the existing central light. No game records,
save hooks, third-party code, or game assets are added. Public RC1 is unchanged.

