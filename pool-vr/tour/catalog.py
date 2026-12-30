'''Stable local IDs shared by the setup recipe, table menus, payout and player guide.'''
from dataclasses import dataclass
from pathlib import Path
import csv
import json
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ESP='FC Table Tour.esp'
STAKES='Filthy Sunny Stakes.esp'
KIT='Filthy Casual Pool Equipment.esp'
BASE='Pool Table Minigame.esp'
MASTERS={'NV':'FalloutNV.esm','DC':'Fallout3.esm'}
LEVELS=('Rookie','Regular','Shark')
DAMAGE=(16,20,25)
CAPS=(50,150,350)

def check(ok,why):
    if not ok:raise ValueError(why)

def rows(source):
    with (HERE/source).open(encoding='ascii',newline='') as f:
        yield from csv.DictReader(f,delimiter='|')

@dataclass(frozen=True)
class Room:
    number:int
    stop:str
    title:str
    cell:str
    origin:str
    tables:tuple
    enabled:bool

    def source(self):
        return {'Mojave':MASTERS['NV'],'Repair':MASTERS['DC'],'New':ESP}[self.origin]

@dataclass(frozen=True)
class Rival:
    number:int
    stop:str
    cell:str
    region:str
    reference:int
    name:str
    level:int
    prize:str
    availability:str

    @property
    def owner(self):
        return MASTERS[self.region]

    def reward(self,level=None):
        level=self.level if level is None else level
        check(level in range(3) and (self.number==1 or level==self.level),'Unexpected skill')
        sunny=self.number==1
        return dict(plugin=STAKES if sunny else ESP,form=0x800+(level if sunny else self.number),
            cue=f"Sunny's {LEVELS[level]} Cue" if sunny else self.prize,skill=LEVELS[level],
            damage=DAMAGE[level],caps=CAPS[level],key=f'_FC_TourWon{self.number:03d}_{level if sunny else 0}')

    @property
    def prizes(self):
        return [self.reward(i) for i in (range(3) if self.number==1 else (self.level,))]

def read():
    rooms=[Room(int(t['number']),t['stop'],t['title'],t['cell'],t['origin'],
                tuple(int(a,16) for a in t['tables'].split(',') if a),bool(int(t['enabled']))) for t in rows('rooms.psv')]
    people=[Rival(int(t['number']),t['stop'],t['cell'],t['region'],int(t['reference'],16),t['name'],int(t['level']),
                  t['prize'],t['availability']) for t in rows('opponents.psv')]
    dest={r.stop:r for r in rooms}
    check(len(dest)==len(rooms) and len({r.number for r in rooms})==len(rooms),'Duplicate location')
    check(len({(r.source(),t) for r in rooms for t in r.tables})==sum(len(r.tables) for r in rooms),'Duplicate table')
    check([a.number for a in people]==list(range(1,1+len(people))) and len(people)<256,'Non-contiguous or oversized roster')
    check(len({(r.owner,r.reference) for r in people})==len(people),'Repeat actor')
    check([r.reference for r in people[:3]]==[0x104E85,0x104C80,0x104C79] and
          all(r.stop=='gs' and r.region=='NV' for r in people[:3]),'Changed guest routes')
    for r in rooms:
        check(r.origin in ('Mojave','New','Repair') and 0<r.number<256 and
              re.fullmatch('[a-z]+',r.stop) and re.fullmatch('[a-zA-Z0-9]+',r.cell),r.stop)
        check(not r.enabled or r.tables,'No table at '+r.stop)
        if r.origin=='New' and r.enabled:check(r.tables==(0x1000+r.number,),r.title)
    for r in people:
        check(r.cell==dest[r.stop].cell and r.region in MASTERS and 0<r.reference<0x1000000,r.name)
        check(r.level in range(3) and r.availability in ('local','conditional','story','visitor'),r.name)
        check(not any(c in r.name+r.prize for c in '%|\n\r') and '"' not in r.prize,r.name)
    all_prizes=[p for r in people for p in r.prizes]
    for key in ('key','cue'):
        check(len({p[key].casefold() for p in all_prizes})==len(all_prizes),'Duplicate prize '+key)
    check(len({(p['plugin'],p['form']) for p in all_prizes})==len(all_prizes),'Duplicate weapon')
    return dest,people

def audit_records(people,actors):
    indexed={(a['ref'][0],a['ref'][1]):a for a in actors}
    for r in people:
        a=indexed.get((r.owner.lower(),r.reference))
        check(a and a['persistent'] and a['name']==r.name and a['race'] and 'child' not in a['race'].lower(),
              'Check placed actor '+r.name)
        check(r.availability=='visitor' and r.number in (2,3) or a['room'][0]==r.cell,r.name+' changed room')
        check(a['initialOff']==(r.availability=='story') and a['cond']==(r.availability=='conditional'),r.name+' changed story conditions')

if __name__=='__main__':
    rooms,people=read()
    audit_records(people,json.loads((ROOT/'work/release-audit/local-npcs.json').read_text())['actors'])
    print('Placed candidates',len(people),'prizes',sum(len(r.prizes) for r in people),
          'active stops',sum(r.enabled for r in rooms.values()),'seats',sum(rooms[r.stop].enabled for r in people))
