from pathlib import Path
import zipfile,json,hashlib,re,subprocess,shutil
r=Path(__file__).resolve().parents[1];target=Path(r'D:\TTWVR\MO2\mods\Filthy Casual TTR');archive=r/'outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.3.zip'
assert subprocess.run(['powershell','-NoProfile','-Command','if(Get-Process FalloutNV -ErrorAction SilentlyContinue){exit 3}'],capture_output=True).returncode==0,'Game running'
sha=lambda x:hashlib.sha256(x).hexdigest().upper()
backup=r/'work/all-features-install/backup-current'
def preserve(p,rel):
 if p.exists():out=backup/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,out)
with zipfile.ZipFile(archive) as z:
 m=json.loads(z.read('manifest.json'));names=z.namelist();assert len(names)==len(set(names));assert set(names)=={v['path'] for v in m['files']}|{'manifest.json'}
 for f in m['files']:assert sha(z.read(f['path']))==f['sha256'],f['path']
 assert sha(Path(r'D:\TTWVR\MO2\mods\TTWVR\NVSE\Plugins\TTWVR.dll').read_bytes())==m['supportedTTWVR']
 for path,source in [('NVSE/Plugins/SeatedControls.dll','build/SeatedControls.dll'),('NVSE/Plugins/SeatedControls/SeatedInput.dll','build/SeatedInput.dll'),('NVSE/Plugins/FilthyCasualVehicles.dll','build/vehicle-vr/FilthyCasualVehicles.dll')]:assert sha(z.read(path))==sha((r/source).read_bytes())
 installed=[]
 for n in names:
  dst=(target/n).resolve();assert target.resolve() in dst.parents
  if dst.exists() and dst.suffix.lower()=='.ini' and dst.name!='meta.ini':continue
  content=z.read(n)
  if dst.exists() and dst.read_bytes()==content:continue
  preserve(dst,Path('mod')/n);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(content);installed.append(n)
 for n in installed:assert sha((target/n).read_bytes())==sha(z.read(n))
# Explicit test preferences. Preserve unrelated values, offsets and bindings.
def set_ini(p,changes):
 preserve(p,Path('settings')/p.parent.name/p.name)
 s=p.read_text(encoding='utf-8-sig') if p.exists() else ''
 for section,items in changes.items():
  match=re.search(r'(?mi)^\['+re.escape(section)+r'\]\s*$',s)
  if not match:s=s.rstrip()+'\n\n['+section+']\n';match=re.search(r'(?mi)^\['+re.escape(section)+r'\]\s*$',s)
  end=re.search(r'(?m)^\[',s[match.end():]);last=match.end()+end.start() if end else len(s)
  body=s[match.end():last]
  for key,value in items.items():
   pattern=r'(?mi)^'+re.escape(key)+r'=.*$'
   if re.search(pattern,body):body=re.sub(pattern,key+'='+str(value),body)
   else:body=body.rstrip()+'\n'+key+'='+str(value)+'\n'
  s=s[:match.end()]+body+s[last:]
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
choices=re.findall(r'\{"([A-Za-z]+)","', (r/'feature_setup.hpp').read_text())
assert len(choices)==23
features={key:int(key not in ('Pool','Workshop','Command')) for key in choices}
featurePath=Path(r'D:\TTWVR\MO2\overwrite\NVSE\Plugins\SeatedControls.ini.features.ini')
set_ini(featurePath,{'Setup':{'Version':1},'Features':features})
prefs={'Hands':{'FingerGestures':1},'Sprint':{'Enabled':1,'ShowNotification':1},'UI':{'ShowSelectorPopups':1},'Weapons':{'SeatedAmmoPouch':1},'Reload':{'RecoverWorldMagazines':1},'Presentation':{'StableWorldPanels':1},'WristLight':{'Enabled':1,'GloveMount':1}}
set_ini(target/'NVSE/Plugins/SeatedControls.ini',prefs)
override=Path(r'D:\TTWVR\MO2\overwrite\NVSE\Plugins\SeatedControls.ini')
if override.exists():set_ini(override,prefs)
# Native dependencies remain installed independently; use the current bundled DLLs.
profile=Path(r'D:\TTWVR\MO2\profiles\TTWVR - Filthy Casuals Vehicle Test\modlist.txt');preserve(profile,'profile/modlist.txt')
lines=profile.read_text(encoding='utf-8-sig').splitlines();enable=['Filthy Casual TTR','Filthy Casual Vehicles - Local Assets'];disable=['Filthy Casual Vehicles - Development','TTWVR - Vertibird Development']
for mod in enable:assert (target.parent/mod).is_dir(),mod
lines=[line for line in lines if len(line)<2 or line[1:] not in enable]
lines=[('-'+line[1:]) if len(line)>1 and line[1:] in disable else line for line in lines]
profile.write_text('\n'.join(['# Combined final headset test']+['+'+n for n in enable]+[n for n in lines if not n.startswith('#')])+'\n',encoding='utf-8')
import configparser
c=configparser.ConfigParser();c.read(featurePath);assert sum(c.getint('Features',k) for k in choices)==20
receipt={'archive':str(archive),'sha256':sha(archive.read_bytes()),'updatedFiles':installed,'featureMask':6553599,'enabled':[k for k,v in features.items() if v],'unavailable':['Pool','Workshop','Command'],'profile':str(profile),'savesModified':False,'bindingsModified':False}
(r/'evidence/all-features-installed.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({'updatedFiles':len(installed),'enabled':receipt['enabled'],'unavailable':receipt['unavailable'],'sha256':receipt['sha256']},indent=2))
