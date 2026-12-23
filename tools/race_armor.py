"""Fitted mutant gear, assembled locally from the player's two-game installation."""
from dataclasses import dataclass
import io
import struct

from tools import race_payload as data


@dataclass(frozen=True)
class Piece:
    key: str
    name: str
    slot: int
    donor: str
    parts: str
    template: int
    dt: int
    weight: float
    health: int
    price: int


# Stable ARMO IDs 0xA00..A08. Keep the Pip-Boy arm, weapon and both hands
# completely free. Slots 18 and 19 are unused by TTW's standard outfits.
LIGHT = 'smspinebreakerlight'
MEDIUM = 'smspinebreakermedium'
HEAVY = 'smspinebreakerheavy2'
ARMOR = (
    Piece('Light', 'Mutant Scout Harness', 2, LIGHT,
          'FrontHarness00 RearHarness00 ChestPlateL01 PouldronL00 LoinCloth00', 0x20423, 5, 11, 120, 180),
    Piece('Medium', 'Mutant Patrol Rig', 2, MEDIUM,
          'FrontHarness00 RearHarness00 ChestPlate00 PouldronL02 PouldronR02 LoinCloth00', 0x20420, 10, 21, 260, 1000),
    Piece('Heavy', 'Mutant Overlord Plate', 2, HEAVY,
          'FrontHarness00 RearHarness01 ChestPlateL01 PouldronL02 PouldronR01 BeltPlateR00 LoinCloth00', 0x3307f, 14, 32, 350, 1750),
    Piece('Wrap', 'Mutant Arm Wrap', 18, LIGHT, 'GauntletR01', 0x20423, 1, 1, 85, 35),
    Piece('Sign', 'Mutant Road Sign', 18, 'nightkinbare', 'ArmSign', 0x2042f, 2, 3, 130, 110),
    Piece('Bracer', 'Mutant Steel Bracer', 18, HEAVY, 'GauntletR02', 0x3307f, 3, 5, 170, 190),
    Piece('Boots', 'Mutant Trail Boots', 19, 'nv_sm_bootsloin', 'Boots00 ShinPlateR01 ShinPlateL01', 0x20423, 1, 3, 90, 45),
    Piece('Greaves', 'Mutant Siege Greaves', 19, HEAVY,
          'Boots00 ShinPlateL00 ShinPlateR00 GreaveL01 GreaveR00 GreaveR03', 0x3307f, 3, 7, 185, 260),
    Piece('Tracks', 'Mutant Nightkin Boots', 19, 'nightkinbare', 'Object01', 0x2042f, 2, 4, 110, 125),
)
assert tuple(p.key for p in ARMOR[3:]) == data.LIMBS
assert tuple(p.key for p in ARMOR[:3]) == data.COATS


def path(piece):
    return 'meshes\\creatures\\smspinebreaker\\'+piece.donor+'.nif'


def items(templates, rec, sub):
    out = bytearray()
    for i, piece in enumerate(ARMOR):
        # Borrow only the inventory art, dropped object, repair list and
        # sounds. Never inherit a disguise, script, enchantment or biped list.
        base = ('SuperMutant' if piece.slot==2 else 'Mutant')+piece.key
        model = ('FilthyCasual\\Races\\'+base+'.nif\0').encode()
        values = {
            b'EDID': ('FCMutant'+piece.key+'\0').encode(),
            b'FULL': (piece.name+'\0').encode(),
            b'BMDT': struct.pack('<IB3x',1<<piece.slot,{0x20420:8,0x3307f:128}.get(piece.template,0)),
            b'MODL': model, b'MOD3': model,
            b'DATA': struct.pack('<IIf',piece.price,piece.health,piece.weight),
            b'DNAM': struct.pack('<IfI',0,piece.dt,0),
        }
        keep = {b'OBND',b'MOD2',b'MO2T',b'ICON',b'MICO',b'REPL',b'ETYP',b'YNAM',b'ZNAM',b'BNAM',b'TNAM'}
        fields = [sub(k.decode(),values.get(k,v)) for k,v in templates[piece.template] if k in values or k in keep]
        out += rec('ARMO',0x01000a00+i,b''.join(fields))
    return out


def fitted(root, nif, src, skeleton, human, retarget):
    def read(raw):
        mesh = nif.Data()
        mesh.read(io.BytesIO(raw))
        return mesh

    def write(mesh, key):
        # Lookup is player-local. Never leave a modified path on a base form.
        shape = next(c for c in mesh.roots[0].children if isinstance(c,nif.NiTriBasedGeom))
        shape.name = ('FCM'+key).encode()
        with (root/(key+'.nif')).open('wb') as stream:
            mesh.write(stream)

    for look in data.MODELS:
        for slot in ('Body','LeftHand','RightHand'):
            key = look+slot
            write(read((root/(key+'.nif')).read_bytes()),key)
    for piece in ARMOR:
        parts = frozenset(p.encode() for p in piece.parts.split())
        layer = retarget(src[path(piece)],skeleton,human,.76,'body',root/('Mutant'+piece.key+'.nif'),pieces=parts)
        if piece.slot!=2:
            write(read(layer),'Mutant'+piece.key)
            continue
        # Body-slot armor replaces skin. Include the selected mutant's own
        # exact torso, leg and wrist boundaries underneath these plates.
        for look in data.MUTANTS:
            mesh = read((root/(look+'Body.nif')).read_bytes())
            base = mesh.roots[0]
            nodes = {n.name:n for n in base.children if isinstance(n,nif.NiNode)}
            for shape in read(layer).roots[0].children:
                if not isinstance(shape,nif.NiTriBasedGeom):
                    continue
                skin = shape.skin_instance
                skin.skeleton_root = base
                for j,bone in enumerate(list(skin.bones)):
                    if bone.name not in nodes:
                        base.add_child(bone)
                        nodes[bone.name] = bone
                    skin.bones[j] = nodes[bone.name]
                base.add_child(shape)
            write(mesh,look+piece.key)
