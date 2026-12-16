"""Fit a steering pivot to the outer rim in its rendered local coordinates."""
import numpy as np


def rendered_vertices(shape):
    vertices = np.asarray([v.as_tuple() for v in shape.data.vertices])
    return vertices @ np.asarray(shape.rotation.as_list()) * shape.scale + shape.translation.as_tuple()


def rim_frame(children):
    # The other steering shape can include a long shaft and a few spokes.
    # A rim spans two comparable dimensions and is thin in the third.
    clouds = [rendered_vertices(shape) for shape in children]
    def rim_score(points):
        s = np.linalg.svd(points - points.mean(axis=0), compute_uv=False)
        return (s[1] - s[2]) / s[0]
    points = max(clouds, key=rim_score)
    center = (points.max(axis=0) + points.min(axis=0)) / 2
    normal = np.linalg.svd(points - points.mean(axis=0), full_matrices=False)[2][-1]
    for _ in range(4):
        right = np.array([1., 0., 0.])
        right -= normal * (right @ normal)
        right /= np.linalg.norm(right)
        up = np.cross(normal, right)
        offsets = points - center
        xy = np.column_stack((offsets @ right, offsets @ up))
        lengths = np.linalg.norm(xy, axis=1)
        outer = lengths >= .89 * np.percentile(lengths, 97)
        rim = points[outer]
        if len(rim) < 8:
            raise ValueError("insufficient outer rim vertices")
        xy = xy[outer]
        fit = np.linalg.lstsq(np.column_stack((2 * xy, np.ones(len(xy)))), (xy * xy).sum(axis=1), rcond=None)[0]
        center += right * fit[0] + up * fit[1] + normal * np.median((rim - center) @ normal)
        normal = np.linalg.svd(rim - rim.mean(axis=0), full_matrices=False)[2][-1]
    if normal[1] > 0:
        normal = -normal
    right = np.array([1., 0., 0.])
    right -= normal * (right @ normal)
    right /= np.linalg.norm(right)
    up = np.cross(normal, right)
    if up[2] < 0:
        up = -up
    radius = np.median(np.hypot((rim - center) @ right, (rim - center) @ up))
    return center, right, up, radius


def place(node, xyz):
    node.translation.x, node.translation.y, node.translation.z = map(float, xyz)


def align(pivot, right_marker, up_marker):
    center, right, up, radius = rim_frame(pivot.children)
    origin = np.asarray(pivot.translation.as_tuple()) + center
    for shape in pivot.children:
        place(shape, np.asarray(shape.translation.as_tuple()) - center)
    place(pivot, origin)
    place(right_marker, origin + right * radius)
    place(up_marker, origin + up * radius)
    return origin, radius, np.cross(right, up)
