"""Controller-only focus and looting at the exterior story pairs."""
import json
import math
import time
from waste_cases import aim
from waste_playtest import REGIONS,WORK
from waste_rooms import dismiss
from wastes.crosscountry.stalls import anchor,POCKETS

def check(q,regions):
    q.go('tdetect')
    q.go('SetGS iXPBase 30000')
    q.call('Begin','0 1')
    survey=json.loads((WORK/'roads.json').read_text())['roads']
    failures=[]
    for n in regions:
        r=REGIONS[n-1]
        q.go('set GameHour to 14.1')
        for dead in (False,True):
            note=r.key+('Relay' if dead else 'Street')
            label=f'post{n}'+('b' if dead else 'a')
            mark=anchor(r,dead)
            xyz=survey[n-1]['stalls'][dead]
            at,walk=xyz['locker'],xyz['view']
            q.head()
            q.move(mark,*(b-a for a,b in zip(at[:3],walk[:3])),walk[3],3.2)
            q.until('player.GetParentWorldspace',q.id(r.world))
            q.until('GetGlobalValue FCWRegion',n)
            dismiss(q,label)
            q.until('GetActiveMenuMode',0)
            q.equal(note+'Post.HasLoaded3D',1)
            q.equal(note+'Post.GetItemCount '+note+'Letter',1)
            item=f'{POCKETS[n-1][dead]:08X}'
            def stock():
                return [q.get(note+'Post.GetItemCount '+x) for x in (note+'Letter',item,'Caps001')]
            initial=stock()
            cash=q.get('player.GetItemCount Caps001')
            owned=q.get('player.GetItemCount '+item)
            print('Street locker',label,q.id(mark),initial,q.get('player.GetDistance '+note+'Post'),flush=True)
            q.assert_(initial==[1,1,n+(13 if dead else 4)],('Contents',note,initial))
            targeted=aim(q,q.id(mark),True,prepare=True)
            if not targeted or n in (1,2,8):q.snap(label)
            if not targeted:
                failures.append((n,dead,'reach'))
                continue
            for step in range(3):
                q.xr('btn a press 165')
                time.sleep(.79)
                menu=q.get('GetActiveMenuMode')
                if menu:
                    print('Post menu',label,menu,flush=True)
                    q.snap(label+'-ui')
                    if menu==1001:q.xr('btn a press 165')
                    else:q.xr('btn b press 165')
                    time.sleep(.8)
                left=stock()
                print('Street take',label,step,left,flush=True)
                if not any(left) or left==initial:break
            if any(left):failures.append((n,dead,'remaining',left))
            else:
                q.equal('player.GetItemCount Caps001',cash+initial[2])
                q.equal('player.GetItemCount '+item,owned+1)
            q.head()
            q.equal('player.GetDead',0)
    q.assert_(not failures,('Street salvage',failures))
