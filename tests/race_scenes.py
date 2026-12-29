"""Game-thread menu actions and tracked controller beats for the private race test."""
import re
import json
import math
import time
import runpy
from pathlib import Path

MENU = 'RaceSexMenu/NOGLOW_BRANCH/RSM_Background'
ESP = 'FCPlayableRaces.esp'
PAYLOAD = runpy.run_path(str(Path(__file__).resolve().parents[1]/'tools/race_payload.py'))
LOOKS = PAYLOAD['LOOKS']
NAMES = ('Caucasian', *(name for _,name in LOOKS))
ORDER = sorted((*NAMES,'African American','Asian','Hispanic'))
TILES = tuple(63+len(ORDER)-ORDER.index(n) for n in NAMES)
AV = ('Strength','Perception','Endurance','Charisma','Intelligence','DamageThreshold','RadResist')

def family(i):
    return PAYLOAD['FAMILIES'][i-1]+1 if i else 0

def perk(i):
    return 4 if i and LOOKS[i-1][0] in PAYLOAD['NIGHTKIN'] else family(i)

def local_form(i,young=False):
    return f"{PAYLOAD['race_id'](i-1,young):06X}"


def same(got,want):
    """Bone scales come back with float rounding once a body has been resized."""
    if isinstance(got,(int,float)) and isinstance(want,(int,float)):return abs(got-want)<5e-5
    return got==want


class Scene:
    encoder='libx264'
    def __init__(self,root,session,pid,ttr,xr,state,expr,core,take,await_play):
        self.root,self.session,self.pid=root,session,pid
        self.ttr,self.xr,self.state,self.expr,self.core,self.take,self.await_play=ttr,xr,state,expr,core,take,await_play

    def go(self,*lines):
        for line in lines:
            hour=re.fullmatch(r'set gamehour to ([\d.]+)',line.strip().lower())
            if hour:self.clock(float(hour[1]))
            else:self.ttr(line)

    def clock(self,hour):
        """Forward only, two hours at a time. Going back a day in one jump overflows the game's
        task queue and it dies at 00877C6D. A player's clock never runs backwards."""
        left=(hour-self.expr('GetCurrentTime'))%24
        if left>23.7:return
        while left>2:
            left-=2
            self.ttr(f'set GameHour to {(hour-left)%24:.3f}')
            time.sleep(1.2)
        self.ttr(f'set GameHour to {hour%24:.3f}')

    def pose(self,*lines,delay=.3):
        self.xr(*lines)
        time.sleep(delay)

    def held(self,ms,frames=5):
        """A press the game can see: at least `frames` rendered frames long."""
        a=self.state()
        time.sleep(.5)
        z=self.state()
        drawn=z['frame']-a['frame']
        if drawn<1:raise RuntimeError('The game is not drawing')
        return max(ms,round(frames*(z['uptimeMs']-a['uptimeMs'])/drawn))

    def neutral(self):
        self.pose('input clear','head pose 0 1.14 0 0 0 0',
                  'hand l grip pose -.22 .77 -.24 0 30 0','hand r grip pose .22 .77 -.24 0 30 0')

    def story(self,method,*args):
        import runpy
        scenes=runpy.run_path(str(self.root/'tests/courier_scenes.py'))
        if method.startswith('_'):raise ValueError(method)
        scenes[method](self,*args)

    def reset_fixture(self):
        if self.session.resolve()!=self.root.resolve()/'work/private-playtest':
            raise ValueError('Fixture reload only in the private simulator')
        self.neutral()
        self.go('load FC_Stocked')
        self.await_play()
        self.go('CloseAllMenus','player.SetWeaponOut 0')
        time.sleep(1.5)
        self.verify(0)

    def roads(self,*args):
        from waste_reference import submission_sweep
        submission_sweep(self,*args)

    def release(self,*args):
        checks=runpy.run_path(str(self.root/'tests/race_release.py'))
        checks['run'](self,*args)

    def charger(self,*args):
        checks=runpy.run_path(str(self.root/'tests/robot_repair.py'))
        checks['run'](self,*args)

    def picture(self,method,*args):
        # Reloaded each time, so a live session can reshoot an edited scene.
        scenes=runpy.run_path(str(self.root/'tests/picture_scenes.py'))
        if method.startswith('_'):raise ValueError(method)
        scenes[method](self,*args)

    def audit(self,method,*args):
        runpy.run_path(str(self.root/'tests/installer_cases.py'))['run'](self,method,*args)

    def fawkes(self,*args):
        runpy.run_path(str(self.root/'tests/fawkes_ride.py'))['run'](self,*args)

    def shot(self,name):
        self.take('races-'+name)

    def charger_photo(self,name):
        """One full composed right eye. No diagnostic mirror or saved video."""
        import subprocess,sys
        if self.session.resolve()!=self.root.resolve()/'work/private-playtest' or name not in (
                'Ready','Empty','Hand','Transfer','Repair'):
            raise ValueError(name)
        clip=self.session/'charger-eye.mp4'
        info=clip.with_suffix('.json')
        self.xr('video on')
        try:
            subprocess.run([sys.executable,str(self.root/'tests/record-eyes.py'),'--eye','right',
                            '--fps','12','--pid',str(self.pid),'--out',str(clip),'--seconds','1'],
                           check=True,timeout=20,stdout=subprocess.DEVNULL)
            meta=json.loads(info.read_text())
            if (meta['eye']!='right' or meta['pid']!=self.pid or meta['ffmpegExit'] or
                    meta['source']!='private simulator final composited stereo' or
                    len({f['sourceFrame'] for f in meta['frames']})<10):
                raise RuntimeError('Incomplete final right eye')
            output=self.root/'outputs'/('FC-Charger-'+name+'.jpg')
            subprocess.run(['ffmpeg','-v','error','-y','-ss','0.50','-i',str(clip),'-frames:v','1',
                            '-q:v','1',str(output)],check=True,timeout=12)
        finally:
            self.xr('video off')
            clip.unlink(missing_ok=True)
            info.unlink(missing_ok=True)
    def check(self,query,want):
        got=self.expr(query)
        if not same(got,want):raise RuntimeError((query,got,want))

    def read(self,*queries):
        if hasattr(self.expr,'batch'):return self.expr.batch(*queries)
        return [self.expr(q) for q in queries]

    def expect(self,checks):
        for (query,want),got in zip(checks.items(),self.read(*checks),strict=True):
            if not same(got,want):raise RuntimeError((query,got,want))

    def dismiss(self):
        # Level-one stock fixture queues several radio discovery notices
        # after its first outdoor cell change. Never dismiss during a take.
        for _ in range(12):
            if self.expr('GetActiveMenuMode')!=1001:break
            self.pose(f'btn a press {self.held(125)}',delay=.77)
        self.check('GetActiveMenuMode',0)

    def click(self,name):
        self.check(f'ClickMenuButton "{MENU}/{name}" 1',1)
        time.sleep(.28)

    def page(self,n):
        self.check('GetActiveMenuMode',1036)
        self.check('GetUIFloat "RaceSexMenu/user0"',n)

    def choose(self,label,near):
        # Hair and sex can change the number of peers in the native list.
        for offset in [0,*[sign*x for x in range(1,23) for sign in (-1,1)]]:
            row=f'RSM_list_item:{near+offset}'
            if self.expr(f'GetUIString "{MENU}/{row}/string"')==label:
                self.click(row)
                return
        raise RuntimeError('No native row for '+label)

    def newcomer(self):
        """A race is chosen once. Take the mark off, as if this character had not chosen yet."""
        self.go('player.AuxVarErase "_FCRaceChosen"')

    def enter(self,gene=False,female=None):
        self.neutral()
        self.newcomer()
        self.go('TTW_ShowGeneProjector' if gene else 'ShowRaceMenu')
        time.sleep(1.55)
        self.page(0)
        if female is not None:
            self.choose('Female' if female else 'Male',64+len(ORDER)+int(not female))
            self.check('player.GetIsSex Female',int(female))
        self.click('RSM_next_button')
        self.page(1)

    def select(self,i):
        self.choose(NAMES[i],TILES[i])
        self.verify(i,menu=True)

    def verify(self,i,young=False,menu=False):
        expected=self.expr(f'GetFormFromMod "{ESP}" "{local_form(i,young)}"') if i else '00000019'
        if not isinstance(expected,str) or int(expected,16)==0:raise RuntimeError('Missing race')
        checks={'player.GetRace':expected}
        if menu:
            checks.update({'GetUIFloat "RaceSexMenu/_fcPreview"':family(i),
                           'GetUIFloat "RaceSexMenu/_fcLook"':i,
                           'GetUIFloat "RaceSexMenu/_fcPerk"':perk(i),
                           'player.GetNifScale "Bip01 Neck1" 1':1})
        else:
            checks['player.IsChild']=int(young)
            for k in range(1,5):
                checks[f'player.HasPerk (GetFormFromMod "{ESP}" "{0x84f+k:06X}")']=int(k==perk(i))
        self.expect(checks)
        print('Preview' if menu else 'Equipped',NAMES[i],expected,flush=True)

    def accept(self,i,page=1):
        for n in range(page+1,5):
            self.click('RSM_next_button')
            if n<4:self.page(n)
        self.check('GetActiveMenuMode',1001)
        hold=self.held(115)
        self.pose('stick l 0 -1',delay=max(.17,hold/1000))
        self.pose('stick l 0 0',delay=max(.3,hold/1000))
        self.pose(f'btn a press {hold}',delay=1.6+hold/1000)
        self.check('GetActiveMenuMode',0)
        self.verify(i)

    def change(self,i,gene=False,female=None):
        self.enter(gene,female)
        self.select(i)
        self.accept(i)

    def keep(self,i,gene=False):
        """A face changer later in the game. It opens the same menu, without the race page."""
        self.verify(i)
        self.check('player.AuxVarGetFlt "_FCRaceChosen"',1)
        self.neutral()
        self.go('TTW_ShowGeneProjector' if gene else 'ShowRaceMenu')
        time.sleep(1.55)
        for page,button in ((0,'next'),(2,'back'),(0,'next')):
            self.page(page)
            self.click(f'RSM_{button}_button')
            time.sleep(.4)
        for page in (2,3):
            self.page(page)
            if family(i)>1:
                self.check('GetUIFloat "RaceSexMenu/_fcCycle"',0)
                self.pose('stick r 1 0',delay=.18)
                self.pose('stick r 0 0',delay=.27)
            self.verify(i,menu=True)
            if page==2:self.click('RSM_next_button')
        self.accept(i,page=3)
        print('Race kept in the later menu',NAMES[i],flush=True)

    def stats(self):
        return self.read(*('player.GetAV '+av for av in AV))

    def effect(self,i,dose=8):
        self.verify(i)
        # Controlled FC_Stocked values. Each point of Endurance also
        # contributes two points to the game's RadResist actor value.
        expected=((5,5,5,5,5,0,8),(5,4,6,5,5,0,110),(7,5,5,5,3,0,108),(5,5,5,3,5,12,108))[family(i)]
        if perk(i)==4:
            expected=(6,5,5,5,3,0,108)
            self.check('player.GetAV Sneak',25)
        actual=self.stats()
        if tuple(actual)!=expected:raise RuntimeError(('Actor values',NAMES[i],actual,expected))
        self.check('player.GetEquipped PipBoyGlove',int(family(i)<2 and i!=4))
        self.check('player.GetNifScale "Bip01 Neck1" 1',.001)
        if i:
            self.go('player.DamageAV Health 16')
            time.sleep(.5)
            before=self.expr('player.GetAV Health')
            old=self.expr('player.GetAV RadiationRads')
            self.go(f'player.ModAV RadiationRads {dose}')
            time.sleep(.65)
            self.check('player.GetAV RadiationRads',old)
            gain=self.expr('player.GetAV Health')-before
            if abs(gain-(dose/2 if family(i)==1 else 0))>.03:raise RuntimeError(('Radiation recovery',gain))
            self.go('player.RestoreAV Health 200')
        print('Verified actor values, dose and equipment',NAMES[i],actual,flush=True)

    def cycle(self,i,direction=1,page=1,confirm=False):
        self.pose(f'stick r {direction} 0',delay=.18)
        self.pose('stick r 0 0',delay=.27)
        self.page(page)
        self.verify(i,menu=True)
        if confirm:
            if page!=1:raise ValueError('Confirm only a race row')
            offset=len(ORDER)-1-ORDER.index(NAMES[i])
            self.check('GetActiveUIComponentName','RSM_list_item'+(f':{offset}' if offset else ''))
            self.confirm_row(i)

    def roster(self,gene=False,female=False):
        """Test every actual row, family wrap and fixed-page cycle with tracked input."""
        self.enter(gene,female)
        self.check('GetUIFloat "RaceSexMenu/_fcCycle"',1)
        for row in ORDER[1:]:
            self.move_row()
            if row in NAMES:
                i=NAMES.index(row)
                self.confirm_row(i)
                self.check('player.GetIsSex Female',int(female))
        for start in (1,2,3):
            group=[i for i in range(1,len(NAMES)) if family(i)==start]
            self.select(start)
            for i in group[1:]+group[:1]:
                self.cycle(i,confirm=True)
            self.cycle(group[-1],-1,confirm=True)
            if start>1:
                for page,i in ((2,start),(3,group[1])):
                    self.click('RSM_next_button')
                    self.check('GetUIFloat "RaceSexMenu/_fcFixed"',1)
                    self.cycle(i,page=page)
                for page in (2,1):
                    self.click('RSM_back_button')
                    self.page(page)
            for k in range(4):
                self.check(f'player.HasPerk (GetFormFromMod "{ESP}" "{0x850+k:06X}")',0)
        self.select(0)
        self.accept(0)
        self.effect(0)
        print('All race rows, wrap and appearance pages passed',gene,female,flush=True)

    def matrix(self):
        """Both native editors, two sexes, all choices, with stock restoration."""
        self.effect(0)
        for gene in (False,True):
            for female in (False,True):
                name=('gene' if gene else 'reflectron')+('-f' if female else '-m')
                self.enter(gene,female)
                self.move_row(ORDER.index(NAMES[3]))
                for i in (3,2,1):
                    if i!=3:self.move_row(ORDER.index(NAMES[i])-ORDER.index(NAMES[i+1]))
                    self.confirm_row(i)
                    self.check('player.GetIsSex Female',int(female))
                    self.pose('head pose -.055 1.05 -.86 0 -4 0')
                    self.shot(name+str(i))
                    self.neutral()
                # Native list activation must still work after backing up
                # from either locked page. A preview never grants a perk.
                self.select(3)
                for page in (2,3):
                    self.click('RSM_next_button')
                    self.page(page)
                    self.check('GetUIFloat "RaceSexMenu/_fcFixed"',1)
                    if not female:
                        self.pose('head pose -.055 1.05 -.84 0 -4 0')
                        self.shot(name+'-limit'+str(page))
                        self.neutral()
                    self.pose(f'btn a press {self.held(120)}')
                    self.page(page)
                for page in (2,1):
                    self.click('RSM_back_button')
                    self.page(page)
                for i in (3,2,1,0):
                    self.select(i)
                    self.accept(i)
                    self.check('player.GetIsSex Female',int(female))
                    self.effect(i)
                    if not gene and i:self.view(name+'-body'+str(i))
                    if i:
                        self.enter(gene)
                        self.verify(i,menu=True)
                        if not female:
                            self.pose('head pose -.055 1.05 -.86 0 -4 0')
                            self.shot(name+'-again'+str(i))
                            self.neutral()
                self.open_device()
                import field_parity
                field_parity.tap_pipboy(self.xr)
                self.check('GetActiveMenuMode',0)
                print('Editor and return to Pip-Boy passed',name,flush=True)
        for wrist in (False,True):
            self.gear(0,wrist)
            self.shot('wrist' if wrist else 'full')
            self.gear_close(wrist)
            self.keep(0,gene=wrist)
        print('Both editors, both sexes, all species and both Gear pages verified',flush=True)

    def device(self,button):
        self.go('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(button)+')')
        time.sleep(.42)

    def gear_page(self):
        page=self.state('wrist-settings-state.json')
        if page.get('pid')!=self.pid or page.get('title')!='FILTHY / GEAR':
            raise RuntimeError(('No live Gear page',str(page)[:200]))
        if 'Player race' in page['labels']:raise RuntimeError('Gear offers to change the race')
        return page

    def body_row(self,page,i):
        """What Gear offers this body, or its first row for a human or a ghoul."""
        rows=[page['labels'].index(label) if label in page['labels'] else None for label in ('Mutant kit','Robot repair')]
        if [row is not None for row in rows]!=[family(i)==2,family(i)==3]:
            raise RuntimeError(('Gear does not fit the body',NAMES[i],page['labels']))
        return next((row for row in rows if row is not None),0)

    def open_device(self):
        # The device can restore any previously active native tab, including
        # Data after a switch from FILTHY. Never mistake a closed device for
        # success. Wait for the opening animation before inspecting the tab.
        self.check('GetActiveMenuMode',0)
        self.go('TogglePipBoy 1002')
        time.sleep(1.15)
        for _ in range(6):
            active=self.expr('GetActiveMenuMode')
            if active in (1002,1003,1023):
                print('Pip-Boy native page',int(active),flush=True)
                return
            if active:break
            time.sleep(.17)
        raise RuntimeError(('Pip-Boy did not open',active))

    def gear(self,i,wrist=True):
        import field_parity
        self.neutral()
        self.check('GetActiveMenuMode',0)
        if wrist:
            field_parity.raise_wrist(self.xr)
        else:
            self.open_device()
        self.quick_to_gear(i,wrist)

    def quick_to_gear(self,i,wrist):
        import field_parity
        field_parity.enter_quick(self.xr,self.state,self.pid,wrist)
        if wrist:
            self.pose('head to 0 1.11 0 5 -26 0 950',
                      'hand l to grip .145 1.035 -.455 -137.95 19.6 -167.1 1050',
                      'hand r to grip .32 .72 -.24 5 36 9 950',delay=1.4)
        self.device(7153)
        page=self.gear_page()
        if bool(page['onArm'])!=wrist:raise RuntimeError(('Gear on the wrong device',page['onArm']))
        row=self.body_row(page,i)
        for _ in range(row//7):self.device(7118)
        page=self.gear_page()
        if page['selected']//7!=row//7:raise RuntimeError(('Wrong page',page))

    def kit(self,claimed=False):
        page=self.gear_page()
        row=page['labels'].index('Mutant kit')
        if page['selected']//7!=row//7 or page['values'][row]!=('CLAIMED' if claimed else 'TAKE'):
            raise RuntimeError(('Kit row',page))
        self.device((7120,7121,7122,7123,7124,7145,7146)[row%7])
        for i in (0,3,6):
            self.check(f'player.GetItemCount (GetFormFromMod "{ESP}" "000A0{i}")',1)
        self.check('player.AuxVarGetFlt "_FCMutantKit"',1)
        page=self.gear_page()
        if page['values'][row]!='CLAIMED':raise RuntimeError('Kit label did not update')

    def fitted(self,i,layer):
        """Verify the player's loaded mesh, and the unmodified shared item."""
        if family(i)!=2 or layer not in ('Body',*PAYLOAD['COATS']):raise ValueError((i,layer))
        style=LOOKS[i-1][0]
        self.check(f'ModelHasBlock player "FCM{style}{layer}"',1)
        for other in ('Body',*PAYLOAD['COATS']):
            if other!=layer:self.check(f'ModelHasBlock player "FCM{style}{other}"',0)
        if layer!='Body':
            self.check('player.GetEquipped FCMutant'+layer,1)
            for sex in (0,1):
                value=self.expr(f'GetBipedModelPath {sex} FCMutant{layer}')
                if str(value).lower()!=f'filthycasual\\races\\supermutant{layer.lower()}.nif':
                    raise RuntimeError(('Leaked armor path',sex,value))

    def loot(self,base,expected):
        if self.session.resolve()!=self.root.resolve()/'work/private-playtest':
            raise RuntimeError('Private simulation only')
        actor=self.expr(f'player.PlaceAtMe {base} 1 375 0')
        if not isinstance(actor,str) or not actor.startswith('FF'):raise RuntimeError('Unexpected actor '+str(actor))
        var='*_FCQARaceSalvage'
        ref=f'(player.AuxVarGetRef "{var}")'
        try:
            self.go(f'player.AuxVarSetRef "{var}" {actor}')
            self.check(f'player.AuxVarGetRef "{var}"',actor)
            self.go(actor+'.Kill player')
            time.sleep(1.4)
            self.check(ref+'.GetDead',1)
            # Death animation finishes after GetDead flips true.
            if expected:
                for _ in range(25):
                    if self.expr(ref+'.AuxVarGetFlt "_FCMutantLoot"'):break
                    time.sleep(.16)
            else:time.sleep(3)
            self.check(ref+'.AuxVarGetFlt "_FCMutantLoot"',int(bool(expected)))
            counts=[self.expr(ref+f'.GetItemCount (GetFormFromMod "{ESP}" "000A0{i}")') for i in range(9)]
            if sum(counts)!=int(bool(expected)) or (expected and counts.index(1) not in expected):
                raise RuntimeError(('Unexpected loot',base,counts,expected))
            print('Verified new corpse',base,counts,flush=True)
        finally:
            self.go(actor+'.Disable',f'player.AuxVarErase "{var}"')

    def gear_close(self,wrist=True):
        if not wrist:
            import field_parity
            field_parity.tap_pipboy(self.xr)
        self.neutral()
        time.sleep(1.6)

    def origin(self,vault):
        self.neutral()
        self.verify(0)
        quest='CG00' if vault else 'VCG01'
        self.check('GetStage '+quest,0)
        self.go('player.MoveTo '+('06039562' if vault else '00103E6B'))
        time.sleep(4.2)
        self.go('player.SetAngle Z 180')
        time.sleep(.8)
        self.dismiss()
        self.newcomer()
        self.go('SetStage CG00 60' if vault else 'SetStage VCG01 36')
        time.sleep(2.5)
        self.page(0)
        if self.expr('GetStage '+quest) not in ((60,65) if vault else (36,40)):
            raise RuntimeError('Unexpected quest phase at race selection')
        self.click('RSM_next_button')
        self.page(1)

    def projection(self,name,i=3,sound=False):
        self.page(1)
        self.verify(0,menu=True)
        steps=ORDER.index(NAMES[i])
        self.move_row(max(0,steps-3))
        self.pose('head pose -.06 1.06 -.46 0 -3 0')
        def motion():
            self.xr('head to -.076 1.052 -.79 0 -4 0 1850')
            time.sleep(.3)
            self.move_row(min(3,steps))
            self.confirm_row(i)
            self.xr('head to -.055 1.058 -.755 0 -4 0 3370')
        self.film(name,6,motion,sound=sound)

    def kit_film(self,name,i=2):
        """Keep stock to add-on handoff and the first claim in the same take."""
        self.neutral()
        self.verify(i)
        self.open_device()
        self.pose('head pose 0 1.11 -.068 0 -7 0')
        def motion():
            start=time.monotonic()
            self.pose('head to -.023 1.088 -.274 0 -8 0 1720',delay=.77)
            self.quick_to_gear(i,False)
            self.pose('head to -.028 1.082 -.448 0 -6 0 1640',delay=1.74)
            print('Kit ready',time.monotonic()-start,flush=True)
            self.kit()
            print('Kit taken',time.monotonic()-start,flush=True)
            self.pose('head to -.048 1.09 -.38 0 -7 0 1480',delay=1.68)
            self.gear_close(False)
        self.film(name,16,motion)
        self.check('GetActiveMenuMode',0)

    def lineup(self,i):
        """Select real rows and mark stable passed frames for the contact sheet."""
        self.page(1)
        if i not in (1,2,3):raise ValueError(i)
        group=[j for j in range(1,len(NAMES)) if family(j)==i]
        active=self.expr('GetActiveUIComponentName')
        if not str(active).startswith('RSM_list_item'):raise RuntimeError(active)
        offset=int(active.split(':')[1]) if ':' in active else 0
        self.move_row(offset-(len(ORDER)-1-ORDER.index(NAMES[i])))
        self.confirm_row(i)
        self.pose('head pose -.115 1.05 -.942 0 -4 0')
        timing=[]
        def mark(j):
            offset=len(ORDER)-1-ORDER.index(NAMES[j])
            self.check('GetActiveUIComponentName','RSM_list_item'+(f':{offset}' if offset else ''))
            timing.append((j,time.perf_counter()))
        def motion():
            time.sleep(1.)
            mark(i)
            for target in group[1:]:
                time.sleep(.55)
                self.cycle(target)
                mark(target)
        self.film('looks-'+str(i),4*len(group)+1,motion)
        path=self.root/'work/race-showcase/shots'/f'looks-{i}.json'
        data=json.loads(path.read_text())
        marks={}
        for j,stamp in timing:
            frame=min(data['frames'],key=lambda f:abs(f['sourceQpc']/f['qpcFrequency']-stamp))
            if abs(frame['sourceQpc']/frame['qpcFrequency']-stamp)>.15:
                raise RuntimeError(('No current composed eye for',NAMES[j]))
            marks[NAMES[j]]=frame['sourceQpc']
        path.with_suffix('.rows.json').write_text(json.dumps(marks))

    def face_presets(self,i=4,first=2,name='glowing-faces',record=True):
        """Drive the original head slider through its real selectable range."""
        self.page(2)
        self.verify(i,menu=True)
        path=MENU+'/RSM_slider_option:1/'
        self.check('GetUIFloat "RaceSexMenu/_fcFixed"',0)
        self.check(f'GetUIFloat "{path}user1"',first)
        self.check(f'GetUIFloat "{path}user3"',10)
        def motion():
            time.sleep(1.2)
            for step in range(first,10):
                self.pose('stick r 1 0',delay=.138)
                self.pose('stick r 0 0',delay=.79)
                if not record:
                    self.check(f'GetUIFloat "{path}user1"',step+1)
                    if step in (4,9):self.shot(name+'-'+str(step+1))
            self.check(f'GetUIFloat "{path}user1"',10)
            self.verify(i,menu=True)
            self.click('RSM_next_button')
            self.page(3)
        if record:self.film(name,16,motion)
        else:motion()

    def vault_toddler(self,i):
        self.neutral()
        self.accept(i)
        self.check('GetStage CG00',65)
        self.go('SetStage CG00 100')
        time.sleep(5.5)
        self.nursery(i)

    def nursery(self,i):
        for _ in range(36):
            if self.expr('player.GetScale')==.6:break
            time.sleep(.32)
        self.check('player.GetScale',.6)
        # During CG01 TTW scales the original race, before the birthday's
        # AgeRace. IsChild can already be true on a scaled character.
        self.check('player.GetRace',self.expr(f'GetFormFromMod "{ESP}" "{local_form(i)}"'))
        self.check(f'player.HasPerk (GetFormFromMod "{ESP}" "{0x84f+perk(i):06X}")',1)
        print('Nursery',NAMES[i],'IsChild',self.expr('player.IsChild'),flush=True)
        for actor in ('CG01DadREF','CG02DadREF','CG03DadRef','MQDadRef'):
            self.check(actor+'.GetRace','000042C3')
        for _ in range(33):
            if self.expr('GetStage CG01')>=10:break
            time.sleep(.8)
        else:raise RuntimeError('Vault 101 nursery failed to start')
        self.go('player.MoveTo CG01DadRef 0 -94 0')
        self.pose('head pose 0 1.14 0 0 17 0',delay=1.7)
        self.shot('dad'+str(i))
        for _ in range(62):
            if self.expr('GetStage CG01')>=20:break
            time.sleep(.8)
        else:raise RuntimeError('Dad is still talking')
        self.go('player.MoveTo 0602EA49 -55 -63 0')
        self.pose('head pose 0 1.14 0 -35 -28 0',
                  'hand l grip pose -.17 .91 -.37 -26 23 -20','hand r grip pose .09 .925 -.42 -10 30 12',delay=2.5)
        self.light('000448AD',142)
        self.shot('crib'+str(i))

    def vault_birthday(self,i):
        self.off()
        self.neutral()
        self.check('GetStage CG01',20)
        self.go('SetStage CG01 100')
        time.sleep(6.8)
        self.verify(i,young=True)
        self.check('player.GetScale',1)
        self.shot('party'+str(i))

    def vault_teen(self,i):
        self.off()
        self.neutral()
        self.go('SetStage CG02 100')
        for _ in range(26):
            time.sleep(.45)
            if self.expr('GetStage CG03')>=5 and not self.expr('player.IsChild'):break
        if self.expr('GetStage CG03')<5:raise RuntimeError('Classroom did not start')
        self.verify(i)
        # The grown race is on now, and a grown mutant stands at its full height.
        height=1.2 if family(i)==2 else 1
        for _ in range(10):
            if same(self.expr('player.GetScale'),height):break
            time.sleep(.3)
        self.check('player.GetScale',height)
        for actor in ('CG01DadREF','CG02DadREF','CG03DadRef','MQDadRef'):
            self.check(actor+'.GetRace','000042C3')
        self.shot('teen'+str(i))

    def vault_life(self,i):
        """Run the three actual TTW transitions, advancing the quests in QA only."""
        name=('','ghoul','mutant','bot')[i] if i<=3 else LOOKS[i-1][0].lower()
        if not name:raise ValueError('Expected a custom race')
        self.origin(True)
        self.select(i)
        self.vault_toddler(i)
        self.childhood('toy-'+name,i)
        self.vault_birthday(i)
        # The scripted birthday greeting hides the rig. Wait for free control.
        for _ in range(120):
            if self.expr('GetStage CG02')>=12 and self.expr('player.GetNifScale "Bip01 Neck1" 1')==.001:break
            time.sleep(.7)
        else:raise RuntimeError('Party did not hand over control')
        self.light('000448AD',186)
        self.childhood('birthday-'+name,i,True)
        self.vault_teen(i)
        print('Nursery, birthday, teen and father passed',NAMES[i],flush=True)

    def stress(self,name):
        """Check each eye during lateral leans, a close hand and a deep look down."""
        self.check('GetActiveMenuMode',0)
        self.check('player.GetNifScale "Bip01 Neck1" 1',.001)
        for side in (-1,1):
            self.pose(f'head pose {.095*side} 1.13 -.118 {-35*side} -71 {-9*side}',
                      'hand l grip pose -.20 .873 -.418 -15 30 -6',
                      'hand r grip pose .20 .865 -.425 15 32 18')
            self.xr(f'head to {.034*side} 1.053 -.058 {-20*side} -87 {-5*side} 2400',
                    'hand r to grip .142 .73 -.276 7 22 12 1430',
                    'hand l to grip -.158 .744 -.29 -15 23 -14 1730')
            self.shot(name+('-left' if side<0 else '-right'))
        self.neutral()

    def view(self,name):
        self.pose('input clear','head pose 0 1.14 0 0 -34 0',
                  'hand l grip pose -.165 .958 -.395 12 34 -16','hand r grip pose .165 .958 -.395 -12 34 16')
        self.shot(name+'-arms')
        self.pose('head to 0 1.14 0 0 -78 0 800','hand l to grip -.18 .76 -.24 0 25 0 700',
                  'hand r to grip .18 .76 -.24 0 25 0 700',delay=.95)
        self.shot(name+'-down')

    def film(self,name,seconds,motion,*,sound=False):
        import waste_film
        if self.session.resolve()!=self.root.resolve()/'work/private-playtest':
            raise RuntimeError('Private final-eye recorder only')
        waste_film.WORK=self.root/'work/race-showcase'
        waste_film.BIN=waste_film.WORK/'shots'
        waste_film.BIN.mkdir(parents=True,exist_ok=True)
        waste_film.shot(self,name,seconds,motion,rate=30,sound=sound)

    def light(self,kind='000448AD',height=97):
        self.off()
        if kind not in ('000448AD','0002F50D','0004DFE3'):raise ValueError(kind)
        x,y,z=[self.expr('player.GetPos '+k) for k in 'XYZ']
        light=self.expr('player.PlaceAtMe '+kind+' 1 30 0')
        if not isinstance(light,str) or not light.startswith('FF'):raise RuntimeError(light)
        self.go('PlayerRef.AuxVarSetRef "*_FCQARaceLight" '+light,
                f'{light}.SetPos X {x}',f'{light}.SetPos Y {y}',f'{light}.SetPos Z {z+height}')
        time.sleep(.7)

    def off(self):
        ref=self.expr('player.AuxVarGetRef "*_FCQARaceLight"')
        if isinstance(ref,str) and ref.startswith('FF'):
            self.go(ref+'.Disable','PlayerRef.AuxVarErase "*_FCQARaceLight"')

    def childhood(self,name,i,birthday=False):
        self.check('GetActiveMenuMode',0)
        self.check('player.IsSneaking',0)
        self.check('player.GetScale',1 if birthday else .6)
        stage=self.expr('GetStage CG02' if birthday else 'GetStage CG01')
        if not (12 if birthday else 20)<=stage<90:raise RuntimeError(('Unplayable quest phase',stage))
        self.check('player.GetRace',self.expr(f'GetFormFromMod "{ESP}" "{local_form(i,birthday)}"'))
        self.check('player.GetNifScale "Bip01 Neck1" 1',.001)
        if birthday:
            self.check('player.GetEquipped 000340F2',int(family(i)!=3))
            self.pose('input clear','head pose 0 1.43 0 5 5 0',
                      'hand l grip pose -.19 1.05 -.33 -8 39 -12','hand r grip pose .16 1.05 -.31 10 32 22')
            def motion():
                self.pose('head to 0 1.43 0 -3 -30 -2 1650',
                          'hand l to grip -.108 1.275 -.374 -21 38 -49 1200',
                          'hand r to grip .16 1.238 -.387 17 20 29 1450',delay=1.9)
                self.pose('head to 0 1.43 0 2 -74 0 1600',
                          'hand l to grip -.163 1.096 -.258 -9 27 -14 1260',
                          'hand r to grip .18 1.09 -.272 6 27 22 1390',delay=2.0)
                self.xr('head to 0 1.43 0 -4 6 1 2000',
                        'hand l to grip -.18 1.211 -.365 -8 30 -10 1570',
                        'hand r to grip .14 1.32 -.462 31 48 12 2150')
        else:
            self.pose('input clear','head pose 0 1.14 0 -13 -6 0',
                      'hand l grip pose -.17 .828 -.315 -10 37 -21','hand r grip pose .17 .852 -.3 7 26 23')
            def motion():
                self.pose('head to 0 1.14 0 -42 -30 1 1980',
                          'hand l to grip -.045 .92 -.33 -31 30 -30 1390',
                          'hand r to grip .286 .97 -.348 -14 28 12 2000',delay=2.15)
                self.pose('hand r to grip .32 .909 -.4 -32 16 5 1450',
                          'head to 0 1.14 0 -53 -22 -3 1550',delay=1.65)
                self.xr('head to 0 1.14 0 -9 -54 0 2010',
                        'hand r to grip .125 .88 -.316 26 32 29 1720',
                        'hand l to grip -.132 .91 -.332 -15 36 -33 1990')
        self.film(name,7,motion)
        self.check('GetActiveMenuMode',0)
        self.check('player.IsSneaking',0)

    def move_row(self,n=1):
        for _ in range(abs(n)):
            self.pose('stick r 0 '+('-1' if n>0 else '1'),delay=.145)
            self.pose('stick r 0 0',delay=.19)

    def companions(self):
        self.page(1)
        self.pose('head pose -.115 1.05 -.942 0 -4 0')
        self.move_row(ORDER.index(NAMES[17]))
        self.confirm_row(17)
        self.shot('vault87')
        def motion():
            time.sleep(2.85)
            self.cycle(18)
        self.film('companions',7,motion)
        self.shot('nightkin-scout')

    def confirm_row(self,i):
        self.pose(f'btn a press {self.held(110)}',delay=.33)
        self.verify(i,menu=True)

    def mirror(self,name,rows=None,sound=False):
        self.page(1)
        self.verify(0,menu=True)
        self.move_row(ORDER.index(NAMES[3])-2)
        self.pose('head pose -.063 1.052 -.65 0 -4 0')
        def motion():
            self.xr('head to -.071 1.05 -.89 0 -4 0 2140')
            time.sleep(.32)
            self.move_row(2)
            for index in (3,2,1):
                if index!=3:self.move_row(ORDER.index(NAMES[index])-ORDER.index(NAMES[index+1]))
                self.confirm_row(index)
                time.sleep(1.23)
        self.film(name,12,motion,sound=sound)

    def limits(self,name,i):
        self.page(1)
        self.verify(i,menu=True)
        self.pose('head pose -.071 1.05 -.89 0 -4 0')
        def motion():
            self.xr('head to -.068 1.06 -.865 0 -5 0 4850')
            time.sleep(.9)
            for n in (2,3):
                self.click('RSM_next_button')
                self.page(n)
                self.check('GetUIFloat "RaceSexMenu/_fcFixed"',int(family(i)>=2))
                time.sleep(.82)
        self.film(name,6,motion)

    def surgeon(self,name,i):
        """A separate appearance-only menu, never used to change races."""
        self.page(2)
        self.verify(i,menu=True)
        self.check(f'GetUIString "{MENU}/RSM_next_button/string"','DONE')
        self.check(f'GetUIFloat "{MENU}/RSM_back_button/visible"',0)
        self.pose('head pose 0 1.05 -.43 0 -4 0')
        def motion():
            self.xr('head to .048 1.054 -.697 0 -4 0 3490')
            time.sleep(2)
            self.move_row(1)
        self.film(name,5,motion)
        self.page(2)
        self.verify(i,menu=True)

    def see_body(self,name,pitch=-12,seconds=7):
        self.pose('input clear',f'head pose 0 1.14 0 -8 {pitch} 0',
                  'hand l grip pose -.21 .78 -.28 0 28 0','hand r grip pose .21 .78 -.28 0 28 0')
        def motion():
            self.pose('head to 0 1.14 0 2 -30 1 1650',
                      'hand l to grip -.132 .985 -.405 -20 35 -34 1550',
                      'hand r to grip .112 .98 -.40 18 38 18 1250',delay=1.8)
            self.pose('hand l to grip -.16 .965 -.36 0 36 -12 850',
                      'hand r to grip .134 .93 -.33 -8 46 52 820',delay=.9)
            self.pose('head to 0 1.14 0 0 -79 0 1480',
                      'hand l to grip -.164 .744 -.235 3 18 0 1260',
                      'hand r to grip .164 .744 -.235 -3 18 0 1420',delay=2)
            self.xr('head to 0 1.14 0 -4 -8 0 1960',
                    'hand l to grip -.15 .876 -.39 -15 47 -22 1550',
                    'hand r to grip .165 .882 -.43 17 27 27 1340')
        self.film(name,seconds,motion)

    def exposure(self,name='glow'):
        self.verify(1)
        self.pose('input clear','head pose 0 1.14 0 6 -10 0',
                  'hand l grip pose -.18 .84 -.25 0 34 0','hand r grip pose .16 .82 -.24 0 36 0')
        start=self.expr('player.GetAV RadiationRads')
        samples=[]
        self.go('player.MoveTo 00153C69 0 0 12')
        try:
            time.sleep(3.5)
            self.dismiss()
            for _ in range(14):
                if self.expr('player.GetRadiationLevelAlt')>0 and self.expr('GetActiveMenuMode')==0:break
                time.sleep(.24)
            else:raise RuntimeError('Outside radiation zone')
            def motion():
                self.xr('head to 0 1.14 0 -22 -23 0 3850',
                        'hand l to grip -.15 .97 -.395 -30 30 -40 1860',
                        'hand r to grip .109 .934 -.39 28 25 34 2340')
                beginning=time.monotonic()
                turned=False
                while time.monotonic()-beginning<5.65:
                    if not turned and time.monotonic()-beginning>3.45:
                        self.xr('head to 0 1.14 0 -10 -9 0 2280',
                                'hand l to grip -.195 .86 -.343 -16 24 -21 1740',
                                'hand r to grip .145 .865 -.368 13 34 5 1870')
                        turned=True
                    hp=self.expr('player.GetAV Health')
                    samples.append([time.perf_counter(),hp])
                    time.sleep(.14)
            self.film(name,6,motion)
        finally:
            self.go('player.MoveTo 0601D4E3 0 0 12')
            time.sleep(4.5)
        end=self.expr('player.GetAV RadiationRads')
        if samples[-1][1]<=samples[0][1] or abs(end-start)>.015:
            raise RuntimeError((samples,start,end))
        path=self.root/'work/race-showcase/shots'
        first=json.loads((path/(name+'.json')).read_text())['frames'][0]
        epoch=first['sourceQpc']/first['qpcFrequency']
        for sample in samples:sample[0]=round(sample[0]-epoch,3)
        if not -.1<=samples[0][0]<1:raise RuntimeError('Game sample clock mismatch')
        (path/(name+'.health.json')).write_text(json.dumps(dict(samples=samples,before=start,after=end)))

    def command(self,cmd):
        mailbox=self.session/'game-command.txt'
        with mailbox.open('x') as out:out.write(cmd)
        for _ in range(80):
            time.sleep(.08)
            if not mailbox.exists():return
        raise RuntimeError('Missing game command acknowledgement')

    def pistol(self):
        self.check('GetActiveMenuMode',0)
        self.pose('input clear','head pose 0 1.16 0 0 -13 0',
                  'hand l grip pose -.38 .52 -.06 0 5 -10','hand r grip pose .38 .52 -.06 -6 5 5')
        if (self.expr('player.GetEquippedObject 5')!='0000434F' or
                not self.expr('player.IsWeaponOut') or not self.expr('player.GetCurrentAmmoRounds')):
            self.go('player.UnequipItem 0000434F 0 1')
            self.command('sc_weapons')
            self.command('sc_pick 0000434F')
            time.sleep(1.2)
        self.check('player.GetEquippedObject 5','0000434F')
        self.check('player.IsWeaponOut',1)
        if not self.expr('player.GetCurrentAmmoRounds'):raise RuntimeError('No magazine')
        self.aim(3,55)

    def aim(self,yaw=-2,pitch=1,x=.105,y=1.05,z=-.48):
        self.pose('head pose 0 1.16 0 0 -6 0',
                  'hand l grip pose -.21 .81 -.33 0 33 -14',
                  f'hand r grip pose {x} {y} {z} {yaw} {pitch} 0')

    def enemy(self,base='00167EF1',distance=310,dx=12):
        if base not in ('00167EF1','00167EE2','00167E79','00167E3D','0001CF7C',
                        '000F1C3F','000F1C37','0602F6C7','0602F6CD','0001CF9A'):
            raise ValueError('Not a disposable enemy')
        x,y,z=[self.expr('player.GetPos '+k) for k in 'XYZ']
        yaw=self.expr('player.GetAngle Z')
        sin,cos=math.sin(math.radians(yaw)),math.cos(math.radians(yaw))
        target_x,target_y=x+cos*dx+sin*distance,y-sin*dx+cos*distance
        ref=self.expr(f'player.PlaceAtMe {base} 1 {int(distance)} 0')
        if not isinstance(ref,str) or not ref.startswith('FF'):raise RuntimeError(ref)
        self.go('PlayerRef.AuxVarSetRef "*_FCQARaceTarget" '+ref,
                f'{ref}.SetPos X {target_x}',f'{ref}.SetPos Y {target_y}',
                f'{ref}.SetPos Z {z+20}',f'{ref}.SetAngle Z {(yaw+180)%360}',ref+'.StartCombat player')
        return ref

    def target(self,query):
        return self.expr('(player.AuxVarGetRef "*_FCQARaceTarget").'+query)

    def cleanup_enemy(self):
        ref=self.expr('player.AuxVarGetRef "*_FCQARaceTarget"')
        if isinstance(ref,str) and ref.startswith('FF'):
            self.go(ref+'.Disable','PlayerRef.AuxVarErase "*_FCQARaceTarget"')

    def club(self,weapon='00004352'):
        if weapon not in ('00004351','00004352','0000421C','00004337','00004328','0011A8B9'):
            raise ValueError('Only the stock club, hammer or axe test weapons')
        self.check('GetActiveMenuMode',0)
        self.neutral()
        if not self.expr('player.GetItemCount '+weapon):
            self.go('player.AddItem '+weapon+' 1 1')
        self.go('player.UnequipItem '+weapon+' 0 1')
        self.command('sc_weapons')
        self.command('sc_pick '+weapon)
        time.sleep(1.9)
        self.check('player.GetEquippedObject 5',weapon)
        self.check('player.IsWeaponOut',1)
        self.pose('head pose 0 1.16 0 0 -10 0',
                  'hand r grip pose .222 .961 -.352 -7 12 17',
                  'hand l grip pose -.16 .88 -.292 -30 15 -28')

    def hammer(self,name='mutant-action',base='00167EE2',distance=196,dx=7,sound=True):
        self.dismiss()
        self.verify(2)
        self.check('player.IsWeaponOut',1)
        weapon=self.expr('player.GetEquippedObject 5')
        self.go('player.RestoreAV Health 230')
        self.pose('input clear','head pose 0 1.16 0 0 -7 0',
                  'hand r grip pose .272 .934 -.343 4 15 19',
                  'hand l grip pose -.195 .88 -.348 -25 16 -25')
        try:
            enemy=self.enemy(base,distance,dx)
            before=self.target('GetAV Health')
            if not self.target('IsInCombat') or not self.expr('player.IsInCombat'):
                raise RuntimeError('No fight')
            damage=[]
            def swing():
                for n in range(4):
                    self.pose('hand r to grip .284 1.173 -.256 -14 70 28 390',
                              'hand l to grip -.186 .98 -.42 -12 16 -42 395',
                              'head to .03 1.16 -.015 -4 -8 -3 420',delay=.415)
                    self.pose('trigger r pull 205','hand r to grip .063 .915 -.608 2 -16 -3 212',
                              'hand l to grip -.25 .885 -.215 -9 11 -27 280',
                              'head to 0 1.127 -.066 2 -14 3 320',delay=.225)
                    self.pose('hand r to grip -.114 .804 -.52 18 -36 -18 218',
                              'head to -.02 1.14 -.055 6 -14 1 360',delay=.27)
                    damage.append(self.target('GetAV Health'))
                    self.pose('hand r to grip .286 .954 -.346 -8 22 5 399',
                              'head to 0 1.155 0 -2 -11 0 495',delay=.39)
                    if damage[-1]<1 or self.target('GetDead'):break
                self.xr('head to 0 1.15 -.03 0 -25 1 1200','hand r to grip .217 .873 -.418 13 24 38 1300')
            self.film(name,7,swing,sound=sound)
            after=self.target('GetAV Health')
            info=dict(race=NAMES[2],ref=enemy,base=base,before=before,after=after,
                      samples=damage,weapon=weapon,combat=1,dead=self.target('GetDead'))
            if after>=before:raise RuntimeError(info)
            (self.root/'work/race-showcase/shots'/(name+'.combat.json')).write_text(json.dumps(info))
            print('Melee',info,flush=True)
        finally:
            self.cleanup_enemy()
            self.go('player.RestoreAV Health 240')

    def firefight(self,name,i,base='00167EF1',distance=310,dx=12,yaw=4,pitch=56,
                  shots=6,sound=False,record=True):
        self.dismiss()
        self.verify(i)
        self.pistol()
        self.pose('hand r grip pose .25 .865 -.285 1 29 6')
        ammo=self.expr('player.GetCurrentAmmoRounds')
        if ammo<shots:
            self.go('player.SetCurrentAmmoRounds 12')
            ammo=self.expr('player.GetCurrentAmmoRounds')
        if ammo<shots:raise RuntimeError('Check magazine before combat')
        try:
            enemy=self.enemy(base,distance,dx)
            before=self.target('GetAV Health')
            fighting=self.target('IsInCombat')
            if not fighting or not self.expr('player.IsInCombat'):raise RuntimeError('Combat never started')
            def action():
                self.pose(f'hand r to grip .065 1.02 -.485 {yaw} {pitch} 0 680',
                          'hand l to grip -.095 .958 -.398 -34 29 -51 1050',
                          'head to .022 1.158 -.018 -2 -8 1 1100',delay=.82)
                for k in range(shots):
                    self.pose('trigger r pull 150',delay=.51)
                    if self.target('GetDead'):break
                self.xr('hand r to grip .14 .922 -.365 9 39 8 1200',
                        'head to .012 1.14 -.012 0 -13 0 1640')
            if record:self.film(name,7,action,sound=sound)
            else:action()
            after=self.target('GetAV Health')
            remaining=self.expr('player.GetCurrentAmmoRounds')
            dead=self.target('GetDead')
            info=dict(race=NAMES[i],ref=enemy,base=base,before=before,after=after,
                      rounds=ammo-remaining,combat=fighting,dead=dead)
            print('Combat',info,flush=True)
            if remaining>=ammo or before<=after:raise RuntimeError(info)
            if record:
                path=self.root/'work/race-showcase/shots'
                (path/(name+'.combat.json')).write_text(json.dumps(info))
        finally:
            self.cleanup_enemy()


def run(root,session,pid,ttr,xr,state,expr,core,take,await_play,method,*args):
    scene=Scene(root,session,pid,ttr,xr,state,expr,core,take,await_play)
    print('Scene',method,args,flush=True)
    if method.startswith('_'):raise ValueError(method)
    getattr(scene,method)(*args)

