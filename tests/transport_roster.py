"""Temporary actor bases for the isolated, unsaved MO2 driving fixture."""
NV='FalloutNV.esm'
DC='Fallout3.esm'
HH='HonestHearts.esm'
DM='DeadMoney.esm'
sunny=('Sunny',NV,'104E84')
people={
    'Beetle':('Boone',NV,'092BD2'),
    'Bradley':('Veronica',NV,'0E32AA'),
    'BTR-80':('Raul',NV,'0E60EF'),
    'Elderville':('Arcade',NV,'10C767'),
    'Deathcar':('Cass',NV,'133FDD'),
    'Carriage':('Jericho',DC,'000A71'),
    'Corvega Coupe':('Clover',DC,'0156A2'),
    'Corvega Sedan':('Cross',DC,'0156E5'),
    'Firetruck':('Charon',DC,'0156F6'),
    'Golf Cart':('Butch',DC,'027F65'),
    'Humvee':('Dean',DM,'0012FE'),
    'LAV-25':('Christine',DM,'0012FF'),
    'Sherman':('Joshua',HH,'008A39'),
    'Sport Coupe':('Follows-Chalk',HH,'0094D0'),
    'Van':('Waking-Cloud',HH,'009665'),
    'Classic Motorcycle':('Ulysses','LonesomeRoad.esm','003E40'),
}
escorts={
    'Beetle': ('ED-E',NV,'10C769'),
    'Carriage': ('RL-3',NV,'09426E'),
    'Van': ('Divide-ED-E','LonesomeRoad.esm','004CDA'),
    'Pickup': ('ED-E-Armor',NV,'1694E0'),
    'Jeep': ('ED-E-Weapons',NV,'1694E2'),
}
def fixtures(car,n,expr,ttr,escort=False):
    human=people.get(car,sunny)
    dog=('Dogmeat',DC,'06A772') if human[1]==DC else ('Cheyenne',NV,'10588D') if human[1]==HH else ('Rex',NV,'118E71')
    cast=[human,dog][:n]
    if escort and car in escorts:cast.append(escorts[car])
    print('Roster',car,*[a[0] for a in cast],flush=True)
    actors=[]
    for i,(name,mod,form) in enumerate(cast):
        actor=expr(f'player.PlaceAtMe (GetFormFromMod "{mod}" "{form}") 1 140 0')
        if not isinstance(actor,str) or not actor.startswith('FF'):raise RuntimeError(('Spawn failed',name,actor))
        ttr(f'PlayerRef.AuxVarSetRef "*_FCQAPax{i}" '+actor)
        actors.append(actor)
    return actors,[int(a,16) for a in actors]
