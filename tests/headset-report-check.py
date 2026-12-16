"""A gameplay result must never qualify another build or hide a failed exit."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from headset_report import result


reference={'build':{'core':'a'},'simulator':'b','menu':'c','paper':'d','archive':'e','sunny':'f','wheel':'g','brass':'h'}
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
print('Candidate report checks passed')
