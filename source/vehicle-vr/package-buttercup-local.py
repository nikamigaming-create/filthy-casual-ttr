"""Pack only the private Buttercup overlay. No public release artifacts."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib

root = Path(__file__).resolve().parents[1]
src = root/'build/vehicle-vr/buttercup'
target = root/'outputs/FC-Buttercup-LOCAL.zip'
entries = {
    'Filthy Casual Buttercup.esp': src/'Filthy Casual Buttercup.esp',
    'NVSE/user_defined_functions/FCButtercupCall.txt': root/'vehicle-vr/FCButtercupCall.txt',
    'NVSE/Plugins/FilthyCasualVehicles.dll': root/'build/vehicle-vr/FilthyCasualVehicles.dll',
    'NVSE/Plugins/SeatedControls.dll': root/'build/SeatedControls.dll',
    'NVSE/Plugins/SeatedControls/SeatedInput.dll': root/'build/SeatedInput.dll',
    'NVSE/Plugins/FilthyFieldComfort.dll': root/'build/FilthyFieldComfort.dll',
    'NVSE/Plugins/FilthyCasualNativeSettings.dll': root/'build/eyebot/FilthyCasualNativeSettings.dll',
    'Meshes/FilthyCasual/flight-controls.nif':root/'build/flight-assets/meshes/FilthyCasual/flight-controls.nif',
    'docs/Buttercup.md': root/'docs/BUTTERCUP.md',
    'licenses/FilthyCasual-LICENSE.txt': root/'LICENSE',
}
skeleton = src/'Meshes/Creatures/FCButtercup/Skeleton.nif'
for file in [skeleton,*skeleton.parent.rglob('*.kf')]:
    entries[file.relative_to(src).as_posix()] = file
temp = target.with_suffix('.zip.tmp')
try:
    with ZipFile(temp,'w',ZIP_DEFLATED) as archive:
        for name, file in entries.items():
            archive.write(file,name)
        with ZipFile(root/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip') as base:
            archive.writestr('licenses/miniz-LICENSE.txt',base.read('GameInput/licenses/miniz-LICENSE.txt'))
    with ZipFile(temp) as archive:
        if archive.testzip() or any(archive.read(n)!=p.read_bytes() for n,p in entries.items()):
            raise ValueError('Overlay verification failed')
    temp.replace(target)
finally:
    temp.unlink(missing_ok=True)
print(target,hashlib.sha256(target.read_bytes()).hexdigest())
