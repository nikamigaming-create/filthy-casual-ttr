"""A fixed, solid apron inside the felt footprint of *new* tables only.

The pool meshes in the owned archive use STATIC, which is not a dynamic
navmesh cutter. A small separate ANIM_STATIC collision box gives the route
planner an obstacle without modifying a table model, a vanilla NPC or NAVM.
See https://geckwiki.com/index.php/Collision_layer and /Static.
"""
from io import BytesIO
import math
import time
from .catalog import check

MODEL=r'FilthyCasuals\TableTour\Footprint.nif'
FILE='Meshes/'+MODEL.replace('\\','/')
SHAPE=0x901
START=0x1100
OBSTACLE=0x02000000
HALF=(110,56,24)
LAYER=2
SCALE=7.

def model():
    if not hasattr(time,'clock'):time.clock=time.perf_counter
    from pyffi.formats.nif import NifFormat as N
    check(N.Fallout3Layer._enumkeys[LAYER]=='ANIM_STATIC','Unexpected PyFFI layer')
    data=N.Data(version=0x14020007,user_version=11,user_version_2=34)
    data.header.endian_type=1
    data.header.export_info.creator=b'Filthy Casuals'
    root=N.NiNode()
    root.name=b'FC Table Tour foot clearance'
    root.flags=14
    root.scale=1.
    root.rotation.set_identity()
    data.roots=[root]
    flags=N.BSXFlags()
    flags.name=b'BSX'
    flags.integer_data=2
    root.add_extra_data(flags)
    collision=N.bhkCollisionObject()
    collision.target=root
    collision.flags=1
    root.collision_object=collision
    rb=N.bhkRigidBody()
    collision.body=rb
    rb.mass=0.
    rb.motion_system=7
    rb.quality_type=1
    rb.collision_response=1
    rb.deactivator_type=2
    rb.solver_deactivation=1
    rb.havok_col_filter.layer=LAYER
    rb.havok_col_filter_copy.layer=LAYER
    rb.friction=.55
    rb.restitution=.05
    rb.penetration_depth=.03
    shape=N.bhkBoxShape()
    rb.shape=shape
    shape.material.material=9
    shape.radius=.015
    shape.dimensions.x,shape.dimensions.y,shape.dimensions.z=[v/SCALE for v in HALF]
    shape.minimum_size=min(HALF)/SCALE
    stream=BytesIO()
    data.write(stream)
    raw=stream.getvalue()
    other=N.Data()
    other.read(BytesIO(raw))
    obj,=other.roots
    body=obj.collision_object.body
    size=body.shape.dimensions
    check(body.mass==0 and body.motion_system==7 and body.havok_col_filter.layer==LAYER and
          body.havok_col_filter_copy.layer==LAYER and obj.num_children==0 and
          math.dist([v*SCALE for v in (size.x,size.y,size.z)],HALF)<.001,'Corrupt footprint')
    return raw
