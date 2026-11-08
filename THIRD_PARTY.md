# Third-party code

## OpenXR

The headers in `third_party/openxr/include/openxr` are the complete OpenXR 1.1.60
header set from the existing local SDK checkout, identified by the source archive
as `KhronosGroup-OpenXR-SDK-4ce2937`. Both addon and simulator use this same set.
Copyright and SPDX notices are retained (Apache-2.0 OR MIT), with license texts
in `third_party/openxr/LICENSES`.
Upstream: https://github.com/KhronosGroup/OpenXR-SDK/tree/release-1.1.60

## bvr-xrsim32

`xrsim` is a locally modified import from
https://github.com/VR-Stereo-Hub/bioshock-trilogy-vr/tree/main/src/tools/xrsim
under the retained `xrsim/LICENSE`. The exact upstream commit was not recorded
during initial setup. Local changes include per-hand actions, quad/view matrix
layout, and capture diagnostics. The first Git checkpoint preserves this state.

Fallout: New Vegas, TTW, TTWVR, xNVSE, and JIP LN NVSE are external runtime
dependencies. Their binaries and game content are not included in this repository.
