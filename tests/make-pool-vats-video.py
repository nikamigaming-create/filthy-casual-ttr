"""One continuous frontal Pool VATS take, formatted for a phone."""
from pathlib import Path
import importlib.util,sys,json,hashlib,subprocess,shutil
R=Path(__file__).resolve().parents[1];S=R/'outputs/pool-vats'
spec=importlib.util.spec_from_file_location('poolstyle',R/'tests/make-mobile-montage.py')
style=importlib.util.module_from_spec(spec);sys.modules[spec.name]=style;spec.loader.exec_module(style)
style.WORK=S/'mobile-edit';style.WORK.mkdir(parents=True,exist_ok=True)
out=S/'Pool-VATS-Front-Mobile.mp4';source=S/'solo-vats-stereo.mp4'
a=json.loads((S/'acceptance.json').read_text(encoding='utf-8-sig'))
meta=json.loads(source.with_suffix('.json').read_text(encoding='utf-8-sig'))
assert meta['ffmpegExit']==0 and meta['width']==2064 and meta['height']==1104 and meta['fps']==30
assert len(meta['frames'])==meta['encodedFrames']
run=longest=0
for frame in meta['frames']:
 run=run+1 if frame.get('repeated') else 0;longest=max(longest,run)
assert longest<=1 and meta['repeatedFrames']/meta['encodedFrames']<=.03, 'Preview has a sustained capture stall'
provenance=json.loads((S/'solo-vats-provenance.json').read_text(encoding='utf-8-sig'))
assert a['pass'] and meta['pid']==a['pid'] and provenance['addonSHA256']==a['poolSHA256']
events=json.loads((S/'solo-vats-timeline.json').read_text(encoding='utf-8-sig'))
end=next(e['seconds'] for e in reversed(events) if e['action']=='Finished')
assert meta['encodedFrames']/meta['fps']>=end
shot=style.Shot('vats-front',str(source),0,end,'POOL.\nWITH V.A.T.S.','Solo trick shots / choose your target.','Hold right trigger. Point + left trigger.\nReview the path. A takes the shot.','LINE IT UP')
card=style.caption_asset(shot);x,y,w,h=style.EYE
f=f'[1:v]trim=duration={end:.6f},setpts=PTS-STARTPTS,crop=1032:1104:1032:0,eq=gamma=1.22,scale={w}:{h},setsar=1[g];[0:v][g]overlay={x}:{y}:shortest=1[v]'
subprocess.run([shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-loop','1','-framerate','30','-i',str(card),'-i',str(source),'-filter_complex_threads','2','-filter_complex',f,'-map','[v]','-t',str(end),'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','4','-an','-movflags','+faststart',str(out)],check=True)
manifest={'output':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'pid':meta['pid'],'poolSHA256':a['poolSHA256'],'source':str(source),'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'duration':end,'sourceRepeatedFrames':meta['repeatedFrames'],'longestRepeatedRun':longest,'gameplaySpeed':1,'frameInterpolation':False,'audio':False,'review':'pending','presentation':'Continuous full right-eye frontal view; global gamma1.22; portrait captions outside gameplay.'}
(style.WORK/'manifest.json').write_text(json.dumps(manifest,indent=2))
print(out)
