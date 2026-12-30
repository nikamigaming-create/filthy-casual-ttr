"""Regression cases for a hand that appears locked while the rest flips."""
from contextlib import redirect_stdout
from io import StringIO
import numpy as np
from pilot_motion import evaluate


def source():
    return dict(seconds=np.arange(151)/90,valid=np.ones((151,2)),held=np.ones((151,2)),
        rawWorld=np.zeros((151,2,3)),bones=np.zeros((151,2,3,3)),
        basis=np.broadcast_to(np.eye(3),(151,2,3,3,3)).copy(),
        body=np.broadcast_to(np.r_[np.zeros(3),np.eye(3).ravel()],(151,12,12)).copy(),
        palm=np.zeros((151,2,3)),grip=np.zeros((151,2,3)))


def check(data,expected=None,stationary=True):
    with redirect_stdout(StringIO()):result=evaluate(data,stationary)
    assert result==([] if expected is None else [expected]),(result,expected)


check(source())
for h,name in enumerate(['left','right']):
    data=source()
    data['bones'][79,h,1,2]=34
    with redirect_stdout(StringIO()):faults=evaluate(data)
    assert (name,'joint jump') in faults and 'cuff left forearm' in faults
    data=source()
    data['basis'][76,h,2]=np.diag([-1,1,-1])
    check(data,(name,'rotation jump'))
    data=source()
    data['palm'][61,h,2]=7
    check(data,(name,'missed handle'))
    data=source()
    data['held'][9,h]=0
    check(data,'lost grip')
    data=source()
    data['rawWorld'][32,h,1]=1.5
    check(data,(name,'controller was moved'))
    check(data,stationary=False)
for bone in range(12):
    data=source()
    data['body'][12,bone,3:]=np.diag([-1,1,-1]).ravel()
    check(data,'torso or head rotation jump')
data=source()
data['seconds'][130:]+=.5
check(data,'publication gap')
print('Pilot position, orientation, contact and timing regression checks passed.')
