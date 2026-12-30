"""Summarize simulator observations for the current local headset candidate."""
import json
import hashlib
from pathlib import Path
import runpy

import headset_candidate as slot


def identity():
    # Match the eight local binaries and both archive-supplied DLLs.
    files=json.loads(slot.manifest.read_text())
    dlls={Path(rel).name:sha for rel,sha in files.items() if rel.endswith('.dll')}
    if len(dlls)!=10:
        raise ValueError('Review changed overlay DLL set')
    script=slot.mod/'NVSE/user_defined_functions/FilthyCasualPool/SunnyTick.txt'
    plans={key:files[key] for key in ('Filthy City Plans.esp',slot.blueprints)}
    return dict(build=dlls,plans=plans,menu=files['menus/prefabs/RobCoEyebot/wrist.xml'],
                paper=files['meshes/FilthyCasual/controls-book.nif'],
                wheel=files['meshes/FilthyCasual/wheel-guide.nif'],
                brass=files['textures/FilthyCasual/wheel-guide.dds'],
                sunny=hashlib.sha256(script.read_text(encoding='ascii').encode('ascii')).hexdigest(),
                archive=slot.digest(slot.qa['qa']),
                simulator=slot.digest(slot.root/'xrsim/build/bvr_xrsim32.dll'))


def result(entry,reference,expected):
    if not entry or any(entry.get(key)!=value for key,value in reference.items()):
        return ('different build' if entry else 'untested','—','—','—')
    count=2 if set(expected)&{'--house-restart','--save-restart'} else 1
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
    if set(expected)&{'--cabin-turn','--driver-turn','--jean'}:
        records=entry.get('observations',[])
        done=done and 'Seated motion faults []' in records and all(
            any(line.startswith(label) for line in records) for label in
            ('Pilot samples ','Pilot angle steps ','Pilot sleeve '))
        if '--jean' in expected:
            done=done and all(any(line.startswith(label) for line in records)
                              for label in ('Pilot visible ','Flight parking ','Flight dismount '))
    if '--sample-views' in expected:
        labels=next((names for flag,names in (
            ('--house-check',('home-interior','home-exterior')),('--vault-check',('vault-floor',)),
            ('--guard-check',('guards',)),('--flight',('cockpit','cockpit-grip'))) if flag in expected),())
        done=done and bool(labels) and all('Stereo view '+label+' 20 distinct pairs' in entry.get('observations',[])
                                           for label in labels)
    if '--save-restart' in expected:
        done=done and all(any(line.startswith('Stocked save '+step+' ') for line in entry.get('observations',[]))
                          for step in ('written','restored'))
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
    expected={name.lower():sha for name,sha in reference['build'].items()}
    expected.update({'bvr_xrsim32.dll':reference['simulator'],'ttwvr.dll':slot.digest(slot.host)})
    if (smoke.get('manifest')!=slot.digest(slot.manifest) or smoke.get('modules')!=expected):
        return 'The last combined-profile check is for a different build or did not reach the module check.'
    if (not smoke.get('scenarioComplete') or not smoke.get('stockedUnchanged') or not smoke.get('quitViaPause') or
            len(smoke.get('quick',[]))!=9 or smoke.get('stereoFrames')!=20 or
            not smoke.get('quickViaControllers') or smoke.get('wristFrames')!=20 or
            smoke.get('wristQuick')!=smoke.get('quick') or
            not all(1<=smoke.get(key,0)<=7 for key in ('menuGrips','wristGrips'))):
        return 'The latest combined-profile scenario did not complete.'
    for key in ('aid','weapons'):
        wheel=smoke.get(key,{})
        if (wheel.get('slots')!=list(range(7)) or wheel.get('pages',0)<2 or
                not wheel.get('closed') or wheel.get('stereoFrames')!=20 or wheel.get('markers') is not False):
            return f'The latest combined-profile check is missing the plain {key} wheel test.'
    result='closed cleanly' if (smoke['cleanExit'] and not smoke['launcherTimeout'] and
                                not smoke.get('forced') and smoke.get('exit')=='0x00000000') else (
        'timed out' if smoke['launcherTimeout'] or smoke.get('forced') else 'exited with '+smoke.get('exit','unknown status'))
    return (f"The [combined-profile check](Headset-Smoke.json) on {smoke['testedUtc'][:19].replace('T',' ')} UTC "
            f"verified {len(smoke['modules'])-2} add-on DLLs, the host, simulator and {len(smoke['plugins'])} content plugins. "
            f"It loaded FC_Stocked and used controller gestures to reach the same nine Quick rows on the paused Pip-Boy "
            f"and raised wrist. Both plain wheels paged forward and back and closed. "
            f"Each view supplied 20 distinct stereo pairs. The save pair was unchanged. After Quit from the pause menu the session {result}.")


def pool_overlay():
    """Expected extra files in the isolated network test, separate from normal pool."""
    stage=runpy.run_path(str(slot.root/'pool-vr/pool_globals.py'))['stage']
    return {f.relative_to(slot.mod).as_posix():hashlib.sha256(data).hexdigest()
            for f,data in stage(slot.mod).items()}


def paired(out,reference):
    """Only report exchanges from the matched local two-client runner."""
    verify=runpy.run_path(str(slot.root/'tests/verify_vault.py'))
    expected={name.lower():sha for name,sha in reference['build'].items()}
    rows=[]
    for mode in ('coop','pool','truck','crew','horse','plane','tdm','ffa'):
        path=out/('Candidate-Pair-'+mode+'.json')
        if not path.is_file():continue
        report=json.loads(path.read_text())
        if report.get('candidate')!=reference or report.get('mode')!=mode:continue
        scenario,clean,overall='incomplete','—','fail'
        try:
            verify['check_gameplay'](report)
            if mode=='pool' and report.get('poolOverlay')!=pool_overlay():
                raise ValueError('Missing or different network test scripts')
            if (report.get('simulator')==reference['simulator'] and
                    all(expected.items()<=modules.items() for modules in report['plugins'])):
                scenario='completed'
                clean=f"{len(set(report['pids']) & set(report.get('cleanExits',[])))} of 2"
                verify['check'](report)
                overall='pass'
        except (KeyError,TypeError,ValueError,IndexError):
            pass
        date=report['testedUtc'][:19].replace('T',' ')
        size=' × '.join(map(str,report.get('recommendedEyeSize',[]))) or '—'
        name=mode+(' (outdoor start)' if report.get('startedOutside') else '')
        rows.append(f'| [{name}]({path.name}) | {scenario} | {clean} | {overall} | {size} | {date} |')
    return rows


def quits(entries,reference,runner):
    paths={'quit-pause':'Pause → Exit Game','quit-main':'Pause → Main Menu → Exit Game',
           'quit-control':'Title only, add-on disabled','quit-candidate':'Title only, add-on enabled'}
    rows=[]
    for key,label in paths.items():
        entry=entries.get(key)
        scenario,_,shutdown,overall=result(entry,reference,runner['jobs'][key])
        if overall=='—':continue
        counts=entry.get('quitCounts')
        if counts is None:
            counts=runner['quit_counts'](None,entry)
        total=counts['clean']+counts['failed']
        if not total:continue
        latest=shutdown if scenario=='completed' else 'incomplete'
        rows.append(f"| {label} | {counts['clean']} of {total} | {latest} |")
    return rows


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
           'These tests do not certify a physical headset, a remote network connection or the installer.','']
    comparisons=quits(entries,ref,runner)
    if comparisons:
        lines+=['## Exit checks','',
                'Counts cover completed quit paths on the same files and settings. The two title checks load no character. '
                'A failed exit after a completed scenario still fails the overall test.','',
                '| Route | Clean exits | Latest shutdown |','|---|---|---|',*comparisons,'']
    lines+=['## Single-client checks','',
           'Each row uses the last recorded attempt for that group. Different builds and missing attempts receive no credit. '
           'A pass requires all expected sessions to finish and every process to exit cleanly. '
           'A dash under assertions means the scenario uses its own checks without an assertion counter.','',
           'Eye size is the simulator recommendation for each eye. It does not measure headset performance.','',
           '| Group | Scenario | Assertions | Shutdown | Overall | Eye size | Started (UTC) |',
           '|---|---|---:|---|---|---|---|']
    for key,row in rows.items():
        started=entries[key]['started'][:19].replace('T',' ') if row[-1]!='—' else '—'
        size=entries[key].get('recommendedEyeSize') if row[-1]!='—' else None
        dimensions=' × '.join(map(str,size)) if size else '—'
        lines.append('| '+' | '.join([key,*map(str,row),dimensions,started])+' |')
    repeats=[]
    for key,row in rows.items():
        counts=entries.get(key,{}).get('attemptCounts',{})
        if row[-1]!='—' and counts.get('runs',0)>1:
            repeats.append(f"| {key} | {counts['runs']} | {counts['completed']} | {counts['passed']} |")
    if repeats:
        lines+=['','## Repeated checks','',
                'These counts include earlier failures on the same files, arguments and eye size. '
                'They start with the last saved attempt before retry tracking began. '
                'The single-client table above shows the latest attempt. Exit tests have their own counts.','',
                '| Group | Attempts | Completed scenarios | Overall passes |','|---|---:|---:|---:|',*repeats]
    peers=paired(out,ref)
    if peers:
        lines+=['','## Two local clients','',
                'Completion requires two live player bodies, fresh pose updates in both directions, '
                'the mode-specific checks and a confirmed disconnect. Overall status includes both exits '
                'and parked truck discovery where applicable. Pool requires a measured host shot and a measured '
                'guest reply on the same rack. The network pool test uses extra scripts and shared globals in '
                'the isolated profile. These files are absent from the normal headset slot. '
                'The eye sizes are simulator settings '
                'and give no measure of visual quality or headset performance.','',
                '| Mode | Scenario | Clean exits | Overall | Requested eye size | Attempt (UTC) |','|---|---|---|---|---|---|',*peers]
    lines+=['','## Matched files','',
            'The serial runner checks these development components before launch. '
            'The archive supplies the base files. The reader, wheel guide, native modules, menu and script are local overlays. '
            'See [the run record](Candidate-Runs.json) for arguments, failures and measurements.','',
            '| Component | SHA-256 |','|---|---|']
    for name,sha in [*ref['build'].items(),*ref['plans'].items(),
                     *((k,v) for k,v in ref.items() if k not in ('build','plans'))]:
        lines.append(f'| {name} | `{sha}` |')
    pending=out/'Headset-QA.tmp'
    pending.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    pending.replace(out/'Headset-QA.md')
    print(summary)


if __name__=='__main__':
    main()
