"""Fit an owned Fallout radio to imported vehicle cabins. Private outputs only."""
import argparse, io, time
from pathlib import Path
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
from owned_assets import read_asset

p=argparse.ArgumentParser()
p.add_argument('--game-data',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
source=read_asset(a.game_data,'meshes/clutter/vintageradio/vintageradio01.nif')

def node(name,pos=(0,0,0)):
    n=N.NiNode();n.name=name.encode();n.flags=14;n.scale=1;n.rotation.set_identity()
    n.translation.x,n.translation.y,n.translation.z=pos
    return n

count=0
for path in a.output.rglob('*.nif'):
    d=N.Data()
    with path.open('rb') as f:d.read(f)
    carrier=next((b for b in d.get_global_iterator() if isinstance(b,N.NiNode) and b.name in (b'FCWheelCarrier',b'FCCockpitCarrier')),None)
    if carrier is None:continue
    for old in list(carrier.children):
        if old and old.name==b'FCVehicleRadio':carrier.remove_child(old)
    if carrier.name==b'FCCockpitCarrier':position=(8,175,535)
    else:
        wheel=next((n for n in carrier.get_global_iterator() if isinstance(n,N.NiNode) and n.name==b'FCSteeringWheel'),None)
        if wheel:
            v=wheel.get_transform(carrier).get_translation();position=(v.x+23,v.y+12,v.z-8)
        else:
            eye=next((n for n in carrier.get_global_iterator() if isinstance(n,N.NiNode) and n.name==b'FCDriverEye'),None)
            if eye is None:continue
            v=eye.get_transform(carrier).get_translation();position=(v.x+22,v.y+35,v.z-35)
    radio=node('FCVehicleRadio',position);radio.scale=.4;carrier.add_child(radio)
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
