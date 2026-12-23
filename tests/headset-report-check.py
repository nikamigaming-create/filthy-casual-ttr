"""A gameplay result must never qualify another build or hide a failed exit."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from headset_report import combined, paired, quits, result


reference={'build':{'core':'a'},'simulator':'b','menu':'c','paper':'d','archive':'e','sunny':'f','wheel':'g','brass':'h',
           'plans':{'Filthy City Plans.esp':'i','Blueprints.txt':'j'}}
job=['--private-cases','wheel,reader']
exit_ok='Game exit 0x00000000 forced=False clean=True'
good=dict(reference,args=job,exit=0,shutdown=[exit_ok],completed=[True],failures=[],
          cases={name:dict(passed=4,exit=0) for name in ('wheel','reader')})


def status(expected=job,**changes):
    return result(dict(good,**changes),reference,expected)


assert status()==('completed',8,'clean','pass')
assert result(None,reference,job)[0]=='untested'
for key in reference:
    assert status(**{key:'prior'})[0]=='different build'
for changes in [dict(exit=1),dict(shutdown=[]),dict(shutdown=[exit_ok.replace('False','True')]),
                dict(shutdown=[exit_ok.replace('0x00000000','0xC0000005')]),
                dict(failures=['error']),dict(completed=[]),dict(completed=[False]),
                dict(cases={'reader':good['cases']['reader']}),dict(cases={})]:
    assert status(**changes)[-1]=='fail'
restart=['--house-restart']
assert status(restart,args=restart,completed=[True,True])[-1]=='fail'
assert status(restart,args=restart,completed=[True,True],shutdown=[exit_ok,exit_ok])[-1]=='pass'
assert status(restart,args=restart,completed=[False,True],shutdown=[exit_ok,exit_ok])[-1]=='fail'
saved=['--pause-quit','--save-restart']
both=dict(args=saved,completed=[True,True],shutdown=[exit_ok,exit_ok])
assert status(saved,**both)[-1]=='fail'
proof=['Stocked save written 1','Stocked save restored 1 2']
assert status(saved,**both,observations=proof)[-1]=='pass'
assert status(saved,**both,observations=proof[:1])[-1]=='fail'
views=['--flight','--sample-views']
pair=['Stereo view cockpit 20 distinct pairs','Stereo view cockpit-grip 20 distinct pairs']
assert status(views,args=views,observations=pair)[-1]=='pass'
for missing in ([],pair[:1],pair[1:],pair[:1]*2):
    assert status(views,args=views,observations=missing)[-1]=='fail'

runner=runpy.run_path(str(Path(__file__).with_name('filthy-candidate.py')))
assert not runner['same_files'](good,dict(good,plans={'Filthy City Plans.esp':'old'}))
motion=['Pilot samples 1300','Pilot angle steps 3','Pilot sleeve and cuff max steps [1,2,1,2]','Seated motion faults []']
for check,details in [('flight',pair),('jean',['Pilot visible hand','Flight parking ok','Flight dismount ok']),
                      ('blind-spots',['Road result Roadster handling and contacts True crew and exit True'])]:
    args=runner['jobs'][check]
    evidence=motion+details
    assert status(args,args=args,observations=evidence)[-1]=='pass'
    for index in range(len(evidence)):
        assert status(args,args=args,observations=evidence[:index]+evidence[index+1:])[-1]=='fail'
counts=runner['attempt_counts']
incomplete=dict(good,exit=1,completed=[False])
history=counts(incomplete,good,job)
assert history==dict(runs=2,completed=1,passed=1)
retry=dict(good,attemptCounts=history)
assert counts(retry,dict(good,exit=1),job)==dict(runs=3,completed=2,passed=1)
assert counts(retry,dict(good,build='changed'),job)==dict(runs=1,completed=1,passed=1)
assert counts(retry,dict(good,recommendedEyeSize=[774,828]),job)['runs']==1
assert counts(retry,dict(good,args=['--changed']+job),job)['runs']==1
quit_counts=runner['quit_counts']
direct=dict(good,args=runner['jobs']['quit-pause'],cases={})
crash=dict(direct,shutdown=['Game exit 0xC0000005 forced=False clean=False'],exit=1)
assert quit_counts(None,crash)=={'clean':0,'failed':1}
retest=dict(direct,quitCounts=quit_counts(crash,direct))
assert quit_counts(retest,dict(direct,completed=[False]))=={'clean':1,'failed':1}
assert quit_counts(retest,dict(direct,simulator='new'))=={'clean':1,'failed':0}
assert quit_counts(retest,dict(direct,recommendedEyeSize=[774,828]))=={'clean':1,'failed':0}
assert quit_counts(crash,dict(direct,args=runner['jobs']['quit-main']))=={'clean':1,'failed':0}
assert quits({'quit-pause':retest},reference,runner)==['| Pause → Exit Game | 1 of 2 | clean |']
assert not quits({'quit-pause':dict(retest,menu='new')},reference,runner)

wheel=dict(slots=list(range(7)),pages=3,closed=True,stereoFrames=20,markers=False)
smoke=dict(manifest='current',modules={'bvr_xrsim32.dll':'b','ttwvr.dll':'current','core':'a'},plugins=[],testedUtc='2026-12-19',
           quitViaPause=True,exit='0x00000000',forced=False,
           scenarioComplete=True,stockedUnchanged=True,quick=['row']*9,stereoFrames=20,
           quickViaControllers=True,wristFrames=20,wristQuick=['row']*9,menuGrips=3,wristGrips=2,
           aid=wheel,weapons=wheel,cleanExit=True,launcherTimeout=False)
path=Mock()
def combined_status(**changes):
    path.read_text.return_value=json.dumps(dict(smoke,**changes))
    with patch('headset_report.slot.digest',return_value='current'):
        return combined(path,reference)

assert 'closed cleanly' in combined_status()
assert 'closed cleanly' not in combined_status(stockedUnchanged=False)
assert 'closed cleanly' not in combined_status(forced=True)
assert 'closed cleanly' not in combined_status(modules={})
assert 'closed cleanly' not in combined_status(quitViaPause=False)
for change in (dict(quickViaControllers=False),dict(wristQuick=['wrong']*9),dict(wristFrames=19),
               dict(wristGrips=0),dict(menuGrips=8)):
    assert 'closed cleanly' not in combined_status(**change)
for key in ('aid','weapons'):
    for change in (dict(markers=True),dict(stereoFrames=19),dict(slots=[6]),dict(closed=False)):
        assert 'missing' in combined_status(**{key:dict(wheel,**change)})
assert '0xC0000005' in combined_status(cleanExit=False,exit='0xC0000005')

with TemporaryDirectory() as temp:
    directory=Path(temp)
    record=directory/'Candidate-Pair-coop.json'
    modules={'filthycasual'+name+'.dll':'ok' for name in ('enclave','nativesettings','pool','poolinput','settlements','vehicles','vehiclesinput')}
    modules.update({'filthyfieldcomfort.dll':'ok','seatedcontrols.dll':'ok','seatedinput.dll':'ok'})
    candidate=dict(reference,build=modules)
    before=[dict(player=2-i,state=2,info=1,bones=87,actor='F'+str(i),poses=1,place=3) for i in (0,1)]
    report=dict(candidate=candidate,mode='coop',pids=[1,2],plugins=[modules,modules],simulator='b',
                testedUtc='2026-12-19',disconnected=True,cleanExits=[1,2],
                before=before,after=[dict(sample,poses=2) for sample in before])
    def peer(**changes):
        record.write_text(json.dumps(dict(report,**changes)))
        return ''.join(paired(directory,candidate))
    assert '| completed | 2 of 2 | pass |' in peer()
    assert '| completed | 1 of 2 | fail |' in peer(cleanExits=[1])
    assert not peer(mode='pool') and not peer(candidate=reference)
    for bad in (dict(after=before),dict(disconnected=False),dict(simulator='wrong'),
                dict(plugins=[dict(modules,**{'seatedinput.dll':'wrong'})]*2)):
        assert '| incomplete |' in peer(**bad)
    record.write_text(json.dumps(dict(mode='coop',candidate=candidate,testedUtc='2026-12-19')))
    assert '| incomplete |' in paired(directory,candidate)[0]
    record=directory/'Candidate-Pair-pool.json'
    def rack(n):
        return dict(mode=4,shots=n,turn=n%2,rules=0,generation=1,moving=0,shotPending=0,
                    winner=0,finished=0,inhand=0,balls=[[x+n,0,0,0,1] for x in range(16)])
    def shot(n):
        return dict(shooter=1+n,observer=2-n,contact=[dict(speed=.3,latched=1)],observed=True,
                    initial=rack(n),host=rack(n+1),guest=rack(n+1))
    opening=dict(shot(0),guestInitial=rack(0))
    reply=dict(shot(1),observerInitial=rack(1))
    assert '| incomplete |' in peer(mode='pool',pool=opening)
    with patch('headset_report.pool_overlay',return_value={'Tick.txt':'fixture'}):
        assert '| incomplete |' in peer(mode='pool',pool=dict(opening,reply=reply))
        report['poolOverlay']={'Tick.txt':'fixture'}
        assert '| completed |' in peer(mode='pool',pool=dict(opening,reply=reply))
        for bad in (dict(shooter=1),dict(observed=False),dict(contact=[]),dict(host=rack(1)),
                    dict(initial=dict(rack(1),generation=2)),dict(observerInitial=rack(0)),
                    dict(guest=dict(rack(2),moving=1)),dict(guest=dict(rack(2),balls=rack(1)['balls']))):
            assert '| incomplete |' in peer(mode='pool',pool=dict(opening,reply=dict(reply,**bad)))
print('Candidate report checks passed')
