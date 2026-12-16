"""Check rebuilt rim markers against the authored rim, including motion about the hub."""
import math
from pathlib import Path
import sys
import time

import numpy as np

time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat


def points(shape):
    verts = np.asarray([v.as_tuple() for v in shape.data.vertices])
    return verts @ np.asarray(shape.rotation.as_list()) * shape.scale + shape.translation.as_tuple()


def rim_samples(pivot):
    # Use even angular samples of the rim outline, so dense spokes and the
    # offset steering column cannot determine the reference plane or hub.
    shapes = [points(g) for g in pivot.children]
    def aspect(cloud):
        sizes = np.linalg.svd(cloud - cloud.mean(0), compute_uv=False)
        return (sizes[1] - sizes[2]) / sizes[0]
    cloud = max(shapes, key=aspect)
    _, _, basis = np.linalg.svd(cloud - np.median(cloud, axis=0), full_matrices=False)
    xy = cloud @ basis[:2].T
    xy -= (xy.max(0) + xy.min(0)) / 2
    samples = []
    for angle in np.arange(16) * (2 * np.pi / 16):
        projection = xy @ [np.cos(angle), np.sin(angle)]
        samples.append(cloud[projection >= projection.max() - .0001].mean(0))
    return np.array(samples)


def measure(p):
    mesh = NifFormat.Data()
    with p.open("rb") as stream:
        mesh.read(stream)
    nodes = {getattr(n, "name", None): n for n in mesh.get_global_iterator()}
    if b"FCSteeringWheel" not in nodes:
        return None
    pivot = nodes[b"FCSteeringWheel"]
    center = np.array(pivot.translation.as_tuple())
    right = np.array(nodes[b"FCWheelRight"].translation.as_tuple()) - center
    up = np.array(nodes[b"FCWheelUp"].translation.as_tuple()) - center
    axle = np.cross(right, up)
    axle /= np.linalg.norm(axle)
    sample = rim_samples(pivot)
    hub = sample.mean(0)
    face = np.linalg.svd(sample - hub, full_matrices=False)[2][-1]
    tilt = travel = 0.
    for deg in range(-90, 91):
        angle = np.deg2rad(deg)
        def rotate(v):
            return v * np.cos(angle) + np.cross(axle, v) * np.sin(angle) + axle * (axle @ v) * (1 - np.cos(angle))
        tilt = max(tilt, math.degrees(math.acos(np.clip(rotate(face) @ face, -1., 1.))))
        travel = max(travel, np.linalg.norm(rotate(hub) - hub))
    return tilt, travel, np.linalg.norm(right)


if __name__ == "__main__":
    count = 0
    failures = []
    for path in sorted(Path(sys.argv[1]).rglob("*.nif")):
        if path.name.lower() != "skeleton.nif":
            continue
        result = measure(path)
        if result is not None:
            tilt, travel, radius = result
            print(f"{path.parent.name}: {tilt:.2f} degrees face tilt, {travel:.2f} units center travel, radius {radius:.2f}")
            count += 1
            if tilt > 5 or travel > radius * .1:
                failures.append(path.parent.name)
    if count != 7 or failures:
        raise SystemExit(f"Measured {count} rims, out of tolerance: {failures}")
