"""Summarize simulator observations for the current local headset candidate."""
import json
import hashlib
from pathlib import Path
import runpy

import headset_candidate as slot


def identity():
    # Match only the seven overlay DLLs the serial runner verified.
    files=json.loads(slot.manifest.read_text())
    dlls={Path(rel).name:sha for rel,sha in files.items() if rel.endswith('.dll')
          and Path(rel).name not in ('FilthyCasualEnclave.dll','FilthyCasualSettlements.dll',
                                     'FilthyCasualPoolInput.dll')}
    if len(dlls)!=7:
        raise ValueError('Review changed overlay DLL set')
    script=slot.mod/'NVSE/user_defined_functions/FilthyCasualPool/SunnyTick.txt'
    return dict(build=dlls,menu=files['menus/prefabs/RobCoEyebot/wrist.xml'],
                paper=files['meshes/FilthyCasual/controls-book.nif'],
                wheel=files['meshes/FilthyCasual/wheel-guide.nif'],
                brass=files['textures/FilthyCasual/wheel-guide.dds'],
                sunny=hashlib.sha256(script.read_text(encoding='ascii').encode('ascii')).hexdigest(),
                archive=slot.digest(slot.qa['qa']),
                simulator=slot.digest(slot.root/'xrsim/build/bvr_xrsim32.dll'))


def result(entry,reference,expected):
    if not entry or any(entry.get(key)!=value for key,value in reference.items()):
        return ('different build' if entry else 'untested','—','—','—')
    count=2 if '--house-restart' in expected else 1
    cases=entry['cases']
    required=expected[expected.index('--private-cases')+1].split(',') if '--private-cases' in expected else []
    if entry['args'][-len(expected):]!=expected:
        return ('different options','—','—','—')
    done=entry['completed']==[True]*count and all(
        case in cases and cases[case]['exit']==0 and cases[case]['passed']>0 for case in required)
    if '--road-check' in expected:
        models=expected[expected.index('--models')+1].split(',')
        done=done and all(f'Road result {name} handling and contacts True crew and exit True'
                          in entry.get('observations',[]) for name in models)
    if '--qa-stereo' in expected:
        done=done and any(line.startswith('Stereo window ') for line in entry.get('observations',[]))
    exits=entry['shutdown']
    clean=len(exits)==count and all(x=='Game exit 0x00000000 forced=False clean=True' for x in exits)
    shutdown='clean' if clean else ', '.join(
        'forced' if 'forced=True' in x else x.split()[2] for x in exits) or 'unconfirmed'
    if len(exits)!=count and exits:
        shutdown+=' (incomplete)'
    checks=sum(c['passed'] for c in cases.values())
    full=done and clean and entry['exit']==0 and not entry['failures']
    return ('completed' if done else 'incomplete',checks or '—',shutdown,'pass' if full else 'fail')


def combined(path,reference):
    if not path.is_file():
        return 'No combined-profile check is available.'
    smoke=json.loads(path.read_text())
    if (smoke.get('manifest')!=slot.digest(slot.manifest) or
            smoke.get('modules',{}).get('bvr_xrsim32.dll')!=reference['simulator']):
        return 'The last combined-profile check is for a different build or did not reach the module check.'
    if not smoke.get('scenarioComplete') or len(smoke.get('quick',[]))!=9 or smoke.get('stereoFrames')!=20:
        return 'The latest combined-profile scenario did not complete.'
    aid=smoke.get('aid',{})
    if (aid.get('slots')!=list(range(7)) or aid.get('pages',0)<2 or
            not aid.get('closed') or aid.get('stereoFrames')!=20):
        return 'The latest combined-profile check is missing the Aid wheel test.'
    result='closed cleanly' if smoke['cleanExit'] and not smoke['launcherTimeout'] else (
        'timed out' if smoke['launcherTimeout'] or smoke.get('forced') else 'exited with '+smoke.get('exit','unknown status'))
    return (f"The [combined-profile check](Headset-Smoke.json) on {smoke['testedUtc'][:19].replace('T',' ')} UTC "
            f"verified {len(smoke['modules'])-2} add-on DLLs, the host, simulator and {len(smoke['plugins'])} content plugins. "
            f"It loaded FC_Stocked, found all nine Quick rows, paged through Aid in both directions and returned to play. "
            f"Quick and Aid each supplied 20 stereo frames. The session {result}.")


def main():
    slot.preflight()
    slot.check()
    runner=runpy.run_path(str(slot.root/'tests/filthy-candidate.py'))
    ref=identity()
    out=slot.root/'outputs'
    entries=json.loads((out/'Candidate-Runs.json').read_text())
    rows={key:result(entries.get(key),ref,args) for key,args in runner['jobs'].items()
          if key not in runner['comparisons']}
    done=sum(row[0]=='completed' for row in rows.values())
    passed=sum(row[-1]=='pass' for row in rows.values())
    total=sum(row[1] for row in rows.values() if row[0]=='completed' and isinstance(row[1],int))
    summary=f'Of {len(rows)} groups, {done} completed their scenarios and {passed} also passed all process checks. Completed groups recorded {total} individual assertions.'
    lines=['# FC Headset Test · TTWVR 1.2 simulator checks','',combined(out/'Headset-Smoke.json',ref),'',summary,'',
           'Use the [headset test card](../docs/HEADSET-CANDIDATE.md) for the physical session. '
           'The private simulator uses separate QA saves, test commands and scenario-specific content. '
           'Its results do not certify the headset, multiplayer or the installer.','',
           'Each row uses the last recorded attempt for that group. Different builds and missing attempts receive no credit. '
           'A pass requires all expected sessions to finish and every process to exit cleanly. '
           'A dash under assertions means the scenario uses its own checks without an assertion counter.','',
           '| Group | Scenario | Assertions | Shutdown | Overall | Started (UTC) |',
           '|---|---|---:|---|---|---|']
    for key,row in rows.items():
        started=entries[key]['started'][:19].replace('T',' ') if row[-1]!='—' else '—'
        lines.append('| '+' | '.join([key,*map(str,row),started])+' |')
    lines+=['','## Matched files','',
            'The serial runner checks these development components before launch. '
            'The archive supplies the base files. The reader, wheel guide, native modules, menu and script are local overlays. '
            'See [the run record](Candidate-Runs.json) for arguments, failures and measurements.','',
            '| Component | SHA-256 |','|---|---|']
    for name,sha in [*ref['build'].items(),*((k,v) for k,v in ref.items() if k!='build')]:
        lines.append(f'| {name} | `{sha}` |')
    pending=out/'Headset-QA.tmp'
    pending.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    pending.replace(out/'Headset-QA.md')
    print(summary)


if __name__=='__main__':
    main()
