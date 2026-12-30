'''Read named, placed actor references for QA from the user's own active plugins.'''
import json
from pathlib import Path
from pool_venues import inputs, plugin, fields, body, uid, txt

def scan():

    mo=Path('D:/TTWVR/Filthy Flashlight')
    paths=list(inputs(mo,'FC Core Plus 1.3',Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data')))
    npcs,placed,rooms,races={}, {}, {}, {}
    for src in paths:
     for tag,key,flags,parents,form,raw in plugin(src,(b'NPC_',b'RACE',b'CELL',b'WRLD')):
      if tag not in (b'NPC_',b'RACE',b'ACHR',b'CELL'): continue
      if flags&32:
       {b'NPC_':npcs,b'ACHR':placed,b'CELL':rooms,b'RACE':races}[tag].pop(key,None)
       continue
      d=dict(fields(body(*raw)))
      name,edid=map(lambda k:txt(d.get(k,b'')),(b'FULL',b'EDID'))
      if tag==b'CELL':rooms[key]=[edid,name]
      elif tag==b'RACE':races[key]=edid
      elif tag==b'NPC_':
       npcs[key]=(name,edid,form(uid(d[b'RNAM'])) if b'RNAM'in d else None,uid(d.get(b'ACBS',bytes(4))))
      else:
       parent={i:form(uid(v)) for i,v in parents if i in(1,6)}
       placed[key]=dict(ref=key,actor=edid,cell=parent.get(6),base=form(uid(d[b'NAME'])),initialOff=bool(flags&0x800),persistent=bool(flags&0x400),cond=b'XESP'in d)
    rows=[]
    for k,p in placed.items():
     if p['base'] not in npcs:continue
     name,edid,race,fl=npcs[p['base']]
     if not name:continue
     rows.append(dict(p,name=name,edid=edid,race=races.get(race,''),room=rooms.get(p['cell'],[]),flags=fl,essential=bool(fl&2),female=bool(fl&1)))
    return dict(actors=rows,rooms=list(rooms.items()))

if __name__=='__main__':
    data=scan()
    dest=Path('work/release-audit/local-npcs.json').absolute()
    if dest.resolve()!=dest:raise ValueError('Unexpected destination')
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(data))
    print('Named placements',len(data['actors']))
