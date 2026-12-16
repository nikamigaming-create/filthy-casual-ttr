"""Original propeller and pilot fittings. The engine loads the installed plane separately."""
from build_flight_controls import N, node, tube, Path

def panel(root,name,center,size,finish="rubber"):
    # Closed slabs with separate face normals and winding in both directions.
    tube(root,name,(0,0,0),(0,0,1),1,finish)
    shape=root.children[root.num_children-1]
    data=shape.data
    points=[];triangles=[]
    for axis in range(3):
        u,v=(axis+1)%3,(axis+2)%3
        for sign in (-1,1):
            i=len(points)
            for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                unit=[0]*3
                unit[axis],unit[u],unit[v]=sign,a,b*sign
                points.append((tuple(center[k]+.5*unit[k]*size[k] for k in range(3)),axis,sign))
            triangles.extend([(i,i+1,i+2),(i,i+2,i+3)])
    data.num_vertices=len(points)
    data.vertices.update_size();data.normals.update_size();data.uv_sets.update_size()
    for i,(point,axis,sign) in enumerate(points):
        vert=data.vertices[i];vert.x,vert.y,vert.z=point
        normal=data.normals[i]
        normal.x,normal.y,normal.z=[sign if k==axis else 0 for k in range(3)]
        uv=data.uv_sets[0][i]
        uv.u,uv.v=[(0,0),(1,0),(1,1),(0,1)][i%4]
    data.set_triangles(triangles)
    data.update_center_radius()
    shape.update_tangent_space()

def tint(parent,rgb,glow=.04):
    shape=parent.children[parent.num_children-1]
    mat=next(m for m in shape.properties if isinstance(m,N.NiMaterialProperty))
    mat.diffuse_color.r,mat.diffuse_color.g,mat.diffuse_color.b=rgb
    mat.emissive_color.r,mat.emissive_color.g,mat.emissive_color.b=[c*glow for c in rgb]
    mat.glossiness=55

def hinge(root,name,start,end,chord):
    # Local +X spans the hinge. Use a right-handed basis even on the port
    # wing so that -Y always points aft and positive deflection goes down.
    from math import sqrt
    if start[0]>end[0]:start,end=end,start
    delta=[b-a for a,b in zip(start,end)]
    width=sqrt(sum(v*v for v in delta))
    part=node(name,start)
    root.add_child(part)
    x,y,z=[v/width for v in delta]
    h=sqrt(x*x+y*y)
    m=part.rotation
    m.m_11,m.m_12,m.m_13=x,y,z
    m.m_21,m.m_22,m.m_23=-y/h,x/h,0
    m.m_31,m.m_32,m.m_33=-x*z/h,-y*z/h,h
    panel(part,name+" skin",(width/2,-chord/2,0),(width,chord,2.4),"steel")
    tint(part,(.72,.77,.81))
    panel(part,name+" lip",(width/2,-chord,0),(width,3,2.6),"steel")
    tint(part,(.92,.29,.035),.1)
    tube(root,name+" rod",start,end,1.8,"steel")
    for i in (1,2,3):
        a=tuple(v+d*(i/4-.024) for v,d in zip(start,delta))
        b=tuple(v+d*(i/4+.024) for v,d in zip(start,delta))
        tube(root,name+f" joint{i}",a,b,2.45,"rubber")

def build(path):
    data=N.Data(version=0x14020007,user_version=11,user_version_2=34)
    data.header.endian_type=1
    root=node("FCJeanKit")
    data.roots=[root]
    hub=node("FCJeanProp",(0,403,506))
    root.add_child(hub)
    tube(hub,"Hub",(0,-19,0),(0,11,0),9,"steel")
    # Pressed alloy nose bands, measured at two stations on the stock nose.
    for i,(y,r) in enumerate([(382,29),(365,36)]):
        tube(root,f"Cowl{i}",(0,y-3,501),(0,y+3,501),r,"steel")
        tint(root,(.78,.37,.07) if i else (.82,.86,.89))
    tube(root,"Nose cap",(0,386,504),(0,394,505),17,"steel")
    tint(root,(.7,.12,.04))
    panel(root,"Aft deck",(0,60,461),(94,106,3))
    panel(root,"Passenger floor",(-23.5,162,461),(47,98,3))
    panel(root,"Pilot footwell",(23.5,162,452),(47,98,3))
    panel(root,"Tunnel",(0,162,457),(2,98,10))
    panel(root,"Step",(23.5,113,457),(47,2,10))
    panel(root,"Kick plate",(23.5,209,457),(47,3,10))
    panel(root,"Headliner",(0,88,561),(76,170,3))
    panel(root,"Bulkhead",(0,12,508),(90,3,95))
    panel(root,"Firewall",(0,209,484),(92,3,50))
    rudder=node("FCJeanRudder",(0,-304,587))
    root.add_child(rudder)
    panel(rudder,"Rudder skin",(0,-13,14),(3,28,35),"steel")
    tint(rudder,(.85,.29,.05),.12)
    tube(root,"Rudder joint",(0,-304,581),(0,-304,620),2,"steel")
    for sign in (-1,1):
        side="L" if sign<0 else "R"
        hinge(root,"FCJeanFlap"+side,(sign*188,9,489),(sign*334,58,494),23)
        hinge(root,"FCJeanAileron"+side,(sign*342,60,494),(sign*498,104,498),19)
        hinge(root,"FCJeanElevator"+side,(sign*10,-302,585),(sign*124,-296,586),17)
        # Thin leading-edge strips rise toward the position lights.
        for i,(a,b) in enumerate([((178,199,493),(370,199,494)),((370,199,494),(515,202,499))]):
            tube(root,f"Leading edge{sign}_{i}",(a[0]*sign,*a[1:]),(b[0]*sign,*b[1:]),2.0,"steel")
            tint(root,(.81,.84,.88))
        tube(root,f"Wingtip{sign}",(sign*515,195,500),(sign*515,112,499),4,"steel")
        tint(root,(.95,.49,.04),.12)
        tube(root,f"Light{sign}",(sign*515,188,503),(sign*515,197,503),5,"steel")
        tint(root,(.95,.015,.005) if sign<0 else (.005,.95,.11),1.8)
        panel(root,f"Door{sign}",(sign*47,110,485),(3,194,49))
        panel(root,f"Sill{sign}",(sign*46,110,509),(5,194,3),"steel")
        panel(root,f"Backrest{sign}",(sign*25,117,504),(39,5,51))
        panel(root,f"PostRear{sign}",(sign*44,112,533),(4,5,50),"steel")
        # Lap webbing attached to each side of the seat, with a central latch.
        for side in (-1,1):
            tube(root,f"Webbing{sign}_{side}",(sign*25+side*20,135,484),(sign*25,152,500),1.65,"rubber")
        panel(root,f"Latch{sign}",(sign*25,153,500),(6,2,4),"steel")
        tube(hub,f"Blade{sign}",(0,0,0),(sign*91,0,0),4,"rubber")
        tube(hub,f"Tip{sign}",(sign*91,0,0),(sign*98,0,0),4,"steel")
        tint(hub,(.98,.56,.07),.2)
        x=sign*26
        for i in range(6):
            tube(root,f"Seat{sign}_{i}",(x-19,120+i*7,484),(x+19,120+i*7,484),4,"rubber")
        tube(root,f"Post{sign}",(sign*48,190,469),(sign*46,170,561),1.2,"steel")
    panel(root,"Instrument binnacle",(0,201,503),(94,8,28))
    panel(root,"Glare shield",(0,201,518),(95,17,2))
    panel(root,"Dash trim",(0,196,493),(94,1,1),"steel")
    # Recessed, backlit dial faces with engraved scale marks.
    import math
    for k,x in enumerate((-36,-22,-8,8,22,36)):
        dial=node(f"Bezel{k}",(x,196,505))
        root.add_child(dial)
        tube(dial,"Ring",(0,-1,0),(0,1.5,0),6.4,"steel")
        for j in range(16):
            a=j*math.pi/8
            def point(r):return (r*math.sin(a),-1.25,r*math.cos(a))
            tube(dial,f"Rim{j}",point(5.85),point(6.3),.48,"steel")
            tint(dial,(.7,.85,.77),.25)
        panel(dial,"Dial",(0,-1.1,0),(8.6,.5,8.6))
        for j in range(-4,5):
            a=j*.56
            tube(dial,f"Tick{j}",point(3.2),point(4.15),.18,"steel")
            tint(dial,(.65,1,.85),1.4)
        needle=node(f"FCNeedle{k}",(0,-1.65,0))
        dial.add_child(needle)
        tube(needle,"Pointer",(0,0,-.8),(0,0,3.6),.21,"steel")
        tint(needle,(1,.47,.1),2)
    for j in range(7):
        tube(root,f"Switch{j}",(-18+j*6,196,496),(-18+j*6,193,495),.8,"steel")
    # Join the stock nose to the dash, covering the exposed hub base.
    panel(root,"Upper cowl",(0,247,506),(80,86,10),"steel")
    panel(root,"Forward cowl",(0,313,504),(60,47,9),"steel")
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("wb") as out:data.write(out)

if __name__=="__main__":
    build(Path(__file__).resolve().parents[1]/"build/flight-assets/meshes/FilthyCasual/jean-kit.nif")
