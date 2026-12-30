"""Pack authored Blender surfaces as Fallout 3/New Vegas 20.2.0.7, 11/34."""
from collections import defaultdict
from pathlib import Path
import time
import numpy as np
from PIL import Image
time.clock=time.perf_counter  # PyFFI 2.2.3 compatibility
from pyffi.formats.nif import NifFormat as N

folder=Path('FilthyCasual/EasyPeasy')

def swatch(path,spec):
    from patina import swatch as generate
    diffuse,normal=generate(*spec)
    for image,dest in ((diffuse,path),(normal,path.with_name(path.stem+'_n.dds'))):
        Image.fromarray(image).save(dest)
def node(name):
    item=N.NiNode()
    item.flags=14
    item.scale=1
    item.name=('FCEP_'+name).encode('ascii')
    item.rotation.set_identity()
    return item

def finish(mat,spec):
    rgb,metal,rough,grain,emit=spec
    material=N.NiMaterialProperty()
    material.name=mat.encode()
    material.alpha=1
    material.glossiness=round(6+32*(1-rough))
    for color,value in ((material.ambient_color,1),(material.diffuse_color,1),
                        (material.specular_color,.014+.053*metal),(material.emissive_color,.45*emit)):
        color.r=color.g=color.b=value
    shader=N.BSShaderPPLightingProperty()
    shader.shader_type=shader.smooth=1
    shader.shader_flags.sf_specular=mat in ('Buckle','Brass')
    shader.shader_flags.sf_z_buffer_test=1
    shader.shader_flags_2.sf_2_z_buffer_write=1
    shader.shader_flags_2.sf_2_vertex_colors=1
    ts=N.BSShaderTextureSet()
    ts.num_textures=6
    ts.textures.update_size()
    for i,suffix in enumerate(('.dds','_n.dds')):
        ts.textures[i]=str('textures'/folder/(mat+suffix)).replace('/','\\').encode()
    shader.texture_set=ts
    return material,shader

def shape(name,mat,spec,verts,tris):
    geo=N.NiTriShape()
    geo.scale=1
    geo.flags=14
    geo.name=('FCEP_'+name+'_'+mat).encode()
    geo.rotation.set_identity()
    mesh=N.NiTriShapeData()
    geo.data=mesh
    mesh.num_vertices=len(verts)
    mesh.has_vertices=mesh.has_normals=mesh.has_vertex_colors=True
    mesh.vertex_colors.update_size()
    # Keep enamel and the lenses below the porch's daylight bloom threshold.
    level={'Lens':.288,'Ivory':.325,'Enamel':.461,'Lip':.451,'Iron':.51,
           'Denim':.7,'Fade':.66,'Pupil':.14,'Ink':.22,'Gasket':.39,'Felt':.61}.get(mat,.51)
    for color,data in zip(mesh.vertex_colors,verts):
        color.r,color.g,color.b,color.a=level*.81,level,level*1.18,1.
        if mat in ('Iron','Enamel','Lip'):
            color.r,color.g,color.b=level*.82,level*.955,level*1.49
        aged=data[8]
        color.r*=aged
        color.g*=aged
        color.b*=aged**1.23
    mesh.num_uv_sets=1
    for attr in (mesh.vertices,mesh.normals,mesh.uv_sets):attr.update_size()
    for data,p,n,uv in zip(verts,mesh.vertices,mesh.normals,mesh.uv_sets[0]):
        p.x,p.y,p.z,n.x,n.y,n.z,uv.u,uv.v=data[:8]
    mesh.set_triangles(tris)
    mesh.update_center_radius()
    geo.update_tangent_space()
    for prop in finish(mat,spec):geo.add_property(prop)
    return geo

def export(doc,dest):
    out=dest/'meshes'/folder/'Prospector.nif'
    tex=dest/'textures'/folder
    out.parent.mkdir(parents=True,exist_ok=True)
    tex.mkdir(parents=True,exist_ok=True)
    doc_nif=N.Data(version=0x14020007,user_version=11,user_version_2=34)
    doc_nif.header.endian_type=1
    doc_nif.header.export_info.creator=b'Filthy Casuals'
    root=node('Bindings')
    doc_nif.roots=[root]
    nodes={}
    rig=doc['rig']
    for name,part in rig.items():
        n=nodes[name]=node(name)
        if 'parent' in part:
            owner=part['parent']
            nodes[owner].add_child(n)
            n.translation.x,n.translation.y,n.translation.z=np.subtract(part['origin'],rig[owner]['origin'])
            if name=='Lids':n.scale=.001
        else:
            # PyFFI represents affine transforms with row vectors. Cancel the
            # rest rotation once, leaving each pivot free to follow the game.
            r=np.array(part['axes'])
            assert np.allclose(r@r.T,np.identity(3),atol=.00015)
            for i,row in enumerate(r.T,1):
                for j,v in enumerate(row,1):setattr(n.rotation,'m_%d%d'%(i,j),v)
            root.add_child(n)
    crown=node('Crown')
    crown.name=b'FC_DialogueCrown'
    crown.translation.z=61
    nodes['Head'].add_child(crown)
    groups=defaultdict(lambda:([],[]))
    for name,mat,vs,fs in doc['parts']:
        vertices,indices=groups[name,mat]
        offset=len(vertices)
        vertices.extend(vs)
        indices.extend(tuple(offset+i for i in f) for f in fs)
    palette=doc['palette']
    for key in sorted({k[1] for k in groups}):
        swatch(tex/(key+'.dds'),palette[key])
    for (name,mat),(vs,fs) in groups.items():
        nodes[name].add_child(shape(name,mat,palette[mat],vs,fs))
    check=N.Data()
    with out.open('wb') as f:doc_nif.write(f)
    with out.open('rb') as f:check.read(f)
    assert (check.version,check.user_version,check.user_version_2)==(0x14020007,11,34)
    blocks=list(check.get_global_iterator())
    assert len([n for n in blocks if isinstance(n,N.NiNode)])==len(nodes)+2
    assert len([n for n in blocks if isinstance(n,N.NiTriShape)])==len(groups)
    for g in blocks:
        if not isinstance(g,N.NiTriShape):continue
        d=g.data
        assert 0<d.num_vertices<65536 and 0<d.num_triangles<65536
        assert len(d.normals)==len(d.vertices)==len(d.tangents)==len(d.uv_sets[0])
        assert np.isfinite([[v.x,v.y,v.z] for vecs in (d.vertices,d.normals,d.tangents,d.bitangents) for v in vecs]).all()
    print('FNV robot',len(nodes),'pivots',len(groups),'batches',out.stat().st_size,'bytes')
