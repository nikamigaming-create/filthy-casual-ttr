from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


repo = Path(__file__).resolve().parents[1]
default_output = repo / 'outputs' / 'Filthy-Flashlight-TTR-1.2.zip'
parser = ArgumentParser(description='Package the wrist light for TTR 1.2, 1.1.9 and 1.1.8')
parser.add_argument('--output', type=Path, default=default_output)
output = parser.parse_args().output
files = {
    'NVSE/Plugins/SeatedControls.dll': 'build/SeatedControls.dll',
    'meshes/FilthyCasual/wrist-beam.nif': 'build/wrist-light-assets/meshes/FilthyCasual/wrist-beam.nif',
    'textures/FilthyCasual/wrist-beam.dds': 'build/wrist-light-assets/textures/FilthyCasual/wrist-beam.dds',
    'README.md': 'docs/TTR118-WRIST.md',
    'LICENSE': 'LICENSE',
}
for material in ('lamp-olive', 'lamp-steel', 'lamp-rubber', 'lamp-lens', 'lamp-flat_n'):
    destination = f'textures/FilthyCasual/{material}.dds'
    files[destination] = f'build/wrist-light-assets/{destination}'
settings = '''[WristLight]
Enabled=1
GloveMount=1
Brightness=1.3
RangeMetres=15
BeamDegrees=32
Red=1.0
Green=0.93
Blue=0.78
'''
features = '''[Setup]
Version=1

[Features]
WristLight=1
'''

output.parent.mkdir(exist_ok=True)
temporary = output.with_suffix('.tmp')
try:
    with ZipFile(temporary, 'w', ZIP_DEFLATED) as archive:
        for destination, source in files.items():
            archive.write(repo / source, destination)
        archive.writestr('NVSE/Plugins/SeatedControls.ini', settings)
        archive.writestr('NVSE/Plugins/SeatedControls.ini.features.ini', features)
    temporary.replace(output)
finally:
    temporary.unlink(missing_ok=True)
print(output)
