from pathlib import Path
import zipfile,json,hashlib
r=Path(r'D:/code/ttwvr-seated-controls');out=r/'outputs/Filthy-Casual-All-Features-LOCAL-TEST.zip'
with zipfile.ZipFile(r/'outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.11.zip') as z: files={n:z.read(n) for n in z.namelist() if not n.endswith('/') and n!='manifest.json'}
with zipfile.ZipFile(r/'outputs/bighorner-equipment/Filthy-Casual-Bighorner-Equipment-test.zip') as z:
 for n in z.namelist():
  if not n.endswith('/') and n!='INSTALL.txt':files[n]=z.read(n)
for dst,src in [('NVSE/Plugins/SeatedControls.dll','build/SeatedControls.dll'),('NVSE/Plugins/SeatedControls/SeatedInput.dll','build/SeatedInput.dll'),('NVSE/Plugins/FilthyCasualPool.dll','build/pool-vr/FilthyCasualPool.dll'),('NVSE/Plugins/FilthyCasualPool/FilthyCasualPoolInput.dll','build/pool-vr/FilthyCasualPoolInput.dll'),('NVSE/Plugins/FilthyCasualPool/FilthyCasualPoolInput.json','pool-vr/FilthyCasualPoolInput.json')]:files[dst]=(r/src).read_bytes()
for script in sorted((r/'native-scripts/FilthyCasual/Player').glob('*.txt')):
 files['NVSE/user_defined_functions/FilthyCasual/Player/'+script.name]=script.read_bytes()
notes='''LOCAL COMBINED HEADSET TEST - 17 November 2026
Includes current core/Index comfort controls, Vehicles, Bighorner equipment and Pool binaries.
Use the prepared TTWVR - All Features Test MO2 profile and Play All Features Test.cmd.
Requires TTR 1.1.7, your existing car/aircraft dependencies, Pool Tables Of The Mojave,
and your locally prepared Filthy Casual Pool - Equipment Development content.
This archive does not redistribute the original dependencies or their game-derived assets.
Workshop, troop command, world shadows and volumetrics remain unavailable.
Support logger and simulator are not part of the headset profile.

READY SAVES (in the prepared local profile)
FC_Ready_Pool: Prospector Saloon, cue in inventory, Sunny nearby, no match active.
FC_Ready_Bighorner: outside the saloon, saddled animal nearby, armor choices in inventory.
Both were saved and reloaded. Neither character is overencumbered.

CURRENT CHECKS
Native equipped cue strike, sliding bridge, wheel selection, normal handoff and exit passed.
Sunny dialogue, opponent shot, player turn and exit passed separately.
Bighorner saddle mounting, B dismount and save/reload passed.
Custom grip/smoothing retention and both wheels' ten-finger checks passed.
Virtual Desktop flashlight offset remains unresolved. Native-camera simulator images
were reviewed, but native upscaling produced incomplete simulator output.
This build includes the right-stick stance, trigger to lock and B to step back.
A full match and physical Index controller behavior are not certified.
This is NOT a public release.

TEST ORDER
1. Hold left-stick click: settings. Check feature selection, book, wheels and fingers.
2. Settings > Hands and walking: Index fingers, optional grip thresholds, smoothing and walking.
   Index volunteers: open/close each finger; trigger touch/pull; grip pickup/release;
   gun/reload/holster interactions; compare with custom options OFF. Hardware unverified.
   Auto-walk requires Controller Mapping and an explicit AutoWalk binding; no default button.
3. Book: pages, put down, pick back up. Food/drink, empty bottle, sprint and flashlight.
4. Prospector Saloon: draw the cue, rest your off hand by the felt or rail, then click
   right stick to aim. Press right trigger to lock the line, then stroke the cue.
   Press B once per step: unlock, leave stance, then leave the match.
   Pool is experimental; a complete human match is not certified by the load check.
5. Cars/Vertibird: board, drive/fly, native gun use, exit. Check body/seat alignment.
Optional: run Record Pool Matches.cmd before accepting a pool match. See POOL-RECORDING.md.
6. Chet sells saddle, three armor sets and bags. Mount with carried gear to fit it.
   Empty hand near fitted bag + A/X opens storage. Check save/quit/reload.
Use a new manual test save. Original personal saves are not modified by setup.
'''
for name,src in [('Record Pool Matches.cmd','tools/Record Pool Matches.cmd'),('record-pool-matches.py','tools/record-pool-matches.py'),('record-eyes.py','tests/record-eyes.py'),('eyebot_clip_library.py','tools/eyebot_clip_library.py'),('POOL-RECORDING.md','docs/POOL-RECORDING.md')]:
 files[name]=(r/src).read_bytes()
files['START-HERE-LOCAL-TEST.txt']=notes.encode();(r/'outputs/ALL-FEATURES-TEST.txt').write_text(notes)
manifest=dict(channel='local-development-test',published=False,version='2026-11-17-combined',source='current working tree, uncommitted changes included',lockedFeatures=['workshop','command','world-shadows','volumetrics'],files=[dict(path=n,sha256=hashlib.sha256(b).hexdigest()) for n,b in sorted(files.items())]);files['manifest.json']=json.dumps(manifest,indent=2).encode()
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,6) as z:
 for n,b in sorted(files.items()):z.writestr(n,b)
with zipfile.ZipFile(out) as z:assert z.testzip() is None
print(out);print(hashlib.sha256(out.read_bytes()).hexdigest())
