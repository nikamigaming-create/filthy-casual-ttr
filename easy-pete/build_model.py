"""Build Pete in a factory-startup Blender and export his rigid parts for FNV."""
from pathlib import Path
import argparse
import json
import subprocess
import sys

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root/'pool-vr'))
from equipment_assets import BSA, read_nif, N

work = root/'work/easy-pete'
default_game = Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data')
default_blender = Path('D:/SteamLibrary/steamapps/common/Blender/blender.exe')


def joints(data):
    """Measure pivots only. No game meshes, armature, texture or action is copied."""
    archive = BSA(data/'Fallout - Meshes.bsa')
    try:
        skeleton = read_nif(archive.read('meshes/characters/_male/skeleton.nif'))
    finally:
        archive.f.close()
    nodes = {obj.name.decode(): obj for obj in skeleton.get_global_iterator() if isinstance(obj, N.NiNode)}
    needed = ['Head','Spine2','Pelvis']
    for side in 'LR':
        needed.extend(side+' '+part for part in ('Thigh','Calf','Foot','UpperArm','Forearm','Hand','Thumb1','Finger1','Finger3'))
    result = {}
    for bone in needed:
        matrix = nodes['Bip01 '+bone].get_transform(skeleton.roots[0]).as_list()
        result[bone.replace(' ','')] = dict(name='Bip01 '+bone, origin=matrix[3][:3],
                                             axes=[row[:3] for row in matrix[:3]])
    return result


def build(args):
    work.mkdir(parents=True,exist_ok=True)
    rig = work/'joints.json'
    geometry = work/'parts.json'
    try:
        rig.write_text(json.dumps(joints(args.data)))
        subprocess.run([str(args.blender),'-b','--factory-startup','--python-exit-code','1',
                        '-P',str(here/'model.py'),'--',str(work),*(['--preview'] if args.preview else [])],
                       cwd=root,check=True,timeout=300)
        if not args.studio_only:
            from nif import export
            export(json.loads(geometry.read_bytes()),root/'build/easy-pete')
    finally:
        for item in (rig,geometry):
            item.unlink(missing_ok=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=default_game)
    parser.add_argument('--blender',type=Path,default=default_blender)
    parser.add_argument('--preview',action='store_true')
    parser.add_argument('--studio-only',action='store_true',help='Skip the game export during visual checks')
    build(parser.parse_args())
