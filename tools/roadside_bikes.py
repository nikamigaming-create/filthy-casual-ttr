"""Prepare a private MO2 overlay using only this installation's 8b models.

The generated directory contains local material. Do not distribute or commit
it. Every launch checks the input mod and links the local build to its
recipe. No installed mod, save, ini or global XR setting is edited here.
"""
import hashlib
import json
import math
import mmap
import os
from pathlib import Path
import struct
import sys
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'vehicle-vr'))
from wastes.plugin_records import records,fields,body

MO=Path('D:/TTWVR/Filthy Flashlight/mods')
UM=MO/'Uhmatt Drivable Cars 8b'
MASTER=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data/FalloutNV.esm')
DC=MO/'Tale of Two Wastelands 3.4/Fallout3.esm'
ABI='08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908'
MOD_HASH='5180626a32024ea322826ae0f421ff18cd7068204ed6f33d3f004be7092b50db'
BUILD=ROOT/'build/vehicle-vr'
LOCAL=BUILD/'roadside-local'
STAMP=BUILD/'roadside-local.json'
DLL='NVSE/Plugins/FilthyCasualVehicles.dll'
SEATED='NVSE/Plugins/SeatedControls/SeatedInput.dll'
VEHICLE='NVSE/Plugins/FilthyCasualVehicles/FilthyCasualVehiclesInput.dll'
BRIDGES={'Standard/'+SEATED:ROOT/'build/SeatedInput.dll',
         'Archery/'+SEATED:ROOT/'build/archery/Data'/SEATED,
         'VehicleRuntime/'+VEHICLE:BUILD/'FilthyCasualVehiclesInput.dll'}
CFG='NVSE/Plugins/FilthyField/RoadsideBikes.ini'
SITES='NVSE/Plugins/FilthyField/RoadsideSites.txt'
ORIGINAL='NVSE/Plugins/FilthyField/GroundVehicles.ini'


def check(ok,*detail):
    if not ok:raise RuntimeError(detail)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_install():
    check(sha((MO/'TTWVR 1.3.1/NVSE/Plugins/TTWVR.dll').read_bytes())==ABI,'Unsupported TTWVR')
    check(sha((UM/'UmDrivingVIIIb.esp').read_bytes())==MOD_HASH,'Unknown 8b version')
    check(BUILD.resolve()==BUILD and LOCAL.resolve()==LOCAL and STAMP.resolve()==STAMP,'Unexpected build slot')


def audit_bodies():
    # Verify actual creature -> body assignments in the installed master.
    # Shared skeleton directories alone do not identify a fitted skin.
    from bike_rig import variants,ACCESSORIES
    data=(UM/'UmDrivingVIIIb.esp').read_bytes()
    assets=variants()
    expected={fid:(group,file) for file,(group,_,ids) in assets.items() for fid in ids}
    found={}
    extras=set()
    for tag,fid,flags,pos,n,_ in records(data,tops=(b'CREA',)):
        if tag!=b'CREA':continue
        attrs=dict(fields(body(data,flags,pos,n)))
        path=attrs.get(b'MODL',b'').rstrip(b'\0').decode('ascii')
        if 'motorcycle' not in path.lower():continue
        parts=attrs[b'NIFZ'].rstrip(b'\0').decode('ascii').split('\0')
        file,=[v for v in parts if v in assets]
        group=Path(path).parent.name.removeprefix('UmMotorcycle')
        check(sha((UM/'Meshes'/Path(path).parent/file).read_bytes())==assets[file][1],
              'Body changed since fit',file)
        for part in parts:
            if part==file:continue
            relative=Path(path).parent.name+'/'+part
            check(relative in ACCESSORIES and sha((UM/'Meshes'/Path(path).parent/part).read_bytes())==ACCESSORIES[relative],
                  'Unknown 8b accessory',relative)
            extras.add(relative)
        found[fid&0xffffff]=group,file
    check(extras==ACCESSORIES.keys(),'Changed 8b accessory catalog')
    check(found==expected,'8b vehicle record mismatch')
    return len(found)


def locations(master):
    seen=set()
    with master.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as data:
        for kind,fid,flags,offset,size,parents in records(data,tops=(b'WRLD',)):
            if kind!=b'REFR' or not parents:continue
            rec=body(data,flags,offset,size)
            if b'\x40\x7b\x07\x00' not in rec and b'\xf5\x88\x10\x00' not in rec:continue
            attrs=dict(fields(rec))
            base=int.from_bytes(attrs.get(b'NAME',b''),'little')
            if base not in (0x77b40,0x1088f5):continue
            world=next((int.from_bytes(k,'little') for t,k in parents if t==1),None)
            if not world or not fid or (fid>>24)!=(0 if master==MASTER else 6):continue
            if attrs.get(b'XSCL',b'\0\0\x80?')!=b'\0\0\x80?':continue
            if flags&(0x20|0x400|0x800|0x1000) or set(attrs)&{
                    b'EDID',b'XOWN',b'XESP',b'XACT',b'XLOC',b'XLKR',b'XPRM',b'XAPD',b'XAPR',
                    b'XTEL',b'XEMI',b'XTRG',b'XGLB',b'XLCM'}:
                continue
            x,y,z,rx,ry,rz=struct.unpack('<6f',attrs[b'DATA'])
            if max(abs(rx),abs(ry))>.16 or not all(map(math.isfinite,(x,y,z,rx,ry,rz))):continue
            check(fid not in seen,'Duplicate site')
            seen.add(fid)
            yield (master==DC,fid&0xffffff,base,x,y,z)


def registry():
    rows=[s for m in (MASTER,DC) if m.is_file() for s in locations(m)]
    check(rows and len(rows)<=128,'Implausible bike list')
    for is_dc in (False,True):
        print('Capital' if is_dc else 'Mojave',sum(x[0]==is_dc for x in rows),'eligible exterior placements')
    check(any(not f and ref==0x106342 for f,ref,*_ in rows),'Missing known exterior fixture')
    return ''.join(f'{int(dc)} {ref:06X} {base:06X} {x:.2f} {y:.2f} {z:.2f}\n' for dc,ref,base,x,y,z in rows).encode('ascii')


def write_local(path,data):
    check(path.resolve()==path and not path.is_symlink() and (path==STAMP or LOCAL in path.parents),'Local slot only')
    if path.exists() and path.read_bytes()==data:return
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+'.staging')
    with temp.open('xb') as f:f.write(data)
    try:
        check(temp.read_bytes()==data,'Short write')
        temp.replace(path)
    finally:temp.unlink(missing_ok=True)


def build():
    verify_install()
    dll=BUILD/'FilthyCasualVehicles.dll'
    for p in (ROOT/'vehicle-vr').iterdir():
        if p.suffix.lower() in ('.hpp','.cpp','.cmd','.inl'):
            check(p.stat().st_mtime_ns<=dll.stat().st_mtime_ns,'Run vehicle-vr/build.cmd',p.name)
    raw=dll.read_bytes()
    check(raw[:2]==b'MZ' and raw[struct.unpack_from('<I',raw,60)[0]+4:][:2]==b'L\x01' and
          all(x in raw for x in (b'FCBikeFork',b'RoadsideBikes.ini',b'FC_VehicleInput')),'Unknown vehicle DLL')
    print('8b motorcycle forms',audit_bodies())
    from bike_rig import assemble
    assets=assemble(UM)
    assets[DLL]=raw
    assets[CFG]=b'[Roadside]\r\nLocalBuild=1\r\n'
    assets[SITES]=registry()
    for key,dll in BRIDGES.items():
        cpp=ROOT/('vehicle-vr/input_layer.cpp' if key.endswith(VEHICLE) else 'input_layer.cpp')
        check(dll.stat().st_mtime_ns>=cpp.stat().st_mtime_ns,'Rebuild the matching input layer',key)
    proof=dict(runtime=ABI,vehicleMod=MOD_HASH,bridges={k:sha(v.read_bytes())for k,v in BRIDGES.items()},files={n:sha(b)for n,b in assets.items()},
               source={str(p.relative_to(ROOT)):sha(p.read_bytes())for p in
                        (ROOT/'input_layer.cpp',ROOT/'vehicle-vr/input_layer.cpp',
                         ROOT/'vehicle-vr/bike_rig.py',ROOT/'vehicle-vr/motorcycle_frame.hpp',
                         ROOT/'vehicle-vr/pilot_pose.hpp',ROOT/'vehicle-vr/passenger_ik.hpp',
                         ROOT/'vehicle-vr/saddle_reach.hpp',ROOT/'vehicle-vr/body_adapter.hpp',
                         ROOT/'vehicle-vr/motorcycle_drive.hpp',ROOT/'vehicle-vr/bike_geometry.hpp',
                         ROOT/'vehicle-vr/bike_catalog.inl',ROOT/'vehicle-vr/plugin.cpp',
                         ROOT/'vehicle-vr/roadside.hpp',ROOT/'vehicle-vr/ground_driving_120.hpp',
                         Path(__file__).resolve())})
    if STAMP.exists():
        previous=json.loads(STAMP.read_bytes())['files']
        check(all((LOCAL/f).is_file()and sha((LOCAL/f).read_bytes())==h for f,h in previous.items()),
              'Changed local files in the output. Preserve them before rebuilding.')
    elif LOCAL.exists():check(not any(LOCAL.iterdir()),'Unknown output')
    for name,data in assets.items():write_local(LOCAL/name,data)
    write_local(STAMP,json.dumps(proof,sort_keys=True,indent=2).encode())
    print('Local install',LOCAL)
    print(sha(STAMP.read_bytes()))


def stage(folder,archive):
    verify_install()
    check(folder==ROOT/'work/package-qa/mods/FC Private Playtest' and folder.resolve()==folder,'Use the isolated QA profile')
    check(sha(STAMP.read_bytes())==os.environ['FC_BIKE_QA'],'Unverified local build')
    receipt=json.loads(STAMP.read_bytes())
    check(receipt['runtime']==ABI and receipt['vehicleMod']==MOD_HASH,'Stale build')
    for f,h in receipt['source'].items():
        check(sha((ROOT/f).read_bytes())==h,'Different recipe, rebuild')
    check((folder/ORIGINAL).is_file(),'Select Ground Vehicles')
    with ZipFile(archive) as z:
        bridges=receipt.get('bridges',{})
        check(bridges.keys()==BRIDGES.keys() and all(sha(z.read(k))==v for k,v in bridges.items()),'Different input build')
        check(sha((folder/SEATED).read_bytes()) in {v for k,v in bridges.items()if k.endswith(SEATED)} and
              sha((folder/VEHICLE).read_bytes())==bridges['VehicleRuntime/'+VEHICLE],'Different staged input build')
        original,=[k for k in z.namelist()if k.endswith('/'+DLL)]
        check(z.read(original)==(folder/DLL).read_bytes(),'Unknown vehicle module')
    files=receipt['files']
    check(len(files)==40 and {DLL,SITES,CFG}<=set(files) and audit_bodies()==32,'Incomplete local build')
    for k,h in files.items():
        inp,dest=LOCAL/k,folder/k
        check(inp.resolve()==inp and LOCAL in inp.parents and dest.resolve()==dest and folder in dest.parents and
              (k in (DLL,CFG,SITES) or k.startswith('Meshes/Creatures/UmMotorcycle') and k.endswith(('.nif','.kf')))
              and (k==DLL or not dest.exists()),'Unexpected file',k)
        data=inp.read_bytes()
        check(sha(data)==h,'Stale local file')
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        check(sha(dest.read_bytes())==h,'Failed staging')


if __name__=='__main__':
    build()
