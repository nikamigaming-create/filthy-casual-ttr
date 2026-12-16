# Soft wrist beam - installed local candidate, 15 November 2026

The visible haze uses three crossed feathered ribbons in one native NiTriShape:
30 vertices, 48 two-sided triangles per beam angle, versus the original 512.
The Gaussian texture reaches transparent side edges and fades quadratically
along its length, with a gentle near-source fade. Visible haze is capped at 12m;
surface lighting retains the configured 35m maximum. The trial nested cone
shells were rejected for visible bands. No new rendering hooks or ABI offsets.

Isolated TTR 1.1.6 PID25160: same tunnel and wrist pose, both eyes, independent
side cameras, slow wrist sweep, save/reload and switching off. Pool stayed three,
lamp/beam rebound, zero active fill on off. CPU light update mean
90.189 us, max 336.5 us; excludes GPU cost.
12-second capture: 360 frames, zero repeats. Both-eye stills and half-second
motion samples reviewed. No hard cone bands seen in this final candidate.
Full-speed temporal and physical-headset performance remain unproven.
Native first-person head hiding is visible in the diagnostic spectator view;
no body/hand pose changes were made for this effect. Game closed, calibration restored.

Core SHA256 B2FD463F88CEF23DE9598A024EE6B37E7BE091C8157334F62D3B27B23701EB67
Beam NIF SHA256 D6C342CF51A31E1E442BA6FF896E8DE8063D614C5A1303040F243BAB19863562
Texture SHA256 EB891DD70A5C870366B73C28C73F2DE4C727C7FC0CC93441127AB3406F705717
22 local files installed/verified, all personal INIs preserved. Not published.
Current output: outputs/wrist-light-current.png, wrist-light-side.png,
wrist-light-distance.png and wrist-light-current-stereo.mp4.
