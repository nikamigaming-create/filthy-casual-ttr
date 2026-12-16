"""Serial, opt-in 1.2 candidate gameplay regression. Never certifies a release ZIP."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import fc_session
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def sunny_hash():
    source=(root/'pool-vr/prepare.py').read_text(encoding='utf8')
    body=source.split("write('SunnyTick.txt',"+chr(39)*3,1)[1].split(chr(39)*3,1)[0]
    return hashlib.sha256(body.encode('ascii')).hexdigest()

common = ('--compact --reduced --raster --sync-test --wrist-candidate '
          '--core-candidate --pool-candidate --candidate --qa-only --loose-book --wheel-markers').split()
jobs = {
    'catalog': ['--catalog'],
    'field': ['--private-cases','field-roundtrip'],
    'comfort': ['--private-cases','comfort-response'],
    'parity': ['--field-parity'],
    'reader-view': ['--qa-stereo','--private-cases','book-contacts'],
    'wheel-view': ['--qa-stereo','--private-cases','center-cap'],
    'pages-view': ['--qa-stereo','--private-cases','wheel-pages'],
    'markers-off': ['--no-wheel-markers','--private-cases','center-cap'],
    'road-view': ['--qa-stereo','--drive','--road-check','--handling','arcade','--crew','--driver-check','--models','Roadster'],
    'rim-view': ['--qa-stereo','--rim-window','--drive','--road-check','--handling','arcade','--driver-check','--models','Roadster'],
    'quit-control': ['--menu-quit','--menu-baseline'],
    'quit-candidate': ['--menu-quit'],
    'quit-pause': ['--pause-quit'],
    'quit-main': ['--pause-quit','--return-first'],
    'cap': ['--private-cases','center-cap'],
    'cap-stop': ['--xr-stop','--private-cases','center-cap'],
    'lamp': ['--private-cases','flashlight-reach'],
    'lamp-wall': ['--lamp-wall','--private-cases','flashlight-reach'],
    'lamp-long': ['--lamp-long','--private-cases','flashlight-reach'],
    'lamp-max': ['--lamp-max','--private-cases','flashlight-reach'],
    'lamp-15m': ['--lamp-bounds','--private-cases','flashlight-reach'],
    'lamp-30m': ['--lamp-bounds','--lamp-long','--private-cases','flashlight-reach'],
    'lamp-rock': ['--lamp-rock','--private-cases','flashlight-reach'],
    'field-raster': ['--no-dlss','--private-cases','field-roundtrip'],
    'menus': ['--private-cases', 'wheel-pages,height-menu-runtime,filthy-feature-gate-sweep,current-field-tabs'],
    'input': ['--private-cases', 'wheel-fingers,sticky-food,caption-opt-in-runtime,controls-runtime'],
    'empty': ['--private-cases','wheel-empty'],
    'items': ['--private-cases', 'center-cap,native-consume,bottle-handoff'],
    'glass': ['--private-cases','bottle-impact-runtime'],
    'glass-cycle': ['--glass-cycle','--private-cases','bottle-impact-runtime'],
    'glass-crowded': ['--glass-cycle','--glass-crowded','--private-cases','bottle-impact-runtime'],
    'world': ['--private-cases', 'flashlight-reach,settlement-company'],
    'company': ['--private-cases','settlement-company'],
    'book': ['--private-cases','book-contacts,controls-book-pickup'],
    'reader-stock': ['--reader-light','--private-cases','book-contacts'],
    'reader-paper': ['--reader-light','--private-cases','book-contacts'],
    'book-grip': ['--reader-grip','--reload-open-book','--private-cases','book-contacts,controls-book-pickup'],
    'book-open-reload': ['--reload-open-book','--private-cases','book-contacts,controls-book-pickup'],
    'recipes': ['--saloon-recipe'],
    'support': ['--support-check','--private-cases','height-menu-runtime'],
    'eyebot': ['--private-cases','eyebot-native-capture'],
    'house': ['--build','--city-check','--house-check','--house-restart'],
    'vault': ['--vault-check','--paid'],
    'guards': ['--build','--party-check','--follow-check','--guard-check'],
    'orders': ['--build','--city-check','--field-run','--orders-only'],
    'mounts': ['--ride-film','--herd'],
    'buttercup': ['--ride-film','--herd','--buttercup'],
    'challenge': ['--ride-film','--herd','--only','Deathclaw'],
    'flight': ['--flight','--lever-check','--yaw-check','--park-check','--crew','--flight-sync'],
    'pool': ['--shots','--rack'],
    'stroke': ['--shots','--rack','--match-film','--exchange'],
}
catalog = (root/'vehicle-vr/fleet_catalog.hpp').read_text()
models = re.findall(r'\{"[0-9A-F]{6}","([^"]+)"', catalog)
if len(models) != 28 or len(set(models)) != len(models):
    raise RuntimeError('Review fleet catalog and handling groups')
for mode in ('arcade', 'native'):
    for start, end in ((0,16),(16,23),(23,len(models))):
        args = ['--drive','--road-check','--handling',mode,'--crew','--driver-check',
                '--models', ','.join(models[start:end])]
        if start == 23:
            args += ['--bike-local','--bars','--brake-series']
        elif mode == 'arcade':
            args.append('--roster-check')
        jobs[f'{mode}-{start+1}'] = args

# Deliberate stress probes and comparisons have their own expectations.
# In particular the 15 m light must not draw casters at 16 m or 38 m.
# Keep the original all-hit diagnostics available via --only.
comparisons={'lamp','lamp-long','lamp-wall','world','field-raster','cap-stop',
             'reader-stock','quit-control','quit-candidate'}

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--native',type=Path,help='FalloutNV directory under Documents/My Games')
    cli.add_argument('--run',action='store_true',help='Launch isolated QA. Otherwise print the plan.')
    cli.add_argument('--only',choices=list(jobs),nargs='+',
                     help='Select cases, including optional comparisons. By default run the feature suite.')
    options = cli.parse_args()
    if options.run and (not options.native or not options.native.is_dir()):
        cli.error('Specify the existing --native directory')
    report=root/'outputs/Candidate-Runs.json'
    results = {}
    # Keep one bounded, timestamped record per named case. The return
    # status below is for this invocation only. Old builds stay distinct.
    if options.run and report.exists():
        results={k:v for k,v in json.loads(report.read_text()).items()
                 if k in jobs and 'started' in v and 'completed' in v}
    attempted=[]
    for name in options.only or [key for key in jobs if key not in comparisons]:
        print(name, *jobs[name], flush=True)
        if not options.run:
            continue
        if (root/'work/private-playtest').exists():
            raise RuntimeError('Occupied private session. No second launch.')
        started=datetime.now(timezone.utc).isoformat(timespec='seconds')
        attempted.append(name)
        args=common+([] if name=='reader-stock' else ['--paper-test'])+jobs[name]
        cmd = [sys.executable,'-u','tests/private-playtest.py',str(options.native.resolve()),*args]
        binaries = {path.name:sha(path)
                    for path in (root/'build'/rel for rel in (
                        'SeatedControls.dll','SeatedInput.dll','FilthyFieldComfort.dll',
                        'eyebot/FilthyCasualNativeSettings.dll','pool-vr/FilthyCasualPool.dll',
                        'vehicle-vr/FilthyCasualVehicles.dll','vehicle-vr/FilthyCasualVehiclesInput.dll'))}
        wheel=sha(root/'build/wheel-markers/meshes/FilthyCasual/wheel-guide.nif')
        brass=sha(root/'build/wheel-markers/textures/FilthyCasual/wheel-guide.dds')
        menu=sha(root/'eyebot/general_settings.xml')
        simulator=sha(root/'xrsim/build/bvr_xrsim32.dll')
        paper=sha(root/'build/reader-paper/meshes/FilthyCasual/controls-book.nif') if '--paper-test' in cmd else 'd658be65ae263fbac021b1fa68ba57f97ac100b51d489dcaa6d195528bbdd175'
        sunny=sunny_hash()
        archive=sha(root/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip')
        cases, timings, exits, shadows, scenarios, failures = {}, {}, [], {}, [], []
        observations=[]
        # Confirm the actual files after MO2 staging. A rebuild during a
        # long serial run must never attribute one candidate to another.
        env=dict(os.environ,FC_QA_EXPECTED_DLLS=json.dumps(binaries),FC_QA_EXPECTED_MENU=menu,
                 FC_QA_EXPECTED_SUNNY=sunny,FC_QA_EXPECTED_ARCHIVE=archive,FC_QA_EXPECTED_PAPER=paper,
                 FC_QA_EXPECTED_XRSIM=simulator,FC_QA_EXPECTED_WHEEL=wheel,FC_QA_EXPECTED_BRASS=brass)
        with fc_session.simulator(), subprocess.Popen(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,errors='replace') as process:
            for line in process.stdout:
                print(line,end='',flush=True)
                case=re.fullmatch(r'Case (\S+) exit (-?\d+) assertions (\d+)',line.strip())
                if case:
                    cases[case[1]]=dict(exit=int(case[2]),passed=int(case[3]))
                if line.startswith('Game exit '):exits.append(line.strip())
                if line.startswith('Scenario completed '):scenarios.append(line.strip().endswith(' True'))
                if line.startswith(('XR running ','Field parity ','Pip-Boy exit ','Road result ','Flight exits ',
                                    'Landing events ','Challenge grips ','Forearm clearance ','Aircraft parking ','Shadow cleanup ',
                                    'Table=release ','Table=rest ','Table=clearance ','Transfer side=','Pickup try=','Pause choice ','Pause exit ',
                                    'Menu module check ','Support process ','Stereo window ','Stereo road ','Rim hand ','Rim knee ',
                                    'Rim cabin ','Peak reach ','Wheel guide ',
                                    'left eye:','right eye:','Peak contact ','Grip range ','Alpha order ',
                                    'Door round trip ','Vault plugin ','Hired ','Posted ','Workbench ','Party ',
                                    'Captured ','Export {','Eyebot timing ','Glass impact ','Saddle ','Table=normal ','Reader light ',
                                    'Cold house PASS','Rejected ','Call and recall ','Trail ','Measured yaw ')):
                    observations.append(line.strip()[:380])
                if re.match(r'^(\w+Error|\w+Exception): ',line):failures.append(line.strip()[:480])
                if line.startswith('Timing '):
                    _,phase,data=line.split(maxsplit=2)
                    timings[phase]=json.loads(data)
                if re.match(r'^Shadow \S+ \{',line):
                    _,phase,data=line.split(maxsplit=2)
                    shadows[phase]=json.loads(data)
        expected=2 if '--house-restart' in jobs[name] else 1
        if not process.returncode and (scenarios!=[True]*expected or len(exits)!=expected or
                                       any('forced=False clean=True' not in item for item in exits)):
            failures.append('Incomplete scenario or process exit evidence')
        results[name] = dict(started=started,exit=process.returncode or int(bool(failures)),
                             args=args,build=binaries,menu=menu,wheel=wheel,brass=brass,
                             cases=cases,timing=timings,shadow=shadows,shutdown=exits,
                             completed=scenarios,failures=failures,observations=observations[-48:],
                              sunny=sunny,archive=archive,paper=paper,simulator=simulator)
        pending=report.with_suffix('.tmp')
        pending.write_text(json.dumps(results,indent=2))
        pending.replace(report)
    return int(any(results[name]['exit'] for name in attempted))

if __name__ == '__main__':
    try:
        sys.exit(main())
    except fc_session.Busy as error:
        print('Stopping before the next simulator case.',error,flush=True)
        sys.exit(2)
