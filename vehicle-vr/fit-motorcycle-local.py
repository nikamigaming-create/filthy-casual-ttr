"""Local 8b compatibility rig. Never distribute the generated game files."""
from pathlib import Path
import argparse, hashlib, shutil, time
time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat as N

def fit(source, dest):
    meshes = Path('Meshes/Creatures')
    original = source / meshes / 'UmMotorcycleA' / 'Motorcycle.nif'
    donor = source / meshes / 'UmMotorcycleClassic'
    if hashlib.sha256((donor/'Skeleton.nif').read_bytes()).hexdigest() != 'c9f1c57e859757b84fc5d1a0541721d336805deae7f0426dc8ba015bf16b7156':
        raise ValueError('Unknown Classic chassis')
    if hashlib.sha256(original.read_bytes()).hexdigest() != 'd5ff0b88ac8af9ed308ab5826a796b33454e459e52404a7854e28330540363e5':
        raise ValueError('Unknown Motorcycle mesh')
    out = dest / meshes / 'UmMotorcycleA'
    if source.resolve() in out.resolve().parents:
        raise ValueError('Use a separate local output directory')
    d = N.Data()
    with original.open('rb') as stream:
        d.read(stream)
    # The 8b rigid bike binds to Spine. The corresponding Classic chassis
    # joint is Hip (same translation and almost identical pitch).
    bones = [b for b in d.blocks if isinstance(b, N.NiNode) and b.name == b'Bip01 Spine']
    parts = [b for b in d.blocks if isinstance(b, N.NiGeometry)]
    if len(bones)!=1 or len(parts)!=4 or any(list(g.skin_instance.bones)!=bones for g in parts):
        raise ValueError('Unexpected bike skin')
    bones[0].name = b'Bip01 Hip'
    if out.exists() and any(out.iterdir()):
        raise ValueError('Choose a new output folder')
    out.mkdir(parents=True, exist_ok=True)
    for f in ('Skeleton.nif','mtidle.kf','mtbackward.kf','mtforward.kf','mtfastforward.kf','mtleft.kf'):
        shutil.copyfile(donor/f,out/f)
    with (out/original.name).open('wb') as stream:
        d.write(stream)

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('dest',type=Path)
    args=parser.parse_args()
    fit(args.source,args.dest)
