"""One real tracked player visit. Never writes the table, balls, or referee."""
import math,sys,time
from pool_tracking import prepare_stroke,RetryAddress

def visit(session,match,state,xr,ttr):
    def core():
        with (session/'game-command.txt').open('x') as f:f.write('sc_state')
        time.sleep(.35)
        return state('addon-state.json')
    def hands(*lines):
        if 'input clear' in lines and state('pool-weapon.json').get('drawn'):
            lines=(*lines,'grip r 1')
        xr(*lines)
    def setup(s):
        if s!='CloseAllMenus' or core().get('menu'):ttr(s)
    cue=state('pool-weapon.json')
    if cue.get('equipped')!=0x4346:raise RuntimeError('Missing fixture pool cue')
    if not cue.get('drawn'):
        hands('head pose 0 1.16 0 0 -17 0','hand r to grip .24 1.09 .13 0 0 0 520')
        time.sleep(.66)
        xr('grip r 1')
        time.sleep(.4)
        xr('hand r to grip .24 .98 -.33 0 -5 0 620')
        time.sleep(1.)
    if not state('pool-weapon.json').get('drawn'):
        ttr('player.SetWeaponOut 1')
        time.sleep(1.8)
    if not state('pool-weapon.json').get('drawn'):raise RuntimeError('No native player cue')
    def progress(label,*a):
        if label in ('Locked','Stroke','Address','Reposition before stroke','Measured table'):
            print(label,str(a)[:185],flush=True)
    for attempt in (1,2,0):
        if state('pool-match-state.json')['shots']!=match['shots']:
            raise RuntimeError('White moved during setup')
        try:
            stroke=prepare_stroke(match,state,core,hands,setup,not match['rules'],True,True,attempt,progress,paired=True,
                                  easy_release='--manual' not in sys.argv)
            break
        except RetryAddress:continue
    else:raise RuntimeError('No bridge from the simulated hands')
    try:stroke()
    finally:xr('trigger l 0','trigger r 0')
    time.sleep(.55)
    after=state('pool-match-state.json')
    if after.get('shots',-1)!=match['shots']+1:raise RuntimeError('No physical controller contact')
    print('Controller contact',after['shots'],flush=True)
    # Back away from the shooting aisle before the next turn.
    xr('hand r to grip .24 1.09 .13 0 0 0 420','hand l to grip -.23 .66 -.12 0 -22 0 400',
       'head to 0 1.32 0 0 -21 0 530')
    time.sleep(.59)
    xr('grip r 0')
    time.sleep(.25)
    ttr('player.MoveTo 00107D7B 187 0 -24')
    ttr('player.SetAngle Z 270')
    time.sleep(.7)
    # MoveTo alone doesn't reset the tracking-to-world orientation.
    h=state()['head']['pos']
    c=state('pool-equipment.json')['tableTracking'][2]
    yaw=math.degrees(math.atan2(h[0]-c[0],h[2]-c[2]))
    if '--away' in sys.argv:
        xr(f'head to 0 1.32 0 {yaw+145} 0 0 480')
        time.sleep(15.)
    xr(f'head to 0 1.32 0 {yaw} -12 0 640')
    time.sleep(.74)
    return after['shots']
