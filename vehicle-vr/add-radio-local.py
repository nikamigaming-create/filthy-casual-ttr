"""Fit an owned Fallout radio to imported vehicle cabins. Private outputs only."""
import argparse, io, time, hashlib, json, math
from pathlib import Path
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
from owned_assets import read_asset

p=argparse.ArgumentParser()
p.add_argument('--game-data',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--fits',required=True,type=Path,help='Reviewed mesh-relative paths with sha256, position and scale')
a=p.parse_args()
fits=json.loads(a.fits.read_text(encoding='utf-8'))
source=read_asset(a.game_data,'meshes/clutter/vintageradio/vintageradio01.nif')

def node(name,pos=(0,0,0)):
    n=N.NiNode();n.name=name.encode();n.flags=14;n.scale=1;n.rotation.set_identity()
    n.translation.x,n.translation.y,n.translation.z=pos
    return n

count=0
for path in a.output.rglob('*.nif'):
    fit=fits.get(path.relative_to(a.output).as_posix())
    if fit is None:continue
    position=fit['position']
    scale=fit['scale']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=fit['sha256'] or len(position)!=3 or not all(math.isfinite(v) for v in position) or not 0<scale<=1:
        raise ValueError('Invalid or stale reviewed fit: '+str(path))
    d=N.Data()
    with path.open('rb') as f:d.read(f)
    carrier=next((b for b in d.get_global_iterator() if isinstance(b,N.NiNode) and b.name in (b'FCWheelCarrier',b'FCCockpitCarrier')),None)
    if carrier is None:continue
    for old in list(carrier.children):
        if old and old.name==b'FCVehicleRadio':carrier.remove_child(old)
    radio=node('FCVehicleRadio',position);radio.scale=scale;carrier.add_child(radio)
    donor=N.Data();donor.read(io.BytesIO(source));root=donor.roots[0]
    for b in donor.get_global_iterator():
        if isinstance(b,N.NiAVObject):b.controller=None;b.collision_object=None
    radio.add_child(root)
    radio.add_child(node('FCRadioPower',(-8,-10.8,5)))
    radio.add_child(node('FCRadioTune',(8,-10.8,5)))
    with path.open('wb') as f:d.write(f)
    check=N.Data()
    with path.open('rb') as f:check.read(f)
    assert sum(isinstance(n,N.NiNode) and n.name==b'FCVehicleRadio' for n in check.get_global_iterator())==1
    count+=1
print('Private vehicle radios fitted:',count)
