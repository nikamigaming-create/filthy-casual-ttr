"""Local material tests for a locally installed Roadster in the isolated simulator.

The inputs are always read-only. The only output is a transient, higher
priority mesh in the QA fixture. Do not export or distribute it. The NIF
shader flag fields were identified with PyFFI and checked on this exact mesh.
"""
from pathlib import Path
import hashlib
import os
import struct

ROOT=Path(__file__).resolve().parents[1]
QA=ROOT/'work/package-qa/mods/FC Private Playtest'
PART=Path('Meshes/Creatures/MkTRoadster/Roadster.nif')
REQUIRED='5e18254addd710b15ce17f52d781730f3df04f701a6e185e7d1b52286c6b8d9a'
# These are file positions in the verified local add-on, not game addresses.
# Each shader belongs to one mesh. The adjacent skinned bit must stay set.
FIELDS={'MetroParkingTicketDispensor01001':1086269,'VConduitCover01001':634492}
# UVs for the two top, then the two front triangles on the small trim.
# One continuous piece of metal sampled from the same panel material.
# file coordinates are tied to REQUIRED above.
TRIM_UVS={
    1117602:((.662,.606),(.630,.606),(.662,.394),(.630,.394)),
    1116482:((.610,.394),(.630,.394),(.610,.606),(.630,.606)),
}
VARIANTS={
    'trim':(0,'def1a61679be2c4f1dd5251ac5651a519606d97b685ac1e2eae3ee5f566aec1d'),
    'console':(1,'710088f4c9d26a6cb6beb8038322b78d92dc4e3fa4e7a470de484ec444676d26'),
    'cabin':(2,'f01267b7788625070693c0b0867f9021e6efb5a6b90cbdc146e4b61be25140e1'),
}


def check(ok,reason):
    if not ok:raise ValueError(reason)


def digest(b):return hashlib.sha256(b).hexdigest()


def prepare(data,variant):
    check(digest(data)==REQUIRED,'Unknown Roadster material layout')
    check(variant in VARIANTS,'Unknown cabin experiment')
    count,expected=VARIANTS[variant]
    buf=bytearray(data)
    for pos in list(FIELDS.values())[:count]:
        check(buf[pos]==3,'Unexpected material flags')
        buf[pos]&=~1
    if variant=='trim':
        for start,corners in TRIM_UVS.items():
            for i,uv in enumerate(corners):struct.pack_into('<ff',buf,start+8*i,*uv)
    check(digest(buf)==expected,'Unexpected material edit')
    return bytes(buf)


def verify_tree(mod):
    variant=os.getenv('FC_QA_ROAD_MATERIAL')
    check(mod==QA and mod.resolve()==mod and (mod/PART).resolve()==mod/PART and
          os.getenv('FC_QA_FRAME_TEST') and os.getenv('FC_QA_ROUTE')=='all' and
          os.getenv('FC_PACKAGE_ISOLATED_NATIVE')=='1' and not any(os.getenv(k) for k in
          ('FC_QA_LOCAL_KIT','FC_QA_PLAYER','FC_QA_PAIR_131','FC_QA_CHALLENGE')),
          'A material trial requires a single isolated frame probe')
    check(variant in VARIANTS,'Unknown road test')
    return variant


def stage(mod,mo):
    name=verify_tree(mod)
    src=mo/'mods/Uhmatt Drivable Cars 8b'/PART
    dst=mod/PART
    check(src.resolve()==src and src.is_file() and not dst.exists(),'Expected the installed Roadster')
    trial=prepare(src.read_bytes(),name)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with dst.open('xb') as out:out.write(trial)
    check(digest(src.read_bytes())==REQUIRED,'Source changed')


def receipt(mod):
    variant=verify_tree(mod)
    count,expected=VARIANTS[variant]
    check(digest((mod/PART).read_bytes())==expected,'Diagnostic material changed')
    result=dict(test=variant,source=REQUIRED,sha256=expected,nonSpecular=list(FIELDS)[:count])
    if variant=='trim':
        result.update(model='MetroParkingTicketDispensor01001',uvTriangles=[28,29,82,83])
    return result
