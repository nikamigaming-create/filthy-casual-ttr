"""Read back the generated ESP, skinned slots and UI. Does not start the game."""
from collections import Counter
import io
import mmap
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import race_payload as data, race_buttons, race_looks, race_armor, robot_cell
from tools.build_playable_races import OUT, TTW, MESHES_BSA, NifFormat, TRAITS, bsa_extract, mat4_from_skin
from wastes.plugin_records import records, fields, body


def require(ok, *context):
    if not ok:
        raise ValueError(context)


def interfaces(payload):
    """Both editors and the runtime have to agree with the built plugin."""
    for script in (data.LOOT,data.INTERLOCK,data.MCM_PAGE):
        source = ROOT/'native-scripts'/Path(*script.parts[2:])
        require(payload[script] == source.read_bytes(), 'stale race handler',script)
    xml = payload[data.UI].decode('latin1')
    for i,(_,name) in enumerate(data.LOOKS,1):
        require(xml.count(f'name="FC_header_{i}"')==1, 'missing race label',name)
        preset=f'name="FC_preset_{i}"'
        require(xml.count(preset)==int(bool(data.FAMILIES[i-1])), 'wrong face controls',name)
        if preset in xml:
            tile=xml.split(preset,1)[1].split('</text>',1)[0]
            require(f'<string> {name} </string>' in tile and
                    f'trait="_fcLook"/><eq> {i} </eq>' in tile, 'wrong fixed preset',name)
    for i,badge in enumerate((*race_buttons.BADGES,'Nightkin'),1):
        tile=xml.split(f'name="FC_{badge}_stats"',1)[1].split('</image>',1)[0]
        require(f'trait="_fcPerk"/><eq> {i} </eq>' in tile and
                badge+'Stats.dds' in tile,'wrong stat strip',badge)
        if i!=1:
            for page in (2,3):
                for line in range(3):
                    require(xml.count(f'name="FC_info_{i}_{page}_{line}"')==1,
                            'missing fixed-model limits',badge,page,line)
    return xml


def textures(payload):
    # All the generated shader paths are length-prefixed, root-relative
    # strings in these NIFs. Reuse the local archive reader without writing
    # out any of the source art. A leftover loose preview file cannot help.
    refs=set()
    for file,raw in payload.items():
        if file.suffix!='.nif':continue
        for match in re.finditer(rb'(?i)textures[\\/][^:\x00-\x1f]+?\.dds',raw):
            size=struct.unpack_from('<I',raw,match.start()-4)[0]
            require(size==len(match[0]),'unexpected texture path',file,match[0])
            refs.add(match[0].decode('ascii').lower().replace('/','\\'))
    remaining=set(refs)
    for file,raw in payload.items():
        if file.suffix=='.dds':
            require(raw.startswith(b'DDS '),'invalid local texture',file)
            remaining.discard(str(file).lower())
    stock=len(remaining)
    for name in ('Fallout - Textures.bsa','Fallout - Textures2.bsa','Fallout3 - Textures.bsa'):
        if not remaining:break
        found=bsa_extract(TTW/name,remaining)
        require(all(raw.startswith(b'DDS ') for raw in found.values()),'invalid texture in',name)
        remaining-=found.keys()
    require(refs and not remaining,'missing NIF textures',sorted(remaining))
    print('Resolved',len(refs),'NIF textures including',stock,'from the local game archives.')


def num(raw):
    return int.from_bytes(raw[:4], 'little')


def forms(raw):
    decoded = {}
    counts = Counter()
    for typ, fid, flags, pos, length, _ in records(raw):
        if typ == b'TES4':
            continue
        require(fid >> 24 == 1 and fid not in decoded, 'conflicting id', hex(fid))
        decoded[fid] = list(fields(body(raw, flags, pos, length)))
        counts[typ] += 1
    require(counts == {b'RACE':36, b'SPEL':4, b'PERK':4, b'NPC_':136, b'HAIR':6,b'ARMO':9,b'MISC':1}, counts)
    require(struct.unpack_from('<II',raw,34)==(sum(counts.values())+len(counts),data.MCM_ITEM+1),'record count')
    for i,p in enumerate(race_armor.ARMOR):
        fields_ = dict(decoded[0x1000A00+i])
        require(num(fields_[b'BMDT'])==1<<p.slot and p.slot in (2,18,19), 'slot',p.name)
        require(struct.unpack('<IfI',fields_[b'DNAM'])==(0,p.dt,0),'armor DT',p.name)
        require(fields_[b'MODL']==fields_[b'MOD3'] and
                Path('meshes')/fields_[b'MODL'][:-1].decode() in data.FILES,'wearable',p.name)
        require(not any(k in fields_ for k in (b'SCRI',b'EITM',b'BIPL')),'inherited outfit',p.name)
    presets = Counter()
    faces = {}
    for fid, pairs in decoded.items():
        npc = dict(pairs)
        if b'ACBS' in npc and num(npc[b'ACBS']) & 4:
            eyes=dict(decoded[num(npc[b'RNAM'])])[b'ENAM']
            require((num(npc[b'ENAM']),) in struct.iter_unpack('<I',eyes),'preset eyes',fid)
            presets[num(npc[b'RNAM']), num(npc[b'ACBS']) & 1] += 1
            faces.setdefault((num(npc[b'RNAM']),num(npc[b'ACBS'])&1),set()).add(npc[b'FGGS'])
    for i, (model, name) in enumerate(data.LOOKS):
        adult = 0x1000000+data.race_id(i)
        kid = 0x1000000+data.race_id(i,True)
        for fid in (adult, kid):
            props = dict(decoded[fid])
            require(props[b'FULL'].decode().rstrip('\0')==name+(' (Young)' if fid==kid else ''),'look label')
            require(props[b'ENAM'] and props[b'HNAM'], 'Missing eye or hair list', hex(fid))
            sizes = struct.unpack_from('<4fI', props[b'DATA'], 16)
            require(np.allclose(sizes[:4], .8 if fid==kid else 1.0), 'Size', sizes)
            require(sizes[4] == (4 if fid==kid else 1), 'Race flags', sizes)
            link = (b'ONAM', adult) if fid==kid else (b'YNAM', kid)
            require(num(props[link[0]]) == link[1], 'Broken age link')
            for sex in (0, 1):
                n = (10 if not data.FAMILIES[i] else 1) if fid==adult else 0
                require(presets[fid, sex] == n and len(faces.get((fid,sex),()))==n,'chargen presets',fid,sex)
            if data.FAMILIES[i]:
                models = [v.rstrip(b'\0').decode().split('\\')[-1] for k,v in decoded[fid] if k==b'MODL']
                for slot in data.SLOTS:
                    require(models.count(model+slot+'.nif') == 2, models)
                require((b'ICON',(race_looks.portrait_map(model)+'.dds\0').encode()) in decoded[fid], 'portrait map',model)
            else:
                ids = struct.unpack('<12I',props[b'HNAM'])
                require(len(set(ids))==12 and len(props[b'ENAM'])==5*4,'ghoul options')
                require(set(struct.unpack('<5I',props[b'ENAM']))=={0x35E4F,0x4255,0x4252,0x4253,0x4256},
                        'ghoul eyes need installed textures',fid)
                for j in ids:
                    if j>>24:
                        require(num(dict(decoded[j])[b'DATA'])&1,'unplayable hair',j)
                if i:
                    for f in (False,True):
                        for part in data.SKIN_PARTS:
                            icon=(race_looks.skin_path(model,f,part)+'.dds\0').encode()
                            require((b'ICON',icon) in decoded[fid], 'ghoul map',model,part)
    for i, (name,desc,icon,traits) in enumerate(TRAITS):
        adult = 0x1000800+i
        perk = decoded[adult+0x50]
        spell = decoded[adult+0x40]
        require(dict(perk)[b'FULL'] == name.encode()+b'\0', name)
        require([v for k,v in perk if k==b'DATA'] == [bytes([0,0,1,0,0]),struct.pack('<I',adult+0x40)],
                'single rank ability', name)
        actual = [(num(v), num(spell[j+1][1]), num(spell[j+1][1][16:]))
                  for j,(k,v) in enumerate(spell) if k==b'EFID']
        plating = [(0x1630ef,4,76)]*4 if i==2 else []
        require(actual == [*traits,(0x15179,100,20),*plating], name, actual)
        conditions = [(num(spell[j-2][1]),struct.unpack('<If5I',v)) for j,(k,v) in enumerate(spell) if k==b'CTDA']
        require(conditions == ([(0x1630ef,(0x60,level,80,0,0,2,0x14)) for level in (10,20,30,40)] if i==2 else []),
                'factory armor progression',conditions)
    print('ESP passed. 18 age pairs, 126 native adult presets, four perks and nine armor pieces.')


def body_shape(shape):
    """Compare the fitted shape to the base, ignoring only its runtime name."""
    skin = shape.skin_instance
    return (
        shape.translation.as_list(), shape.rotation.as_list(), shape.scale,
        [v.as_list() for v in shape.data.vertices], list(shape.data.get_triangles()),
        [(b.name,[(w.index,w.weight) for w in r.vertex_weights])
         for b,r in zip(skin.bones,skin.data.bone_list,strict=True)],
        [tuple(p.texture_set.textures) for p in shape.properties
         if isinstance(p,NifFormat.BSShaderPPLightingProperty) and p.texture_set],
    )


def vertex_weights(shape,name):
    """Each copy on the GPU must use the same bones as the CPU skin."""
    skin=shape.skin_instance
    weights=[dict() for _ in shape.data.vertices]
    bones=[b.name for b in skin.bones]
    require(len(set(bones))==len(bones),'duplicate bone',name)
    for bone,rec in zip(bones,skin.data.bone_list,strict=True):
        for w in rec.vertex_weights:
            require(bone not in weights[w.index] and w.weight>0,'invalid weight',name,w.index)
            weights[w.index][bone]=w.weight
    require(all(0<len(w)<=4 and abs(sum(w.values())-1)<.001 for w in weights),
            'lost vertex weights',name)
    mapped=set()
    for p in skin.skin_partition.skin_partition_blocks:
        require(p.has_vertex_map and len(p.vertex_map)==p.num_vertices,'GPU vertex map',name)
        palette=[bones[i] for i in p.bones]
        for index,ids,values in zip(p.vertex_map,p.bone_indices,p.vertex_weights,strict=True):
            actual={palette[b]:w for b,w in zip(ids,values,strict=True) if w}
            expected=weights[index]
            require(actual.keys()==expected.keys() and
                    all(abs(w-actual[b])<1e-5 for b,w in expected.items()),
                    'GPU bone mismatch',name,index,expected,actual)
            mapped.add(index)
    require(len(mapped)==len(weights),'unmapped GPU vertex',name)
    return weights


def geometry(payload):
    bodies = {}
    for model in data.MODELS:
        edges = {}
        for slot in data.SLOTS:
            name = model + slot
            file = NifFormat.Data()
            file.read(io.BytesIO(payload[data.MESH / (name+'.nif')]))
            shapes = [ch for ch in file.roots[0].children if isinstance(ch,NifFormat.NiTriBasedGeom)]
            require(shapes, name)
            if slot=='Body' and model in data.MUTANTS:
                bodies[model]=[(s.name,body_shape(s)) for s in shapes]
                pants = b'VaultPants' if model=='Vault' else b'Trousers00:0'
                require(any(s.name==pants for s in shapes), 'hips',model)
                if model in ('Vault','Scout'):
                    jacket=b'VaultShirt' if model=='Vault' else b'objlo_dup:0'
                    require(any(s.name==jacket for s in shapes),'missing outfit',model)
            points = {}
            all_bones = set()
            for shape in shapes:
                skin = shape.skin_instance
                v = np.array([p.as_list() for p in shape.data.vertices])
                tri = np.asarray(shape.data.get_triangles())
                require(set(tri.flat)==set(range(len(v))), 'unused vertex', name)
                require(np.isfinite(v).all() and len(v)>2 and len(tri)>0, name)
                a,b,c = v[tri].transpose(1,0,2)
                area = np.linalg.norm(np.cross(b-a,c-a),axis=1)
                require(area.min()>1e-7, 'collapsed triangles', name, area.min())
                blocks = skin.skin_partition.skin_partition_blocks
                require(sum(p.num_triangles for p in blocks)==len(tri), 'GPU triangle count', name)
                weights = vertex_weights(shape,name)
                used = {bone.name for bone in skin.bones}
                all_bones.update(used)
                if slot=='Head':
                    require(used == {b'Bip01 Head'}, 'portrait weights', name, used)
                    require(np.allclose(shape.translation.as_list(), -mat4_from_skin(skin.data.skin_transform)[:3,3]),
                            'face bind offset', name)
                for p,w in zip(v,weights):
                    points.setdefault(tuple(p),[]).append(w)
            edges[slot] = points
            if slot.endswith('Hand'):
                side = 'L' if slot=='LeftHand' else 'R'
                require(any(b.startswith(f'Bip01 {side} Thumb'.encode()) for b in all_bones), 'missing thumb',name)
                seam = set(edges['Body']) & set(points)
                require(len(seam)>=3 and all(all(w==points[p][0] for w in edges['Body'][p]+points[p])
                                             for p in seam),
                        'animated wrist seam',name,len(seam))
                if model in data.MUTANTS:
                    forearm = f'Bip01 {side} Forearm'.encode()
                    require(len(seam)>=9 and sum({forearm:1} in ws for ws in points.values())>=18,
                            'missing sleeve return',name,len(points))
            if name=='SuperMutantHead':
                require(min(p[2] for p in points)<-10, 'short neck')
                require(min(p[1] for p in points)>-11, 'neck protrudes behind the mirror bust')
        print('Skin, partitions and both wrist seams passed for', model)
    for key in [*(m+c for m in data.MUTANTS for c in data.COATS),*('Mutant'+l for l in data.LIMBS)]:
        mesh = NifFormat.Data()
        mesh.read(io.BytesIO(payload[data.MESH/(key+'.nif')]))
        root = mesh.roots[0]
        pieces = [s for s in root.children if isinstance(s,NifFormat.NiTriBasedGeom)]
        require(pieces[0].name==('FCM'+key).encode(),'missing runtime marker',key)
        for coat in data.COATS:
            if not key.endswith(coat):continue
            torso=bodies[key.removesuffix(coat)]
            require(len(pieces)>len(torso),'missing armor layer',key)
            for n,(label,expected) in enumerate(torso):
                require((n==0 or pieces[n].name==label) and body_shape(pieces[n])==expected,
                        'fitted body, outfit or seams changed',key,label)
            layers=next(a.parts for a in race_armor.ARMOR if a.key==coat)
            require({s.name.split(b':')[0] for s in pieces[len(torso):]}==set(layers.encode().split()),
                    'wrong armor pieces',key)
        for s in pieces:
            skin = s.skin_instance
            vertex_weights(s,key)
            require(skin.skeleton_root==root and all(b in root.children for b in skin.bones),'skin root',key)
            require(len(s.data.get_triangles())==sum(b.num_triangles for b in skin.skin_partition.skin_partition_blocks),
                    'missing triangles',key)
            require(all(p.body_part!=1 for p in skin.partitions),'head skin on armor',key)
    print('Verified the fitted torsos and independently equipped arm and leg layers.')


def power_cell(payload):
    """Every stock cell in the correct order, all ten places and an empty red zero."""
    # Cross-check the world MODL of every usable stack from the installed
    # masters, before comparing the packed geometry to the original mesh.
    source=(ROOT/'robot_power.hpp').read_text()
    stacks=re.findall(r'\{(0x[\da-f]+),\d+,"(EC|MFC|ECP|BAT)"\}',source)
    require([kind for _,kind in stacks]==['EC','MFC','ECP']*5+['BAT'],'repair order',stacks)
    for master,dlc in (('FalloutNV.esm',False),('GunRunnersArsenal.esm',True)):
        wanted={int(form,16):kind for form,kind in stacks if (int(form,16)<0x1000)==dlc}
        with (TTW/master).open('rb') as file,mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ) as blob:
            for tag,form,flags,pos,size,_ in records(blob,tops=(b'AMMO',b'MISC')):
                key=form&0xffffff
                if key not in wanted or tag not in (b'AMMO',b'MISC'):continue
                kind=wanted.pop(key)
                model=dict(fields(body(blob,flags,pos,size)))[b'MODL'].rstrip(b'\0').decode().lower()
                require('meshes\\'+model==robot_cell.MODELS[('EC','MFC','ECP','BAT').index(kind)],
                        'wrong held model for stack',master,hex(form),model)
        require(not wanted,'missing stock power source',wanted)
    packed=NifFormat.Data()
    packed.read(io.BytesIO(payload[data.MESH/'PowerCell.nif']))
    shape={obj.name.decode():obj for obj in packed.roots[0].children}
    expected={f'FCStock{i}' for i in range(4)}|{f'FCDigit{i}{n}' for i in range(10) for n in range(10)}
    require(set(shape)==expected|{'FCZero','FCFlow0','FCFlow1'},'charger parts',set(shape)^expected)
    raw=bsa_extract(MESHES_BSA,set(robot_cell.MODELS))
    for i,path in enumerate(robot_cell.MODELS):
        original=NifFormat.Data()
        original.read(io.BytesIO(raw[path]))
        source=original.roots[0].children[0]
        cell=shape[f'FCStock{i}'].children[0]
        require([v.as_list() for v in cell.data.vertices]==[v.as_list() for v in source.data.vertices]
                and list(cell.data.get_triangles())==list(source.data.get_triangles())
                and cell.scale==source.scale,'altered stock geometry',path)
        def textures_of(obj):
            return [tuple(p.texture_set.textures) for p in obj.properties if getattr(p,'texture_set',None)]
        require(textures_of(source) and textures_of(source)==textures_of(cell),'stock cell material',path)
    require(not any(type(b).__name__.startswith('bhk') for b in packed.blocks),'charger collision')
    font=Image.open(io.BytesIO(payload[data.SKINS/'PowerCell.dds']))
    for i in range(11):
        r,g,b,_=font.getpixel((i%4*64+52,i//4*96+24)) if i not in (5,6) else font.getpixel((i%4*64+10,i//4*96+24))
        require((r>200 and g<120) if i==10 else (g>225 and r<205),'unlit charger digit',i)
    print('16 stock stacks, four matching world models, lit digits and red zero verified.')


def check():
    payload = data.payload(OUT)
    require(len(payload)==len(data.FILES),'duplicate payload')
    forms(payload[Path(data.ESP)])
    textures(payload)
    geometry(payload)
    xml = interfaces(payload)
    power_cell(payload)
    for badge in race_buttons.BADGES:
        art = Image.open(io.BytesIO(payload[data.ART/(badge+'.dds')]))
        require(art.size==(512,32) and art.getchannel('A').getextrema()==(0,255), badge)
        require(art.getchannel('A').getbbox()[2]<=320, 'cropped badge',badge)
        require(xml.count('name="FC_'+badge+'"')==1 and badge+'.dds' in xml, badge)
    for badge in (*race_buttons.BADGES,'Nightkin'):
        signs=Image.open(io.BytesIO(payload[data.ART/(badge+'Stats.dds')])).getchannel('A')
        minus=round(race_buttons.STAT_W*293/512)
        plus=round(race_buttons.STAT_W*25/512)
        require(signs.size==(256,64) and signs.getpixel((minus,21))>224 and
                signs.getpixel((minus,12))<20 and signs.getpixel((plus,12))>224, 'clear signs',badge)
        require(signs.getbbox()[2]<=race_buttons.STAT_W and signs.getbbox()[3]<=36, 'cropped hint',badge)
        require(race_buttons.STAT_X>=144 and race_buttons.STAT_X+race_buttons.STAT_W<=320,
                'insufficient header or bezel clearance')
        require(badge+'Stats.dds' in xml, 'missing stats texture',badge)
    for tile in ('RSM_next_button','RSM_back_button','RSM_list_item'):
        require(xml.count('name="'+tile+'"')==1,tile)
    require('Rads heal' in xml and 'No hairstyles' in xml and '<_fcMirror>' in xml and
            '<_fcLook>' in xml and 'FC_cycle_1' in xml,'race details')
    for key,raw in payload.items():
        if data.SKINS in key.parents and key.suffix=='.dds':
            image=Image.open(io.BytesIO(raw))
            image.load()
            require(max(image.size)<=1024 and min(image.size)>=(32 if key.stem.endswith('_sk') else 128),
                    'skin dimensions',key)
        if key.stem.startswith('Glowing') and key.suffix=='.nif':
            mesh = NifFormat.Data()
            mesh.read(io.BytesIO(raw))
            masks=[prop.texture_set.textures[2] for prop in mesh.blocks
                   if isinstance(prop,NifFormat.BSShaderPPLightingProperty) and prop.texture_set
                   and prop.texture_set.textures[2].endswith(b'_g.dds')]
            require(len(masks)==1 and Path(masks[0].decode()) in payload,'emission',key)
    print('Button masks, native targets and limits passed.',len(payload),'files.')


if __name__ == '__main__':
    check()

