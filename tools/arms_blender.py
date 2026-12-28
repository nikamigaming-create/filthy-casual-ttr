"""Run by Blender: make one weapon of the shared set light enough for the 32-bit game and lay it out flat for its texture.

blender -b --python tools/arms_blender.py -- in.glb out.glb 8000
"""
import sys,bpy
src,out,most=sys.argv[sys.argv.index('--')+1:][:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
parts=[o for o in bpy.data.objects if o.type=='MESH']
count=lambda o:sum(len(p.vertices)-2 for p in o.data.polygons)
whole=sum(map(count,parts))
share=min(1,int(most)/whole)
for o in parts:
    bpy.context.view_layer.objects.active=o
    if share<1:
        # Small moving parts keep more of themselves: they are what a hand is close to.
        m=o.modifiers.new('light','DECIMATE')
        m.ratio=min(1,share*(1.6 if count(o)<1500 else 1))
        m.use_collapse_triangulate=True
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier=m.name)
    while len(o.data.uv_layers)<2:
        o.data.uv_layers.new(name='Flat')
    o.data.uv_layers.active_index=1
bpy.ops.object.select_all(action='DESELECT')
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active=parts[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.004,area_weight=0,correct_aspect=True,scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
print('LIGHT',whole,'->',sum(map(count,parts)),{o.name:count(o) for o in parts})
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_yup=True,export_apply=False,export_materials='EXPORT',export_vertex_color='ACTIVE',export_all_vertex_colors=True,export_normals=True,export_texcoords=True)
