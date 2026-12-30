"""Build the optional module from our models and the local TTW master list."""
import argparse
from .spec import LINE,LANES,WEAPONS,LOADS,ESP,generate
from .mesh import DATA,MESH,ICON,ROOT,atlas,Image,ImageDraw
from wastes.crosscountry.records import MASTERS,NV,CAPITAL,SELF,P,sources,plugin,group,rec,sub,marker,ref
from wastes.crosscountry.survey import world_parents,parent
from struct import pack_into

def head(key,box):
    return sub('EDID','FCA'+key)+sub('OBND',P('<6h',*(-x for x in box),*box))

def model(key):
    if not (MESH/(key+'.nif')).is_file():raise FileNotFoundError(key)
    return sub('MODL','FilthyCasual\\Archery\\'+key+'.nif')

def icon(key):
    return sub('ICON','interface\\icons\\FilthyCasual\\Archery\\'+key+'.dds')

def icons():
    for j,w in enumerate(WEAPONS):
        im=Image.new('RGBA',(512,512))
        d=ImageDraw.Draw(im)
        ink='#f8f9d0'
        hole=(0,0,0,0)
        def line(points,width,c=ink):d.line(points,fill=c,width=width,joint='curve')
        if w.bolt:
            line([(92,324),(106,254),(151,201),(220,164),(292,149),(363,156),(424,184)],28)
            line([(90,314),(346,386),(424,184)],7)
            line([(229,108),(345,390),(368,442)],48)
            line([(229,108),(345,390),(368,442)],30,hole)
            line([(254,336),(320,310)],47)
            line([(261,368),(320,342)],9)
            line([(343,457),(396,434)],20)
            if j==2:line([(122,370),(137,307),(162,268)],17)
            if j==4:
                for k in range(3):d.ellipse((281+k*12,207+k*29,294+k*12,220+k*29),ink)
        else:
            line([(62,426),(104,402),(132,286),(162,230),(219,197),(266,150),(305,126),(404,111),(449,69)],31)
            line([(65,417),(373,384),(445,71)],7)
            line([(222,202),(383,390)],12)
            line([(121,94),(398,408)],10)
            d.polygon([(99,72),(170,117),(125,150)],ink)
            line([(342,348),(390,408)],28)
            if j==3:
                for x in [250,288,326]:line([(x,55),(x+15,69),(x+30,55)],9)
        im.resize((256,256),Image.Resampling.LANCZOS).save(ICON/(w.key+'.dds'))
    for i,load in enumerate(LOADS):
        for bolt in (0,1):
            im=Image.new('RGBA',(512,512))
            d=ImageDraw.Draw(im)
            for k in (-1,0,1):
                x=254+k*104
                y=88+abs(k)*32
                bottom=401 if bolt else 470
                d.line((x,y,x,bottom),width=19 if bolt else 12,fill=ink)
                d.polygon([(x,y-67),(x-31,y+23),(x,y+6),(x+31,y+23)],ink)
                for sign in (-1,1):
                    d.polygon([(x,bottom-108),(x+sign*27,bottom-77),(x+sign*27,bottom-8),(x,bottom-22)],ink)
                for n in range(i):d.line((x-16,y+38+n*19,x+16,y+38+n*19),fill=ink,width=11)
            im.resize((256,256),Image.Resampling.LANCZOS).save(ICON/(ammo_key(i,bolt)+'.dds'))

def static(j,key,box):
    return rec('STAT',SELF+j,head(key+'Model',box)+model(key))

def ammo_key(i,bolt):
    return ('bolt' if bolt else 'arrow')+(LOADS[i].paint if i else '')

def ammo(i,bolt):
    a=LOADS[i]
    key=ammo_key(i,bolt)
    label=a.name+(' Bolt' if bolt else ' Arrow')
    b=head(key,(2,16 if bolt else 26,2))+sub('FULL',label)+model(key)+icon(key)
    b+=sub('DATA',P('<fIIB',1.,0,a.cost+bolt,1))
    b+=sub('DAT2',P('<IIfIf',1,0,.04 if bolt else .05,0,0.))+sub('ONAM',label)
    return rec('AMMO',SELF+0x810+2*i+bolt,b)

def missile(i,j):
    w=WEAPONS[i]
    a=LOADS[j]
    stem=w.key+a.name
    b=head(stem+'Missile',(1,1,1))+sub('FULL',a.name+(' Bolt' if w.bolt else ' Arrow'))
    b+=model(ammo_key(j,w.bolt)+'_flight')
    data=bytearray(84)
    pack_into('<HHfff',data,0,0,1,1.,w.speed*a.speed,8700.)
    pack_into('<fff',data,44,0.,.06,1.15 if w.bolt else .52)
    b+=sub('DATA',data)+sub('NAM1','')+sub('VNAM',2)
    return rec('PROJ',SELF+0x870+4*i+j,b)

def launcher(i,j=None):
    w=WEAPONS[i]
    firing=j is not None
    # The held form owns the rig. A separate, non-playable source only exists
    # for native shots. It has no vanilla magazine or automatic ammo drain.
    index=0x850+4*i+j if firing else 0x800+i
    key=w.key+(LOADS[j].name+'Shot' if firing else '')
    b=head(key,(19,22,4) if w.bolt else (2,8,58))+sub('FULL',w.name)+model(w.key+'_loose')+icon(w.key)
    if firing and LOADS[j].enchant:b+=sub('EITM',LOADS[j].enchant)
    b+=sub('ETYP',2)+sub('WNAM',SELF+0x820+i)
    dmg=round(w.damage*LOADS[j].scale) if firing else w.damage
    b+=sub('DATA',P('<IIfhB',0 if firing else w.price,220,w.weight,dmg,1 if firing else 0))
    d=bytearray(204)
    # Type 3 supplies the neutral VR gun socket. Type 1 enables the
    # host's touch-melee path, which can strike the wielder at the hip.
    pack_into('<Iff',d,0,3,1.,0.)
    d[12]=0xc0 if firing else 0x40
    d[13]=255
    d[40]=15
    d[41]=1
    d[42]=1
    if firing:pack_into('<I',d,36,SELF+0x870+4*i+j)
    for off,val in ((28,70.),(48,8700. if firing else 0.),(60,1.),(64,1.),(68,19.),(88,1.),(92,1.),(116,1.),(124,1.)):
        pack_into('<f',d,off,val)
    pack_into('<I',d,56,0x41)
    pack_into('<i',d,104,41)
    pack_into('<i',d,120,-1)
    pack_into('<I',d,164,255)
    b+=sub('DNAM',d)+sub('CRDT',P('<H2xfII',dmg//2,1.,0,0))+sub('VNAM',2)
    return rec('WEAP',SELF+index,b)

def build():
    generate()
    folder=DATA/'NVSE/Plugins/FilthyField'
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'Archery.ini').write_bytes(b'[Archery]\r\nTestKit=0\r\nLeftHanded=0\r\nAimArc=1\r\n')
    icons()
    stats=b''.join(static(0x820+i,w.key,(34,40,60)) for i,w in enumerate(WEAPONS))
    refs=ref(SELF+0x840,0x34,(*LINE[:2],LINE[2]+6),name='FCAStart',persist=True)
    refs+=marker(SELF+0x841,'Coyote Run Archery',(*LINE[:2],LINE[2]+7),3,True,name='FCARange')
    for k,lane in enumerate(LANES):
        stem='target'+lane.label
        stats+=static(0x830+k,stem,(198,56,118) if lane.travel else (55,56,118))
        refs+=ref(SELF+0x844+k,SELF+0x830+k,lane.center,name='FCABoard'+lane.label,persist=True)
    x,y,z=LINE
    for k,(key,xyz,yaw,box) in enumerate([
        ('counter',(x-120,y+82,z+94),-55,(40,12,105)),
        ('guide',(x+125,y+30,z+88),76,(44,9,105)),
        ('line',(x,y+25,z+.25),0,(74,9,16)),
    ]):
        stats+=static(0x834+k,key,box)
        refs+=ref(SELF+0x848+k,SELF+0x834+k,xyz,yaw,name='FCALine'+key,persist=True)
    # Loose world pickups at Coyote Run and Mojave super mutant / wasteland spots.
    # Placed slightly above ground so Havok settles them naturally.
    pickups=[
        (0x800,(x-58,y+18,z+18),15,'FCACacheRangeBow'),
        (0x810,(x-48,y+16,z+14),0,'FCACacheRangeArrows'),
        (0x811,(x+52,y+16,z+14),0,'FCACacheRangeBolts'),
        (0x801,(-18360,88160,4122),35,'FCACacheNeilXbow'),
        (0x811,(-18345,88168,4118),0,'FCACacheNeilBolts'),
        (0x813,(-18372,88150,4118),0,'FCACacheNeilFireBolts'),
        (0x802,(34355,125990,4395),110,'FCACacheBlackMtnBison'),
        (0x811,(34342,125982,4392),0,'FCACacheBlackMtnBolts'),
        (0x815,(34368,125998,4392),0,'FCACacheBlackMtnEmpBolts'),
        (0x800,(-72660,47070,4665),60,'FCACacheJacobsBow'),
        (0x810,(-72648,47062,4662),0,'FCACacheJacobsArrows'),
        (0x816,(-72672,47078,4662),0,'FCACacheJacobsSwiftArrows'),
        (0x812,(-52590,-84220,5508),0,'FCACacheDevilFireArrows'),
        (0x815,(-52620,-84255,5508),0,'FCACacheDevilEmpBolts'),
    ]
    for k,(base_id,xyz,yaw,ename) in enumerate(pickups):
        refs+=ref(SELF+0x8A0+k,SELF+base_id,xyz,yaw,name=ename,persist=True)
    # Loose world pickups in Capital Wasteland (Fallout 3) at starter and super mutant spots.
    dc_pickups=[
        (0x800,(-7185,-13180,12265),25,'FCACacheDCSpringvaleBow'),
        (0x810,(-7172,-13172,12262),0,'FCACacheDCSpringvaleArrows'),
        (0x811,(-7196,-13188,12262),0,'FCACacheDCSpringvaleBolts'),
        (0x801,(20155,-17720,11048),70,'FCACacheDCSuperDuperXbow'),
        (0x811,(20142,-17712,11045),0,'FCACacheDCSuperDuperBolts'),
        (0x812,(20168,-17728,11045),0,'FCACacheDCSuperDuperFireArrows'),
        (0x802,(-6335,55310,14502),115,'FCACacheDCGermantownBison'),
        (0x811,(-6348,55300,14498),0,'FCACacheDCGermantownBolts'),
        (0x813,(-6322,55318,14498),0,'FCACacheDCGermantownFireBolts'),
        (0x804,(-40365,-9760,14402),40,'FCACacheDCJuryStCopperhead'),
        (0x815,(-40378,-9768,14398),0,'FCACacheDCJuryStEmpBolts'),
        (0x810,(-40352,-9752,14398),0,'FCACacheDCJuryStArrows'),
        (0x803,(-73140,-26535,13425),85,'FCACacheDCEvergreenSwitchback'),
        (0x816,(-73152,-26542,13422),0,'FCACacheDCEvergreenSwiftArrows'),
        (0x814,(-73128,-26528,13422),0,'FCACacheDCEvergreenEmpArrows'),
    ]
    dc_refs=b''
    for k,(base_id,xyz,yaw,ename) in enumerate(dc_pickups):
        dc_refs+=ref(SELF+0x8B0+k,SELF+base_id,xyz,yaw,name=ename,persist=True)
    from .sound import sounds
    data=sounds()+group('STAT',0,stats)
    pairs=[(i,j) for i in range(len(WEAPONS)) for j in range(len(LOADS))]
    data+=group('WEAP',0,b''.join(launcher(i) for i in range(len(WEAPONS)))+b''.join(launcher(*ij) for ij in pairs))
    # Non-playable, value/weight zero. When TTW resets a whole container,
    # this disappears too. Buying the last arrow never erases the token.
    seal=head('StockSeal',(0,0,0))+sub('FULL','Coyote Run consignment')
    seal+=sub('DATA',P('<fIIB',1.,2,0,1))+sub('DAT2',P('<IIfIf',1,0,0.,0,0.))
    data+=group('AMMO',0,b''.join(ammo(j,b) for j in range(len(LOADS)) for b in range(2))+rec('AMMO',SELF+0x818,seal))
    data+=group('PROJ',0,b''.join(missile(*ij) for ij in pairs))
    wp=world_parents(tuple(sources()))
    data+=group('WRLD',0,parent(NV,wp,refs)+parent(CAPITAL,wp,dc_refs))
    payload=plugin(data,0x8d0,description='Coyote Run | Tracked archery, four lanes, FO3/FNV world caches and merchant stock')
    (DATA/ESP).write_bytes(payload)
    print(ESP,len(payload),'bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--models',action='store_true')
    args=parser.parse_args()
    if args.models:
        from .bows import gear_meshes
        from .range import create
        atlas()
        gear_meshes()
        create()
    build()
