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

## VR recording

- Use this checkout's `xrsim/runtime.json` for simulator footage. It loads the
  shared compositor that resolves projection and quad poses from the same frame
  snapshot, including after recentering.
- For first-person showcases, capture the full composed right eye with
  `tests/record-eyes.py --eye right`. Keep that eye and framing through Wrist-Boy
  page changes. Pad for the delivery aspect ratio and keep stock-to-add-on
  handoffs continuous. Label independent camera shots as their own view.
  All gameplay recording entry points must use the current final-eye feed.
  If that feed is unavailable, fail the take. Game-window and desktop mirrors
  and raw projection images are for diagnostics only.
- For stereo QA, keep the stereo recording and review both eyes. For a physical
  headset point of view, record the headset session itself.

## User storage direction - 15 November 2026

This direction supersedes earlier requirements to archive historical local
screenshots, recordings, logs, test runs, or KEEP-marked proof. The user wants
greenfield development with source and a way to produce new builds/evidence.

- Preserve canonical source, Git history and uncommitted work, build/dependency
  and import recipes, unique authored assets, required owned inputs, personal
  settings/saves, and the project's current runnable build slots.
- Historical logs, screenshots, recordings, test-run snapshots, superseded
  generated exports and compiler intermediates are disposable. Do not create
  dated build copies or automatically pin/archive every test run.
- Bound each capture before starting. Inspect the necessary result, then delete
  generated scratch/media/logs in cleanup/finally paths, including failed runs.
  Keep raw test scratch below 1 GB and return it near zero after the task.
- Use fixed current output directories. Replace superseded output rather than
  accumulating versions. Retain extra evidence only when the user requests it.
- A retired capture/log is unavailable evidence. Reproduce it before making a
  new acceptance claim; stale document links are not proof that it still exists.
- Do not classify personal app/chat history, unique authored media, or saves as
  disposable project logs. Preserve unique source before retiring old checkouts
  and use the owning worktree tool when applicable.
