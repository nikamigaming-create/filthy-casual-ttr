"""Flatten the Flashlight choice of the current Core ZIP for MO2."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from fc_fomod import CONFIG, file_map, require, resolve_files, simulate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
CORE = OUT / 'Filthy Casuals TTWVR 1.3.1 - Core.zip'
MANIFEST = OUT / 'FC-Core-1.3.1/Manifest.json'
TARGET = OUT / 'Filthy-Flashlight-TTWVR-1.3.1.zip'
FRAME = OUT / 'Filthy-Flashlight-TTWVR-1.3.1-Frame-Test.zip'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--frame',action='store_true')
    frame=parser.parse_args().frame
    with CORE.open('rb') as source:
        require(hashlib.sha256(source.read()).hexdigest() == json.loads(MANIFEST.read_text())['sha256'],
                'Build the Core ZIP first')
        with ZipFile(source) as core:
            folders, _, chosen = simulate(ET.fromstring(core.read(CONFIG)), 'custom', {'Flashlight'})
            require(chosen == {'Flashlight'}, 'Unexpected module selection')
            files = resolve_files(file_map(core.namelist()), folders)
            data = {n.split('/', 1)[1]: core.read(n) for n in files.values()}
    del data['docs/Filthy-field-install.txt']
    data['README.md'] = (ROOT / 'docs/FLASHLIGHT-131.md').read_bytes()
    markers = {Path(n).stem for n in data if n.startswith('NVSE/Plugins/FilthyField/')}
    require(markers == {'Flashlight', 'FilthyMenu'}, 'Unexpected gameplay modules')
    target=FRAME if frame else TARGET
    if frame:
        data={k:v for k,v in data.items() if k.startswith(('meshes/FilthyCasual/wrist-beam.',
              'textures/FilthyCasual/wrist-beam.', 'textures/FilthyCasual/lamp-', 'licenses/')) or k=='LICENSE'}
        data['NVSE/Plugins/SeatedControls.dll']=(ROOT/'build/flashlight-frame/SeatedControls.dll').read_bytes()
        data['NVSE/Plugins/SeatedControls.ini']=b'[WristLight]\nEnabled=1\nGloveMount=1\nHeadMount=0\nBrightness=1.3\nRangeMetres=15\nBeamDegrees=32\nRed=1.0\nGreen=0.93\nBlue=0.78\n'
        data['README.md']=(ROOT/'docs/FLASHLIGHT-FRAME.md').read_bytes()
    temp = target.with_suffix('.tmp')
    try:
        with ZipFile(temp, 'w') as archive:
            for name in sorted(data):
                archive.writestr(ZipInfo(name), data[name], compress_type=ZIP_DEFLATED)
        with ZipFile(temp) as check:
            require(check.namelist() == sorted(data) and all(check.read(n) == data[n] for n in data),
                    'Standalone archive mismatch')
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    print(len(data), 'files', hashlib.sha256(target.read_bytes()).hexdigest(), target)


if __name__ == '__main__':
    main()
