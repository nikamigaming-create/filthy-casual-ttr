from pathlib import Path
import hashlib,json,zipfile,subprocess,shutil
r=Path(__file__).resolve().parents[1]
a=r/'outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.3.zip'
target=Path(r'D:\TTWVR\MO2\mods\Filthy Casual TTR')
sha=lambda data:hashlib.sha256(data).hexdigest().upper()
with zipfile.ZipFile(a) as z:
 names=z.namelist();m=json.loads(z.read('manifest.json'))
 assert len(names)==len(set(names))
 assert set(names)=={f['path'] for f in m['files']}|{'manifest.json'}
 for f in m['files']:assert sha(z.read(f['path']))==f['sha256'],f['path']
 dlls=sorted(n for n in names if n.lower().endswith('.dll'))
 assert dlls==sorted(['NVSE/Plugins/SeatedControls.dll','NVSE/Plugins/SeatedControls/SeatedInput.dll','NVSE/Plugins/FilthyCasualVehicles.dll','NVSE/Plugins/FilthyCasualVehicles/FilthyCasualVehiclesInput.dll']),dlls
 assert not any('ttwvr.dll' in n.lower() or 'support.dll' in n.lower() or 'simulator' in n.lower() for n in names)
 assert not any(n.lower().startswith(('meshes/vehicles/','meshes/creatures/vertibird/','textures/vehicles/')) for n in names)
 assert sha(Path(r'D:\TTWVR\MO2\mods\TTWVR\NVSE\Plugins\TTWVR.dll').read_bytes())==m['supportedTTWVR']
 files={'NVSE/Plugins/SeatedControls.dll':'build/SeatedControls.dll','NVSE/Plugins/SeatedControls/SeatedInput.dll':'build/SeatedInput.dll','docs/SETTINGS.md':'docs/SETTINGS.md'}
 for n,src in files.items():assert sha(z.read(n))==sha((r/src).read_bytes()),n
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--install',action='store_true');args=parser.parse_args()
 receipt={'version':m['version'],'archive':str(a),'archiveSHA256':sha(a.read_bytes()),'manifestVerified':len(m['files']),'dlls':dlls,'installedSettings':False,'vehicleRuntimeAccepted':False}
 if args.install:
  assert subprocess.run(['powershell','-NoProfile','-Command','if(Get-Process FalloutNV -ErrorAction SilentlyContinue){exit 3}'],capture_output=True).returncode==0,'Game is running'
  settings={str(p):sha(p.read_bytes()) for p in target.rglob('*.ini') if p.name!='meta.ini'}
  backup=r/'work/settings-install/backup-current'
  for n in files:
   dest=target/n
   if dest.exists():old=backup/n;old.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dest,old)
   dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(n));assert sha(dest.read_bytes())==sha(z.read(n))
  for n,h in settings.items():assert sha(Path(n).read_bytes())==h,n
  receipt.update(installedSettings=True,installedFiles=list(files),personalINIsPreserved=len(settings))
 (r/'evidence/settings-release-package.json').write_text(json.dumps(receipt,indent=2))
 print(json.dumps(receipt,indent=2))
