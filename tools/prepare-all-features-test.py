from pathlib import Path
import zipfile, shutil, re, json
r=Path(r'D:/code/ttwvr-seated-controls');mo=Path(r'D:/TTWVR/MO2');profile=mo/'profiles/TTWVR - All Features Test';source=mo/'profiles/TTWVR - Filthy Casuals Vehicle Test';mod=mo/'mods/Filthy Casual All Features - Local Test'
profile.mkdir(exist_ok=True);mod.mkdir(exist_ok=True)
with zipfile.ZipFile(r/'outputs/Filthy-Casual-All-Features-LOCAL-TEST.zip') as z:
 for n in z.namelist():
  p=mod/n;assert p.resolve().is_relative_to(mod.resolve());p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
for n in ['Fallout.ini','FalloutPrefs.ini','FalloutCustom.ini','archives.txt','settings.ini','savepath.ini']:
 if (source/n).exists() and not (profile/n).exists():shutil.copy2(source/n,profile/n)
enable=['TTWVR - Local Graphics','Filthy Casual All Features - Local Test','Filthy Casual Pool - Equipment Development','Pool Tables Of The Mojave','TTWVR 1.1.7 - Compatibility Test']
lines=(source/'modlist.txt').read_text(encoding='utf-8-sig').splitlines();lines=[l for l in lines if len(l)<2 or l[1:] not in enable]
(profile/'modlist.txt').write_text('\n'.join(['+'+n for n in enable]+lines)+'\n')
extra=['Pool Table Minigame.esp','Filthy Casual Pool.esp','Filthy Casual Pool Equipment.esp','Filthy Casual Bighorner Tack.esp']
for n in ['plugins.txt','loadorder.txt']:
 lines=(source/n).read_text(encoding='utf-8-sig').splitlines();(profile/n).write_text('\n'.join(lines+[x for x in extra if x not in lines])+'\n')
saves=profile/'saves';saves.mkdir(exist_ok=True)
for stem in ['FC_Vehicles_Stocked','FC_Book_Ready']:
 for ext in ['.fos','.nvse']:
  p=source/'saves'/(stem+ext)
  if p.exists() and not (saves/p.name).exists():shutil.copy2(p,saves/p.name)
# Copy personal configuration; only change explicitly isolated test preferences.
config=profile/'FilthyCasual-Test.ini'
if not config.exists():
 original=mo/'mods/Filthy Casual TTR/NVSE/Plugins/SeatedControls.ini'
 text=original.read_text(encoding='utf-8-sig')
 def put(section,key,value):
  global text
  pat=r'(?ms)(^\['+re.escape(section)+r'\][^\r\n]*\r?\n)(.*?)(?=^\[|\Z)';m=re.search(pat,text)
  if not m:text+='\n['+section+']\n'+key+'='+str(value)+'\n';return
  body=m.group(2);line=r'(?m)^'+re.escape(key)+r'=.*$'
  body=re.sub(line,key+'='+str(value),body) if re.search(line,body) else body.rstrip()+'\n'+key+'='+str(value)+'\n'
  text=text[:m.start(2)]+body+text[m.end(2):]
 for key,value in [('IndexFingers',1),('CustomGrip',1),('GripPress',.70),('GripRelease',.25),('Smoothing',1),('SmoothingMs',12)]:put('Hands',key,value)
 for key,value in [('Enabled',1),('AutoWalk',0),('Speed',.55),('Deadzone',.15)]:put('Walking',key,value)
 config.write_text(text)
features=re.findall(r'\{"([^\"]+)"', (r/'feature_setup.hpp').read_text())
fp=Path(str(config)+'.features.ini')
if not fp.exists():fp.write_text('[Setup]\nVersion=1\n[Features]\n'+''.join(f'{k}={0 if k in ["Hints","Workshop","Command"] else 1}\n' for k in features))
launcher=(r/'Play Field Kit Headset Test.cmd').read_text().replace('TTWVR - Field Kit Headset Test','TTWVR - All Features Test').replace('setlocal','setlocal\nset "FC_TEST_CONFIG='+str(config)+'"')
(r/'Play All Features Test.cmd').write_text(launcher)

print('Prepared profile, isolated settings, copied test saves and Virtual Desktop launcher.')
