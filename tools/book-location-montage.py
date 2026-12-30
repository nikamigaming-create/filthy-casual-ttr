"""Assemble actual isolated final-eye location footage, without synthesizing gameplay."""
from pathlib import Path
import subprocess,json
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];W=R/'outputs/book-locations'
spots=[('Goodsprings','Goodsprings General Store'),('DocMitchell',"Doc Mitchell's interview room"),('Vault101','Vault 101 bedroom'),('Moira',"Moira's Craterside Supply")]
font='C\\:/Windows/Fonts/arialbd.ttf'
parts=[]
canvas=Image.new('RGB',(1080,1384),'#141912');draw=ImageDraw.Draw(canvas)
head=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',42);label=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',25)
draw.text((35,18),"KUPO'S CONTROLS",font=head,fill='#eed58d')
draw.text((35,70),'Find a copy at these four locations',font=label,fill='#ece7d6')
for i,(key,title) in enumerate(spots):
 source=W/(key+'.mp4');assert source.exists(),source
 meta=json.loads(source.with_suffix('.json').read_text());assert meta['ffmpegExit']==0 and meta['encodedFrames']==240,(key,meta)
 # A single eye of the genuine stereo image. No added scene geometry or hands.
 still=Image.open(R/'evidence'/('book-location-'+key+'_sbs.png')).convert('RGB')
 still=still.crop((0,0,still.width//2,still.height)).resize((540,578),Image.Resampling.LANCZOS)
 x=(i%2)*540;y=118+(i//2)*632
 canvas.paste(still,(x,y+48));draw.text((x+15,y+10),title,font=label,fill='#ece7d6')
 titlefile=W/(key+'-title.txt');titlefile.write_text(title,encoding='utf-8')
 titlepath=str(titlefile).replace('\\','/').replace(':','\\:')
 vf=f"crop=iw/2:ih:0:0,scale=1080:1156,pad=1080:1350:0:160:color=0x141912,drawtext=fontfile='{font}':text='KUPO CONTROLS':fontcolor=0xeed58d:fontsize=46:x=40:y=34,drawtext=fontfile='{font}':textfile='{titlepath}':fontcolor=0xece7d6:fontsize=36:x=40:y=102,fade=t=in:d=0.3,fade=t=out:st=7.6:d=0.4"
 dest=W/(key+'-mobile.mp4');subprocess.run(['ffmpeg','-y','-v','error','-i',str(source),'-vf',vf,'-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],check=True);parts.append(dest)
canvas.save(W/'Kupos-Manual-Locations.png')
concat=W/'montage.txt';concat.write_text(''.join("file '"+str(f).replace('\\','/')+"'\n" for f in parts))
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(concat),'-c','copy','-movflags','+faststart',str(W/'Kupos-Manual-Locations-Mobile.mp4')],check=True)
print(W/'Kupos-Manual-Locations.png');print(W/'Kupos-Manual-Locations-Mobile.mp4')
