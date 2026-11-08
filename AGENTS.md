# Project instructions

- Work in this canonical checkout. Preserve user saves, source, and Git history.
- Read `docs/STATUS.md` before resuming. A successful build is not runtime or
  physical-headset acceptance. Do not reuse 1.0 captures as evidence for 1.1.
- Keep original-game offsets in the adapter headers. Verify the exact TTWVR hash
  and calling convention before changing an adapter; refuse unknown builds.
- Use the isolated MO2 QA profile for fixture generation. Do not change global
  OpenXR runtime settings. Use native game commands and XR runtime controls for
  gameplay proof, not OS input/focus automation.
- Build with `build.cmd`; use `xrsim/build.cmd` for the test runtime. Both are x86.
- Keep scratch/captures bounded below 5 GB in ignored fixed directories. Keep
  current release artifacts in `outputs/`; no game assets or downloaded binaries
  in Git. Preserve third-party license notices.
- Update status, build compatibility evidence, and controls documentation when
  behavior changes. Keep commits focused and distinguish WIP from verified work.
