"""Explicit authored-content allowlist. Never package private reference inputs."""
from pathlib import Path
import json,time,zipfile,hashlib,io,sys,math
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
r=Path(r'D:/code/ttwvr-seated-controls');sys.path.insert(0,str(r/'vehicle-vr'));from owned_assets import read_asset
out=r/'outputs/bighorner-equipment';out.mkdir(exist_ok=True)
content=r/'build/bighorner-tack';parts=json.loads((r/'assets/bighorner-tack/components.json').read_text())
names={c['name']+'.nif' for c in parts}|{v+'-world.nif' for v in ('saddle','light','reinforced','heavy','bags')}
files=[(content/'Filthy Casual Bighorner Tack.esp','Filthy Casual Bighorner Tack.esp')]
native=set();checks=[]
for name in sorted(names):
 path=content/'Meshes/FilthyCasual/Bighorner'/name;d=N.Data();d.read(path.open('rb'))
 assert all(x.name.startswith(b'FCTack_') for x in d.roots)
 shapes=[x for x in d.get_global_iterator() if isinstance(x,N.NiTriShape)]
 assert shapes and not any(x.skin_instance for x in shapes)
 for shape in shapes:
  assert all(math.isfinite(c) for v in shape.data.vertices for c in (v.x,v.y,v.z))
  assert shape.data.num_vertices>0 and shape.data.num_triangles>0
  for p in shape.properties:
   if isinstance(p,N.BSShaderPPLightingProperty):
    for i in (0,1):
     tex=p.texture_set.textures[i].decode().replace('\\','/');assert tex.lower().startswith(('textures/armor/','textures/filthycasual/bighorner/'))
     if tex.lower().startswith('textures/armor/'):native.add(tex)
 checks.append(dict(name=name,triangles=sum(s.data.num_triangles for s in shapes),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 files.append((path,'Meshes/FilthyCasual/Bighorner/'+name))
for path in (content/'Textures/FilthyCasual/Bighorner').glob('*.dds'):
 assert path.stem.removesuffix('_n') in ('leather','edge','blanket','steel','olive','rust','brass','stitch')
 files.append((path,'Textures/FilthyCasual/Bighorner/'+path.name))
for tex in native:assert read_asset(r'D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data',tex)
for script in sorted((r/'native-scripts/FilthyCasual/Vehicles').glob('*.txt')):
 files.append((script,'NVSE/user_defined_functions/FilthyCasual/Vehicles/'+script.name))
for name in ('Tune', 'Notify', 'NotifyOff'):
 files.append((r/'native-scripts/FilthyCasual/Radio'/(name+'.txt'), 'NVSE/user_defined_functions/FilthyCasual/Radio/'+name+'.txt'))
files.extend([(r/'build/vehicle-vr/FilthyCasualVehicles.dll','NVSE/Plugins/FilthyCasualVehicles.dll'),(r/'build/vehicle-vr/FilthyCasualVehiclesInput.dll','NVSE/Plugins/FilthyCasualVehicles/FilthyCasualVehiclesInput.dll'),(r/'docs/BIGHORNER-EQUIPMENT.md','BIGHORNER-EQUIPMENT.md'),(r/'assets/bighorner-tack/LICENSE.txt','BIGHORNER-MATERIALS.txt')])
zip_path=out/'Filthy-Casual-Bighorner-Equipment-test.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,6) as z:
 for path,name in files:z.write(path,name)
 z.writestr('INSTALL.txt','LOCAL TEST CANDIDATE\nTested with TTR 1.1.7 and Filthy Casuals 1.8.0-beta.4-rc.11.\nInstall after the matching Filthy Casuals core in MO2 and enable the equipment ESP.\nEnable Riding in Filthy Casuals settings. See BIGHORNER-EQUIPMENT.md for Chet, fitting and bags.\nThis ZIP changes no personal INI settings or saves. It contains no retail textures or meshes.\nBefore uninstalling, turn Riding off, let the game apply it, save and exit so owned protection bonuses are removed.\nNot a public release or a claim of physical headset acceptance.\n')
with zipfile.ZipFile(zip_path) as z:
 assert z.testzip() is None
 assert not any('/armor/' in n.lower() or 'work/' in n.lower() or 'owned-' in n.lower() for n in z.namelist())
report=dict(components=len(parts),inventoryForms=5,nifFiles=len(names),nativeTextureReferences=sorted(native),retailFilesIncluded=False,checks=checks,zip=str(zip_path),zipSha256=hashlib.sha256(zip_path.read_bytes()).hexdigest())
(out/'package-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='checks'},indent=2))
