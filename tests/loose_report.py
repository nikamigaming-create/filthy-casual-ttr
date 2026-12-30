"""Small offline view of native cue handoffs and right-hand pose recovery."""
from html import escape
import json
import math


def render_wall(d):
    wall=d['wall']
    trials=wall['trials']
    traces=[]

    def add(title,name,part):
        rows=part.get('samples',[])
        if not rows:return
        if (any(len(r)!=4 or any(not math.isfinite(x) or x<0 for x in r) for r in rows) or
                any(a[0]>b[0] for a,b in zip(rows,rows[1:]))):
            raise ValueError('Invalid wall cue telemetry')
        traces.append((title,name,rows))

    names={'strike':'Direct shot','loss':'Left grip lost','pause':'Frame pause'}
    for k,t in wall.get('controls',{}).items():
        action='Empty hands' if t['stage']=='empty' else 'Holding the cue'
        for label,msg in [('fixed after pause','after the pause'),('fixed still','before the pause')]:
            if label in t:add(f'{action} · {msg}',k,t[label])
    for k,t in wall.get('drift',{}).items():
        item=names[t['stage']]+(' · shot completed' if t['passed'] else ' · attempt stopped')
        add(item,k,t)
    traces.sort(key=lambda item:-max(r[3] for r in item[2]))
    motion=''
    script=''
    if traces:
        cap=max(100,100*math.ceil(max(max(r[1:]) for _,_,rows in traces for r in rows)/100))
        options=''.join(f'<option value="{i}" data-trial="{escape(k,quote=True)}">{i+1:02} · {escape(t)}</option>'
                        for i,(t,k,_) in enumerate(traces))
        data=json.dumps([rows for _,_,rows in traces],allow_nan=False,separators=(',',':'))
        motion=f"""<h2>What moved after tracking returned?</h2>
<p>The simulator reports the controller pose. TTWVR reports its own grip point.
The game also reports the palm on the visible character. Each line measures the distance from that point's starting position.</p>
<section><label for="take">Compare the right hand</label>
<select id="take">{options}</select>
<p id="trial"></p>
<div class="grid" id="peaks"></div>
<svg id="graph" role="img" aria-label="Movement in millimetres by elapsed time" viewBox="0 0 720 268"></svg>
<label for="sample">Inspect a sample</label>
<input type="range" id="sample" value="0" min="0" step="1">
<output for="take sample" id="reading" aria-live="polite"></output>
</section>
<p>The pauses held the game between frames for about 1.25 seconds. Times on each chart start at observation or recovery.
The short lines connect measured samples. They cannot show what happened between frames.
The interruption trials end when the cue settles or the test stops. The empty-hand and held-cue controls use fixed observation periods.</p>"""
        script="""<script>
const runs=DATA,topMm=LIMIT,names=['Controller','Native grip','Palm'],colors=['#9ff3b4','#8dc6f6','#ffbd79'];
const byId=id=>document.getElementById(id),slider=byId('sample'),chart=byId('graph'),choice=byId('take');
const runsAt=()=>runs[Number(choice.value)],width=635;
let x;
function pick() {
 const r=runsAt()[Number(slider.value)];
 byId('reading').textContent=(r[0]/1000).toFixed(3)+' s  ·  '+names.map((n,k)=>n+' '+r[k+1].toFixed(1)+' mm').join('  ·  ');
 byId('pos').setAttribute('transform','translate('+x(r[0])+',0)');
}
function draw() {
 const rows=runsAt(),end=Math.max(1,rows[rows.length-1][0]);
 byId('trial').textContent="Run "+choice.selectedOptions[0].dataset.trial+" · peak travel";
 const y=m=>222-202*m/topMm;
 x=t=>56+width*t/end;
 let s='';
 for(let i=0;i<=4;i++){
  const v=i*topMm/4;
  s+='<path stroke="#3d584e" d="M56 '+y(v)+'h635"/><text x="46" y="'+(y(v)+5)+'" text-anchor="end">'+v+'</text>';
 }
 for(let i=0;i<=4;i++){
  const t=end*i/4;
  s+='<text x="'+x(t)+'" y="253" text-anchor="middle">'+(t/1000).toFixed(2)+'s</text>';
 }
 const peaks=names.map((_,k)=>Math.max(...rows.map(r=>r[k+1])));
 byId('peaks').innerHTML=names.map((n,k)=>'<div style="color:'+colors[k]+'">'+n+'<br><strong>'+peaks[k].toFixed(1)+' mm</strong><small> peak</small></div>').join('');
 for(let k=2;k>=0;k--){
  const points=rows.map(r=>x(r[0])+','+y(r[k+1])).join(' ');
  s+='<polyline points="'+points+'" fill="none" stroke="'+colors[k]+'" stroke-width="3" stroke-linejoin="round"'+(k===1?' stroke-dasharray="8 4"':'')+'/>';
 }
 chart.innerHTML=s+'<path id="pos" stroke="white" d="M0 10v222"/>';
 slider.max=rows.length-1;
 slider.value=rows.findIndex(r=>r[3]===peaks[2]);
 pick();
}
function move(e) {
 let t=chart.getBoundingClientRect(),a=(e.clientX-t.left)*720/t.width,rows=runsAt();
 slider.value=rows.reduce((k,v,i)=>Math.abs(x(v[0])-a)<Math.abs(x(rows[k][0])-a)?i:k,0);
 pick();
}
choice.onchange=draw; slider.oninput=pick; chart.onpointermove=move; chart.onpointerdown=move; draw();
</script>""".replace('DATA',data).replace('LIMIT',str(cap))
    rows=''.join(f"""<tr><th scope="row">{t['slot']+1}</th><td>{names[t['action']]}</td>
<td>{t['aimMm']:.1f} mm</td><td>{t['hp']:.0f}</td><td><code>{t['ref']:08X}</code></td></tr>"""
                 for t in sorted(trials.values(),key=lambda item:(item['slot'],item['action'])))
    missed=''.join(f'<li>{escape(label)} <code>{escape(k)}</code></li>'
                   for k in wall['incomplete'] for label in [wall.get('stops',{}).get(k,'Run interrupted.')])
    links=''.join(f'<a class="play" href="{escape(clip["file"],quote=True)}">Watch the stereo handoff · {clip["seconds"]} s ↗</a>'
                  for clip in wall['media'])
    state='Hold' if wall['incomplete'] or wall['unstable'] else 'Checked'
    archive=escape(d['packages']['archive']['sha256'][:10])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Filthy Casuals · Wall cue tracking</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#0b1a19;color:#eee6ce;font:17px/1.55 system-ui,sans-serif}}
main{{width:min(91vw,860px);margin:24px auto 5rem;border-top:5px solid #fcce85}}
nav,.grid{{display:flex;align-items:baseline;gap:1em;flex-wrap:wrap;justify-content:space-between}}
nav,code,label,output,.grid{{font:600 .88em/1.6 ui-monospace,Consolas,monospace}}
nav{{margin:1rem 0 2.4rem;text-transform:uppercase;letter-spacing:.05em;color:#fcce85}}
h1,h2{{line-height:1.14;letter-spacing:-.035em;margin:1.4em 0 .5em}}
h1{{font-size:clamp(34px,6vw,65px);margin-top:.3em}}
p{{color:#cbdbd2;max-width:75ch}}a{{color:#bcf396;text-underline-offset:.24em}}
.play{{display:inline-block;padding:.5em 0}}a:focus-visible,select:focus-visible,input:focus-visible{{outline:3px solid #fff}}
section,.scroll{{padding:clamp(10px,3vw,22px);border:1px solid #465d53;border-radius:.4em;background:#102523}}
select{{background:#0a1918;border:1px solid #86ab9a;color:white;padding:.65em;font:inherit}}
input,select,output{{display:block;width:100%;margin:.5em 0 1em}}input{{accent-color:#adf8a3}}
output{{min-height:3em;margin-bottom:0}}.grid{{gap:.5em}}
strong{{font-size:1.33em}}svg{{display:block;width:100%;margin:1.25em 0;cursor:crosshair}}
text{{font:16px Consolas,monospace;fill:#dfede1}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;white-space:nowrap;width:100%}}
td,th{{text-align:left;border-bottom:1px solid #364f46;padding:.48em .65em .48em 0}}
details{{margin-top:1.6em;overflow-wrap:anywhere}}summary{{color:#fcce85;cursor:pointer}}
@media(max-width:550px){{.grid small{{display:none}}.grid{{font-size:12px}}strong{{font-size:1.04em}}text{{font-size:19px}}select{{font-size:14px}}td,th{{font-size:13px;white-space:normal;padding:.52em .3em}}td code{{font-size:12px}}.scroll{{padding:5px}}}}
</style></head><body><main>
<nav><a href="Start.html">← Filthy Casuals</a><span>XR SIM / TTWVR 1.3.1</span></nav>
<h1>Wall cue tracking</h1>
<strong style="color:#fcce85">{state} &nbsp; / &nbsp; Build {archive}</strong>
<p>Each wall cue moved from a left-hand catch to both hands, then to the right hand for a stroke.
The tests followed the original object all the way to release. During the successful interruption trials, a held trigger could not fire a shot until the player released it and squeezed again.</p>
{links}
{motion}
<h2>Completed strokes at the Prospector</h2>
<p>Aim measures how far the projected shaft missed the ball centre before squeezing. Health was 200 at the start of these trials. The last column identifies the prop within the test load order.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Wall cue test results"><table>
<thead><tr><th>Slot</th><th>Test</th><th>Aim</th><th>End HP</th><th>Object</th></tr></thead><tbody>{rows}</tbody></table></div>
<details open><summary>Incomplete attempts · {len(wall['incomplete'])}</summary><ol>{missed}</ol></details>
<p>The comparisons cover the loose objects beside the jukebox. An equipped weapon uses a different control path.
This test does not establish that a dropped cue returns to the wall.</p>
<p><a href="Readiness.json">Measurement data</a> &nbsp; · &nbsp; <a href="../../docs/QA-131.md">Repeat the test</a></p>
</main>{script}</body></html>"""
