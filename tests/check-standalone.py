"""Run the standalone x86 checks. Report all failures even when one check fails."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess as sp, sys, json, re, os
root=Path(__file__).resolve().parents[1]
out=root/'build'/'feature-checks'
out.mkdir(parents=True, exist_ok=True)
checks=[p for p in sorted((root/'tests').glob('*.cpp')) if re.search(r'\bint main\s*\(',p.read_text(errors='replace')) and not p.stem.endswith('-gpu') and p.stem not in ('world-nif-test','wrist-screen-previews','headset-parts-flat')]
def command(*args,stdin=None,timeout=120):
    try:
        run=sp.run(args,input=stdin,cwd=root,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=timeout)
        return run.returncode,run.stdout.decode(errors='replace')[-1500:]
    except sp.TimeoutExpired:
        return -1,'Timed out'
if not checks:raise RuntimeError('Empty check list')
env=sp.check_output(['cmd','/d','/c','call .\\msvc32.cmd >nul && set'],cwd=root)
for line in env.decode('mbcs',errors='replace').splitlines():
    k,sep,v=line.partition('=')
    if k and sep:os.environ[k]=v
# The studio adapter refuses to compile for anything but the simulator, and this test is one of its two builds.
DEFINES={'layer-startup-unit':['/DNOMINMAX'],'license-studio':['/DFC_LICENSE_STUDIO']}
def check(src):
    name=src.stem
    exe=out/(name+'.exe')
    code,note=command('cl','/nologo','/std:c++17','/EHsc','/MD','/O2','/I.','/Ipool-vr','/Ithird_party/openxr/include','/Ithird_party/openxr/include/openxr',*DEFINES.get(name,[]),str(src),'/Fo'+str(out/(name+'.obj')),'/Fe'+str(exe),'/link','user32.lib','shell32.lib','advapi32.lib','ole32.lib','mfplat.lib','mfreadwrite.lib','mfuuid.lib')
    stage='compile'
    if code==0:
        stage='run'
        table=b'0 -200 1\n0 0 1\n'+b'0 0 0\n'*8 if name=='pool-player' else None
        if name=='ringers-bodies':
            # The body test consumes skeletons from the owned game and a temporary output path.
            code,note=command(sys.executable,'-B','tests/ringers_bodies.py','--standalone',timeout=240)
        else:
            code,note=command(str(exe),stdin=table)
        if table and not code:
            x,y,speed=map(float,note.split())
            if not (abs(x*x+y*y-1)<1e-5 and y>0 and speed>0):code=1
    return name,stage,code,note
# Each check owns its object, executable and process. Report in list order.
results={}
with ThreadPoolExecutor(max_workers=min(3,os.cpu_count() or 1)) as pool:
    for name,stage,code,note in pool.map(check,checks):
        results[name]=dict(stage=stage,code=code)
        print(name,stage,code,note if code else '',flush=True)
(out/'results.json').write_text(json.dumps(results,indent=2))
failed=[f"{name} ({r['stage']}, {r['code']})" for name,r in results.items() if r['code']]
if failed:print('Failed checks',', '.join(failed))
print('Passed',sum(x['code']==0 for x in results.values()),'of',len(checks))
sys.exit(int(any(x['code'] for x in results.values())))
