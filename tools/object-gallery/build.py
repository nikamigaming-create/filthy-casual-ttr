"""Build the object gallery: python tools/object-gallery/build.py [--models] [--blends] [--three FOLDER]

With no flag, only the catalog is refreshed. Output is outputs/object-gallery (not in Git).
"""
import argparse, json, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from catalog import BLENDS, GROUPS, ITEMS, ROOT, VIEWS

OUT = ROOT / 'outputs/object-gallery'
HERE = Path(__file__).parent
BLENDER = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
ADDONS = ['loaders/GLTFLoader.js', 'controls/OrbitControls.js', 'utils/BufferGeometryUtils.js', 'math/SimplexNoise.js'] + \
    ['postprocessing/%s.js' % n for n in ('EffectComposer', 'RenderPass', 'ShaderPass', 'MaskPass', 'Pass', 'GTAOPass', 'UnrealBloomPass', 'OutputPass')] + \
    ['shaders/%s.js' % n for n in ('CopyShader', 'OutputShader', 'GTAOShader', 'PoissonDenoiseShader', 'LuminosityHighPassShader')]


def vendor(source):
    dest = OUT / 'three'
    for a, b in [('build/three.module.js', 'build/three.module.js'), ('build/three.core.js', 'build/three.core.js'), ('LICENSE', 'LICENSE')] + \
            [('examples/jsm/' + f, 'jsm/' + f) for f in ADDONS]:
        (dest / b).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(source / a, dest / b)


def blend(id):
    path = BLENDS[id][0]
    size = '4096' if id in ('wanderer', 'portal', 'receiver', 'logo', 'eight') else '2048'
    r = subprocess.run([BLENDER, '-b', str(ROOT / path), '--python-exit-code', '1', '--python', str(HERE / 'blend_export.py'), '--', id, str(OUT), size], capture_output=True, text=True)
    return id, r.returncode, r.stdout[-600:] if r.returncode else ''


def creator():
    raw = (ROOT / 'outputs/astr0n1c.glb').read_bytes(); d = json.loads(raw[20:20 + struct.unpack_from('<I', raw, 12)[0]])
    prims = [p for n in d['nodes'] if 'mesh' in n for p in d['meshes'][n['mesh']]['primitives']]
    # Blender could not export the ripstop's procedural colour; restore its authored value.
    for m in d['materials']:
        if m['name'] == 'Charcoal ripstop':
            m['pbrMetallicRoughness']['baseColorFactor'] = [.019, .012, .036, 1]
    n = struct.unpack_from('<I', raw, 12)[0]; js = json.dumps(d).encode(); js += b' ' * (-len(js) % 4); rest = raw[20 + n:]
    (OUT / 'models/astr0n1c.glb').write_bytes(struct.pack('<4sIIII', b'glTF', 2, 20 + len(js) + len(rest), len(js), 0x4e4f534a) + js + rest)
    return dict(tris=sum(d['accessors'][p['indices']]['count'] // 3 for p in prims), verts=sum(d['accessors'][p['attributes']['POSITION']]['count'] for p in prims),
                parts=len(prims), texmax=0, textures=0, bytes=len(raw), url='models/astr0n1c.glb', note='')


def catalog():
    items = [i for i in json.loads((OUT / 'nif-items.json').read_text())]
    for id, (path, title, blurb, *part) in BLENDS.items():
        f = OUT / ('blend-%s.json' % id)
        if not f.exists():
            continue
        shown, label = part or (id, '')
        version = dict(json.loads(f.read_text()), label=label, files=[path])
        same = next((i for i in items if i['id'] == shown), None)
        if same:
            same['variants'].insert(0 if id == 'easy-pete' else len(same['variants']), version)
        else:
            items.append(dict(id=shown, group='Characters' if id == 'easy-pete' else GROUPS[-1], title=title, blurb=blurb, made='scratch', units='', variants=[version]))
    items.append(dict(id='astr0n1c', group=GROUPS[-1], title='astr0n1c creator bust', blurb='The creator-credit bust: ripstop jacket, alloy headset and a smoked sapphire visor.',
                      made='scratch', units='', variants=[dict(creator(), label='', files=['outputs/astr0n1c.glb'])]))
    for i in items:
        i.update(VIEWS.get(i['id'], {}))
    (OUT / 'catalog.json').write_text(json.dumps(dict(groups=GROUPS, items=items), separators=(',', ':')))
    print(len(items), 'objects,', sum(len(i['variants']) for i in items), 'models')


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--models', action='store_true'); p.add_argument('--blends', action='store_true'); p.add_argument('--three', type=Path)
    a = p.parse_args(); OUT.mkdir(parents=True, exist_ok=True)
    if a.three:
        vendor(a.three)
    if a.models:
        subprocess.run([BLENDER, '-b', str(ROOT / 'outputs/Easy-Peasy-Robot.blend'), '--python', str(HERE / 'pete_pivots.py'), '--', str(OUT / 'pete-pivots.json')], check=True, capture_output=True)
        subprocess.run([sys.executable, str(HERE / 'convert.py')], check=True)
    if a.blends:
        with ThreadPoolExecutor(3) as pool:
            for id, code, log in pool.map(blend, BLENDS):
                print(id, 'failed\n' + log if code else 'exported')
    catalog()
