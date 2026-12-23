"""Coyote Run. Hand-painted butts, a cable carriage and a six-shot counter."""
from .mesh import *
from .bows import arrow
from .spec import LANES

def stencil(d,x,y,w,h,text,color='#fff0c8',font='impact',stroke=None):
    # Author the lettering in a bounding box. This also fits the lane plates
    # at distance where a one- or two-pixel stroke vanishes between eyes.
    f=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',210)
    a,b,c,e=f.getbbox(text)
    layer=Image.new('L',(c-a,e-b))
    ImageDraw.Draw(layer).text((-a,-b),text,fill=255,font=f)
    layer=layer.resize((w,h),Image.Resampling.LANCZOS)
    if stroke:d.bitmap((x+4,y+6),layer,fill=stroke)
    d.bitmap((x,y),layer,fill=color)

def worn(im,key,seed=5,wear=1,*,pockmarks=0):
    rng=np.random.default_rng(seed)
    w,h=im.size
    def noise(a,b):
        return np.asarray(Image.fromarray(rng.standard_normal((b,a)).astype(np.float32)).resize((w,h),Image.Resampling.BICUBIC))
    yy,xx=np.indices((h,w),dtype=np.float32)
    u,v=xx/max(1,w-1),yy/max(1,h-1)
    grain=noise(w//2,h//2)
    streaks=noise(max(12,w//18),max(4,h//96)) # Vertical rain/rust drips
    blotch=noise(16,16)*.75+noise(6,6)*.65
    peel=noise(28,28)+.45*grain+noise(96,24)*.5
    rgb=np.array(im.convert('RGB')).astype(np.float32)
    # 1. Sun-bleach & desaturate toward Mojave dust
    luma=rgb.mean(axis=2,keepdims=True)
    bleach=np.clip(.22+.18*wear+.14*blotch,0,.55)[:,:,None]
    rgb=rgb*(1-bleach)+luma*bleach
    # 2. Dust wash & faded sun-baked tint (stronger toward bottom & edges)
    edge=np.maximum(np.abs(u-.5)*2,np.abs(v-.5)*2)
    dust=np.clip((.16+.24*v+.26*np.clip((edge-.72)/.28,0,1)+.12*blotch)*wear,0,.62)[:,:,None]
    rgb=rgb*(1-dust)+np.array([138,118,88],dtype=np.float32)*dust
    # 3. Chipped/peeling paint patches exposing dark rusted iron / weathered timber
    chip_mask=(peel*wear>1.55) | ((edge>.86) & (peel*wear>.65))
    rust_col=np.array([78,52,35],dtype=np.float32)*(1+grain[chip_mask,None]*.18)
    rgb[chip_mask]=rust_col
    # 4. Sun-cracked / tattered light burlap/paper scuffs
    scuff_mask=(peel*wear<-2.05) | ((edge>.91) & (peel*wear<-1.05))
    rgb[scuff_mask]=np.array([148,132,102],dtype=np.float32)*(1+grain[scuff_mask,None]*.12)
    # 5. Vertical rust & grime streaks running down the sign/target
    drip=np.clip((streaks-.45)*.34*wear,0,.48)[:,:,None]
    rgb=rgb*(1-drip)+np.array([68,46,31],dtype=np.float32)*drip
    # 6. Scratches & tattered horizontal/diagonal tears
    scratches=noise(max(16,w//6),max(4,h//64))+noise(max(4,w//64),max(16,h//6))
    tear=scratches>2.65
    rgb[tear]*=.52
    # 7. Overall tonal mottling & dark weathered edge vignette
    value=1+wear*(grain*.065+blotch*.09)-.26*np.clip((edge-.74)/.26,0,1)**1.6
    rgb*=value[:,:,None]
    out=Image.fromarray(np.clip(rgb,0,255).astype('uint8')).convert('RGB')
    if pockmarks:
        # Old arrow/bolt puncture scars & frayed straw tears clustered around center
        d=ImageDraw.Draw(out)
        for _ in range(pockmarks):
            ang=rng.uniform(0,2*PI)
            rad=abs(rng.normal(0,min(w,h)*.20))
            px,py=w*.5+rad*cos(ang),h*.5+rad*sin(ang)
            r=rng.uniform(2.5,6.5)
            d.ellipse((px-r*1.5,py-r*1.5,px+r*1.5,py+r*1.5),fill=(92,74,52))
            d.ellipse((px-r,py-r,px+r,py+r),fill=(34,25,19))
    out.convert('RGBA').save(TEX/(key+'.dds'))

def faces():
    # Weathered burlap/canvas target face with faded, sun-bleached paint & arrow scars
    im=Image.new('RGB',(1024,1024),'#7c6548')
    d=ImageDraw.Draw(im)
    for j,color in enumerate(('#c7bba0','#2b2a27','#487584','#9a402e','#c4933b')):
        for k in range(2):
            r=511-(2*j+k)*51.1
            d.ellipse((512-r,512-r,512+r,512+r),color,outline='#363029' if j!=1 else '#b3a78c',width=5 if not k else 2)
        for s in (-1,1):
            if j==4:continue
            x=512+s*(460-102*j)
            txt=str(2*j+2)
            stencil(d,x-10,492,20,40,txt,'#2a2621' if j==0 else '#cfc2a3')
    d.ellipse((487,487,537,537),'#30241c')
    d.ellipse((502,502,522,522),'#d4c7a4')
    worn(im,'rings',seed=11,wear=1.18,pockmarks=58)
    for idx,lane in enumerate(LANES):
        key=lane.label
        im=Image.new('RGB',(512,256),'#863928' if lane.travel else '#2b4744')
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((8,8,503,247),17,outline='#bfb090',width=7)
        if lane.travel:
            stencil(d,60,38,389,173,key,'#d6c8a6')
        else:
            stencil(d,65,30,256,195,key,'#d6c8a6')
            stencil(d,338,121,107,104,'M','#c89948')
        worn(im,'lane'+key,seed=21+idx,wear=1.15)
    # Rusted pre-war Coyote Run scoreboard
    im=Image.new('RGB',(1024,1024),'#263b38')
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,1023,212),'#823828')
    d.rounded_rectangle((15,15,1008,1008),16,outline='#bda984',width=9)
    stencil(d,68,51,888,128,'COYOTE RUN','#d7c7a2',stroke='#3b2219')
    for x in (70,550):
        for y in (322,672):
            d.rounded_rectangle((x,y,x+405,y+229),16,fill='#1b1a18',outline='#7a6a52',width=6)
    for j,key in enumerate(('SHOT','LAST','TOTAL','BEST')):
        x=270+j%2*480
        y=238+j//2*350
        stencil(d,x-107,y,214,64,key,'#cfc09d')
    stencil(d,79,928,866,49,'SIX SHOTS    /    TOP SCORE 60','#c99e52','ariblk')
    worn(im,'score',seed=31,wear=1.12)
    # Sun-faded, rusted, peeling wooden firing-line notice board
    im=Image.new('RGB',(1024,512),'#4d3627')
    d=ImageDraw.Draw(im)
    d.polygon([(0,0),(1024,0),(1024,146),(0,146)],'#7e3a27')
    d.rounded_rectangle((9,9,1014,502),12,outline='#bda88a',width=5)
    stencil(d,60,32,905,92,'COYOTE RUN   ·   ARCHERY','#d6c6a2')
    for j,line in enumerate(('KEEP ALL SHAFTS DOWNRANGE',
                             'PRACTICE ARROWS AT THE FIRING LINE',
                             'NO LIVE BROADHEADS PAST THE POSTS')):
        stencil(d,51,183+106*j,915,63,line,'#cca156' if j==2 else '#d4c6a5')
    worn(im,'guide',seed=41,wear=1.15)

def panel(parent,key,center,w,h):
    m=Model(parent,'FCA_'+key,key)
    m.front(*center,w,h)
    m.finish()

def round_hull(root,r):
    collision(root,(r,6,r))
    shape=N.bhkConvexVerticesShape()
    shape.radius=.014
    shape.material.material=9
    n=24
    shape.num_vertices=n*2
    shape.num_normals=n+2
    shape.vertices.update_size()
    shape.normals.update_size()
    for j in range(n):
        a=j*2*PI/n
        for k in range(2):
            v=shape.vertices[j+ n*k]
            v.x,v.y,v.z,v.w=(r/7*cos(a),(-6+12*k)/7,r/7*sin(a),0)
        v=shape.normals[j]
        v.x,v.y,v.z,v.w=cos(a+PI/n),0,sin(a+PI/n),-r/7*cos(PI/n)
    for k in range(2):
        v=shape.normals[n+k]
        v.x,v.y,v.z,v.w=0,k*2-1,0,-6/7
    root.collision_object.body.shape=shape

def front_face(parent,r):
    m=Model(parent,'FCA_Rings','rings')
    for j in range(64):
        a,b=(j*PI/32,(j+1)*PI/32)
        pts=[(0,-6.025,0),(r*cos(a),-6.025,r*sin(a)),(r*cos(b),-6.025,r*sin(b))]
        m.face(None,pts,[(.5+.499*x/r,.5-.499*z/r) for x,y,z in pts])
    m.finish()

def disc(parent,lane):
    r=lane.radius
    m=Model(parent,'FCA_Straw')
    m.tube('rope',(0,-6,0),(0,5.3,0),r+2.42,n=56)
    m.tube('plank',(0,4,0),(0,6,0),r+2.52,n=56)
    for y in (-5.4,2.2):
        m.tube('grip',(0,y,0),(0,y+1.2,0),r+2.89,n=56,ends=False)
    for j in range(32):
        a=j*PI/16
        x,z=cos(a)*(r+1.15),sin(a)*(r+1.15)
        for dy in (-1,1):
            m.tube('iron' if j%4 else 'steel',(x,dy*5.8,z),(x,dy*6.24,z),.57,n=6)
        if j%4==0:
            m.beam('iron',(x*1.04,-5.9,z*1.04),(x*1.04,5.9,z*1.04),3.05,.9,(-sin(a),0,cos(a)))
    m.finish()
    front_face(parent,r)
    # Each nock is an attachment local to the moving face. Six slots are
    # enough to inspect every hit of a round, including repeated bullseyes.
    for j in range(6):
        for bolt in (False,True):
            shaft=arrow(parent,bolt,'FCA_'+('Bolt' if bolt else 'Arrow')+str(j))
            shaft.flags|=1
    m=Model(parent,'FCA_Flag')
    m.tube('iron',(0,2,0),(0,2,24),.83)
    m.box('ochre',(9,2,16),(18,.96,15))
    m.box('red',(7,1.4,16),(8,.35,8))
    m.box('red',(7,2.6,16),(8,.35,8))
    flag=m.finish()
    flag.translation.y=1
    flag.translation.z=r
    flag.flags|=1

def make_target(lane):
    root=node('FCA_Butt'+lane.label,world=True)
    r=lane.radius
    m=Model(root,'FCA_Rack')
    foot=-lane.height-9
    if lane.travel:
        for sign in (-1,1):
            x=(lane.travel+r+11)*sign
            top=r+26
            m.box('plank',(x,7,(top+foot)/2),(7,9,top-foot))
            m.beam('iron',(x,7,r+19),(x-sign*24,7,r+19),7,9,(0,1,0))
            for j in (1,-1):
                m.beam('plank',(x,7,1),(x,7+j*32,foot),5,5)
            for k in range(4):
                m.box('red' if k%2 else 'bone',(x,2.33,15-k*9),(7.1,.57,8.98))
        width=2*(lane.travel+r+17)
        m.box('iron',(0,5,r+15),(width,7,9))
        for dy in (1,9):
            m.box('steel',(0,dy,r+16),(width,1,4))
        m.box('ochre',(0,.6,r+15),(width,.34,1))
        board=node('FCA_Slider',root)
        for sign in (-1,1):
            m2=Model(board,'FCA_Bracket'+str(sign))
            x=r*.44*sign
            m2.tube('iron',(x,-4,r+16),(x,4,r+16),6,n=20)
            m2.tube('steel',(x,-5,r+16),(x,-3,r+16),3.8,n=12)
            m2.beam('steel',(x,-1,r+16),(x,2,r-6),3.24,2.4)
            m2.finish()
    else:
        board=node('FCA_Slider',root)
        round_hull(root,r+2.4)
        for sign in (-1,1):
            p,q=(sign*(r-2),-9,foot),(sign*(r-18),10,12)
            m.beam('plank',p,q,7,8)
            m.beam('walnut',(p[0]*.8,49,foot),(q[0],11,10),5,6)
            m.box('iron',(q[0],9,-2),(7,6,20))
            m.tube('iron',(q[0],4,0),(q[0],16,0),3,n=8)
        m.box('walnut',(0,3,-r-13),(r*1.9,4,8))
    width=43
    label_z=r+32 if lane.travel else -r-15
    if lane.travel:
        for sign in (-1,1):
            m.box('steel',(sign*16,2.2,r+24),(2,3,18))
    m.box('iron',(0,0,label_z),(width+1,3,22.35))
    m.finish()
    panel(root,'lane'+lane.label,(0,-1.57,label_z),width,21.5)
    disc(board,lane)
    save(root,'target'+lane.label)

def counter():
    root=node('FCA_Scoreboard',world=True)
    collision(root,(34,4,34))
    m=Model(root,'FCA_Housing')
    m.box('iron',(0,0,0),(69.5,8,69.5))
    for k in (-1,1):
        m.box('walnut',(k*25,3.8,-46),(7.4,7,111))
        m.box('hickory',(k*35,0,0),(1.23,9,70))
        for j in range(4):
            m.tube('steel',(k*35,-5,28-j*18),(k*35,-4,28-j*18),.56,n=6)
    m.box('iron',(0,0,35.58),(76,17,2.58))
    m.box('red',(0,-8.61,35.58),(76,1,2.12))
    m.finish()
    scale=68/1024
    panel(root,'score',(0,-4.08,0),68,68)
    segments=[(0,85,109,23),(54,44,24,73),(54,-44,24,73),(0,-85,109,23),
              (-54,-44,24,73),(-54,44,24,73),(0,0,109,23)]
    for n in range(8):
        x=272+(n//2)%2*480+(-85 if n%2==0 else 85)
        y=439+(n//4)*350
        for k,(dx,dz,w,h) in enumerate(segments):
            m=Model(root,f'FCA_D{n}{k}')
            m.box('ochre' if n>=4 else 'bone',((x+dx-512)*scale,-4.32,(512-y+dz)*scale),(w*scale,.28,h*scale))
            shape=m.finish()
            mat=shape.properties[0]
            mat.emissive_color.r,mat.emissive_color.g,mat.emissive_color.b=.81,.49 if n>=4 else .78,.09 if n>=4 else .53
            if k==6:shape.flags|=1
    save(root,'counter')

def start():
    root=node('FCA_Guide',world=True)
    m=Model(root,'FCA_Sign')
    collision(root,(41,3,20))
    m.box('plank',(0,0,0),(84,5.75,43))
    for sign in (-1,1):
        m.box('walnut',(sign*33,3,-41),(5.3,6,122))
        m.box('rope',(sign*42,0,0),(1.55,6.5,44))
        for z in (-10,-15,15,10):
            m.tube('iron',(sign*42,-4,z),(sign*42,-3,z),.76,n=6)
    m.finish()
    panel(root,'guide',(0,-2.98,0),82,41)
    save(root,'guide')
    root=node('FCA_Line',world=True)
    m=Model(root,'FCA_Strip')
    for sign in (-1,1):
        for x in (19,36,53):
            m.box('ochre',(x*sign,0,.12),(12,4,1))
            m.box('iron',(x*sign,2.55,.125),(12,1,1))
        m.beam('bone',(sign*10,-3,.26),(0,4,.26),4,.9,(0,1,0))
        m.box('plank',(sign*69,0,3.5),(6,6,15))
        m.box('red',(sign*69,0,10),(6.2,6.2,4))
        m.box('bone',(sign*69,0,7),(6.2,6.2,2))
    m.finish()
    save(root,'line')

def create():
    faces()
    for l in LANES:make_target(l)
    counter()
    start()

if __name__=='__main__':create()
