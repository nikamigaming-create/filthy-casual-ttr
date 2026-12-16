# TTR 1.2 development checkpoint

The [headset session](HEADSET-CANDIDATE.md) uses a separately staged local profile. The public downloads remain the standalone flashlight for TTR 1.2 and RC24 for TTR 1.1.7. Do not install a development source archive in MO2.

## Release order

1. **Comfort and device menus.** Test seated height, grip and movement thresholds, then confirm wrist and paused settings match after reload and restart. Include only the shared components these controls require. Keep the standalone lamp available separately.
2. **Selection wheels.** Check paging, cancel, selection, return and inventory counts with both hands. Verify the optional markers in both eyes. Test the reader and hand poses independently before bundling them.
3. **Ground travel preview.** Start with the Roadster. Verify reach, sustained turns, braking, recentering and exit in both steering modes. Make the external dependency explicit.
4. **Keep experimental features separate.** Leave expanded vehicle and creature support, multiplayer, pool, building, recording, crafting, glass, physical interactions and the Wastes prototype out of the first package.

For each increment, build a minimal installer and test its exact files on an isolated profile. Check clean installation, upgrade, disable, save and reload, and regular exits through both menus. Compare repeated exits against the same base without the add-on. Investigate crashes before promotion. Require physical headset checks for readability, latency, reach and comfort. Recheck every included option on the final package.

## Building from source

Run the following from the source root on Windows with Visual Studio C++ x86 build tools.

```bat
build.cmd
xrsim\build.cmd
vehicle-vr\build.cmd
eyebot\build.cmd
pool-vr\build.cmd
enclave-vr\build.cmd
settlement-vr\build.cmd
```

These commands compiled from a clean Git export on December 15. This checks compilation only. Local test launchers assume prepared MO2 profiles, owned game data, dependencies and machine-specific paths. Generated meshes, textures, builds, captures and saves are excluded. To rebuild book art, supply Bangers-Regular.ttf and Kalam-Bold.ttf in assets/controls-book/fonts under the included OFL notices. See [the control guide](TTR-CONTROLS-CURRENT.md) and [test procedure](TEST-CURRENT.md).
