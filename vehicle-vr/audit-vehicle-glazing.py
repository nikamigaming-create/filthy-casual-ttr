"""Inventory owned vehicle glazing and collision without modifying any asset."""
import argparse, json, time
from pathlib import Path
time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat as N

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
rows = []
for path in a.source.rglob('*.nif'):
    d = N.Data()
    with path.open('rb') as stream:
        d.read(stream)
    shapes, collision = [], []
    for b in d.get_global_iterator():
        if isinstance(b, N.NiAVObject) and b.collision_object:
            collision.append({'node': b.name.decode(errors='replace'),
                              'type': type(b.collision_object).__name__})
        if not isinstance(b, N.NiGeometry):
            continue
        textures, alpha = [], None
        for prop in b.properties:
            if isinstance(prop, N.BSShaderPPLightingProperty) and prop.texture_set:
                textures += [v.decode(errors='replace') for v in prop.texture_set.textures if v]
            if isinstance(prop, N.NiMaterialProperty):
                alpha = prop.alpha
        # Candidates only. Transparent materials also include tires, lamps and
        # decals, so this report never authorizes hiding a mesh by itself.
        if (any('glass' in v.lower() for v in textures)
                or any(s in b.name.decode(errors='replace').lower() for s in ('glass', 'window'))
                or any(isinstance(v, N.NiAlphaProperty) for v in b.properties)):
            shapes.append({'name': b.name.decode(errors='replace'), 'textures': textures,
                           'alpha': alpha, 'skinned': bool(b.skin_instance),
                           'vertices': b.data.num_vertices if b.data else 0})
    if shapes or collision:
        rows.append({'path': str(path.relative_to(a.source)), 'candidates': shapes,
                     'collision': collision})
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(rows, indent=2), encoding='utf-8')
print(json.dumps({'files': len(rows), 'glazing_candidates': sum(len(r['candidates']) for r in rows),
                  'collision_owners': sum(len(r['collision']) for r in rows)}))
