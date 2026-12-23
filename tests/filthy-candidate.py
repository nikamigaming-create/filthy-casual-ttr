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
import zipfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import fc_session
import ttr_release as ttr_host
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
    'movement': ['--private-cases','field-movement'],
    'parity': ['--field-parity'],
    'wrist-tour': ['--qa-stereo','--wrist-film','--tour-check','--tour-short'],
    'automatic': ['--qa-stereo','--auto-film'],
    'reader-view': ['--qa-stereo','--private-cases','book-contacts'],
    'wheel-view': ['--qa-stereo','--private-cases','center-cap'],
    'pages-view': ['--qa-stereo','--private-cases','wheel-pages'],
    'pages-daylight': ['--qa-stereo','--wheel-daylight','--private-cases','wheel-pages'],
    'markers-on': ['--enable-wheel-markers','--private-cases','center-cap'],
    'road-view': ['--qa-stereo','--drive','--road-check','--handling','arcade','--crew','--driver-check','--models','Roadster'],
    'rim-view': ['--qa-stereo','--rim-window','--drive','--road-check','--handling','arcade','--driver-check','--models','Roadster'],
    'blind-spots': ['--drive','--road-check','--driver-turn','--handling','arcade','--driver-check','--crew','--models','Roadster'],
    'quit-control': ['--menu-quit','--menu-baseline'],
    'quit-candidate': ['--menu-quit'],
    'quit-pause': ['--pause-quit'],
    'quit-main': ['--pause-quit','--return-first'],
    'save-restart': ['--pause-quit','--save-restart'],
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
    'bottle-view': ['--qa-stereo','--private-cases','bottle-handoff'],
    'bottle-half': ['--half-eye','--qa-stereo','--private-cases','bottle-handoff'],
    'bottle-grip': ['--grip-review','--half-eye','--qa-stereo','--private-cases','bottle-handoff'],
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
    'house': ['--build','--city-check','--house-check','--house-restart','--sample-views'],
    'vault': ['--vault-check','--paid','--sample-views'],
    'guards': ['--build','--party-check','--follow-check','--guard-check','--sample-views'],
    'orders': ['--build','--city-check','--field-run','--orders-only'],
    'mounts': ['--ride-film','--herd'],
    'buttercup': ['--qa-stereo','--ride-film','--herd','--buttercup'],
    'challenge': ['--qa-stereo','--ride-film','--herd','--only','Deathclaw'],
    'wait-order': ['--drive','--road-check','--handling','arcade','--crew','--driver-check','--wait-order','--models','Pickup'],
    'flight': ['--flight','--lever-check','--yaw-check','--park-check','--crew','--flight-sync','--native-roster','--sample-views','--cabin-turn'],
    'jean': ['--flight','--park-check','--crew','--flight-sync','--native-roster',
             '--sound','--buckle','--prop','--jean'],
    'throws': ['--drop','--throws','all'],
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
comparisons={'lamp','lamp-long','lamp-wall','world','field-raster','cap-stop','bottle-half','bottle-grip',
             'reader-stock','quit-control','quit-candidate'}

def same_files(previous, current):
    keys=('args','build','plans','menu','wheel','brass','sunny','archive','paper','simulator','recommendedEyeSize')
    return previous and all(previous.get(k)==current.get(k) for k in keys)


def attempt_counts(previous, current, job):
    """Keep failures visible after a retry without retaining raw captures."""
    from headset_report import result
    counts={'runs':0,'completed':0,'passed':0}
    def add(attempt):
        scenario,_,_,overall=result(attempt,{},job)
        counts['runs']+=1
        counts['completed']+=int(scenario=='completed')
        counts['passed']+=int(overall=='pass')
    if same_files(previous,current):
        if 'attemptCounts' in previous:
            counts.update(previous['attemptCounts'])
        else:
            add(previous)
    add(current)
    return counts


def quit_counts(previous, current):
    """Count completed menu paths on matching files, without retaining logs."""
    def outcome(attempt):
        if attempt['completed']!=[True] or len(attempt['shutdown'])!=1:
            return None
        line=attempt['shutdown'][0]
        if line=='Game exit 0x00000000 forced=False clean=True' and not attempt['exit'] and not attempt['failures']:
            return 'clean'
        return 'failed'
    totals={'clean':0,'failed':0}
    if same_files(previous,current):
        if 'quitCounts' in previous:
            totals.update(previous['quitCounts'])
        elif (old:=outcome(previous)):
            totals[old]+=1
    if (new:=outcome(current)):
        totals[new]+=1
    return totals

def candidate(cmd):
    """Fingerprint the files verified by the simulator in the isolated profile."""
    binaries = {path.name:sha(path)
                for path in (root/'build'/rel for rel in (
                    'SeatedControls.dll','SeatedInput.dll','FilthyFieldComfort.dll',
                    'eyebot/FilthyCasualNativeSettings.dll','pool-vr/FilthyCasualPool.dll','enclave-vr/FilthyCasualEnclave.dll',
                    'vehicle-vr/FilthyCasualVehicles.dll','vehicle-vr/FilthyCasualVehiclesInput.dll'))}
    with zipfile.ZipFile(root/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip') as package:
        for dll in ('FilthyCasualSettlements.dll','FilthyCasualPoolInput.dll'):
            source, = [path for path in package.namelist() if path.endswith('/'+dll)]
            binaries[dll]=hashlib.sha256(package.read(source)).hexdigest()
    if ttr_host.VERSION=='1.3':
        binaries['FilthyCasualSettlements.dll']=sha(root/'build/settlement-vr/FilthyCasualSettlements.dll')
    wheel=sha(root/'build/wheel-markers/meshes/FilthyCasual/wheel-guide.nif')
    brass=sha(root/'build/wheel-markers/textures/FilthyCasual/wheel-guide.dds')
    menu=sha(root/'eyebot/general_settings.xml')
    simulator=sha(root/'xrsim/build/bvr_xrsim32.dll')
    paper=sha(root/'build/reader-paper/meshes/FilthyCasual/controls-book.nif') if '--paper-test' in cmd else 'd658be65ae263fbac021b1fa68ba57f97ac100b51d489dcaa6d195528bbdd175'
    sunny=sunny_hash()
    archive=sha(root/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip')
    # Confirm the actual files after MO2 staging. A rebuild during a
    # long serial run must never attribute one candidate to another.
    env=dict(os.environ,FC_QA_EXPECTED_DLLS=json.dumps(binaries),FC_QA_EXPECTED_MENU=menu,
             FC_QA_EXPECTED_SUNNY=sunny,FC_QA_EXPECTED_ARCHIVE=archive,FC_QA_EXPECTED_PAPER=paper,
             FC_QA_EXPECTED_XRSIM=simulator,FC_QA_EXPECTED_WHEEL=wheel,FC_QA_EXPECTED_BRASS=brass)
    plans={rel:sha(root/'build/city-qa'/rel) for rel in (
        'Filthy City Plans.esp','NVSE/user_defined_functions/FilthyCasual/City/Blueprints.txt')}
    env['FC_QA_EXPECTED_PLANS']=json.dumps(plans)
    return dict(host=ttr_host.EXPECTED,version=ttr_host.VERSION,build=binaries,plans=plans,menu=menu,wheel=wheel,brass=brass,sunny=sunny,archive=archive,
                paper=paper,simulator=simulator),env


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--native',type=Path,help='FalloutNV directory under Documents/My Games')
    cli.add_argument('--run',action='store_true',help='Launch isolated QA. Otherwise print the plan.')
    cli.add_argument('--only',choices=list(jobs),nargs='+',
                     help='Select cases, including optional comparisons. By default run the feature suite.')
    options = cli.parse_args()
    if options.run and (not options.native or not options.native.is_dir()):
        cli.error('Specify the existing --native directory')
    report=root/('outputs/Candidate-Runs-1.3.json' if ttr_host.VERSION=='1.3' else 'outputs/Candidate-Runs.json')
    results = {}
    # Keep one bounded, timestamped record per named case. The return
    # status below is for this invocation only. Old builds stay distinct.
    if options.run and report.exists():
        results={k:v for k,v in json.loads(report.read_text()).items()
                 if k in jobs and 'started' in v and 'completed' in v}
    any_failed=False
    for name in options.only or [key for key in jobs if key not in comparisons]:
        print(name, *jobs[name], flush=True)
        if not options.run:
            continue
        if (root/'work/private-playtest').exists():
            raise RuntimeError('Occupied private session. No second launch.')
        started=datetime.now(timezone.utc).isoformat(timespec='seconds')
        args=common+([] if name=='reader-stock' else ['--paper-test'])+jobs[name]
        cmd = [sys.executable,'-u','tests/private-playtest.py',str(options.native.resolve()),*args]
        identity,env=candidate(cmd)
        cases, timings, exits, shadows, scenarios, failures = {}, {}, [], {}, [], []
        observations=[]
        eye_size=None
        with fc_session.simulator(), subprocess.Popen(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,errors='replace') as process:
            for line in process.stdout:
                print(line,end='',flush=True)
                resolution=re.fullmatch(r'Simulator recommended eye (\d+) (\d+)',line.strip())
                if resolution:eye_size=list(map(int,resolution.groups()))
                case=re.fullmatch(r'Case (\S+) exit (-?\d+) assertions (\d+)',line.strip())
                if case:
                    cases[case[1]]=dict(exit=int(case[2]),passed=int(case[3]))
                if line.startswith('Game exit '):exits.append(line.strip())
                if line.startswith('Scenario completed '):scenarios.append(line.strip().endswith(' True'))
                if line.startswith(('XR running ','Field parity ','Pip-Boy exit ','Road result ','Flight exits ','Book 4 hand ','Book 6 hand ',
                                    'Landing events ','Challenge grips ','Forearm clearance ','Aircraft parking ','Shadow cleanup ',
                                    'Table=release ','Table=rest ','Table=clearance ','Transfer side=','Pickup try=','Pause choice ','Pause exit ',
                                    'Menu module check ','Support process ','Stereo window ','Stereo view ','Stereo road ','Rim hand ','Rim knee ',
                                    'Rim cabin ','Peak reach ','Wheel guide ','Movement ',
                                    'left eye:','right eye:','Peak contact ','Grip range ','Alpha order ',
                                    'Door round trip ','Vault plugin ','Hired ','Posted ','Workbench ','Party ',
                                    'Captured ','Export {','Eyebot timing ','Glass impact ','Saddle ','Table=normal ','Reader light ',
                                    'Jean ','Pilot samples ','Pilot angle steps ','Pilot sleeve ','Pilot visible ','Seated motion faults ',
                                    'Flight parking ','Flight dismount ','Automatic before ','Wrist active ','Reload pairing ','Final eye FC-SteadyThrow','Replacement pose:','Turned pose:','Bottle hold ',
                                    'Cold house PASS','Stocked save ','Rejected ','Call and recall ','Trail ','Measured yaw ')):
                    observations.append(line.strip()[:380])
                if re.match(r'^(\w+Error|\w+Exception): ',line):failures.append(line.strip()[:480])
                if line.startswith('Timing '):
                    _,phase,data=line.split(maxsplit=2)
                    timings[phase]=json.loads(data)
                if re.match(r'^Shadow \S+ \{',line):
                    _,phase,data=line.split(maxsplit=2)
                    shadows[phase]=json.loads(data)
        expected=2 if set(jobs[name])&{'--house-restart','--save-restart'} else 1
        if not process.returncode and (scenarios!=[True]*expected or len(exits)!=expected or
                                       any('forced=False clean=True' not in item for item in exits)):
            failures.append('Incomplete scenario or process exit evidence')
        previous=results.get(name)
        results[name] = dict(started=started,exit=process.returncode or int(bool(failures)),
                             args=args,**identity,
                             cases=cases,timing=timings,shadow=shadows,shutdown=exits,
                             # Keep even the first model in a 16-car run with
                             # two reach measurements per car and exit notes.
                             completed=scenarios,failures=failures,observations=observations[-96:],
                             recommendedEyeSize=eye_size)
        any_failed |= bool(results[name]['exit'])
        if name.startswith('quit-'):
            results[name]['quitCounts']=quit_counts(previous,results[name])
        else:
            results[name]['attemptCounts']=attempt_counts(previous,results[name],jobs[name])
        pending=report.with_suffix('.tmp')
        pending.write_text(json.dumps(results,indent=2))
        pending.replace(report)
    return int(any_failed)

if __name__ == '__main__':
    try:
        sys.exit(main())
    except fc_session.Busy as error:
        print('Stopping before the next simulator case.',error,flush=True)
        sys.exit(2)
