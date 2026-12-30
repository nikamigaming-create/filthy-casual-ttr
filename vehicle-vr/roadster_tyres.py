"""Attach support points measured from the four original Roadster tyre meshes."""
import numpy as np
from pyffi.formats.nif import NifFormat as N


def fit(skeleton, model):
    root = skeleton.roots[0]
    carrier = root.find(b'FCWheelCarrier')
    if carrier is None:
        raise ValueError("Roadster requires a fitted chassis")

    def marker(parent, name, position):
        point = N.NiNode()
        point.name = name.encode()
        point.flags = 14
        point.rotation.set_identity()
        point.scale = 1
        point.translation.x, point.translation.y, point.translation.z = map(float, position)
        parent.add_child(point)
        return point

    for index, limb in enumerate(('HandLeft', 'HandRight', 'FootLeft', 'FootRight')):
        name = ('Bip01 ' + limb).encode()
        parts = [part for part in model.get_global_iterator()
                 if isinstance(part, N.NiGeometry) and part.name.startswith(b'zzzWheel')
                 and part.skin_instance and len(part.skin_instance.bones) == 1
                 and part.skin_instance.bones[0].name == name]
        if not parts or root.find(f'FCRoadWheel{index}'.encode()) is not None:
            raise ValueError(f'Missing source tyre or duplicate contact for {limb}')
        # A rim and tyre share an axle. Measure the outermost part in the
        # original model frame and carry its skin bind into the actor rig.
        boxes = [np.array([v.as_tuple() for v in part.data.vertices]) for part in parts]
        outer = max(range(len(parts)), key=lambda i: np.ptp(boxes[i][:, 2]))
        points = boxes[outer]
        center = (points.min(axis=0) + points.max(axis=0)) * .5
        radius = np.ptp(points[:, 2]) * .5
        if not 1 < radius < 160:
            raise ValueError(f'Invalid tyre size for {limb}')
        # Sample suspension in the chassis frame. Animated creature limbs
        # retract during drive clips even when the physical car is parked.
        wheel = marker(carrier, f'FCRoadWheel{index}', center)
        marker(wheel, f'FCRoadRadius{index}', (radius, 0, 0))
        marker(carrier, f'FCRoadContact{index}', (center[0], center[1], center[2] - radius))
