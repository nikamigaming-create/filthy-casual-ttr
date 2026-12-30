"""Authored Bighorner armor. Executed by build-bighorner-models.py.
Owned reference geometry/textures stay under ignored work/. Public NIFs reference game textures.
"""
from mathutils import Matrix
native=json.loads((R/'work/bighorner/owned-materials/materials.json').read_text())
for key,paths in native.items():
 m=bpy.data.materials.new(key);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.78;bs.inputs['Metallic'].default_value=0 if key=='fo_leather' else .45
 tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(R/'work/bighorner/owned-materials'/(key+'_diffuse.png')));m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
 normal=m.node_tree.nodes.new('ShaderNodeTexImage');normal.image=bpy.data.images.load(str(R/'work/bighorner/owned-materials'/(key+'_normal.png')));normal.image.colorspace_settings.name='Non-Color';nm=m.node_tree.nodes.new('ShaderNodeNormalMap');m.node_tree.links.new(normal.outputs['Color'],nm.inputs['Color']);m.node_tree.links.new(nm.outputs['Normal'],bs.inputs['Normal']);materials[key]=m

# Region-filtered fitting avoids projecting armor onto horns, ears or the open jaw.
weights=json.loads((R/'work/bighorner/weights.json').read_text())
def region(names):
 w=[sum(weights.get(n,{}).get(str(i),0) for n in names) for i in range(len(ref['vertices']))]
 faces=[f for f in ref['faces'] if all(w[i]>.15 for i in f)]
 return BVHTree.FromPolygons([Vector(v) for v in ref['vertices']],faces)
neckbvh=region(['Bip01 Neck','Bip01 Spine3','Bip01 Spine2'])
def regionpoint(tree,origin,direction,fallback,offset):
 h=tree.ray_cast(Vector(origin),Vector(direction),150)
 if h[0] is None:
  p,n,_,_=tree.find_nearest(Vector(fallback))
 else:p,n=h[:2]
 return p+n*offset
# Atlas rectangles are inside real leather/plate islands, never a whole atlas tiled over a part.
rects={'fo_leather':(.425,.29,.17,.22),'fo_metal':(.105,.31,.08,.12),'fo_power':(.395,.37,.17,.17)}
def atlas(o,mat,rect=None):
 x,y,w,h=rect or rects[mat]
 for p in o.data.uv_layers.active.data:
  u,v=p.uv;p.uv=(x+u*w,1-(y+v*h))
def armorgrid(name,fn,nx,ny,mat,variant,bone,thick,rect=None):
 o,_=grid(name,fn,nx,ny,mat,variant,thick);o['bone']=bone;atlas(o,mat,rect)
 if any(k in name for k in ('gorget','Breastplate','shell','greave')):
  for iteration in range(8):
   previous=[v.co.copy() for v in o.data.vertices]
   for j in range(ny+1):
    for i in range(nx+1):
     vi=j*(nx+1)+i;neighbors=[previous[jj*(nx+1)+ii] for jj,ii in ((max(0,j-1),i),(min(ny,j+1),i),(j,max(0,i-1)),(j,min(nx,i+1)))]
     o.data.vertices[vi].co=previous[vi]*.4+sum(neighbors,Vector())*.15
 return o
def armorline(name,pts,r,mat,variant,bone):
 if name in ('Gorget rolled edge','Breastplate rim','Greave folded edge','Shoulder welt','Croup welt'):return None
 o=tube(name,pts,r,mat,variant,6);o['bone']=bone
 # A narrow worn edge strip inside the same original material island.
 uv=o.data.uv_layers.active
 for poly in o.data.polygons:
  for li in poly.loop_indices:
   vi=o.data.loops[li].vertex_index;uv.data[li].uv=((vi//6)/max(1,len(pts)-1),(vi%6)/5)
 atlas(o,mat);return o
def stud(p,side,variant,bone,mat='fo_metal'):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=4,radius=.43,location=p);o=bpy.context.object;o.name='Peened rivet';o.scale=(.4,1,1);o.data.materials.append(materials[mat]);o['variant']=variant;o['material']=mat;o['bone']=bone;parts.append(o);atlas(o,mat)
def radial(y,a,offset=2.0):
 origin=Vector((0,y,65));dr=Vector((math.sin(a),0,math.cos(a)));h=bvh.ray_cast(origin,dr,90)
 if h[0] is None:raise RuntimeError(('Body fitting ray missed',y,a))
 return h[0]+dr*offset
def outline(fn,nu=16,nv=10):
 return [fn(i/nu,0) for i in range(nu+1)]+[fn(1,j/nv) for j in range(1,nv+1)]+[fn(i/nu,1) for i in range(nu-1,-1,-1)]+[fn(0,j/nv) for j in range(nv-1,-1,-1)]+[fn(0,0)]

for variant,mat,thick,offset in [('light','fo_leather',.65,1.4),('reinforced','fo_metal',.9,2.0),('heavy','fo_power',1.35,1.7)]:
 # Complete barding: broad barrel sides, belly, croup and shoulders with articulated neck and legs.
 # The seat channel is open: all sets fit beneath the separate saddle without crossing its fenders.
 for side in (-1,1):
  def barrel(u,v):
   y=-26+48*u;rounding=1.5*(abs(2*v-1)**8)*(abs(2*u-1)**8);y-=math.copysign(rounding,u-.5)
   return radial(y,side*(1.25+1.24*v),offset)
  armorgrid('Barrel cuirass',barrel,24,12,mat,variant,'Bip01 Spine1',thick)
  armorline('Turned barrel edge',outline(barrel),.22,mat,variant,'Bip01 Spine1')
  for u,v in ((.04,.12),(.96,.12),(.04,.9),(.96,.9)):
   p=Vector(barrel(u,v));p.x+=side*.65;stud(p,side,variant,'Bip01 Spine1')
  # Shoulder wings stop above the elbow and articulate with the chest.
  def shoulder(u,v):return radial(24+15*u,side*(.26+1.9*v),offset+1.2+1.2*math.sin(math.pi*u)*math.sin(math.pi*v))
  armorgrid('Shoulder shell',shoulder,12,16,mat,variant,'Bip01 Spine3',thick)
  armorline('Shoulder welt',outline(shoulder),.28,mat,variant,'Bip01 Spine3')
  def rump(u,v):return radial(-40+12*u,side*(.2+1.8*v),offset+.7)
  armorgrid('Croup shell',rump,10,14,mat,variant,'Bip01 Pelvis',thick)
  armorline('Croup welt',outline(rump),.23,mat,variant,'Bip01 Pelvis')
  # Cheek protection stays below the eye and above the moving jaw.
  def cheek(u,v):
   y=63+15*u;z=80+4*v;return(flank(side,y,z,offset*.65),y,z)
  armorgrid('Cheek guard',cheek,12,6,mat,variant,'Bip01 Head',thick*.7)
  armorline('Cheek rim',outline(cheek),.17,mat,variant,'Bip01 Head')
  # Shaped horn shields follow the curved outer horn face, leaving the natural tip exposed.
  def horn(u,v):
   a=-1.5+2.9*u;radius=14.6+6.6*v;y=51+radius*math.sin(a);z=101+radius*math.cos(a)
   hit=bvh.ray_cast(Vector((side*60,y,z)),Vector((-side,0,0)),50)
   if hit[0] is None:
    p,_,_,_=bvh.find_nearest(Vector((side*22,y,z)));return(p.x+side*1.0,p.y,p.z)
   return(hit[0].x+side*1.1,y,z)
  armorgrid('Curved horn shield',horn,28,5,mat,variant,'Bip01 Head',thick*.65)
  armorline('Horn shield rolled edge',outline(horn,28,5),.18,mat,variant,'Bip01 Head')
  for u in (.14,.5,.86):
   p=Vector(horn(u,.5));p.x+=side*.6;stud(p,side,variant,'Bip01 Head')
 for side in (-1,1):
  def gorget(u,v):
   y=39+10*u;z=65+14*v;return regionpoint(neckbvh,(side*60,y,z),(-side,0,0),(side*16,y,z),2.0)
  armorgrid('Neck gorget',gorget,10,12,mat,variant,'Bip01 Neck',thick*.7)
  armorline('Gorget rolled edge',outline(gorget),.18,mat,variant,'Bip01 Neck')
 # Dorsal forehead cap leaves eyes, nose, ears and horn roots clear.
 def head(u,v):
  y=56+27*v;x=(2*u-1)*(7.3-2.9*v);return(x,y,top(x,y)+1.25)
 armorgrid('Brow chanfron',head,12,18,mat,variant,'Bip01 Head',thick*.75)
 armorline('Brow edge',outline(head),.18,mat,variant,'Bip01 Head')
 # Low chest apron fits the throat underside and moves with the chest.
 def chest(u,v):
  x=(2*u-1)*(11-3*v);z=54+17*v
  return regionpoint(neckbvh,(x,90,z),(0,-1,0),(x,42,z),offset)
 armorgrid('Breastplate',chest,12,12,mat,variant,'Bip01 Spine3',thick)
 armorline('Breastplate rim',outline(chest),.24,mat,variant,'Bip01 Spine3')
 # Lower limbs use their own native bones. Joint gaps are intentional.
 bones=json.loads((R/'work/bighorner/bones.json').read_text())
 for side,hand in ((-1,'L'),(1,'R')):
  for limb,start,end in [('front','Forearm','Hand'),('rear','Calf','Foot')]:
   bn='Bip01 '+hand+' '+start;en='Bip01 '+hand+' '+end
   a=Vector(bones[bn][3][:3]);b=Vector(bones[en][3][:3]);axis=(b-a).normalized();along=axis.cross(Vector((1,0,0))).normalized();outward=Vector((side,0,0))
   def greave(u,v):
    c=a.lerp(b,.12+.66*v);ang=-1.35+2.7*u;dr=outward*math.cos(ang)+along*math.sin(ang);hit=bvh.ray_cast(c+dr*16,-dr,24)
    return (hit[0] if hit[0] else c+dr*5)+dr*(1.3+thick*.5)
   armorgrid(limb+' greave '+hand,greave,12,10,mat,variant,bn,thick*.7)
   armorline('Greave folded edge',outline(greave),.17,mat,variant,bn)
 # Power set adds cast ribs and recessed service housings, with original oxidized power-armor finish.
 if variant=='heavy':
  for side in (-1,1):
   for y in (-22,-16,-10):
    pts=[radial(y,side*(1.4+.6*i/10),offset+1.8) for i in range(11)]
    armorline('Cast cooling rib',pts,.42,mat,variant,'Bip01 Spine1')
   # Deliberately short external pressure line between adjacent chest fittings.
   pts=[radial(28+6*i/16,side*(.6+.3*math.sin(math.pi*i/16)),offset+3.0) for i in range(17)]
   armorline('Protected pressure line',pts,.65,mat,variant,'Bip01 Spine3')

# Detachable panniers, not welded to saddle or armor. Independent inventory form and attachment.
for side in (-1,1):
 center=Vector((side*32.5,-28,63))
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name='Rounded leather pannier';o.dimensions=(8,17,18);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(materials['fo_leather']);o['variant']='bags';o['material']='fo_leather';o['bone']='Bip01 Pelvis';parts.append(o)
 for p in o.data.polygons:p.use_smooth=True
 bevel=o.modifiers.new('Soft stuffed leather corners','BEVEL');bevel.width=2.2;bevel.segments=4;norm=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');atlas(o,'fo_leather')
 def flap(u,v):
  y=-35.5+15*u;x=side*(32+5.5*math.sin(math.pi*.5*v));z=73-8*v;return(x,y,z)
 armorgrid('Pannier curved flap',flap,10,8,'fo_leather','bags','Bip01 Pelvis',.6,rect=(.42,.55,.17,.16))
 armorline('Pannier stitched edge',outline(flap),.17,'fo_leather','bags','Bip01 Pelvis')
 for y in (-32,-24):
  armorline('Pannier closure',[(side*37.7,y,69),(side*37.9,y,64)],.55,'fo_leather','bags','Bip01 Pelvis')
  armorline('Pannier buckle',[(side*38,y-1,65),(side*38,y+1,65),(side*38,y+1,63),(side*38,y-1,63),(side*38,y-1,65)],.20,'fo_metal','bags','Bip01 Pelvis')

# One continuous load-bearing yoke joins both panniers over the croup.
# It belongs to the bags, not the saddle, so the bags can be worn independently.
def pannier_yoke(u,v):
 x=(2*u-1)*32.5;y=-30.4+4.8*v
 if abs(x)<=22:z=top(x,y)+3.2
 else:
  edge=top(math.copysign(22,x),y)+3.2;t=(abs(x)-22)/10.5;z=edge*(1-t)+73.5*t
 return(x,y,z)
armorgrid('Continuous pannier support yoke',pannier_yoke,32,4,'fo_leather','bags','Bip01 Pelvis',.65,rect=(.05,.70,.35,.065))
for side in (-1,1):
 for y in (-34,-22):
  armorline('Pannier mounting loop',[(side*29,y,73),(side*29,y,76),(side*32.5,y,75),(side*32.5,y,72)],.5,'fo_leather','bags','Bip01 Pelvis')
