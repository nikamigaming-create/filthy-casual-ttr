"""Mobile edit of the verified equipped-cue Sunny match, at actual speed."""
from pathlib import Path
import importlib.util,sys,json,hashlib
R=Path(__file__).resolve().parents[1];S=R/'outputs/pool-equipped-match'
spec=importlib.util.spec_from_file_location('poolstyle',R/'tests/make-mobile-montage.py')
style=importlib.util.module_from_spec(spec);sys.modules[spec.name]=style;spec.loader.exec_module(style)
style.WORK=S/'mobile-edit';style.WORK.mkdir(parents=True,exist_ok=True)
style.OUT=S/'Filthy-Casual-Pool-Ready-Mobile.mp4'
accept=json.loads((S/'acceptance.json').read_text(encoding='utf-8-sig'))
assert accept['pass'] and accept['afterShots']==accept['beforeShots']+1 and accept['exited']
shots=[];sources=[]
for key,head,body,control,stamp in [
 ('sunny-equipped','POOL NIGHT.\nSUNNY BREAKS.','Filthy Casual Pool / Prospector Saloon',
  'Ask Sunny for a game.\nWatch her line up the opening shot.','GAME ON'),
 ('player-equipped','YOUR CUE.\nYOUR TURN.','Same table. Same match. Your shot.',
  'Left hand guides the shaft.\nRight hand makes the stroke. B exits.','LET IT SLIDE')]:
 source=S/(key+'-stereo.mp4');meta=style.metadata(source)
 provenance=json.loads((S/(key+'-provenance.json')).read_text(encoding='utf-8-sig'))
 assert meta['pid']==accept['pid'] and provenance['addonSHA256']==accept['poolSHA256']
 events=json.loads((S/(key+'-timeline.json')).read_text(encoding='utf-8-sig'))
 end=next(e['seconds'] for e in reversed(events) if e['action']=='Finished')
 assert meta['encodedFrames']/meta['fps']>=end
 shots.append(style.Shot(key,str(source),0,end,head,body,control,stamp))
 sources.append({'path':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'pid':meta['pid'],'seconds':end})
style.render(shots)
manifest={'output':str(style.OUT),'sha256':hashlib.sha256(style.OUT.read_bytes()).hexdigest(),'sources':sources,
 'sameMatch':True,'gameplaySpeed':1,'frameInterpolation':False,'audio':False,'resolution':[1080,1920],
 'presentation':'Full right eye; gamma1.22; wipe between turns omits stance preparation.','review':'pending'}
(S/'mobile-edit/manifest.json').write_text(json.dumps(manifest,indent=2))
print(style.OUT)
