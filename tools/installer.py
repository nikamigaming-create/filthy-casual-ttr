"""Build the TTWVR 1.3.1 installer: python -B tools/installer.py

Starts from the checked modular seed, takes every changed file from the verified headset slot, adds the bows, robot Pete
and Saloon Nine, and lists what is still to come as entries nobody can tick. The Long Haul, the old worlds and Dead Ringers
put no files in it. Neither do the playable races and Buttercup: both are reshaped from the game's own models, so they
may only ever be made on the player's own machine.
"""
import hashlib,io,itertools,json,os,re,sys,textwrap
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image,ImageDraw,ImageFont
os.environ['FC_TTR_VERSION'],os.environ['FC_TTR_REVISION']='1.3','1.3.1'
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
import headset_candidate as slot
OUT=ROOT/'outputs/Filthy-Casuals-1.3.1-Installer.zip'
SEED=ROOT/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'
SEED_SHA='9460b4b177b56a887d87aec32429598a76310a454f9c2217f4e84c04042043ec'
CONFIG,INFO='fomod/ModuleConfig.xml','fomod/info.xml'
TITLE='Filthy Casuals for TTWVR 1.3.1 (playtest)'
LINEUP=ROOT/'installer/lineup.html'
LOCKED=json.loads(re.search(r'const LOCKED=(\[.*?\]\]\]);',LINEUP.read_text(encoding='utf8'),re.S)[1])[1]
SECRET=re.compile(r'fcworlds|fcfallout|fcthewaste|fcthelonghaul|thewaste/|thelonghaul/|deadringers|fcplayableraces|filthycasual/races|buttercup|ummotorcycle|fc private|jean plane|fcqa|prizecues|filthycasualpool/tour|filthycasual/qa/|items/fc41\.dds|robco-filthy-qa-terminal\.md|roadsidesites\.txt|roadsidebikes|table ?tour|robco ?filthy ?qa|(?:^|/)(?:saves|private-playtest|fixtures|captures|logs|tests)/|\.(?:log|fos|nvse|dmp|pdb|bak|mp4)\Z',re.I)
ADDED={
 'Archery':('Bows and crossbows','Draw, hold, let go. Five weapons, a practice range and arrows for sale in both wastelands. Requires TTW 3.4 and YUPTTW. Enable FCArchery.esp.'),
 'EasyPeasy':('EZ-PZ, the robot Pete','Easy Pete was a robot this whole time. Find him on the saloon porch in Goodsprings. Some adult language. Enable FCEasyPeasy.esp.'),
 'SaloonNine':('Saloon Nine guests','Play nine-ball against Pete or Chet, or watch Pete take on Sunny. Requires Prospector Saloon pool, above. Enable FCSaloonNine.esp.'),
}
SAY={'Filthy Flashlight':'A real lamp with a visible beam and moving shadows. Wear it on your knuckles or your head, where the cord runs down to your wrist. Works in raster and RT. Use one copy of the flashlight.'}
sha=lambda b:hashlib.sha256(b).hexdigest()


def font(n,bold=True):
    return ImageFont.truetype(f'C:/Windows/Fonts/consola{"b" if bold else ""}.ttf',n)


def card(name,text,locked):
    """A picture for each entry, like the page of an old terminal."""
    W,H=960,640
    lit,mid,dim=(109,255,160),(63,191,114),(34,104,62)
    im=Image.new('RGB',(W,H),(5,20,12))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((14,14,W-15,H-15),26,outline=dim,width=3)
    d.text((56,48),'FILTHY CASUALS // UNIFIED INSTALLER',font=font(24,False),fill=mid)
    y=104
    big=62 if len(name)<24 else 46
    for line in textwrap.wrap(name.upper(),int(850/(big*.55))):
        d.text((54,y),line,font=font(big),fill=mid if locked else lit)
        y+=big*1.12
    d.text((56,y+10),'ACCESS DENIED. NOT YET.' if locked else 'READY TO INSTALL',font=font(28),fill=lit if locked else mid)
    y+=66
    d.line((56,y,W-56,y),fill=dim,width=2)
    y+=22
    size=27 if len(text)<330 else 22
    for line in textwrap.wrap(text,int(848/(size*.55))):
        d.text((56,y),line,font=font(size,False),fill=mid if locked else lit)
        y+=size*1.34
    if y>H-24:
        raise ValueError(('Text runs off its picture',name))
    if locked:
        for a,b in (((W-250,H-190),(W-70,H-50)),((W-70,H-190),(W-250,H-50))):
            d.line((*a,*b),fill=lit,width=20)
    for k in range(0,H,3):
        d.line((0,k,W,k),fill=None if k%3 else tuple(int(v*.55) for v in (5,20,12)))
    b=io.BytesIO()
    im.quantize(48).save(b,'PNG',optimize=True)
    return b.getvalue()


def tree(folder):
    return {p.relative_to(folder).as_posix():p for p in folder.rglob('*') if p.is_file() and not p.name.startswith('.fc-')}


def extras():
    # Pinned authored content only. Never copy an entire live mod directory,
    # even if today's copy happens to contain no player settings or logs.
    mods=slot.mo/'mods'
    roots={'Archery':mods/'Filthy Casual Archery','EasyPeasy':mods/'Filthy Casual EZ-PZ',
           'SaloonNine':mods/'Filthy Casual EZ-PZ'}
    pinned=json.loads((ROOT/'installer/optional-content.json').read_text(encoding='utf8'))
    out={}
    if len(pinned)!=170:raise ValueError('Review the optional content inventory')
    for name,digest in pinned.items():
        part,rel=name.split('/',1)
        home=roots[part]
        file=home/rel
        if (file.resolve()!=file or home not in file.parents or
            file.suffix.lower() not in {'.dds','.nif','.esp','.wav','.lip','.ogg'}):
            raise ValueError('Unexpected optional content '+name)
        data=file.read_bytes()
        if sha(data)!=digest:raise ValueError('Review changed optional input '+name)
        out[name]=data
    for name in ('Archery/NVSE/Plugins/SeatedControls.dll',
                 'Archery/NVSE/Plugins/SeatedControls/SeatedInput.dll',
                 'EasyPeasy/NVSE/Plugins/FCEasyPeasy.dll'):
        part,rel=name.split('/',1)
        out[name]=(roots[part]/rel).read_bytes()
    out['Archery/NVSE/Plugins/FilthyField/Archery.ini']=b'[Archery]\r\nTestKit=0\r\nLeftHanded=0\r\nAimArc=1\r\n'
    guests=ROOT/'pool-vr/guests'
    base='SaloonNine/NVSE/user_defined_functions/'
    for script in ('GuestLight','GuestMenu','GuestNotice','GuestSay','GuestSeat','GuestTurn'):
        out[base+'FilthyCasualPool/'+script+'.txt']=(guests/(script+'.txt')).read_bytes()
    out[base+'Minigames/Pool/Activate.txt']=(guests/'Activate.txt').read_bytes()
    return out


def configure(raw):
    doc=ET.fromstring(raw)
    doc.find('moduleName').text=TITLE
    pics={}
    steps=doc.find('installSteps')
    def option(home,name,text,kind,key=None,after=None):
        o=ET.Element('plugin',name=name)
        home.insert(len(home) if after is None else after,o)
        ET.SubElement(o,'description').text=text
        f=ET.SubElement(o,'files')
        if key and key!='SaloonNine':
            ET.SubElement(f,'folder',source=key,destination='',priority='10')
        if key:
            ET.SubElement(ET.SubElement(o,'conditionFlags'),'flag',name=key).text='on'
        ET.SubElement(ET.SubElement(o,'typeDescriptor'),'type',name=kind)
    group=doc.find('.//group[@name="Camera, vehicles & world"]/plugins')
    at=[p.get('name') for p in group].index('Prospector Saloon pool')+1
    for n,(key,(name,text)) in enumerate((k,ADDED[k]) for k in ('SaloonNine','EasyPeasy','Archery')):
        option(group,name,text,'Optional',key,at+n)
    # Shared runtime for the bows, which bring their own build of the core. The guests only make sense at a table.
    patterns=doc.find('conditionalFileInstalls/patterns')
    for p in patterns:
        if p.find('files/folder').get('source') in ('GameCore','GameInput','FilthyMenu'):
            ET.SubElement(p.find('dependencies'),'flagDependency',flag='Archery',value='on')
    p=ET.SubElement(patterns,'pattern')
    dep=ET.SubElement(p,'dependencies',operator='And')
    for k in ('Pool','SaloonNine'):
        ET.SubElement(dep,'flagDependency',flag=k,value='on')
    ET.SubElement(ET.SubElement(p,'files'),'folder',source='SaloonNine',destination='',priority='10')
    step=ET.Element('installStep',name='Locked until further notice')
    steps.insert(len(steps)-1,step)
    home=ET.SubElement(ET.SubElement(ET.SubElement(step,'optionalFileGroups',order='Explicit'),'group',name='You cannot have these yet',type='SelectAny'),'plugins',order='Explicit')
    for name,text in LOCKED:
        option(home,f'[X] {name}',text+' LOCKED. Not in this download.','NotUsable')
    for n,o in enumerate(doc.findall('.//plugin')):
        name=o.get('name')
        text=o.find('description')
        text.text=SAY.get(name,text.text).replace('TTR 1.2','TTWVR')
        if name.startswith('FO3 & FNV'):
            text.text+=' Friendly super mutant companions carry you too.'
        old=o.find('image')
        if old is not None:
            o.remove(old)
        path=f'fomod/images/{n:02}.png'
        o.insert(1,ET.Element('image',path=path))
        pics[path]=card(name.removeprefix('[X] '),text.text,name.startswith('[X]'))
    ET.indent(doc,space='  ')
    return ET.tostring(doc,encoding='utf8',xml_declaration=True),pics


def install(doc,folders,on):
    """What a mod manager would put on disk for these ticks, following the installer's own rules."""
    picked=[o for o in doc.findall('.//plugin') if o.get('name') in on and o.find('typeDescriptor/type').get('name')!='NotUsable']
    flags={f.get('name') for o in picked for f in o.findall('conditionFlags/flag')}
    jobs=[*doc.findall('requiredInstallFiles/folder'),*(f for o in picked for f in o.findall('files/folder'))]
    for p in doc.findall('conditionalFileInstalls/patterns/pattern'):
        d=p.find('dependencies')
        have=[f.get('flag') in flags for f in d]
        if (all if d.get('operator')=='And' else any)(have):
            jobs+=p.findall('files/folder')
    disk={}
    for level in (0,10):
        fresh={}
        for f in jobs:
            if int(f.get('priority','0'))!=level:
                continue
            for k,v in folders[f.get('source')].items():
                if k in fresh:
                    raise ValueError(('Two choices fight over a file',k,sorted(on)))
                fresh[k]=v
        disk.update(fresh)
    return disk


def verify(z):
    names=z.namelist()
    assert not z.testzip() and len({n.casefold() for n in names})==len(names)
    leak=[n for n in names if SECRET.search(n)]
    assert not leak,('Not for this download',leak[:5])
    doc=ET.fromstring(z.read(CONFIG))
    folders={}
    for n in names:
        a,b=n.split('/',1)
        folders.setdefault(a,{})[b.casefold()]=n
    opts=[o.get('name') for o in doc.findall('.//plugin')]
    locked=[n for n in opts if n.startswith('[X] ')]
    live=[n for n in opts if n not in locked]
    assert len(locked)==len(LOCKED)==9
    assert all(o.find('image').get('path') in names for o in doc.findall('.//plugin'))
    used={f.get('source') for f in doc.iter('folder')}
    assert used==set(folders)-{'fomod'},used^(set(folders)-{'fomod'})
    for o in doc.findall('.//plugin'):
        if o.get('name') in locked:
            assert o.find('typeDescriptor/type').get('name')=='NotUsable' and not len(o.find('files')) and o.find('conditionFlags') is None
    bare=install(doc,folders,set())
    count=1
    assert install(doc,folders,set(locked))==bare
    for size in (1,2):
        for on in itertools.combinations(live,size):
            install(doc,folders,set(on))
            count+=1
    core='nvse/plugins/seatedcontrols.dll'
    for n in live:
        if n==ADDED['Archery'][0]:
            d=install(doc,folders,{n})
            assert d[core].startswith('Archery/') and 'nvse/plugins/filthycasualnativesettings.dll' in d
    assert 'fcsaloonnine.esp' not in install(doc,folders,{ADDED['SaloonNine'][0]})
    # With everything ticked, what lands on disk must be what the headset slot runs.
    full=install(doc,folders,set(live))
    mods=slot.mo/'mods'
    want={}
    for m in (slot.name,'Filthy Casual Archery','Filthy Casual EZ-PZ'):
        want.update({k.casefold():p for k,p in tree(mods/m).items()})
    differ=[k for k,n in full.items() if k in want and k.rsplit('.',1)[-1] not in ('md','txt') and sha(z.read(n))!=sha(want[k].read_bytes())]
    text=[k for k,n in full.items() if k in want and k.startswith('nvse/') and k.endswith('.txt') and sha(z.read(n))!=sha(want[k].read_bytes())]
    assert not differ+text,('Not what was tested',differ+text)
    left=sorted(set(want)-set(full))
    print(f'{len(live)} choices, {len(locked)} locked, {count} selections, {len(full)} files with everything on, all matching the tested slot')
    print('Tested but left out:',*left,sep='\n  ')


def collect():
    """Checked gameplay inputs, before adding the legacy installer pages."""
    raw=SEED.read_bytes()
    if sha(raw)!=SEED_SHA:raise ValueError('Unexpected seed')
    base=json.loads(slot.manifest.read_text())
    folder=slot.manifest.parent
    here={k.casefold():p for k,p in tree(folder).items()}
    known={k.casefold():v for k,v in base.items()}
    payload={}
    changed=[]
    with ZipFile(io.BytesIO(raw)) as src:
        for n in src.namelist():
            if n.startswith('fomod/'):
                continue
            data=src.read(n)
            k=n.split('/',1)[1].casefold()
            if k in known and not k.endswith('.md'):      # Settings files are the player's own, so the slot does not vouch for them.
                fresh=here[k].read_bytes()
                if sha(fresh)!=known[k]:raise ValueError('The tested slot was edited '+k)
                if fresh!=data:
                    changed.append(n)
                    data=fresh
            payload[n]=data
        for k in ('meshes/FilthyCasual/wheel-guide.nif','textures/FilthyCasual/wheel-guide.dds'):
            payload['GameCore/'+k]=here[k.casefold()].read_bytes()
        k='NVSE/user_defined_functions/FilthyCasual/City/Blueprints.txt'
        payload['CityPlans/'+k]=here[k.casefold()].read_bytes()
        config=src.read(CONFIG)
        info=ET.fromstring(src.read(INFO))
    old=[n for n in payload if n.lower().endswith('.dll') and not n.startswith('Support/') and n.split('/',1)[1].casefold() not in here]
    if old:raise ValueError(('Not in the tested slot',old))
    payload['Flashlight/README.md']=b'# TTWVR 1.3.1 playtest\n\nThe notes below describe the earlier 1.2 build.\n\n'+payload['Flashlight/README.md']
    payload.update(extras())
    return payload,info,config,changed


def build():
    payload,info,raw,changed=collect()
    config,pics=configure(raw)
    info.find('Name').text=TITLE
    info.find('Version').text='1.3.1-playtest'
    info.find('Description').text='Pick the VR features you want. Leave the rest. Some need other mods, listed beside each one. The locked page shows what is coming.'
    payload[CONFIG]=config
    payload[INFO]=ET.tostring(info,encoding='utf8',xml_declaration=True)
    payload.update(pics)
    temp=OUT.with_suffix('.pending')
    try:
        with ZipFile(temp,'w',ZIP_DEFLATED,compresslevel=5) as z:
            for k,v in payload.items():
                z.writestr(k,v)
        with ZipFile(temp) as z:
            verify(z)
        temp.replace(OUT)
    finally:
        temp.unlink(missing_ok=True)
    (ROOT/'outputs/Filthy-Casuals-Lineup.html').write_bytes(LINEUP.read_bytes())
    print('Refreshed from the slot:',len(changed),'files')
    print(OUT,OUT.stat().st_size>>20,'MB',sha(OUT.read_bytes()))


if __name__=='__main__':
    build()
