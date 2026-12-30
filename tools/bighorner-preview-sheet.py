from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
r=Path(r'D:/code/ttwvr-seated-controls');out=r/'outputs/bighorner-equipment';out.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',30);small=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',21)
w,h=750,575;sheet=Image.new('RGB',(w*3,(h+60)*2+75),(31,32,30));draw=ImageDraw.Draw(sheet)
for i,(key,title) in enumerate([('light','LEATHER ARMOR'),('reinforced','METAL ARMOR'),('heavy','POWER ARMOR'),('saddle','SEPARATE SADDLE'),('bags','SEPARATE SADDLEBAGS'),('complete','EQUIPPED TOGETHER')]):
 src=r/'work/bighorner'/('armor-'+key+'.png');image=Image.open(src).convert('RGB');image.save(out/(key+'.png'));image=image.resize((w,h),Image.Resampling.LANCZOS)
 x=(i%3)*w;y=(i//3)*(h+60);sheet.paste(image,(x,y));draw.text((x+22,y+h+12),title,font=font,fill=(220,217,201))
draw.text((24,1288),'BIGHORNER EQUIPMENT  |  Blender model previews using Fallout: New Vegas textures',font=small,fill=(205,206,195))
sheet.save(out/'equipment-preview.png')
print(out/'equipment-preview.png')
