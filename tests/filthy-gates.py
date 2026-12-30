"""Audit the private gameplay archive and require affirmative evidence per option.

Use --inspect to report missing gameplay evidence during development. By default
missing evidence fails. No game, save, installer or profile is modified.
"""
import argparse, hashlib, json, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

root=Path(__file__).resolve().parents[1]
# Every FOMOD choice needs a named runtime or installed-output check.
# The standalone binaries exercise narrower contracts, never a live substitute.
gates={
 'Flashlight': ('lamp-falloff-unit shadow-visibility','flashlight-reach'),
 'Bottles': ('bottle-impact','bottle-handoff bottle-impact-runtime'),
 'Recipes': ('','saloon-recipe'),
 'WeaponWheel': ('equipment-wheels-test','wheel-fingers wheel-pages center-cap'),
 'ConsumableWheel': ('equipment-wheels-test sticky-food-unit','wheel-fingers wheel-pages sticky-food center-cap wheel-empty'),
 'MouthConsumption': ('sticky-food-unit','native-consume'),
 'HolsterLayer': ('equipment-kits-test','holster-save-reload'),
 'FingerGestures': ('finger-approach','wheel-fingers controls-runtime'),
 'FilthyMenu': ('field-menu-unit menu-clicks-unit','current-field-tabs filthy-feature-gate-sweep full-and-wrist'),
 'ControllerRemapping': ('controls-unit controls-ini-unit','controls-runtime'),
 'WorldPanels': ('presentation-unit','caption-opt-in-runtime'),
 'ReloadMode': ('','reload-switch-roundtrip'),
 'WeaponTutorial': ('tutorial-data-unit tutorial-model-unit','tutorial-visual-smoke'),
 'ControlsBook': ('controls-book-unit','book-contacts controls-book-pickup'),
 'EyebotRecorder': ('eyebot-playback','eyebot-native-capture'),
 'Pool': ('pool-planner pool-cue pool-chalkboard-test pool-match-page','physical-shot sunny-exchange'),
 'GroundVehicles': ('vehicle-frame-math vehicle-road-fit arcade-drive-unit cabin-seat-test','fleet-arcade fleet-native cabins'),
 'VertibirdFlight': ('vehicle-frame-math','flight-controls landing'),
 'CreatureRiding': ('ride-challenge vehicle-companion-creature-test','mounts tack dismount'),
 'Settlements': ('base-manifest-unit','found-build-save-reload'),
 'CityPlans': ('base-manifest-unit','city-check house-check vault-check'),
 'FactionCompany': ('fort-messages-test','settlement-company guard-check'),
 'TroopCommand': ('','troop-order-recall'),
 'Height': ('height-space-unit height-sample-unit','height-menu-runtime'),
 'Grip': ('comfort-unit','grip-threshold-roundtrip'),
 'Walking': ('comfort-unit','walking-settings-roundtrip'),
 'Reference': ('','manual-open'),
 'Support': ('','logger-start-stop')
}

def check(archive,units,proof):
 with zipfile.ZipFile(archive) as z:
    bad=z.testzip()
    if bad:raise RuntimeError(bad)
    names={n for n in z.namelist() if not n.endswith('/')}
    if len(names)!=sum(not n.endswith('/') for n in z.namelist()):raise RuntimeError('Duplicate member')
    if len(names)!=len({n.casefold() for n in names}):raise RuntimeError('Case collision')
    tree=ET.fromstring(z.read('fomod/ModuleConfig.xml'))
    for node in tree.iter():
        if node.tag not in ('file','folder'):continue
        src=node.attrib['source'].replace(chr(92),'/').rstrip('/')
        if src not in names and not any(n.startswith(src+'/') for n in names):
            raise RuntimeError('Missing installer source '+src)
    catalog={}
    for option in tree.iter('plugin'):
        source=option.find('files/folder')
        key=source.get('source') if source is not None else option.find('conditionFlags/flag').get('name')
        if key in catalog or not any(n.startswith(key+'/') for n in names):raise RuntimeError(key)
        catalog[key]=option.get('name')
    checks_by_option=gates.copy()
    if 'EasyPeasy' in catalog:
        checks_by_option['EasyPeasy']=('pete-expression','pete-porch pete-reload pete-stock')
    if set(catalog)!=set(checks_by_option):raise RuntimeError('Unmapped choices '+str(set(catalog)^set(checks_by_option)))
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    if proof and proof.get('archive')!=digest:raise RuntimeError('Wrong gameplay archive')
    checks=dict(proof.get('checks',{}))
    for path in names:
        if not path.lower().endswith('.dll'):continue
        raw=z.read(path)
        pe=int.from_bytes(raw[60:64],'little')
        if raw[:2]!=b'MZ' or raw[pe:pe+6]!=b'PE\0\0L\x01':
            raise RuntimeError('Expected x86 plugin '+path)
    import pymupdf
    manual='Reference/docs/Kupos-Controls-TTR-1.2.pdf'
    with pymupdf.open(stream=z.read(manual),filetype='pdf') as doc:
        if not len(doc) or 'TTR 1.2' not in doc[0].get_text():
            raise RuntimeError('Unexpected manual')
        for page in doc:
            pix=page.get_pixmap(matrix=pymupdf.Matrix(.25,.25),colorspace=pymupdf.csGRAY)
            if not page.get_text().strip() or max(pix.samples)-min(pix.samples)<10:
                raise RuntimeError('Unreadable manual page '+str(page.number+1))
        checks['manual-open']=dict(status='pass',assertions=len(doc),source=manual)

    lines=['# Filthy Casuals 1.2 installer gates','',f'Archive SHA-256 `{digest}`','',
           'Each option has a payload in the archive. The unit column covers supporting logic only. A dash means there is no matching unit test. The final column lists checks still needed against this exact archive. Development overlays are tracked separately.','',
           '| Choice | Unit checks | Outstanding checks |','|---|---|---|']
    passed=0
    for key,label in catalog.items():
        functions,live=checks_by_option[key]
        missing=[t for t in functions.split() if units.get(t)!={'stage':'run','code':0}]
        pending=[]
        for name in live.split():
            evidence=checks.get(name,{})
            if (evidence.get('status')!='pass' or not evidence.get('assertions',0)>0 or not evidence.get('source')
                or name!='manual-open' and not (root/evidence['source']).is_file()):
                pending.append(name)
        if not pending and not missing:passed+=1
        state='FAIL '+', '.join(missing) if missing else 'pass' if functions else '-'
        lines.append(f"| {label} | {state} | {', '.join(pending) or 'passed'} |")
    lines.insert(4,f'**{passed} of {len(catalog)} choices have complete acceptance evidence.**\n')
    return lines,passed==len(catalog)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--inspect',action='store_true')
 parser.add_argument('--proof',type=Path)
 args=parser.parse_args()
 folder=root/'outputs'
 results=json.loads((root/'build/feature-checks/results.json').read_text())
 lines,complete=check(folder/'Filthy-Casuals-TTR-1.2-Gameplay-QA.zip',results,json.loads(args.proof.read_text()) if args.proof else {})
 (folder/'Feature-Gates.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 print(lines[4])
 if not complete and not args.inspect:raise SystemExit(1)
