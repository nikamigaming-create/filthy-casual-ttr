"""Separate owned window meshes into rigid panes. Never ship the outputs."""
import argparse, copy, io, json, time
from pathlib import Path
time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat as N

def components(vertices, triangles):
    keys = [tuple(round(c, 4) for c in v) for v in vertices]
    links = {}
    for i, tri in enumerate(triangles):
        for v in tri:
            links.setdefault(keys[v], []).append(i)
    unseen = set(range(len(triangles)))
    groups = []
    while unseen:
        todo = [min(unseen)]; unseen.remove(todo[0]); group = []
        while todo:
            i = todo.pop(); group.append(i)
            for v in triangles[i]:
                for j in links[keys[v]]:
                    if j in unseen:
                        unseen.remove(j); todo.append(j)
        groups.append(sorted(group))
    return groups

def clone(obj):
    d = N.Data(version=0x14020007, user_version=11, user_version_2=34)
    d.header.endian_type=1; d.roots=[obj]
    stream=io.BytesIO(); d.write(stream); stream.seek(0)
    other=N.Data(); other.read(stream); return other.roots[0]

def pane_signature(shape):
    """All colour variants sharing a skeleton must share its window geometry."""
    def rounded(values): return tuple(round(float(v),4) for v in values)
    return (rounded(v for row in shape.get_transform().as_list() for v in row),
            tuple(rounded(v.as_tuple()) for v in shape.data.vertices),
            tuple(shape.data.get_triangles()))

def attach_pane(document, bone_name, shape):
    target=next((b for b in document.get_global_iterator()
                 if isinstance(b,N.NiNode) and b.name==bone_name),None)
    if target is None: raise ValueError(f'Missing skeleton bone {bone_name!r}')
    existing=next((b for b in document.get_global_iterator()
                   if isinstance(b,N.NiGeometry) and b.name==shape.name),None)
    if existing:
        if pane_signature(existing)!=pane_signature(shape):
            raise ValueError(f'Colour variants disagree on {shape.name!r}; cannot share skeleton')
    else: target.add_child(shape)

def convert(path, destination):
    d=N.Data()
    with path.open('rb') as stream: d.read(stream)
    # Native actor attachment retains skinned body geometry, but drops rigid
    # pieces nested in the body NIF's donor bones. Rigid panes must live in the
    # actual actor skeleton, exactly like the locally imported steering wheel.
    skeleton_path=destination.parent/'Skeleton.nif'
    skeleton_source=skeleton_path if skeleton_path.exists() else path.parent/'Skeleton.nif'
    skeleton=None
    if path.name.lower()!='skeleton.nif' and skeleton_source.exists():
        skeleton=N.Data()
        with skeleton_source.open('rb') as stream:skeleton.read(stream)
    migrated=[]
    if skeleton:
        for sh in list(d.get_global_iterator()):
            if not isinstance(sh,N.NiGeometry) or not sh.name.startswith(b'FCGlassPane'):continue
            parent=next(n for n in d.get_global_iterator() if isinstance(n,N.NiNode) and sh in list(n.children))
            attach_pane(skeleton,parent.name,sh);parent.remove_child(sh)
            migrated.append({'pane':int(sh.name[-2:]),'source':'migrated rigid pane','bone':parent.name.decode()})
    candidates=[]
    for b in d.get_global_iterator():
        if not isinstance(b,N.NiGeometry) or b.name.startswith(b'FCGlassPane'): continue
        name=b.name.decode(errors='replace').lower()
        diffuse=[p.texture_set.textures[0].decode(errors='replace').lower()
                 for p in b.properties if isinstance(p,N.BSShaderPPLightingProperty) and p.texture_set]
        car=any(s.endswith('umglass.dds') for s in diffuse) and name.startswith(('glass','window'))
        aircraft='canopy glazing' in name
        if car or aircraft: candidates.append(b)
    report=[]; index=0
    for b in candidates:
        # No speculative skin baking. These panes must belong entirely to one
        # rigid bone, otherwise the importer refuses this vehicle's glazing.
        parent=next(n for n in d.get_global_iterator() if isinstance(n,N.NiNode) and b in list(n.children))
        target=parent; transform=b.get_transform()
        if b.skin_instance:
            if len(b.skin_instance.bones)!=1: raise ValueError(f'{path}: nonrigid glazing {b.name!r}')
            target=b.skin_instance.bones[0]
            transform=b.skin_instance.data.bone_list[0].get_transform()
            weights=b.skin_instance.data.bone_list[0].vertex_weights
            if len(weights)!=b.data.num_vertices or any(abs(w.weight-1)>1e-4 for w in weights):
                raise ValueError(f'{path}: incomplete rigid glazing weights')
        verts=[v.as_tuple() for v in b.data.vertices]; tris=list(b.data.get_triangles())
        groups=components(verts,tris)
        if index+len(groups)>64: raise ValueError(f'{path}: unreasonable pane count')
        for group in groups:
            used=sorted({v for i in group for v in tris[i]}); remap={v:i for i,v in enumerate(used)}
            sh=N.NiTriShape(); sh.name=f'FCGlassPane{index:02d}'.encode(); sh.flags=b.flags
            sh.set_transform(transform); dat=N.NiTriShapeData(); sh.data=dat
            dat.num_vertices=len(used); dat.has_vertices=True; dat.vertices.update_size()
            for out,i in zip(dat.vertices,used): out.x,out.y,out.z=verts[i]
            dat.has_normals=b.data.has_normals; dat.normals.update_size()
            if dat.has_normals:
                for out,i in zip(dat.normals,used): out.x,out.y,out.z=b.data.normals[i].as_tuple()
            dat.num_uv_sets=b.data.num_uv_sets; dat.uv_sets.update_size()
            for s in range(len(dat.uv_sets)):
                for out,i in zip(dat.uv_sets[s],used):
                    uv=b.data.uv_sets[s][i]; out.u,out.v=uv.u,uv.v
            dat.has_vertex_colors=b.data.has_vertex_colors; dat.vertex_colors.update_size()
            if dat.has_vertex_colors:
                for out,i in zip(dat.vertex_colors,used):
                    src=b.data.vertex_colors[i]; out.r,out.g,out.b,out.a=src.r,src.g,src.b,src.a
            dat.set_triangles([tuple(remap[v] for v in tris[i]) for i in group]); dat.update_center_radius()
            holder=N.NiNode(); holder.rotation.set_identity(); holder.scale=1
            for prop in b.properties: holder.add_property(prop)
            for prop in clone(holder).properties:
                if hasattr(prop,'shader_flags'): prop.shader_flags.sf_skinned=0
                sh.add_property(prop)
            sh.update_tangent_space()
            if skeleton: attach_pane(skeleton,target.name,sh)
            else: target.add_child(sh)
            report.append({'pane':index,'source':b.name.decode(),'triangles':len(group),'bone':target.name.decode()})
            index+=1
        parent.remove_child(b)
    report=migrated+report
    if report:
        destination.parent.mkdir(parents=True,exist_ok=True)
        with destination.open('wb') as stream:d.write(stream)
        verify=N.Data()
        with destination.open('rb') as stream:verify.read(stream)
        if skeleton:
            with skeleton_path.open('wb') as stream:skeleton.write(stream)
            with skeleton_path.open('rb') as stream:verify.read(stream)
        assert sum(isinstance(b,N.NiGeometry) and b.name.startswith(b'FCGlassPane') for b in verify.get_global_iterator())==len(report)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--source',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True); p.add_argument('--report',type=Path,required=True)
    p.add_argument('--pattern',default='*.nif')
    a=p.parse_args(); rows=[]
    for src in sorted(a.source.rglob(a.pattern)):
        dst=a.output/src.relative_to(a.source)
        # Preserve already fitted wheel/seat meshes when layering the import.
        report=convert(dst if dst.exists() else src,dst)
        if report:
            rows.append({'path':str(src.relative_to(a.source)),'panes':report})
            print(str(src.relative_to(a.source)),len(report),flush=True)
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps({'private_only':True,'files':rows},indent=2))
