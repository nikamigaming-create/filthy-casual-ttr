"""Eight ball flies through the frame. Run with Blender in background mode."""
from pathlib import Path
import bpy as b, math
root=Path(__file__).resolve().parents[1]
work=root/'work/portal';out=root/'outputs'
exec((root/'tools/portal-blender.py').read_text().split('box((0,0,-.22)')[0])
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.resolution_percentage=90
s.cycles.samples=10
s.world.color=(.31,.21,.11)
black=mat('Polished resin',(.004,.006,.012),.118,.22)
def sphere(r,m):
    b.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=80,radius=r)
    o=face(b.context.object,m)
    for p in o.data.polygons:p.use_smooth=True
    return o
o=sphere(1,black)
o.name='Eight'
mark=sphere(1.002,ivory)
mark.parent=o
mark.scale=(.463,.463,.116);mark.location.z=.91
number=text('8',(0,0,1.024),.825,black,'FRADM',.002);number.parent=o
light('Window',(-3,4,3),(1,.82,.56),830,1.25)
light('Rail',(5,-2,.5),(.28,.77,1),880,1.8)
b.ops.object.camera_add(location=(0,0,0));cam=b.context.object;s.camera=cam;cam.data.lens=46
cam.data.clip_start=.02
for j in range(45):
    t=j/44
    # Approach, then drop through the lens line under gravity.
    o.location=(-8.4*(1-t)**2,-.45+4.2*t-3.75*t*t,-44+42.8*(1-(1-t)**1.48))
    o.rotation_euler=(.55*math.cos(5.6*t),.4*math.sin(t*7.4),-2+2.3*t)
    o.keyframe_insert('location',frame=j+1);o.keyframe_insert('rotation_euler',frame=j+1)
s.frame_end=45
s.render.filepath='//FC-Eight-'
b.ops.wm.save_as_mainfile(filepath=str(out/'FC-Eight.blend'))
for j in range(45):
    s.frame_set(j+1)
    s.render.filepath=str(work/f'eight{j:03}.png')
    b.ops.render.render(write_still=True)
