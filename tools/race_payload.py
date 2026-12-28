"""Exact contents of the local playable races mod. No source game files."""
from pathlib import Path

ESP = 'FCPlayableRaces.esp'
UI = Path('menus/chargen/race_sex_menu.xml')
ART = Path('textures/Interface/FilthyCasual/Races')
MESH = Path('meshes/FilthyCasual/Races')
SKINS = Path('textures/FilthyCasual/Races')
SLOTS = ('Body', 'Head', 'LeftHand', 'RightHand')
# Never reorder the first 16 age pairs or reuse proxy / preset records.
# Additional looks use reserved banks after the Marked Ghoul presets.
LOOKS = (
    ('Ghoul', 'Wasteland Ghoul'), ('SuperMutant', 'Super Mutant'), ('Protectron', 'Protectron'),
    ('Glowing', 'Glowing Ghoul'), ('Nightkin', 'Nightkin'), ('Army', 'Army Bot'),
    ('Ash', 'Ash Ghoul'), ('Iron', 'Iron Mutant'), ('Rust', 'Rust Bucket'),
    ('Pale', 'Pale Ghoul'), ('War', 'Battle Mutant'), ('Rescue', 'Rescue Bot'),
    ('Marked', 'Marked Ghoul'), ('Metro', 'Metro Bot'), ('Outcast', 'Outcast Bot'),
    ('Cowboy', 'Cowboy Bot'), ('Vault', 'Vault Mutant'), ('Scout', 'Nightkin Scout'),
)
FAMILIES = (0,1,2)*4 + (0,2,2,2,1,1)
NIGHTKIN = ('Nightkin','Scout')
assert len(FAMILIES) == len(LOOKS) == 18


def race_id(index,young=False):
    if not 0<=index<len(LOOKS):
        raise ValueError(index)
    return (0x800 if index<16 else 0x920) + 16*int(young) + index%16


MODELS = tuple(key for i,(key,_) in enumerate(LOOKS) if FAMILIES[i])
GHOULS = tuple(key for i,(key,_) in enumerate(LOOKS) if not FAMILIES[i] and i)
MUTANTS = tuple(key for i,(key,_) in enumerate(LOOKS) if FAMILIES[i]==1)
PORTRAITS = ('Iron','Cowboy','Scout','Vault')
BOTS = tuple(key for i,(key,_) in enumerate(LOOKS) if FAMILIES[i]==2)
SKIN_PARTS = ('HeadHuman', 'Hand', 'UpperBody')
COATS = ('Light','Medium','Heavy')
LIMBS = ('Wrap','Sign','Bracer','Boots','Greaves','Tracks')
LOOT = Path('NVSE/user_defined_functions/FilthyCasual/Races/MutantLoot.txt')
INTERLOCK = LOOT.with_name('RobotInventory.txt')
MCM_PAGE = LOOT.with_name('McmPage.txt')
FLAT = Path('NVSE/Plugins/FCPlayableRaces.dll')     # the flat game's part; races/build.cmd makes it
MCM_ITEM = 0xA09                                   # an item that only carries the name for MCM's list


def skin_name(part, female):
    return part if part == 'HeadHuman' else part + ('Female' if female else 'Male')


def skin_dir(look, female):
    return SKINS / (look + ('F' if female else 'M'))


FILES = (
    Path(ESP), UI,
    *(ART / f'{icon}.dds' for icon in ('Ghoul', 'Mutant', 'Robot')),
    *(ART / f'{icon}Stats.dds' for icon in ('Ghoul', 'Mutant', 'Robot', 'Nightkin')),
    *(MESH / f'{model}{slot}.nif' for model in MODELS for slot in SLOTS),
    *(MESH / f'{part}.nif' for part in ('EmptyPart', 'ProtectronDome', 'ProtectronBrain')),
    *(MESH / f'Glowing{sex}{slot}.nif' for sex in 'MF' for slot in ('Body','RightHand','LeftHand')),
    *(skin_dir(look,female) / (skin_name(part,female)+suffix+'.dds')
      for look in GHOULS for female in (False,True) for part in SKIN_PARTS
      for suffix in ('','_n','_sk')),
    *(skin_dir('Glowing',female) / (skin_name(part,female)+'_g.dds')
      for female in (False,True) for part in ('Hand','UpperBody')),
    *(skin_dir(look,female) / (skin_name('Hand',female)+'_1st'+suffix+'.dds')
      for look in GHOULS for female in (False,True) for suffix in ('','_n','_sk')),
    *(SKINS / f'{look}.dds' for look in ('Rescue','Rust','War','Metro','Cowboy')),
    *(SKINS / (look+'Portrait'+suffix+'.dds') for look in PORTRAITS for suffix in ('','_n')),
    *(MESH / f'{look}Dome.nif' for look in BOTS[1:]),
    *(SKINS / f'{look}Glass{part}.dds' for look in BOTS[1:] for part in ('','_n')),
    *(MESH / f'{look}{coat}.nif' for look in MUTANTS for coat in COATS),
    *(MESH / f'Mutant{limb}.nif' for limb in LIMBS),
    MESH / 'PowerCell.nif', SKINS / 'PowerCell.dds',
    LOOT, INTERLOCK, MCM_PAGE, FLAT,
)


def payload(root):
    return {rel: (root / rel).read_bytes() for rel in FILES}

