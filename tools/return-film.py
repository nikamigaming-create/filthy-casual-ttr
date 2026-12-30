"""Prepare private Goodsprings scenery, then render and cut in a bounded scratch folder."""
from pathlib import Path
import sys,zipfile,subprocess as sp,numpy as np
import threshold_rig as rig
root=Path(__file__).resolve().parents[1]
d=root/'work/return-to-goodsprings'
d.mkdir(exist_ok=True)
def prepare():
    rig.prepare(d)
    with zipfile.ZipFile(root/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip') as z:
        for j in range(3):(d/f'page{j}.dds').write_bytes(z.read(f'ControlsBook/textures/FilthyCasual/Book/page-{j:02}.dds'))
    banks=[rig.a.BSA(Path(rig.arc.f.name).with_name('Fallout - Textures'+x+'.bsa')) for x in ('','2')]
    parts={}
    for tag,key in dict(sign='clutter/signnv/nv_signgoodsprings',saloon='architecture/goodsprings/nv_prospectorsaloon',tower='architecture/ncr/ncr_guardtower01',hut='architecture/wasteland/woodshack01',bag='clutter/sandbag/sandbag_straight01',tank='architecture/goodsprings/nv_watertank',cot='furniture/navalcot01',flag='clutter/flags/nv_ncr_flag_static',globe='clutter/snowglobes/snowglobes_goodsprings').items():
        data=rig.read(key.replace('/','\\')+'.nif')
        group=[]
        for j,m in enumerate(data.get_global_iterator()):
            if not isinstance(m,rig.N.NiTriBasedGeom) or not m.data or not len(m.data.uv_sets):continue
            tris=np.asarray(list(m.data.get_triangles()),'i')
            if not len(tris):continue
            maps=next((p.texture_set.textures for p in m.properties if hasattr(p,'texture_set') and p.texture_set),[])
            if not maps:continue
            pts=(np.array([v.as_list()+[1] for v in m.data.vertices])@np.array(m.get_transform().as_list()))[:,:3]/70
            uv=np.array([(p.u,1-p.v) for p in m.data.uv_sets[0]],'f')
            names=[]
            for idx,item in enumerate(list(maps)[:2]):
                path=item.decode().lower().replace('/','\\')
                bank=next((b for b in banks if path in b.entries),None)
                fname=f'{tag}{j}_{idx}.dds' if bank else ''
                if bank:(d/fname).write_bytes(bank.read(path))
                names.append(fname)
            if not names[0]:continue
            group.append(pts)
            parts[tag+str(j)+'_v']=pts.astype('f')
            parts[tag+str(j)+'_uv']=uv
            parts[tag+str(j)+'_tri']=tris
            parts[tag+str(j)+'_tex']=np.array(names)
        v=np.vstack(group)
        print(tag,np.round(v.min(0),2),np.round(v.max(0),2),flush=True)
    np.savez(d/'town.npz',**parts)
blender='D:/SteamLibrary/steamapps/common/Blender/blender.exe'
def render(script,*args):
    with (d/'render.txt').open('w') as log:
        sp.run([blender,'-b','--factory-startup','--python-exit-code','1','-P',str(root/'tools'/script),'--',str(d),*args],stdout=log,stderr=sp.STDOUT,check=True,cwd=root)

if __name__=='__main__':
    if '--ridge' in sys.argv:
        render('return-scene.py','--ridge')
    else:
        if any(d.iterdir()):raise RuntimeError('Another render or scratch files in '+str(d))
        try:
            prepare()
            render('return-scene.py')
            render('return-scene.py','--pickup')
            render('return-plates.py')
            sp.run([sys.executable,'-B','tools/return-edit.py'],cwd=root,check=True)
        finally:
            for path in d.iterdir():
                if path.suffix in {'.dds','.npz','.jpg','.wav','.txt','.mp4'} and path.is_file():path.unlink()
