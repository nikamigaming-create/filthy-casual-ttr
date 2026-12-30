"""Short mobile edit of both turns from ONE captured Sunny match."""
from pathlib import Path
import importlib.util,sys,json,hashlib
R=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('poolstyle',R/'tests/make-mobile-montage.py')
style=importlib.util.module_from_spec(spec);sys.modules[spec.name]=style;spec.loader.exec_module(style)
S=R/'outputs/pool-match';style.WORK=R/'work/pool-quick-video';style.WORK.mkdir(parents=True,exist_ok=True)
style.OUT=R/'outputs/Filthy-Casual-Pool-vs-Sunny-Mobile.mp4'
source=S/'sunny-match-stereo.mp4';meta=style.metadata(source)
events=json.loads((S/'sunny-match-timeline.json').read_text(encoding='utf-8-sig'))
event={e['action']:e['seconds'] for e in events}
assert 'Finished' in event and 'Your shot in the same match' in event
start=event['Your shot in the same match']
shots=[
 style.Shot('sunny',str(source),0,min(event['Approach the next shot'],15),
  'POOL NIGHT.\nSUNNY BREAKS.', 'Prospector Saloon / Filthy Casual Pool',
  'Her turn. Watch the cue contact\nand the balls roll.', 'GAME ON'),
 style.Shot('player',str(source),start,min(meta['encodedFrames']/30,event['Watch the balls finish the shot']+6),
  'YOUR TURN.\nLINE IT UP.', 'The same match, from your seat.',
  'Guide the shaft with your left hand.\nStroke forward with your right.', 'YOUR SHOT'),
]
style.render(shots)
manifest={'output':str(style.OUT),'source':str(source),'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),
 'outputSHA256':hashlib.sha256(style.OUT.read_bytes()).hexdigest(),'pid':meta['pid'],'sameMatch':True,
 'gameplaySpeed':1,'frameInterpolation':False,'audio':False,'resolution':[1080,1920],
 'presentation':'full right eye, display gamma 1.22, 0.4s wipe at the omitted repositioning interval',
 'shots':[{'name':s.key,'start':s.start,'end':s.end} for s in shots],
 'review':'pending final edit review; no pickup/equipment-fix claims'}
(style.WORK/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(style.OUT)
