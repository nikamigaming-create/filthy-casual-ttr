"""Build the local chapter index from the reviewed private cuts."""
from pathlib import Path
from html import escape
from collections import Counter
import json, subprocess, re, zipfile
from xml.etree import ElementTree as ET
out=Path(__file__).resolve().parents[1]/'outputs'
groups="""FILTHY & comfort
Wrist-Boy FILTHY tab|Full-size Pip-Boy FILTHY tab|Quick settings|Seated height offset|Standing height toggle|Reset height|Grip engagement threshold|Grip release threshold|Articulated fingers
Light & movement
Walking deadzone|Walk-to-run threshold|Walking speed|Wrist-directed light|Beam brightness|Beam width|Beam range|Light color|Lamp position
Equipment
Weapon wheel|Aid wheel|Page through inventory|Touch selection|Center cap dismissal|Automatic inventory layout|Custom slots|Wheel profiles|Auto mouth use
Hands & controls
Holster previews|Holster markers|Holster layout profiles|Manual or automatic reload|Reload tutorial|Physical controls book|Controller remapping|Saved controller profiles|World HUD and dialogue panels
Driving
Vehicle-specific seat memory|Seat height|Sideways seat travel|Forward and back travel|Reset and cancel preview|Grip steering|Stick steering with knees|Accelerator and brake|Reverse
Mojave radio & passengers
Radio power|Station cycling|Station announcements|Engine audio|Arcade handling|Companion seating|Dog seating|Crash strength|Vehicle exit
Vertibird
Pilot seat memory|Physical cyclic|Physical collective|Stick flight controls|Lift|Yaw|Bank|Live nose camera|Landing
Creature riding & Eyebot
Brahmin and pack variants|Bighorners|Yao Guai|Nightstalkers|Giant radscorpions|Deathclaws|Eyebot flight and preview|Green snapshots|MP4 recording and playback
Prospector Saloon
Eight-ball|Nine-ball|Six-red snooker|Practice|Play against Sunny|Local two-player|Trick shots|Physical cue bridge|Pool VATS
Stakes & settlements
Rookie cue|Regular cue|Shark cue|Caps for winning|Free building|Construction with material costs|Category browsing|Item browsing|Preview and confirm
Fort & field command
Grip fine adjustment|Repeat placement|Faction recruitment|Guard posts|Allegiance settings|Field Kit orders|Command radio|Network pool shot exchange|Base layout exchange""".splitlines()
# IDs refer to coverage checks in this guide, not an upstream feature count.
shown={64:'RideBrahmin',66:'RideYao',33:'Book',13:'Light',9:'SteadyHands',31:'ReloadModes',32:'ReloadModes',2:'Settings',3:'Settings',65:'SteadyRide',1:'Wrist',70:'Wrist',42:'SteadyRimJeep',43:'SteadyRimJeep',56:'Flight',57:'Flight',58:'SteadyGlass',46:'Radio',47:'Radio',48:'Radio',49:'Jeep',50:'Jeep',59:'SteadyGlass',62:'SteadyGlass',74:'Nine',73:'Eight',75:'SixRed',76:'PracticeStroke',77:'SteadyTurnOpen',80:'SteadyTurnStroke',81:'SteadyTurnStroke',89:'Build',90:'Build',19:'Wheels',20:'Wheels',21:'Wheels',38:'Seat',39:'Seat',40:'Seat'}
shown.update({67:'RideNightstalker',69:'RideDeathclaw',68:'RideScorpion',78:'Local',79:'Trick',86:'Build',60:'SteadyGlass',61:'SteadyGlass',77:'SteadyTurnReply',84:'SteadyTurnStroke'})
shown.update({71:'SteadyPhoto',72:'SteadyReplay',85:'SplitScore',91:'SteadyAdjust',96:'SteadyOrders',97:'SteadyOrders'})
testedWheel={22:'WheelShark',23:'WheelClear',82:'WheelRookie',83:'WheelRegular'}
for feature,clip in testedWheel.items():
    if (out/f'FC-{clip}-Live.mp4').is_file():shown[feature]=clip
component={35:'Profile round trip',55:'Seat memory',24:'Inventory layout',26:'Slot profiles',45:'Reverse input',51:'Seat data',52:'Seat data',98:'Local peers',99:'Local peers'}
menus={i:sec for sec,ids in [(0,[31,32,36]),(4,[13,14,15,16,17,18]),(8,[4,5,6,7,8]),(11,[25,27,28,29,30]),(14,[34]),(17,[53,95])] for i in ids}
menus.update({9:13,10:13,11:13,12:13,33:6})
tested={67,22,3,37,41,42,43,44,54,56,57,58,63,76,81,85,87,88,92,93,94}
special={67:'Steering tested',98:'Needs two clients',99:'Diagnostic files only'}
tips=[
'Hold the right trigger and cycle categories with the right grip. The left grip goes back. Use QUICK for seated height and COMFORT for one-centimeter adjustments.',
'COMFORT adjusts walking response. LIGHT sets beam shape, reach and color. Lamp offsets move the source on your hand.',
'Hold the left thumbrest and double-tap the right for weapons. Reverse hands for aid. A or X pages through items. Use GEAR to fill six slots, save a profile and activate it.',
'Empty both hands before loading a holster layout. Save current stores eight positions. Hold both stick clicks for a second to open controller mapping.',
'Board a parked vehicle. X opens the seat prompt. Use FILTHY / QUICK to revisit it. Save your game to keep the vehicle-specific position.',
'Hold the right stick click for at least 0.7 seconds and release for power. Tap it to tune. Listen for Radio New Vegas, Mysterious Broadcast and Sierra Madre Broadcast.',
'The left lever controls lift. The right is the cyclic. B requests a landing. The original center terminal is the live forward camera.',
'Open Eyebot from QUICK or WORLD. Fly with the left stick, aim with the right and change height with the triggers. Park for a green snapshot or a recording. Recall and save, then open Clips to watch on your wrist. You can replay saved clips while the Eyebot is stowed. Creature behavior after dismount needs live checks.',
'Choose WORLD, then Pool match. Pick a rule set and opponent before the break. With Pool VATS on, brace the shaft with a light left trigger pull. Squeeze fully to lock the line. B unlocks. Aim along the cloth. The line assumes a medium stroke. You still have to strike the white ball. After a scratch, tap A to spot it or place it by hand.',
'Beat Sunny to earn a Rookie cue and 50 caps, a Regular cue and 150, or a Shark cue and 350. For construction open WORLD, Settlement builder. X and Y browse items. Hold left trigger with X or Y for categories.',
'Grip and move the right stick to turn or slide a preview. Release to park it. For radio orders choose WORLD, Troop command, Command radio. A guard requires a free slot and 10 food. Posting selects the next available guard. Native allegiance retains faction behavior. Remote layout exchange does not spawn a base or run battles.'
]
parts=['''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Filthy Casuals / Field guide</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0e1918;color:#f2e7cd;font:18px/1.42 Bahnschrift,Arial,sans-serif}main{max-width:1300px;margin:auto;padding:4vw}h1,h2{font-family:Impact,Arial,sans-serif;letter-spacing:1px;font-weight:400;text-transform:uppercase}h1{font-size:clamp(40px,6vw,80px);line-height:1.1;margin:12px 0}h2{font-size:30px}p{max-width:760px;color:#bfcebd}small,b,a{color:#ffbf59}small,b{font:16px Consolas,monospace}article{display:grid;grid-template-columns:minmax(340px,1fr) 1fr;gap:4vw}aside{align-self:start;position:sticky;top:20px}video{background:#000;width:100%;max-height:62vh}button,input,select{background:#1c3430;color:#f8edd7;border:1px solid #557766;padding:10px;font:inherit;max-width:100%}button{cursor:pointer;color:#abedb6}button:hover,button:focus{background:#345448}section{margin:18px 0 36px}div.row{display:flex;align-items:center;gap:12px;border-top:1px solid #39544b;padding:12px 0}span{flex:1}em{font:15px Consolas;color:#a5b9ad;text-align:right}div[hidden]{display:none}nav{display:flex;gap:8px;flex-wrap:wrap}@media(max-width:850px){article{display:block}aside{position:static}}
header{background:#0e1918 url(Filthy-Saloon.png) right center/contain no-repeat;aspect-ratio:5;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;padding:4%;margin-bottom:20px}header h1{font:700 clamp(26px,6vw,88px)/.92 'Agency FB',Impact,sans-serif;color:#ffda91}details{padding:12px 0;border-top:1px solid #48655a}summary{cursor:pointer;color:#ffca78;font-weight:bold}li{margin:8px 0}li button{font-size:15px;margin-right:8px}li small{display:block;font:16px/1.3 Bahnschrift,Arial;color:#bfcebd}
</style><main><header><small>astr0n1c</small><h1>Field Guide</h1></header>
<article><aside><video controls playsinline id=v src="FC-Crossing-Exchange.mp4"></video><h2 id=now>The Crossing</h2>
<nav><button data-film="Ranger" data-label="The Ranger">Ranger short</button><button data-film="Crossing-Exchange">Full showcase</button></nav>
<p>Pick a chapter or open a menu below. Turn on Weapon tutorials in QUICK to switch to Manual. Select Automatic to put the guide away.</p>
<p>For driving, try X when boarding or choose Adjust seat under FILTHY / QUICK. Left stick slides, right adjusts height. A saves and B cancels. Hold and release the right stick click for radio power. Tap it to tune.</p></aside>
<div><nav><input id=q placeholder="Find a feature" aria-label="Find a feature"><select id=filter aria-label="Filter by status"><option value="">All checks</option><option value="clip">Has footage</option><option value="menu">Menu only</option><option value="test">Tested</option><option value="component">Component checks</option><option value="open">Needs footage</option></select></nav>''']
if (out/'FC-Watchpost-Live.mp4').exists():
    parts[0]=parts[0].replace('</button></nav>', '</button><button data-film="Watchpost-Live">Tour the test base</button></nav>')
for movie,label in [('Heavy-Impact','Heavy throws'),('Heavy-Throws-All','All throws'),('SteadyGlass-Live','Inside the Vertibird'),('SteadyRimJeep-Live','Full throttle'),('Book-Live',"Kupo’s book"),('LightMenu-Live','Adjust the beam'),('Light-Guide','Compare beams'),('SteadyAuto-Live','Automatic reload'),('SteadyTurnOpen-Live','Sunny breaks'),('SteadyTurnStroke-Live','Your turn'),('SteadyTurnReply-Live','Sunny replies'),('BeamMidnight-Live','Midnight'),('BeamNeon-Live','Light colors'),('World-Live','Settlements and factions')]:
    if (out/f'FC-{movie}.mp4').is_file():
        parts[0]=parts[0].replace('</button></nav>',f'</button><button data-film="{movie}" data-label="{label}">{label}</button></nav>',1)
if (out/'FC-Light-Guide.mp4').exists():
    shown.update({i:'BeamShape' for i in [14,15]})
    shown.update({16:'BeamReach',17:'BeamColor',18:'BeamMount'})
if (out/'FC-BeamMidnight-Live.mp4').is_file():shown[13]='BeamMidnight'

with zipfile.ZipFile(out/'Filthy-Casuals-TTR-1.2-Gameplay-QA.zip') as z:
    modules=ET.fromstring(z.read('fomod/ModuleConfig.xml')).findall('.//plugins/plugin')
source=(out.parent/'field_menu_model.hpp').read_text()
tabs=re.split(r'strcpy_s\(v.title, "FILTHY / (\w+)"\);',source)
index=['<h2>In the box</h2>',f'<details><summary>Installer &nbsp; / &nbsp; {len(modules)} options</summary><ol>']
for m in modules:
    index.append('<li>'+escape(m.get('name'))+'</li>')
index.append('</ol></details>')
links={'QUICK':('Quick',5,9),'FLASHLIGHT':('Comfort',1,5),'COMFORT':('Comfort',9,13),'GEAR':('Gear',1,5),'CONTROLS':('Gear',9,9),'WORLD':('Gear',13,17)}
total=0
for tab,block in zip(tabs[1::2],tabs[2::2]):
    film,t1,t2=links[tab]
    rows=re.findall(r'add\(RowId::.*?\);',block,re.S)
    total+=len(rows)
    index.append(f'<details><summary>{tab.title()} &nbsp; / &nbsp; {len(rows)}</summary><ol>')
    for n,row in enumerate(rows):
        fields=re.findall(r'"([^"]*)"',row)
        name,hint=map(escape,[fields[0],fields[-1]])
        f,start=film,t1 if n<7 else t2
        if name=='Controls book':f,start='Book',1
        if name=='Adjust seat':f,start='Seat',1
        if name in ('Reload mode','Weapon tutorials'):f,start='ReloadModes',1
        if name=='Wrist flashlight':f,start='Light',0
        if name=='Articulated fingers':f,start='SteadyHands',1
        if name in ('Controller bindings','Edit controller bindings'):f,start='Layouts',16
        if name=='Edit wheel slots':f,start='Layouts',5
        if name=='Troop command':f,start='SteadyOrders',2
        if name=='Settlement builder':f,start='World',20
        button=f'<button data-film="{f}-Live" data-start="{start}" data-label="{name}">View</button>' if name!='Installed modules' and (out/f'FC-{f}-Live.mp4').exists() else ''
        if tab=='FLASHLIGHT' and n and (out/'FC-Light-Guide.mp4').exists():
            at=[0,11.35,8.75,13.95,3.59,16.5,19.12,21.7][n]
            button=f'<button data-film="Light-Guide" data-start="{at}" data-label="{name}">Compare</button>'
        index.append(f'<li>{button}{name}<small>{hint}</small></li>')
    index.append('</ol></details>')
print('Menu rows',total,'installer',len(modules))
index.append('<details><summary>Inside the menus</summary>')
for group,entries in [
    ('Wheels','Weapon and aid profiles | Automatic | Slots 1–6 | Inventory pages | Clear slot | Save profile | Use profile'),
    ('Eyebot','Deploy | Live view | Hold position | Snapshots | Record | Save | Clips | Playback | Delete | Stow'),
    ('Pool','Next game | Play with | Start new rack | End match | Sunny skill | Shot mode | Pool VATS | Front trigger lock | Chalk and eraser'),
    ('Settlements','Build and place | Browse pieces | Free building | Settlers and jobs | Who’s Who | Rival factions | Troop command | Mod messages'),
    ('Factions','Mojave groups | Capital Wasteland groups | All factions | Compare factions | Recruit to fort | Place guard post | Resume fort duty'),
    ('Work orders','Assign a job | Call over | Send to work | Command radio | Move a marker'),
    ('Controls','Choose a slot | Edit bindings | Confirm | Save profile | Load profile | Reset mode')]:
    index.append(f'<h3>{group}</h3><p>{entries}</p>')
index.append('</details>')
index.append('<p>Available options depend on your install and where you are. Adjust seat appears on board.</p><h2>Field checklist</h2>')
parts[0]=parts[0].replace('<div><nav><input','<div>'+''.join(index)+'<nav><input')
chapters=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_chapters','-of','json',str(out/'FC-Crossing-Exchange.mp4')]))['chapters']
prize=next((ch['start_time'] for ch in chapters if ch['tags']['title']=='Nine-ball winnings'),None)
i=0
for title,row in zip(groups[::2],groups[1::2]):
    parts.append(f'<section><h2>{escape(title)}</h2><p>{escape(tips[i//9])}</p>')
    for feature in row.split('|'):
        i+=1
        clip=shown.get(i)
        if clip and (out/f'FC-{clip}-Live.mp4').exists():
            status=f'<button data-film="{clip}-Live" data-start="{7.5 if clip=="Wrist" else 0}">Play</button>'
            if i==85 and prize:status=f'<button data-film="Crossing-Exchange" data-start="{prize}" data-label="Nine-ball winnings">Final tally</button>'
            if i in (78,79):status=status.replace('>Play<','>Rack only<')
            if i in (82,83,84):status=status.replace('>Play<','>Equipped<')
            mode='clip'
        elif i in component:
            mode='component'
            status='<em>'+component[i]+' (test)</em>'
        elif i in menus and (out/'FC-Settings-Live.mp4').exists():
            film='Comfort' if i in (9,10,11,12) else 'Gear' if i==33 else 'Settings'
            status=f'<button data-film="{film}-Live" data-start="{menus[i]}">Menu</button>'
            mode='menu'
        else:
            mode='test' if i in tested else 'open'
            status='<em>'+special.get(i,'Tested' if i in tested else 'Unfilmed')+'</em>'
        parts.append(f'<div class=row data-state="{mode}"><b>{i:02}</b><span>{escape(feature)}</span>{status}</div>')
    parts.append('</section>')
assert i==99
options=[]
for ch in chapters:
    t=float(ch['start_time'])
    title=escape(ch['tags']['title'])
    options.append(f'<option value="{t}">{int(t)//60}:{int(t)%60:02} &nbsp; {title}</option>')
parts[0]=parts[0].replace('</nav>', '<select id=jump aria-label="Jump to a chapter"><option value="">Jump to chapter</option>'+''.join(options)+'</select></nav>',1)
if (out/'FC-Heavy-Throws-All.mp4').is_file():
    marks=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_chapters','-of','json',str(out/'FC-Heavy-Throws-All.mp4')]))['chapters']
    choices=''.join(f'<option value="{ch["start_time"]}">{escape(ch["tags"]["title"])}</option>' for ch in marks)
    parts[0]=parts[0].replace('</nav>', '<select id="throws" aria-label="Find a throw"><option value="">Jump to a throw</option>'+choices+'</select></nav>',1)
    parts[0]=parts[0].replace('</aside>', '<p><b>Heavy throws</b> &nbsp; Bright flashes. In WORLD choose Stock or Prime. Grab one loose heavy round. Prime changes the mini nuke effect. Impact required sets how hard the hit must be. Gentle drops stay inert.</p></aside>')
counts=Counter(x.split('data-state="')[1].split('"')[0] for x in parts if 'data-state="' in x)
parts[0]=parts[0].replace('<h2>Field checklist</h2>',f'<h2>Field checklist</h2><p><b>{counts["clip"]} with related footage &nbsp; / &nbsp; {counts["menu"]} menu only &nbsp; / &nbsp; {counts["test"]} sim checks &nbsp; / &nbsp; {counts["component"]} component checks &nbsp; / &nbsp; {counts["open"]} open</b></p>')
parts.append('''</div></article></main><script>
const v=document.querySelector('video'),q=document.querySelector('input'),f=document.getElementById('filter');
const jump=document.getElementById('jump');
function playFilm(film,start,title){
  v.src='FC-'+film+'.mp4';
  v.onloadedmetadata=()=>{v.currentTime=Number(start||0)};
  document.getElementById('now').textContent=title;
  v.play();
  if(innerWidth<851)v.scrollIntoView();
}
const throws=document.getElementById('throws');
if(throws)throws.onchange=()=>{if(throws.value)playFilm('Heavy-Throws-All',throws.value,throws.selectedOptions[0].textContent);throws.value=''};
jump.onchange=()=>{if(jump.value)playFilm('Crossing-Exchange',jump.value,'The Crossing');jump.value=''};
for(const b of document.querySelectorAll('button'))b.onclick=()=>playFilm(b.dataset.film,b.dataset.start,b.dataset.label||b.closest('.row')?.querySelector('span').textContent||(b.dataset.film==='Watchpost-Live'?'Test base':'The Crossing'));
q.oninput=f.onchange=()=>{for(const s of document.querySelectorAll('section')){
for(const r of s.querySelectorAll('.row'))r.hidden=!!((f.value&&f.value!==r.dataset.state)||!(s.querySelector('h2').textContent+r.textContent).toLowerCase().includes(q.value.toLowerCase()));
s.hidden=!s.querySelector('.row:not([hidden])')}}
</script></html>''')
(out/'FC-Field-Guide.html').write_text(''.join(parts),encoding='utf-8')
