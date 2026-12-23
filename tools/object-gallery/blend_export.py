"""Blender background script: bake procedural materials, then export one scene to GLB.

blender -b scene.blend --python blend_export.py -- <id> <out folder> <bake size>
"""
import bmesh, bpy, sys, json, time
from math import cos, pi, sin
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector

name, out, size = sys.argv[-3], Path(sys.argv[-2]), int(sys.argv[-1])
CROP = {'wanderer': 4.6, 'portal': 4.4}.get(name)  # keep a disc of ground round the subject
STAND = name in ('logo', 'eight') or name.startswith('signs-')  # modelled lying face up
start = time.time()
s = bpy.context.scene
view = bpy.context.view_layer
if name == 'pete-title':
    s.frame_set(s.frame_end)
elif name == 'wanderer':
    s.frame_set((s.frame_start + s.frame_end) // 2)
if name.startswith('signs-'):  # Each collection is one complete wordmark.
    keep = next(c for c in bpy.data.collections if c.name.lower() == name[6:])
    keep.hide_render = keep.hide_viewport = False
    for l in view.layer_collection.children:
        l.exclude = False; l.hide_viewport = False
    for o in list(bpy.data.objects):
        if o.name not in keep.all_objects:
            bpy.data.objects.remove(o)
        else:
            o.hide_render = o.hide_viewport = False
    view.update()
for o in list(bpy.data.objects):
    if o.type in ('LIGHT', 'CAMERA') or o.hide_render:
        bpy.data.objects.remove(o)
# Freeze text, curves, modifiers and shared data into plain meshes at their world pose.
graph = bpy.context.evaluated_depsgraph_get()
frozen = []
for o in list(s.objects):
    if o.type in ('MESH', 'FONT', 'CURVE', 'SURFACE'):
        ev = o.evaluated_get(graph)
        mesh = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=graph)
        n = len(mesh.vertices); co = np.empty(n * 3, np.float32); mesh.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        if n:  # Generated coordinates: what a noise node sees by default.
            gen = (co - co.min(0)) / np.maximum(np.ptp(co, axis=0), 1e-6)
            mesh.attributes.new('gen', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', gen.astype(np.float32).ravel())
        if CROP and n:
            world = np.array(ev.matrix_world); at = co @ world[:3, :3].T + world[:3, 3]; lo, hi = at.min(0)[:2], at.max(0)[:2]
            if o.name == 'Plane' or at[:, 2].min() > 3 and (hi - lo).max() > 2 or np.hypot(*((lo + hi) / 2)) > CROP and (hi - lo).max() < 6 or np.hypot(*np.maximum(0, np.maximum(lo, -hi))) > CROP:
                continue
            if (hi - lo).max() > 2 * CROP:
                mesh.transform(ev.matrix_world); b = bmesh.new(); b.from_mesh(mesh)
                for k in range(72):
                    d = Vector((cos(k * pi / 36), sin(k * pi / 36), 0))
                    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=d * CROP, plane_no=d, clear_outer=True)
                b.to_mesh(mesh); b.free(); mesh.transform(ev.matrix_world.inverted())
        if len(mesh.polygons):
            frozen.append((o.name, mesh, (Matrix.Rotation(1.5707963, 4, 'X') if STAND else Matrix()) @ ev.matrix_world))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
objects = []
for n, mesh, world in frozen:
    o = bpy.data.objects.new(n, mesh); s.collection.objects.link(o); o.matrix_world = world; objects.append(o)
view.update()

s.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'; prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    if any(d.use for d in prefs.devices):
        s.cycles.device = 'GPU'
except Exception as e:
    print(e)
s.cycles.use_denoising = False
s.render.bake.margin = 8
s.render.bake.use_selected_to_active = False


def shader(m):
    return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None


def procedural(m):
    n = shader(m)
    if not n:
        return False
    col = n.inputs['Base Color']; nor = n.inputs['Normal']
    return bool((col.is_linked and col.links[0].from_node.type != 'TEX_IMAGE') or (nor.is_linked and nor.links[0].from_node.type != 'NORMAL_MAP'))


baked = 0
for m in list(bpy.data.materials):
    users = [o for o in objects if any(sl.material == m for sl in o.material_slots)]
    if not users or not procedural(m):
        continue
    # Objects that mix materials are split so each atlas belongs to one material.
    for o in [o for o in users if len({sl.material for sl in o.material_slots}) > 1]:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); view.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
        for part in bpy.context.selected_objects:
            if part not in objects:
                objects.append(part)
            used = part.data.polygons[0].material_index if len(part.data.polygons) else 0
            keep = part.material_slots[used].material
            part.data.materials.clear(); part.data.materials.append(keep)
    users = [o for o in objects if len(o.data.polygons) and any(sl.material == m for sl in o.material_slots)]
    # One joined copy bakes in a single pass; its atlas coordinates go back to the parts.
    copies = []
    for k, o in enumerate(users):
        mesh = o.data.copy()
        mesh.attributes.new('part', 'INT', 'FACE').data.foreach_set('value', np.full(len(mesh.polygons), k, np.int32))
        mesh.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            mesh.flip_normals()
        c = bpy.data.objects.new('bake', mesh); s.collection.objects.link(c); copies.append(c)
    bpy.ops.object.select_all(action='DESELECT')
    for c in copies:
        c.select_set(True)
    view.objects.active = copies[0]
    if len(copies) > 1:
        bpy.ops.object.join()
    joined = view.objects.active
    layers = joined.data.uv_layers; first = (layers.active or layers[0]).name if layers else None
    layers.active = layers.new(name='GalleryBake')
    for l in layers:
        l.active_render = l.name == (first or 'GalleryBake')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0008, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objects:
        o.hide_render = True
    tree = m.node_tree; bsdf = shader(m); target = tree.nodes.new('ShaderNodeTexImage')
    output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    coords = tree.nodes.new('ShaderNodeAttribute'); coords.attribute_name = 'gen'
    for n in tree.nodes:
        if n.type == 'TEX_NOISE' and not n.inputs['Vector'].is_linked:
            tree.links.new(coords.outputs['Vector'], n.inputs['Vector'])
    images = {}
    for kind in ('color', 'normal'):
        sock = bsdf.inputs['Base Color' if kind == 'color' else 'Normal']
        if not sock.is_linked:
            continue
        im = bpy.data.images.new('%s %s' % (m.name, kind), size, size, alpha=False)
        im.colorspace_settings.name = 'sRGB' if kind == 'color' else 'Non-Color'
        target.image = im; tree.nodes.active = target
        for n in tree.nodes:
            n.select = n == target
        if kind == 'color':  # Emission gives the true base colour, even on metals.
            em = tree.nodes.new('ShaderNodeEmission'); tree.links.new(sock.links[0].from_socket, em.inputs['Color'])
            tree.links.new(em.outputs[0], output.inputs['Surface']); s.cycles.samples = 4
            bpy.ops.object.bake(type='EMIT'); tree.links.new(bsdf.outputs[0], output.inputs['Surface']); tree.nodes.remove(em)
        else:
            s.cycles.samples = 8; bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
        im.pack(); images[kind] = im
    uv = tree.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'GalleryBake'
    for kind, im in images.items():
        t = tree.nodes.new('ShaderNodeTexImage'); t.image = im; tree.links.new(uv.outputs[0], t.inputs['Vector'])
        if kind == 'color':
            tree.links.new(t.outputs[0], bsdf.inputs['Base Color'])
        else:
            nm = tree.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'GalleryBake'
            tree.links.new(t.outputs[0], nm.inputs['Color']); tree.links.new(nm.outputs[0], bsdf.inputs['Normal'])
    tree.nodes.remove(target)
    part = np.empty(len(joined.data.polygons), np.int32); joined.data.attributes['part'].data.foreach_get('value', part)
    total = np.empty(len(part), np.int32); joined.data.polygons.foreach_get('loop_total', total); loop_part = np.repeat(part, total)
    uvs = np.empty(len(joined.data.loops) * 2, np.float32); joined.data.uv_layers['GalleryBake'].data.foreach_get('uv', uvs); uvs = uvs.reshape(-1, 2)
    for k, o in enumerate(users):
        got = uvs[loop_part == k]; layer = o.data.uv_layers.new(name='GalleryBake')
        assert len(got) == len(o.data.loops), (o.name, len(got), len(o.data.loops))
        if o.matrix_world.determinant() < 0:  # flipping reversed each face's corner order
            at = 0
            for p in o.data.polygons:
                got[at:at + p.loop_total] = np.roll(got[at:at + p.loop_total][::-1], 1, axis=0); at += p.loop_total
        layer.data.foreach_set('uv', got.ravel())
    bpy.data.objects.remove(joined)
    for o in objects:
        o.hide_render = False
    for o in users:  # Baked objects need only their atlas coordinates and no paint layer.
        for l in [l for l in o.data.uv_layers if l.name != 'GalleryBake']:
            o.data.uv_layers.remove(l)
        for c in list(o.data.color_attributes):
            o.data.color_attributes.remove(c)
    baked += 1
    print('BAKED', name, m.name, len(users), '%.0fs' % (time.time() - start), flush=True)

for o in objects:
    if 'gen' in o.data.attributes:
        o.data.attributes.remove(o.data.attributes['gen'])
tris = verts = 0
for o in objects:
    o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles); verts += len(o.data.vertices)
used = {n.image for o in objects for sl in o.material_slots if sl.material and sl.material.node_tree for n in sl.material.node_tree.nodes
        if n.type == 'TEX_IMAGE' and n.image and any(l.is_linked for l in n.outputs)}
path = out / 'models' / (name + '.glb')
bpy.ops.export_scene.gltf(filepath=str(path), export_apply=False, export_animations=False, export_lights=False, export_cameras=False,
                          export_image_format='WEBP', export_image_quality=96, export_yup=True)
(out / ('blend-' + name + '.json')).write_text(json.dumps(dict(
    tris=tris, verts=verts, parts=len(objects), texmax=max([max(i.size) for i in used] or [0]),
    textures=len(used), bytes=path.stat().st_size, url='models/' + name + '.glb', note='')))
print('DONE', name, tris, 'tris', baked, 'baked', path.stat().st_size // 1024, 'KB', '%.0fs' % (time.time() - start), flush=True)
