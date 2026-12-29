"""Filthy Casuals for TTWVR. One catalog feeds the FOMOD, preview and independent checks."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Mod:
    title: str
    summary: str
    icon: str
    note: str
    requires: tuple=()
    masters: tuple=()

POOL=('Pool Table Minigame.esp',)
FORTS=('Wasteland Forts.esm',)
COMMAND=('EnclaveCommanderNV.esm',)
TTW=('TaleOfTwoWastelands.esm','YUPTTW.esm')
NV_DLC=('DeadMoney.esm','HonestHearts.esm','OldWorldBlues.esm','LonesomeRoad.esm','GunRunnersArsenal.esm')
CAPITAL=('Fallout3.esm','Anchorage.esm','ThePitt.esm','BrokenSteel.esm','PointLookout.esm','Zeta.esm')
PACKS=('CaravanPack.esm','ClassicPack.esm','MercenaryPack.esm','TribalPack.esm')

MODS={
    'Flashlight':Mod('Filthy Flashlight','Wear a lamp on your glove or head. Use one copy of the lamp.','lamp','GLOVE / HEAD'),
    'WeaponWheel':Mod('Weapon wheel','Hold the left thumbrest and double-tap the right. Touch a weapon to draw it.','wheel','TOUCH TO DRAW'),
    'ConsumableWheel':Mod('Aid wheel','Hold the right thumbrest and double-tap the left. Food and drinks go into your right hand.','aid','FOOD / MEDS'),
    'MouthConsumption':Mod('Eat and drink by hand','Raise an item to your mouth. Includes the aid wheel.','bottle','INCLUDES AID WHEEL',('ConsumableWheel',)),
    'HolsterLayer':Mod('Holster previews','See the item under your hand as you reach. Save a layout for your favorites.','holster','SAVED SLOTS'),
    'FingerGestures':Mod('Articulated fingers','Use grip pressure and touch sensors to pose empty hands.','hand','HAND TRACKING'),
    'FilthyMenu':Mod('FILTHY settings','Add the FILTHY tab to both Pip-Boys. Modules with settings bring this tab along.','wrist','BOTH PIP-BOYS'),
    'ControllerRemapping':Mod('Saved controls','Edit and store controller profiles from FILTHY.','pad','CONTROLLER PROFILES',('FilthyMenu',)),
    'WorldPanels':Mod('Dialogue placement [test]','Place dialogue beside the speaker. Floating HUD placement did not pass the 1.3.1 startup check.','chat','DIALOGUE ONLY'),
    'ReloadMode':Mod('Automatic reload switch','Switch between automatic and physical reload from FILTHY. Automatic reload turns the guide off.','reload','MANUAL / AUTO',('FilthyMenu',)),
    'WeaponTutorial':Mod('Reload guides','Follow the weapon guide for a manual reload. Enabling the guide selects manual reload.','book','MANUAL RELOAD',('FilthyMenu',)),
    'ControlsBook':Mod('Physical controls book','Hold the book in your left hand. Use the triggers or right stick to turn pages.','book','IN-GAME REFERENCE',(),('Fallout3.esm',)),
    'Height':Mod('Seated height','Raise eyes and hands together by 20 cm. Set HeightOffsetCm in Height.ini to adjust it.','seat','+20 CM'),
    'Grip':Mod('Grip pressure','Engage at 55% squeeze and release at 25%. Keeps the grip button available.','hand','55% IN / 25% OUT'),
    'Walking':Mod('Walking response','Start at a 15% dead zone and run at 60% travel. Click the stick to sprint.','pad','15% / 60%'),
    'Bottles':Mod('Empty bottles','Keep the matching empty after a soda or liquor. With Eat and drink by hand it stays in your hand. Throw it and it smashes.','bottle','DRINK, THEN THROW'),
    'Recipes':Mod('Saloon workbench recipes','Make six supplies at a workbench. Two empty soda bottles make one drinking glass.','tools','SIX RECIPES'),
    'Pool':Mod('Prospector Saloon pool','Play at the saloon in Goodsprings. Install Pool Tables Of The Mojave separately. Start on a fresh test save.','pool','POOL TABLES MOD',(),POOL),
    'SaloonNine':Mod('Saloon Nine guests','Play nine-ball against Pete or Chet. Includes the saloon table module. Robot Pete is a separate choice.','nine','INCLUDES POOL',('Pool',),POOL),
    'EasyPeasy':Mod('EZ-PZ, robot Pete','Meet a mechanical Easy Pete on the saloon porch. Contains adult language.','robot','GOODSPRINGS'),
    'Archery':Mod('Bows and crossbows','Five weapons, a practice range and arrows in both wastelands. Requires TTW 3.4, YUPTTW, both DLC sets and all four packs.','bow','TTW 3.4 / YUPTTW',(),TTW+NV_DLC+CAPITAL+PACKS),
    'GroundVehicles':Mod('Ground driving','Drive Uhmatt cars with the stick or a supported physical steering wheel. Requires Uhmatt Drivable Cars 8b.','car','UHMATT CARS 8B',(),('UmDrivingVIIIb.esp',)),
    'VertibirdFlight':Mod('Vertibird cockpit','Fly with the right cyclic and left collective. Install Vertibird Player Home 4.18 and Pilot Inside separately.','flight','VERTIBIRD 4.18',(),('Player Vertibird.esm','Vertibird Player Home - pilot inside.esp')),
    'CreatureRiding':Mod('Creature riding','Ride compatible creatures in both wastelands. Friendly super mutant companions can carry you.','hoof','MOJAVE / CAPITAL'),
    'Settlements':Mod('Settlement builder','Point at a building site and press A or the trigger. Requires Wasteland Forts.','house','WASTELAND FORTS',(),FORTS),
    'CityPlans':Mod('Free building and city plans','Includes the builder. Requires Wasteland Forts and the five New Vegas expansions. Turn on Free building before placement.','map','INCLUDES BUILDER',('Settlements',),FORTS+NV_DLC),
    'FactionCompany':Mod('Recruitment and guard posts','Includes the builder. Requires Wasteland Forts, WF Addon - TTW, Enclave Commander, TTW, YUPTTW and both DLC sets.','shield','FORTS / ENCLAVE',('Settlements',),FORTS+COMMAND+TTW+('WF Addon - TTW.esp',)+NV_DLC+CAPITAL),
    'TroopCommand':Mod('Troop command and Field Kit','Place markers and issue orders from WORLD on FILTHY. Requires Enclave Commander.','radio','ENCLAVE COMMANDER',(),COMMAND),
    'EyebotRecorder':Mod('RobCo Eyebot camera','Deploy from FILTHY to frame pictures and video on the Wrist-Boy. Recordings use local disk space.','camera','PHOTO / VIDEO'),
    'Reference':Mod('Player manual','Install the current controls and dependency guide under docs.','book','LOCAL GUIDE'),
    'Support':Mod('Support logger','For troubleshooting only. The local log may contain save names, paths and settings. Review before sharing.','pulse','OPT IN ONLY'),
}

PAGES=(
    ('Hands and inventory',(
        ('Carry and reach',('Flashlight','WeaponWheel','ConsumableWheel','MouthConsumption')),
        ('Hands and holsters',('FingerGestures','HolsterLayer')))),
    ('Pip-Boy and weapons',(
        ('Interface',('FilthyMenu','ControllerRemapping','WorldPanels')),
        ('Reloading and reference',('ReloadMode','WeaponTutorial','ControlsBook')))),
    ('Comfort and supplies',(
        ('Personal adjustments',('Height','Grip','Walking')),
        ('Workbench',('Bottles','Recipes')))),
    ('Goodsprings and archery',(
        ('Prospector Saloon',('Pool','SaloonNine','EasyPeasy')),
        ('The range',('Archery',)))),
    ('Travel and settlements',(
        ('Travel',('GroundVehicles','VertibirdFlight','CreatureRiding')),
        ('Building and command',('Settlements','CityPlans','FactionCompany','TroopCommand')))),
    ('Camera and support',(
        ('Tools',('EyebotRecorder','Reference')),
        ('Diagnostics',('Support',)))),
)

QUICK=('Flashlight','WeaponWheel','ConsumableWheel','FingerGestures','HolsterLayer','FilthyMenu','ControllerRemapping','Reference')
# The extended preset can only add a module if its external plugins are active.
# Comfort overrides, debug logging and guarded HUD hooks are always explicit choices.
EXTENDED=tuple(k for k in MODS if k not in {'Support','Height','Grip','Walking','WorldPanels'})
MODES={
    'quick':Mod('Quick start','Lamp, wheels, holsters, hands, FILTHY settings and manual. No thumbrests? Remap the wheels under CONTROLS. Keeps movement and reloads unchanged.','quick','RECOMMENDED'),
    'extended':Mod('Expanded with active mods','Includes supported modules and robot Pete with adult dialogue. Enable the supplied ESPs and use a test save. Leaves personal adjustments, experimental HUD and logging off.','stack','DETECT ADD-ONS'),
    'custom':Mod('Choose my modules','Select by group. Choosing nothing installs only the guide. Shared files are automatic. Enable required mods in MO2 first.','sliders','CUSTOM INSTALL'),
}
VEHICLE={'GroundVehicles','VertibirdFlight','CreatureRiding'}
COMFORT={'Height','Grip','Walking','Bottles'}
CONTROLS={'Settlements','TroopCommand'}
MENU={'FilthyMenu','Flashlight','GroundVehicles','VertibirdFlight','WeaponWheel','ConsumableWheel','HolsterLayer',
      'EyebotRecorder','Settlements','TroopCommand','Pool','Archery','CreatureRiding'}
PLAIN={'Recipes','EasyPeasy','Support','Reference'}
MASTER_SET=frozenset(m for item in MODS.values() for m in item.masters)

def choice_name(key):
    # MO2 leaves the individual dependency checkbox empty when a bundle
    # supplies it. Name the included feature even before hovering for details.
    bundles={'MouthConsumption':'aid wheel','SaloonNine':'pool',
             'CityPlans':'builder','FactionCompany':'builder'}
    title=MODS[key].title
    return title+' (includes '+bundles[key]+')' if key in bundles else title


def resolve(keys):
    """Return the closed set of modules. The menu is also a standalone selectable feature."""
    chosen=set(keys)
    if chosen-MODS.keys():raise ValueError('Unknown feature')
    while True:
        expanded=chosen.union(*(MODS[k].requires for k in chosen))
        if expanded & MENU:expanded.add('FilthyMenu')
        if expanded==chosen:return chosen
        chosen=expanded

def folders(keys):
    selected=resolve(keys)
    result=selected|{'Readme'}
    if selected & VEHICLE:result.add('VehicleRuntime')
    if selected & COMFORT:result.add('FieldRuntime')
    if selected & CONTROLS:result.add('FieldControllerArt')
    if selected-PLAIN-COMFORT:
        result.update(('GameCore','GameInput'))
        if 'Archery' not in selected:result.add('Standard')
    return result

def choose(mode,checked=(),active=MASTER_SET):
    allowed=set(active)
    if mode not in MODES:raise ValueError('Pick one install mode')
    keys={'quick':QUICK,'extended':EXTENDED,'custom':checked}[mode]
    return {k for k in keys if allowed.issuperset(MODS[k].masters)}
