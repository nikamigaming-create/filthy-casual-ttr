"""Publish a standalone index of local metadata, without meshes or game files."""
from pathlib import Path
import csv,json,sys

def build(folder,destination):
    def read(name):
        with (folder/name).open(encoding="utf-8-sig") as source:
            return list(csv.DictReader(source))
    plans,rooms=read("catalog.csv"),read("interiors.csv")
    by_model={}
    for row in plans:
        if row["Status"]=="Included":
            by_model.setdefault(row["Model"].casefold(),[]).append(row)
    pieces=[]
    for key,variants in sorted(by_model.items()):
        p=variants[0]
        pieces.append([p["Model"].split("\\")[-1][:-4],p["Model"],
            " / ".join(r["Palette"]+" #"+r["Item"] for r in variants),
            " / ".join(r["Scrap"] for r in variants)," / ".join(r["Plan"] for r in variants),
            ", ".join(r["Editor ID"] for r in variants)])
    data=[pieces, [[r["Interior"] or "(unnamed)",r["Editor ID"],r["Source form"],r["Winning plugin"]] for r in rooms],
          [[r["Model"],r["Status"],r["Source form"]] for r in plans if not r["Palette"]]]
    destination.write_text(PAGE.replace("/*DATA*/",json.dumps(data).replace("<",r"\u003c")),encoding="utf8")

PAGE="""<!doctype html><html lang=en><meta charset=utf-8><title>Construction inventory</title>
<style>
body{font:16px/1.45 system-ui;background:#101916;color:#f4efdd;margin:4vw}h1{margin:.3em 0}
small,th{color:#98dab2;letter-spacing:.08em}p{max-width:78ch;color:#c5cfc4}
button,input,select{padding:.65em;margin:.3em;border:1px solid #648675;background:#192d25;color:inherit;font:inherit;border-radius:5px}
input{width:min(24em,75vw)}button:enabled{cursor:pointer}button:disabled{opacity:.45}
table{width:100%;border-collapse:collapse;margin:1em 0;font-size:.9em}td,th{text-align:left;border-bottom:1px solid #395043;padding:.6em;overflow-wrap:anywhere}
th{position:sticky;top:0;background:#143125}tr:hover{background:#213b30}td:first-child{color:#ffce82}#total{margin:.7em}
</style><small>TTWVR &nbsp; / &nbsp; PRIVATE PLAYTEST</small><h1>Construction inventory</h1>
<select aria-label="Index" id="mode"><option>Unique models</option><option>Interior cells</option><option>Excluded records</option></select>
<input id="q" type=search placeholder="Search by name, path, palette or ID" aria-label="Search">
<select id="filter" aria-label="Palette"><option value="">All palettes</option></select><p id="info"></p>
<button id="prev">Previous</button><span id="total"></span><button id="next">Next</button>
<table><thead id="head"></thead><tbody id="rows"></tbody></table>
<script>
const data=/*DATA*/, $=id=>document.getElementById(id),mode=$('mode'),pick=$('filter');
const palettes=r=>r[2].split(' / ').map(x=>x.split(' #')[0]);
for(const cat of [...new Set(data[0].flatMap(palettes))].sort())pick.add(new Option(cat,cat));
let start=0;
function row(parent,values,tag){
 const tr=parent.insertRow();for(const value of values){const cell=document.createElement(tag);cell.textContent=value;tr.append(cell)}
}
function render(to=0){
 const i=mode.selectedIndex,terms=$('q').value.toLowerCase().split(/ +/);
 pick.hidden=i!==0;
 $('info').textContent=['Each model appears once. Multiple entries indicate variants such as storage and scenery. Numbers refer to free build. Prices are in scrap for paid plans. Kits, shells and props require individual placement checks.','These are original game locations, including test rooms and levels. Several rooms can share one exterior. This list does not imply a working entrance or a buildable copy.','These candidates were left out of the generated build palettes.'][i];
 const list=data[i].filter(r=>(i||!pick.value||palettes(r).includes(pick.value))&&terms.every(t=>r.join(' ').toLowerCase().includes(t)));
 start=Math.max(0,to);$('prev').disabled=!start;$('next').disabled=start+80>=list.length;
 $('total').textContent=(list.length?start+1:0)+' – '+Math.min(start+80,list.length)+' of '+list.length.toLocaleString();
 $('head').replaceChildren();$('rows').replaceChildren();
 row($('head'),[['Model','Path','Palette and item','Scrap','Plan','Source ID'],['Interior','Editor ID','Source form','Winning plugin'],['Model','Reason','Source form']][i],'th');
 for(const r of list.slice(start,start+80))row($('rows'),r,'td')
}
$('prev').onclick=()=>render(start-80);$('next').onclick=()=>render(start+80);
for(const x of [mode,pick,$('q')])x.oninput=()=>render();render()
</script></html>"""
if __name__=="__main__":build(Path(sys.argv[1]),Path(sys.argv[2]))
