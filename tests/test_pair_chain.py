"""Negative controls for adjudicating a two-way test. Never writes a live receipt."""
import copy
import unittest
from installer_loadout import check_linked_game
from pair_continuation import agreed


def fixture():
    rack=dict(rack=59,site=1,balls=16,moved=True,contacts=1,inhand=0)
    def shot(n,label,a,b,turn):
        return dict(label=label,actor=a,visitor=b,turn=turn,states=[str(n)*64]*2,serial=n,ack=[n,n],**rack)
    end=dict(mode=4,linkReady=1,linkRack=59,linkSite=1,linkAck=3,linkSerial=3,balls=16,turn=0,shots=3,
             moving=0,shotPending=0,equipmentPause=0,finished=0,inhand=0,linkPlay=1,linkFinishing=0)
    return [dict(label='requested exchange',site=1,shots=3),shot(1,'shared opening shot',10,20,1),
            shot(2,'shared second shot',20,10,1),
            dict(label='renewed rack',heartbeats=[[3,3],[3,3]],serial=2,actor=2),
            dict(shot(3,'continuing shot 3',20,10,0),ack=[3,3]),
            dict(label='pool readback',players=[dict(end,linkSeat=i,linkCanAct=2-i) for i in (1,2)])]


class Chain(unittest.TestCase):
    def test_exchange(self):
        source=fixture()
        self.assertEqual(check_linked_game(source,[10,20]),3)
        for item,delta in ((0,dict(states=['0'*64,'2'*64])),(1,dict(actor=10)),(0,dict(visitor=10)),
                           (1,dict(states=['1'*64]*2)),(1,dict(contacts=0)),(1,dict(moved=False)),
                           (2,dict(heartbeats=[[2,2],[2,2]])),(2,dict(heartbeats=[[3,3],[3,2]])),
                           (2,dict(heartbeats=[[3.25,3.25],[3.25,3.25]])),
                           (3,dict(actor=10,visitor=20)),(3,dict(ack=[3,2])),(3,dict(rack=73)),
                           (3,dict(site=2)),(3,dict(serial=4)),(3,dict(balls=15))):
            with self.subTest(change=delta):
                case=copy.deepcopy(source)
                case[item+1].update(delta)
                with self.assertRaises(ValueError):check_linked_game(case,[10,20])
        for extra in [source+[source[0]],source[:-1],source[1:]]:
            with self.assertRaises(ValueError):check_linked_game(extra,[10,20])

    def test_final_and_order(self):
        for key in ('shotPending','finished','moving','equipmentPause','linkFinishing'):
            bad=fixture()
            bad[-1]['players'][1][key]=1
            with self.assertRaises(ValueError):check_linked_game(bad,[10,20])
        bad=fixture()
        bad[0]['shots']=4
        for row in (bad,fixture()[::-1]):
            with self.assertRaises(ValueError):check_linked_game(row,[10,20])

    def test_breaker_can_play_twice(self):
        rows=fixture()
        rows[1]['turn']=0
        rows[2].update(actor=10,visitor=20)
        self.assertEqual(check_linked_game(rows,[10,20]),3)
        rows[2].update(turn=0)
        rows[3].update(actor=1)
        rows[4].update(actor=10,visitor=20)
        with self.assertRaises(ValueError):check_linked_game(rows,[10,20])

    def test_scratch(self):
        data=fixture()
        data[2]['inhand']=1
        data[4].update(serial=4,ack=[4,4])
        for v in data[-1]['players']:v.update(linkSerial=4,linkAck=4)
        with self.assertRaises(ValueError):check_linked_game(data,[10,20])
        data.insert(4,dict(label='placement before 3',actor=20,serial=3,rack=59,site=1,
                           ms=173,whiteBefore=[[504,12,0]]*2,whiteAfter=[[300,250,1]]*2,
                           seat=2,turn=1,play=2,ack=[3,3],before=1,after=0,balls=['e'*64]*2))
        self.assertEqual(check_linked_game(data,[10,20]),3)
        for delta in (dict(balls=['','']),dict(seat=1),dict(ack=[2,3]),dict(actor=10),dict(before=0),
                      dict(whiteBefore=[[490,270,0]]*2),dict(whiteAfter=[[10,247,1]]*2),
                      dict(whiteAfter=[[510,24,1]]*2),
                      dict(ms=0),dict(whiteBefore=[[15,40,1]]*2),dict(whiteAfter=[[300,250,1],[301,250,1]]),
                      dict(balls=['3'*64]*2)):
            case=copy.deepcopy(data)
            case[4].update(delta)
            with self.assertRaises(ValueError):check_linked_game(case,[10,20])
        data[2]['inhand']=0
        with self.assertRaises(ValueError):check_linked_game(data,[10,20])

    def test_dedicated_rack_must_be_observed(self):
        from package_pair import verify_shared_rack
        from readiness import pool_task
        for mode in ("coop","pool"):
            row=dict(mode=mode,clients=[dict(pid=p) for p in (10,20)],observations=fixture())
            verify_shared_rack(row)
            self.assertIs(row['sharedRack'],True)
            self.assertEqual(pool_task("coop",row)["shots"],3)
            row['observations'][2]['ack']=[1,2]
            with self.assertRaises(ValueError):verify_shared_rack(row)
            self.assertIs(row["sharedRack"],False)

    def test_readiness_requires_scratch_and_new_shooter(self):
        from readiness import pool_task
        data=fixture()
        record=dict(clients=[dict(pid=p) for p in [10,20]],observations=data,sharedRack=True)
        self.assertEqual(pool_task("coop",record)["shots"],3)
        for mode in ("scratch","away","pool"):
            with self.assertRaises(ValueError):pool_task(mode,record)
        data[2].update(inhand=1,turn=0)
        data[3].update(actor=1)
        data[4].update(actor=10,visitor=20,serial=4,ack=[4,4])
        for v in data[-1]["players"]:v.update(linkSerial=4,linkAck=4)
        data.insert(4,dict(label="placement before 3",actor=10,serial=3,rack=59,site=1,
                           ms=173,whiteBefore=[[504,12,0]]*2,whiteAfter=[[300,250,1]]*2,
                           seat=1,turn=0,play=2,ack=[3,3],before=1,after=0,balls=["e"*64]*2))
        with self.assertRaises(ValueError):pool_task("scratch",record)
        data.insert(1,dict(label="scratch attempt",seat=2,pocket=[504,502]))
        self.assertEqual(pool_task("scratch",record)["shots"],3)
        edge=copy.deepcopy(record)
        edge["observations"][5]["whiteBefore"]=[[533.5,500.5,0]]*2
        self.assertEqual(pool_task("scratch",edge)["shots"],3)
        edge["observations"][5]["whiteBefore"]=[[533.5,500.0,0]]*2
        with self.assertRaises(ValueError):pool_task("scratch",edge)
        case=copy.deepcopy(record)
        rows=case["observations"]
        rows.append(rows.pop(1))
        with self.assertRaises(ValueError):pool_task("scratch",case)
        for i,delta in [(1,dict(seat=1)),(1,dict(pocket=[-1,0])),(5,dict(balls=["2"*64]*2)),(5,dict(serial=2))]:
            case=copy.deepcopy(record)
            case["observations"][i].update(delta)
            with self.assertRaises(ValueError):pool_task("scratch",case)
        data.append(data[1])
        with self.assertRaises(ValueError):pool_task("scratch",record)

    def test_real_away_ids(self):
        from pair_sites import sites
        self.assertEqual(len(sites()),40)
        self.assertNotIn(2,sites())
        for k,(r,ref) in sites().items():
            if k==1:continue
            data=fixture()
            for row in data:
                if 'site' in row:row['site']=k
            for row in data[-1]['players']:row['linkSite']=k
            data.insert(0,dict(label='shared venue',site=k,stop=r.stop,reference=f'00{ref:06X}',players=[10,20]))
            self.assertEqual(check_linked_game(data,[10,20]),3)
            from readiness import pool_task
            rec=dict(clients=[dict(pid=p) for p in [10,20]],observations=data,sharedRack=True)
            self.assertEqual(pool_task("away",rec)["venue"],r.title)
            with self.assertRaises(ValueError):check_linked_game(data[1:]+data[:1],[10,20])
            data[0]['reference']=f'FF{ref:06X}'
            with self.assertRaises(ValueError):check_linked_game(data,[10,20])
            data[0]['reference']='00ffffff'
            with self.assertRaises(ValueError):check_linked_game(data,[10,20])

    def test_shared_inventory(self):
        import pair_inventory as inv
        keys,_=inv.catalog()
        data=fixture()
        players=[10,20]
        hands=[dict(pid=n,mask=15,hands=2) for n in players]
        ownership=[dict(pid=n,seat=i,house=1,caps=i*75,wins=[0]*86,cues=[0]*86,health=200)
                   for i,n in enumerate(players,1)]
        def sample(when):
            return dict(label='shared inventory '+when,players=copy.deepcopy(ownership),keys=list(keys))
        gear=[dict(label='cue at address',seat=i,actor=players[i-1],shot=k,base=0x4346,drawn=1,rack=59)
              for k,i in enumerate([1,2,2],1)]
        data=[dict(label='local controls',players=hands),sample('before'),data[0],*gear,
              *data[1:],sample('after')]
        self.assertEqual(inv.verify(data,players)['rewards'],86)
        late=data[:3]+data[6:-2]+gear+data[-2:]
        with self.assertRaises(ValueError):inv.verify(late,players)
        for k in ('caps','house','health','cues','wins'):
            bad=copy.deepcopy(data)
            row=bad[-1]['players'][1]
            if k in ('cues','wins'):row[k][79]=1
            else:row[k]+=1 if k!='health' else -1
            with self.assertRaises(ValueError):inv.verify(bad,players)
        for i,k,v in [(4,'shot',1),(4,'drawn',0),(3,'actor',20),(5,'rack',70)]:
            bad=copy.deepcopy(data)
            bad[i][k]=v
            with self.assertRaises(ValueError):inv.verify(bad,players)

    def test_connected_inputs(self):
        import pair_local
        players=[11,22]
        events=[dict(label='local controls',players=[dict(pid=n,mask=23) for n in players])]
        def phase(name,lit=-1,wheels=(-1,-1),curl=None):
            rows=[]
            for i,pid in enumerate(players):
                fingers=[[[0,0,0] for _ in range(5)] for _ in range(2)]
                if curl is not None:
                    for f in [1,2,3,4]:
                        fingers[curl^i][f][0]=3
                rows.append(dict(pid=pid,seat=i+1,frame=len(events)+10,mask=23,menu=0,hand=wheels[i],
                                 page=0,forms=[] if wheels[i]<0 else [100+wheels[i]],tips=fingers,
                                 gestures=True,lamp=i==lit,projected=123 if i==lit else 0,faults=0))
            events.append(dict(label='player inputs',phase=name,players=rows))
        phase('relaxed')
        for i in (0,1):
            phase('curl '+str(i),curl=i)
            phase('release '+str(i))
        for i in (0,1):
            phase('lit '+str(i),lit=i)
            phase('off '+str(i))
        for i in (0,1):
            phase('wheel '+str(i),wheels=(i,1-i))
            phase('one closed '+str(i),wheels=(-1,1) if i==0 else (1,-1))
            phase('both closed '+str(i))
        self.assertEqual(pair_local.verify(events,players)['curls'],4)
        for index,side,field,bad in [(1,0,'pid',22),(3,1,'frame',12),(6,1,'lamp',True),
            (4,1,'tips',events[3]['players'][1]['tips']),(8,1,'projected',0),
            (11,1,'hand',-1),(13,1,'forms',[101]),(15,0,'hand',1)]:
            wrong=copy.deepcopy(events)
            wrong[index]['players'][side][field]=bad
            with self.assertRaises(ValueError):pair_local.verify(wrong,players)

    def test_live_departure(self):
        from package_pair import disconnect
        class Peer:
            handle=True
            def alive(self):return self.running
        a,b=Peer(),Peer()
        for alive in (True,False):
            a.running=True
            b.running=alive
            seen=[]
            def send(i,cmd):
                seen.append((i,cmd))
                if i:raise RuntimeError('Guest failed to accept command')
            def status(i):
                return ['no session and 0 remote player(s)'] if not i else []
            self.assertEqual(disconnect([a,b],send,status,lambda t:None),
                             ['offline','pending' if alive else 'exited'])
            self.assertEqual(seen.count((0,'stop')),1)
            self.assertEqual(seen.count((1,'leave')),4 if alive else 0)

    def test_rejoin_observations(self):
        from installer_loadout import check_rejoin
        stream=[dict(label='rejoin status',seat=n,info=1,peer=1 if n==2 else 3,stage=2,
                     body='FF000011',bones=30,poses=frame,cell='00106185')
                for frame in (10,20) for n in (1,2)]
        stream.append(dict(label='reconnected',start=[10,10],end=[20,20]))
        check_rejoin(stream)
        for delta in (dict(poses=0),dict(poses=21),dict(stage=0),dict(bones=0),dict(peer=2),
                      dict(cell='00000000'),dict(body='FF000013'),dict(seat=2),dict(info=0)):
            bad=copy.deepcopy(stream)
            bad[2].update(delta)
            with self.assertRaises(ValueError):check_rejoin(bad)
        for bad in (stream[1:],stream+stream[-1:],list(reversed(stream))):
            with self.assertRaises(ValueError):check_rejoin(bad)

    def test_returned_break(self):
        from installer_loadout import check_returned_break
        rows=[dict(label='pool readback',players=[dict(linkRack=40,linkSite=1,linkReady=1,
                     shots=2,moving=0,finished=0)]*2)]
        for name,elapsed in [('closed rack',4),('early rematch',8),('timer cleared',39)]:
            rows.append(dict(label=name,players=[dict(active=0,rest=max(36-elapsed,0),rack=40,
                                                      cueGuard=0,request=0,elapsed=elapsed)]*2))
        rows.extend(dict(label='rejoin status',seat=n,info=1,peer=3 if n==1 else 1,stage=2,
                         body='FF000031',bones=19,poses=frame,cell='00106185')
                    for frame in (14,58) for n in (1,2))
        rows.extend([dict(label='reconnected',start=[14,14],end=[58,58]),
                     dict(label='cue at address',actor=10,seat=1,shot=1,rack=62,drawn=1,base=0x4346),
                     dict(label='new rack',shooter=10,observer=20,rack=62,site=1,active=[1,1],motions=True,
                          contacts=1,shots=[1,1],serial=[1,1],ack=[1,1],states=['6'*64]*2)])
        check_returned_break(rows,[10,20])
        for k,d in [(5,dict(poses=80)),(9,dict(actor=20)),(9,dict(rack=40)),
                    (10,dict(motions=False)),(10,dict(observer=10)),(10,dict(states=['6'*64,'7'*64]))]:
            wrong=copy.deepcopy(rows)
            wrong[k].update(d)
            with self.assertRaises(ValueError):check_returned_break(wrong,[10,20])
        with self.assertRaises(ValueError):check_returned_break(rows[:4]+rows[9:]+rows[4:9],[10,20])

    def test_shared_vehicle(self):
        from installer_loadout import check_shared_drive
        from pair_transport import check_drive
        samples=[dict(t=i,driver=[x,0],observer=[x-1,0]) for i,x in enumerate([0,22,45,75,99,100])]
        rows=[dict(label='exterior ready',sameWorld=True),
              dict(label='host boarded',kind='truck',ref='FF000021'),
              dict(label='remote vehicle',kind='truck',ref='FF000022'),
              dict(label='driver controls',hands=[1,1]),
              dict(label='drive samples',ref='FF000021',remote='FF000022',samples=samples),
              dict(label='shared drive',kind='truck',**check_drive(samples))]
        check_shared_drive(rows,'truck')
        for i,delta in [(1,dict(kind='motorcycle')),(2,dict(ref=None)),(0,dict(sameWorld=False)),
                        (4,dict(remote='FF000021')),(5,dict(stopError=64))]:
            bad=copy.deepcopy(rows)
            bad[i].update(delta)
            with self.assertRaises(ValueError):check_shared_drive(bad,'truck')
        bad=copy.deepcopy(rows)
        bad[1]['ref']=bad[4]['ref']='00000043'
        with self.assertRaises(ValueError):check_shared_drive(bad,'truck')
        invalid=copy.deepcopy(samples)
        invalid[-1]['t']=float('inf')
        with self.assertRaises(RuntimeError):check_drive(invalid)
        for bad in (rows[:1]+rows,list(reversed(rows))):
            with self.assertRaises(ValueError):check_shared_drive(bad,'truck')

    def test_recognizes_stale_snapshot(self):
        states=fixture()[-1]['players']
        for s in states:
            s.update(balls=[[i,2,3,4,1] for i in range(16)],inhand=0,winner=-1,finished=0,
                     moving=0,shotPending=0,equipmentPause=0)
        self.assertTrue(agreed(*states,59,3))
        for k,v in dict(turn=1,linkSeat=1,linkCanAct=1,linkAck=2,linkRack=58,linkReady=0,shots=2,
                        equipmentPause=1,linkSite=2,inhand=1,moving=1,shotPending=1,balls=[]).items():
            with self.subTest(field=k):
                self.assertFalse(agreed(states[0],states[1]|{k:v},59,3))


if __name__=='__main__':unittest.main()
