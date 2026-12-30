'''Shortlist floor sites from the chosen installation. This never writes to a game.'''
import argparse
import math
from pathlib import Path
import json
import sys
from pool_venues import inputs,plugin,uid,body,fields,txt

# Interiors with a bar, casino or common room. This list authorizes no placements.
ROOMS=('MegatonMoriartysSaloon MegatonTheBrassLantern Underworld9thCircle UnderworldCarolsPlace '
       'FreesideAtomicWrangler FreesideAtomicWrangler2 VikkiAndVance TOPSAcesTheater TOPSCasino '
       'NovacMotelLobby WestsideLiquorStoreInterior 2ETopsBennysFloor MegatonCommonHouse '
       'UnderworldConcourse RCHangarDeckMid PFallsEulogysPad BigTownCommonHouse2 Tenpenny02 '
       'RCLowerDeck RCHangar GSProspectorSaloonInterior Gomorrah01 NellisHangar2').split()

def collect(paths,names):
    cells,nav,near,defs={}, {}, {}, {}
    for path in paths:
        for tag,key,flags,groups,form,part in plugin(path,(b'CELL',b'DOOR',b'FURN',b'CONT',b'ACTI',b'STAT')):
            if tag in (b'FURN',b'DOOR',b'CONT',b'ACTI',b'STAT'):
                if flags&32:defs.pop(key,None);continue
                data=dict(fields(body(*part)))
                defs[key]=(tag.decode(),txt(data.get(b'EDID',b'')))
                continue
            if tag==b'CELL':
                if flags&32:cells.pop(key,None);continue
                data=dict(fields(body(*part)))
                name=txt(data.get(b'EDID',b''))
                if name.lower() in names:
                    cells[key]=dict(edid=name,title=txt(data.get(b'FULL',b'')),key=key,plugin=path.name)
                continue
            if tag not in (b'NAVM',b'REFR',b'ACHR'):continue
            target=nav if tag==b'NAVM' else near
            target.pop(key,None)
            if flags&32:continue
            g=next((v for t,v in groups if t==6),None)
            if not g:continue
            cell=form(uid(g))
            if cell not in cells:continue
            data=dict(fields(body(*part)))
            if tag==b'NAVM':
                if data.get(b'NVVX') and data.get(b'NVTR'):
                    nav[key]=(cell,data[b'NVVX'],data[b'NVTR'])
            elif not flags&0x800 and b'NAME'in data and len(data.get(b'DATA',b''))==24:
                import struct
                near[key]=(cell,form(uid(data[b'NAME'])),tag.decode(),struct.unpack('<6f',data[b'DATA']))
    import numpy as np
    result={}
    for key,room in cells.items():
        mesh=[]
        for c,v,t in nav.values():
            if c!=key:continue
            xyz=np.frombuffer(v,'<f4').reshape(-1,3)
            triangles=np.frombuffer(t,'<u2').reshape(-1,8)
            coords=xyz[triangles[:,0:3]]
            mesh.append(coords)
        if not mesh:continue
        refs=[]
        for c,base,kind,pose in near.values():
            if c!=key:continue
            what,edid=defs.get(base,(kind,''))
            if what=='REFR':continue
            refs.append((what,edid,*pose[:3]))
        result[room['edid']]=dict(room,mesh=np.concatenate(mesh),refs=refs)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mo2',type=Path,default=Path(r'D:\TTWVR\Filthy Flashlight'))
    parser.add_argument('--profile',default='FC Core Plus 1.3')
    parser.add_argument('--data',type=Path,default=Path(r'D:\SteamLibrary\steamapps\common\Fallout New Vegas\Data'))
    parser.add_argument('--rooms',nargs='+',default=ROOMS)
    args=parser.parse_args()
    report=collect(list(inputs(args.mo2,args.profile,args.data)),set(x.lower() for x in args.rooms))
    dest=Path(__file__).resolve().parents[1]/'work/release-audit'
    if dest.resolve()!=dest or not dest.is_dir():raise ValueError('Use the fixed private scratch directory')
    out=dest/'nav-floors.json'
    if out.resolve()!=out:raise ValueError('Unexpected target')
    out.write_text(json.dumps(report,default=lambda a:a.tolist(),allow_nan=False))
    print('Inspected',len(report),'rooms and',sum(len(row['mesh']) for row in report.values()),'triangles')

if __name__=='__main__':main()
