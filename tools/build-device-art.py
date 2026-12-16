"""Build FILTHY page glyphs and LCD views of the shipped controller meshes."""
from pathlib import Path
import math
import struct
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets/device-art"

def page_icons():
    # Single-colour strokes survive the small curved wrist CRT and take its tint.
    for page in ("general", "eyebot", "voice", "pool", "build", "equipment", "select", "back"):
        im = Image.new("L", (64, 64))
        d = ImageDraw.Draw(im)
        if page in ("select", "back"):
            d.ellipse((4,4,60,60), outline=255, width=5)
            if page == "select":
                d.line(((19,46),(31,17),(34,17),(46,46)),255,5)
                d.line((24,36,41,36),255,4)
            else:
                d.line((23,17,23,47),255,5)
                for y in (17,32):
                    d.arc((23,y,44,y+15),270,90,255,4)
                    d.line((23,y,34,y),255,4)
                    d.line((23,y+15,34,y+15),255,4)
        elif page == "general":
            for y, x in ((16, 24), (32, 43), (48, 19)):
                d.line((7, y, 57, y), 235, 3)
                d.rounded_rectangle((x-5,y-6,x+5,y+6),2,fill=255,outline=255)
        elif page == "voice":
            d.rounded_rectangle((24,6,40,39),8,outline=255,width=4)
            for y in (14,21,28): d.line((25,y,33,y),220,2)
            d.arc((15,17,49,47),0,180,255,4)
            d.line((32,47,32,55),255,4); d.line((21,56,43,56),255,4)
        elif page == "eyebot":
            d.ellipse((10,17,53,49),outline=255,width=4)
            d.ellipse((16,24,32,40),outline=255,width=3)
            for y in (25,31,37): d.line((35,y,47,y),230,2)
            d.line((42,18,54,5),255,3); d.line((16,45,8,54),235,3)
        elif page == "pool":
            d.ellipse((7,24,41,58),outline=255,width=4)
            d.ellipse((17,30,29,42),outline=220,width=2)
            d.polygon(((33,26),(54,4),(59,8),(37,29)),fill=255)
        elif page == "build":
            d.line(((4,30),(32,7),(60,30)),255,4)
            d.line(((12,25),(12,55),(51,55),(51,25)),255,4)
            d.rectangle((27,35,38,55),outline=235,width=3)
        else:
            d.rounded_rectangle((8,24,56,53),5,outline=255,width=4)
            d.line(((22,23),(22,15),(41,15),(41,23)),255,4)
            d.line((9,35,55,35),255,3);d.rectangle((28,31,36,40),fill=255)
        if page in ("select", "back"):
            im=im.resize((32,32),Image.Resampling.LANCZOS)
        rgba=Image.new("RGBA",im.size,"white");rgba.putalpha(im)
        rgba.save(DEST/(page+".dds"))

def controller(path):
    # The mask table retains every source association from the licensed mesh.
    with path.open("rb") as f:
        magic,version,count=struct.unpack("<4sII",f.read(12))
        assert magic==b"M5CT" and version in (1,2) and 0<count<128
        parts=[]
        for idx in range(count):
            mask=int.from_bytes(f.read(8 if version==2 else 4),"little")
            nv,ni=struct.unpack("<II",f.read(8))
            vertices=np.frombuffer(f.read(nv*32),"<f4").reshape(-1,8)
            faces=np.frombuffer(f.read(ni*4),"<u4").reshape(-1,3)
            parts.append((mask,vertices,faces))
    texture=np.asarray(Image.open(path.with_suffix(".png")).convert("L"))
    output=bytearray(struct.pack("<4sI",b"FCD1",count))
    for mask,_,_ in parts: output.extend(struct.pack("<Q",mask))
    for angle in (.32,1.02):
        yaw=angle if path.stem=="left" else -angle
        rot=np.array(((math.cos(yaw),0,math.sin(yaw)),(0,1,0),(-math.sin(yaw),0,math.cos(yaw))))
        polys=[];zs=[];ink=[];ids=[]
        for i,(_,verts,faces) in enumerate(parts):
            pos=verts[:,:3]@rot.T
            polys.append(pos[faces,:2]); zs.append(pos[faces,2].mean(axis=1))
            light=np.clip((verts[:,3:6]@rot.T)@np.array((-.32,.45,.82)),-1,1)[faces].mean(axis=1)
            uv=np.clip(verts[faces,6:8].mean(axis=1),0,.9999)
            tex=texture[(uv[:,1]*texture.shape[0]).astype(int),(uv[:,0]*texture.shape[1]).astype(int)]
            ink.append(np.clip(80+tex*.42+light*46,35,224).astype("uint8"))
            ids.append(np.full(len(faces),i+1,"uint8"))
        tris=np.concatenate(polys); low=tris.min(axis=(0,1));high=tris.max(axis=(0,1))
        scale=min(116/max(high[0]-low[0],.00001),174/max(high[1]-low[1],.00001))
        tris=(tris-(high+low)/2)*[scale,-scale]+[61,90]
        tris=tris.astype(int).reshape(-1,6).tolist()
        im=Image.new("LA",(122,180));d=ImageDraw.Draw(im)
        colors=np.stack((np.concatenate(ink),np.concatenate(ids)),axis=1).tolist()
        for i in np.argsort(np.concatenate(zs),kind="stable"):
            d.polygon(tris[i],fill=tuple(colors[i]))
        output.extend(im.tobytes())
    (DEST/(path.parent.name+"-"+path.stem+".lcd")).write_bytes(output)

if __name__=="__main__":
    DEST.mkdir(exist_ok=True)
    page_icons()
    for path in sorted((ROOT/"assets/controls").glob("*/*.mesh")): controller(path)
