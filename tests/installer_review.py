'''Build a portable, offline review alongside verified.json. No network, service or game required.'''
from pathlib import Path
import json
import os
import sys
import zipfile
from installer_release import ROOT, OUT, PACKAGE, digest, read, need, safe

sys.path.insert(0,str(ROOT/'tools'))
from fc_catalog import MODS,QUICK

# One independent assertion per module. Only successful cases from the current
# installer may raise a feature above the installation evidence level.
FIELDS={
    'Flashlight':('Action','lamp','Moved the lit attachment between wrist and head, turned, disabled, restored and extinguished it.','Judge beam visibility in bright areas and glare in each eye.'),
    'WeaponWheel':('Action','wheels','Opened the weapon wheel by gesture, paged both ways and closed it.','Draw and re-holster with your own bindings.'),
    'ConsumableWheel':('Action','wheels','Opened the aid wheel by gesture and compared slots across pages.','Use a favourite and check your own inventory order.'),
    'MouthConsumption':('Action','field drink','A held drink stayed full away from the face. Raising it to the mouth consumed one.','The test selected the bottle by ID. Confirm the natural reach to your lips.'),
    'Bottles':('Action','field drink','A matching empty container remained in the right hand.','Try throwing or stowing a returned bottle.'),
    'HolsterLayer':('Menu','navigate full gear','Opened equipment settings and exercised the preview switch.','Full reach, draw, swap and saved layout need a separate check.'),
    'FingerGestures':('Action','field fingers','Applied controller touch and grip states and sampled the resulting fingers.','Evaluate natural knuckle bends on the target controllers.'),
    'FilthyMenu':('Menu','navigate arm tabs|navigate full tabs|parity','Checked tab navigation and compared settings on both Pip-Boy layouts.','Read text and inspect focus with the headset on.'),
    'ControllerRemapping':('Menu','navigate arm editor|navigate full editor','Captured a replacement button, previewed and cancelled it in both layouts.','Saving a profile across restarts is a separate test.'),
    'ReloadMode':('Menu','navigate arm adjust','Exercised the reload and tutorial switches and restored their original values.','Check live firing, partial reloads and manual magazine use.'),
    'WeaponTutorial':('Menu','navigate arm adjust','Toggled guide mode and checked the paired reload setting.','Confirm weapon-specific cues on a real reload.'),
    'ControlsBook':('Action','field book','Held the controls book and changed pages using XR controls.','Confirm reading distance and focus.'),
    'Height':('Menu','navigate arm adjust','Changed and restored seated height in the wrist interface.','Check comfort after recentering and changing seats.'),
    'Grip':('Menu','navigate arm adjust','Changed and restored the pressure setting.','Test squeeze and release with your controller hardware.'),
    'Walking':('Menu','navigate arm adjust','Changed and restored walking response.','Judge stick dead zones and comfort in person.'),
    'Pool':('Action','pool_game nine','A fresh physical nine-ball rack reached its result with both players accounted for.','Test reach, angle lock and feedback. No spin or jump-shot comparison.'),
    'SaloonNine':('Action','pool_game pete','A physical guest rack reached its result.','Check both guest challenges and returns from dialogue.'),
    'Archery':('Action','field archery','Used a bow on the practice range with tracked hands.','Other weapons, long-distance accuracy and draw comfort need play.'),
    'GroundVehicles':('Action','field drive','Drove and checked the driver state after exit.','Check turning, body alignment and motion comfort.'),
    'VertibirdFlight':('Action','field flight','Confirmed the pilot prompt, gripped the two controls, flew and left the pilot state.','The test stages the aircraft. Check regular boarding, landing feel and comfort.'),
    'CreatureRiding':('Action','field ride','Mounted a staged creature, travelled and checked dismount.','Check multiple mounts and rider heights.'),
    'EyebotRecorder':('Action','navigate arm record','Launched, moved, aimed, captured, recorded, checked playback and stowed the Eyebot.','Confirm the panel is comfortable and readable, then test a longer recording.'),
    'Recipes':('Action','field recipe','Crafted a glass on the workbench and checked that two bottles were spent.','Craft the other five items.'),
    'Settlements':('Action','field build','Pointed at supported ground, reviewed, confirmed and counted one new footlocker.','Check paid construction and reload persistence.'),
    'CityPlans':('Action','field build','Opened the free catalogue and checked construction cost and placement.','Exercise larger blueprints and resource costs.'),
    'FactionCompany':('Action','field company','Called the in-game recruitment routine twice and checked an enemy hire was refused without charge.','This used a prepared fort. Test a natural recruitment from the interface.'),
    'TroopCommand':('Action','field command','Moved the native command marker with the controller and confirmed placement.','Verify a complete squad order and follow-through.'),
    'EasyPeasy':('Action','field porch','Targeted the seated actor and confirmed movement during the conversation.','Check dialogue choices and lip sync in person.'),
    'WorldPanels':('Action','field porch','Measured the dialogue panel offset beside the speaker.','Dialogue only. Floating HUD placement is excluded.'),
    'Support':('Loaded','','Verified the support library was loaded.','Check the report before sharing it.'),
    'Reference':('Installed','','The guide was included even when no gameplay modules were selected.','Read the setup notes before installing.'),
}


def coverage(tests):
    need(set(FIELDS)==set(MODS),'Review the coverage list after catalog changes')
    results=list(tests['cases'].values())+list(tests['takes'].values())
    modules=[]
    for key,m in MODS.items():
        rank,keys,statement,todo=FIELDS[key]
        def match(s):
            for r in results:
                if not r['passed'] or not (r['case']==s or (s.startswith('pool_game ') and r['case'].startswith(s+' '))):continue
                if s.startswith('pool_game ') and not any(e['label']=='match' and not e.get('partial',True) and e['input']!='easy' for e in r['events']):continue
                if key=='Bottles' and not any(e['label']=='empty bottle' and e.get('held') for e in r['events']):continue
                return r['case']
        if key=='Support' and not any('000_filthycasualssupport.dll' in s['modules'] for s in tests['sessions'].values()):
            rank,statement='Installed','Support files were installed.'
        cases=[match(k) for k in keys.split('|')] if keys else []
        if not all(cases):
            rank,statement='Installed','No complete action check for this selection in the current evidence.'
            if key=='Pool' and any(r['passed'] and r['case'].startswith('pool_hands front ') for r in results):
                rank,statement='Action','A two-handed physical stroke passed. A full physical rack still requires a pass.'
                cases=[next(r['case'] for r in results if r['passed'] and r['case'].startswith('pool_hands front '))]
            if key=='FilthyMenu' and any(cases):
                rank,statement='Menu','Partial menu navigation verified. See the matching cases below.'
        modules.append(dict(key=key,title=m.title,quick=key in QUICK,rank=rank,statement=statement,
                            todo=todo,cases=list(filter(bool,cases)),masters=list(m.masters)))
    return modules


def page():
    tests=read(OUT/'verified.json')
    need(digest(PACKAGE)==tests['archive']==tests['mo2']['archive'],'Rerun the release audit')
    for name,t in tests['takes'].items():
        need(t['file']==name+'.mp4' and digest(OUT/t['file'])==t['sha256'],'Review video changed')
        if 'camera' in t:
            need(t['camera']['file']=='robot-view.mp4' and digest(OUT/'robot-view.mp4')==t['camera']['sha256'],'Eyebot export changed')
    tests['modules']=coverage(tests)
    document=(ROOT/'tests/installer_review.html').read_text(encoding='utf8')
    payload=json.dumps(tests,separators=(',',':'),ensure_ascii=True,allow_nan=False).replace('<',r'\u003c')
    need(document.count('/* EVIDENCE */')==1,'Missing review insertion point')
    with zipfile.ZipFile(PACKAGE) as z:
        for file,label in [('quick','quick-start'),('Pool','pool-panel')]:
            path=safe(OUT/(label+'.png'))
            path.write_bytes(z.read('fomod/images/'+file+'.png'))
    pending=safe(OUT/'index.html.pending')
    output=safe(OUT/'index.html')
    with pending.open('x',encoding='utf8') as handle:
        handle.write(document.replace('/* EVIDENCE */',payload))
    os.replace(pending,output)
    print(output,len(tests['modules']),'modules',len(tests['takes']),'review videos')


if __name__=='__main__':page()
