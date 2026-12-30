"""Fit the locally owned Alien Blaster art to the workshop pointer sockets."""
import argparse
import io
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"pool-vr"))
import equipment_assets as assets

N = assets.N

def node(name):
    obj = N.NiNode()
    obj.name = name
    obj.flags = 14
    obj.rotation.set_identity()
    obj.scale = 1
    return obj


def turned_shape(name, material, rings):
    """Turn a small fitting around its local +Z axis."""
    shape = N.NiTriShape()
    shape.name = name
    shape.flags = 14
    shape.rotation.set_identity()
    shape.scale = 1
    data = N.NiTriShapeData()
    shape.data = data
    sides = 12
    data.has_vertices = data.has_normals = True
    data.num_vertices = len(rings)*(sides+1)
    data.vertices.update_size()
    data.normals.update_size()
    data.num_uv_sets = 1
    data.uv_sets.update_size()
    faces = []
    for i, (height, radius) in enumerate(rings):
        for j in range(sides+1):
            u = j/sides
            x, y = math.cos(2*math.pi*u), math.sin(2*math.pi*u)
            k = i*(sides+1)+j
            assets.vector(data.vertices[k], (radius*x, radius*y, height))
            assets.vector(data.normals[k], (x,y,0))
            data.uv_sets[0][k].u, data.uv_sets[0][k].v = u, height
            if i+1<len(rings) and j<sides:
                faces.extend(((k,k+1,k+sides+1),(k+1,k+sides+2,k+sides+1)))
    data.set_triangles(faces)
    data.update_center_radius()
    shape.update_tangent_space()
    for prop in material.properties:
        shape.add_property(prop)
    return shape

def ferrule(name, material):
    return turned_shape(name, material, [(-.22,.44), (.08,.44), (.08,.36), (.37,.36),
                        (.42,.27), (.51,.27), (.54,.23), (.67,.23), (.72,.17), (.9,.17)])

def make(data_dir, housing, output):
    archive = assets.BSA(data_dir/"Fallout - Meshes.bsa")
    try:
        model = assets.read_nif(archive.read("meshes/weapons/1handpistol/alienblaster.nif"))
    finally:
        archive.f.close()
    source = model.roots[0]
    device = assets.read_nif(housing.read_bytes())
    probe = device.roots[0].find(b"FC_Probe")
    if probe is None:
        raise ValueError("Field controller has no probe attachment")
    root = device.roots[0]
    beam = root.find(b"FC_PointerBeam")
    if not beam or not beam.find(b"FC_PointerBeam_Fixed_green"):
        raise ValueError("Missing placement beam mesh")
    if not beam.find(b"FC_PointerBeam_Fixed_red"):
        green = beam.find(b"FC_PointerBeam_Fixed_green")
        red_ring = root.find(b"FC_TargetInvalid_Fixed_red")
        if red_ring is None:
            raise ValueError("Missing invalid placement material")
        red = N.NiTriShape()
        red.name = b"FC_PointerBeam_Fixed_red"
        red.flags = green.flags | 1
        red.set_transform(green.get_transform(beam))
        red.data = green.data
        for prop in red_ring.properties:
            if isinstance(prop, N.NiMaterialProperty):
                beam_material = N.NiMaterialProperty()
                for channel in ("ambient_color", "diffuse_color", "specular_color"):
                    old_color = getattr(prop, channel)
                    color = getattr(beam_material, channel)
                    color.r, color.g, color.b = old_color.r, old_color.g, old_color.b
                beam_material.glossiness = prop.glossiness
                beam_material.alpha = prop.alpha
                beam_material.emit_multi = prop.emit_multi
                beam_material.emissive_color.r = 1.0
                beam_material.emissive_color.g = .025
                beam_material.emissive_color.b = .015
                prop = beam_material
            red.add_property(prop)
        beam.add_child(red)
    # Allow an already fitted controller as input, without losing its beam when
    # replacing the old blaster branch below.
    beam_parent = next(n for n in root.tree() if isinstance(n,N.NiNode) and beam in n.children)
    beam_parent.remove_child(beam)
    old_mount = root.find(b"FC_WristJack")
    # Each connector takes a distinct original material instance, as required
    # by the Gamebryo renderer. Importing an already-fitted NIF is supported.
    steel = root.find(b"FC_Probe_Fixed_steel") or old_mount
    brass = root.find(b"FC_Probe_Fixed_brass") or root.find(b"FC_ProbeJack")
    if not steel or not brass:
        raise ValueError("Missing connector materials")
    if old_mount:
        root.remove_child(old_mount)
    permitted = {b"FC_RayPointer", b"FC_ProbeSocket", b"FC_ProbeJack"}
    for child in list(probe.children):
        if child is None:
            continue
        if child.name not in permitted and not child.name.startswith(b"FC_Probe_Fixed_"):
            raise ValueError(f"Unrecognized probe child {child.name!r}")
        probe.remove_child(child)
    actor = node(b"FC_RayPointer")
    # PyFFI stores row-vector matrices. Stock X barrel/Y height become Y/Z.
    for row, values in enumerate(((0,1,0), (0,0,1), (1,0,0)), 1):
        for col, value in enumerate(values, 1):
            setattr(actor.rotation, f"m_{row}{col}", value)
    actor.scale = .72
    # Centre the existing hand socket between the grip heel and trigger.
    centre = (-1., -1.55, .13)
    def mapped(v):
        x,y,z = [a-b for a,b in zip(v,centre)]
        return (z*.72,x*.72,y*.72)
    assets.vector(actor.translation,mapped((0.,0.,0.)))
    probe.add_child(actor)
    tip = source.find(b"ProjectileNode")
    if tip is None:
        raise ValueError("Missing original muzzle attachment")
    muzzle_at = tip.get_transform(source).get_translation().as_list()
    for name in (b"##Gun", b"##AlienPowerCell"):
        branch = source.find(name)
        if branch is None or branch not in list(source.children):
            raise ValueError("Unknown source hierarchy")
        for part in branch.tree():
            if isinstance(part,N.NiAVObject):
                part.controller = None
                part.collision_object = None
        actor.add_child(branch)
    # TTW's repair reparents the emitter to the weapon root. Keep its
    # authored transform in both the TTW and original game mesh layouts.
    if tip in list(source.children):
        actor.add_child(tip)
    elif actor.find(b"ProjectileNode") is not tip:
        raise ValueError("Unrecognized muzzle parent")
    tip.name = b"FC_ProbeMuzzle"
    # Keep the optical geometry under the actual weapon socket even if TTR
    # updates the hand after the placement ray has been sampled this frame.
    tip.add_child(beam)
    # A fixed-size lens fills the centre of the recessed barrel. Its rounded
    # face intersects the ray even at short range, where the scaled beam can
    # be narrower than one pixel. The mechanical rim stays fully visible.
    lens = turned_shape(b"FC_EmitterLens", beam.find(b"FC_PointerBeam_Fixed_green"),
                        [(-.48,.63), (.02,.63), (.13,.44), (.19,.18), (.20,.001)])
    lens.rotation.m_22 = lens.rotation.m_33 = 0
    lens.rotation.m_23 = -1
    lens.rotation.m_32 = 1
    tip.add_child(lens)
    heel = mapped((-1.44,-5.78,.13))
    fitting = ferrule(b"FC_ProbeJack", brass)
    assets.vector(fitting.translation,heel)
    fitting.rotation.m_22 = fitting.rotation.m_33 = -1
    probe.add_child(fitting)
    plug = node(b"FC_ProbeSocket")
    assets.vector(plug.translation, (heel[0], heel[1], heel[2]-.9))
    probe.add_child(plug)
    root.add_child(ferrule(b"FC_WristJack", steel))
    buf = io.BytesIO()
    device.write(buf)
    result = assets.read_nif(buf.getvalue()).roots[0]
    fixture = result.find(b"FC_Probe")
    muzzle = fixture.find(b"FC_ProbeMuzzle").get_transform(fixture).get_translation()
    if max(abs(a-b) for a,b in zip(muzzle.as_list(),mapped(muzzle_at))) > .03:
        raise ValueError("Serialized muzzle is off the stock barrel axis")
    socket = fixture.find(b"FC_ProbeMuzzle")
    direct_children = {child.name for child in socket.children if child}
    if not {b"FC_PointerBeam", b"FC_EmitterLens"} <= direct_children:
        raise ValueError("Beam and visible emitter must share the imported muzzle")
    lens = socket.find(b"FC_EmitterLens")
    transform = lens.get_transform(socket)
    depths = [(v * transform).y for v in lens.data.vertices]
    if not min(depths) < 0 < max(depths):
        raise ValueError("Emitter lens does not straddle the barrel opening")
    if any(result.find(f"FC_Cable{i:02}".encode()) is None for i in range(64)):
        raise ValueError("Cable segment missing")
    if not result.find(b"FC_WristJack") or not fixture.find(b"FC_ProbeJack"):
        raise ValueError("Power lead has an unfitted end")
    if fixture.find(b"AlienBlaster:0") or not fixture.find(b"##Gun:0"):
        raise ValueError("Wrong pointer geometry")
    output.parent.mkdir(parents=True,exist_ok=True)
    save = output.with_suffix(".tmp")
    save.write_bytes(buf.getvalue())
    save.replace(output)
    print(f"Verified pointer muzzle {muzzle.as_list()}, grip heel {plug.translation.as_list()}, 64 cable segments")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("game-data","housing","output"):
        p.add_argument("--"+arg,required=True,type=Path)
    args = p.parse_args()
    make(args.game_data,args.housing,args.output)
