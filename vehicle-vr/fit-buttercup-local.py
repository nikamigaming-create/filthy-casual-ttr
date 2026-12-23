"""Generate only in the owner's local build. Never redistribute derived assets."""
from pathlib import Path
import argparse, hashlib, io, math, struct, sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ('pool-vr','settlement-vr','tools')]
from equipment_assets import BSA, N, np
from catalog_coverage import records, fields
from book_discovery_esp import grp, rec, sub

SCALE = 1.34
ESP = 'Filthy Casual Buttercup.esp'
DEST = ROOT / 'build/vehicle-vr/buttercup'
SOURCE = 'meshes/dlc05/clutter/buttercup/dlc05buttercup01.nif'


def load(raw):
    obj = N.Data()
    obj.read(io.BytesIO(raw))
    return obj


def group_triangles(shape):
    """Split rigid islands, welding UV seams for classification only."""
    xyz = np.array([v.as_tuple() for v in shape.data.vertices])
    triangles = shape.data.get_triangles()
    roots = list(range(len(xyz)))
    def find(i):
        while roots[i] != i:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i
    weld = {}
    for i, v in enumerate(xyz):
        roots[i] = weld.setdefault(tuple(v.round(3)), i)
    for a,b,c in triangles:
        roots[find(b)] = roots[find(c)] = find(a)
    islands = {}
    for t in triangles:
        islands.setdefault(find(t[0]), []).append(t)
    groups = {}
    for tris in islands.values():
        cloud = xyz[np.array(tris).flatten()]
        lo, hi = cloud.min(0), cloud.max(0)
        x,y,z = (lo+hi)*.5
        key = 'Body'
        if lo[2]>52 and hi[2]>63 and -46<x<-39:
            key = 'EarR' if y>0 else 'EarL'
        elif abs(y)>10 and hi[2]<13:
            key = ('Front' if x<0 else 'Rear') + ('R' if y>0 else 'L')
            key += 'Hoof' if hi[2]<-46 else 'Shin' if hi[2]<-16 else 'Upper'
        elif x < -32 and z > 28 and (lo[0]<-50 or hi[2]>54):
            key = 'Head'
        elif x < 0 and z > 14:
            key = 'Neck'
        elif x > 40:
            key = 'Tail'
        groups.setdefault(key, []).extend(tris)
    return groups


def build(ttw, game):
    zeta = BSA(ttw/'Zeta - Main.bsa')
    raw = zeta.read(SOURCE)
    horse = load(raw)
    if hashlib.sha256(raw).hexdigest()!="65edf91fa01b61ef0d71a8f9a581d84072f9c1d6421fdcd7383978230fa88e82":
        raise ValueError("Unexpected Zeta Buttercup source")
    if [g.data.num_vertices for g in horse.roots[0].children] != [5107,420]:
        raise ValueError('Unknown Zeta horse geometry')
    game_bsa = BSA(ttw/'Fallout - Meshes.bsa')
    rig = load(game_bsa.read('meshes/creatures/nvbighorner/skeleton.nif'))
    output = DEST/'Meshes/Creatures/FCButtercup'
    output.mkdir(parents=True, exist_ok=True)
    bones = {}
    def bone(key, pivot, parent=None):
        node = N.NiNode()
        node.name = ('FCButter'+key).encode()
        node.flags = 14
        node.scale = 1
        node.rotation.set_identity()
        if parent:
            obj, base = bones[parent]
            delta = np.array(pivot)-base
        else:
            obj = rig.roots[0]
            node.scale = SCALE
            node.rotation.m_11 = node.rotation.m_22 = 0
            node.rotation.m_12 = -1
            node.rotation.m_21 = 1
            delta = (0,0,54.62517*SCALE)
        node.translation.x,node.translation.y,node.translation.z = map(float,delta)
        obj.add_child(node)
        bones[key] = (node,np.array(pivot))
    bone('Body',(0,0,0))
    bone('Neck',(-25,0,14),'Body')
    bone('Head',(-42,0,45),'Neck')
    bone('EarL',(-43,-5,54),'Head')
    bone('EarR',(-43,5,54),'Head')
    bone('Tail',(35,0,15),'Body')
    for front in (True, False):
        for side,y in [('L',-13.4),('R',13.4)]:
            k = ('Front' if front else 'Rear')+side
            bone(k+'Upper',(-22 if front else 22,y,3),'Body')
            bone(k+'Shin',(-22 if front else 34,y,-30 if front else -26),k+'Upper')
            bone(k+'Hoof',(-23 if front else 26,y,-53),k+'Shin')
    used = set()
    count = 0
    for index, shape in enumerate(horse.roots[0].children):
        for name, tris in group_triangles(shape).items():
            obj,pivot = bones[name]
            piece = load(raw).roots[0].children[index]
            # A chrome cubemap on the enlarged toy clips the yellow paint in daylight.
            if index==0:
                for prop in piece.properties:
                    if isinstance(prop, N.BSShaderPPLightingProperty):
                        prop.shader_flags.sf_environment_mapping = 0
                        prop.texture_set.textures[4] = b''
            # The installed TTW diffuse is silver. Bake a weathered Fallout yellow
            # enamel tint into the shell vertices (chipped paint exposing rust/steel,
            # undercarriage grime, sun-faded upper plates) and dust/patina bare metal.
            if index==0:
                verts = piece.data.vertices
                for vi, tint in enumerate(piece.data.vertex_colors):
                    vx, vy, vz = (verts[vi].x, verts[vi].y, verts[vi].z) if vi < len(verts) else (0.0, 0.0, 0.0)
                    # Deterministic spatial noise for worn Fallout paint & grime
                    h = math.sin(vx * 0.37 + vy * 0.53 + vz * 0.29) * 43758.5453
                    n = h - math.floor(h)
                    h2 = math.sin(vx * 0.11 - vy * 0.17 + vz * 0.19) * 19341.13
                    patch = h2 - math.floor(h2)
                    grime = max(0.58, min(1.0, 0.84 + vz * 0.0045))
                    if name in ('Body','Head') or name.endswith('Upper'):
                        if patch < 0.18:
                            # Chipped enamel down to rusted/oxidized steel
                            tint.r *= 0.48 * grime
                            tint.g *= 0.34 * grime
                            tint.b *= 0.24 * grime
                        else:
                            # Sun-bleached dusty ochre enamel with subtle mottling
                            fade = 0.84 + 0.14 * n
                            tint.r *= 0.90 * fade * grime
                            tint.g *= 0.62 * fade * grime
                            tint.b *= 0.12 * fade * grime
                    else:
                        # Bare steel joints/legs/hooves: oil grime + wasteland dust
                        patina = 0.68 + 0.18 * n
                        tint.r *= patina * grime
                        tint.g *= (patina * 0.95) * grime
                        tint.b *= (patina * 0.88) * grime
            piece.name = ('FCButter'+name+':'+str(index)).encode()
            piece.translation.x,piece.translation.y,piece.translation.z = map(float,-pivot)
            piece.data.set_strips([list(t) for t in tris])
            if len(piece.data.get_triangles()) != len(tris):
                raise ValueError('Bad partition '+name)
            obj.add_child(piece)
            count += len(tris)
            used.add(name)
    if used != set(bones):
        raise ValueError(set(bones)-used)
    buf = io.BytesIO()
    rig.write(buf)
    check = load(buf.getvalue())
    if sum(b.name.startswith(b'FCButter') for b in check.blocks if isinstance(b,N.NiNode)) != 18:
        raise ValueError('Incomplete hierarchy')
    (output/'Skeleton.nif').write_bytes(buf.getvalue())
    prefix = 'meshes\\creatures\\nvbighorner\\'
    for key in game_bsa.entries:
        if key.startswith(prefix) and key.endswith('.kf'):
            dest = output/key[len(prefix):]
            dest.parent.mkdir(parents=True,exist_ok=True)
            data=game_bsa.read(key)
            # Keep native locomotion tracks, mute template foot/voice events.
            # Fixed-width labels preserve the KF string table and block offsets.
            if dest.name.lower() in ('mtforward.kf','mtfastforward.kf'):
                for cue in (b'Right',b'Left',b'BackRight',b'BackLeft',b'Auxiliary2'):
                    data=data.replace(b'Enum: '+cue,b'FC  : '+cue)
            dest.write_bytes(data)
    source = next(data for tag,fid,_,data in records(game/'FalloutNV.esm',{'CREA'})
                  if fid==0x1544b8 and tag=='CREA')
    if not source.startswith(b'EDID') or b'VCrFarmBigHorner\0' not in source:
        raise ValueError('Unexpected creature template')
    replace = {b'EDID':b'FCButtercupMount\0', b'FULL':b'Giddyup Buttercup\0',
               b'MODL':b'creatures\\FCButtercup\\Skeleton.nif\0',
               b'OBND':struct.pack('<6h',-26,-81,0,26,100,168),
               b'BNAM':struct.pack('<f',1)}
    skip = {b'NIFZ',b'NIFT',b'CNTO',b'PKID',b'EITM',b'EAMT',b'INAM',b'TPLT',b'CSCR'}
    body = b''
    for key,val in fields(source):
        if key in skip:
            continue
        if key==b'ACBS':
            val = val[:-2]+b'\0\0'
        body += sub(key.decode(),replace.get(key,val))
    scripts = DEST/'NVSE/user_defined_functions'
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts/'FCButtercupCall.txt').write_bytes((ROOT/'vehicle-vr/FCButtercupCall.txt').read_bytes())
    # Reuse the game's own randomized mechanical one-shots at a lower
    # level. These are new forms, so stock robots keep their original mix.
    sounds = b''
    templates = {fid:data for tag,fid,_,data in records(game/'FalloutNV.esm',{'SOUN'})
                 if tag=='SOUN' and fid in (0x16aec1,0x20e3a)}
    for idx,(template,expected,name,attenuation) in enumerate((
            (0x16aec1,b'AMBSecuritronVaultServo',b'FCButterServo',2800),
            (0x20e3a,b'NPCRobotProtectronFootRight',b'FCButterClack',2100)),1):
        parts=dict(fields(templates[template]))
        if parts[b'EDID']!=expected+b'\0' or len(parts[b'SNDD'])!=36:
            raise ValueError('Unexpected sound template')
        parts[b'EDID']=name+b'\0'
        params=bytearray(parts[b'SNDD'])
        struct.pack_into('<H',params,8,attenuation)
        parts[b'SNDD']=bytes(params)
        sounds+=rec('SOUN',b''.join(sub(k.decode(),v) for k,v in parts.items()),0x01000800+idx)
    # Four organic salvage parts so players can scavenge & assemble Buttercup
    # across both Mojave and Capital Wasteland (or bypass via Sandbox override).
    misc_templates = {fid:data for tag,fid,_,data in records(game/'FalloutNV.esm',{'MISC'})
                      if tag=='MISC' and fid in (0x22109,0x31944,0x13b2b1,0x33bc6)}
    misc_recs = b''
    for idx,(template,edid,full,val,wt) in enumerate((
            (0x22109, b'FCButterHead',  b'Buttercup Head Assembly',       120, 4.0),
            (0x31944, b'FCButterBody',  b'Buttercup Torso Frame',         160, 8.0),
            (0x13b2b1,b'FCButterLegs',  b'Buttercup Articulated Legs',    140, 6.0),
            (0x33bc6, b'FCButterDrive', b'Buttercup Micro-Fusion Drive',  180, 5.0)), 3):
        parts = dict(fields(misc_templates[template]))
        parts[b'EDID'] = edid + b'\0'
        parts[b'FULL'] = full + b'\0'
        parts[b'DATA'] = struct.pack('<If', val, wt)
        misc_recs += rec('MISC', b''.join(sub(k.decode(), v) for k, v in parts.items()), 0x01000800 + idx)
    header = sub('HEDR',struct.pack('<fII',1.34,10,0x807))+sub('CNAM',b'Filthy Casual\0')
    header += sub('MAST',b'FalloutNV.esm\0')+sub('DATA',bytes(8))
    (DEST/ESP).write_bytes(rec('TES4',header)+grp(b'SOUN',0,sounds)+grp(b'MISC',0,misc_recs)+grp(b'CREA',0,rec('CREA',body,0x01000800)))
    print(len(bones),'pivots',count,'triangles',hashlib.sha256(raw).hexdigest(),DEST)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('ttw',type=Path)
    parser.add_argument('game',type=Path)
    args = parser.parse_args()
    build(args.ttw,args.game)
