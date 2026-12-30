'''Controller-only checks after opening the Eyebot from the World tab.
Observe the read-only debug menu. All focus, activation and Back events use XR.
'''
import math
import time


def run(q,arm,movie,mark,wait_item,pilot_photo=False):
    def read(tag,after=0,**wanted):
        p=wait_item(q,'eyebot-controls.json',
            lambda p:p.get('pid')==q.pid and bool(p.get('arm'))==arm and p.get('serial',0)>after
                     and all(p.get(k)==v for k,v in wanted.items()),timeout=9)
        if p['selection'] not in p['rows'] or len(set(p['rows']))!=len(p['rows']):
            raise RuntimeError(('Hidden or duplicated selection',p))
        mark(q,tag,controls=p)
        return p

    def focus(p,dest):
        if dest not in p['rows']:raise RuntimeError(('Missing menu action',dest,p))
        for _ in range(7):
            if dest==p['selection']:return p
            idx=p['rows'].index(p['selection'])
            direction=1 if p['rows'].index(dest)>idx else -1
            q.pose('stick r 0 '+('-.93' if direction==1 else '.93'),delay=.208)
            q.pose('stick r 0 0',delay=.49)
            current=read('camera focus',p['serial'],library=p['library'],state=p['state'])
            if current['rows']!=p['rows'] or current['selection']!=p['rows'][idx+direction]:
                raise RuntimeError(('Unexpected navigation',p,current))
            p=current
        raise RuntimeError(('Unreachable camera item',dest))

    def accept(p,dest):
        if dest==7114 or p['confirm']:raise RuntimeError('QA never confirms deletion')
        current=focus(p,dest)
        if current['selection']!=dest or current['confirm']:raise RuntimeError('Unexpected selection')
        q.pose('btn a press 149',delay=.87)
        return current['serial']

    def back():
        q.pose('btn b press 157',delay=.95)

    p=read('standby',state=0,library=0,rows=[7102,7107,7110])
    serial=accept(p,7107)
    p=read('library',serial,library=1,confirm=0)
    initial=p['clips']
    # The same gestures are positive controls in the separate wheels test.
    if arm and movie:
        for hold,tap in [('l','r'),('r','l')]:
            try:
                for event,duration in [(hold+' on',.18),(tap+' on',.115),(tap+' off',.125),(tap+' on',.17)]:
                    sent=time.monotonic()
                    q.xr('thumbrest '+event)
                    time.sleep(max(.005,sent+duration-time.monotonic()))
                if q.core()['openHand']!=-1:raise RuntimeError('Wheel stole the Eyebot page')
            finally:
                q.pose('thumbrest l off','thumbrest r off',delay=.52)
            if q.core()['openHand']!=-1:raise RuntimeError('Wheel opened after release')
        mark(q,'both wheel gestures suppressed')
    if not initial and p['rows']!=[7110]:raise RuntimeError('Empty library must only offer Back')
    if initial==1:
        if p['rows']!=([7112,7113,7110] if arm else [7110,7113]):raise RuntimeError(('Wrong playback controls',p))
        if not arm and p['selection']!=7110:raise RuntimeError('Unsafe default on still preview')
    back()
    p=read('return from library',p['serial'],state=0,library=0,selection=7107)
    if not movie:return
    if not arm or initial:raise RuntimeError('Record only on the raised wrist with an empty private library')
    for name in ('eyebot-wrist-drive','eyebot-native-snapshot','eyebot-export-status','clip-playback'):
        (q.session/(name+'.json')).unlink(missing_ok=True)
    p=read('launched',accept(p,7102),state=1,rows=[7103,7104])
    def piloting(expected,after=0):
        state=wait_item(q,'eyebot-pilot.json',lambda s:s.get('pid')==q.pid and s.get('at',0)>after
                        and s['input']==s['pilot']==expected,timeout=5)
        mark(q,'pilot ownership',**state)
        return state['at']
    def drive(tag,cmd,previous,seconds=.8):
        # The diagnostic is sampled at 220 ms intervals. Compare two
        # fresh poses while the same input is active, so the previous
        # move's unsampled tail cannot be mistaken for translation on yaw.
        q.pose(cmd,delay=.345)
        start=wait_item(q,'eyebot-wrist-drive.json',lambda s:s.get('at',0)>previous.get('at',0),timeout=2)
        time.sleep(seconds-.345)
        q.pose('stick l 0 0','stick r 0 0','trigger l 0','trigger r 0',delay=.4)
        d=wait_item(q,'eyebot-wrist-drive.json',lambda s:s.get('at',0)>start['at']
                    and len(s.get('actual',[]))==3,timeout=4)
        mark(q,tag,start=start,drive=d)
        if cmd.startswith('stick r') and math.dist(d['actual'],start['actual'])>.5:
            raise RuntimeError(('Right stick translated camera',start,d))
        if not d['raw'] or math.dist(d['actual'],d['target'])>2:raise RuntimeError(('Lens did not follow the requested position',d))
        return d
    try:
        at=piloting(1)
        baseline=drive('initial yaw','stick r .33 0',{})
        if abs(baseline['axes'][2])<.05:raise RuntimeError(('No right stick',baseline))
        up=drive('left trigger up','trigger l .55',baseline)
        down=drive('right trigger down','trigger r .55',up)
        for a,b,sign in [(baseline,up,1),(up,down,-1)]:
            dz=b['actual'][2]-a['actual'][2]
            if sign*b['lift']<.05 or sign*dz<2 or math.dist(a['actual'][:2],b['actual'][:2])>1 or any(b['axes']):
                raise RuntimeError(('Altitude control coupled or reversed',a,b))
        moved=drive('left stick translate','stick l 0 .48',down)
        aimed=drive('right stick aim','stick r -.48 0',moved)
        angular=lambda a,b:abs((a-b+180)%360-180)
        if (math.dist(down['actual'][:2],moved['actual'][:2])<3 or
                angular(moved['actualYaw'],aimed['actualYaw'])<3):
            raise RuntimeError(('Aim or motion failed',down,moved,aimed))
        q.pose('hand r to grip .35 .68 -.12 1 20 6 901',delay=1.32)
        lost=piloting(0,at)
        q.pose('stick r .25 0',delay=.48)
        q.pose('stick r 0 0',delay=.36)
        if q.state('eyebot-wrist-drive.json')['at']!=aimed['at']:
            raise RuntimeError('Camera still received stick input after loss of wrist focus')
        q.pose('hand r to grip .166 .888 -.152 20 14 9 902' if pilot_photo else
               'hand r to grip -.045 .96 -.28 0 -15 0 802',delay=1.23)
        piloting(1,lost)
        if q.state('eyebot-wrist-drive.json')['at']!=aimed['at']:
            raise RuntimeError('Stale input moved the camera after focus returned')
    finally:
        q.pose('stick l 0 0','stick r 0 0','trigger l 0','trigger r 0',delay=.72)
    # The pilot uses both sticks. A parks the camera.
    if pilot_photo:
        q.pose('btn x press 149',delay=1.)
        # In flight the preview must continue moving. The wrist shows the
        # buffered still only once the pilot parks the camera.
        photo=wait_item(q,'eyebot-native-snapshot.json',lambda a:a.get('savedProof') and
                        a.get('rendered') and a.get('status')==1 and a.get('ticket',0)>0,timeout=14)
        if photo['displayed']:raise RuntimeError('Snapshot replaced the live preview during flight')
        mark(q,'in-flight photo',photo=photo,button='X',pressMs=149)
        flying=photo['ticket']
        # Only the test telemetry is retired, so the next snap needs a new receipt.
        (q.session/'eyebot-native-snapshot.json').unlink(missing_ok=True)
        piloting(1)
    q.pose('btn a press 153',delay=1.)
    p=read('parked',p['serial'],state=2,rows=[7105,7104,7108,7107,7109])
    if pilot_photo:
        # A parks the bot. The wrist menu should still own input here.
        owner=wait_item(q,'eyebot-pilot.json',lambda s:s.get('pid')==q.pid and
                        s.get('at',0)>lost and s['pilot']==0 and s['input']==1,timeout=5)
        mark(q,'menu owns controls',**owner)
        wrist=wait_item(q,'eyebot-arm-state.json',lambda x:x.get('pid')==q.pid and
                        x.get('state')==2 and x.get('still')==1 and not x.get('library'),timeout=5)
        mark(q,'parked with in-flight still',still=wrist['still'],ticket=flying,button='A',pressMs=153)
        time.sleep(1.4)
    serial=accept(p,7104)
    photo=wait_item(q,'eyebot-native-snapshot.json',lambda a:a.get('savedProof') and a.get('displayed'),timeout=14)
    if pilot_photo and photo['ticket']<=flying:raise RuntimeError('No second photo when parked')
    mark(q,'photo',photo=photo)
    p=read('after photo',serial,state=2)
    p=read('recording',accept(p,7105),state=3,rows=[7102,7110])
    time.sleep(3.5)
    p=read('review',accept(p,7102),state=4,rows=[7106,7107,7110])
    serial=accept(p,7106)
    saved=wait_item(q,'eyebot-export-status.json',lambda p:'status' in p,88)
    mark(q,'save',movie=saved)
    if saved['status']!=0 or saved.get('frames',0)<24 or saved['frames']!=saved['restoredFrames']:
        raise RuntimeError(('Incomplete clip',saved))
    p=read('saved',serial,state=4,rows=[7105,7108,7107,7109])
    p=read('one clip',accept(p,7107),library=1,clips=1,rows=[7112,7113,7110])
    mark(q,'playback',decode=wait_item(q,'clip-playback.json',lambda p:p.get('frame',0)>=12,18))
    p=read('confirm defaults to cancel',accept(p,7113),confirm=1,selection=7110,rows=[7110,7114])
    back()
    p=read('cancel keeps clip',p['serial'],library=1,clips=1,confirm=0,selection=7113)
    back()
    p=read('closed library',p['serial'],library=0,selection=7107)
    p=read('stow',accept(p,7109),state=0,library=0)
    p=read('clip still on disk',accept(p,7107),library=1,clips=1,rows=[7112,7113,7110])
    back()
    read('return after stow',p['serial'],state=0,library=0,selection=7107)
