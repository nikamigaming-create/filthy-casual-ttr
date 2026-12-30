"""Add the private Easy Peasy Robot checkbox to the modular TTR 1.2 build."""
import hashlib
import runpy
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from dialogue import ROOT, BUILD, PLUGIN, VOICE, OPTIONS, stem

NAME = 'Easy Peasy Robot'
KEY = 'EasyPeasy'
CONFIG = 'fomod/ModuleConfig.xml'
INFO = 'fomod/info.xml'
IMAGE = 'fomod/images/easy-peasy.png'
OUTPUT = ROOT/'outputs/Filthy-Casuals-TTR-1.2-Easy-Peasy.zip'
BASE = OUTPUT.with_name('Filthy-Casuals-TTR-1.2-Gameplay-QA.zip')
CORE = 'NVSE/Plugins/SeatedControls.dll'
DLL = 'NVSE/Plugins/FCEasyPeasy.dll'
MESH = 'meshes/FilthyCasual/EasyPeasy/Prospector.nif'
MATERIALS = ('Brass Buckle Canvas Denim Enamel Fade Felt FeltEdge Fold Gasket Hem '
             'Hide Ink Iron Ivory Lens Lip Print Pupil Scarlet Thread').split()
FILES = {PLUGIN, DLL, MESH}
FILES.update(f'textures/FilthyCasual/EasyPeasy/{name}{suffix}.dds'
             for name in MATERIALS for suffix in ('','_n'))
FILES.update((VOICE/(stem(i)+ext)).as_posix() for i in range(len(OPTIONS)) for ext in ('.ogg','.lip'))
DESCRIPTION = (
    "Meet EZ-PZ outside the Prospector Saloon in Goodsprings. Changes Easy Pete's appearance, "
    "keeps his usual conversation and adds four voiced jokes with adult language. "
    "Requires the supported FNV, xNVSE, JIP LN and TTR 1.2 build. Enable FCEasyPeasy.esp. "
    "For the video layout also select Stable HUD & beside-speaker dialogue."
)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def assets():
    if {p.relative_to(BUILD).as_posix() for p in BUILD.rglob('*') if p.is_file()} != FILES:
        raise ValueError('Unexpected file or incomplete robot build')
    return {key:(BUILD/key).read_bytes() for key in sorted(FILES)}

def selection(archive, enabled):
    """Only the data selected by this checkbox. Keep the original FOMOD routes independent."""
    config = ET.fromstring(archive.read(CONFIG))
    options = config.findall(f".//group[@type='SelectAny']/plugins/plugin[@name='{NAME}']")
    if len(options)!=1 or options[0].find('typeDescriptor/type').get('name')!='Optional':
        raise ValueError('Expected one optional checkbox')
    source = options[0].find('files/folder')
    if source.attrib!={'source':KEY,'destination':''}:
        raise ValueError('Unexpected installation path')
    if len(config.findall(f".//folder[@source='{KEY}']"))!=1:
        raise ValueError('Multiple routes to the robot')
    if config.find(f".//flagDependency[@flag='{KEY}']") is not None:
        raise ValueError('Robot must work independently')
    if options[0].find('image').get('path')!=IMAGE or not archive.read(IMAGE).startswith(b'\x89PNG'):
        raise ValueError('Missing installer preview')
    names={n.split('/',1)[1] for n in archive.namelist() if n.startswith(KEY+'/')}
    if names!=FILES:
        raise ValueError('Unexpected robot payload')
    return {key:archive.read(KEY+'/'+key) for key in sorted(names)} if enabled else {}

def build():
    sys.path.insert(0,str(ROOT/'tools'))
    suite = runpy.run_path(str(ROOT/'tools/package-ttr120-gameplay.py'))
    with ZipFile(BASE) as archive:
        payload = {path:archive.read(path) for path in archive.namelist()}
    config=ET.fromstring(payload[CONFIG])
    group=config.find(".//group[@name='Camera, vehicles & world'][@type='SelectAny']/plugins")
    if group is None or any(n.startswith(KEY+'/') for n in payload):
        raise ValueError('Expected unmodified modular QA installer')
    config.find('moduleName').text='Filthy Casuals for TTR 1.2 / Easy Peasy Robot'
    option=ET.Element('plugin',name=NAME)
    group.insert(0,option)
    ET.SubElement(option,'description').text=DESCRIPTION
    ET.SubElement(option,'image',path=IMAGE)
    ET.SubElement(ET.SubElement(option,'files'),'folder',source=KEY,destination='')
    ET.SubElement(ET.SubElement(option,'conditionFlags'),'flag',name=KEY).text='on'
    ET.SubElement(ET.SubElement(option,'typeDescriptor'),'type',name='Optional')
    payload[CONFIG]=suite['xml'](config)
    info=ET.fromstring(payload[INFO])
    info.find('Name').text=config.findtext('moduleName')
    info.find('Description').text=DESCRIPTION+'\n\n'+info.findtext('Description')
    info.find('Version').text='0.9.0-easy-peasy'
    payload[INFO]=suite['xml'](info)
    payload['GameCore/'+CORE]=(ROOT/'build/easy-pete-core/SeatedControls.dll').read_bytes()
    payload['Readme/docs/Easy-Peasy-Robot.txt']=(ROOT/'easy-pete/player-guide.txt').read_bytes()
    payload[IMAGE]=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',
        str(ROOT/'work/easy-pete/opener.mp4'),'-vf',r'select=eq(n\,34),scale=560:560',
        '-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1'],timeout=15)
    robot=assets()
    for path,data in robot.items():
        payload[KEY+'/'+path]=data
    with NamedTemporaryFile(dir=OUTPUT.parent,suffix='.zip',delete=False) as temp:
        staged=Path(temp.name)
    try:
        with ZipFile(staged,'w',ZIP_DEFLATED,compresslevel=6) as z:
            for path,data in payload.items():
                z.writestr(path,data)
        with ZipFile(staged) as z:
            if z.testzip() or len({n.casefold() for n in z.namelist()})!=len(payload):
                raise ValueError('Bad CRC or case collision')
            suite['validate'](ET.fromstring(z.read(CONFIG)),z.namelist())
            if selection(z,False) or selection(z,True)!=robot:
                raise ValueError('Invalid checkbox payload')
        staged.replace(OUTPUT)
    finally:
        staged.unlink(missing_ok=True)
    print('Robot selection',len(robot),'files. Base SHA-256',digest(BASE))
    print(OUTPUT,digest(OUTPUT))

if __name__=='__main__':
    build()
