"""Split the owned creature mesh into genuine player slots without collapsed triangles."""
from collections import Counter, defaultdict
import numpy as np


def fit_leg_segments(points, skin, names, source, human, scale):
    """Keep the robot's rigid kneecaps and feet seated on the longer human legs."""
    corrected = points.copy()
    for side in "LR":
        for parent, child in (("Thigh", "Calf"), ("Calf", "Foot"), ("Foot", "Toe0")):
            a, b = (f"Bip01 {side} {joint}" for joint in (parent, child))
            old = (np.linalg.inv(source[a]) @ source[b])[:3, 3] * scale
            inv = np.linalg.inv(human[a])
            new = (inv @ human[b])[:3, 3]
            shift = human[a][:3, :3] @ (new - old)
            # Leave the toe on the original sole instead of stretching its tip.
            toe = child == "Toe0"
            record = skin.bone_list[names.index(b if toe else a)]
            for w in record.vertex_weights:
                x = inv[0, :3] @ points[w.index] + inv[0, 3]
                fraction = -1 if toe else np.clip(x / old[0], 0, 1)
                corrected[w.index] += fraction * w.weight * shift
    return corrected


def fit_cuff(local):
    """Ease in at the elbow, leaving room along the full Pip-Boy housing."""
    x = local[:, 0]
    blend = np.clip(np.minimum(x / 3.8, (20.2 - x) / 3), 0, 1)
    blend = blend**2 * (3 - 2*blend)
    radius = np.linalg.norm(local[:, 1:], axis=1)
    factor = np.minimum(1, 2.05 / np.maximum(radius, 1e-6))
    local[:, 1:] *= (1 + blend * (factor - 1))[:, None]


def select_faces(shape, mode, names):
    skin = shape.skin_instance
    triangles, parts = skin.get_dismember_partitions()
    # Retail BSDismember parts 3/5 include upper arm, forearm AND hand.
    # Use the same boundary on both pieces so the animated seam stays welded.
    slot = np.where(np.asarray(parts) == 1, "head", "body")
    if mode == "head" and shape.name in (b"NEW_UV_lo:0",b"VaultTorso"):
        # The dismemberment cut stops at the jaw. Include the adjoining
        # neck for the mirror, with enough overlap to meet the chest.
        vertices = np.asarray([v.as_list() for v in shape.data.vertices])
        centers = vertices[triangles].mean(axis=1)
        collar = (np.asarray(parts) == 0) & (centers[:, 2] >= 138) & (np.abs(centers[:, 0]) <= 12)
        # Exclude the tips of the shoulder seam, even on triangles whose
        # centroids lie inside the collar.
        collar &= np.max(np.abs(vertices[triangles, 0]), axis=1) <= 13.8
        slot[collar] = "head"
        parts = np.where(collar, 1, parts).tolist()
    for side in "LR":
        weight = np.zeros(len(shape.data.vertices))
        for name, bone in zip(names, skin.data.bone_list):
            if name.startswith(tuple(f"Bip01 {side} {part}" for part in ("Hand", "Finger", "Thumb"))):
                for w in bone.vertex_weights:
                    weight[w.index] += w.weight
        slot[weight[triangles].mean(axis=1) >= .5] = side
    indices = np.flatnonzero(slot == mode)
    return [triangles[i] for i in indices], [parts[i] for i in indices]


def sleeve_return(geo, weights, faces, parts, hand, side):
    """Fold the exposed cut back inside an equipped human-sized sleeve.

    Do not move the shared body seam. Keep the edge weights and close the
    inside on the forearm, where a rotating hand cannot expose a hole.
    """
    local = np.linalg.inv(hand)
    points = np.array([v.as_list() for v in geo.vertices])
    arm = points @ local[:3,:3].T + local[:3,3]
    edges = [(a,b,p) for tri,p in zip(faces,parts) for a,b in zip(tri,tri[1:]+tri[:1])]
    count = Counter(tuple(sorted((a,b))) for a,b,p in edges)
    # UV splits near the palm also present as open edges. Count an edge
    # by its 3D endpoints so the Vault forearm, whose last two vertices
    # sit closer to the wrist pivot, gets the same complete return.
    boundary = [(a,b,p) for a,b,p in edges if count[tuple(sorted((a,b)))]==1]
    def physical(a,b):
        return tuple(sorted((tuple(points[a].round(4)),tuple(points[b].round(4)))))
    uses = Counter(physical(a,b) for a,b,_ in boundary)
    seam = [(a,b,p) for a,b,p in boundary if uses[physical(a,b)]==1
            and max(abs(arm[a,0]),abs(arm[b,0])) < 1.1 and max(arm[a,0],arm[b,0]) < -.22]
    ring = sorted({i for a,b,_ in seam for i in (a,b)})
    closed = Counter(point for a,b,_ in seam for point in physical(a,b))
    if len(ring)!=10 or len(seam)!=9 or len(closed)!=9 or set(closed.values())!={2}:
        raise ValueError(('Unexpected mutant wrist topology',side,ring,seam))
    # Nine edges, one duplicate vertex for the two sides of the UV seam.
    start = geo.num_vertices
    geo.num_vertices += 2*len(ring)
    streams = [geo.vertices, geo.normals, geo.tangents, geo.bitangents, geo.vertex_colors]
    for stream in streams:
        if len(stream):
            stream.update_size()
    geo.uv_sets.update_size()
    prev = {v:v for v in ring}
    for step,(x,radius) in enumerate(((-2.1,1.85),(-3.7,.45))):
        new = {v:start+i+step*len(ring) for i,v in enumerate(ring)}
        for i,j in new.items():
            for stream in (*streams,*geo.uv_sets):
                if len(stream):
                    stream[j].deepcopy(stream[i])
            v = arm[i].copy()
            v[0] = x
            v[1:] *= radius/np.linalg.norm(v[1:])
            pos = hand[:3,:3] @ v + hand[:3,3]
            geo.vertices[j].x,geo.vertices[j].y,geo.vertices[j].z = map(float,pos)
            geo.uv_sets[0][j].v += .012*(step+1)
            weights[f'Bip01 {side} Forearm'.encode()][j] = 1.
        for a,b,p in seam:
            faces.extend(((prev[b],prev[a],new[a]),(prev[b],new[a],new[b])))
            parts.extend((p,p))
        prev = new


def compact(shape, triangles, parts, *, portrait=False, wrist=None, forearm=False):
    """Remap the physical vertex buffers and rebuild both CPU and GPU skinning."""
    geo = shape.data
    skin = shape.skin_instance
    data = skin.data
    kept = sorted({v for tri in triangles for v in tri})
    remap = dict(zip(kept, range(len(kept))))
    faces = [tuple(remap[v] for v in tri) for tri in triangles]
    weights = defaultdict(lambda: defaultdict(float))
    for node, record in zip(skin.bones, data.bone_list):
        for w in record.vertex_weights:
            if w.index in remap and w.weight > 0:
                weights[node.name][remap[w.index]] += float(w.weight)
    if forearm:
        weights.clear()
        weights[b"Bip01 R Forearm"] = dict.fromkeys(range(len(kept)), 1.0)
    elif portrait:
        # No chest or clavicle influences left behind when TTWVR hides the
        # head in first person. Body geometry stays in its own slot.
        weights.clear()
        weights[b"Bip01 Head"] = dict.fromkeys(range(len(kept)), 1.0)
    else:
        # Seven vertices on each mutant thumb have five influences in the
        # source CPU data. Use the same four on both skinning paths.
        influences = defaultdict(list)
        for name, entries in weights.items():
            for vertex, value in entries.items():
                influences[vertex].append((value, name))
        for vertex, group in influences.items():
            if len(group) <= 4:
                continue
            group.sort(reverse=True)
            total = sum(value for value, _ in group[:4])
            for value, name in group[:4]:
                weights[name][vertex] = value / total
            for _, name in group[4:]:
                del weights[name][vertex]
    # Compact in ascending order so no write can clobber a later source.
    streams = [geo.vertices, geo.normals, geo.tangents, geo.bitangents, geo.vertex_colors, *geo.uv_sets]
    for stream in streams:
        if len(stream):
            if len(stream) != geo.num_vertices:
                raise ValueError("Unsupported vertex stream")
            for dst, src in enumerate(kept):
                if dst != src:
                    stream[dst].deepcopy(stream[src])
    geo.num_vertices = len(kept)
    for stream in streams[:5]:
        if len(stream):
            stream.update_size()
    geo.uv_sets.update_size()
    if wrist:
        sleeve_return(geo, weights, faces, parts, *wrist)
    geo.set_triangles(faces)
    geo.update_center_radius()
    unique = set()
    for j, node in enumerate(list(skin.bones)):
        if node.name in unique or not weights.get(node.name):
            continue
        i = len(unique)
        unique.add(node.name)
        if i != j:
            skin.bones[i] = node
            data.bone_list[i].skin_transform.deepcopy(data.bone_list[j].skin_transform)
        bind = data.bone_list[i]
        entries = weights[node.name]
        bind.num_vertices = len(entries)
        bind.vertex_weights.update_size()
        for w, (index, value) in zip(bind.vertex_weights, entries.items()):
            w.index = index
            w.weight = value
    skin.num_bones = data.num_bones = len(unique)
    skin.bones.update_size()
    data.bone_list.update_size()
    shape.update_skin_center_radius()
    shape.update_skin_partition(maxbonesperpartition=24, maxbonespervertex=4,
                                stripify=False, triangles=faces, trianglepartmap=parts,
                                maximize_bone_sharing=True)
    if sum(p.num_triangles for p in skin.skin_partition.skin_partition_blocks) != len(faces):
        raise ValueError("Inconsistent triangle counts")

