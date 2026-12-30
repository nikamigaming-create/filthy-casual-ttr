"""Blender title models. Each collection is a complete editable wordmark."""
import bpy as b, math, os
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector
out=Path(__file__).resolve().parents[1]/'outputs'
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.render.use_persistent_data=True
s.cycles.samples=5
s.cycles.use_denoising=True
s.render.resolution_x=1800
s.render.resolution_y=1080
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='Standard'
s.world=b.data.worlds.new('Overcast')
s.world.color=(.32,.32,.32)
def paint(name,rgb,emit=0,metal=.12):
    mat=b.data.materials.new(name)
    mat.use_nodes=True
    bs=mat.node_tree.nodes['Principled BSDF']
    color=(*rgb,1)
    bs.inputs['Base Color'].default_value=color
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=.42
    bs.inputs['Emission Color'].default_value=color
    bs.inputs['Emission Strength'].default_value=emit
    return mat
dark=paint('Green black',(.005,.028,.021))
pine=paint('Bottle green',(.008,.085,.05))
red=paint('Vermilion',(.71,.066,.009))
gold=paint('Marigold',(.87,.39,.016),.24)
milk=paint('Cream enamel',(.97,.78,.46),.23)
lamp=paint('Warm glass',(1,.61,.18),2)
b.ops.object.camera_add(location=(0,0,20))
cam=s.camera=b.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=12
for pos,power in [((-4,6,10),740),((5,-3,7),235)]:
    b.ops.object.light_add(type='AREA',location=pos)
    o=b.context.object
    o.data.energy=power
    o.data.shape='DISK'
    o.data.size=7
    o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
def obj(name,data,m,x,y,z):
    o=b.data.objects.new(name,data)
    group.objects.link(o)
    o.location=(x,y,z)
    o.parent=base
    o.data.materials.append(m)
    return o
def plate(points,z,m,bevel=.025,depth=.058):
    data=b.data.meshes.new('Pressed aluminium')
    data.from_pydata([(x,y,0) for x,y in points],[],[list(range(len(points)))])
    o=obj('Sign face',data,m,0,0,z)
    o.modifiers.new('Thickness','SOLIDIFY').thickness=depth
    mod=o.modifiers.new('Edge','BEVEL')
    mod.width=bevel;mod.segments=3
    return o
def arc(x,y,rx,ry,z,m,n=48):
    return plate([(x+rx*cos(i*2*pi/n),y+ry*sin(i*2*pi/n)) for i in range(n)],z,m,.012)
def spark(x,y,r,z,m):
    plate([(x+r*cos(i*pi/8)*(1 if i%4==0 else .46 if i%2==0 else .17),y+r*sin(i*pi/8)*(1 if i%4==0 else .46 if i%2==0 else .17)) for i in range(16)],z,m,.008)
def word(text,font,x,y,z,w,h,m,edge=.012):
    f=b.data.curves.new(text,'FONT')
    f.font=b.data.fonts.load('C:/Windows/Fonts/'+font+'.TTF',check_existing=True)
    f.body=text;f.align_x='CENTER';f.align_y='CENTER'
    f.resolution_u=12
    o=obj(text,f,m,0,0,0)
    b.context.view_layer.update()
    a=[Vector(q) for q in o.bound_box]
    mid=sum(a,Vector())/8
    o.scale=(w/o.dimensions.x,h/o.dimensions.y,1)
    o.location=(x-o.scale.x*mid.x,y-o.scale.y*mid.y,z)
    f.extrude=.045
    f.bevel_depth=edge/max(o.scale.x,o.scale.y)
    f.bevel_resolution=3
    return o
def print3(text,font,x,y,w,h,z,face,shadow):
    word(text,font,x+.075,y-.125,z,w,h,shadow,.025)
    return word(text,font,x,y,z+.117,w,h,face)
for i,name in enumerate(('Neon','Garage','Saloon')):
    group=b.data.collections.new(name)
    s.collection.children.link(group)
    base=b.data.objects.new(name+' pivot',None)
    group.objects.link(base)
    if i==0:
        base.rotation_euler.z=.055
        for r,z,m in [(1,0,dark),(.976,.076,gold),(.945,.15,red),(.871,.23,milk),(.852,.309,pine)]:
            plate([(5.7*r*math.copysign(abs(cos(k*pi/80))**1.39,cos(k*pi/80)),3.28*r*math.copysign(abs(sin(k*pi/80))**1.39,sin(k*pi/80))) for k in range(160)],z,m)
        for j in range(48):
            a=j*pi/24
            arc(5.18*math.copysign(abs(cos(a))**1.39,cos(a)),2.98*math.copysign(abs(sin(a))**1.39,sin(a)),.052,.052,.225,lamp,12)
        print3('Filthy','HARLOWSI',-.05,1.12,5.75,2.45,.44,milk,red)
        for x in (-3.15,3.15):spark(x,.78,.47,.53,gold)
        plate([(-4.9,-1.84),(-4.67,-.03),(4.9,-.03),(4.67,-1.84)][::-1],.68,red)
        print3('CASUALS','GILLUBCD',0,-.88,8.35,1.29,.78,milk,dark)
        spark(0,-2.31,.31,.42,gold)
    elif i==1:
        base.rotation_euler.z=.112
        for j in range(3):
            for sign in (-1,1):
                x=(2.78+.04*j)*sign
                end=(5.3-j*.39)*sign
                y=1.7-j*.53
                pts=[(x,y-.23),(end-.25*sign,y-.23),(end,y+.11),(x,y+.11)]
                plate(pts if sign==1 else pts[::-1],0,red if j==1 else gold)
        print3('Filthy','BRUSHSCI',-.22,1.01,5.95,3.03,.17,gold,red)
        print3('CASUALS','FRAHVIT',0,-1.01,10.48,1.97,.45,milk,red)
        plate([(-5.44,-2.63),(-5.1,-2.24),(4.88,-2.24)],.32,gold)
        spark(3.17,2.16,.52,.4,milk)
    else:
        for r,z,m in [(1,.01,red),(.955,.10,gold),(.93,.19,dark)]:
            plate([(x*r,y*r) for x,y in [(-5.48,-2.06),(-4.93,-2.06),(-4.34,-2.47),(-1.18,-2.47),(0,-3.17),(1.18,-2.47),(4.34,-2.47),(4.93,-2.06),(5.48,-2.06),(5.48,.03),(4.27,.03),(3.62,1.95),(2.44,1.95),(0,3.19),(-2.44,1.95),(-3.62,1.95),(-4.27,.03),(-5.48,.03)]],z,m)
        print3('FILTHY','BERNHC',0,1.04,6.26,1.59,.32,gold,red)
        print3('CASUALS','ROCKEB',0,-1.01,9.89,1.57,.34,milk,red)
        for y in (-2.43,2.4):spark(0,y,.37,.39,gold)
        for x in (-4.51,4.51):spark(x,.81,.62,.27,red)
    for c in s.collection.children:c.hide_render=c!=group
    s.render.filepath=str(out/('Filthy-'+name+'.png'))
    b.ops.render.render(write_still=True)
for c in s.collection.children:c.hide_render=c.name!='Neon';c.hide_viewport=c.hide_render
b.ops.wm.save_as_mainfile(filepath=str(out/'Filthy-Signs.blend'))
