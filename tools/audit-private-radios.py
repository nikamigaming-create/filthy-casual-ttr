"""Review effective loose vehicle assets for legacy radio geometry, without modifying them."""
from pathlib import Path
import re,sys,zipfile
root=Path(__file__).resolve().parents[1]
mo=Path('D:/TTWVR/Filthy Flashlight')
profile=mo/'profiles/FC Private Playtest'
mods=[mo/'mods'/v[1:] for v in (profile/'modlist.txt').read_text(encoding='utf-8-sig').splitlines() if v.startswith('+')]
families=re.findall(r'\{"[0-9A-F]+","([^"]+)","([^"]+)"',(root/'vehicle-vr/fleet_catalog.hpp').read_text())
families.append(('Vertibird','PlayerVertibird'))
families.append(('Flight controls','FilthyCasual'))
nodes=(b'FCVehicleRadio',b'FCRadioPower',b'FCRadioTune')
failures=[]
lines=['# Private radio placement audit','','Checks active loose vehicle meshes for added radio nodes. Stock artwork, BSA contents, sound and seat visibility need separate tests.','','| Vehicle | Meshes | Added radio nodes |','|---|---:|---:|']
for name,sub in families:
    files={}
    for mod in mods:
        folder=mod/'meshes'/sub.replace('\\\\','\\')
        if folder.is_dir():
            for f in folder.rglob('*.nif'):
                if name=='Flight controls' and f.name.lower()!='flight-controls.nif':continue
                files.setdefault(f.relative_to(folder).as_posix().lower(),f)
    tags=0
    for f in files.values():
        data=f.read_bytes()
        tags+=sum(data.count(node) for node in nodes)
    lines.append(f'| {name} | {len(files)} | {tags} |')
    if tags or not files:failures.append(name)
with zipfile.ZipFile(root/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip') as z:
    for path in z.namelist():
        if path.lower().endswith('.nif') and any(node in z.read(path) for node in nodes):failures.append(path)
print('\n'.join(lines))
if failures:sys.exit('Manual review required '+str(failures))
(root/'outputs/Radio-Audit.md').write_text('\n'.join(lines)+'\n')
