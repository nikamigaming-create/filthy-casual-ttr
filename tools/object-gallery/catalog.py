"""Every custom object in the project, grouped the way the gallery shows them.

made: 'scratch'  geometry authored in this repository
      'derived'  built from the owner's installed game files or another mod
Paths are relative to the repository unless they start with MODS/.
A variant lists the NIF files loaded together; show/hide are name patterns.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODS = Path('D:/TTWVR/Filthy Flashlight/mods')
GROUPS = ['Wrist & handheld gear', 'Archery', 'Bighorner tack', 'Aircraft', 'Characters',
          'Playable races', 'Vehicles', 'Pool hall', 'The Long Haul', 'In-game guides', 'Showcase pieces']

A = 'build/archery/Data/meshes/FilthyCasual/Archery/'
B = 'build/bighorner-tack/Meshes/FilthyCasual/Bighorner/'
R = 'build/races/meshes/FilthyCasual/Races/'
W = 'build/waste/Data/meshes/FCTheLongHaul/'
P = 'MODS/Filthy Casual Pool Equipment/meshes/FilthyCasualPool/Equipment/'
F = 'work/fleet-local-candidate/Meshes/'
UHM = 'Base model by Uhmatt (Drivable Cars 8b). '
ITEMS = []


def item(id, group, title, blurb, variants, made='scratch', **extra):
    if isinstance(variants, str):
        variants = [('', [variants])]
    out = []
    for v in variants:
        label, files = v[0], v[1]
        options = v[2] if len(v) > 2 else {}
        out.append(dict(label=label, files=[files] if isinstance(files, str) else files, **options))
    ITEMS.append(dict(id=id, group=GROUPS[group], title=title, blurb=blurb, made=made, variants=out, **extra))


def numbered(folder, pattern):
    base = ROOT / folder
    return sorted((p for p in base.glob('*.nif') if re.fullmatch(pattern, p.name)), key=lambda p: p.name)


# Wrist and handheld
item('wrist-controls', 0, 'Filthy Casual wrist controls',
     'The curved forearm cuff: two selector wells, two control wells, and pistol, supply, gear and A/M symbols modelled as physical inlays.',
     [('Automatic reload', 'assets/wrist-controls/meshes/FilthyCasual/wrist-controls-auto.nif'),
      ('Manual reload', 'assets/wrist-controls/meshes/FilthyCasual/wrist-controls-manual.nif')])
item('field-controller', 0, 'RobCo field controller',
     'Handheld workshop controller with a cast shell, Bakelite selector and moving buttons. The barrel detail reuses game textures.',
     'assets/field-controller/meshes/FilthyCasual/field-controller.nif')
item('wrist-lamp', 0, 'Wrist lamp and power cord',
     'Olive lamp housing with sealing rings, brushed bezel, inset lens and a 64-joint cord to its power plug, shown here in a relaxed pose.',
     [('', 'build/wrist-light-assets/meshes/FilthyCasual/wrist-beam.nif', dict(cable=True))])
item('wrist-key', 0, 'FILTHY Pip-Boy key',
     'The extra category key fitted to the Pip-Boy, matched to the game\'s own metal.',
     'build/wrist-light-assets/meshes/FilthyCasual/filthy-wrist-key.nif')
item('controls-book', 0, 'Controls book',
     'The illustrated controls magazine you pick up and page through. Every spread is a real page in the mesh.',
     [('Pages %d and %d' % (n, n + 1), 'build/controls-book/meshes/FilthyCasual/controls-book.nif',
       dict(pages=[n, n + 1], rot=[[0, 0, 1], [0, 1, 0], [-1, 0, 0]])) for n in range(0, 12, 2)] +
     [('Lying in the world', 'build/controls-book/meshes/FilthyCasual/controls-book-world.nif')])
item('recorder', 0, 'Eyebot recorder screen', 'Playback surface for the eyebot recorder.',
     'build/eyebot-content/meshes/RobCoEyebot/Recorder.nif')
item('ede-grippers', 0, 'ED-E service grippers',
     'The arms ED-E uses to take a damaged weapon from your hand. New geometry wearing ED-E\'s own texture.',
     'build/physical-workshop/Meshes/FilthyCasual/EDEServiceGrippers.nif')

# Archery
for key, title, text in (
        ('recurve', 'Dry Creek recurve', 'The starter bow. 51 base damage.'),
        ('nightjar', 'Nightjar bow', 'The second bow, with its own riser.'),
        ('switchback', 'Switchback crossbow', 'Latch the string, seat a bolt, squeeze. 62 base damage.'),
        ('bison', 'Bison heavy crossbow', 'The heavy one. 92 base damage.'),
        ('copperhead', 'Copperhead crossbow', 'The special, sold at the Vendortron and by Michael Masters. 69 base damage.')):
    item('archery-' + key, 1, title, text + ' Limbs are separate jointed pieces so the string solver can flex them.',
         [('In hand', A + key + '.nif'), ('Lying loose', A + key + '_loose.nif')])
item('arrows', 1, 'Arrows and bolts', 'Every shaft: standard, sage practice, red and blue heads.',
     [(('Arrow' if k == 'arrow' else 'Bolt') + s, A + k + c + '.nif')
      for k in ('arrow', 'bolt') for c, s in (('', ''), ('sage', ', sage'), ('red', ', red'), ('blue', ', blue'))])
item('targets', 1, 'Range targets', 'Standing targets for 6, 12 and 22 metres, plus the running target.',
     [('6 metres', A + 'target06.nif'), ('12 metres', A + 'target12.nif'),
      ('22 metres', A + 'target22.nif'), ('Runner', A + 'targetRUN.nif')])
item('range-fittings', 1, 'Range fittings', 'The score counter, instruction board and shooting line.',
     [('Score counter', A + 'counter.nif'), ('Guide board', A + 'guide.nif'), ('Shooting line', A + 'line.nif')])

# Bighorner
item('saddle', 2, 'Bighorner saddle', 'Hand-modelled stock saddle with stitched leather, brass and a woven blanket.',
     B + 'saddle-world.nif')
item('saddlebags', 2, 'Saddlebags', 'Working cargo bags. New geometry using the game\'s leather and metal.', B + 'bags-world.nif')
item('barding', 2, 'Bighorner armor',
     'Three weights of barding covering torso, croup, chest, neck, legs, brow and horns. New geometry using game leather, metal and power-armor textures.',
     [('Light', B + 'light-world.nif'), ('Reinforced', B + 'reinforced-world.nif'), ('Heavy', B + 'heavy-world.nif')])

# Aircraft
item('fc27', 3, 'FC-27 original aircraft', 'A complete original aircraft: airframe, cabin, instruments and rotors.',
     'assets/original-vertibird/meshes/FilthyCasual/fc27-original-aircraft.nif')
item('cockpit', 3, 'Vertibird cockpit', 'The full flight deck with lettered instruments, seats and controls.',
     'assets/vertibird-cockpit/meshes/FilthyCasual/vertibird-cockpit.nif')
item('jean-kit', 3, 'Jean Plane fittings',
     'Everything added to the Jean Plane: propeller, cowl, cabin floor, rudder, flaps and pilot controls. The plane itself is the game\'s and is not shown.',
     'build/flight-assets/meshes/FilthyCasual/jean-kit.nif')
item('flight-controls', 3, 'Flight controls', 'The grab-and-pull flight levers.',
     [('Current', 'build/flight-assets/meshes/FilthyCasual/flight-controls.nif'),
      ('Earlier set', 'assets/vehicles/meshes/FilthyCasual/flight-controls.nif')])

# Characters
item('easy-pete', 4, 'Easy Peasy robot',
     'The weathered cowboy robot who takes Easy Pete\'s chair outside the Prospector Saloon. Enamel, denim, straps, felt hat and red scarf. The game version is tinted bluer to hold up in the warm porch light.',
     [('In game', 'build/easy-pete/meshes/FilthyCasual/EasyPeasy/Prospector.nif', dict(pivots='outputs/object-gallery/pete-pivots.json'))])
item('buttercup', 4, 'Giddyup Buttercup, full size',
     'The toy horse rebuilt on a rideable skeleton. Starts from the game\'s own toy.',
     'build/vehicle-vr/buttercup/Meshes/Creatures/FCButtercup/Skeleton.nif', 'derived')


# Races
def race(p, dome=True):
    return [R + (p if s != 'Brain' else 'Protectron') + s + '.nif' for s in ('Body', 'Head', 'LeftHand', 'RightHand') + (('Dome', 'Brain') if dome else ())]


item('protectrons', 5, 'Protectron race',
     'A playable Protectron with seven paint jobs, jointed for a human skeleton and first-person hands.',
     [(n, race(k)) for n, k in (('RobCo', 'Protectron'), ('Cowboy', 'Cowboy'), ('Metro', 'Metro'), ('Rescue', 'Rescue'),
                                ('Rust', 'Rust'), ('Army', 'Army'), ('Outcast', 'Outcast'))], 'derived')
mutants = (('Super mutant', 'SuperMutant'), ('Nightkin', 'Nightkin'), ('Iron', 'Iron'), ('War paint', 'War'),
           ('Vault', 'Vault'), ('Nightkin scout', 'Scout'))
item('mutants', 5, 'Super mutant races', 'Six playable mutants refitted to the player skeleton.',
     [(n, race(k, False)) for n, k in mutants], 'derived')
item('mutant-armor', 5, 'Mutant armor',
     'Light, medium, heavy and vault outfits cut for every mutant body.',
     [(n + ', ' + w.lower(), [R + k + w + '.nif', R + k + 'Head.nif', R + k + 'LeftHand.nif', R + k + 'RightHand.nif'])
      for n, k in mutants for w in ('Light', 'Medium', 'Heavy', 'Vault') if (ROOT / (R + k + w + '.nif')).exists()], 'derived')
item('mutant-pieces', 5, 'Mutant armor pieces', 'The separate pieces the outfits are assembled from.',
     [(n, R + 'Mutant' + k + '.nif') for n, k in (('Boots', 'Boots'), ('Bracer', 'Bracer'), ('Greaves', 'Greaves'),
                                                  ('Sign plate', 'Sign'), ('Track plates', 'Tracks'), ('Wrap', 'Wrap'))], 'derived')
item('glowing', 5, 'Glowing ghoul race', 'Bodies and hands for the glowing ghoul player race.',
     [(n, [R + k + s + '.nif' for s in ('Body', 'LeftHand', 'RightHand')])
      for n, k in (('Male', 'GlowingM'), ('Female', 'GlowingF'))], 'derived')
item('power-cell', 5, 'Robot power charger', 'Charging rig for robot players, with a digit readout and four cell types.',
     R + 'PowerCell.nif', 'derived')
item('protectron-brain', 5, 'Protectron brain', 'The brain case under the dome.', [('', R + 'ProtectronBrain.nif', dict(rot=[[0, 0, -1], [0, 1, 0], [1, 0, 0]]))], 'derived')

# Vehicles
V = 'build/vehicle-vr/'
item('jeep', 6, 'Jeep with working steering rim', UHM + 'Our change separates the steering rim so your hands can turn it.',
     [(re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', p.stem[4:] or 'Stock'), V + 'jeep-local/' + p.name)
      for p in numbered(V + 'jeep-local', r'Jeep.*\.nif')], 'derived')
item('sedan', 6, 'Corvega sedan with breakable glass', UHM + 'Our change splits the glazing so each pane can be hit.',
     'build/pair-glass/Meshes/Creatures/UmCorvegaSedan/SedanCreme.nif', 'derived')
item('motorcycle', 6, 'Refitted motorcycle', UHM + 'Our change refits it to the Classic chassis.',
     V + 'bike/Meshes/Creatures/UmMotorcycleA/Motorcycle.nif', 'derived')
item('fleet', 6, 'Converted fleet', UHM + 'Our change re-rigs the steering, glass and seats for VR.',
     [('Police car', F + 'Creatures/NVHPCar/CopCarGreen.nif'),
      ('Army truck', [F + 'Creatures/UmArmyTruckNEW/' + n + '.nif' for n in ('FlatbedArmy', 'Cover', 'BarsArmy', 'DecalsArmy')]),
      ('Corvega coupe', F + 'Creatures/UmCorvegaCoupeB/UmCorvega.nif'),
      ('Fire truck', [F + 'Creatures/UmFiretruck/' + n + '.nif' for n in ('FireTruck', 'DecalsGeneric')]),
      ('Van', [F + 'Creatures/UmVan/' + n + '.nif' for n in ('VanBlue', 'Seats')]),
      ('Beetle', F + 'Uhmatt/Creatures/UmBeetle/Beetle.nif')], 'derived')

# Pool
item('chalkboard', 7, 'Scoring chalkboard', 'The live match board: 586 parts, with every chalk stroke its own shape.', P + 'Chalkboard.nif')
item('pool-fittings', 7, 'Chalk, eraser and cue rack', 'Small bar fittings for the pool room.',
     [('Cue rack', P + 'WallCueRack.nif'), ('Board chalk', P + 'BoardChalk.nif'),
      ('Board eraser', P + 'BoardEraser.nif'), ('Cue chalk', P + 'Chalk.nif')])
item('pool-set', 7, 'Pool balls, cue and case', 'The game\'s pool gear rebuilt as separate physical objects.',
     [('Full set of balls', [P + 'Ball%02d.nif' % n for n in range(16)], dict(spread=True))] +
     [('Cue ball' if not n else 'Ball %d' % n, P + 'Ball%02d.nif' % n) for n in range(16)] +
     [('Cue', P + 'Cue.nif'), ('Rack', P + 'Rack.nif'), ('Case', P + 'Case.nif'), ('Return tray', P + 'ReturnTray.nif')], 'derived')
item('saloon-names', 7, 'Saloon nameplates', 'The name cards for the regulars at the table.',
     [(n, 'build/saloon/pool/meshes/FilthyCasualPool/SaloonNames.nif', dict(show='FCNine_' + k + '[LR]$'))
      for n, k in (('Easy Pete', 'PETE'), ('EZ-PZ', 'EZ-PZ'), ('Chet', 'CHET'))])

# The Long Haul
item('store-fronts', 8, 'Store fronts', 'Eight hand-lettered trade signs for the working doorways along the road.',
     [('Sign %d' % n, W + 'front%d.nif' % n) for n in range(1, 9)])
item('cellars', 8, 'Cellar entrances', 'Framed steps and painted signs for the seven surviving basements.',
     [(k.capitalize(), W + 'cellar%s.nif' % k) for k in ('kitchen', 'pantry', 'board', 'game', 'lamps', 'coal', 'farm')])
item('prints', 8, 'Roadside prints', 'Ten original paper and painted-wood prints.',
     [('Print %d' % n, W + 'print%02d.nif' % n) for n in range(1, 11)])
item('stencils', 8, 'Door stencils', 'Weathered paint marks measured to each door and wall.',
     [('Stencil ' + p.stem[3:], W + p.name) for p in numbered(W, r'ink\d+\.nif')])
item('road-signs', 8, 'Road signs', 'Every place-name and route sign along the Long Haul, each with its own lettering.',
     [('Sign ' + p.stem[4:], W + p.name) for p in numbered(W, r'road\w+\.nif')])
item('track', 8, 'Rail track', 'The rail line and its joining piece.', [('Track', W + 'track.nif'), ('Joint', W + 'joint.nif')])

# Guides
item('wheel-guide', 9, 'Selector wheel backplates', 'The optional plates behind the weapon and aid wheels.',
     'build/wheel-markers/meshes/FilthyCasual/wheel-guide.nif')
item('pool-vats', 9, 'Pool shot planner', 'The floating shot-planning display: rings, brackets and call cards, laid out side by side.',
     [('', 'build/pool-vr/planner-assets/meshes/FilthyCasual/pool-vats.nif', dict(cards=4))])
item('tutorial', 9, 'Reload tutorial overlay', 'The caption cards that teach each reload, laid out side by side.',
     [('', 'build/tutorial-assets/meshes/FilthyCasual/tutorial.nif', dict(cards=5))])
item('holster-orb', 9, 'Holster preview orb', 'Marks a holster slot while you place it.',
     'build/physical-workshop/Meshes/FilthyCasual/HolsterPreviewOrb.nif')
item('reload-carrier', 9, 'Reload carrier', 'The invisible physics carrier behind an ejected magazine. Twelve triangles, does a lot of work.',
     'build/reload-parts/mod/meshes/FilthyCasual/reload-carrier.nif')

# Blender scenes, exported by blend_export.py
BLENDS = {
    'easy-pete': ('outputs/Easy-Peasy-Robot.blend', '', '', 'easy-pete', 'Blender original'),
    'wanderer': ('outputs/FC-Wanderer.blend', 'The Wanderer', 'The desert pilgrimage scene.'),
    'portal': ('outputs/FC-Portal.blend', 'Trailer ground and book', 'The caliche ground, loose stones and controls book from the trailer opening.'),
    'receiver': ('outputs/FC-Receiver.blend', 'Radio receiver', 'Bakelite and enamel receiver with an open picture gate.'),
    'eight': ('outputs/FC-Eight.blend', 'Eight ball', 'The eight ball that flies through the frame.'),
    'logo': ('outputs/FC-Logo.blend', 'FC motorway badge', 'The original enamel highway badge.'),
    'signs-garage': ('outputs/Filthy-Signs.blend', 'Filthy Casuals signs', 'Three complete wordmarks for the garage, the saloon and in neon.', 'signs', 'Garage'),
    'signs-saloon': ('outputs/Filthy-Signs.blend', '', '', 'signs', 'Saloon'),
    'signs-neon': ('outputs/Filthy-Signs.blend', '', '', 'signs', 'Neon'),
    'pete-title': ('outputs/Easy-Peasy-Title.blend', 'EZ-PZ title', 'The hat-tip title card, lettering and all.'),
}

# Opening camera (azimuth, elevation) and stage overrides where the default is not the best side.
def _view(az, el=14, **more):
    return dict(view=[az, el], **more)


VIEWS = {
    'wrist-controls': _view(30, 42), 'field-controller': _view(28, 38), 'wrist-lamp': _view(150, 24), 'controls-book': _view(12, 8),
    'recorder': _view(200, 8, floor=False), 'archery-recurve': _view(60, 8), 'archery-nightjar': _view(60, 8),
    'archery-switchback': _view(128, 24), 'archery-bison': _view(128, 24), 'archery-copperhead': _view(128, 24), 'arrows': _view(140, 24),
    'targets': _view(24, 8), 'range-fittings': _view(24, 8), 'saddle': _view(125, 22), 'saddlebags': _view(150, 20), 'barding': _view(130, 14),
    'fc27': _view(145, 14), 'cockpit': _view(150, 26), 'jean-kit': _view(150, 26), 'flight-controls': _view(150, 18),
    'easy-pete': _view(158, 6), 'pete-title': _view(180, 4), 'buttercup': _view(130, 10),
    **{k: _view(155, 7) for k in ('protectrons', 'mutants', 'mutant-armor', 'glowing')}, 'mutant-pieces': _view(150, 18),
    'jeep': _view(142, 16), 'sedan': _view(142, 16), 'fleet': _view(142, 16), 'motorcycle': _view(125, 12),
    'chalkboard': _view(-68, 6), 'pool-fittings': _view(-60, 10), 'pool-set': _view(24, 34), 'saloon-names': _view(-90, 0, floor=False),
    'store-fronts': _view(20, 6), 'cellars': _view(22, 10), 'prints': _view(14, 4), 'stencils': _view(8, 2, floor=False), 'road-signs': _view(16, 5), 'track': _view(32, 30),
    'wheel-guide': _view(8, 4, floor=False), 'pool-vats': _view(0, 0, floor=False), 'tutorial': _view(0, 0, floor=False), 'holster-orb': _view(25, 10, floor=False),
    'astr0n1c': _view(180, 6), 'logo': _view(14, 4, floor=False), 'signs': _view(14, 4, floor=False), 'eight': _view(10, 8),
    'receiver': _view(12, 48), 'portal': _view(20, 46), 'wanderer': _view(30, 14),
}
