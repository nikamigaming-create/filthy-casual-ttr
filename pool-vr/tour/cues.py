"""Style and balance for the named rewards. No live or local form IDs move.
The house cue and loose saloon equipment have no maker and no power unit.
"""
from dataclasses import dataclass
from .catalog import check, LEVELS


@dataclass(frozen=True)
class Mechanism:
    title: str
    trim: str
    light: str
    trim2: str
    bonus: int
    crit: int
    description: str


# Damage is the weapon's native DATA field, before condition, skill and armor.
# The critical damage is a separate CRDT field. A high base has less critical
# bonus. No extra DamageAV calls, forced hits, projectiles or scripted deaths.
UNITS={
    'laser':Mechanism('Glass laser','599aa2','78faff','ece3b3',0,18,
          'A cold beam ends on a glass ferrule. A narrow guide stays lit during play.'),
    'plasma':Mechanism('Plasma','a1b755','6cff38','192d2a',3,14,
          'Green discharge coils sit inside a pressure bottle.'),
    'air':Mechanism('Air hammer','cf9436','ffdb75','244045',4,11,
          'A sliding ram sits between a brass cylinder and a vented crown.'),
    'spike':Mechanism('Spurs','a63334','ff533b','e1c784',5,9,
          'Steel teeth extend around the ferrule. They retract at the table.'),
    'flame':Mechanism('Burner','bc5436','ff922d','f4db83',2,16,
          'A caged pilot light feeds three jets around the striking end.'),
    'arc':Mechanism('Arc tube','84719b','be8cff','cbd0ce',1,17,
          'A violet discharge bridges the two electrodes in a glass tube.')
}
# Explicit assignments survive changes in the menu order. Spike and glass
# assemblies need different sockets. They are fitted here, not crafted in-game.
FITS={
    'laser':(5,12,15,18,26,28,38,42,47,54,61,68,70,76,79),
    'plasma':(3,11,17,27,31,37,45,52,58,65,71,78,83),
    'air':(4,14,16,19,25,35,41,48,53,62,64,67,74,82),
    'spike':(7,8,10,21,32,36,46,51,56,60,69,75,81,84),
    'flame':(2,6,13,24,33,40,44,49,55,59,63,72,77,80),
    'arc':(9,20,22,23,29,30,34,39,43,50,57,66,73)
}
BY_SEAT={n:name for name,ids in FITS.items() for n in ids}
check(sorted(n for ids in FITS.values() for n in ids)==list(range(2,85)),'Incomplete or duplicate cue fitting')
SUNNY=('air','plasma','laser')
FINISH=('oxblood','ivory','seafoam','saffron','rail blue','graphite','copper','olive')
COLOR=('823832','dfcf9e','4b9689','dc9936','416888','464a47','bf714b','81804c')


@dataclass(frozen=True)
class Cue:
    serial: int
    seat: int
    level: int
    plugin: str
    form: int
    name: str
    maker: str
    stop: str
    enabled: bool
    family: str
    wrap: int
    butt: int
    inlay: int
    base: int
    caps: int

    @property
    def unit(self):return UNITS[self.family]
    @property
    def damage(self):return self.base+self.unit.bonus
    @property
    def critical(self):return self.unit.crit+3*self.level
    @property
    def number(self):return f'{self.serial:03}'
    @property
    def model(self):return 'FilthyCasual\\PrizeCues\\FC'+self.number+'.nif'
    @property
    def stat(self):return 0x1300+self.serial
    @property
    def grade(self):return LEVELS[self.level]
    @property
    def finish(self):return FINISH[self.inlay]


def workshop(rooms,rivals):
    records=[]
    for person in rivals:
        for p in person.prizes:
            i=len(records)+1
            lev=LEVELS.index(p['skill'])
            family=SUNNY[lev] if person.number==1 else BY_SEAT[person.number]
            # Eight enamels, knurled / wrapped / ribbed handles, three end
            # profiles. All carry the maker's number at both clock positions.
            records.append(Cue(i,person.number,lev,p['plugin'],p['form'],p['cue'],person.name,
                rooms[person.stop].title,rooms[person.stop].enabled,family,
                (i//3+lev)%3,(i//8)%3,(i*5+3)%8,p['damage'],p['caps']))
    check(len(records)==len({c.model for c in records})==len({(c.plugin,c.form) for c in records})==86,
          'Unexpected reward identities')
    check(sum(c.enabled for c in records)==83,'Recheck the closed rooms')
    check(all(c.damage>=16 and c.damage<=30 and c.critical>=9 and c.critical<=24 for c in records),
          'Unexpected weapon balance')
    return records
