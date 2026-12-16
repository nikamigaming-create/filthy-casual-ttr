from pathlib import Path
import subprocess as sp,sys
import threshold_rig as rig
d=Path('work/trek-bearing')
d.mkdir(exist_ok=True)
try:
    for suffix in ('','2'):
        bank=rig.a.BSA(Path(rig.arc.f.name).with_name('Fallout - Textures'+suffix+'.bsa'))
        key=r'textures\landscape\pebblesdirtwasteland01.dds'
        if key in bank.entries:
            (d/'ground.dds').write_bytes(bank.read(key))
            break
    with (d/'render.log').open('w') as log:
        sp.run(['D:/SteamLibrary/steamapps/common/Blender/blender.exe','-b','--factory-startup','--python-exit-code','1','-P','tools/trek-bearing.py','--',*sys.argv[1:],str(d.resolve())],stdout=log,stderr=sp.STDOUT,check=True)
    if "--test" not in sys.argv:
        sp.run([sys.executable,"-B","tools/trek-edit.py"],check=True)
finally:
    for file in ["ground.dds","render.log","mix.wav","film.mp4",*(f"{j:03}.jpg" for j in range(96))]:
        (d/file).unlink(missing_ok=True)
