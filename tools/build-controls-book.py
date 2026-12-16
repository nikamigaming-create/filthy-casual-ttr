"""Original printed controls manual, matching VR pages and weapon record.

No extracted meshes/textures or copied weapon records. Record layout follows
the public xEdit FNV format; all dimensions and values are authored here.
"""
from pathlib import Path
import json, math, struct, time, textwrap
time.clock=time.perf_counter
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from PIL import Image,ImageDraw,ImageEnhance
import fitz
from pyffi.formats.nif import NifFormat as N
from book_mesh_normals import rebuild_surface
from book_textures import write_book_texture

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/controls-book'; TEX=OUT/'textures/FilthyCasual/Book'; MESH=OUT/'meshes/FilthyCasual'
PDF=ROOT/'outputs/Kupos-Controls.pdf'
for p in (TEX,MESH,PDF.parent):p.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('Body','C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('Bold','C:/Windows/Fonts/arialbd.ttf'))
pdfmetrics.registerFont(TTFont('Mono','C:/Windows/Fonts/consola.ttf'))
pdfmetrics.registerFont(TTFont('Printed',str(ROOT/'assets/controls-book/fonts/Kalam-Bold.ttf')))
pdfmetrics.registerFont(TTFont('Title',str(ROOT/'assets/controls-book/fonts/Bangers-Regular.ttf')))
pages=[
 ('KUPO\'S CONTROLS','TALE OF TWO REALITIES',[
  ('FIELD MANUAL','Native controls by KUPOkinz. Book and reader by Filthy Casuals.'),
  ('REFERENCE EDITION','Updated for TTR 1.2 controls by KUPOkinz. Optional Filthy Casuals modules are listed on page 12.')]),
 ('READING THIS BOOK','LEFT HAND / RIGHT TRIGGER',[
  ('EQUIP','Find Kupo\'s Controls under Weapons. Use a normal weapon hotkey or favorites slot to select it.'),
  ('NEXT / PREVIOUS','Right index trigger turns forward. Left index trigger turns back. Release between page turns.'),
  ('BACK / FORWARD','Move the right thumbstick left or right. Return it to centre between pages.'),
  ('PUT AWAY','Press B, holster, or select another weapon. Book controls apply only while it is drawn.'),
  ('NATIVE CONTROLS','Pages 3-11 describe Kupo\'s controls. Page 12 explains optional Filthy Casuals changes.')]),
 ('CALIBRATION','BEFORE YOU START',[
  ('NATIVE STARTUP','Kupo\'s instructions: stand straight when opening Virtual Desktop, or SteamVR on Frame.'),
  ('QUEST / VIRTUAL DESKTOP','Enable Forward Tracking Data in Virtual Desktop > Streaming. Launch through VDXR or SteamVR.'),
  ('IN GAME','Stand or sit. Extend both arms straight in front of you, then hold both triggers.'),
  ('RECALIBRATE','Repeat the same pose when you want to play at a different height. This is the native calibration procedure.')]),
 ('MOVEMENT','BASIC CONTROLS',[
  ('LEFT STICK','Move. Click to sprint. Hold one second to auto-walk.'),
  ('RIGHT STICK','Left/right: turn. Down: crouch or sneak. Up: jump.'),
  ('RIGHT STICK CLICK','Favorites: click, push toward the item, then release.'),
  ('A / X','Activate with the hand that is pointing.'),
  ('B / Y','B: V.A.T.S. Y: pause. Hold Y: wait. Hold Y longer: console.'),
  ('GRIP / LOOT','Grip picks up items. Right stick scrolls while looting.')]),
 ('FIREARMS','EITHER HAND',[
  ('DRAW','Grip at either shoulder to take your weapon.'),
  ('FIRE','Press the trigger on the weapon hand.'),
  ('MECHANICAL PARTS','Use the other trigger on bolts, slides and other moving parts.'),
  ('DROP AMMO','Press A or X. Native instructions warn that rounds left in a dropped magazine are lost.'),
  ('KEEP AMMO','Hold Grip, then A or X. Return the partial magazine to the pouch.'),
  ('SMOOTH / SCOPE','Hold Trigger for weapon smoothing. Use Trigger to change scope.')]),
 ('RELOADING','TEACH YOUR RELOAD POSE',[
  ('01 / REACH','Bring the other hand to the magazine in the weapon.'),
  ('02 / HOLD','Hold Grip on that magazine.'),
  ('03 / RELEASE MAG','While holding Grip, press A or X. The magazine releases into your hand.'),
  ('04 / REMEMBER','TTR saves that hand pose for the next reload. Controller shapes differ; use a comfortable grip.'),
  ('PARTIAL MAGAZINES','Remove by hand, return to the ammo pouch, then load a fresh one. Do not simply drop it to save rounds.')]),
 ('WEAPON MECHANISMS','BOLTS / PUMPS / GATES',[
  ('BOLT LOCK','Pull the slide or bolt back, then press A or X.'),
  ('PUMP ACTION','Hold A or X, then pump with the other Grip.'),
  ('OPEN / CLOSE GATES','Press A or X, then flick the wrist.'),
  ('GUN BASH','Swing the weapon at an enemy.'),
  ('OFFHAND BASH','Punch with your empty hand while holding a weapon.')]),
 ('MELEE & THROWING','EITHER HAND',[
  ('MELEE DRAW','Grip at either shoulder.'),
  ('ATTACK / HEAVY','Swing with force. Hold Trigger for a heavy attack.'),
  ('SPECIAL / BLOCK','Move in a direction, then heavy attack. Hold Trigger to block.'),
  ('PUNCH','Hold Grip with an empty hand.'),
  ('THROWABLES','Grip at either shoulder. Prime by pulling with the other hand\'s Grip.'),
  ('THROW','Move your hand and release Grip.')]),
 ('WRIST-BOY','NEAR THE WRIST DEVICE',[
  ('ON / OFF','Right Trigger with your hand near the Wrist-Boy.'),
  ('CATEGORY','Hold Right Trigger, then Grip.'),
  ('PAGE','Grip switches page.'),
  ('PAUSED PIP-BOY','Left Trigger with your hand near the Wrist-Boy.'),
  ('FLASHLIGHT','Hold Left Trigger with your hand near the Wrist-Boy.'),
  ('MENU CONTROLS','Follow the controls displayed on the native screen.')]),
 ('AMMO & STORAGE','POUCH / HOLSTERS / PACK',[
  ('AMMO TYPE','Hold Trigger on the ammo pouch for one second.'),
  ('MOVE SPARE POUCH','Hold Grip for three seconds. Move the pouch, then release.'),
  ('HOLSTERS','Up to 8 virtual holsters. Right Stick click + Trigger toggles slots. Hold Grip 3s to move; other Grip resizes.'),
  ('USE / BACKPACK','Hold A/X on a drawn aid item to use it. Release an item over either shoulder for the backpack.'),
  ('GRAVITY GLOVES','Point at an item, hold Grip, then flick back toward you.')]),
 ('ADVANCED','STIMS / VOICE / CONSOLE',[
  ('LIVE-STIM','Grip at neck, hold Trigger and stab. Tap A/X first for a limb; hold A/X first for a Doctor\'s Bag.'),
  ('VOICE','During a conversation, hold A, speak, then release.'),
  ('CONSOLE','Hold Y longer.'),
  ('CROSSHAIRS','Hold A or X to toggle crosshairs for that hand.'),
  ('BUTTON LABELS','A/B refer to the right controller; X/Y to the left. Native actions marked either hand work with that hand\'s buttons.')]),
 ('OPTIONAL CHANGES','FILTHY CASUALS 1.2',[
  ('MODULAR INSTALL','Choose only the modules you want in MO2. Native TTR 1.2 controls remain untouched when an option is off.'),
  ('FILTHY PIP-BOY','Hold Right Trigger near the Wrist-Boy and squeeze Grip to reach FILTHY for Reload, Holsters, Tutorials and Controls.'),
  ('WHEELS & HOLSTERS','Weapon and Aid wheels add custom layouts and saved profiles. Holster layouts add presets and hover previews.'),
  ('RELOAD & MOUTH','Switch Automatic / Manual reload on the FILTHY page. Auto mouth use consumes a held aid item at your mouth.'),
  ('BOOK CONTROLS','While drawn: right Trigger advances; left Trigger goes back. Right Stick also pages. B puts it away.')])
]
assert len(pages)==12
W,H=432,576
INK=HexColor('#173b3b'); RED=HexColor('#9c382d'); PAPER=HexColor('#e8dbb8')
c=canvas.Canvas(str(PDF),pagesize=(W,H));c.setTitle("Kupo's Controls - Tale of Two Realities");c.setAuthor('Filthy Casuals / native controls by KUPOkinz')
def text(x,y,s,font='Body',size=13,color=INK):
 c.setFillColor(color);c.setFont(font,size);c.drawString(x,y,s)
def wrap(s,width=365,size=13):
 lines=[];line=''
 for word in s.split():
  test=(line+' '+word).strip()
  if pdfmetrics.stringWidth(test,'Body',size)>width:lines.append(line);line=word
  else:line=test
 if line:lines.append(line)
 return lines
def controller(x,y,scale=1):
 c.saveState();c.translate(x,y);c.scale(scale,scale);c.setStrokeColor(INK);c.setLineWidth(2.5)
 c.roundRect(0,0,56,75,18,fill=0);c.roundRect(8,-55,27,66,10,fill=0)
 c.circle(18,50,9,fill=0);c.circle(40,28,5,fill=0);c.circle(40,47,5,fill=0)
 c.line(52,65,72,82);c.line(72,82,110,82);text(76,88,'TRIGGER','Mono',9)
 c.restoreState()
for i,(title,sub,rows) in enumerate(pages):
 if i in (4,5,6):
  im=Image.open(ROOT/'assets/controls-book/spread-02-template.png');half=im.width//2
  im=im.crop((half*(i%2),0,half*(i%2+1),im.height))
  c.drawImage(ImageReader(im),0,0,W,H)
  # Document composition: use the same paper and authored illustrations, with
  # a large actual magazine diagram instead of generic controller stand-ins.
  paper=im.crop((390,180,690,980))
  c.drawImage(ImageReader(paper),5,5,W-10,499)
  magazine=ROOT/'assets/controls-book/magazine-hand.png'
  props=Image.open(ROOT/'assets/controls-book/weapon-props.png')
  def prop(which,x,y,w,h):
   a,b=[(0,.4),(.4,.7),(.7,1)][which]
   part=props.crop((0,int(props.height*a),props.width,int(props.height*b)))
   box=part.getbbox()
   if box:part=part.crop(box)
   c.drawImage(ImageReader(part),x,y,w,h,preserveAspectRatio=True,anchor='c',mask='auto')
  if i==4:
   c.drawImage(ImageReader(im.crop((0,150,342,335))),18,379,171,93)
   prop(0,20,267,171,112)
   c.drawImage(str(magazine),20,28,170,245,preserveAspectRatio=True,anchor='c',mask='auto')
  elif i==5:
   c.drawImage(str(magazine),19,166,172,300,preserveAspectRatio=True,anchor='c',mask='auto')
   c.drawImage(ImageReader(im.crop((0,812,342,1003))),18,24,171,96)
  else:
   prop(2,18,402,174,67);prop(1,18,306,174,67)
   c.drawImage(ImageReader(im.crop((0,345,342,505))),18,202,171,83)
   prop(2,18,123,174,64)
   c.drawImage(ImageReader(im.crop((0,150,342,335))),18,24,171,85)
  c.setFillColor(HexColor('#aa281c'));c.setFont('Title',73);c.drawCentredString(W/2,510,'MECHANISMS' if i==6 else title)
  entries=[
   ('1. REACH','Bring your other hand to the magazine.'),
   ('2. HOLD GRIP','Hold Grip on the magazine.'),
   ('3. PRESS A / X','While holding Grip, press A or X.'),
   ('4. POSE SAVED','TTR remembers your hand position for next time.'),
   ('KEEP ROUNDS','Return the partial magazine to your pouch, then take a fresh one.')
  ] if i==5 else [
   ('BOLT LOCK','Pull the slide or bolt back, then A or X.'),
   ('PUMP','Hold A or X. Pump with the other Grip.'),
   ('GATES','A or X, then flick your wrist to open or close.'),
   ('GUN BASH','Swing the weapon at an enemy.'),
   ('OFFHAND BASH','Punch with your empty hand while holding a weapon.')
  ] if i==6 else [
   ('DRAW','Grip at either shoulder.'),
   ('FIRE','Trigger fires. Hold Trigger for smoothing.'),
   ('PARTS / SCOPE','Trigger on the part. Trigger changes scope.'),
   ('DROP AMMO','Press A or X.'),
   ('KEEP AMMO','Hold Grip, then A or X. Return it to your pouch.')]
  for row,(label,bodytext) in enumerate(entries):
   y=463-row*91
   text(198,y,label,'Title',25,HexColor('#aa281c'))
   line='';lines=[]
   for word in bodytext.split():
    candidate=(line+' '+word).strip()
    if pdfmetrics.stringWidth(candidate,'Printed',19)>214:lines.append(line);line=word
    else:line=candidate
   if line:lines.append(line)
   assert len(lines)<=4,(i,row,lines)
   for n,line in enumerate(lines):text(198,y-24-n*21,line,'Printed',19,HexColor('#144c71'))
  c.showPage();continue
 art=ROOT/'assets/controls-book'/f'spread-{i//2:02}.png'
 if art.exists():
  im=Image.open(art);half=im.width//2;im=im.crop((half*(i%2),0,half*(i%2+1),im.height))
  c.drawImage(ImageReader(im),0,0,W,H);c.showPage();continue
 c.setFillColor(PAPER);c.rect(0,0,W,H,stroke=0,fill=1)
 c.setStrokeColor(INK);c.setLineWidth(1);c.rect(16,16,W-32,H-32,fill=0)
 text(32,H-43,'TTR / CONTROLS REFERENCE','Mono',10)
 c.setStrokeColor(RED);c.setLineWidth(3);c.line(32,H-58,W-32,H-58)
 text(32,H-92,title,'Bold',26 if i!=7 else 24)
 text(32,H-114,sub,'Mono',11,RED)
 y=H-146
 if i==0:
  controller(86,300,1.3);controller(244,300,1.3)
  c.setStrokeColor(RED);c.circle(216,272,30,fill=0);text(199,264,'VR','Bold',24,RED)
  y=206
 for label,body in rows:
  text(32,y,label,'Bold',12,RED);y-=19
  for line in wrap(body):text(32,y,line);y-=17
  y-=13
 assert y>=25,(i,y)
 c.setStrokeColor(INK);c.setLineWidth(.5);c.line(32,42,W-32,42)
 text(32,28,'KUPOkinz / FILTHY CASUALS','Mono',8)
 text(W-63,28,f'{i+1:02d} / 12','Mono',8)
 if i==10:c.linkURL('https://discord.com/channels/1570233209462194208/157024328132670581',(30,80,W-30,200),relative=0)
 c.showPage()
c.drawImage(str(ROOT/'assets/controls-book/back-cover.png'),0,0,W,H)
c.showPage()
c.save()

doc=fitz.open(PDF)
for i,p in enumerate(doc):
 pix=p.get_pixmap(matrix=fitz.Matrix(768/W,1024/H),alpha=False)
 im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples).convert('RGBA')
 # Printed paper is a diffuse surface, not display-white. Keep the PDF/art
 # intact; lower only the game albedo so the outdoor HDR sun retains ink detail.
 game_paper=ImageEnhance.Brightness(im.convert('RGB')).enhance(.65).convert('RGBA')
 write_book_texture(game_paper, TEX / (f'page-{i:02}.dds' if i < 12 else 'back-cover.dds'))
 if i==12:im.save(PDF.parent/'kupos-controls-back-cover.png')
 if i in (0,3):im.save(PDF.parent/f'kupos-controls-page-{i+1:02}.png')
Image.new('RGBA',(4,4),(128,128,255,32)).save(TEX/'flat_n.dds')
Image.new('RGBA',(4,4),(89,48,34,255)).save(TEX/'binding.dds')
edge=Image.new('RGBA',(128,128),(210,193,155,255));pen=ImageDraw.Draw(edge)
for y in range(0,128,5):pen.line((0,y,128,y),fill=(155,137,105,255),width=1)
edge.save(TEX/'page-edges.dds')
def node(name):
 n=N.NiNode();n.name=name.encode();n.flags=14;n.scale=1;n.rotation.set_identity();return n
def mesh(name,verts,tris,uv,texture,unlit=False):
 s=N.NiTriShape();s.name=name.encode();s.flags=14;s.scale=1;s.rotation.set_identity();a=N.NiTriShapeData();s.data=a
 a.num_vertices=len(verts);a.has_vertices=True;a.vertices.update_size();a.has_normals=True;a.normals.update_size();a.num_uv_sets=1;a.uv_sets.update_size()
 for v,p,n,t,u in zip(a.vertices,verts,a.normals,a.uv_sets[0],uv):v.x,v.y,v.z=p;n.x,n.y,n.z=0,0,1;t.u,t.v=u
 a.set_triangles(tris);a.update_center_radius();rebuild_surface(s)
 mat=N.NiMaterialProperty();mat.alpha=1;mat.glossiness=4
 for col in (mat.diffuse_color,mat.ambient_color):col.r=col.g=col.b=1
 sh=N.BSShaderPPLightingProperty();sh.shader_type=1;sh.smooth=1;sh.shader_flags.sf_z_buffer_test=1;sh.shader_flags_2.sf_2_z_buffer_write=1
 ts=N.BSShaderTextureSet();ts.num_textures=6;ts.textures.update_size();ts.textures[0]=f'textures\\FilthyCasual\\Book\\{texture}.dds'.encode();ts.textures[1]=b'textures\\FilthyCasual\\Book\\flat_n.dds';sh.texture_set=ts
 s.add_property(mat);s.add_property(sh);return s
def plane(name,x0,x1,y0,y1,z,tex):return mesh(name,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2),(0,2,3)],[(0,1),(1,1),(1,0),(0,0)],tex)
f=N.Data(version=0x14020007,user_version=11,user_version_2=34);f.header.endian_type=1;f.header.export_info.creator=b'Filthy Casuals';root=node('Weapon');f.roots=[root];book=node('FC_ControlsBook');root.add_child(book)
# Page frame: +X across the spread, +Y up, +Z toward the reader.
# Left outer edge is the primary grip; 34cm spread, 23cm tall at70units/m.
# Book frame in the native one-hand weapon socket: across=weapon Z,
# up=-weapon X, reader=-weapon Y. Stored NIF rotations use row vectors.
for k,v in dict(m_11=0,m_12=0,m_13=1,m_21=-1,m_22=0,m_23=0,m_31=0,m_32=-1,m_33=0).items():setattr(book.rotation,k,v)
left=node('FCBook_LeftCover');book.add_child(left)
for name,x0,x1,parent in [('Left',-12.5,0,left),('Right',0,12.5,book)]:
 parent.add_child(plane('FCBook_Back'+name,x0,x1,-.5,16.5,-1.2,'binding'))
 back=plane('FCBook_Cover'+name,x0,x1,-.5,16.5,-1.22,'page-00' if name=='Left' else 'back-cover');back.data.set_triangles([(2,1,0),(3,2,0)])
 for uv in back.data.uv_sets[0]:uv.u=1-uv.u
 for n in back.data.normals:n.z=-1
 parent.add_child(back)
 for j,(a,b,c0,d0) in enumerate([(x0,-.5,x1,-.5),(x1,-.5,x1,16.5),(x1,16.5,x0,16.5),(x0,16.5,x0,-.5)]):
  parent.add_child(mesh(f'FCBook_Edge{name}{j}',[(a,b,-1.2),(c0,d0,-1.2),(c0,d0,0),(a,b,0)],[(0,1,2),(0,2,3)],[(0,0),(1,0),(1,1),(0,1)],'page-edges'))
for i in range(12):
 p=plane(f'FCBook_Page{i}',-12 if i%2==0 else .15,-.15 if i%2==0 else 12,0,16,.04,f'page-{i:02}');p.flags=14|(0 if i<2 else 1)
 (left if i%2==0 else book).add_child(p)
for i in range(5):
 leaf=node(f'FCBook_Turn{i}');leaf.flags|=1;book.add_child(leaf)
 leaf.add_child(plane(f'FCBook_TurnFront{i}',.15,12,0,16,.08,f'page-{i*2+1:02}'))
 back=plane(f'FCBook_TurnBack{i}',.15,12,0,16,.06,f'page-{i*2+2:02}');back.data.set_triangles([(2,1,0),(3,2,0)])
 for uv in back.data.uv_sets[0]:uv.u=1-uv.u
 leaf.add_child(back)
book.add_child(plane('FCBook_Spine',-.15,.15,-.2,16.2,.05,'binding'))
for shape in f.get_global_iterator():
 if isinstance(shape,N.NiTriShape):rebuild_surface(shape)
with (MESH/'controls-book.nif').open('wb') as s:f.write(s)
# Separate closed world model. Original box collision, centred on its own
# geometry, with native clutter filters and dynamic Havok motion.
world=N.Data(version=0x14020007,user_version=11,user_version_2=34);world.header.endian_type=1
wr=N.BSFadeNode();wr.name=b'FC_ControlsBookWorld';wr.flags=14;wr.scale=1;wr.rotation.set_identity();world.roots=[wr]
bsx=N.BSXFlags();bsx.name=b'BSX';bsx.integer_data=2;wr.add_extra_data(bsx)
wr.add_child(plane('FCBookWorld_Cover',-6.25,6.25,-8.5,8.5,.9,'page-00'))
back=plane('FCBookWorld_Back',-6.25,6.25,-8.5,8.5,-.9,'back-cover');back.data.set_triangles([(2,1,0),(3,2,0)])
for uv in back.data.uv_sets[0]:uv.u=1-uv.u
for n in back.data.normals:n.z=-1
wr.add_child(back)
for j,(a,b,c0,d0) in enumerate([(-6.25,-8.5,6.25,-8.5),(6.25,-8.5,6.25,8.5),(6.25,8.5,-6.25,8.5),(-6.25,8.5,-6.25,-8.5)]):
 wr.add_child(mesh(f'FCBookWorld_Edge{j}',[(a,b,-.9),(c0,d0,-.9),(c0,d0,.9),(a,b,.9)],[(0,1,2),(0,2,3)],[(0,0),(1,0),(1,1),(0,1)],'binding' if j==3 else 'page-edges'))
shape=N.bhkBoxShape();shape.radius=.02;shape.material.material=9
half=(6.25/7,8.5/7,.9/7);shape.dimensions.x,shape.dimensions.y,shape.dimensions.z=half;shape.minimum_size=min(half)
body=N.bhkRigidBody();body.shape=shape;body.mass=.35;body.motion_system=4;body.quality_type=3;body.collision_response=1;body.deactivator_type=2;body.solver_deactivation=1
body.havok_col_filter.layer=4;body.havok_col_filter_copy.layer=4;body.friction=.65;body.restitution=.03;body.penetration_depth=.015;body.linear_damping=.15;body.angular_damping=.2
for i in range(3):setattr(body.inertia,f'm_{i+1}{i+1}',body.mass*(half[(i+1)%3]**2+half[(i+2)%3]**2)/3)
col=N.bhkCollisionObject();col.target=wr;col.body=body;col.flags=1;wr.collision_object=col
for mesh_shape in world.get_global_iterator():
 if isinstance(mesh_shape,N.NiTriShape):rebuild_surface(mesh_shape)
with (MESH/'controls-book-world.nif').open('wb') as s:world.write(s)
def sr(tag,b):return tag.encode()+struct.pack('<H',len(b))+b
def z(s):return s.encode()+b'\0'
def rec(tag,b,form=0):return tag.encode()+struct.pack('<IIIIHH',len(b),0,form,0,15,0)+b
def group(tag,b):return b'GRUP'+struct.pack('<I',len(b)+24)+tag.encode()+struct.pack('<IHHHH',0,0,0,0,0)+b
model='FilthyCasual\\controls-book.nif';bounds=struct.pack('<6h',-13,-1,-1,13,17,1)
stat=rec('STAT',sr('EDID',z('FCControlsBookModel'))+sr('OBND',bounds)+sr('MODL',z(model)),0x01000801)
d=bytearray(204)
struct.pack_into('<Iff',d,0,1,1.,0.) # one hand melee, no attack reach
d[13]=255;d[41]=255
for off,val in [(28,75.),(60,1.),(64,1.),(88,1.),(92,1.),(100,0.),(116,0.)]:struct.pack_into('<f',d,off,val)
struct.pack_into('<I',d,56,0x41) # player only; not used in normal combat
struct.pack_into('<i',d,104,33);struct.pack_into('<i',d,120,-1);struct.pack_into('<I',d,164,255)
# Native inventory artwork, referenced from the player's Fallout textures BSA.
# Without ICON the Pip-Boy displays its "File not found" placeholder.
# WEAP uses ICON for the item card; do not add an unsupported book DESC field.
inventory_icon='interface\\icons\\pipboyimages\\items\\item_wasteland_guide.dds'
b=sr('EDID',z('FCKuposControls'))+sr('OBND',struct.pack('<6h',-7,-9,-1,7,9,1))+sr('FULL',z("Kupo's Controls"))+sr('MODL',z('FilthyCasual\\controls-book-world.nif'))+sr('ICON',z(inventory_icon))+sr('ETYP',struct.pack('<I',1))+sr('WNAM',struct.pack('<I',0x01000801))+sr('DATA',struct.pack('<IIfhB',0,100,0.,0,0))+sr('DNAM',d)+sr('CRDT',bytes(16))+sr('VNAM',struct.pack('<I',2))
header=sr('HEDR',struct.pack('<fII',1.34,2,0x802))+sr('CNAM',z('Filthy Casuals'))+sr('MAST',z('FalloutNV.esm'))+sr('DATA',bytes(8))
(OUT/'Filthy Casual Controls Book.esp').write_bytes(rec('TES4',header)+group('STAT',stat)+group('WEAP',rec('WEAP',b,0x01000800)))
from book_discovery_esp import add_discovery
esp_path=OUT/'Filthy Casual Controls Book.esp'
esp_path.write_bytes(add_discovery(esp_path.read_bytes()))
(OUT/'manifest.json').write_text(json.dumps({'pages':12,'spreads':6,'illustratedBackCover':True,'pdfPages':13,'weapon':'FCKuposControls','local_form':'800','source':'User-supplied KUPOkinz controls, 15 November 2026','original_assets':True,'page_frame':'x right; y up; z reader; left edge primary grip'},indent=2))
print(PDF);print(OUT)
