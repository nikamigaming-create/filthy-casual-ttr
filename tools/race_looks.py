"""Local, mipmapped skins for the player's age-linked races. No game data in source."""
import io
import struct

import numpy as np
from PIL import Image
from tools import race_payload as data

SM = 'creatures\\smspinebreaker\\'
BOT = 'creatures\\protectron\\'
SKIN = 'FilthyCasual\\Races\\'
# Diffuse, normal. The retail nightkin uses a different normal and the army
# robot has its own environment mask. All variants share the same wrist cuts.
MAPS = {
    'SuperMutant': (SM+'SM_1_D_1024_D', SM+'SM_1_N_1024_N'),
    'Nightkin': (SM+'SM3D1024_D', SM+'SM3D1024_N'),
    'Scout': (SM+'SM3D1024_D', SM+'SM3D1024_N'),
    'Vault': (SM+'SMSpineBreaker', SM+'SMSpineBreaker_n'),
    'Iron': (SM+'SM_2_D_1024_D', SM+'SM_2_N_1024_N'),
    'War': (SKIN+'War', SM+'SM_1_N_1024_N'),
    'Protectron': (BOT+'Protectron', BOT+'Protectron_n'),
    'Army': (BOT+'Protectron(Army)', BOT+'Protectron(Army)_n'),
    'Rust': (SKIN+'Rust', BOT+'Protectron_n'),
    'Rescue': (SKIN+'Rescue', BOT+'Protectron_n'),
    'Metro': (SKIN+'Metro', BOT+'Protectron_n'),
    'Outcast': (BOT+'Protectron(BOSOutcast)', BOT+'Protectron(BOSOutcast)_n'),
    'Cowboy': (SKIN+'Cowboy', BOT+'Protectron_n'),
}


def dds(image, path):
    """DX9 DXT, down to a single texel. Preserve the original alpha on glass."""
    fmt = 'DXT5' if image.mode == 'RGBA' else 'DXT1'
    levels = []
    while True:
        raw = io.BytesIO()
        image.save(raw, 'DDS', pixel_format=fmt)
        if not levels:
            header = bytearray(raw.getvalue()[:128])
        levels.append(raw.getvalue()[128:])
        if image.size == (1, 1):
            break
        image = image.resize(tuple(max(1, i//2) for i in image.size), Image.Resampling.LANCZOS)
    for offset,bits in ((8,0x20000),(108,0x400008)):
        struct.pack_into('<I',header,offset,struct.unpack_from('<I',header,offset)[0]|bits)
    struct.pack_into('<I',header,28,len(levels))
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(header+b''.join(levels))


def pixels(image):
    rgb = np.asarray(image.convert('RGB'),dtype=np.float32)
    light = rgb @ np.array([.29,.58,.13], dtype=np.float32)
    return rgb, light


def color(image):
    return Image.fromarray(np.clip(image,0,255).astype(np.uint8))


def ghoul(source, look):
    rgb, light = pixels(source)
    wounds = np.clip((rgb[:,:,0]-rgb[:,:,1]-16)/50,0,1)
    if look == 'Glowing':
        # The scars run hottest. Dark pores and tendons break up the emission.
        hot = np.clip(wounds*1.25 + light/280,0,1)
        tint = np.stack((light*(.43+hot*.46), light*1.48+hot*73, light*.41+hot*5),2)
        emission = (np.clip((light-28)*1.35,0,158) + 88*hot**3)
        return color(tint),color(np.repeat(emission[:,:,None],3,axis=2))
    if look == 'Ash':
        heat = wounds**2
        tint = np.stack((light*.63+heat*101,light*.6+heat*19,light*.66-heat*13),2)
    elif look == 'Pale':
        tint = np.stack((light*1.45+23-wounds*7,light*1.53+21-wounds*52,
                         light*1.58+18-wounds*29),2)
    elif look == 'Marked':
        # Lonesome Road has only a male body atlas. Match the exposed female
        # skin and higher-detail first-person hands to its scarlet tissue.
        tint = np.stack((light*1.45+wounds*18, light*.52+wounds*4, light*.41+wounds*3),2)
    else:
        raise ValueError(look)
    return color(tint),None


def enamel(source, look):
    """Use the chipped edges, bolts and vents already present in the atlas."""
    rgb, light = pixels(source)
    y,x = np.indices(light.shape, dtype=np.float32)/light.shape[0]
    if look=='Rust':
        oxide = np.clip((rgb[:,:,0]-rgb[:,:,2]+11)/25,0,1)
        rgb = rgb*.77 + light[:,:,None]*oxide[:,:,None]*[1.48,.45,.02]
    elif look in ('Metro','Cowboy'):
        # Two-tone transit enamel and dulled brass, retaining the metal wear.
        metro = look=='Metro'
        paint = np.empty_like(rgb)
        paint[:] = (.37,1.08,1.76) if metro else (1.49,.82,.43)
        bands = ((y>.603)&(y<.68)) | ((y>.33)&(y<.36)) | ((x>.764)&(x<.793))
        edge = ((y>.59)&(y<.601)) | ((y>.682)&(y<.693))
        paint[bands] = (3.17,2.31,.32) if metro else (2.9,2.07,.76)
        paint[edge] = (2.7,2.8,2.93) if metro else (.48,.34,.28)
        coat = np.clip((light-9)/23,0,1)*np.clip((187-light)/74,0,1)
        rgb += (paint-1)*light[:,:,None]*coat[:,:,None]
    elif look=='Rescue':
        bands = (((x + .6*y)*19)%1 < .51) & ((y>.67) | ((y>.27) & (y<.32)))
        paint = np.empty_like(rgb)
        paint[:] = (2.96,.54,.28)
        paint[bands] = (3.35,2.55,.8)
        # Twin ivory chevrons roll over the centre of the chest plate.
        stripe = (y-.25*np.abs(x-.5))
        paint[(np.abs(x-.5)<.31)&(((stripe>.59)&(stripe<.614))|
                                  ((stripe>.636)&(stripe<.657)))] = (3.2,3.2,2.91)
        coat = np.clip((light-20)/32,0,1)*np.clip((153-light)/54,0,1)
        rgb += (paint-1)*light[:,:,None]*coat[:,:,None]
    elif look=='War':
        # A weathered diagonal slash across the brow, adjacent ivory stripe
        # and matching bands down both forearms. Keep the teeth and eyes clear.
        stripe = x+.56*(y-.16)
        bands = (((stripe>.52)&(stripe<.586)) | ((stripe>.694)&(stripe<.716)))
        face = (y<.355)&(x>.29)&(x<.89)
        arms = (y>.375)&(y<.917)&(x>.62)&(x<.915)
        chalk = (((stripe>.59)&(stripe<.612))&face) | (((y*12)%1<.09)&arms)
        red = (bands&face) | (((y*12)%1<.58)&arms)
        wear = np.clip((light-19)/38,0,1)
        for mask,pigment in ((red,[3.0,.51,.27]),(chalk,[3.05,2.82,2.22])):
            rgb[mask] += (light[mask,None]*pigment-rgb[mask])*wear[mask,None]
    else:
        raise ValueError(look)
    return color(rgb)


def texture(stem):
    return ('textures\\'+stem+'.dds').encode()


def portrait_map(look):
    return SKIN+look+'Portrait' if look in data.PORTRAITS else MAPS[look][0]


def face_dir(female):
    return 'characters\\ghoul'+('female' if female else '')+'\\'


def skin_path(look,female,part):
    return SKIN+look+('F' if female else 'M')+'\\'+data.skin_name(part,female)


def paint(out, extract, archive, road):
    ghoul_maps = {face_dir(f)+data.skin_name(p,f)+s for f in (False,True)
                  for p in data.SKIN_PARTS for s in ('','_n','_sk')}
    variants = {'Rescue':BOT+'Protectron','War':MAPS['SuperMutant'][0],'Rust':BOT+'Protectron_Rusty',
                'Metro':BOT+'Protectron','Cowboy':BOT+'Protectron'}
    hands = {texture(face_dir(f)+data.skin_name('Hand',f)+'_1st'+s).decode().lower()
             for f in (False,True) for s in ('','_n','_sk')}
    gear = {'Iron':SM+'SM_HeadGear','Cowboy':BOT+'CowboyHat','Scout':SM+'Lily'}
    accessories = [base+s for base in gear.values() for s in ('_d','_n')]
    accessories.extend((*MAPS['Iron'],*MAPS['Scout'],*MAPS['Vault'],MAPS['Protectron'][1]))
    wanted = {texture(t).decode().lower() for t in ghoul_maps.union(variants.values(),
              (BOT+'ProtectronGlass',BOT+'ProtectronGlass_n',BOT+'ProtectronGlassBOS'),accessories)}
    raws = extract(archive,wanted)
    # TTW stores its extra 1st-person ghoul skins in the other game's BSA.
    # The engine silently appends _1st on exposed hands and fingerless gloves.
    hands.update(texture(BOT+k).decode().lower() for k in ('Protectron(BOSOutcast)',
                 'Protectron(BOSOutcast)_n','Protectron(BOSOutcast)_em'))
    raws.update(extract(archive.with_name('Fallout3 - Textures.bsa'),hands))
    wanted.update(hands)
    divide = 'characters\\nvdlc04\\markedmen\\'
    marked = {texture(divide+data.skin_name(p,False)+s).decode().lower()
              for p in data.SKIN_PARTS for s in ('','_n','_sk')}
    raws.update(extract(road,marked))
    wanted.update(marked)
    if set(raws)!=wanted:
        raise ValueError(('Missing race skin maps',wanted-set(raws)))
    def raw(stem):
        return raws[texture(stem).decode().lower()]
    for female in (False,True):
        for part in data.SKIN_PARTS:
            stem = face_dir(female)+data.skin_name(part,female)
            source = Image.open(io.BytesIO(raw(stem)))
            for look in data.GHOULS:
                folder = out/data.skin_dir(look,female)
                file = data.skin_name(part,female)
                if look=='Marked' and (not female or part=='HeadHuman'):
                    folder.mkdir(exist_ok=True,parents=True)
                    for suffix in ('','_n','_sk'):
                        owned = raw(divide+file+suffix)
                        (folder/(file+suffix+'.dds')).write_bytes(owned)
                        if part=='Hand':
                            (folder/(file+'_1st'+suffix+'.dds')).write_bytes(owned)
                    continue
                diffuse, glow = ghoul(source,look)
                dds(diffuse,folder/(file+'.dds'))
                if glow and part!='HeadHuman':
                    dds(glow,folder/(file+'_g.dds'))
                for suffix in ('_n','_sk'):
                    (folder/(file+suffix+'.dds')).write_bytes(raw(stem+suffix))
                if part=='Hand':
                    detailed = Image.open(io.BytesIO(raw(stem+'_1st')))
                    dds(ghoul(detailed,look)[0],folder/(file+'_1st.dds'))
                    for suffix in ('_n','_sk'):
                        (folder/(file+'_1st'+suffix+'.dds')).write_bytes(raw(stem+'_1st'+suffix))
    for look,base in variants.items():
        dds(enamel(Image.open(io.BytesIO(raw(base))),look),out/data.SKINS/(look+'.dds'))
    # The Vault suit's creature shader has four times the specular strength
    # of the Mojave mutants. Match the mirror's skin exposure without
    # changing the in-world arms, body, or the original actor's materials.
    diff,norm = (Image.open(io.BytesIO(raw(s))) for s in MAPS['Vault'])
    rgb,light = pixels(diff)
    skin = (.85*rgb+.15*light[...,None])*np.array([.71,.82,.84])
    dds(color(skin),out/data.SKINS/'VaultPortrait.dds')
    norm = norm.convert('RGBA')
    norm.putalpha(norm.getchannel('A').point(lambda v: round(v*.26)))
    dds(norm,out/data.SKINS/'VaultPortrait_n.dds')
    # The face generator takes one material per head. Keep the full width
    # of the original face in the upper half and tile the brim twice below.
    for look,attachment in gear.items():
        for j,suffix in enumerate(('','_n')):
            source = (out/data.SKINS/'Cowboy.dds').read_bytes() if look=='Cowboy' and not j else raw(MAPS[look][j])
            atlas = Image.new('RGBA' if j else 'RGB',(1024,1024))
            base = Image.open(io.BytesIO(source)).convert(atlas.mode)
            detail = Image.open(io.BytesIO(raw(attachment+('_n' if j else '_d')))).convert(atlas.mode)
            atlas.paste(base.resize((1024,512),Image.Resampling.LANCZOS))
            width = 512 if look=='Cowboy' else 1024
            for x in range(0,1024,width):
                atlas.paste(detail.resize((width,512),Image.Resampling.LANCZOS),(x,512))
            dds(atlas,out/data.SKINS/(look+'Portrait'+suffix+'.dds'))
    glass = Image.open(io.BytesIO(raw(BOT+'ProtectronGlass'))).convert('RGBA')
    _,light = pixels(glass)
    (out/data.SKINS/'OutcastGlass.dds').write_bytes(raw(BOT+'ProtectronGlassBOS'))
    (out/data.SKINS/'OutcastGlass_n.dds').write_bytes(raw(BOT+'ProtectronGlass_n'))
    for look,tint in (('Army',(.73,1.24,.5)), ('Rust',(1.72,.83,.3)), ('Rescue',(.25,1.45,2.1)),
                      ('Metro',(1.82,1.57,.57)),('Cowboy',(1.73,1.14,.65))):
        lens = color(light[:,:,None]*tint)
        lens.putalpha(glass.getchannel('A'))
        dds(lens,out/data.SKINS/(look+'Glass.dds'))
        (out/data.SKINS/(look+'Glass_n.dds')).write_bytes(raw(BOT+'ProtectronGlass_n'))


def repaint(out,nif):
    from tools.race_payload import MESH
    for i,(look,_) in enumerate(data.LOOKS[3:],3):
        family = data.FAMILIES[i]
        if not family or look in ('Vault','Scout'):
            continue
        base = data.LOOKS[family][0]
        slots = (*data.SLOTS,'Dome') if family==2 else data.SLOTS
        for slot in slots:
            # Iron has its own retargeted face harness.
            if look=='Iron' and slot=='Head':
                continue
            mesh = nif.Data()
            mesh.read(io.BytesIO((out/MESH/(base+slot+'.nif')).read_bytes()))
            changed = 0
            for prop in mesh.blocks:
                if not isinstance(prop,nif.BSShaderPPLightingProperty) or not prop.texture_set:
                    continue
                maps = prop.texture_set.textures
                if slot=='Dome':
                    maps[0],maps[1] = texture(SKIN+look+'Glass'),texture(SKIN+look+'Glass_n')
                elif maps[0].lower()==texture(MAPS[base][0]).lower():
                    maps[0],maps[1] = map(texture,MAPS[look])
                    if look in ('Army','Outcast') and len(maps)>5 and maps[5]:
                        maps[5] = texture(MAPS[look][0]+'_em')
                else:
                    continue
                changed += 1
            if not changed:
                raise ValueError(('No matching skin',look,slot))
            with (out/MESH/(look+slot+'.nif')).open('wb') as f:
                mesh.write(f)


def portraits(out,nif,raw):
    """FaceGen retains only the first shape. Weld the accessory geometry
    into its triangle buffer and bind all vertices exclusively to the head.
    """
    from tools import race_skin
    donor = nif.Data()
    donor.read(io.BytesIO(raw))
    part = next(b for b in donor.blocks if isinstance(b,nif.NiTriBasedGeom) and b.name==b'CowboyHat:0')
    for v in part.data.vertices:
        v.x,v.y,v.z = v.x*.71+.4,v.y*.71+3.5,v.z*.71+9.0
    for look in (*data.MUTANTS,'Cowboy'):
        path = out/data.MESH/(look+'Head.nif')
        head = nif.Data()
        head.read(io.BytesIO(path.read_bytes()))
        root = head.roots[0]
        face,*extras = [b for b in root.children if isinstance(b,nif.NiTriBasedGeom)]
        for extra in extras:
            root.remove_child(extra)
        if look=='Cowboy':
            extras.append(part)
        geo = face.data
        tris = list(geo.get_triangles())
        atlas = look in ('Cowboy','Iron','Scout')
        if look in data.PORTRAITS:
            prop = next(p for p in face.properties if isinstance(p,nif.BSShaderPPLightingProperty))
            for i,s in enumerate(('','_n')):
                prop.texture_set.textures[i] = texture(portrait_map(look)+s)
        if look=='Vault':
            # The legacy creature stores white RGBA for every vertex, unlike
            # other FaceGen heads. Drop it for the portrait only.
            geo.has_vertex_colors = 0
            geo.vertex_colors.update_size()
        if atlas:
            for uv in geo.uv_sets[0]:
                uv.v *= .5
        for extra in extras:
            offset = geo.num_vertices
            geo.num_vertices += extra.data.num_vertices
            for key in ('vertices','normals','tangents','bitangents','vertex_colors'):
                stream = getattr(geo,key)
                if not len(stream):
                    continue
                stream.update_size()
                if key=='vertex_colors' and not len(extra.data.vertex_colors):
                    for j in range(offset,geo.num_vertices):
                        pixel=stream[j]
                        pixel.r=pixel.g=pixel.b=pixel.a=1.
                    continue
                for i,v in enumerate(getattr(extra.data,key)):
                    stream[offset+i].deepcopy(v)
            geo.uv_sets.update_size()
            detail = extra==part or b'HeadGear' in extra.name or extra.name==b'objlo_dup:0'
            for i,uv in enumerate(extra.data.uv_sets[0]):
                dest = geo.uv_sets[0][offset+i]
                dest.u = uv.u*.5 if extra==part else uv.u
                dest.v = .5*(uv.v+int(detail)) if atlas else uv.v
            tris.extend(tuple(offset+i for i in tri) for tri in extra.data.get_triangles())
        race_skin.compact(face,tris,[1]*len(tris),portrait=True)
        with path.open('wb') as stream:
            head.write(stream)


def glow_meshes(out,nif,extract,archive):
    # Use the retail Glowing One shader convention only on exposed skin.
    # No fullscreen effect, placed light, spell, inventory item or camera quad.
    models = {('meshes\\characters\\_male\\'+('female' if f else '')+slot.lower()+'.nif'):(f,slot)
              for f in (False,True) for slot in ('UpperBody','LeftHand','RightHand')}
    raw = extract(archive,set(models))
    for path,(female,slot) in models.items():
        mesh = nif.Data()
        mesh.read(io.BytesIO(raw[path]))
        stem = skin_path('Glowing',female,'Hand' if slot.endswith('Hand') else slot)
        changed = 0
        for shape in mesh.blocks:
            if not isinstance(shape,nif.NiTriBasedGeom):
                continue
            shader = next((p for p in shape.properties if isinstance(p,nif.BSShaderPPLightingProperty)
                           and p.shader_type==14),None)
            if not shader:
                continue
            shader.shader_type = 1
            shader.shader_flags.sf_face_gen = 0
            shader.shader_flags.sf_alpha_texture = 1
            for i,suffix in enumerate(('','_n','_g')):
                shader.texture_set.textures[i] = texture(stem+suffix)
            prop = next(p for p in shape.properties if isinstance(p,nif.NiMaterialProperty))
            e = prop.emissive_color
            e.r,e.g,e.b = .195,.44,.065
            changed += 1
        if not changed:
            raise ValueError(('Missing skin shader',path))
        file = 'Glowing'+('F' if female else 'M')+slot.replace('UpperBody','Body')+'.nif'
        with (out/data.MESH/file).open('wb') as f:
            mesh.write(f)


def ghoul_part(tag,value,look):
    key = value.rstrip(b'\0').decode('ascii').lower()
    for f in (False,True):
        if tag==b'ICON':
            for part in data.SKIN_PARTS:
                if key==(face_dir(f)+data.skin_name(part,f)+'.dds').lower():
                    return (skin_path(look,f,part)+'.dds\0').encode()
        if tag==b'MODL' and look=='Glowing':
            for slot in ('UpperBody','LeftHand','RightHand'):
                if key=='characters\\_male\\'+('female' if f else '')+slot.lower()+'.nif':
                    return (SKIN+look+('F' if f else 'M')+slot.replace('UpperBody','Body')+'.nif\0').encode()
    return value
