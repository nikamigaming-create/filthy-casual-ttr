"""The visible pieces of the bow, crossbows, arrows, bolts and quiver."""
from .mesh import *
from .spec import WEAPONS,generate

def orient(o,x,y,z):
    # NIF stores row vectors, the runtime exposes their transpose.
    for row,axis in enumerate((x,y,z),1):
        for c,v in enumerate(axis,1):setattr(o.rotation,'m_%d%d'%(row,c),v)

def arrow(parent,bolt,tag='FCA_Shaft',*,paint=None):
    length=WEAPONS[int(bolt)].shaft
    m=Model(parent,tag)
    color=paint or ('red' if bolt else 'ochre')
    # The tail, rather than the point or mesh midpoint, is the draw socket.
    def barrel(mat,a,b,r,s=None):
        m.tube(mat,(0,a,0),(0,b,0),r,s,n=10)
    barrel('iron' if bolt else 'hickory',0,length-3,.40 if bolt else .30)
    barrel('bone',.3,9.15,.413 if bolt else .32)
    barrel('iron',-.52,.33,.43,.46)
    barrel(color,0,.92,.47)
    for k in (1.08,8.93,9.62,length-6.05):
        barrel('coal',k,k+.37,.43)
    barrel(color,9.30,9.58,.43)
    # Three fletches. Each has a folded thin trailing edge and a light stripe.
    for i in range(3):
        a=2*PI*i/3
        side=(cos(a),0,sin(a))
        normal=(-sin(a),0,cos(a))
        for material,y0,y1,h0,h1 in [(color,1.44,2.25,.38,1.47),('bone',2.25,2.84,1.47,1.5),
                                    (color if i else 'sage',2.84,7.17,1.5,1.14),(color,7.17,8.76,1.14,.44)]:
            for sign in (-1,1):
                m.face(material,[add(add((0,y,0),side,s),normal,sign*t)
                    for y,s,t in ((y0,.23,.11),(y0,h0,.04),(y1,h1,.04),(y1,.23,.11))],reverse=sign<0)
            m.face(material,[add(add((0,y,0),side,h),normal,t)
                for y,h,t in ((y0,h0,-.04),(y0,h0,.04),(y1,h1,.04),(y1,h1,-.04))],reverse=True)
    barrel('copper',length-5.5,length-3.3,.37,.49)
    barrel('iron',length-4.1,length-3.8,.53)
    barrel('blade',length-3.52,length,.52,.038)
    for sign in (-1,1):
        back=(sign*1.09,length-3.95,0)
        p=(0,length,0)
        for side in (-1,1):
            m.face('blade' if side==sign else 'steel',[back,(0,length-3.33,side*.39),p],[(0,0),(.42,1),(1,0)],reverse=side==sign)
    if paint in ('red','blue'):
        barrel('coal',length-8,length-4.2,.60)
        for k in range(3):
            barrel(paint,length-7.9+1.25*k,length-7.1+1.25*k,.69)
        barrel('copper',length-4.8,length-4.19,.66)
    return m.finish()

def quiver(parent,bolt):
    holder=node('FCA_Quiver',parent)
    holder.flags|=1
    m=Model(holder,'FCA_Leather')
    depth=18 if bolt else 27
    m.tube('grip',(0,0,-depth),(0,0,0),3.36,4.35,n=16)
    m.tube('coal',(0,0,-.21),(0,0,.06),4.17,n=20)
    for z,r in ((-1,4.5),(-4,4.35),(-depth+3,3.57)):
        m.tube('hickory',(0,0,z-.87),(0,0,z+.69),r,n=16)
        for i in range(12):
            a=i*PI/6
            m.tube('copper',((r-.28)*cos(a),(r-.28)*sin(a),z),((r+.11)*cos(a),(r+.11)*sin(a),z),.26,n=6)
    for i in range(6):
        a=i*PI/3
        x=2.23*cos(a)
        y=2.23*sin(a)
        h=10+(i*7)%5
        m.tube('iron' if bolt else 'hickory',(x,y,-.1),(1.35*x,1.35*y,h),.33,n=7)
        m.tube('red' if bolt else 'ochre',(1.32*x,1.32*y,h-1.9),(1.35*x,1.35*y,h),.4,n=7)
        for j in range(3):
            b=j*2*PI/3+a
            d=(cos(b),sin(b),0)
            m.beam('bone' if j==0 else 'red' if bolt else 'ochre',
                add((1.17*x,1.17*y,h-7),d,.53),add((1.33*x,1.33*y,h-1.8),d,.77),1.03,.14,d)
    m.finish()

def riser(parent,w):
    m=Model(parent,'FCA_Riser')
    # A cutaway clears the shaft on the left above the leather hand wrap.
    curve=[(0,-.3,-13.7),(0,1,-10),(0,1.65,-7),(0,-.1,-4),
           (0,-.62,-2),(0,-.32,1),(0,.15,2.65),(1.48,.34,3.18),
           (1.68,1,7),(1.4,2.06,9),(0,1.30,12.8)]
    for j,(a,b) in enumerate(zip(curve,curve[1:])):
        m.beam('walnut',a,b,2.15 if j<6 else 1.8,3.68)
        for sign in (-1,1):
            m.beam('hickory',add(a,(sign*.92,0,0)),add(b,(sign*.92,0,0)),.36,3.72)
    m.tube('grip',(0,-.25,-4.5),(0,.1,2.9),1.57,1.42,n=14)
    for i in range(10):
        z=-4.2+i*.697
        m.tube('grip' if i%3 else 'walnut',(-.05,-.22,z),(.05,-.12,z+.51),1.64-i*.013,n=13)
    for z in (-4.7,2.6):
        m.tube('copper',(0,0,z-.32),(0,0,z+.22),1.72,n=15)
    m.box('iron',(-.72,.08,3.89),(3.61,1.28,.46))
    m.box('copper',(-2.41,.08,4.32),(.23,1.3,.85))
    for sign in (-1,1):
        z=sign*12
        m.box('iron',(0,1.28,z),(3.64,4.0,3.34))
        m.box(w.paint,(0,-.85,z),(3.7,.48,3.17))
        m.tube('copper',(0,-.92,z),(0,-1.34,z),1.05,n=8)
        m.tube('coal',(0,-1.33,z),(0,-1.43,z),.46,n=6)
        m.box('bone',(-1.52,-1.09,z),(.26,.16,2.95))
    if w.key=='nightjar':
        for sign in (-1,1):
            for i in range(3):
                z=sign*(11.2+i*.67)
                m.beam('bone',(0,-1.16,z),(.98,-1.16,z-.65*sign),.32,.24,(0,1,0))
                m.beam('bone',(0,-1.16,z),(-.98,-1.16,z-.65*sign),.32,.24,(0,1,0))
    # Brass pin sight on a slotted metal bracket.
    m.box('iron',(.66,.36,8.11),(2.6,1.4,.65))
    m.box('iron',(-.37,.4,7.33),(.53,.99,1.62))
    m.tube('copper',(-.33,-.1,6.7),(-1.68,-.1,6.7),.12,n=7)
    m.tube('ochre',(-1.68,-.31,6.7),(-1.68,.17,6.7),.23,n=8)
    m.finish()

def stock(parent,index,w):
    long=index==2
    y=w.spine[0][1]
    h=w.shelf
    m=Model(parent,'FCA_Stock')
    # Oiled timber body between two folded steel rails.
    m.box('walnut',(0,12,h-3.25),(4.22,34.5,4.42))
    m.beam('hickory',(0,1,h-2.74),(0,-2,-5.1),2.94,3.77)
    m.beam('grip',(0,.26,h-4.53),(0,-1.56,-4.16),3.14,3.86)
    m.box('iron',(0,-2,-5.25),(3.55,4.3,1.25))
    m.box('iron',(0,2.9,.12),(1.03,.86,3.32))
    m.box('copper',(0,3.35,-1.57),(.87,1.39,.49))
    m.beam('iron',(0,2,-2.97),(0,6.2,-2.47),.68,.6)
    m.beam('iron',(0,6.2,-2.47),(0,6.4,1.28),.68,.56)
    m.box('steel',(0,(y-4)/2,h-1.27),(3.6,y+5,1.74))
    m.box('coal',(0,(y-4)/2,h-.52),(.85,y+5,.2))
    for sign in (-1,1):
        x=1.26*sign
        m.box('blade',(x,(y-4)/2,h-.43),(1.13,y+5,.29))
        m.box(w.paint,(2.13*sign,9,h-3.1),(.25,24,1.03))
        for dy in (-2,1,9,12,15,18,21,25):
            m.tube('steel',(sign*2,dy,h-3.1),(sign*2.51,dy,h-3.1),.31,n=7)
        m.box('iron',(sign*.97,w.full+.64,h-.13),(.54,1.26,1.88))
        m.box('iron',(sign*1.32,-3.81,h+1.23),(.95,1.41,3.74))
        m.box('bone',(sign*1.32,-4.61,h+2.46),(.33,.2,1.12))
    m.box('iron',(0,y,h-2.32),(8.02,3.7,3.28))
    m.box('steel',(0,y+1.37,h+1.57),(.52,.54,2.81))
    m.box('red',(0,y+1.37,h+2.94),(.41,.71,.59))
    for j in range(7):
        m.box('grip' if j not in (0,6) else 'copper',(0,12+j*1.42,h-5.36),(4.34,1.14,2.09))
    if w.key=='copperhead':
        for i in range(3):
            for d in (-1,1):
                m.tube('copper',(d*2.38,14+i*4,h-3),(d*2.71,14+i*4,h-3),1.23,n=10)
                m.tube('kelly',(d*2.62,14+i*4,h-3),(d*2.85,14+i*4,h-3),.83,n=8)
        for z in (0.,2.):
            m.beam('copper',(0,-2,z),(0,-14,z-2.2),2,1.4)
        m.box('grip',(0,-14,-1.06),(3.8,2.6,7.44))
    if long:
        m.beam('walnut',(0,-3,2),(0,-18,.65),3.78,4.07)
        m.beam('hickory',(0,-3,-1.17),(0,-19,-5.26),3.55,1.47)
        m.box('iron',(0,-19,-1.55),(4.1,2.17,10.8))
        m.box('grip',(0,-20.4,-1.5),(4.3,.95,10.7))
        m.box('grip',(0,-12,3.32),(3.81,9.71,1.6))
        for sign in (-1,1):
            m.tube('iron',(sign*3.3,y,3.6),(sign*3.3,y+7,3.2),.43,n=8)
        m.tube('steel',(-3.68,y+7,3.2),(3.68,y+7,3.2),.49,n=8)
    else:
        m.box('iron',(0,-5.3,2.28),(4.53,2.5,4.07))
        m.box('ochre',(0,-6.6,2.28),(3.36,.45,1.42))
    m.finish()

def piece(o,p,q,bolt):
    ez=unit(vector(q,p))
    ex=(0,0,1) if bolt else (1,0,0)
    orient(o,ex,cross(ez,ex),ez)
    o.translation.x,o.translation.y,o.translation.z=p

def limb(parent,w,sign):
    bolt=w.bolt
    side='R' if sign>0 else 'L'
    def point(s,y):return (sign*s,y,w.shelf) if bolt else (0,y,sign*s)
    coords=[point(*p) for p in w.spine]
    n=len(coords)-1
    for i,(p,q) in enumerate(zip(coords,coords[1:])):
        d=vector(q,p)
        length=math.sqrt(dot(d,d))
        f=(i+.5)/n
        width=(2.97 if bolt else 3.31)-f*1.89
        thick=(1.63 if bolt else 1.23)-.69*f
        m=Model(parent,'FCA_'+side+str(i))
        m.box('steel' if bolt else 'hickory',(0,0,length*.5),(width,thick,length+.20))
        for face in (-1,1):
            m.box('iron' if bolt else 'walnut',(0,face*(thick+.16)*.5,length*.5),(width,.18,length+.23))
            m.box(w.paint,(-.24*width,face*(thick+.38)*.5,length*.5),(.19*width,.08,length+.13))
        if i in (0,n-1):
            z=(length-1.3) if i else .97
            m.box('iron',(0,0,z),(width+.16,thick+.73,2.55))
            for t in (-.95,-.52,.12,.83):
                m.box('rope' if i else 'copper',(0,0,z+t),(width+.3,thick+.78,.25))
            if i:
                m.tube('steel',(-width*.64,0,length),(width*.64,0,length),.51,n=8)
        piece(m.finish(),p,q,bolt)
    p=coords[-1]
    q=(0,w.rest,w.shelf)
    v=vector(q,p)
    length=math.sqrt(dot(v,v))
    m=Model(parent,'FCA_Cord'+side)
    for mat,z,h,r in [('rope',0,length,.148 if bolt else .111),('coal',0,2.68,.198),
                      ('red' if bolt else 'coal',length-4.33,length,.174),
                      ('ochre',length-.78,length-.34,.229)]:
        m.tube(mat,(0,0,z),(0,0,h),r,n=6)
    piece(m.finish(),p,q,bolt)

def launcher(index,world):
    w=WEAPONS[index]
    # The pickup stays rigid and centered about its collision hull.
    offset=(0,-(8 if w.bolt else -3),-2 if w.bolt else 0) if world else (0,0,0)
    root=node('FCA_Pickup' if world else 'Weapon',world=world)
    body=node('FCA_Archery',root,offset)
    if w.bolt:
        stock(body,index,w)
        m=Model(body,'FCA_Latch')
        m.box('iron',(2.4,-2.27,w.shelf+.27),(1.5,2.05,1.9))
        m.box('red',(2.4,-3.42,w.shelf+.32),(1.61,.33,1.83))
        m.box('kelly',(2.4,-3.45,w.shelf-1.48),(1.65,.33,1.86))
        m.finish()
    else:riser(body,w)
    for sign in (-1,1):limb(body,w,sign)
    if world:collision(root,(16,21,3) if w.bolt else (1.9,6.4,52),mass=2.)
    else:
        for k,color in enumerate((None,'red','blue','sage','bone')):
            arrow(body,w.bolt,'FCA_Shaft'+str(k),paint=color).flags|=1
        for k in range(16):
            am=Model(body,'FCA_Arc'+str(k))
            r=.42+.06*k
            am.box('ochre',(0,0,0),(r,r*1.6,r))
            dot_node=am.finish()
            mat=dot_node.properties[0]
            mat.emissive_color.r,mat.emissive_color.g,mat.emissive_color.b=.95,.68,.18
            dot_node.flags|=1
        quiver(body,w.bolt)
        node('ProjectileNode',body,(0,w.full+w.shaft,w.shelf))
    save(root,w.key+('_loose' if world else ''))

def gear_meshes():
    for i in range(len(WEAPONS)):
        for world in (True,False):launcher(i,world)
    for i,name in enumerate(('arrow','bolt')):
        length=WEAPONS[i].shaft
        for paint in (None,'red','blue','sage'):
          for flying in (True,False):
            root=node('FCA_Projectile',world=not flying)
            shape=arrow(root,bool(i),paint=paint)
            shape.translation.y=-length if flying else -length*.5
            if not flying:collision(root,(.69,length*.5,.69),mass=.11)
            save(root,name+(paint or '')+('_flight' if flying else ''))

if __name__=='__main__':
    generate()
    atlas()
    gear_meshes()
