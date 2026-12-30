"""Make the Reflectron contact sheet from verified, uncropped, composed eyes."""
import io
import json
from pathlib import Path
import subprocess

from PIL import Image
from race_payload import LOOKS, FAMILIES


ROOT=Path(__file__).resolve().parents[1]
SHOTS=ROOT/'work/race-showcase/shots'
OUT=ROOT/'outputs'


def portraits(group):
    path=SHOTS/f'looks-{group+1}.mp4'
    capture=json.loads(path.with_suffix('.json').read_text())
    marks=json.loads(path.with_suffix('.rows.json').read_text())
    names=[name for (_,name),family in zip(LOOKS,FAMILIES,strict=True) if family==group]
    if (capture['source']!='private simulator final composited stereo' or
        capture['transportVersion']!=2 or capture['eye']!='right' or
        (capture['width'],capture['height'],capture['fps'])!=(1032,1104,30) or
        capture['encodedFrames']!=len(capture['frames']) or
        list(marks)!=names or len(set(marks.values()))!=len(names)):
        raise ValueError('Need a current right-eye selection for every look')
    frames=capture['frames']
    for name in names:
        i=next(j for j,f in enumerate(frames) if f['sourceQpc']==marks[name])
        if frames[i]['projectionViews']!=2:raise ValueError('Missing composed eye')
        raw=subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(path),
            '-frames:v','1','-vf',f'select=eq(n\\,{i}),scale=602:644:flags=lanczos',
            '-f','image2pipe','-vcodec','png','-'])
        with Image.open(io.BytesIO(raw)) as eye:
            yield eye.convert('RGB')


def sheet():
    # All lettering comes from the working menu. Keep the whole eye, even
    # for the final row when additional race options are added.
    width,height,pad,columns=602,644,12,3
    rows=(len(LOOKS)+columns-1)//columns
    image=Image.new('RGB',((width+pad)*columns+pad,(height+pad)*rows+pad),'#080a09')
    eyes=(p for group in (1,0,2) for p in portraits(group))
    OUT.mkdir(exist_ok=True)
    for index,eye in enumerate(eyes):
        image.paste(eye,(pad+index%columns*(width+pad),pad+index//columns*(height+pad)))
        if index+1==FAMILIES.count(1) and (index+1)%columns==0:
            end=pad+(height+pad)*((index+1)//columns)
            image.crop((0,0,image.width,end)).save(OUT/'FC-Reflectron-Mutant-Roster.jpg',
                                                     quality=96,subsampling=0)
    image.save(OUT/'FC-Reflectron-Lineup.jpg',quality=96,subsampling=0)


if __name__=='__main__':sheet()
