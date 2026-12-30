"""Package the owner's fitted chassis as a separate optional MO2 override."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
folder = root / 'build/vehicle-vr/bike'
relative = Path('Meshes/Creatures/UmMotorcycleA')
names = ('Motorcycle.nif', 'Skeleton.nif', 'mtidle.kf', 'mtbackward.kf',
         'mtforward.kf', 'mtfastforward.kf', 'mtleft.kf')
target = root / 'outputs/FC-Motorcycle-LOCAL.zip'
temporary = target.with_suffix('.zip.tmp')
try:
    with ZipFile(temporary, 'x', ZIP_DEFLATED) as archive:
        for name in names:
            path = relative / name
            archive.write(folder / path, path.as_posix())
    with ZipFile(temporary) as archive:
        for name in names:
            path = relative / name
            data = archive.read(path.as_posix())
            if not data or data != (folder / path).read_bytes():
                raise ValueError(name)
    temporary.replace(target)
finally:
    temporary.unlink(missing_ok=True)
print(target)
