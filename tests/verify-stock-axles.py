"""Check the compiled support map against owned 8b rig files, without exporting game data."""
import argparse
from pathlib import Path
import subprocess
import time

time.clock = time.perf_counter  # PyFFI compatibility
from pyffi.formats.nif import NifFormat as N

parser = argparse.ArgumentParser()
parser.add_argument('source', type=Path, help='Installed 8b mod folder')
parser.add_argument('bike', type=Path, help='Local fitted Motorcycle mod folder')
args = parser.parse_args()
binary = Path(__file__).resolve().parents[1] / 'build/vehicle-vr/arcade-test.exe'
rows = subprocess.check_output([binary, '--axles'], text=True).splitlines()
seen = set()
for row in rows:
    code, model, directory, *supports = row.split('|')
    if code in seen or len(supports) != 4:
        raise ValueError(row)
    seen.add(code)
    folder = args.bike if code == '00ABE5' else args.source
    rig = N.Data()
    with (folder / 'Meshes' / directory / 'skeleton.nif').open('rb') as stream:
        rig.read(stream)
    bones = {b.name.decode(): b for b in rig.blocks if isinstance(b, N.NiNode)}
    def axle(names):
        return [bones[name].get_transform(rig.roots[0]).get_translation()
                for name in names if name]
    front, rear = axle(supports[:2]), axle(supports[2:])
    span = min(p.y for p in front) - max(p.y for p in rear)
    if not span > 0 or any(len(pair) == 2 and not pair[0].x < pair[1].x
                           for pair in (front, rear)):
        raise ValueError(f'{model} has reversed or coincident supports')
    print(model, len(front) + len(rear), round(span, 2))
if len(seen) != 28:
    raise ValueError('Incomplete fleet')
