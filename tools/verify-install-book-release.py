from pathlib import Path
import json,hashlib,zipfile,shutil
r=Path(__file__).resolve().parents[1]
a=r/'outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.2.zip'
target=Path(r'D:\TTWVR\MO2\mods\Filthy Casual TTR')
backup=r/'work/book-release-install/backup-current'
profiles=[Path(r'D:\TTWVR\MO2\profiles\TTWVR - Seated Custom'),Path(r'D:\TTWVR\MO2\profiles\TTWVR - Filthy Casuals Vehicle Test')]
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
with zipfile.ZipFile(a) as z:
 manifest=json.loads(z.read('manifest.json'));names=set(z.namelist());expected={x['path'] for x in manifest['files']}|{'manifest.json'}
 assert names==expected and len(names)==len(z.namelist()),'Unexpected or duplicate archive paths'
 for f in manifest['files']:
  assert hashlib.sha256(z.read(f['path'])).hexdigest().upper()==f['sha256'],f['path']
 assert len([n for n in names if n.startswith('textures/FilthyCasual/Book/page-') and n.rsplit('/',1)[1][5:7].isdigit()])==12
 assert 'textures/FilthyCasual/Book/back-cover.dds' in names
 assert len([n for n in names if n.startswith('NVSE/user_defined_functions/FilthyCasual/')])==9
 dlls=sorted(n for n in names if n.lower().endswith('.dll'))
 assert dlls==['NVSE/Plugins/SeatedControls.dll','NVSE/Plugins/SeatedControls/SeatedInput.dll'],dlls
 assert not any('simulator' in n.lower() or 'ttwvr.dll' in n.lower() or 'support.dll' in n.lower() for n in names)
 assert hashfile(Path(r'D:\TTWVR\MO2\mods\TTWVR\NVSE\Plugins\TTWVR.dll'))==manifest['supportedTTWVR']
 assert hashlib.sha256(z.read('NVSE/Plugins/SeatedControls.dll')).hexdigest().upper()==hashfile(r/'build/SeatedControls.dll')
 assert hashlib.sha256(z.read('NVSE/Plugins/SeatedControls/SeatedInput.dll')).hexdigest().upper()==hashfile(r/'build/SeatedInput.dll')
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--install',action='store_true');args=p.parse_args()
 receipt={'version':manifest['version'],'archive':str(a),'sha256':hashfile(a),'files':len(names),'bookPages':12,'nativeScripts':9,'dlls':dlls,'installed':False,'preserved':[]}
 if args.install:
  import subprocess
  check=subprocess.run(['powershell','-NoProfile','-Command','if(Get-Process FalloutNV -ErrorAction SilentlyContinue){exit 3}'],capture_output=True)
  assert check.returncode==0,'Game running; refusing install'
  preserved={str(p):hashfile(p) for p in target.rglob('*.ini') if p.name!='meta.ini'}
  overwrite=Path(r'D:\TTWVR\MO2\overwrite\NVSE\Plugins\SeatedControls.ini.features.ini')
  if overwrite.exists():preserved[str(overwrite)]=hashfile(overwrite)
  installed=[]
  for n in sorted(names):
   dst=(target/n).resolve();assert target.resolve() in dst.parents,n
   if dst.exists() and dst.suffix.lower()=='.ini' and dst.name!='meta.ini':receipt['preserved'].append(n);continue
   if dst.exists():
    old=backup/'mod'/n;old.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,old)
   dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(n));installed.append(n)
  for profile in profiles:
   for name in ('plugins.txt','loadorder.txt'):
    dest=profile/name
    if not dest.exists():continue
    before=dest.read_bytes();old=backup/'profiles'/profile.name/name;old.parent.mkdir(parents=True,exist_ok=True);old.write_bytes(before)
    text=before.decode('utf-8-sig');book='Filthy Casual Controls Book.esp'
    lines=text.splitlines()
    if book not in [s.lstrip('*') for s in lines]:
     dest.write_bytes(before+(b'' if before.endswith(b'\n') else b'\r\n')+book.encode()+b'\r\n')
  for n in installed:assert hashlib.sha256(z.read(n)).hexdigest().upper()==hashfile(target/n),n
  for name,sha in preserved.items():assert hashfile(Path(name))==sha,name
  receipt['installed']=True;receipt['installedFiles']=len(installed);receipt['personalSettingsVerified']=len(preserved)
 (r/'evidence/book-release-package.json').write_text(json.dumps(receipt,indent=2))
 print(json.dumps(receipt,indent=2))
