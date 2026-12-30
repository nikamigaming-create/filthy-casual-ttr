"""Build an add-on to an installed Filthy Casual Pool. Never ingest base-game archives."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile,ZIP_DEFLATED
import struct,hashlib
import dialogue as d
import installer as base
import table_talk as speech
import saloon_labels as labels

ROOT=d.ROOT
HERE=ROOT/'easy-pete'
BUILD=ROOT/'build/saloon'
OUTPUT=ROOT/'outputs/EZ-PZ-Saloon-Nine.zip'
ESP=speech.PLUGIN
POOL='NVSE/Plugins/FilthyCasualPool.dll'
SCRIPTS='NVSE/user_defined_functions/FilthyCasualPool/'
ACTIVATE='NVSE/user_defined_functions/Minigames/Pool/Activate.txt'
UDF=('GuestSeat','GuestMenu','GuestNotice','GuestSay','GuestTurn','GuestLight')
meta={'fomod/info.xml':'''<fomod><Name>EZ-PZ | Saloon Nine</Name><Author>Filthy Casuals</Author>
<Version>0.2.0</Version><Description>Visit the Prospector Saloon pool table. Play Sunny, Pete or Chet, or watch Pete take on Sunny.</Description></fomod>''',
'fomod/ModuleConfig.xml':'''<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<moduleName>EZ-PZ | Saloon Nine for TTR 1.2</moduleName>
<requiredInstallFiles><folder source="Saloon" destination="" /></requiredInstallFiles>
<installSteps order="Explicit"><installStep name="Prospector Saloon">
<optionalFileGroups order="Explicit"><group name="Easy Pete" type="SelectAny"><plugins order="Explicit">
<plugin name="Easy Peasy Robot"><description>Optional weathered prospector robot for the original Easy Pete. Includes nine voiced lines with adult language. Leave clear for human Pete. Install after a prepared Filthy Casual Pool for TTR 1.2. Enable FCSaloonNine.esp and, with this option, FCEasyPeasy.esp.</description>
<files><folder source="Robot" destination="" /></files><typeDescriptor><type name="Optional" /></typeDescriptor>
</plugin></plugins></group></optionalFileGroups></installStep></installSteps></config>'''}

LINE_COUNT=len(speech.SUN)+len(speech.SHOP)

def esp():
    # Three independent travel destinations. Never change a vanilla package.
    h=d.rec('TES4',0,d.sub('HEDR',struct.pack('<fII',1.34,8+LINE_COUNT*3,0x820+2*LINE_COUNT))+d.sub('CNAM','Filthy Casuals')+
            d.sub('SNAM','Saloon Nine | guest travel')+d.sub('MAST','FalloutNV.esm')+d.sub('DATA',bytes(8)))
    packs=b''
    for i,name in enumerate(('Pete','Chet','Sunny')):
        fields=d.sub('EDID','FCNineTravel'+name)+d.sub('PKDT',struct.pack('<IB3sI',0x00208202,6,bytes(3),0))
        fields+=d.sub('PLDT',struct.pack('<III',0,0x107d7b,0))+d.sub('PSDT',bytes.fromhex('ffff00ff00000000'))
        for event in ('POBA','POEA','POCA'):
            fields+=d.sub(event,b'')+d.sub('INAM',bytes(4))+d.sub('SCHR',struct.pack('<4IHH',0,0,0,0,0,1))+d.sub('TNAM',bytes(4))
        packs+=d.rec('PACK',0x01000800+i,fields)
    # A warm key over the felt. Created only during the match, no cell override.
    light=d.rec('LIGH',0x01000803,d.sub('EDID','FCNineBilliardLight')+d.sub('OBND',bytes(12))+
            d.sub('DATA',struct.pack('<iI4BIffII',-1,330,255,221,174,0,0,1.,90.,0,0))+
            d.sub('FNAM',struct.pack('<f',1.36)))
    # Short throw amber fill from the jukebox. Limit spill on the cloth.
    light+=d.rec('LIGH',0x01000804,d.sub('EDID','FCNineJukeboxLight')+d.sub('OBND',bytes(12))+
            d.sub('DATA',struct.pack('<iI4BIffII',-1,177,248,227,183,0,0,1.,90.,0,0))+
            d.sub('FNAM',struct.pack('<f',.88)))
    return h+d.group(b'LIGH',0,light)+d.group(b'PACK',0,packs)+speech.topics()

def payloads():
    pool={ESP:esp(),POOL:(BUILD/'pool'/POOL).read_bytes()}
    for key in labels.paths():pool[key]=(BUILD/'pool'/key).read_bytes()
    scripts=ROOT/'pool-vr/guests'
    for name in (*UDF,'Activate'):
        src=(scripts/(name+'.txt')).read_bytes()
        assert len(src)<0x4000 and src.isascii()
        pool[ACTIVATE if name=='Activate' else SCRIPTS+name+'.txt']=src
    for i in range(LINE_COUNT):
        for ext in ('.lip','.ogg'):
            rel=speech.path(i).with_suffix(ext)
            pool[rel.as_posix()]=(speech.OUT/rel).read_bytes()
    robot={}
    for key in sorted(base.FILES):
        if key==base.MESH or key.startswith('textures/'):
            robot[key]=(d.BUILD/key).read_bytes()
    for key in (d.PLUGIN,base.DLL):
        robot[key]=(BUILD/'robot'/key).read_bytes()
    for i in range(len(d.MATCH)):
        for ext in ('.ogg','.lip'):
            key=(d.VOICE/(d.stem(i)+ext)).as_posix()
            robot[key]=(BUILD/'robot'/key).read_bytes()
    return pool,robot

def selection(z,enabled):
    tree=ET.fromstring(z.read(base.CONFIG))
    always=tree.find('requiredInstallFiles/folder')
    options=tree.findall(".//group[@type='SelectAny']/plugins/plugin[@name='Easy Peasy Robot']")
    if len(options)!=1 or options[0].find('typeDescriptor/type').get('name')!='Optional':
        raise ValueError('Expected a single optional robot')
    selected=[always,options[0].find('files/folder')][:1+int(enabled)]
    files={}
    for node in selected:
        assert node.attrib['destination']==''
        prefix=node.attrib['source']+'/'
        for name in z.namelist():
            if name.startswith(prefix):
                rel=name[len(prefix):]
                if rel in files or '..' in Path(rel).parts or Path(rel).is_absolute():raise ValueError('Bad relative path')
                files[rel]=z.read(name)
    return files

def check(path):
    pool,robot=payloads()
    with ZipFile(path) as z:
        assert not z.testzip()
        counts=len(pool)+len(robot)+len(meta)+1
        assert len(set(n.casefold() for n in z.namelist()))==len(z.namelist())==counts
        assert selection(z,False)==pool and selection(z,True)==pool|robot
    return base.digest(path)

def package():
    # PyFFI builds an indexed string table from a set. Write the mesh once
    # with a stable order and compare its exact bytes in the separate QA run.
    import subprocess,sys,os
    subprocess.run([sys.executable,'-B',str(HERE/'saloon_labels.py')],check=True,
                   env={**os.environ,'PYTHONHASHSEED':'0'})
    pool,robot=payloads()
    payload={'Saloon/'+k:v for k,v in pool.items()}
    payload.update({'Robot/'+k:v for k,v in robot.items()})
    payload.update({k:v.encode('utf8') for k,v in meta.items()})
    payload['README.txt']=(HERE/'saloon-guide.txt').read_bytes()
    staged=OUTPUT.with_suffix('.tmp')
    try:
        from zipfile import ZipInfo
        with ZipFile(staged,'w',compression=ZIP_DEFLATED,compresslevel=7) as z:
            for name,body in sorted(payload.items()):
                info=ZipInfo(name,(2026,12,16,0,0,0))
                z.writestr(info,body,compress_type=ZIP_DEFLATED,compresslevel=7)
        digest=check(staged)
        staged.replace(OUTPUT)
        print(OUTPUT,OUTPUT.stat().st_size,digest,len(pool),len(robot))
    finally:staged.unlink(missing_ok=True)

if __name__=='__main__':package()
