"""Easy Peasy Robot • editable rigid character. Run through build_model.py."""
from pathlib import Path
import json
import math
import sys
from math import sin, cos, pi, tau, sqrt, radians
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parent))
from patina import swatch

work=Path(sys.argv[sys.argv.index('--')+1])
rig=json.loads((work/'joints.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1/70
scene.render.fps=30
# sRGB, metalness, roughness, texture family, emission
palette={
    'Enamel':('839fa0',.16,.77,'steel',.015),
    'Lip':('93b4b8',.18,.74,'steel',.028),
    'Iron':('506f77',.23,.73,'steel',.009),
    'Gasket':('1a282a',.1,.8,'steel',.001),
    'Ink':('07090b',0,.94,'matte',0),
    'Pupil':('040604',0,.97,'matte',0),
    'Lens':('fff376',.03,.31,'matte',.82),
    'Ivory':('f2e8a2',.03,.68,'matte',.19),
    'Brass':('d19a4e',.62,.36,'steel',.045),
    'Buckle':('b4b2a7',.71,.34,'steel',.045),
    'Felt':('664e47',0,.94,'felt',.018),
    'FeltEdge':('a4754b',0,.78,'leather',.025),
    'Hide':('40281f',.02,.68,'leather',.02),
    'Canvas':('c9a16b',.01,.74,'canvas',.03),
    'Thread':('d2af76',0,.77,'canvas',.025),
    'Denim':('2a4c72',0,.89,'denim',.02),
    'Fade':('426b8f',0,.85,'denim',.03),
    'Hem':('1c334e',0,.92,'denim',.01),
    'Scarlet':('a33e34',.01,.86,'canvas',.03),
    'Fold':('742720',.01,.75,'canvas',.03),
    'Print':('e5b897',0,.87,'canvas',.035),
}
def linear(v):
    c=v/255
    return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
materials={}
for key,(rgb,metallic,rough,tex,emission) in palette.items():
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    rgba=tuple(linear(v) for v in bytes.fromhex(rgb))+(1,)
    mat.diffuse_color=rgba
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=rgba
    bs.inputs['Metallic'].default_value=metallic
    bs.inputs['Roughness'].default_value=rough
    if key in ('Ink','Pupil'):bs.inputs['Specular IOR Level'].default_value=0
    bs.inputs['Emission Color'].default_value=rgba
    bs.inputs['Emission Strength'].default_value=emission
    if tex!='matte':
        pixels,_=swatch(*palette[key])
        n=pixels.shape[0]
        tile=bpy.data.images.new(key+' • worn',width=n,height=n,alpha=False,float_buffer=False)
        px=pixels[::-1].astype(np.float32)/255.
        px[:,:,:3]=np.where(px[:,:,:3]<.04045,px[:,:,:3]/12.92,((px[:,:,:3]+.055)/1.055)**2.4)
        tile.pixels.foreach_set(px.ravel())
        tile.update()
        tile.pack()
        nodes=mat.node_tree.nodes
        links=mat.node_tree.links
        image=nodes.new('ShaderNodeTexImage')
        image.image=tile
        image.location=(-760,360)
        wear=nodes.new('ShaderNodeVertexColor')
        wear.layer_name='Edge wear'
        wear.location=(-700,10)
        mix=nodes.new('ShaderNodeMixRGB')
        mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1
        mix.location=(-370,250)
        links.new(image.outputs[0],mix.inputs[1])
        links.new(wear.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],bs.inputs['Base Color'])
        bump=nodes.new('ShaderNodeBump')
        bump.location=(-350,-100)
        bump.inputs['Strength'].default_value=.21
        bump.inputs['Distance'].default_value=.112
        links.new(image.outputs[0],bump.inputs['Height'])
        links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    materials[key]=mat

def collection(name):
    group=bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group

pivots=collection('01 • Rig | FNV rigid pivots')
geo=collection('02 • Pete | metal & cloth')
studio=collection('03 • Studio')
gizmos={}
parts=[]
def center(name):return Vector(rig[name]['origin'])
def control(name,origin,owner=None):
    if owner:
        rig[name]=dict(parent=owner,origin=list(origin))
    obj=bpy.data.objects.new('FCEP_'+name,None)
    pivots.objects.link(obj)
    obj.empty_display_type='PLAIN_AXES'
    obj.empty_display_size=1.4
    obj.location=origin
    gizmos[name]=obj
    return obj

for name,joint in rig.items():control(name,joint['origin'])
for name,pos,parent in [
    ('Jaw',(0,0,114.55),'Head'),('Gaze',(0,16.7,129.4),'Head'),
    ('Lids',(0,16.8,133.18),'Head'),('Grin',(0,0,117.5),'Head'),
    ('BrowL',(-4.1,16.64,133.24),'Head'),('BrowR',(4.1,16.64,133.24),'Head')]:
    control(name,pos,parent)

def mesh(name,mat,vs,fs,*,smooth=True,bevel=0):
    data=bpy.data.meshes.new(name)
    data.from_pydata(vs,[],fs)
    bm=bmesh.new()
    bm.from_mesh(data)
    if bevel:
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=3,affect='EDGES',clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for f in bm.faces:f.smooth=smooth
    if smooth:
        for e in bm.edges:
            if len(e.link_faces)==2 and e.calc_face_angle()>radians(48):e.smooth=False
    bm.to_mesh(data)
    bm.free()
    data.materials.append(materials[mat])
    data.update()
    obj=bpy.data.objects.new(name,data)
    geo.objects.link(obj)
    obj.parent=gizmos[part]
    obj.location=-center(part)
    parts.append((part,obj,mat))
    return obj

def surface(name,mat,rows,**kwargs):
    n=len(rows[0])
    assert all(len(r)==n for r in rows)
    vs=[v for row in rows for v in row]
    fs=[tuple(range(n-1,-1,-1))]
    for m in range(len(rows)-1):
        for i in range(n):
            a=m*n+i
            b=m*n+(i+1)%n
            fs.append((a,b,b+n,a+n))
    fs.append(tuple(range(len(vs)-n,len(vs))))
    return mesh(name,mat,vs,fs,**kwargs)

def circle(n):
    return [tau*i/n for i in range(n)]

def spin(name,mat,rows,n=36):
    return surface(name,mat,[[(rx*cos(t),ry*sin(t)+y,z) for t in circle(n)] for z,rx,ry,y in rows])

def ball(name,mat,c,r,n=20,k=10):
    if isinstance(r,(int,float)):r=(r,r,r)
    angles=[(i/k-.5)*pi for i in range(1,k)]
    angles=[-pi/2+.012]+angles+[pi/2-.012]
    return surface(name,mat,[[(c[0]+r[0]*cos(a)*cos(t),c[1]+r[1]*cos(a)*sin(t),c[2]+r[2]*sin(a)) for t in circle(n)] for a in angles])

def tube(name,mat,path,rad,n=10):
    path=[Vector(p) for p in path]
    rows=[]
    prev=None
    for i,p in enumerate(path):
        axis=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        if prev is None:prev=axis.orthogonal().normalized()
        normal=prev-axis*axis.dot(prev)
        if normal.length<.001:normal=axis.orthogonal()
        normal.normalize()
        other=axis.cross(normal)
        prev=normal
        radius=rad[i] if isinstance(rad,(list,tuple)) else rad
        rows.append([p+(normal*cos(t)+other*sin(t))*radius for t in circle(n)])
    return surface(name,mat,rows)

def barrel(name,mat,a,b,r,n=24,edge=.1):
    a,b=Vector(a),Vector(b)
    ra,rb=(r,r) if isinstance(r,(int,float)) else r
    d=(b-a)
    amount=min(.32,edge/d.length)
    rim=min(ra*.35,rb*.35,edge)
    return tube(name,mat,[a,a+d*amount,b-d*amount,b],[ra-rim,ra,rb,rb-rim],n)

def box(name,mat,at,size,edge=.12,rotation=None):
    corners=[Vector((x*size[0],y*size[1],z*size[2]))*.5 for z in (-1,1) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
    vs=[Vector(at)+(rotation@p if rotation else p) for p in corners]
    return mesh(name,mat,vs,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,i+4) for i in range(4)],bevel=edge)

def patch(name,mat,grid,back=(0,-.22,0),**kwargs):
    m,n=len(grid),len(grid[0])
    vs=[Vector(p) for row in grid for p in row]
    vs+= [p+Vector(back) for p in vs]
    fs=[]
    for i in range(m-1):
        for j in range(n-1):
            a=i*n+j
            fs.extend([(a,a+1,a+n+1,a+n),tuple(k+m*n for k in (a,a+n,a+n+1,a+1))])
    edge=list(range(n))+[i*n+n-1 for i in range(1,m)]+list(reversed(range((m-1)*n,m*n-1)))+[i*n for i in range(m-2,0,-1)]
    for a,b in zip(edge,edge[1:]+edge[:1]):fs.append((a,b,b+m*n,a+m*n))
    return mesh(name,mat,vs,fs,**kwargs)

def rim(name,mat,c,r,thick,profile=lambda t:0):
    pts=[(c[0]+cos(t)*r[0],c[1]+sin(t)*r[1],c[2]+profile(t)) for t in circle(56)]
    tube(name,mat,pts+[pts[0]],thick,8)

def eased(x,exp):return math.copysign(abs(x)**exp,x)
def shield(name,mat,c,width,height,depth,roll=.5,p=.56):
    # A rolled, rounded-rectangular bezel in the X-Z plane
    rows=[]
    for dy,b in ((-depth,roll),(-depth+roll,0),(-roll,0),(-.2*roll,.32*roll),(0,roll)):
        rows.append([(c[0]+(width*.5-b)*eased(cos(t),p),c[1]+dy,
                      c[2]-(height*.5-b)*eased(sin(t),p)) for t in circle(52)])
    return surface(name,mat,rows)

# Measurements in ratios of the shell diameter. Chin to dome 1.73, visor
# height .54 and centre .90 above the chin. Set the mouth back under the lip.
part='Head'
D=21.8
R=.5*D
chin=109.5
def head_ring(z,r,inset):
    # Carry the circular sides through the step. Only the muzzle recedes.
    return [(r*cos(t),r*sin(t)-inset*max(0,sin(t))**1.18,z) for t in circle(72)]
surface('Bullet head','Enamel',[head_ring(*row) for row in [
    (108.7,10.19,2.11),(109.49,10.6,2.11),(111.4,10.82,2.11),
    (119.56,10.88,2.11),(119.68,10.9,1.86),(119.72,10.9,.3),
    (120.07,10.9,0),(136.42,10.9,0),
    *[(136.42+R*sin(i*pi/24),R*cos(i*pi/24),0) for i in range(1,12)]]])
rim('Lower edge','Iron',(0,-1.02,109.55),(10.48,9.57),.145)
tube('Overbite','Ink',[(10.92*cos(t),10.92*sin(t),119.82) for t in
                       [pi*(.21+.58*i/40) for i in range(41)]],.104,8)

# Broad single-piece metal eye hood. Both round lenses sit behind the
# opening. The moving upper plates slide down over them for the squint.
shield('Visor outline','Enamel',(0,15.76,129.16),26.45,12.1,10.96,1.04,.73)
shield('Visor hood','Lip',(0,16.04,129.16),26.13,11.89,10.81,.9,.73)
shield('Black eye socket','Ink',(0,16.28,129.32),21.16,8.45,.68,.16,.69)
def clipped_lens(side):
    # Round lens clipped top and bottom by the single common aperture.
    rows=[]
    for y,r in ((16.17,4.24),(16.3,4.4),(16.58,4.32)):
        row=[]
        for t in circle(56):
            x=side*4.31+r*cos(t)
            z=129.27+min(3.43,max(-3.8,r*sin(t)))
            row.append((x,y,z))
        rows.append(row)
    surface('Lemon eye','Lens',rows)
for side in (-1,1):
    x=side*4.32
    clipped_lens(side)
    part='Gaze'
    box('Square pupil','Pupil',(side*3.97,16.81,128.98),(1.83,.4,1.83),.14)
    part='BrowL' if side<0 else 'BrowR'
    # The black upper lid is part of the well, not a separate eyebrow.
    box('Half lid','Ink',(x,16.97,132.36),(8.48,.225,1.67),.1,
        Quaternion((0,1,0),-.026*side))
    part='Head'
tube('Lens divider','Ink',[(0,16.62,125.68),(0,16.65,132.5)],.105,8)
part='Lids'
for side in (-1,1):
    shield('Shutter','Ink',(side*4.32,17.13,129.34),9.61,8.28,.39,.13,.78)
part='Head'

# Curved three-row tooth grid. The lower row moves independently to reveal
# the dark cavity. Rounded endcaps follow the cylinder into a side silhouette.
def tooth_pt(u,v,lift):
    z=116.16+v+.39*u*u
    a=u*1.05
    return ((10.94+lift)*sin(a),(8.79+lift)*cos(a),z)
def round_end(u):
    return 3.71*sqrt(max(.0005,1-max(0,(abs(u)-.68)/.32)**2))
def grill(name,bottom,top,d):
    us=[i/32 for i in range(-32,33)]
    patch(name,'Ink',[[tooth_pt(u,round_end(u)*v,d) for u in us]
                      for v in (bottom,(bottom+top)*.5,top)],back=(0,-.44,0))
grill('Mouth recess',-1,1,.135)
part='Jaw'
grill('Sliding dark edge',-1,.2,.21)
for row in range(3):
    part='Jaw' if row==0 else 'Grin'
    for col in range(6):
        cells=[]
        for side in (0,.5,1):
            path=[]
            for j in range(13):
                u=(col+(j/12*.93+.035))/3-1
                limit=round_end(u)-.205
                z=min(limit,max(-limit,(row-1)*2.396+(side-.5)*2.145))
                path.append(tooth_pt(u,z,.315))
            cells.append(path)
        # Keep triangles at the curved ends well-conditioned.
        for j in range(13):
            lo,mid,hi=[p[j][2] for p in cells]
            if hi-lo<.045:
                for k in range(3):
                    p=cells[k][j]
                    cells[k][j]=(*p[:2],mid+(k-1)*.026)
        patch('Tooth','Ivory',cells,back=(0,-.266,0))
part='Head'
# Silhouette from the two hats. Upturned torn felt, dented crown, low
# front lip and a high rear brim. Leave the antenna clearly in silhouette.
def tilt(t):
    return -1.76*sin(t)+.67*cos(t)+.62*sin(3*t+.47)
def brim(t,u):
    c,s=cos(t),sin(t)
    wear=1-.21*math.exp(-((t-.75)/.086)**2)-.131*math.exp(-((t-.48)/.057)**2)
    rise=(6.78*c**6+1.22*max(-s,0)-1.12*s+.71*sin(3*t)+2.13*max(c,0)**2)*u*u
    return ((10.9+14.7*u)*c*(1+(wear-1)*u**2),(10.74+9.56*u)*s*(1+(wear-1)*u**2),
            139.96+tilt(t)+rise-19.3*(1-wear)*u*u)
angles=circle(116)
rows=[]
for u,off in ((0,-.69),(.35,-.71),(.8,-.76),(.99,-.59),(1,-.3),(.99,.02),(.8,.05),(.35,.01),(0,0)):
    rows.append([Vector(brim(t,u))+Vector((0,0,off)) for t in angles])
surface('Turned up brim','Felt',rows)
tube('Rolled felt piping','FeltEdge',[Vector(brim(t,1))+Vector((0,0,-.27)) for t in angles+[0]],.211,9)
rows=[]
for z,r,crease in ((137.3,11.13,0),(138.87,11.74,0),(143.03,11.67,.29),(152.56,10.39,.78),
                   (155.23,9.84,.88),(157.73,8.6,1),(157.33,7.5,1),(155.9,6.1,.94),
                   (154.3,4.65,.71),(153.91,3.5,.22),(153.81,1.59,0)):
    row=[]
    for t in angles:
        c,s=cos(t),sin(t)
        dent=1-crease*.19*(sin(2*t)**2)*max(s,0)
        row.append((r*c*dent+.55*crease,r*s*1.04*dent-.26,
                    z+tilt(t)*.68+crease*(2.16*cos(2*t+.34)+1.07*sin(3*t-.65))))
    rows.append(row)
surface('Weathered cattleman crown','Felt',rows)
surface('Hatband','Hide',[[(r*cos(t),r*1.038*sin(t)-.26,z+tilt(t)*.69) for t in angles]
                          for z,r in ((138.65,11.88),(138.96,12.02),(141.48,11.89),(141.63,11.8))])
for t in circle(12):
    ball('Concho','Brass',(12*cos(t),12.34*sin(t)-.26,140.22+tilt(t)*.66),(.32,.32,.32),10,5)
for i in range(4):
    a=1.96+i*.069
    tube('Repair stitch','Canvas',[(11.43*cos(a),11.85*sin(a)-.25,143.41+.16*i),
        (11.24*cos(a+.045),11.57*sin(a+.045)-.27,144.81+.16*i)],.118,6)
ball('Antenna base','Enamel',(0,0,154.15),(2.25,2.25,1.55))
barrel('Aerial','Iron',(0,0,154.21),(0,0,164.95),(1.04,.59))
ball('Antenna ball','Lip',(0,0,165.46),1.83,28,15)
# One deep, unbroken barrel. Its top and bottom measure 1.70 and 1.31
# head diameters, starting from the proportions in the two costume frames.
part='Spine2'
def radius(z):return 14.21+(z-64.3)*.116
def drum(z,r):return z,r,r*.968,.13
spin('Barrel chest','Enamel',[drum(z,radius(z)) for z in (64.3,75,89,101.36)]+[
     drum(101.77,18.42),drum(102.23,18.26),drum(108.83,11.77),drum(109.32,10.43)],64)
spin('Swivel neck','Enamel',[drum(107,10.25),drum(108.8,10.46),drum(112.15,10.41)],48)
rim('Shoulder line','Gasket',(0,.13,101.59),(18.5,17.94),.142)
rim('Barrel foot','Gasket',(0,.13,64.38),(14.28,13.81),.2)
spin('Blue dungarees','Denim',[drum(z,radius(z)+off) for z,off in
      ((64.15,.13),(65.03,.26),(80.45,.24),(80.96,.26),(81.12,.16))],64)
rim('Waistband','Hem',(0,.13,80.86),(16.45,15.95),.19)

def chest(x,z,layer=0):
    r=radius(z) if z<=101.7 else 18.48-(z-101.7)*.97
    return (x,.13+.968*sqrt(max(.02,r*r-x*x))+layer,z)
def panel(name,mat,rows,depth):
    grid=[[chest((j/32*2-1)*r,z,depth) for j in range(33)] for z,r in rows]
    patch(name,mat,grid)
    return grid
front=panel('High denim bib','Denim',[(79.26,15),(81,15.83),(82.26,14.27),
            (84.56,12.1),(87.4,11.3),(96.2,11.65)],.38)
tube('Piped bib top','Hem',front[-1],.222)
for side in (-1,1):
    tube('Cutaway side','Hem',[r[0 if side<0 else -1] for r in front],.226)
    # The canvas runs over the shoulder bevel and around to the back.
    x=side*9.61
    rows=[]
    for z,mid in ((92.7,9.45),(96,9.61),(99,9.84),(101.76,9.96),
                  (103.3,9.98),(105.96,9.92),(107.68,9.45),(108.94,8.92)):
        rows.append([chest(side*(mid+1.68*j/4),z,.62) for j in range(-4,5)])
    for mid,y,z in ((8.89,3.81,109.42),(8.89,-.4,109.6),(9.36,-5.86,109.12)):
        rows.append([(side*(mid+1.68*j/4),y,z) for j in range(-4,5)])
    for mid,z in ((9.8,107.3),(9.98,104.6),(9.96,101.74),(8.2,96),(5.67,88),(3,80)):
        rows.append([(px,.17-py,pz) for px,py,pz in [chest(side*(mid+1.68*j/4),z,.49) for j in range(-4,5)]])
    patch('Canvas suspenders','Canvas',rows,back=(0,-.27,-.19))
    for j in (0,-1):tube('Strap edge','FeltEdge',[r[j] for r in rows],.113,7)
    q=Quaternion((0,0,1),-side*radians(32))
    origin=Vector(chest(x,95.43,1.07))
    box('Leather tab','Hide',origin+Vector((0,0,-1.34)),(3.68,.54,4.77),.31,q)
    for k in (-1,1):
        box('Adjuster','Buckle',origin+q@Vector((0,.32,k*1.19)),(4.61,.56,.5),.149,q)
        box('Adjuster','Buckle',origin+q@Vector((k*2.095,.32,0)),(.5,.56,2.63),.149,q)
    box('Buckle tongue','Brass',origin+q@Vector((0,.63,.48)),(.32,.31,1.51),.11,q)
    p=origin+q@Vector((0,.24,-3.16))
    barrel('Brass button','Brass',p,p+q@Vector((0,.4,0)),.82,22,.132)
    tube('Side seam','Hem',[(side*(radius(z)+.28),.13,z) for z in (64.21,71.5,81.2)],.182)
    ball('Shoulder socket','Enamel',(side*17.23,1.35,95.45),(4.23,6.21,6.12),32,16)
    tube('Socket outline','Iron',[(side*(17.83+.612*cos(t)-.83*sin(t)**2),
         1.35+6.16*sin(t),95.45+6.06*cos(t)) for t in circle(40)+[0]],.163)
# Keep the familiar centred chest door, with a working-clothes finish.
door=panel('Pocket door','Denim',[(68.7,8.35),(72,8.81),(78,9.19),(81.42,9.51),
            (85,9.68),(91.37,10.02)],.735)
for edge in (door[0],door[-1],*( [r[j] for r in door] for j in (0,-1) )):
    tube('Door reveal','Ink',edge,.199)
    tube('Pocket topstitch','Thread',[(x*.958,y+.21,z+(79.5-z)*.038) for x,y,z in edge],.068,6)
ball('Hatch pull','Brass',chest(-8.33,80.67,1.04),(.842,.741,1.04))
# Drape from the front of the neck to the barrel without swallowing the chin.
rows=[]
for z,r,flare in ((105.2,13.87,.2),(106.18,14.22,.94),(107.27,13.76,.7),
                  (108.88,12.54,.23),(110.54,12.09,.1),(111.21,11.91,0),(111.26,10.18,0)):
    rows.append([(r*cos(t),(r+flare*.7)*sin(t),z-.87*sin(t)+.64*cos(t)-.38*cos(2*t)
                  -max(0,sin(t))*(flare*1.71+1.41)) for t in circle(56)])
surface('Neckerchief','Scarlet',rows)
def kerchief(u,v):
    x=u*(12.22*(1-v)+.08)+4.94*v
    z=109.08-16.21*v-1.3*u-.31*(1-u*u)*(1-v)
    y=chest(x,z,1.52+.45*sin(6*v+1.75*u)*(1-v))[1]
    return x,y,z
grid=[[kerchief(i/15-1,j/14) for i in range(31)] for j in range(15)]
patch('Pointed bandana','Scarlet',grid,back=(0,-.84,0))
for side in (-1,1):
    tube('Bound edge','Fold',[kerchief(side,t/16) for t in range(17)],.19,8)
    tube('Bandana weave','Print',[kerchief(side*.89,t/16) for t in range(2,15)],.069,6)
for i in range(2):
    tube('Drape','Fold',[kerchief(k/10,(i+1)*.163+(k/10)**2*.046+.152*k/10)
                          for k in range(-8,9)],.153,7)
ball('Scarf knot','Scarlet',(-11.48,-3.88,108.78),(3.18,2.84,2.97))
for i in (-1,1):
    patch('Tied end','Scarlet',[[(-11,-4,108.45+j) for j in (-1,1)],
          [(-15.83,-5,109.14+i*2.14+j*1.87) for j in (-1,1)],
          [(-20.14,-4.58,108.29+i*3.56+j*.12) for j in (-1,1)]],back=(0,-1,0))
part='Pelvis'
spin('Seat','Denim',[(60.66,8.81,7.84,.46),(62.95,12.47,10.63,.46),(65,13.65,11.7,.46),
     (67,13.76,12.1,.46),(71,13.25,12.16,.46),(75.71,11.76,10.63,.46)],44)
hose_pose={}
hand_pose={}
for side,s in (('L',-1),('R',1)):
    part=side+'Thigh'
    hip=center(part)
    knee=center(side+'Calf')
    ankle=center(side+'Foot')
    def pipeleg(a,b,r1,r2):
        d=b-a
        vec=d.normalized()
        u=Vector((s,0,0))
        tube('Trouser leg','Denim',[a,a+d*.15,a+d*.66,b],[r1-.18,r1,r1*.34+r2*.66,r2],30)
        tube('Denim welt','Fade',[a+u*r1,a+d*.62+u*(.38*r1+.62*r2),b+u*r2],.122,7)
        for t in (.32,.66):
            a1=a+d*t
            rad=(1-t)*r1+t*r2
            barrel('Denim seam','Hem',a1-vec*.09,a1+vec*.09,rad+.062,28,.05)
    ball('Hip','Denim',hip,6.96)
    pipeleg(hip,knee,6.53,5.44)
    ball('Knee','Denim',knee,5.53,28,15)
    part=side+'Calf'
    pipeleg(knee,ankle,5.37,5.23)
    barrel('Turned cuff','Fade',ankle+Vector((0,0,.74)),ankle+Vector((0,0,4.26)),(5.87,5.75),32,.29)
    barrel('Cuff edge','Hem',ankle+Vector((0,0,.62)),ankle+Vector((0,0,1.12)),5.96,32,.15)
    part=side+'Foot'
    # Wide inverted cups. Move the centres out just enough to clear each other.
    def boot(rows,mat):
        surface('Domed boot',mat,[[ankle+Vector((s*1.6+7.83*cos(t)*f,4.32+10.87*sin(t)*f,z))
                                  for t in circle(40)] for z,f in rows])
    boot([(-7.08,.94),(-6.75,1),(-5.75,1)],'Gasket')
    boot([(-5.94,1),(-5.22,.992),(-3,.93),(-1.31,.81),(.21,.66),(1.31,.42),(1.96,.18)],'Enamel')
    ball('Ankle','Iron',ankle,(4.76,5.1,4.21))

    shoulder=Vector((s*19.24,1.35,95.45))
    elbow=center(side+'Forearm')
    wrist=center(side+'Hand')
    def link(t):
        m=2*elbow-(shoulder+wrist)*.5
        return shoulder.lerp(m,t).lerp(m.lerp(wrist,t),t)
    # Twelve overlapping, round-ended sublinks carry five narrow seam rings.
    # +Z is the tangent axis of all links, bells and fingers.
    for j in range(13):
        t=j/12
        p=link(t)
        part=side+'Hose%02d'%j
        control(part,p,side+('UpperArm' if j<6 else 'Forearm'))
        hose_pose[part]=(link(t+.01)-link(t-.01)).normalized()
        r=3.053+.013*(j%2)
        profile=[(-5.11,.16),(-4.54,1.81),(-3.56,2.72),(-2.49,r),
                 (2.49,r),(3.56,2.72),(4.54,1.81),(5.11,.16)]
        if j==12:profile=profile[:4]+[(.2,r)]
        surface('Arm tube','Iron',[[p+Vector((a*cos(t),a*sin(t),h)) for t in circle(24)] for h,a in profile])
        if j in (2,4,6,8,10):
            barrel('Hose seam','Gasket',p-Vector((0,0,.129)),p+Vector((0,0,.129)),3.176,26,.046)
    part=side+'Hand'
    axis=((center(side+'Finger1')+center(side+'Finger3'))*.5-wrist).normalized()
    hand_pose[part]=axis
    def local_spin(label,mat,p,profile):
        surface(label,mat,[[p+Vector((a*cos(t),a*sin(t),h)) for t in circle(26)] for h,a in profile])
    local_spin('Bell hand','Enamel',wrist,[(-.89,2.94),(-.68,3.21),(.11,3.44),
                            (4.97,5.22),(5.81,5.39),(6.03,5.33),(6.24,4.92)])
    for h,r in ((-.41,3.42),(5.94,5.437)):
        barrel('Cuff line','Gasket',wrist+Vector((0,0,h-.115)),wrist+Vector((0,0,h+.115)),r,26,.05)
    for finger in ('Thumb1','Finger1','Finger3'):
        part=side+finger
        p=center(part)
        local_spin('Rounded digit','Enamel',p,[(-.89,1.37),(-.49,1.665),(3.24,1.69),
                   (3.92,1.52),(4.42,1.13),(4.79,.52),(4.86,.22)])
        local_spin('Finger joint','Iron',p,[(1.43,1.716),(1.67,1.716)])
# Export edit-space mesh corners. Material seams and split normals are retained.
# Game faces and animations are never included.
bpy.context.view_layer.update()
chunks=[]
for name,obj,mat in parts:
    data=obj.data
    data.calc_loop_triangles()
    coords=[(v.co-center(name)) for v in data.vertices]
    loops=data.corner_normals
    shared={}
    verts=[]
    indices=[]
    uv_layer=data.uv_layers.new(name="Grain")
    wear=data.color_attributes.new(name='Edge wear',type='FLOAT_COLOR',domain='POINT')
    shade=[]
    for i,pt in enumerate(coords):
        x,y,z=data.vertices[i].co
        exposed=.5+.26*sin(2*x+.57*y)+.24*cos(3.8*z-1.54*x)
        amount=1.
        if mat in ('Iron','Lip','Enamel','Denim','Canvas','Felt','Scarlet'):
            amount=.954+.046*cos(.26*x+.51*z)
            if obj.name.startswith(('Bell hand','Rounded digit','Domed boot','Arm tube','Shoulder socket')):
                amount-=.12+.14*exposed
            if obj.name.startswith(('Barrel chest','Blue dungarees','Pocket door','Seat','Trouser leg','Domed boot')):
                amount-=.25*max(0,min(1,(86-z)/28))*(.5+.64*exposed)
            if obj.name.startswith(('Barrel chest','Bullet head','Visor hood')):
                if min(abs(z-height) for height in (101.6,109.5,119.6,136.4))<.8:amount-=.193*exposed
        shade.append(amount)
        wear.data[i].color=(amount,amount,amount**1.23,1.)
    for tri in data.loop_triangles:
        face=tri.normal
        omit=max(range(3),key=lambda i:abs(face[i]))
        i,j=((1,2),(0,2),(0,1))[omit]
        idx=[]
        for vi,li in zip(tri.vertices,tri.loops):
            pt=coords[vi]
            norm=loops[li].vector
            span=18 if palette[mat][3]=='steel' else 14
            uv=(pt[i]/span+.37,pt[j]/span+.51)
            uv_layer.data[li].uv=uv
            key=(vi,omit,*(round(x,5) for x in norm))
            if key not in shared:
                shared[key]=len(verts)
                verts.append([round(x,6) for x in (*pt,*norm,uv[0],-uv[1],shade[vi])])
            idx.append(shared[key])
        if len(set(idx))==3:indices.append(idx)
    chunks.append([name,mat,verts,indices])
(work/'parts.json').write_text(json.dumps(dict(rig=rig,parts=chunks,palette=palette),separators=(',',':')))
# Link editable controls only after measuring local vertices.
for name,joint in rig.items():
    parent=joint.get('parent')
    if not parent:
        if name=='Head':parent='Spine2'
        elif name=='Spine2':parent='Pelvis'
        elif name!='Pelvis':
            p=dict(Thigh='Pelvis',Calf='Thigh',Foot='Calf',UpperArm='Spine2',
                   Forearm='UpperArm',Hand='Forearm',Thumb1='Hand',Finger1='Hand',Finger3='Hand')[name[1:]]
            parent=p if p in ('Spine2','Pelvis') else name[0]+p
    if parent:
        gizmos[name].parent=gizmos[parent]
        gizmos[name].location=center(name)-center(parent)
for name,vec in {**hose_pose,**hand_pose}.items():
    obj=gizmos[name]
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=vec.to_track_quat('Z','Y')
for side in 'LR':
    for j,finger in enumerate(('Thumb1','Finger1','Finger3')):
        obj=gizmos[side+finger]
        obj.location=((j-1)*3.45,0,6)
        obj.rotation_euler.y=(j-1)*.11
# Keep the shutters hidden under the upper visor at rest.
gizmos['Lids'].scale=(.001,)*3
scene.world=bpy.data.worlds.new('Studio sky')
scene.world.color=(.14,.165,.22)
scene.render.engine='CYCLES'
scene.cycles.samples=6
scene.cycles.use_denoising=True
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
def aim(obj,location,point):
    obj.location=location
    obj.rotation_euler=(Vector(point)-Vector(location)).to_track_quat('-Z','Y').to_euler()
for label,power,size,location,color in [
        ('Key',400000,113,(62,91,182),(1,.87,.7)),
        ('Fill',180000,122,(-82,64,112),(.64,.83,1)),
        ('Edge',510000,83,(-24,-74,154),(1,.68,.37))]:
    light=bpy.data.lights.new(label,'AREA')
    light.energy=power
    light.shape='DISK'
    light.size=size
    light.color=color
    obj=bpy.data.objects.new(label,light)
    studio.objects.link(obj)
    aim(obj,location,(0,0,97))
cam=bpy.data.cameras.new('Portrait')
camera=bpy.data.objects.new('Portrait',cam)
studio.objects.link(camera)
scene.camera=camera
cam.lens=59
cam.clip_end=1200
aim(camera,(-129,178,125),(0,0,115))
scene.render.resolution_x=820
scene.render.resolution_y=940
scene.render.resolution_percentage=100
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.shading.color_type='MATERIAL'
        space.overlay.show_extras=False
        space.overlay.show_floor=False
        space.region_3d.view_location=(0,0,79)
        space.region_3d.view_distance=217
        space.region_3d.view_rotation=(Vector((0,0,79))-Vector((-49,230,125))).to_track_quat('-Z','Y')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(work.parents[1]/'outputs/Easy-Peasy-Robot.blend'),compress=True)
if '--preview' in sys.argv:
    scene.render.filepath=str(work/'portrait.png')
    bpy.ops.render.render(write_still=True)
print('Easy Peasy •',len(parts),'parts,',sum(len(c[3]) for c in chunks),'triangles.')
