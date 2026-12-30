import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
ref=bpy.data.collections.new('PRIVATE owned PipBoy fit reference');bpy.context.scene.collection.children.link(ref)
for m in (json.loads((R/'work/pipboy-lamp-reference.json').read_text()) if (R/'work/pipboy-lamp-reference.json').exists() else []):
 me=bpy.data.meshes.new(m['name']);me.from_pydata(m['vertices'],[],m['faces']);o=bpy.data.objects.new(m['name'],me);ref.objects.link(o)
parts=[]
def part(name,verts,faces,material,group):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o['lamp_material']=material;o['lamp_group']=group
 bevel=o.modifiers.new('Machined edge radius','BEVEL');bevel.width=.045;bevel.segments=3
 parts.append(o);return o
# Lamp local frame: Y points out through glass, Z up. Lens is origin.
def lathe(name,profile,material):
 n=40;v=[(r*math.cos(i*math.tau/n),y,r*math.sin(i*math.tau/n)) for y,r in profile for i in range(n)];f=[]
 for row in range(len(profile)-1):
  for i in range(n):j=(i+1)%n;a=row*n+i;b=row*n+j;f.append((a,a+n,b+n,b))
 return part(name,v,f,material,'head')
lathe('Weathered olive body',[(-2.45,.02),(-2.45,.58),(-2.25,.74),(-.5,.74)],'lamp-olive')
lathe('Dark sealing rings',[(-2,.75),(-1.91,.79),(-1.84,.75),(-1.72,.75),(-1.65,.79),(-1.58,.75)],'lamp-rubber')
lathe('Brushed bezel',[(-.55,.74),(-.4,.85),(-.08,.85),(0,.76),(0,.63),(-.12,.63)],'lamp-steel')
lathe('Inset lens',[(-.14,.63),(-.12,.02)],'lamp-lens')
# Flexible lead and sockets are authored by wrist_lamp_mesh.py; no base plate.
# Export only newly authored geometry in local part coordinates.
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();out=[]
for o in parts:
 ev=o.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles();out.append(dict(name=o.name,group=o['lamp_group'],material=o['lamp_material'],vertices=[list(v.co) for v in me.vertices],faces=[list(t.vertices) for t in me.loop_triangles]));ev.to_mesh_clear()
(R/'assets/wrist-lamp/geometry.json').write_text(json.dumps(out))
# Arrange an accurately sized private reference assembly for fit inspection.
for o in parts:
 for v in o.data.vertices:
  x,y,z=v.co;v.co=(15.2+y, -x,4.2+z+(1.0 if o['lamp_group']=='head' else 0))
 if o['lamp_group']=='head':o.location.x=1.0
bpy.ops.wm.save_as_mainfile(filepath=str(R/'work/pipboy-lamp-fit.blend'))
print('Authored',len(out),'parts;',sum(len(m['faces']) for m in out),'triangles; reference excluded from export')
