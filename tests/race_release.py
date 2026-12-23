"""Repeatable gameplay checks for the disposable combined-slot simulator.

Run with --races --archery --combined-slot --race-suite <suite> and the
normal private candidate flags. --race-looks accepts comma-separated rows.
No desktop input, personal saves or changes to the headset runtime.
Only the checkpoint and Fawkes recording suites publish movies.
"""
import sys
import time
from race_scenes import LOOKS, NAMES, ESP, MENU, family


def slots(q):
    road='--the-waste' in sys.argv
    names=['FCArchery.esp','FCEasyPeasy.esp','FCSaloonNine.esp',ESP]
    q.check('IsModLoaded "FCTheWaste.esp"',int(road))
    if road:names.insert(0,'FCTheWaste.esp')
    indices=[]
    for esp in names:
        q.check(f'IsModLoaded "{esp}"',1)
        indices.append(int(q.expr(f'GetModIndex "{esp}"')))
    if not 0<indices[0] or indices[-1]>=255 or indices!=sorted(set(indices)):
        raise RuntimeError(('Wrong combined order',names,indices))
    print('Combined order',dict(zip(names,indices)),flush=True)


def body(q,i):
    """Select, commit, dose, move, draw, shoot and operate on-arm controls."""
    label=f'live-{i}'
    q.change(i,gene=bool(i%2),female=bool((i//2)%2))
    q.effect(i)
    q.light('000448AD',166)
    try:
        q.view(label)
        if i in (1,2,3,4,5,17,18):q.stress(label)
        q.pistol()
        q.shot(label+'-pistol')
        # Aim up into the interior ceiling. A shot must consume a round.
        q.aim(0,100)
        loaded=q.expr('player.GetCurrentAmmoRounds')
        q.pose('trigger r pull 145',delay=.59)
        q.check('player.GetCurrentAmmoRounds',loaded-1)
        if loaded<=2:q.go('player.SetCurrentAmmoRounds 12')
        q.go('player.SetWeaponOut 0')
        time.sleep(1.)
        q.neutral()
        q.gear(i)
        q.shot(label+'-wrist')
        q.gear_close()
        q.check('GetActiveMenuMode',0)
        q.verify(i)
    finally:
        q.off()


def presets(q,i):
    """Drive each slot with the right stick and keep the selected ghoul."""
    if family(i)!=1:raise ValueError('Only ghouls have face presets')
    slider=f'GetUIFloat "{MENU}/RSM_slider_option:1/user'
    for female in (False,True):
        q.enter(gene=female,female=female)
        q.select(i)
        q.click('RSM_next_button')
        q.page(2)
        q.check('GetUIFloat "RaceSexMenu/_fcFixed"',0)
        current,low,high=q.read(*(slider+str(k)+'"' for k in (1,2,3)))
        if (low,high)!=(1,10) or not low<=current<=high:
            raise RuntimeError(('Preset slider',i,female,current,low,high))
        for end in (1,10):
            step=1 if current<end else -1
            while current!=end:
                q.pose(f'stick r {step} 0',delay=.132)
                q.pose('stick r 0 0',delay=.31)
                current+=step
                q.check(slider+'1"',current)
        q.verify(i,menu=True)
        q.click('RSM_next_button')
        q.page(3)
        q.check('GetUIFloat "RaceSexMenu/_fcFixed"',0)
        q.check('player.GetIsSex Female',int(female))
        for page in (2,1):
            q.click('RSM_back_button')
            q.page(page)
        q.select(0)
        q.accept(0)
        print('Preset range and Hair page passed',NAMES[i],female,flush=True)


def access(q,i):
    """Enter Gear from each device and commit a change through the actual editor."""
    q.verify(0)
    for old,new,wrist in ((0,i,True),(i,0,False)):
        q.gear(old,wrist)
        q.gear_select()
        q.gear_close(wrist)
        q.page(0)
        q.click('RSM_next_button')
        q.page(1)
        q.select(new)
        q.accept(new)
        q.effect(new)


def pete(q,i):
    """Confirm the separate porch robot is attached only to Pete."""
    q.change(i)
    q.go('set GameHour to 9.28','player.MoveTo 0010634A 83 -3 0')
    time.sleep(4)
    q.dismiss()
    q.go('EasyPeteRef.EvaluatePackage')
    for _ in range(30):
        if q.expr('EasyPeteRef.GetSitting')==3 and q.expr('ModelHasBlock EasyPeteRef "FCEP_Head"'):break
        time.sleep(.55)
    else:raise RuntimeError('Missing seated EZ-PZ robot')
    q.check('EasyPeteRef.GetCurrentPackage','0010655E')
    q.check('ModelHasBlock player "FCEP_Head"',0)
    q.verify(i)
    q.pose('head pose 0 1.13 0 -178 -16 0','hand r grip pose -.23 .62 .17 -177 -22 0',
           'hand l grip pose .22 .61 .2 -177 -24 0')
    q.shot(f'porch-{i}')
    q.neutral()


def armor(q,i):
    if family(i)!=2:raise ValueError('Only a mutant wears the kit')
    q.change(i,female=i in (5,8,18))
    claimed=bool(q.expr('player.AuxVarGetFlt "_FCMutantKit"'))
    wrist=i%2==1
    q.gear(i,wrist)
    q.kit(claimed)
    q.gear_close(wrist)
    for level,arm,legs,dt in (('Light','Wrap','Boots',7),('Medium','Sign','Tracks',14),
                              ('Heavy','Bracer','Greaves',20)):
        for part in (level,arm,legs):
            item='FCMutant'+part
            if not q.expr('player.GetItemCount '+item):q.go('player.AddItem '+item+' 1 1')
            q.go('player.EquipItem '+item+' 0 1')
        time.sleep(.92)
        q.fitted(i,level)
        for part in (arm,legs):q.check('player.GetEquipped FCMutant'+part,1)
        q.check('player.GetAV DamageThreshold',dt)
        if i in (17,18) or level=='Heavy':q.view(f'armor-{i}-{level.lower()}')
    q.neutral()
    q.change(0)
    q.effect(0)
    for part in ('Heavy','Bracer','Greaves'):
        q.check('player.GetEquipped FCMutant'+part,0)
        q.check('player.GetItemCount FCMutant'+part,1)


def salvage(q):
    """One appropriate piece per newly killed mutant in both games."""
    for base,drops in (('0001CF93',[0,3,6]),('06094EC7',[2,5,7]),('0007EA29',[4,8]),
                       ('0609E8E5',[1]),('00167EF1',[])):
        q.loot(base,drops)


def apparel(q,i):
    """Stock outfits refit on mutants and come off intact on bots."""
    q.change(i,female=i in (3,18))
    q.light('000448AD',166)
    for item,label in (('0000431E','jumpsuit'),('00020420','combat'),
                       ('00033078','radiation'),('000CE552','space')):
        paths=[f'GetBipedModelPath {s} {item}' for s in (0,1)]+[f'GetBipedModelList {item}']
        gloves={'radiation':('00053367','00053368'),'space':('000CEE7C','000CEE7D')}.get(label)
        if gloves:
            paths.extend(f'GetBipedModelPath {s} {form}' for form in gloves for s in (0,1))
        if label=='radiation':
            paths.extend(f'GetTextureSetTexture RadiationSuitGloves {n}' for n in (0,1))
        original=q.read(*paths)
        if not str(original[0]).lower().endswith('.nif'):
            raise RuntimeError(('Missing base model',item,original))
        # TTW 3.4 overrides the original space suit to leave the hands free.
        # A radiation suit also hides accessories, but uses one torso model.
        q.check('GetEquipmentSlotsMask '+item,0x11604 if label=='radiation' else 4)
        if not q.expr('player.GetItemCount '+item):q.go('player.AddItem '+item+' 1 1')
        count=q.expr('player.GetItemCount '+item)
        q.go('player.EquipItem '+item+' 0 1')
        time.sleep(1.25)
        q.check('player.GetItemCount '+item,count)
        q.check('player.GetEquipped '+item,int(family(i)!=3))
        q.check('player.GetEquippedObject 2','00000000' if family(i)==3 else item)
        if family(i)==3:
            q.check('player.GetAV DamageThreshold',12)
            q.check('player.GetEquippedObject 6','00015038')
        level=int(q.expr('GetArmorClass '+item)) if q.expr('GetArmorDT '+item)>0 else 0
        if family(i)==2:
            style=LOOKS[i-1][0]
            layer=('Body','Light','Medium','Heavy')[level]
            q.check(f'ModelHasBlock player "FCM{style}{layer}"',1)
            race=q.expr('player.GetRace')
            for side,ref in zip(('Left','Right'),gloves or (race,race),strict=True):
                # The engine still names an ARMA hand after its own form.
                # Verify the rendered mutant material on that exact node.
                block=f'{side}Hand {ref}'
                q.check(f'ModelHasBlock player "{block}"',1)
                if gloves:
                    texture=q.expr(f'(player.GetBlockTextureSet "{block}")[0]')
                    skin={2:'SM_1_D_1024_D',5:'SM3D1024_D',8:'SM_2_D_1024_D',
                          11:'War',17:'SMSpineBreaker',18:'SM3D1024_D'}[i]
                    if not str(texture).lower().endswith('\\'+skin.lower()+'.dds'):
                        raise RuntimeError(('Wrong glove material',i,label,block,texture))
        q.view(f'outfit-{i}-{label}')
        q.neutral()
        q.expect(dict(zip(paths,original,strict=True)))
        print('Stock outfit',i,label,level,q.expr('player.GetAV DamageThreshold'),flush=True)
    q.change(0)
    q.check('player.GetEquipped 000CE552',int(family(i)!=3))
    q.check('player.GetEquipped PipBoyGlove',1)
    q.check('player.AuxVarGetFlt "_FCGloveWasWorn"',0)
    q.check('player.GetEquippedObject 2','00000000' if family(i)==3 else '000CE552')
    q.check('player.GetEquippedObject 3','00025B83')
    q.view(f'outfit-{i}-returned')
    q.neutral()
    q.off()


def costume(q,i):
    """A single NPC costume fills the head, torso and both hands."""
    if i!=4 and family(i)<2:raise ValueError('Need a body that removes the glove')
    item=q.expr('GetFormFromMod "DeadMoney.esm" "00307B"')
    q.check('GetEquipmentSlotsMask '+item,31)
    q.change(i)
    q.check('player.AuxVarGetFlt "_FCGloveWasWorn"',1)
    q.go('player.AddItem '+item+' 1 1','player.EquipItem '+item+' 0 1')
    time.sleep(4.2)
    worn={f'player.GetEquippedObject {slot}':'00000000' if family(i)==3 else item for slot in (2,3,4)}
    q.expect(worn)
    q.change(0)
    if family(i)==3:worn['player.GetEquippedObject 3']='00025B83'
    q.expect(worn)
    q.check('player.GetEquipped PipBoyGlove',int(family(i)==3))
    q.check('player.AuxVarGetFlt "_FCGloveWasWorn"',0)
    q.reset_fixture()
    q.effect(0)


def exposure(q,i):
    """Observe a live irradiated cell as well as a controlled numeric dose."""
    q.go('player.ModAV RadiationRads 12')
    time.sleep(.5)
    q.change(i)
    q.check('player.GetAV RadiationRads',12)
    q.go('player.DamageAV Health 85')
    time.sleep(.8)
    before=q.expr('player.GetAV Health')
    q.go('player.MoveTo 00153C69 0 0 12')
    time.sleep(3.5)
    q.dismiss()
    for _ in range(14):
        dose=q.expr('player.GetRadiationLevelAlt')
        if dose>0 and q.expr('GetActiveMenuMode')==0:break
        time.sleep(.24)
    else:raise RuntimeError('Outside radiation zone')
    time.sleep(5)
    q.go('player.MoveTo 0601D4E3 0 0 12')
    time.sleep(4.5)
    q.dismiss()
    q.verify(i)
    gain=q.expr('player.GetAV Health')-before
    end=q.expr('player.GetAV RadiationRads')
    if abs(end-12)>.015 or (gain<=0 if family(i)==1 else abs(gain)>.03):
        raise RuntimeError(('Ambient radiation',i,dose,gain,end))
    print('Ambient dose',NAMES[i],dose,'health gain',gain,'rads retained',end,flush=True)


def age(q,i):
    """Test each handoff in the Vault with the rig under player control."""
    q.origin(True)
    q.select(i)
    q.vault_toddler(i)
    q.expect({'GetActiveMenuMode':0, 'GetStage CG01':20, 'player.GetScale':.6,
              'player.GetNifScale "Bip01 Neck1" 1':.001})
    q.view(f'crib-{i}')
    q.vault_birthday(i)
    # The cutscene after the age change suppresses the rig. Do not approve a
    # birthday by just seeing the right race ID while control is still locked.
    for _ in range(120):
        if (q.expr('GetStage CG02')>=12 and q.expr('GetActiveMenuMode')==0
                and q.expr('player.GetNifScale "Bip01 Neck1" 1')==.001):break
        time.sleep(.7)
    else:raise RuntimeError('Birthday never gave back control')
    q.verify(i,young=True)
    q.check('player.GetEquipped 000340F2',int(family(i)!=3))
    q.light('000448AD',186)
    q.pose('input clear','head pose 0 1.43 0 -3 -30 -2',
           'hand l grip pose -.108 1.275 -.374 -21 38 -49',
           'hand r grip pose .16 1.238 -.387 17 20 29',delay=.8)
    q.shot(f'party-{i}-arms')
    q.pose('head to 0 1.43 0 2 -74 0 850',
           'hand l to grip -.163 1.096 -.258 -9 27 -14 700',
           'hand r to grip .18 1.09 -.272 6 27 22 700',delay=1.)
    q.shot(f'party-{i}-down')
    q.vault_teen(i)
    q.verify(i)
    q.neutral()


def combat(q,i):
    q.change(i)
    q.go('player.MoveTo GoodspringsCemeteryMapMarker 0 45 10','set GameHour to 14')
    time.sleep(4)
    q.dismiss()
    q.go('player.SetAngle Z 198','player.RestoreAV Health 240')
    time.sleep(1)
    if family(i)==3:
        # Lonesome Road tries the automatic version below half health
        # in combat, without showing the inventory menu or the injector.
        auto=q.expr('GetFormFromMod "LonesomeRoad.esm" "00917C"')
        q.check('GetScriptDisabled (GetFormFromMod "LonesomeRoad.esm" "00CDCC")',1)
        q.go('player.AddItem '+auto+' 1 1','player.DamageAV Health 117')
        before=q.expr('player.GetItemCount '+auto)
        q.check('player.GetAV Health',83)
    q.firefight(f'fight-{i}',i,record=False)
    q.verify(i)
    if family(i)==3:
        q.check('player.GetItemCount '+auto,before)
        if q.expr('player.GetAV Health')>83:raise RuntimeError('Unexpected automatic repair')


def archery(q,i):
    import archery_qa
    q.change(i)
    for form in (*range(0x800,0x805),*range(0x810,0x818)):
        item=q.expr(f'GetFormFromMod "FCArchery.esp" "{form:06X}"')
        if not isinstance(item,str) or not int(item,16):raise ValueError(item)
        q.go(f'player.AddItem {item} {1 if form<0x810 else 18} 1')
    archery_qa.check(q.root,q.session,q.pid,q.ttr,q.xr,q.state,q.expr,q.core,
                     lambda name:q.shot(name+f'-{i}'),q.await_play,cases=('stock','hipCheck','field','shots'))
    q.verify(i)
    q.neutral()


def roads(q,case='smoke'):
    import waste_playtest, waste_cases
    u=waste_playtest.Test(q.root,q.session,q.pid,q.ttr,q.xr,q.state,q.expr,q.core,q.take,q.await_play,None)
    if not 0<u.mod<255:raise RuntimeError('No road ESP')
    # Reuse the paired-eye reader, keeping all scratch inside this session.
    u.snap=lambda name:q.shot('road-'+name)
    if case=='smoke':u.smoke()
    else:waste_cases.play(u,case)
    if not u.ok or u.failed_views:raise RuntimeError(('Unverified road run',case,u.ok,u.failed_views))
    print('Road case',case,'checks',u.ok,flush=True)


def run(q,suite,*rows):
    if q.session.resolve()!=q.root.resolve()/'work/private-playtest' or '--races' not in sys.argv:
        raise RuntimeError('Only use in an isolated race session')
    if suite=='roster':
        for female in (True,False):
            for gene in (True,False):q.roster(gene,female)
        return
    if suite=='slots':return slots(q)
    if suite=='salvage':return salvage(q)
    if suite=='repair':return q.charger('test',*rows)
    if suite=='checkpoint':return q.charger('field')
    if suite=='companions':return q.fawkes('mutant','companions')
    if suite in ('buttercup','mutant','vendor'):
        if rows:raise ValueError('Use the stock adult rider for the ride cases')
        return q.fawkes(suite,'test')
    if suite in ('fawkes-third','fawkes-vr','fawkes-bongos','fawkes-bongos-vr','fawkes-bongos-controls'):
        if rows:raise ValueError('The Fawkes fixture uses the stock adult rider')
        return q.fawkes(suite)
    if suite=='roads':return roads(q,*rows)
    if suite=='smoke':
        run(q,'bodies',*(rows or (4,17,18,3)))
        for wrist in (False,True):
            q.gear(0,wrist)
            q.gear_select()
            q.gear_close(wrist)
            q.page(0)
            q.click('RSM_next_button')
            q.select(0)
            q.accept(0)
        if '--the-waste' in sys.argv:roads(q)
        print('Combined smoke completed',flush=True)
        return
    tests={'bodies':body,'armor':armor,'ages':age,'combat':combat,'archery':archery,
           'apparel':apparel,'exposure':exposure,'presets':presets,'access':access,'pete':pete,
           'costume':costume}
    test=tests[suite]
    if not rows:
        group={'armor':2,'presets':1}.get(suite)
        rows=(17,18,3,4) if suite=='costume' else [
            i for i in range(1,len(NAMES)) if not group or family(i)==group]
    for n,i in enumerate(rows):
        if type(i)!=int or i<1 or i>len(LOOKS):raise ValueError(i)
        if n and suite in ('ages','combat','archery','apparel','exposure','pete'):q.reset_fixture()
        print('Start',suite,i,NAMES[i],flush=True)
        test(q,i)
        print('Passed',suite,i,NAMES[i],flush=True)
    if suite=='bodies':
        q.change(0)
        q.effect(0)
