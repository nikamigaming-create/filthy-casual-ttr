# Install Filthy Casual TTR

Start with TTR already working in VR through Mod Organizer 2, including its
xNVSE, JIP LN NVSE and other upstream requirements. This addon does not install
the original games or TTR. [Overview](../README.md) Â· [Controls](CONTROLS-EDITOR.md).

## Supported base

This build targets upstream **TTR 1.1.7** and accepts only TTWVR.dll SHA-256:

```text
119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27
```

PE timestamp: `6AFA9B4F`. Unknown builds refuse integration. Check the DLL from
the enabled base mod, rather than an unrelated copy outside MO2:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath 'C:\path\to\TTWVR.dll'
```

The prior TTR 1.1.2 host needs [Filthy Casuals beta 1](https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/v1.8.0-beta.1). Do not mix core/Vehicle binaries from different compatibility releases.

## Install or update

1. In MO2, install the **Filthy Casual TTR ZIP** as one mod and enable it below TTR and any [optional vehicle dependencies](../vehicle-vr/INSTALL.md).
2. If updating, keep your personal INIs and controller profiles. Leave one Filthy core enabled. Keep `Filthy Casual Reload Parts.esp` enabled if an existing save uses it.
3. Launch your usual TTR entry. Open **FILTHY → Features** on either Pip-Boy screen and enable the features you want.

## Files that must remain together

```text
NVSE/Plugins/SeatedControls.dll
NVSE/Plugins/SeatedControls.ini
NVSE/Plugins/SeatedControls/SeatedInput.dll
NVSE/Plugins/SeatedControls/SeatedInput.json
NVSE/Plugins/SeatedControls/Controls/
meshes/FilthyCasual/tutorial.nif
textures/FilthyCasual/Tutorial/
meshes/FilthyCasual/wrist-beam.nif
textures/FilthyCasual/lamp-*.dds
tools/controls-editor.html
```

The Controls directory includes the licensed Quest models and textures and
original RobCo artwork. Install the complete archive. Documentation, licenses
and a per-file SHA-256 manifest are included. No original game/TTR files, test
runtime, personal save or machine-specific launcher is included.

## First use

**Playing seated? Calibrate with TTR's zombie pose first.** Keep your character
on foot and sit where you'll play. Reach both arms straight forward at shoulder
height and hold both triggers until TTR calibrates.

With **Seated Height** enabled, open **Filthy** on your Pip-Boy or Wrist-Boy.
Select **Seated height**, highlight **Height adjustment**, then move the right
stick left or right. Press **B** to back out. Changes save automatically.

Adjust again from the driver's seat of a car and from the pilot seat of the
Vertibird. Each seat context has its own saved height. The on-foot, car and
Vertibird heights are restored automatically when you switch contexts or restart.

Open **Settings → Hands and walking → Movement zones** to tune the left stick.
Turn Movement zones on, then adjust **Walk starts at**, **Run starts at**, and
**Sprint starts at**. Enable Sprint in Feature Selection to use the sprint zone.

Hold the opposite separate thumbrest and double-tap the right thumbrest for
weapons or left for consumables. Touch a preview; it goes to the right hand.
The center cap clears the hand. B closes. A deliberate right-grip squeeze returns
holding behavior to TTR. Stimpaks use native trigger plus body stab. Ordinary food
in sticky mode can be brought to the mouth; A/X stows it without eating.

Click the left stick for TTR’s native Wait. On the full Pip-Boy, point at **FILTHY** and press the right trigger. Use the **Filthy** tab for reload,
the weapon tutorial, feature selection and Controller mapping. On the worn
Wrist-Boy, hold the right trigger and squeeze the right grip to advance categories. Inside FILTHY, squeeze the right grip by itself to change pages. On the full Pip-Boy, hold the right trigger with right or left grip to change category. [Device controls](NATIVE-SETTINGS.md).

Profiles are separate from game saves:
`%LOCALAPPDATA%\FilthyCasualTTR\Controls\profile-1.fcp` through `profile-8.fcp`.
The folder also contains `catalog.json` for offline editing. [Full instructions](CONTROLS-EDITOR.md).

Graphics, DLSS, Link/Air Link and texture settings are separate from this addon.
The installer does not alter them. [Validation](VALIDATION.md).

## Bottle effects

This local update includes `Filthy Casual Glass.esp` and original glass textures.
Enable that plugin alongside Filthy Casual TTR. It adds only a texture-set record
and depends on FalloutNV.esm; no third-party game assets are bundled.
Existing INI preferences are retained during the local upgrade. Gentle impacts
leave tracked empties intact. Hard collisions shatter them with native sound,
particles and a timed glass decal. This release candidate includes the glass plugin and textures.

## Sprint and wrist light

Both are included in the core archive. See [settings and test steps](SPRINT-WRIST-LIGHT.md).
Keep your existing INI when updating; missing keys use defaults. Do not overwrite
your saved preferences with the archive defaults just to add these features.

