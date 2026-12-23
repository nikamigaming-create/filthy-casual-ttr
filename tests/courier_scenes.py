"""Three Couriers. Staged, private quest fixtures. Never run against a user save."""
import json
import math
import time

NAMES = ('human','ghoul','mutant','bot')


def current(q,i,stealth=False):
    if q.session.resolve()!=q.root.resolve()/'work/private-playtest':
        raise ValueError('Requires the isolated simulator')
    q.check('GetActiveMenuMode',0)
    q.verify(i)
    q.check('player.GetNifScale "Bip01 Neck1" 1',.001)
    if not stealth:q.check('player.IsSneaking',0)


def smoke(q):
    q.check('MegatonDestroyed',1)
    q.pose('head pose .096 1.18 -.135 -13 6 0',
           'hand l grip pose -.21 .77 -.317 -14 32 -29','hand r grip pose .226 .781 -.36 15 35 14')
    q.film('ashes',5,lambda:q.xr('head to .196 1.228 -.37 -9 4 0 4760',
                                'hand r to grip .24 .917 -.425 19 24 27 3490'),sound=True)

def birthday(q,i):
    for _ in range(95):
        if q.expr('GetStage CG02')>=12 and q.expr('player.GetNifScale "Bip01 Neck1" 1')==.001:break
        time.sleep(.88)
    else:raise RuntimeError('Birthday cutscene still running')
    if q.expr('GetActiveMenuMode')==1009:
        q.go('CloseAllMenus')
        time.sleep(.85)
    q.light('000448AD',186)
    q.childhood('birthday-'+NAMES[i],i,True)
    q.vault_teen(i)


def school(q,i):
    q.neutral()
    for _ in range(12):
        if q.expr('GetStage CG03')>=5:break
        time.sleep(.45)
    if q.expr('GetStage CG03')<10:
        q.go('SetStage CG03 10')
        time.sleep(1.5)
    if q.expr('GetActiveMenuMode')==1009:
        q.go('CloseAllMenus')
        time.sleep(.85)
    current(q,i)
    q.go('player.MoveTo CG03ClassroomMarker 0 90 0')
    time.sleep(1.65)
    q.go('player.SetAngle Z 180')
    time.sleep(.7)
    q.light('000448AD',191)
    q.pose('head pose 0 1.14 0 0 -7 0',
           'hand l grip pose -.19 .878 -.399 10 30 -19','hand r grip pose .16 .91 -.385 -14 21 26')
    q.shot('class'+str(i))


def inspect(q,i,tag,seconds=6,sound=False):
    current(q,i)
    q.pose('input clear','head pose 0 1.14 0 6 -1 1',
           'hand l grip pose -.23 .765 -.32 -10 28 -35','hand r grip pose .24 .74 -.336 5 32 37')
    def motion():
        q.pose('head to .025 1.135 -.024 -4 -31 -3 1590',
               'hand l to grip -.114 .946 -.335 -22 42 -57 1810',
               'hand r to grip .127 .951 -.365 18 44 47 1450',delay=1.92)
        q.pose('head to -.024 1.12 -.062 1 -55 -1 1140',
               'hand l to grip -.157 .892 -.329 -7 22 -25 1050',
               'hand r to grip .182 .854 -.357 8 30 20 850',delay=1.32)
        q.xr('head to 0 1.14 0 -9 5 0 1920',
             'hand l to grip -.234 .771 -.282 0 17 -22 1340',
             'hand r to grip .123 .963 -.432 19 40 33 1850')
    q.film(tag+'-'+NAMES[i],seconds,motion,sound=sound)
    current(q,i)


def escape(q,i):
    q.off()
    q.neutral()
    q.check('GetQuestRunning CG03',1)
    q.go('SetStage CG03 100')
    for _ in range(30):
        time.sleep(.59)
        if q.expr('GetStage CG04')>=3:break
    if q.expr('GetStage CG04')<2:raise RuntimeError('No escape sequence')
    q.go('CloseAllMenus','SetStage CG04 4')
    time.sleep(1.5)
    q.go('SetStage CG04 10','player.MoveTo CG04ControlPanelVault01REF -130 136 0')
    time.sleep(3.7)
    q.go('player.SetAngle Z 0')
    time.sleep(.7)
    q.dismiss()
    current(q,i,stealth=True)
    q.pose('head pose 0 1.14 0 0 1 0','hand l grip pose -.18 .86 -.392 -21 42 -24',
           'hand r grip pose .145 .916 -.398 4 24 14')
    q.shot('pod'+str(i))


def door(q,i,mark=True):
    current(q,i,stealth=True)
    q.check('CG04VaultGearDoorREF.GetOpenState',3)
    if mark:
        y={1:-432,2:-270,3:-375}[i]
        q.go(f'player.MoveTo CG04VaultGearDoorREF 0 {y} 64')
        time.sleep(1.3)
        q.light('000448AD',163)
    lamp=q.expr('player.PlaceAtMe 000448AD 1 45 0')
    if not isinstance(lamp,str) or not lamp.startswith('FF'):raise RuntimeError(lamp)
    try:
        q.go(lamp+'.SetPos X 10736',lamp+'.SetPos Y 5445',lamp+'.SetPos Z 2976')
        q.pose('input clear','head pose 0 1.14 0 -11 -12 0',
               'hand l grip pose -.198 .826 -.28 -18 21 -24',
               'hand r grip pose .194 .886 -.36 6 25 39',delay=.8)
        def motion():
            q.xr('head to .04 1.143 -.04 2 2 1 2170',
                 'hand r to grip .129 .986 -.461 15 23 37 1620',
                 'hand l to grip -.146 .966 -.398 -17 36 -36 1480')
            time.sleep(.62)
            q.go('CG04ControlPanelVault01REF.Activate player 1')
            time.sleep(1.88)
            if q.expr('GetStage CG04')<140:raise RuntimeError('Vault control pod did not trigger')
            q.pose('head to -.055 1.145 -.101 -4 9 1 2750',
                   'hand r to grip .178 .792 -.39 9 21 26 1530',
                   'hand l to grip -.204 .78 -.29 -4 25 -22 2120',delay=2.87)
            q.pose('head to 0 1.14 -.041 1 0 0 2480',
                   'hand r to grip .192 .911 -.365 14 41 25 2260',delay=2.6)
            q.xr('head to -.032 1.136 -.124 -2 -5 0 3310',
                 'hand l to grip -.165 .877 -.348 -4 31 -42 3090')
            if i!=2:
                time.sleep(3.53)
                q.pose('head to .016 1.153 .011 4 5 0 3290',
                       'hand l to grip -.126 .974 -.382 -28 43 -59 2890',
                       'hand r to grip .149 .972 -.369 4 30 27 2540',delay=3.65)
                q.xr('head to .032 1.14 -.074 0 -2 1 3990',
                     'hand l to grip -.223 .79 -.271 -3 32 -15 1780',
                     'hand r to grip .14 .864 -.362 14 23 12 2580')
        q.film('door-'+NAMES[i],13 if i==2 else 23,motion,sound=True)
        q.shot('gears'+str(i))
    finally:
        q.go(lamp+'.Disable')
        q.off()


BOX = 'MessageMenu/NOGLOW_BRANCH/MM_MainRect'
BUTTON = BOX + '/MM_ButtonList/MM_Button:'


def message(q,expected,submit=True):
    q.check('GetActiveMenuMode',1001)
    for row in range(12):
        path=BUTTON+str(row)
        label=q.expr('GetUIString "'+path+'/string"')
        if label==expected:
            if submit:q.check('ClickMenuButton "'+path+'" 1',1)
            print('Message option',label,flush=True)
            return row
    raise RuntimeError(('Missing message choice',expected))


def shelter(q,i,seconds=5):
    q.check('CG04VaultGearDoorREF.GetOpenState',1)
    current(q,i,stealth=True)
    q.light('000448AD',158)
    q.pose('input clear','head pose 0 1.14 0 4 4 0',
           'hand l grip pose -.151 .878 -.33 -18 26 -34','hand r grip pose .143 .846 -.35 12 27 30')
    y=q.expr('player.GetPos Y')
    def motion():
        q.xr('stick l 0 .78','head to 0 1.14 0 -6 -7 0 2490',
             'hand l to grip -.18 .936 -.404 5 31 -18 1590',
             'hand r to grip .194 .786 -.273 -11 20 10 1610')
        time.sleep(1.85)
        q.xr('head to -.032 1.147 .012 -2 4 1 2850',
             'hand l to grip -.194 .8 -.27 -6 22 -14 1370',
             'hand r to grip .156 .93 -.411 10 32 28 1570')
        time.sleep(2.26)
        q.xr('stick l 0 0')
    try:
        q.film('run-'+NAMES[i],seconds,motion,sound=True)
        dy=q.expr('player.GetPos Y')-y
        print('Walked through airlock',dy,flush=True)
        if dy<80:raise RuntimeError('No forward movement')
    finally:
        q.xr('stick l 0 0')
        q.off()


def cave(q,i):
    q.off()
    q.neutral()
    if q.expr('GetStage CG04')<10:raise RuntimeError('Not in Escape')
    q.go('player.MoveTo Vault101CaveDoorInterior 0 -114 -1')
    time.sleep(2)
    q.dismiss()
    q.pose('head pose 0 1.14 0 0 -6 0',
           'hand l grip pose -.197 .79 -.33 -18 39 -19',
           'hand r grip pose .159 .886 -.396 14 28 14')
    q.shot('exit'+str(i))
    q.go('Vault101CaveDoorInterior.Activate player 1')
    for _ in range(30):
        time.sleep(.31)
        if q.expr('GetActiveMenuMode')==1001:break
    q.shot('choices'+str(i))
    message(q,'Finished - Exit Vault 101',False)


def emerge(q,i):
    q.neutral()
    message(q,'Finished - Exit Vault 101')
    time.sleep(1)
    message(q,'No (Recommended)')
    time.sleep(4.8)
    for _ in range(8):
        if q.expr('GetActiveMenuMode')!=1001:break
        if q.expr('GetUIString "'+BOX+'/MM_Title/string"')=='Stash Pack Menu':break
        q.pose('btn a press 125',delay=.76)
    q.shot('sky'+str(i))
    for _ in range(42):
        if q.expr('GetStage CG04')==200 and q.expr('GetActiveMenuMode') in (1001,1027):break
        time.sleep(.62)
    q.check('GetStage CG04',200)
    q.verify(i)
    q.check('player.GetScale',1)
    q.check('MQDadRef.GetRace','000042C3')
    q.check('player.IsChild',0)
    if q.expr('GetUIString "'+BOX+'/MM_Title/string"')=='Stash Pack Menu':
        message(q,'Done')
        time.sleep(2.6)
    level_two(q)


def level_two(q):
    for _ in range(45):
        if q.expr('GetActiveMenuMode')==1027:break
        time.sleep(.4)
    q.check('GetActiveMenuMode',1027)
    def nav(axis,count):
        for _ in range(count):
            q.pose('stick l '+axis,delay=.115)
            q.pose('stick l 0 0',delay=.19)
    before=q.expr('player.GetAV Explosives')
    nav('0 -1',2)
    nav('1 0',15)
    q.pose('btn x press 135',delay=.83)
    if q.expr('player.GetAV Explosives')<=before:raise RuntimeError('Level-up did not apply')
    nav('0 -1',2)
    q.pose('btn a press 135',delay=.65)
    q.pose('btn x press 135',delay=2.3)
    notices(q)
    q.check('player.GetNifScale "Bip01 Neck1" 1',.001)
    print('Cleared Vault 101',flush=True)


def face(q,heading):
    """Use simulated stick yaw, with the head returned to centre."""
    q.neutral()
    for _ in range(8):
        error=(heading-q.expr('player.GetAngle Z')+180)%360-180
        if abs(error)<6:break
        q.pose('stick r '+str(1 if error>0 else -1)+' 0',delay=max(.046,(abs(error)-3)/120))
        q.pose('stick r 0 0',delay=.41)
    print('Heading',q.expr('player.GetAngle Z'),'target',heading,flush=True)


def skyline(q,i):
    q.neutral()
    q.go('set GameHour to 16.4','player.MoveTo Vault101Marker 0 0 32')
    time.sleep(4.3)
    q.dismiss()
    face(q,117)
    q.pose('head pose 0 1.14 0 0 -3 0','hand l grip pose -.156 .913 -.398 -4 27 -26',
           'hand r grip pose .161 .88 -.376 10 32 37')
    q.shot('horizon'+str(i))


def charge(q,i):
    if i not in (2,3):raise ValueError('Expected Brick or Tin')
    q.check('GetStage CG04',200)
    q.neutral()
    q.go('SetStage MS11 15' if i==2 else 'SetStage MS11 10','player.MoveTo MegatonBombRef -303 -315 128')
    time.sleep(4.4)
    q.dismiss()
    q.go('set GameHour to 11.5')
    if q.expr('player.GetAV Explosives')<25:raise RuntimeError('Megaton needs more skill points')
    if i==2 and not q.expr('player.GetItemCount FusionPulseCharge'):raise RuntimeError('No quest item')
    notices(q)
    face(q,64)
    current(q,i,stealth=True)
    q.pose('head pose 0 1.146 0 4 3 0',
           'hand l grip pose -.17 .934 -.376 -26 31 -28','hand r grip pose .16 .966 -.373 8 38 28')
    q.shot('atom'+str(i))


def choice(q,i):
    current(q,i,stealth=True)
    q.go('MegatonBombRef.Activate player 1')
    time.sleep(.65)
    q.shot('atom-options'+str(i))
    message(q,'Attempt to disarm the bomb.' if i==3 else 'Rig the bomb to explode.',False)


def tower(q):
    if q.expr('GetStage MS11') not in (40,50):raise RuntimeError('No active Megaton quest')
    q.neutral()
    q.go('set GameHour to 17','player.MoveTo MS11DetonatorRef -58 -58 -52')
    time.sleep(5.1)
    q.dismiss()
    face(q,47)
    q.pose('head pose 0 1.14 0 0 -17 0','hand l grip pose -.179 .81 -.363 -16 28 -23',
           'hand r grip pose .15 .86 -.369 13 40 23')
    q.shot('balcony')


def exit_choice(q,i):
    message(q,'Finished - Exit Vault 101',False)
    q.film('exit-'+NAMES[i],3,lambda:q.xr('head to .02 1.135 -.26 -1 -2 0 2410'))
    # Loading removes the projection layer. End this take before the load.
    emerge(q,i)


def daylight(q,i):
    current(q,i,stealth=True)
    q.check('GetStage CG04',200)
    q.pose('input clear','head pose 0 1.145 0 -4 -15 0',
           'hand l grip pose -.175 .876 -.361 -15 22 -17','hand r grip pose .155 .853 -.353 19 29 24')
    def motion():
        q.xr('stick l 0 .61','head to .028 1.158 -.035 3 -7 0 1500',
             'hand l to grip -.104 1.135 -.391 -5 57 -76 1570',
             'hand r to grip .125 .928 -.358 12 26 22 1650')
        time.sleep(1.8)
        q.pose('stick l 0 0','head to 0 1.17 0 -12 2 0 2150',
               'hand l to grip -.145 .97 -.394 -28 36 -52 1780',
               'hand r to grip .156 .877 -.36 -5 29 9 1630',delay=2.15)
        q.xr('hand l to grip -.223 .811 -.342 -4 28 -34 1340',
             'head to 0 1.14 0 6 -3 0 2090')
    try:
        q.film('sun-'+NAMES[i],6,motion)
    finally:
        q.xr('stick l 0 0')
    q.check('GetActiveMenuMode',0)


def decision(q,i):
    if i not in (2,3):raise ValueError('Not a Megaton branch')
    current(q,i,stealth=True)
    q.check('GetStage MS11',15 if i==2 else 10)
    option='Rig the bomb to explode.' if i==2 else 'Attempt to disarm the bomb.'
    def take():
        q.xr('head to 0 1.139 -.055 0 -11 0 1860',
             'hand r to grip .087 .943 -.512 14 35 9 1290',
             'hand l to grip -.148 .874 -.356 -21 22 -29 1540')
        time.sleep(1.47)
        q.go('MegatonBombRef.Activate player 1')
        time.sleep(.48)
        message(q,option,False)
        q.xr('head to -.02 1.117 -.328 1 -9 1 1400')
        time.sleep(1.14)
        message(q,option)
        time.sleep(.61)
        q.check('GetActiveMenuMode',1001)
        q.xr('head to .023 1.143 -.167 0 -5 0 1850')
    q.film('atom-'+NAMES[i],8,take,sound=True)
    stage=q.expr('GetStage MS11')
    if stage not in ((40,50) if i==2 else (30,)):raise RuntimeError(('Power of the Atom',stage))
    q.shot('result'+str(i))
    print('Megaton',NAMES[i],option,stage,flush=True)


def explosion(q):
    current(q,2,stealth=True)
    if q.expr('GetStage MS11') not in (40,50):raise RuntimeError('Wrong quest state')
    q.check('MS11DetonatorRef.GetDisabled',0)
    q.check('MS11DetonatorRef.step',0)
    turn=q.expr('player.GetAngle Z')-55.8
    if abs(turn)>24:raise RuntimeError('Balcony heading out of range')
    q.pose('head pose 0 1.14 0 1 -26 0',
           'hand l grip pose -.19 .843 -.323 -14 29 -34','hand r grip pose .139 .881 -.369 14 28 21')
    def take():
        q.xr('head to -.03 1.125 -.054 1 -18 1 1470',
             'hand r to grip .056 .924 -.544 19 19 7 1340')
        time.sleep(.76)
        q.go('MS11DetonatorRef.Activate player 1')
        q.pose('hand r to grip .11 .989 -.416 8 36 19 1090',delay=1.16)
        for _ in range(6):
            if q.expr('MS11DetonatorRef.step')==2:break
            time.sleep(.22)
        q.check('MS11DetonatorRef.step',2)
        q.pose('hand r to grip .028 .873 -.543 19 27 6 343',delay=.292)
        q.go('MS11DetonatorRef.Activate player 1')
        q.pose(f'head to -.044 1.18 0 {turn:.2f} 2 0 1020',
               'hand r to grip .158 .796 -.283 8 29 34 1090',
               'hand l to grip -.184 .816 -.319 -10 30 -30 1440',delay=1.36)
        q.pose(f'head to .012 1.185 -.069 {turn:.2f} 7 0 3430',delay=3.23)
        q.pose(f'head to .025 1.15 .02 {turn+1.5:.2f} 4 -2 315',
               'hand l to grip -.105 1.081 -.373 -3 58 -51 390',delay=.49)
        q.xr(f'head to -.037 1.182 -.036 {turn:.2f} 9 0 5540',
             'hand l to grip -.227 .792 -.321 -7 26 -26 1930')
    q.film('tenpenny',20,take,sound=True)
    for _ in range(24):
        if q.expr('GetStage MS11')==60:break
        time.sleep(.46)
    q.check('GetStage MS11',60)
    q.check('MegatonDestroyed',1)
    q.shot('aftershock')


def notices(q,limit=22):
    quiet=0
    for _ in range(limit):
        active=q.expr('GetActiveMenuMode')
        if active==0:
            quiet+=1
            if quiet>=5:return
        elif active==1001:
            quiet=0
            message(q,'OK')
        else:raise RuntimeError(('Unexpected menu',active))
        time.sleep(.7)
    q.check('GetActiveMenuMode',0)


def outside(q,i):
    for _ in range(30):
        if q.expr('CG04VaultGearDoorREF.GetOpenState')==1:break
        time.sleep(.54)
    time.sleep(2)
    if q.expr('GetActiveMenuMode')==1009:
        q.go('CloseAllMenus')
        time.sleep(1.25)
    face(q,0)
    q.check('GetActiveMenuMode',0)
    q.check('CG04VaultGearDoorREF.GetOpenState',1)
    cave(q,i)
    exit_choice(q,i)
    # The last broadcast notice can arrive after a long quiet gap on exit.
    # Allow it to settle before starting a take with both hands visible.
    for _ in range(5):
        notices(q)
        time.sleep(1.45)
    daylight(q,i)
    notices(q)
    print('Verified free control, age and Capital exit',NAMES[i],flush=True)


def past_party(q,i):
    q.verify(i,young=True)
    for _ in range(6):
        if q.expr('GetStage CG02')>=12:break
        if q.expr('GetStage CG02')<10:q.go('SetStage CG02 10')
        time.sleep(2.8)
    if q.expr('GetStage CG02')<12:
        q.go('SetStage CG02 12')
        time.sleep(1.85)
    q.go('CloseAllMenus')
    time.sleep(.82)
    q.verify(i,young=True)
    q.vault_teen(i)


def bare(q,i):
    q.neutral()
    q.go('player.SetWeaponOut 0')
    top=q.expr('player.GetEquippedObject 2')
    if top in ('0000431E','000340F2'):
        q.go('player.UnequipItem '+top+' 0 1')
    time.sleep(.87)
    current(q,i,stealth=True)


def graveyard(q):
    bare(q,3)
    q.go('player.MoveTo GoodspringsCemeteryMapMarker 0 45 10')
    time.sleep(4.8)
    q.dismiss()
    q.go('set GameHour to 18.3')
    face(q,5)
    q.pose('head pose 0 1.14 0 0 -7 0','hand l grip pose -.15 .94 -.391 -15 25 -27',
           'hand r grip pose .143 .931 -.395 18 26 33')
    q.shot('graves')


def ambush(q,name='ambush',enemy='000F1C37',distance=195,kick=False):
    current(q,3,stealth=True)
    q.go('player.RestoreAV Health 240')
    q.pose('input clear','head pose 0 1.144 0 0 -9 0',
           'hand l grip pose -.16 .852 -.363 -11 33 -19',
           'hand r grip pose .193 .88 -.383 14 34 25')
    before=q.expr('player.GetAV Health')
    samples=[]
    try:
        actor=q.enemy(enemy,distance,3)
        if kick:
            q.go(actor+'.AddItem 0012D852 1 1',actor+'.EquipItem 0012D852 1 1')
        q.go(actor+'.SetAV Confidence 4',actor+'.SetAV Aggression 2',actor+'.StartCombat player')
        def scene():
            q.xr('head to 0 1.14 -.018 0 -4 0 1500')
            if kick:
                time.sleep(.55)
                q.go(actor+'.playidle VATSH2HAttackPowerLowKick')
            q.xr('head to .015 1.17 .007 -2 5 0 815','hand l to grip -.151 .993 -.405 -17 27 -59 740',
                 'hand r to grip .168 .886 -.343 16 39 39 1010')
            deadline=time.monotonic()+5.8
            while time.monotonic()<deadline:
                hp=q.expr('player.GetAV Health')
                samples.append([time.perf_counter(),hp])
                if hp<before:
                    q.xr('head to .071 1.094 .082 14 13 -14 280',
                         'hand r to grip .193 .829 -.31 14 20 11 310')
                    time.sleep(.36)
                    q.xr('head to .018 1.051 .061 12 -24 -10 960',
                         'hand l to grip -.214 .793 -.269 -15 25 -17 610')
                    break
                time.sleep(.043)
        q.film(name,8,scene,sound=True)
        if not samples or samples[-1][1]>=before:raise RuntimeError('No incoming damage')
        _impact(q,name,before,samples)
    finally:
        q.cleanup_enemy()
        q.go('player.RestoreAV Health 240')


def _impact(q,name,before,samples,dead=None):
    path=q.root/'work/race-showcase/shots'
    first=json.loads((path/(name+'.json')).read_text())['frames'][0]
    epoch=first['sourceQpc']/first['qpcFrequency']
    for sample in samples:sample[0]=round(sample[0]-epoch,3)
    result=dict(before=before,samples=samples,dead=q.expr('player.GetDead') if dead is None else dead)
    print('Incoming',name,result,flush=True)
    (path/(name+'.hit.json')).write_text(json.dumps(result))


def clinic(q):
    current(q,3,stealth=True)
    q.check('GetStage CG04',200)
    q.neutral()
    q.go('player.MoveTo VCG01PlayerStartMarkerREF 0 9 0')
    time.sleep(4.95)
    q.dismiss()
    q.go('DocMitchellREF.MoveTo VCG01DocMarkerFirstPositionREF',
         'DocMitchellREF.SetAngle Z 345','DocMitchellREF.Look player')
    face(q,164)
    q.pose('head pose 0 1.14 0 0 0 0',
           'hand l grip pose -.17 .89 -.39 -8 32 -28',
           'hand r grip pose .154 .924 -.39 9 34 38')
    q.shot('doctor')


def reboot(q):
    current(q,3,stealth=True)
    q.check('GetStage CG04',200)
    q.pose('head pose 0 1.14 0 6 -37 -7','hand l grip pose -.184 .814 -.31 -10 30 -13',
           'hand r grip pose .197 .791 -.343 12 26 18')
    def motion():
        q.pose('head to .027 1.14 -.027 0 0 1 1060',
               'hand l to grip -.144 .926 -.387 -17 26 -35 1250',
               'hand r to grip .144 .905 -.384 9 25 21 970',delay=1.56)
        q.pose('head to 0 1.14 .028 -5 -20 -2 1200',
               'hand r to grip .146 1.028 -.359 18 36 29 1300',
               'hand l to grip -.134 .966 -.352 -12 31 -42 1230',delay=1.39)
        q.xr('head to -.01 1.14 0 3 4 1 1200',
             'hand r to grip .199 .823 -.294 8 25 12 1400')
    q.film('reboot',5,motion)
    q.go('DocMitchellREF.StopLook')



def strip(q,yaw=54,pitch=33):
    current(q,1,stealth=True)
    face(q,yaw)
    q.pose('input clear','head pose 0 1.143 0 -10 -12 0',
           'hand l grip pose -.174 .946 -.365 -15 36 -31',
           'hand r grip pose .134 .915 -.389 9 32 29')
    def motion():
        q.pose('stick l 0 .67','head to .027 1.157 -.052 4 6 0 1820',
               'hand l to grip -.209 .806 -.301 -14 27 -21 1380',
               'hand r to grip .129 1.04 -.409 12 44 47 1880',delay=1.58)
        q.pose('stick l 0 0',f'head to -.048 1.184 -.014 0 {pitch} -3 2020',
               'hand r to grip .169 1.119 -.414 15 43 39 1520',delay=2)
        q.xr(f'head to .018 1.197 -.046 -6 {pitch+5} -1 2110',
             'hand r to grip .189 .866 -.308 -1 20 26 1830')
    try:
        q.film('strip',6,motion)
    finally:
        q.xr('stick l 0 0')
    q.check('GetActiveMenuMode',0)


CHIP = 'VPlatinumChip'
DIALOG = 'DialogMenu/NOGLOW_BRANCH/'
TOPIC = DIALOG+'DM_TopicList/DM_Topic:'


def penthouse(q):
    current(q,1,stealth=True)
    q.check('VStoryEventChipTurnedIn',0)
    if not q.expr('player.GetItemCount '+CHIP):
        q.go('player.AddItem '+CHIP+' 1 1')
        time.sleep(1.58)
    q.check('player.GetItemCount '+CHIP,1)
    q.check('VStoryChipOwner',1)
    q.neutral()
    q.go('player.MoveTo VHouseEndGameMarker')
    time.sleep(5.15)
    q.dismiss()
    face(q,134)
    q.pose('head pose 0 1.14 0 0 6 0','hand l grip pose -.17 .94 -.365 -14 26 -20',
           'hand r grip pose .167 .917 -.388 16 34 29')
    q.shot('house')


def fall(q,distance=157,name='fall',seconds=6):
    current(q,1,stealth=True)
    q.pistol()
    q.pose('head pose 0 1.16 0 0 -62 0','hand r grip pose .144 .824 -.337 6 50 13',
           'hand l grip pose -.102 .78 -.317 -13 27 -35')
    hp=q.expr('player.GetAV Health')
    if hp>35:
        q.go('player.DamageAV Health '+str(int(hp-35)))
        time.sleep(.45)
    before=q.expr('player.GetAV Health')
    if not 0<before<=36:raise RuntimeError('Encounter health')
    samples=[]
    dead=False
    try:
        yaw=q.expr('player.GetAngle Z')
        theta=math.radians(yaw)
        def scene():
            nonlocal dead
            samples.append([time.perf_counter(),q.expr('player.GetAV Health')])
            time.sleep(.39)
            enemy=q.expr('player.PlaceAtMe 0001CF9A 1 700 2')
            if not isinstance(enemy,str) or not enemy.startswith('FF'):raise RuntimeError(enemy)
            q.go('PlayerRef.AuxVarSetRef "*_FCQARaceTarget" '+enemy,
                 f'{enemy}.MoveTo player {round(math.sin(theta)*distance)} {round(math.cos(theta)*distance)} 5')
            q.xr('head to .005 1.165 -.006 -1 10 0 720',
                 'hand r to grip .156 1.015 -.446 5 52 5 920')
            q.go(f'{enemy}.SetAngle Z {(yaw+180)%360}',enemy+'.StartCombat player')
            deadline=samples[0][0]+seconds-.23
            while time.perf_counter()<deadline:
                now=time.perf_counter()
                h=q.expr('player.GetAV Health')
                samples.append([now,h])
                if h<=0:
                    dead=bool(q.expr('player.GetDead'))
                    q.xr('head to .051 1.062 .037 12 -9 -14 480',
                         'hand r to grip .202 .749 -.311 7 38 17 490')
                    break
                if now-samples[0][0]>1.65 and len(samples)>1 and samples[-2][0]-samples[0][0]<=1.65:
                    q.xr('head to .027 1.178 .062 2 14 4 1570',
                         'hand l to grip -.141 1.084 -.354 -8 63 -61 810')
                time.sleep(.022)
        q.film(name,seconds,scene,sound=True)
        _impact(q,name,before,samples,dead)
        if not dead or not samples[0][1]>0>=samples[-1][1]:raise RuntimeError('Impact landed outside the take')
    finally:
        q.cleanup_enemy()



def audience(q):
    current(q,1,stealth=True)
    q.check('VStoryChipOwner',1)
    q.check('player.GetItemCount VPlatinumChip',1)
    q.check('VStoryEventChipTurnedIn',0)
    q.light('000448AD',164)
    q.pose('input clear','head pose 0 1.15 0 13 -13 -1',
           'hand l grip pose -.157 .954 -.378 -16 41 -32',
           'hand r grip pose .161 .902 -.346 12 27 36')
    def scene():
        q.pose('head to -.03 1.15 -.034 -4 9 0 2140','stick l 0 .54',
               'hand l to grip -.213 .772 -.29 -3 26 -24 1620',
               'hand r to grip .126 1.012 -.408 23 44 39 2030',delay=1.24)
        q.pose('stick l 0 0',delay=1.65)
        q.xr('head to .036 1.152 -.059 -6 12 0 1840',
             'hand r to grip .219 .818 -.349 10 28 25 1630')
        q.go('Lucky38MrHouseREF.Activate player 1')
    try:
        q.film('penthouse',5,scene)
    finally:
        q.xr('stick l 0 0')
    q.check('GetActiveMenuMode',1009)



def portraits(q):
    """Keep one Gene Projector open and use the simulated stick for each row."""
    q.origin(True)
    q.projection('vault-pick',3)
    for index in (2,1):
        q.page(1)
        q.verify(index+1,menu=True)
        def move():
            q.move_row(3 if index==2 else 1)
            q.confirm_row(index)
            q.xr('head to -.068 1.052 -.813 0 -4 0 4400')
        q.film('vault-'+NAMES[index],6,move)
        q.shot('newborn'+str(index))


def childhood(q,i,opened=False):
    """Keep each hero in a single play session from selection to Escape."""
    if not opened:
        q.origin(True)
        q.projection('vault-'+('pick' if i==3 else NAMES[i]),i)
    q.verify(i,menu=True)
    q.vault_toddler(i)
    q.childhood('toy-'+NAMES[i],i)
    q.vault_birthday(i)
    birthday(q,i)
    school(q,i)
    inspect(q,i,'exam')
    escape(q,i)
    door(q,i)
    outside(q,i)


def east(q,i):
    if i not in (2,3):raise ValueError(i)
    charge(q,i)
    decision(q,i)
    q.pose('btn a press 125',delay=1.8)
    notices(q)
    if i==2:
        tower(q)
        explosion(q)
        smoke(q)



def deliver(q):
    # First meeting in the penthouse with the recovered chip already on hand.
    # Wait for the spoken request and check the highlighted reply in both eyes.
    q.check('GetActiveMenuMode',1009)
    q.check('GetUIString "'+DIALOG+'DM_SpeakerNameLabel/string"','Mr. House')
    q.check('GetUIString "'+DIALOG+'DM_SpeakerText/string"', "Well, enough. Let's have the Chip, then.")
    q.check('GetUIFloat "'+DIALOG+'DM_TopicList/visible"',1)
    def state():
        return [q.expr(what) for what in ('player.GetItemCount VPlatinumChip',
                'VStoryChipOwner','VStoryEventChipTurnedIn','player.GetItemCount 0000000F')]
    old=state()
    if old[:3]!=[1,1,0]:raise RuntimeError(('Wrong chip owner',old))
    q.pose('input clear','head pose .021 1.138 -.061 -26 -3 -1')
    def scene():
        q.pose('head to .235 1.098 -.306 -36 -10 0 1730',delay=2.23)
        q.pose('btn a press 155',delay=.38)
        q.xr('head to .011 1.16 -.037 -12 10 1 2120')
    q.film('delivery',8,scene,sound=True)
    for _ in range(45):
        if q.expr('VStoryEventChipTurnedIn')==1:break
        time.sleep(.46)
    new=state()
    print('Chip, owner, delivered and caps',old,new,flush=True)
    destination=q.root/'work/race-showcase/shots/delivery.chip.json'
    destination.write_text(json.dumps({'before':old,'after':new}))
    if new[:3]!=[0,2,1]:raise RuntimeError(('Delivery incomplete',old,new))
    q.shot('signed')



def paid(q):
    current(q,1,stealth=True)
    q.check('VStoryEventChipTurnedIn',1)
    q.check('VStoryChipOwner',2)
    q.check('player.GetItemCount 0000000F',1000)
    q.pose('head pose 0 1.14 0 -4 -31 -3','hand l grip pose -.158 .916 -.359 -25 35 -44',
           'hand r grip pose .125 .982 -.412 17 47 43')
    def lift():
        q.pose('head to .031 1.16 -.013 5 1 1 2140','hand l to grip -.209 .792 -.321 -13 19 -28 1470',
               'hand r to grip .175 .897 -.366 6 27 15 1710',delay=1.8)
        q.xr('head to -.016 1.19 -.069 -5 9 0 2130','hand r to grip .216 .75 -.299 9 27 16 1710')
    q.film('paid',4,lift)
    q.off()







