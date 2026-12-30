# Filthy Flashlight for TTR 1.2

Install the ZIP once as a mod in your usual MO2 profile. Enable it after
TTR. Start the game, hold the left trigger near the Wrist-Boy to toggle the lamp,
and aim with your left hand. The lamp attaches to the left knuckles and
the cord plugs into the Wrist-Boy.

On TTR 1.2, open **Pause → VR Settings → Ray Tracing**, change **On** or
**Off**, then back out to gameplay. You can leave the flashlight on while
you switch. One profile and one copy of Filthy Flashlight cover both settings.
The knuckle lamp casts its direct surface shadow from one wrist map in
both modes. TTR still supplies the surrounding scene lighting. Moving hands, solid objects and
alpha-masked vegetation can interrupt the beam. The shaft fades toward
the edge, stops at foreground surfaces and fades over an already bright
spot. Both eyes share one 512 × 512
shadow map per wrist update.

The add-on prepares its shaders and shadow target before the first toggle.
If TTR requests RT but its traced composite is unavailable, the wrist lamp
uses the raster projector until TTR resumes traced rendering.

To try the shadows, aim at a nearby wall and pass your open right hand
sideways through the beam. Give the hand some space from the lamp so the
fingers cover only part of the spot. For foliage, shine across a swaying
plant onto the ground behind it. The visible leaves should cast shadows
throughout the sway. The transparent corners around them should stay clear.
The ground-grass shadow mask clamps at the texture edge to keep a detached
pair of triangular shadows from appearing above the swaying tips.

## Compatibility

Use an original TTR release with xNVSE and JIP LN NVSE. The add-on checks
`TTWVR.dll` against these SHA-256 hashes before applying renderer changes.

| TTR | `TTWVR.dll` SHA-256 |
| --- | --- |
| 1.2 | `31625212D1D9E9A70F427D18435BDC1CF38B7F7C6C5079795F9B21B3FDFC6950` |
| 1.1.9 | `1CFFC5D2387D9745CFB5FD52512071BB5B58533E39BE7D79CA3A5813D876624D` |
| 1.1.8 | `34A4E692927E331E317BE993E5A73C17695634A5442E7F85BD9B3CE547C7FF0D` |

If another Filthy Casuals mod supplies data needed by a save, keep that
mod installed and let Filthy Flashlight win the `SeatedControls.dll`, lamp INI
and wrist asset conflicts. This package provides the flashlight feature.
The 1.2 simulator fixtures use official Medium LOD. The headset-profile
fixture requests 130% resolution and 60% Fov Render. The no-helper fixture
exercises the flashlight with upscaling unavailable.

`NVSE/Plugins/SeatedControls.ini` controls brightness, reach and RGB tint.
`BeamDegrees` sets the full beam angle. The default is a 32° warm-white
beam with a soft edge. On 1.1.8 and 1.1.9 with RT off, TTR supplies the stock light.

The 1.1.9 preview restores visible gameplay and the focused lamp in both
simulator eyes. Ray tracing startup still leaves a black border in the final
eye images. The physical headset and the other Filthy Casuals native features
are pending.

[TTR 1.2 release](https://discord.com/channels/1570233209462194208/1570238629832564858/1577439471266300037) ·
[TTR 1.1.9 release](https://discord.com/channels/1570233209462194208/1570238629832564858/1576740016250429520) ·
[TTR 1.1.8 release](https://discord.com/channels/1570233209462194208/1570238629832564858/1575362194080661514)
