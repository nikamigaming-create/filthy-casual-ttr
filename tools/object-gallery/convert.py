"""Convert the catalog's NIF models to GLB with their full-size textures."""
import time
time.clock = time.perf_counter  # PyFFI on current Python
import hashlib, io, json, mmap, os, re, struct, sys, zlib
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from catalog import ITEMS, MODS, ROOT, BLENDS, GROUPS

OUT = ROOT / 'outputs/object-gallery'
GAME = Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data')
TTW = MODS / 'Tale of Two Wastelands 3.4'
LOOSE = [ROOT / 'build/archery/Data', ROOT / 'build/bighorner-tack', ROOT / 'build/controls-book', ROOT / 'build/easy-pete',
         ROOT / 'build/eyebot-content', ROOT / 'build/flight-assets', ROOT / 'build/pair-glass', ROOT / 'build/physical-workshop',
         ROOT / 'build/pool-vr/planner-assets', ROOT / 'build/races', ROOT / 'build/reload-parts/mod', ROOT / 'build/saloon/pool',
         ROOT / 'build/tutorial-assets', ROOT / 'build/wheel-markers', ROOT / 'build/wrist-light-assets', ROOT / 'build/waste/Data',
         ROOT / 'build/vehicle-vr/bike', ROOT / 'build/vehicle-vr/buttercup',
         ROOT / 'assets/field-controller', ROOT / 'assets/original-vertibird', ROOT / 'assets/vehicles',
         ROOT / 'assets/vertibird-cockpit', ROOT / 'assets/wrist-controls', ROOT / 'work/fleet-local-candidate',
         MODS / 'Filthy Casual Pool Equipment', MODS / 'FC Headset Test 1.3', MODS / 'Filthy Casual EZ-PZ',
         MODS / 'Pool Tables Of The Mojave', MODS / 'Uhmatt Drivable Cars 8b']
# Three.js Y-up from Gamebryo Z-up, row vectors.
UP = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
METAL = re.compile(r'steel|brass|chrome|gold|copper|metal|iron|bezel|buckle|gunmetal|alumin', re.I)


def source(p):
    return MODS / p[5:] if p.startswith('MODS/') else ROOT / p


def local(o):
    m = np.eye(4); r = o.rotation; t = o.translation
    m[:3, :3] = np.array([[r.m_11, r.m_12, r.m_13], [r.m_21, r.m_22, r.m_23], [r.m_31, r.m_32, r.m_33]]) * o.scale
    m[3, :3] = t.x, t.y, t.z
    return m


def linear(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def read(path, bones=None):
    """Every visible shape in a NIF as world-space arrays.

    bones holds the player skeleton the game poses characters on, so heads,
    hands and head-mounted parts sit where they do in play.
    """
    from pyffi.formats.nif import NifFormat as N
    data = N.Data()
    with open(path, 'rb') as f:
        data.read(f)
    world, shapes = {}, []

    def walk(o, parent, hidden):
        if not isinstance(o, N.NiAVObject):
            return
        m = local(o) @ parent
        name = o.name.decode('latin1')
        world[id(o)] = m
        if bones is not None and not isinstance(o, N.NiGeometry):
            world[id(o)] = bones.get(name, m)
        hidden = hidden or bool(o.flags & 1)
        if isinstance(o, (N.NiTriShape, N.NiTriStrips)) and o.data and o.data.num_vertices:
            shapes.append((o, m, hidden, name))
        for c in getattr(o, 'children', []):
            walk(c, m, hidden)
    rigid = bones and not any(isinstance(b, N.NiSkinInstance) for r in data.roots for b in r.tree())
    for root in data.roots:
        walk(root, bones['Bip01 Head'] if rigid else np.eye(4), False)
    out = []
    for o, m, hidden, name in shapes:
        d = o.data
        v = np.array([(p.x, p.y, p.z) for p in d.vertices], float)
        n = np.array([(p.x, p.y, p.z) for p in d.normals], float) if d.has_normals else None
        t = np.array(d.get_triangles(), np.uint32).reshape(-1, 3)
        t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        if not len(t):
            continue
        skin = o.skin_instance
        if skin and skin.data:
            pos = np.zeros_like(v); nor = np.zeros_like(v); total = np.zeros(len(v))
            for bone, bd in zip(skin.bones, skin.data.bone_list):
                if bone is None:
                    continue
                k = local(type('T', (), dict(rotation=bd.skin_transform.rotation if hasattr(bd, 'skin_transform') else bd.rotation,
                                             translation=bd.skin_transform.translation if hasattr(bd, 'skin_transform') else bd.translation,
                                             scale=bd.skin_transform.scale if hasattr(bd, 'skin_transform') else bd.scale))) @ world.get(id(bone), np.eye(4))
                idx = np.array([w.index for w in bd.vertex_weights], int); wt = np.array([w.weight for w in bd.vertex_weights], float)
                if not len(idx):
                    continue
                pos[idx] += (v[idx] @ k[:3, :3] + k[3, :3]) * wt[:, None]; total[idx] += wt
                if n is not None:
                    nor[idx] += (n[idx] @ k[:3, :3]) * wt[:, None]
            ok = total > 1e-4
            pos[ok] /= total[ok, None]; pos[~ok] = v[~ok] @ m[:3, :3] + m[3, :3]
            v = pos; n = nor if n is not None else None
        else:
            v = v @ m[:3, :3] + m[3, :3]
            n = n @ m[:3, :3] if n is not None else None
        if n is not None:
            length = np.linalg.norm(n, axis=1, keepdims=True); n = np.where(length > 1e-6, n / np.maximum(length, 1e-6), [0, 0, 1])
        uv = np.array([(p.u, p.v) for p in d.uv_sets[0]], float) if len(d.uv_sets) else None
        col = np.array([(c.r, c.g, c.b, c.a) for c in d.vertex_colors], float) if d.has_vertex_colors else None
        mat = dict(tex=[], unlit=False, blend=False, cutoff=None, emissive=(0, 0, 0), alpha=1., double=False, shader=False, spec=True, vcol=True, valpha=False)
        for p in o.properties:
            if p is None:
                continue
            kind = type(p).__name__
            if kind == 'NiMaterialProperty':
                mat['emissive'] = (p.emissive_color.r, p.emissive_color.g, p.emissive_color.b); mat['alpha'] = p.alpha
                mat['name'] = p.name.decode('latin1')
            elif kind == 'NiAlphaProperty':
                mat['blend'] = bool(p.flags & 1); mat['additive'] = bool(p.flags & 1) and ((p.flags >> 5) & 15) == 0
                mat['cutoff'] = p.threshold / 255 if p.flags & 512 else None
            elif kind == 'NiStencilProperty':
                mat['double'] = True
            elif kind == 'NiTexturingProperty' and p.has_base_texture and p.base_texture.source:
                mat['shader'] = True; mat['tex'] = [p.base_texture.source.file_name.decode('latin1')]
            elif hasattr(p, 'texture_set') and p.texture_set:
                mat['shader'] = True; mat['tex'] = [x.decode('latin1') for x in p.texture_set.textures]
                mat['valpha'] = bool(getattr(p.shader_flags, 'sf_vertex_alpha', 0))
                mat['env'] = bool(getattr(p.shader_flags, 'sf_environment_mapping', 0))
            elif isinstance(getattr(p, 'file_name', None), bytes):
                mat['shader'] = True; mat['unlit'] = True; mat['tex'] = [p.file_name.decode('latin1')]; mat['valpha'] = True
        raw = np.array([(p.x, p.y, p.z) for p in d.vertices], float), np.array([(p.x, p.y, p.z) for p in d.normals], float)
        out.append(dict(name=name, hidden=hidden, raw=raw, v=v, n=n, t=t, uv=uv, col=col, mat=mat))
    return out


def cards(shapes, columns):
    """Lay runtime overlay cards out on a wall, one of each texture."""
    seen = {}
    for s in shapes:
        if np.ptp(s['v'][:, 1]) > .5 and s['mat']['tex']:
            seen.setdefault((s['name'] if 'Label' not in s['name'] else 'Label', s['mat']['tex'][0]), s)
    out = sorted(seen.values(), key=lambda s: -np.ptp(s['v'][:, 0])); y = 0
    rows = []
    for s in out:
        if not rows or len(rows[-1]) == columns or np.ptp(rows[-1][0]['v'][:, 0]) > 1.5 * np.ptp(s['v'][:, 0]):
            rows.append([])
        rows[-1].append(s)
    for line in rows:
        w = max(np.ptp(s['v'][:, 0]) for s in line) * 1.08; h = max(np.ptp(s['v'][:, 1]) for s in line)
        for c, s in enumerate(line):
            s['v'] = s['v'] + [(c - (len(line) - 1) / 2) * w, -y - h / 2, 0]
        y += h * 1.12
    for s in out:  # Stand the cards up to face the viewer.
        s['v'] = s['v'] @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]); s['hidden'] = False
        if s['n'] is not None:
            s['n'] = s['n'] @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    return out


def cable(shapes):
    """Lay the lamp's jointed cord along a relaxed curve; the game drives these joints live."""
    p = np.array([[0, -2.5, 0], [0, -6.2, .1], [4.2, -5.6, -.6], [3.4, -.9, -.6]], float)
    at = lambda t: (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]

    def place(s, a, b, stretch=None):
        z = b - a; length = np.linalg.norm(z); z = z / length; x = np.cross([0, 0, 1], z); x /= np.linalg.norm(x); m = np.array([x, np.cross(z, x), z])
        s['v'] = (s['v'] * [1, 1, stretch or length * 1.06]) @ m + a
        if s['n'] is not None:
            s['n'] = s['n'] @ m
    rubber = [s for s in shapes if s['name'].startswith('Cable rubber')]
    for i, s in enumerate(rubber):
        place(s, at(i / len(rubber)), at((i + 1) / len(rubber)))
    for s in shapes:
        if s['name'] == 'Lamp strain relief':
            place(s, at(0), at(.06), .7)
        elif s['name'].startswith(('Power socket', 'Rubber plug')):
            place(s, at(1), at(.97), 1)


def norm(p):
    p = p.lower().replace('/', '\\').strip('\\\0 ')
    if p and not p.startswith('textures\\'):
        i = p.find('textures\\'); p = p[i:] if i >= 0 else 'textures\\' + p
    return p


def job(args):
    i, vi, variant = args
    shapes = []
    try:
        bones = PLAYER if len(variant['files']) > 2 and '/Races/' in variant['files'][0] else None
        for fi, f in enumerate(variant['files']):
            got = read(source(f), bones)
            if variant.get('pages') is not None:
                for s in got:
                    page = re.search(r'Page(\d+)$', s['name'])
                    if page:
                        s['hidden'] = int(page[1]) not in variant['pages']
            if variant.get('spread'):  # Lay a set out in rows of four.
                for s in got:
                    size = 5.2; s['v'] = s['v'] - (s['v'].max(0) + s['v'].min(0)) / 2 + [(fi % 4 - 1.5) * size, (1.5 - fi // 4) * size, 0]
            shapes += got
        if variant.get('show'):
            for s in shapes:
                s['hidden'] = not re.search(variant['show'], s['name'])
        if variant.get('pivots'):  # Rigid parts are stored about their joints; put each at its rest pivot.
            at = json.loads((ROOT / variant['pivots']).read_text())
            shapes = [s for s in shapes if '_Lids_' not in s['name']]  # scaled away unless he blinks
            for s in shapes:
                v, s['n'] = s['raw']; s['v'] = v + at[s['name'].split('_')[1]]
        if variant.get('cards'):
            shapes = cards(shapes, variant['cards'])
        if variant.get('rot'):
            turn = np.array(variant['rot'], float).T
            for s in shapes:
                s['v'] = s['v'] @ turn; s['n'] = s['n'] @ turn if s['n'] is not None else None
        if variant.get('cable'):
            cable(shapes)
        shapes = [s for s in shapes if 'meatcap' not in ' '.join(s['mat']['tex']).lower()]
        visible = [s for s in shapes if not s['hidden']]
        note = ''
        if not visible:
            visible = shapes; note = 'hidden until used in game'
        if any(s['mat']['shader'] for s in visible):
            visible = [s for s in visible if s['mat']['shader']]
        return i, vi, visible, note, None
    except Exception as e:
        return i, vi, None, '', '%s: %s' % (type(e).__name__, e)


PLAYER = {}


def skeleton(raw):
    """Pool initializer: rest pose of the stock player skeleton."""
    from pyffi.formats.nif import NifFormat as N
    d = N.Data(); d.read(io.BytesIO(raw))

    def walk(o, parent):
        if isinstance(o, N.NiNode):
            m = local(o) @ parent; PLAYER[o.name.decode('latin1')] = m
            for c in o.children:
                walk(c, m)
    walk(d.roots[0], np.eye(4))


def archives(want, order=None):
    """Pull the wanted paths from the owner's game archives; later archives win."""
    order = order or [GAME / 'Fallout - Textures.bsa', GAME / 'Fallout - Textures2.bsa'] + \
        sorted(p for p in GAME.glob('*Main.bsa')) + sorted(p for p in TTW.glob('*.bsa') if 'Sound' not in p.name and 'Voice' not in p.name)
    found = {}
    for path in order:
        if not path.exists():
            continue
        with path.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as d:
            _, _, off, flags, nf, _, _, names_len, _ = struct.unpack_from('<4sIIIIIIII', d, 0)
            pos = off + nf * 16; recs = []
            for c in [struct.unpack_from('<QII', d, off + k * 16)[1] for k in range(nf)]:
                ln = d[pos]; folder = d[pos + 1:pos + ln].decode('latin1').lower(); pos += 1 + ln
                for _ in range(c):
                    _, size, start = struct.unpack_from('<QII', d, pos); pos += 16; recs.append((folder, size, start))
            for (folder, size, start), nm in zip(recs, d[pos:pos + names_len].split(b'\0')):
                full = folder + '\\' + nm.decode('latin1').lower()
                if full in want:
                    raw = d[start:start + (size & 0x3fffffff)]
                    if flags & 0x100:
                        raw = raw[1 + raw[0]:]
                    if bool(flags & 4) ^ bool(size & 0x40000000):
                        raw = zlib.decompress(raw[4:])
                    found[full] = raw
    return found


def texture(args):
    """Decode one texture into the maps a browser PBR material needs."""
    key, raw, uses = args
    made = {}
    try:
        img = Image.open(io.BytesIO(raw)); img.load()
    except Exception as e:
        return key, made, repr(e)
    h = hashlib.sha1(raw).hexdigest()[:16]

    def save(im, tag):
        p = OUT / 'tex' / (h + tag + '.png')
        if not p.exists():
            im.save(p, compress_level=4)
        made[tag] = 'tex/' + p.name
    rgba = img.convert('RGBA'); a = np.asarray(rgba)
    opaque = bool((a[..., 3] > 250).all())
    made['size'] = img.size; made['opaque'] = opaque
    for use in uses:
        if use == 'c':
            save(rgba.convert('RGB') if opaque else rgba, 'c')
        elif use == 'g':
            save(rgba.convert('RGB'), 'g')
        elif use == 'n':  # DirectX green to OpenGL, specular alpha to roughness
            n = a[..., :3].copy(); n[..., 1] = 255 - n[..., 1]; save(Image.fromarray(n), 'n')
            spec = a[..., 3] / 255. if not opaque else np.full(a.shape[:2], .2)
            orm = np.zeros(a.shape[:2] + (3,), np.uint8); orm[..., 0] = 255
            orm[..., 1] = np.clip((.92 - .62 * spec ** .7) * 255, 0, 255); orm[..., 2] = np.clip((.35 + .65 * spec ** .5) * 255, 0, 255)
            save(Image.fromarray(orm), 'r')
    return key, made, None


def glb(shapes, maps, dest):
    """Write one binary glTF. Images stay outside so shared textures load once."""
    blob = bytearray(); views = []; acc = []; meshes = []; nodes = []; mats = []; matkey = {}; images = []; imgkey = {}; missing = set()

    def push(arr, comp, kind, target, bounds=False):
        while len(blob) % 4:
            blob.append(0)
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=arr.nbytes, target=target)); blob.extend(arr.tobytes())
        a = dict(bufferView=len(views) - 1, componentType=comp, count=len(arr) if kind != 'SCALAR' else arr.size, type=kind)
        if bounds:
            a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        acc.append(a); return len(acc) - 1

    def tex(uri):
        if uri not in imgkey:
            imgkey[uri] = len(images); images.append(dict(uri=uri))
        return dict(index=imgkey[uri])

    def material(s):
        m = s['mat']; t = [norm(x) for x in m['tex']] + [''] * 6
        metal = bool(METAL.search(s['name'] + ' ' + os.path.basename(t[0].replace('\\', '/'))))
        key = json.dumps([t[:4], m['unlit'], m['blend'], m['cutoff'], m['emissive'], m['alpha'], m['double'], metal, m.get('additive')])
        if key in matkey:
            return matkey[key]
        pbr = dict(metallicFactor=.75 if metal else 0., roughnessFactor=1. if t[1] else .8)
        out = dict(name=os.path.basename(t[0].replace('\\', '/')).rsplit('.', 1)[0] or s['name'], pbrMetallicRoughness=pbr)
        c = maps.get(t[0], {})
        if t[0] and not c:
            missing.add(t[0])
        if 'c' in c:
            pbr['baseColorTexture'] = tex(c['c'])
        if m['alpha'] < 1:
            pbr['baseColorFactor'] = [1, 1, 1, m['alpha']]
        if m['blend']:
            out['alphaMode'] = 'BLEND'
        elif m['cutoff'] is not None:
            out['alphaMode'] = 'MASK'; out['alphaCutoff'] = max(.05, m['cutoff'])
        if m['double'] or m['blend'] or m['cutoff'] is not None:
            out['doubleSided'] = True
        if m['unlit']:
            out['extensions'] = dict(KHR_materials_unlit={})
        else:
            n = maps.get(t[1], {})
            if 'n' in n:
                out['normalTexture'] = tex(n['n']); pbr['metallicRoughnessTexture'] = tex(n['r'])
            elif t[1]:
                missing.add(t[1])
            e = m['emissive']; g = maps.get(t[2], {})
            if 'g' in g:
                out['emissiveTexture'] = tex(g['g']); out['emissiveFactor'] = [1, 1, 1] if max(e) < .01 else [min(1, x) for x in e]
            elif max(e) > .3 and m.get('blend') is False and not metal:
                out['emissiveFactor'] = [min(1, x) * .25 for x in e]
                if 'c' in c:
                    out['emissiveTexture'] = tex(c['c'])
        out['extras'] = dict(textures=[x for x in t if x], additive=bool(m.get('additive')))
        matkey[key] = len(mats); mats.append(out); return matkey[key]

    # Some skinned game parts each carry the whole body's vertices; keep only the ones their triangles use.
    for n, s in enumerate(shapes):
        used, back = np.unique(s['t'].reshape(-1), return_inverse=True)
        if len(used) < len(s['v']):
            shapes[n] = dict(s, t=back.reshape(-1, 3), **{k: s[k][used] for k in ('v', 'n', 'uv', 'col') if s[k] is not None})
    allv = np.vstack([s['v'] for s in shapes]); centre = (allv.max(0) + allv.min(0)) / 2; size = allv.max(0) - allv.min(0)
    for s in shapes:
        v = ((s['v'] - centre) @ UP.T).astype(np.float32)
        at = dict(POSITION=push(v, 5126, 'VEC3', 34962, True))
        if s['n'] is not None:
            at['NORMAL'] = push((s['n'] @ UP.T).astype(np.float32), 5126, 'VEC3', 34962)
        if s['uv'] is not None:
            at['TEXCOORD_0'] = push(s['uv'].astype(np.float32), 5126, 'VEC2', 34962)
        if s['col'] is not None:
            c = np.clip(s['col'], 0, 1); c[:, :3] = linear(c[:, :3])
            if not (s['mat']['blend'] or s['mat']['valpha']):
                c[:, 3] = 1
            if c.min() < .999:
                at['COLOR_0'] = push(c.astype(np.float32), 5126, 'VEC4', 34962)
        meshes.append(dict(name=s['name'], primitives=[dict(attributes=at, indices=push(s['t'].astype(np.uint32).reshape(-1), 5125, 'SCALAR', 34963), material=material(s))]))
        nodes.append(dict(mesh=len(meshes) - 1, name=s['name']))
    doc = dict(asset=dict(version='2.0', generator='Filthy Casuals object gallery'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))],
               nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))],
               samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)],
               textures=[dict(source=i, sampler=0) for i in range(len(images))], images=images, extensionsUsed=['KHR_materials_unlit'])
    for k in ('textures', 'images'):
        if not doc[k]:
            del doc[k]
    for im in images:
        im['uri'] = '../' + im['uri']
    js = json.dumps(doc, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); blob.extend(b'\0' * (-len(blob) % 4))
    dest.write_bytes(struct.pack('<4sIIII', b'glTF', 2, 28 + len(js) + len(blob), len(js), 0x4e4f534a) + js + struct.pack('<II', len(blob), 0x4e4942) + bytes(blob))
    return dict(tris=int(sum(len(s['t']) for s in shapes)), verts=int(len(allv)), parts=len(shapes), size=[round(float(x), 2) for x in size],
                textures=len({i for i in images and [x['uri'] for x in images]})), sorted(missing)


def main():
    start = time.time(); (OUT / 'models').mkdir(parents=True, exist_ok=True); (OUT / 'tex').mkdir(exist_ok=True)
    jobs = [(i, vi, v) for i, it in enumerate(ITEMS) for vi, v in enumerate(it['variants'])]
    weight = lambda j: -sum(source(f).stat().st_size if source(f).exists() else 0 for f in j[2]['files'])
    bones = 'meshes\\characters\\_male\\skeleton.nif'
    raw = archives({bones}, [GAME / 'Fallout - Meshes.bsa'])[bones]
    with Pool(min(16, os.cpu_count() - 4), skeleton, (raw,)) as pool:
        got = pool.map(job, sorted(jobs, key=weight), 1)
        errors = ['%s / %s: %s' % (ITEMS[i]['id'], ITEMS[i]['variants'][vi]['label'], e) for i, vi, _, _, e in got if e]
        need = {}
        for _, _, shapes, _, _ in got:
            for s in shapes or []:
                for slot, x in enumerate(s['mat']['tex'][:3]):
                    if x:
                        need.setdefault(norm(x), set()).add('cng'[slot])
        blobs = {}
        for t in need:
            rel = t.replace('\\', '/')
            for base in LOOSE:
                p = base / rel
                if p.is_file():
                    blobs[t] = p.read_bytes(); break
        blobs.update(archives({t for t in need if t not in blobs}))
        maps = {}
        for k, made, e in pool.imap_unordered(texture, [(k, b, sorted(need[k])) for k, b in blobs.items()], 4):
            maps[k] = made
            if e:
                errors.append('texture %s: %s' % (k, e))
    missing = {}; stats = {}
    for i, vi, shapes, note, e in got:
        if not shapes:
            continue
        name = '%s-%d.glb' % (ITEMS[i]['id'], vi)
        st, miss = glb(shapes, maps, OUT / 'models' / name)
        sizes = [maps[norm(x)]['size'] for s in shapes for x in s['mat']['tex'][:3] if x and norm(x) in maps and 'size' in maps[norm(x)]]
        st['texmax'] = max((max(z) for z in sizes), default=0)
        stats[i, vi] = dict(st, url='models/' + name, note=note, bytes=(OUT / 'models' / name).stat().st_size)
        for x in miss:
            missing.setdefault(x, set()).add(ITEMS[i]['id'])
    items = []
    for i, it in enumerate(ITEMS):
        vs = [dict(label=v['label'], files=v['files'], **stats[i, vi]) for vi, v in enumerate(it['variants']) if (i, vi) in stats]
        if vs:
            items.append(dict(it, variants=vs, units='game'))
    (OUT / 'nif-items.json').write_text(json.dumps(items))
    print('%d objects, %d models, %d textures (%d missing) in %.0fs' % (len(items), len(stats), len(maps), len(missing), time.time() - start))
    for x, who in sorted(missing.items()):
        print('  missing', x, '->', ', '.join(sorted(who)))
    for e in errors:
        print('  ERROR', e)


if __name__ == '__main__':
    main()
