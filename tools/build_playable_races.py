"""Generate a local TTW race plugin and player meshes from owned Fallout data.

Vault 101 sets the toddler reference scale itself. The birthday and exit use
the race age links, with the same child dimensions and flags as the host.
"""
import time
time.clock = time.perf_counter  # Python 3.11+ shim for pyffi

import mmap
import io
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
from pyffi.formats.nif import NifFormat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wastes.plugin_records import records, fields, body
from tools import race_buttons, race_skin, race_payload, race_looks, race_armor, robot_cell

DATA = Path(r"D:\SteamLibrary\steamapps\common\Fallout New Vegas\Data")
TTW = Path("D:/TTWVR/Filthy Flashlight/mods/Tale of Two Wastelands 3.4")
GAME = TTW / "FalloutNV.esm"
MESHES_BSA = DATA / "Fallout - Meshes.bsa"
OUT = ROOT / "build/races"
MESH_OUT = OUT / "meshes/FilthyCasual/Races"

BONE_REMAP = {
    **{f"Bip01 {side} Finger0{tip}": f"Bip01 {side} Thumb1{tip}"
       for side in "LR" for tip in ("", "1", "2")},
    "Bip01 Ponytail1": "Bip01 Head",
    "Bip01 Ponytail2": "Bip01 Head",
    "Bip01 Head Dome": "Bip01 Head",
    "Bip01 L Clavicle3": "Bip01 L Clavicle",
    "Bip01 R Clavicle3": "Bip01 R Clavicle",
}

# Separate the two parallel pincers across the pistol grip. Keeping the
# opposing digit on the animated thumb chain lets the grip close normally.
PINCERS = {f"Bip01 {s} Finger2{tip}": f"Bip01 {s} Finger3{tip}"
           for s in "LR" for tip in ("", "1", "2")}


def bsa_extract(bsa_path: Path, targets: set[str]) -> dict[str, bytes]:
    with bsa_path.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
        return read_members(data, targets)


def read_members(data, targets):
    magic, ver, off, aflags, fcnt, filecnt, tot_fn, tot_filen, fflags = struct.unpack_from("<4sIIIIIIII", data, 0)
    pos = off + fcnt * 16
    folders = [struct.unpack_from("<QII", data, off + i * 16)[1] for i in range(fcnt)]
    file_recs = []
    for cnt in folders:
        flen = data[pos]
        fname = data[pos + 1 : pos + flen].decode("latin1")
        pos += 1 + flen
        for _ in range(cnt):
            fh, sz, doff = struct.unpack_from("<QII", data, pos)
            pos += 16
            file_recs.append((fname, sz, doff))
    names = data[pos : pos + tot_filen].split(b"\x00")
    out = {}
    for (folder, sz, doff), nm in zip(file_recs, names):
        full = (folder + "\\" + nm.decode("latin1")).lower()
        if full in targets:
            compressed = bool(aflags & 4) ^ bool(sz & 0x40000000)
            raw = data[doff : doff + (sz & 0x3FFFFFFF)]
            if aflags & 0x100:
                raw = raw[1 + raw[0] :]
            if compressed:
                raw = zlib.decompress(raw[4:])
            out[full] = raw
    return out


def mat4_from_node(node) -> np.ndarray:
    """Gamebryo/pyffi Matrix33 stores columns as m_11,m_21,m_31 — transpose for standard M @ v."""
    m = np.eye(4, dtype=np.float64)
    r = node.rotation
    m[:3, :3] = np.array([
        [r.m_11, r.m_12, r.m_13],
        [r.m_21, r.m_22, r.m_23],
        [r.m_31, r.m_32, r.m_33],
    ], dtype=np.float64).T * float(node.scale)
    m[:3, 3] = [node.translation.x, node.translation.y, node.translation.z]
    return m


def mat4_from_skin(t) -> np.ndarray:
    m = np.eye(4, dtype=np.float64)
    r = t.rotation
    m[:3, :3] = np.array([
        [r.m_11, r.m_12, r.m_13],
        [r.m_21, r.m_22, r.m_23],
        [r.m_31, r.m_32, r.m_33],
    ], dtype=np.float64).T * float(t.scale)
    m[:3, 3] = [t.translation.x, t.translation.y, t.translation.z]
    return m


def set_skin_transform(t, M: np.ndarray) -> None:
    R = M[:3, :3]
    sc = float(np.cbrt(max(abs(np.linalg.det(R)), 1e-12)))
    # Transpose back into pyffi's column-stored Matrix33 layout
    Rn = (R / sc).T
    t.scale = sc
    t.rotation.m_11, t.rotation.m_12, t.rotation.m_13 = float(Rn[0, 0]), float(Rn[0, 1]), float(Rn[0, 2])
    t.rotation.m_21, t.rotation.m_22, t.rotation.m_23 = float(Rn[1, 0]), float(Rn[1, 1]), float(Rn[1, 2])
    t.rotation.m_31, t.rotation.m_32, t.rotation.m_33 = float(Rn[2, 0]), float(Rn[2, 1]), float(Rn[2, 2])
    t.translation.x, t.translation.y, t.translation.z = float(M[0, 3]), float(M[1, 3]), float(M[2, 3])


def world_bones(raw: bytes) -> dict[str, np.ndarray]:
    d = NifFormat.Data()
    d.read(io.BytesIO(raw))
    out = {}

    def walk(node, parent_M):
        if not isinstance(node, NifFormat.NiAVObject):
            return
        W = parent_M @ mat4_from_node(node)
        nm = node.name.decode("latin1") if isinstance(node.name, bytes) else str(node.name)
        if nm:
            out[nm] = W
        if isinstance(node, NifFormat.NiNode):
            for c in node.children:
                if c is not None:
                    walk(c, W)

    for root in d.roots:
        walk(root, np.eye(4, dtype=np.float64))
    return out


# The real super mutant is a third larger than the human skeleton it borrows.
# Bone length has to match that skeleton, or grips and elbows drift. Girth does
# not. Values are fractions of the creature's own thickness across each bone;
# the actor's extra height (MUTANT_SIZE in the plugin) multiplies all of them.
BULK = (
    (("Finger", "Thumb"), .84), (("Hand",), .88), (("Forearm", "ForeTwist"), 1.0),
    (("UpperArm", "UpArm"), 1.04), (("Clavicle",), .98), (("Neck",), .92), (("Head",), .82),
    (("Spine2",), 1.02), (("Spine",), .90), (("Pelvis",), .85), (("Thigh",), .96), (("Calf",), 1.02), (("Foot", "Toe"), .98),
)


def bulk(bone: str, fallback: float) -> float:
    return next((girth for keys, girth in BULK if any(k in bone for k in keys)), fallback)


# A mutant's shoulder joints sit almost twice as far apart as ours, and the neck
# muscle climbs to the jaw. The skeleton has to stay human for VR arms, so the
# flesh swells instead. One smooth field over the bind pose: neighbours always
# move together, so no seam between slots or bones can open.
SWELL_OUT, SWELL_UP = 6.0, 5.0
# Hips sit wider too. The legs move apart as one, so thick thighs never merge.
STANCE = 3.6


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def swell(points: np.ndarray, world: dict[str, np.ndarray], triangles) -> np.ndarray:
    shoulder = world["Bip01 L UpperArm"][:3, 3]
    hand = world["Bip01 L Hand"][:3, 3]
    waist = world["Bip01 Spine"][2, 3]
    sx, hx = abs(shoulder[0]), abs(hand[0])
    side = np.abs(points[:, 0])
    arm = 1 - ease((side - sx) / (.9 * (hx - sx)))
    chest = ease((points[:, 2] - waist) / (shoulder[2] - 10 - waist))
    rim = open_edge(points, triangles)
    rim = rim[(rim[:, 2] > shoulder[2] - 6) & (np.abs(rim[:, 0]) < .8 * sx)]
    head = ease(np.linalg.norm(points[:, None] - rim[None], axis=2).min(1) / 4.5) if len(rim) else 1.0
    out = ease(side / sx) * arm * chest * head
    # Shoulders rise a little; the slope between neck and shoulder rises most.
    slope = .3 + 1.0 * np.exp(-((side - .55 * sx) / (.3 * sx)) ** 2)
    up = ease((side - 2) / 5) * arm * slope * ease((points[:, 2] - shoulder[2] + 12) / 12) * head
    moved = points.copy()
    moved[:, 0] += np.sign(points[:, 0]) * SWELL_OUT * out
    moved[:, 2] += SWELL_UP * up
    hip = world["Bip01 L Thigh"][:3, 3]
    if points[:, 2].min() < hip[2]:
        below = 1 - ease((points[:, 2] - hip[2] + 6) / 14)
        moved[:, 0] += np.sign(points[:, 0]) * STANCE * below * ease(side / (.8 * abs(hip[0])))
    return moved


def open_edge(points: np.ndarray, triangles) -> np.ndarray:
    """Vertices along the cuts between the slots."""
    _, same = np.unique(points.round(2), axis=0, return_inverse=True)
    same = same.ravel()
    count, where = {}, {}
    for tri in triangles:
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            key = tuple(sorted((same[a], same[b])))
            if key[0] != key[1]:
                count[key] = count.get(key, 0) + 1
                where[key] = (a, b)
    index = sorted({i for key, n in count.items() if n == 1 for i in where[key]})
    return points[index] if index else np.zeros((0, 3))


def retarget_nif(src_nif_raw: bytes, src_world: dict[str, np.ndarray],
                 hum_world: dict[str, np.ndarray], scale: float,
                 mode: str, out_path: Path, head_z_offset: float = 0.0,
                 head_pitch_deg: float = 0.0, waist: bytes | None = None,
                 pieces: frozenset[bytes] | None = None) -> bytes | None:
    """Re-bind a real creature NIF onto human Bip01 skeleton.
    Split on the same animated boundary for the torso and both hand slots.
    """
    d = NifFormat.Data()
    d.read(io.BytesIO(src_nif_raw))

    robot = "Protectron" in out_path.name
    vault = out_path.stem.startswith("Vault")
    scout = out_path.stem.startswith("Scout")

    # Target overall skin transform:
    # - Body (UpperBody.nif): Identity (vertices in Bip01 world space, Z ~ 0..120)
    # - Head (HeadHuman.nif): translation = -W_hum['Bip01 Head'].t (vertices centered at (0,0,0) for Reflectron!)
    M_ov_target = np.eye(4, dtype=np.float64)
    if mode == "head":
        M_ov_target[:3, 3] = -hum_world["Bip01 Head"][:3, 3]

    # Remove unwanted children (meatcaps, gore, etc.) from root
    root = d.roots[0]
    if waist:
        # The base creature is authored in pieces. Its bare torso ends above
        # the hips and the lower legs start below the knees.
        gear = NifFormat.Data()
        gear.read(io.BytesIO(waist))
        trousers = next(c for c in gear.roots[0].children if c.name == b"Trousers00:0")
        nodes = {b.name:b for b in root.children if isinstance(b, NifFormat.NiNode)}
        trousers.skin_instance.skeleton_root = root
        for i, bone in enumerate(list(trousers.skin_instance.bones)):
            trousers.skin_instance.bones[i] = nodes[bone.name]
        root.add_child(trousers)
    keep_children = []
    original_names = {node:node.name.decode("latin1") for node in root.children if isinstance(node,NifFormat.NiNode)}
    all_kept_verts = []
    for ch in root.children:
        if ch is None:
            continue
        nm = ch.name.decode("latin1") if isinstance(ch.name, bytes) else str(ch.name)
        lo = nm.lower()
        if "meatcap" in lo:
            continue
        if isinstance(ch, NifFormat.NiTriBasedGeom) and ch.skin_instance is not None:
            # The older Vault mesh has severed variants with no "meatcap"
            # prefix. Keep an explicit list of intact body parts.
            if vault and nm not in ("VaultTorso","VaultShirt","VaultPants","TeethUpper","TeethLower","Tongue"):
                continue
            if pieces and ch.name.split(b':')[0] not in pieces:
                continue
            harness = 'headgear' in lo and out_path.stem=='IronHead'
            if ('headgear' in lo and not harness) or "bands" in lo:
                continue
            is_head_only_shape = any(k in lo for k in ("teeth", "tongue"))
            if mode == "body" and is_head_only_shape:
                continue
            if mode == "head" and any(k in lo for k in ("legs", "lfeet", "bands")):
                continue

            si = ch.skin_instance
            sd = si.data
            if sd is None or ch.data is None:
                continue

            # Rename any creature-only bones onto matching human Bip01 bones
            src_names = []
            hum_names = []
            for bnode in si.bones:
                orig = original_names[bnode]
                mapped = BONE_REMAP.get(orig, orig)
                if robot:
                    mapped = PINCERS.get(orig, mapped)
                if mapped not in hum_world:
                    mapped = "Bip01 Spine" if "spine" in mapped.lower() else "Bip01 Pelvis"
                src_names.append(orig)
                hum_names.append(mapped)
                bnode.name = mapped.encode("latin1")

            if scout and lo.startswith('obj'):
                # Retain the hat and glasses for the portrait, the pack on
                # the body. The original glove plates surround the palms
                # and conflict with independent VR finger motion.
                triangles,parts=si.get_dismember_partitions()
                target={'head':1,'body':0}.get(mode)
                triangles=[tri for tri,part in zip(triangles,parts) if part==target]
                parts=[target]*len(triangles)
            elif pieces:
                triangles, parts = si.get_dismember_partitions()
                if 1 in parts:
                    raise ValueError(('Head partition in armor',ch.name))
            else:
                triangles, parts = race_skin.select_faces(ch, mode, hum_names)
            if not triangles:
                continue
            # Compute per-vertex blended transform from creature mesh space -> human target space
            n_verts = len(ch.data.vertices)
            v_orig = np.ones((n_verts, 4), dtype=np.float64)
            for i, v in enumerate(ch.data.vertices):
                v_orig[i, 0], v_orig[i, 1], v_orig[i, 2] = v.x, v.y, v.z

            has_norm = bool(ch.data.has_normals and len(ch.data.normals) == n_verts)
            has_tang = bool(hasattr(ch.data, "tangents") and len(ch.data.tangents) == n_verts)
            has_bitang = bool(hasattr(ch.data, "bitangents") and len(ch.data.bitangents) == n_verts)
            n_orig = np.array([[n.x, n.y, n.z] for n in ch.data.normals], dtype=np.float64) if has_norm else None
            t_orig = np.array([[t.x, t.y, t.z] for t in ch.data.tangents], dtype=np.float64) if has_tang else None
            b_orig = np.array([[b.x, b.y, b.z] for b in ch.data.bitangents], dtype=np.float64) if has_bitang else None

            v_new = np.zeros((n_verts, 3), dtype=np.float64)
            n_new = np.zeros((n_verts, 3), dtype=np.float64) if has_norm else None
            t_new = np.zeros((n_verts, 3), dtype=np.float64) if has_tang else None
            b_new = np.zeros((n_verts, 3), dtype=np.float64) if has_bitang else None
            w_sum = np.zeros(n_verts, dtype=np.float64)
            for j, (s_nm, h_nm, bd) in enumerate(zip(src_names, hum_names, sd.bone_list)):
                W_h = hum_world[h_nm]
                # Keep the jaw's relative offset on its parent. The thumb
                # mapping uses an independent chain on the target skeleton.
                if s_nm != h_nm and s_nm in src_world and h_nm in src_world:
                    delta = np.linalg.inv(src_world[h_nm]) @ src_world[s_nm]
                else:
                    delta = np.eye(4, dtype=np.float64)
                # Proven identity: M_ov_orig @ W_src[s_nm] @ M_skin_orig == I
                # So delta @ M_skin_orig @ v_mesh puts the vertex in creature bone h_nm's exact local frame!
                M_skin_orig = mat4_from_skin(bd.skin_transform)
                girth = scale if robot else bulk(h_nm, scale)
                # The head has no length to keep, so it grows evenly.
                length = girth if "Head" in h_nm else scale
                shape = np.diag([length, girth, girth, 1.0])
                T_j = M_ov_target @ W_h @ shape @ delta @ M_skin_orig
                # Directions on a surface turn by the inverse of its stretch.
                turn = np.eye(4, dtype=np.float64)
                turn[:3, :3] = np.linalg.inv(shape[:3, :3]).T
                R_j = (M_ov_target @ W_h @ turn @ delta @ M_skin_orig)[:3, :3]
                for vw in bd.vertex_weights:
                    vi = vw.index
                    w = float(vw.weight)
                    if 0 <= vi < n_verts and w > 0.0:
                        v_new[vi] += w * (T_j @ v_orig[vi])[:3]
                        if has_norm:
                            n_new[vi] += w * (R_j @ n_orig[vi])
                        if has_tang:
                            t_new[vi] += w * (R_j @ t_orig[vi])
                        if has_bitang:
                            b_new[vi] += w * (R_j @ b_orig[vi])
                        w_sum[vi] += w
                # Exact inverse bind transform satisfying: M_ov_target @ W_h @ M_skin_new == I
                M_skin_new = np.linalg.inv(M_ov_target @ W_h)
                set_skin_transform(bd.skin_transform, M_skin_new)
                reach = max(length, girth)
                bd.bounding_sphere_offset.x *= reach
                bd.bounding_sphere_offset.y *= reach
                bd.bounding_sphere_offset.z *= reach
                bd.bounding_sphere_radius *= reach

            # Normalize vertices/normals/tangents/bitangents
            valid = w_sum > 1e-6
            v_new[valid] /= w_sum[valid, None]
            if not np.all(valid):
                v_new[~valid] = v_orig[~valid, :3] * scale
            # The head slot turns with the player's head, so the shoulder
            # muscle stays off it. The body swells away from the neck cut.
            if not robot and mode != "head":
                v_new = swell(v_new, hum_world, triangles)

            used = np.unique(triangles)
            bracer = bool(pieces) and (lo.startswith('armsign') or lo.startswith('gauntletr'))
            if mode != "head":
                if robot:
                    v_new = race_skin.fit_leg_segments(v_new, sd, hum_names, src_world, hum_world, scale)
                # Keep each grip attached as the hand rotates independently.
                for side in ("L", "R"):
                    fa_nm = f"Bip01 {side} Forearm"
                    ha_nm = f"Bip01 {side} Hand"
                    if fa_nm in hum_names and fa_nm in hum_world and ha_nm in hum_world:
                        fi = hum_names.index(fa_nm)
                        W_fa = hum_world[fa_nm]
                        W_fa_inv = np.linalg.inv(W_fa)
                        target_len = float((W_fa_inv @ np.append(hum_world[ha_nm][:3, 3], 1.0))[0])
                        fa_idxs = [vw.index for vw in sd.bone_list[fi].vertex_weights if vw.weight > 0.25]
                        if fa_idxs:
                            pts4 = np.hstack([v_new[fa_idxs], np.ones((len(fa_idxs), 1))])
                            loc = (W_fa_inv @ pts4.T).T[:, :3]
                            cur_max_x = float(np.percentile(loc[:, 0], 98))
                            if 8.0 < cur_max_x < target_len - 1.5:
                                x_stretch = min(1.30, (target_len - 0.5) / cur_max_x)
                                pos_x = loc[:, 0] > 0.0
                                loc[pos_x, 0] *= x_stretch
                            if side == "L":
                                race_skin.fit_cuff(loc)
                            loc4 = np.hstack([loc, np.ones((len(fa_idxs), 1))])
                            v_new[fa_idxs] = (W_fa @ loc4.T).T[:, :3]

                # Continuous collar clearance across the upper chest.
                arm_w = np.zeros(n_verts, dtype=np.float64)
                for h_nm, bd in zip(hum_names, sd.bone_list):
                    if any(k in h_nm for k in ("UpperArm", "Forearm", "Hand", "Finger", "Thumb")):
                        for vw in bd.vertex_weights:
                            if 0 <= vw.index < n_verts:
                                arm_w[vw.index] += float(vw.weight)
                center = np.clip((24 - np.abs(v_new[:, 0])) / 14, 0, 1)
                blend = center * np.clip(1 - arm_w, 0, 1)
                if robot:
                    upper = np.clip((v_new[:, 2] - 68) / 24, 0, 1)
                    v_new[:, 1] -= np.maximum(v_new[:, 1] - 6, 0) * .58 * blend * upper
                # Only the front of a mutant's collar can rise into view. Behind
                # it the muscle has to climb the neck, or a trench opens there.
                front = 1.0 if robot else .2 + .8 * ease((v_new[:, 1] + 1.5) / 7)
                v_new[:, 2] -= np.maximum(v_new[:, 2] - 92, 0) * (.67 if robot else .55) * blend * front
                if bracer:
                    # Donor straps reach the middle of the creature's hand.
                    # Keep them on the forearm as the tracked hand rotates.
                    forearm = hum_world['Bip01 R Forearm']
                    inv = np.linalg.inv(forearm)
                    local = v_new @ inv[:3,:3].T + inv[:3,3]
                    x = local[:,0]
                    x[:] = 1.25 + (x-x.min())*15.6/(x.max()-x.min())
                    if lo.startswith('armsign'):
                        local[:,1:] *= .88
                    v_new = local @ forearm[:3,:3].T + forearm[:3,3]
            elif mode == "head":
                if head_pitch_deg != 0.0:
                    rad = np.radians(head_pitch_deg)
                    cp, sp_ = np.cos(rad), np.sin(rad)
                    Rx = np.array([[1.0, 0.0, 0.0], [0.0, cp, -sp_], [0.0, sp_, cp]], dtype=np.float64)
                    pivot = np.array([0.0, 1.0, 4.0], dtype=np.float64)
                    v_new[used] = (v_new[used] - pivot) @ Rx.T + pivot
                    for arr in (n_new, t_new, b_new):
                        if arr is not None:
                            arr[used] = arr[used] @ Rx.T
                    if ch.name in (b"NEW_UV_lo:0",b"VaultTorso"):
                        # At the mirror's three-quarter view, the cut edge
                        # of the back protrudes past the neck. Taper just
                        # that edge down into the bust, clear of the jaw.
                        back = np.maximum(-v_new[:, 1] - 5., 0.)
                        v_new[:, 0] *= 1 - .42 * np.clip(back / 6., 0., 1.)
                        v_new[:, 1] += .65 * back
                        v_new[:, 2] -= .55 * back
                if head_z_offset != 0.0:
                    v_new[used, 2] += head_z_offset
            all_kept_verts.append(v_new[used])

            for i, v in enumerate(ch.data.vertices):
                v.x, v.y, v.z = float(v_new[i, 0]), float(v_new[i, 1]), float(v_new[i, 2])
            for arr, dst in ((n_new, ch.data.normals if has_norm else None),
                             (t_new, ch.data.tangents if has_tang else None),
                             (b_new, ch.data.bitangents if has_bitang else None)):
                if arr is not None and dst is not None:
                    norms = np.linalg.norm(arr, axis=1, keepdims=True)
                    norms = np.where(norms > 1e-6, norms, 1.0)
                    arr /= norms
                    for i, vec in enumerate(dst):
                        vec.x, vec.y, vec.z = float(arr[i, 0]), float(arr[i, 1]), float(arr[i, 2])

            # Match the native inverse pair used on HeadHuman / HeadGhoul.
            ch.translation.x, ch.translation.y, ch.translation.z = -M_ov_target[:3, 3]
            ch.scale = 1
            ch.rotation.set_identity()
            set_skin_transform(sd.skin_transform, M_ov_target)
            # Match HeadGhoul.NIF's exact Reflectron shader (shader_type=14 SHADER_SKIN + sf_face_gen)
            # so RaceSexMenu's UI portrait light illuminates Super Mutant & Protectron heads cleanly!
            if mode == "head" and not harness:
                for prop in ch.properties:
                    if isinstance(prop, NifFormat.BSShaderPPLightingProperty):
                        prop.shader_type = 14
                        prop.shader_flags.sf_face_gen = 1
                        prop.shader_flags.sf_remappable_textures = 1
                        prop.shader_flags.sf_skinned = 1
                        prop.shader_flags.sf_specular = 1
                        prop.shader_flags.sf_z_buffer_test = 1
                        # FaceGen supplies its own portrait lights. The
                        # creature's cubemap belongs to the metal body only.
                        prop.shader_flags.sf_environment_mapping = 0
                        if prop.texture_set is not None and len(prop.texture_set.textures) >= 3:
                            if not prop.texture_set.textures[2]:
                                prop.texture_set.textures[2] = b"textures\\characters\\male\\HeadHuman_sk.dds"
            wrist = (hum_world[f'Bip01 {mode} Hand'], mode) if not robot and mode in ('L','R') else None
            race_skin.compact(ch, triangles, parts, portrait=mode == "head", wrist=wrist, forearm=bracer)
            keep_children.append(ch)

    if vault or scout:
        # The face shader and player-local wardrobe marker both go on the
        # actual skin, even if the donor stored teeth or trousers first.
        primary = b'VaultTorso' if vault else b'NEW_UV_lo:0'
        keep_children.sort(key=lambda ch:ch.name!=primary)
        if not keep_children or keep_children[0].name!=primary:
            raise ValueError(('Missing primary skin',out_path))
    if pieces and {ch.name.split(b':')[0] for ch in keep_children}!=pieces:
        raise ValueError(('Missing armor geometry',out_path))
    # Only keep bone targets actually referenced in this slot.
    bones = {b for shape in keep_children for b in shape.skin_instance.bones}
    keep_children.extend(node for node in root.children if node in bones)
    if not bones:
        raise ValueError(f"No skinned geometry for {out_path}")
    root.num_children = len(keep_children)
    root.children.update_size()
    for i, ch in enumerate(keep_children):
        root.children[i] = ch

    if pieces:
        buf = io.BytesIO()
        d.write(buf)
        return buf.getvalue()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as f:
        d.write(f)
    if all_kept_verts:
        pts = np.vstack(all_kept_verts)
        bstr = f"min={pts.min(0).round(1)} max={pts.max(0).round(1)}"
    else:
        bstr = "empty"
    print(f"  Wrote {out_path.name} ({out_path.stat().st_size:,} B, {bstr})")


def write_hidden_part_nif(src_raw: bytes, out_path: Path) -> None:
    """A rigid mouth placeholder cannot stretch between animated limbs."""
    d = NifFormat.Data()
    d.read(io.BytesIO(src_raw))
    for r in d.roots:
        for n in r.tree():
            if isinstance(n, NifFormat.NiTriBasedGeom) and n.data is not None:
                for v in n.data.vertices:
                    v.x = v.y = v.z = 0.0
                n.data.update_center_radius()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as f:
        d.write(f)


def sub(tag: str, val: bytes) -> bytes:
    return tag.encode("ascii") + struct.pack("<H", len(val)) + val


def rec(tag: str, fid: int, payload: bytes) -> bytes:
    return struct.pack("<4sIIIIHH", tag.encode("ascii"), len(payload), 0, fid, 0, 15, 0) + payload


def grp(label: bytes, payload: bytes) -> bytes:
    return struct.pack("<4sI4sI8x", b"GRUP", len(payload) + 24, label, 0) + payload


def write_protectron_head_parts(dome_raw: bytes, brain_raw: bytes, pro_w: dict[str, np.ndarray],
                                hum_w: dict[str, np.ndarray], scale: float,
                                z_offset: float, dome_nif_path: Path, brain_nif_path: Path) -> None:
    """Write unskinned ProtectronDome.nif (Mouth slot) and ProtectronBrain.nif
    (TeethUpper slot), matching vanilla MouthHuman.NIF / TeethUpperHuman.NIF (unskinned attached to Bip01 Head)."""
    M_ov_target = np.eye(4, dtype=np.float64)
    M_ov_target[:3, 3] = -hum_w["Bip01 Head"][:3, 3]
    S = np.diag([scale, scale, scale, 1.0])
    W_dome_src = pro_w.get("Bip01 Head Dome", pro_w["Bip01 Head"])
    delta = np.linalg.inv(pro_w["Bip01 Head"]) @ W_dome_src
    T_dome = M_ov_target @ hum_w["Bip01 Head"] @ S @ delta
    T_dome[2, 3] += z_offset - 2.0
    R_dome = T_dome[:3, :3] / scale

    # 1. ProtectronDome.nif (original unskinned NiTriStrips Dome directly under Scene Root)
    d_dome = NifFormat.Data()
    d_dome.read(io.BytesIO(dome_raw))
    dome_pts = []
    for r in d_dome.roots:
        for n in r.tree():
            if isinstance(n, NifFormat.NiTriBasedGeom) and n.data is not None:
                for v in n.data.vertices:
                    p = T_dome @ np.array([v.x, v.y, v.z, 1.0])
                    v.x, v.y, v.z = float(p[0]), float(p[1]), float(p[2])
                    if n.name == b"Dome":
                        dome_pts.append([v.x, v.y, v.z])
                if n.data.has_normals:
                    for nm in n.data.normals:
                        q = R_dome @ np.array([nm.x, nm.y, nm.z])
                        ln = float(np.linalg.norm(q)) or 1.0
                        nm.x, nm.y, nm.z = float(q[0] / ln), float(q[1] / ln), float(q[2] / ln)
                n.translation.x = n.translation.y = n.translation.z = 0.0
                n.scale = 1.0
                n.rotation.set_identity()
                n.data.update_center_radius()
    with dome_nif_path.open("wb") as f:
        d_dome.write(f)

    # 2. ProtectronBrain.nif (original unskinned NiTriStrips Brain:0 centered inside the glass dome)
    dome_center = np.mean(dome_pts, axis=0) if dome_pts else np.array([0.0, 2.0, 9.0])
    d_brain = NifFormat.Data()
    d_brain.read(io.BytesIO(brain_raw))
    for r in d_brain.roots:
        for n in r.tree():
            if isinstance(n, NifFormat.NiTriBasedGeom) and n.data is not None:
                for v in n.data.vertices:
                    v.x = float(v.x * 0.22 + dome_center[0])
                    v.y = float(v.y * 0.22 + dome_center[1] + 0.3)
                    v.z = float(v.z * 0.22 + dome_center[2] - 1.15)
                for prop in n.properties:
                    if isinstance(prop, NifFormat.BSShaderPPLightingProperty):
                        prop.shader_type = 14
                        prop.shader_flags.sf_face_gen = 1
                        prop.shader_flags.sf_environment_mapping = 0
                        prop.shader_flags.sf_remappable_textures = 1
                        if prop.texture_set is not None and len(prop.texture_set.textures) >= 3:
                            if not prop.texture_set.textures[2]:
                                prop.texture_set.textures[2] = b"textures\\characters\\male\\HeadHuman_sk.dds"
                n.translation.x = n.translation.y = n.translation.z = 0.0
                n.scale = 1.0
                n.rotation.set_identity()
                n.data.update_center_radius()
    with brain_nif_path.open("wb") as f:
        d_brain.write(f)
    print(f"  Wrote unskinned {dome_nif_path.name} ({dome_nif_path.stat().st_size:,} B) + {brain_nif_path.name} ({brain_nif_path.stat().st_size:,} B)")


def build_meshes():
    targets = {
        r"meshes\characters\_male\skeleton.nif",
        r"meshes\characters\head\mouthhuman.nif",
        r"meshes\creatures\smspinebreaker\skeleton.nif",
        r"meshes\creatures\smspinebreaker\nv_sm_bootsloin.nif",
        r"meshes\creatures\smspinebreaker\nv_sm_v2_1_base.nif",
        r"meshes\creatures\smspinebreaker\nv_sm_v1_1_base.nif",
        r"meshes\creatures\smspinebreaker\smspinebreakervault.nif",
        r"meshes\creatures\smspinebreaker\nv_lily.nif",
        r"meshes\creatures\protectron\skeleton.nif",
        r"meshes\creatures\protectron\protectron.nif",
        r"meshes\creatures\protectron\blowawaydome.nif",
        r"meshes\creatures\protectron\blowawaybrain.nif",
        r"meshes\creatures\protectron\cowboyhat.nif",
        *(race_armor.path(p) for p in race_armor.ARMOR),
    }
    raws = bsa_extract(MESHES_BSA, targets)
    assert len(raws) == len(targets), f"Missing BSA meshes: {targets - set(raws)}"
    hum_w = world_bones(raws[r"meshes\characters\_male\skeleton.nif"])
    sm_w = world_bones(raws[r"meshes\creatures\smspinebreaker\skeleton.nif"])
    pro_w = world_bones(raws[r"meshes\creatures\protectron\skeleton.nif"])

    for mode, slot in (("body", "Body"), ("L", "LeftHand"), ("R", "RightHand")):
        retarget_nif(raws[r"meshes\creatures\smspinebreaker\nv_sm_v2_1_base.nif"], sm_w, hum_w,
                     scale=0.76, mode=mode,
                     waist=raws[r"meshes\creatures\smspinebreaker\nv_sm_bootsloin.nif"] if mode == "body" else None,
                     out_path=MESH_OUT / f"SuperMutant{slot}.nif")
    retarget_nif(raws[r"meshes\creatures\smspinebreaker\nv_sm_v2_1_base.nif"], sm_w, hum_w,
                 scale=0.76, mode="head", out_path=MESH_OUT / "SuperMutantHead.nif",
                 head_pitch_deg=-18.0)
    retarget_nif(raws[r"meshes\creatures\smspinebreaker\nv_sm_v1_1_base.nif"], sm_w, hum_w,
                 scale=0.76, mode="head", out_path=MESH_OUT / "IronHead.nif",
                 head_pitch_deg=-18.0)
    for look,source in (('Vault','smspinebreakervault'),('Scout','nv_lily')):
        raw=raws[f'meshes\\creatures\\smspinebreaker\\{source}.nif']
        for mode,slot in zip(('body','head','L','R'),race_payload.SLOTS,strict=True):
            retarget_nif(raw,sm_w,hum_w,.76,mode,MESH_OUT/f'{look}{slot}.nif',head_pitch_deg=-18)
    for mode, slot in (("body", "Body"), ("L", "LeftHand"), ("R", "RightHand")):
        retarget_nif(raws[r"meshes\creatures\protectron\protectron.nif"], pro_w, hum_w,
                     scale=0.90, mode=mode, out_path=MESH_OUT / f"Protectron{slot}.nif")
    retarget_nif(raws[r"meshes\creatures\protectron\protectron.nif"], pro_w, hum_w,
                 scale=0.68, mode="head", out_path=MESH_OUT / "ProtectronHead.nif",
                 head_z_offset=2.5)
    write_protectron_head_parts(raws[r"meshes\creatures\protectron\blowawaydome.nif"],
                                raws[r"meshes\creatures\protectron\blowawaybrain.nif"],
                                pro_w, hum_w, scale=0.68, z_offset=2.5,
                                dome_nif_path=MESH_OUT / "ProtectronDome.nif",
                                brain_nif_path=MESH_OUT / "ProtectronBrain.nif")
    write_hidden_part_nif(raws[r"meshes\characters\head\mouthhuman.nif"], MESH_OUT / "EmptyPart.nif")
    race_looks.paint(OUT,bsa_extract,TTW/'Fallout - Textures.bsa',DATA/'LonesomeRoad - Main.bsa')
    race_looks.glow_meshes(OUT,NifFormat,bsa_extract,MESHES_BSA)
    race_looks.repaint(OUT,NifFormat)
    race_looks.portraits(OUT,NifFormat,raws[r"meshes\creatures\protectron\cowboyhat.nif"])
    race_armor.fitted(MESH_OUT,NifFormat,raws,sm_w,hum_w,retarget_nif)
    robot_cell.build(OUT, NifFormat, bsa_extract(MESHES_BSA,set(robot_cell.MODELS)))
    for script in (race_payload.LOOT, race_payload.INTERLOCK, race_payload.MCM_PAGE):
        dest = OUT/script
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes((ROOT/'native-scripts'/Path(*script.parts[2:])).read_bytes())


def build_records(blob):
    templates = {}
    for tag, fid, flags, pos, size, parents in records(blob, tops=(b"RACE",)):
        if fid in (0x00003B3E, 0x00000019, 0x42C2):
            templates[fid] = list(fields(body(blob, flags, pos, size)))
    assert 0x00003B3E in templates and 0x00000019 in templates

    presets = {}
    for tag, fid, flags, pos, size, parents in records(blob, tops=(b"NPC_",)):
        if tag!=b'NPC_':
            continue
        parts = list(fields(body(blob, flags, pos, size)))
        edid = dict(parts).get(b'EDID',b'').rstrip(b'\0')
        if edid.startswith(b'CGPresetCaucasian') and edid[-2:].isdigit():
            presets[edid[-3:-2]==b'F',int(edid[-2:])] = parts
    if len(presets) != 20 or len(templates) != 3:
        raise ValueError("Missing native race or chargen templates")

    # Leave TTW's hair records alone. Expose the originally NPC-only cuts
    # on these ghouls through local playable copies.
    cuts = {0x4518f:'Strays',0x4eee7:'Remnants',0x4eee6:'Side Part',
            0x4f76a:'Windswept',0x4f76b:'Thin Crown',0x4f76c:'Fallout'}
    hair_blob = b''
    hair_ids = [0x5dc7a,0x2bfdc,0x6fc1b,0x6fc19,0x298cd,0x72e39]
    for tag, fid, flags, pos, size, parents in records(blob, tops=(b'HAIR',)):
        if fid not in cuts:
            continue
        form = 0x10008d0+list(cuts).index(fid)
        hair_ids.append(form)
        parts = []
        for k,v in fields(body(blob, flags, pos, size)):
            if k==b'EDID':v = b'FCPlayer'+v
            if k==b'FULL':v = cuts[fid].encode()+b'\0'
            if k==b'DATA':v = bytes([v[0]|1])
            parts.append(sub(k.decode(),v))
        hair_blob += rec('HAIR',form,b''.join(parts))
    if len(hair_ids)!=12:
        raise ValueError('Missing ghoul hair')

    # The base ghoul ENAM includes EyeBrown, whose EyeBrown.dds is
    # absent from the TTW 3.4 archives. Keep both the picker and all
    # ten presets on the same five backed eyes.
    ghoul_eyes = (0x35E4F,0x4255,0x4252,0x4253,0x4256)
    paths = {'textures\\'+dict(fields(body(blob,flags,pos,size)))[b'ICON'].rstrip(b'\0').decode().lower()
             for tag,fid,flags,pos,size,_ in records(blob,tops=(b'EYES',))
             if tag==b'EYES' and fid in ghoul_eyes}
    if len(paths)!=5 or bsa_extract(DATA/'Fallout - Textures.bsa',paths).keys()!=paths:
        raise ValueError('Missing ghoul eye texture')

    sm_meshes = {
        b"characters\\head\\headhuman.nif": b"FilthyCasual\\Races\\SuperMutantHead.nif\0",
        b"characters\\head\\headfemale.nif": b"FilthyCasual\\Races\\SuperMutantHead.nif\0",
        b"characters\\_male\\upperbody.nif": b"FilthyCasual\\Races\\SuperMutantBody.nif\0",
        b"characters\\_male\\femaleupperbody.nif": b"FilthyCasual\\Races\\SuperMutantBody.nif\0",
        b"characters\\_male\\lefthand.nif": b"FilthyCasual\\Races\\SuperMutantLeftHand.nif\0",
        b"characters\\_male\\righthand.nif": b"FilthyCasual\\Races\\SuperMutantRightHand.nif\0",
        b"characters\\_male\\femalelefthand.nif": b"FilthyCasual\\Races\\SuperMutantLeftHand.nif\0",
        b"characters\\_male\\femalerighthand.nif": b"FilthyCasual\\Races\\SuperMutantRightHand.nif\0",
        b"characters\\head\\mouthhuman.nif": b"FilthyCasual\\Races\\EmptyPart.nif\0",
        b"characters\\head\\teethlowerhuman.nif": b"FilthyCasual\\Races\\EmptyPart.nif\0",
        b"characters\\head\\teethupperhuman.nif": b"FilthyCasual\\Races\\EmptyPart.nif\0",
        b"characters\\head\\tonguehuman.nif": b"FilthyCasual\\Races\\EmptyPart.nif\0",
        b"characters\\head\\eyelefthuman.nif": b"FilthyCasual\\Races\\EmptyPart.nif\0",
        b"characters\\head\\eyerighthuman.nif": b"FilthyCasual\\Races\\EmptyPart.nif\0",
        b"characters\\head\\eyelefthumanfemale.nif": b"FilthyCasual\\Races\\EmptyPart.nif\0",
        b"characters\\head\\eyerighthumanfemale.nif": b"FilthyCasual\\Races\\EmptyPart.nif\0",
    }
    pro_meshes = {k: v.replace(b"SuperMutant", b"Protectron") for k, v in sm_meshes.items()}
    pro_meshes[b"characters\\head\\mouthhuman.nif"] = b"FilthyCasual\\Races\\ProtectronDome.nif\0"
    pro_meshes[b"characters\\head\\teethupperhuman.nif"] = b"FilthyCasual\\Races\\ProtectronBrain.nif\0"

    specs = race_payload.LOOKS
    races_blob = b""
    for index, (look,name) in enumerate(specs):
      family = race_payload.FAMILIES[index]
      template = 0x19 if family else 0x3B3E
      mesh_map = (None,sm_meshes,pro_meshes)[family]
      suffix = 'Robot' if index==2 else look
      for child in (False, True):
        adult = 0x01000000 + race_payload.race_id(index)
        fid = adult + (16 if child else 0)
        out_fields = []
        for st, sv in templates[template]:
            if st in (b"ONAM", b"YNAM"):
                continue
            if st == b"EDID":
                sv = ("FCPlayable" + suffix + ("Child" if child else "")).encode() + b"\0"
            elif st == b"FULL":
                sv = (name + (" (Young)" if child else "")).encode() + b"\0"
            elif st == b"DESC":
                sv = TRAITS[3 if look in race_payload.NIGHTKIN else family][1].encode() + b"\0"
            elif st == b"DATA":
                data = bytearray(sv)
                if child:
                    data[16:36] = dict(templates[0x42C2])[b"DATA"][16:36]
                else:
                    struct.pack_into("<I", data, 32, 1)
                out_fields.append(sub("DATA", bytes(data)))
                out_fields.append(sub("ONAM" if child else "YNAM", struct.pack("<I", adult if child else adult+16)))
                continue
            # RaceSexMenu dereferences the eye list even with a fixed face.
            elif mesh_map and st == b"DNAM":
                sv = bytes(8)
            elif mesh_map and st == b"HNAM":
                sv = struct.pack("<II", 0x4518F, 0x4EEE7)  # excluded from the playable hair list
            elif mesh_map and st == b"ENAM":
                sv = struct.pack("<I", 0x4253)
            elif not mesh_map and st==b'HNAM':
                sv = struct.pack('<12I',*hair_ids)
            elif not mesh_map and st==b'ENAM':
                sv = struct.pack('<5I',*ghoul_eyes)
            elif (mesh_map or index) and st == b"MODT":
                continue  # old human model texture hashes
            elif st == b"MODL" and mesh_map:
                key = sv.rstrip(b"\0").lower()
                if key.endswith(b".egt") or key.endswith(b".egm"):
                    continue
                if key in mesh_map:
                    sv = mesh_map[key]
                    if sv.endswith((b'Head.nif\0',b'Body.nif\0',b'Hand.nif\0',b'Dome.nif\0')):
                        sv = sv.replace(specs[family][0].encode(),look.encode())
            elif st == b"ICON" and mesh_map:
                key = sv.rstrip(b"\0").lower()
                is_sm = family==1
                if key in (b"characters\\male\\headhuman.dds", b"characters\\female\\headhuman.dds"):
                    sv = (race_looks.portrait_map(look)+'.dds\0').encode()
                elif not is_sm and key == b"characters\\mouth\\mouthhuman.dds":
                    sv = ((race_looks.BOT if index==2 else race_looks.SKIN)+look+'Glass.dds\0').encode()
                elif not is_sm and key == b"characters\\mouth\\teethupperhuman.dds":
                    sv = (race_looks.MAPS[look][0]+'.dds\0').encode()
            elif index and not family and st in (b'MODL',b'ICON'):
                sv = race_looks.ghoul_part(st,sv,look)
            out_fields.append(sub(st.decode("ascii"), sv))
        races_blob += rec("RACE", fid, b"".join(out_fields))

    # Keep published proxy IDs stable. Native chargen uses ACBS flag 4.
    npc_blob = bytearray()
    proxy_count = 0
    proxy_ids = (0x820, 0x821, 0x822, 0x824, 0x825, 0x823, 0x826, 0x827)
    for female in (False,True):
        proxies = [(proxy+16*female, slot%4, slot>=4, slot%4==3, 1)
                   for slot,proxy in enumerate(proxy_ids)]
        proxies.extend((0x860+16*female+i-3,i,False,False,1) for i in range(3,len(specs)))
        for i,family in enumerate(race_payload.FAMILIES):
            if not family:
                base = 0x880+36*female+9*(i//3) if i<12 else 0x900+9*female
                proxies.extend((base+p-2,i,False,False,p) for p in range(2,11))
        for proxy,index,child,human,preset in proxies:
            template = presets[female,preset]
            suffix,name = ("Human", "Human") if human else specs[index]
            if not human and index==2:suffix = 'Robot'
            edid = "FCProxy" + suffix + ("Child" if child else "") + ("F" if female else "")
            if preset!=1:edid += str(preset)
            race = (0x42C2 if child else 0x19) if human else 0x01000000 + race_payload.race_id(index,child)
            changes = {
                b"EDID": edid.encode()+b"\0", b"FULL": name.encode()+b"\0",
                b"RNAM": struct.pack("<I", race),
                b"ACBS": struct.pack("<I", int(female) | (0 if child or human else 4)) + dict(template)[b"ACBS"][4:],
            }
            if not human:
                eye = ghoul_eyes[(preset-1)%len(ghoul_eyes)]
                changes[b"ENAM"] = struct.pack("<I", eye if not race_payload.FAMILIES[index] else 0x4253)
            parts = [sub(k.decode(), changes.get(k, v)) for k,v in template
                     if k != b"TPLT" and (human or k not in (b"HNAM", b"LNAM"))]
            npc_blob += rec("NPC_", 0x01000000 + proxy, b"".join(parts))
            proxy_count += 1

    spells, perks = build_traits()
    gear = {p.template for p in race_armor.ARMOR}
    outfits = {fid:list(fields(body(blob,flags,pos,size)))
               for tag,fid,flags,pos,size,parents in records(blob,tops=(b'ARMO',)) if fid in gear}
    armor = race_armor.items(outfits,rec,sub)
    count = 2*len(specs)+proxy_count+len(cuts)+2*len(TRAITS)+len(race_armor.ARMOR)+8
    # MCM lists items and shows their names. This one is never handed out.
    mcm_item = rec("MISC", 0x01000000+race_payload.MCM_ITEM,
                   sub("EDID", b"FCPlayableRacesMcm\0") + sub("OBND", bytes(12)) + sub("FULL", b"Playable Races\0")
                   + sub("DATA", struct.pack("<if", 0, 0)))
    hedr = sub("HEDR", struct.pack("<fII", 1.34, count, race_payload.MCM_ITEM+1))
    hedr += sub("CNAM", b"Filthy Casuals\0")
    hedr += sub("SNAM", b"Real Playable Ghoul, Super Mutant, and Protectron bodies rigged to VR Bip01\0")
    hedr += sub("MAST", b"FalloutNV.esm\0") + sub("DATA", bytes(8))

    OUT.mkdir(parents=True, exist_ok=True)
    esp = OUT / "FCPlayableRaces.esp"
    esp.write_bytes(rec("TES4", 0, hedr) + grp(b"HAIR",hair_blob) + grp(b"RACE", races_blob)
                    + grp(b"SPEL", spells) + grp(b"ARMO",armor) + grp(b"MISC",mcm_item) + grp(b"NPC_", npc_blob) + grp(b"PERK", perks))
    print(f"Built {esp} ({esp.stat().st_size:,} bytes) + real Super Mutant & Protectron Bip01 NIFs")


# Native non-levelable PERK -> ability SPEL. MGEF, magnitude, actor value.
TRAITS = (
    ("Glow Getter", "Radiation heals you. +1 Endurance, -1 Perception.",
     "rad_child", ((0x1515E, 1, 7), (0x32DE3, 1, 6))),
    ("FEV Muscle", "Immune to radiation. +2 Strength, -2 Intelligence.",
     "hypertrophy_accelerator", ((0x1515C, 2, 5), (0x32DE1, 2, 9))),
    ("Factory Armor", "Radiation immunity. -2 Charisma. Built-in armor grants 12 DT and 4 more every 10 levels, up to 28. No apparel. Use energy cells for repairs.",
     "nemean_sub_dermal_armor", ((0x1630EF, 12, 76), (0x32DDC, 2, 8))),
    ("Night Shift", "Immune to radiation. +10 Sneak, +1 Strength, -2 Intelligence.",
     "hypertrophy_accelerator", ((0x31D73, 10, 42), (0x1515C, 1, 5), (0x32DE1, 2, 9))),
)


def build_traits():
    spells, perks = bytearray(), bytearray()
    for index, (name, desc, icon, effects) in enumerate(TRAITS):
        spell_id = 0x01000840 + index
        base = b"FCRace" + name.replace(" ", "").encode()
        full = sub("FULL", name.encode()+b"\0")
        spell = sub("EDID", base+b"Ability\0") + full + sub("SPIT", struct.pack("<4I", 4, 0, 0, 0))
        for mgef, amount, actor_value in (*effects, (0x15179, 100, 20)):
            spell += sub("EFID", struct.pack("<I", mgef))
            spell += sub("EFIT", struct.pack("<5I", amount, 0, 0, 0, actor_value))
        if index == 2:
            # GetLevel >= threshold on PlayerRef. The extra plating belongs
            # to the native perk so switching bodies removes the entire bonus.
            for level in (10, 20, 30, 40):
                spell += sub("EFID", struct.pack("<I", 0x1630EF))
                spell += sub("EFIT", struct.pack("<5I", 4, 0, 0, 0, 76))
                spell += sub("CTDA", struct.pack("<If5I", 0x60, level, 80, 0, 0, 2, 0x14))
        spells += rec("SPEL", spell_id, spell)
        perk = sub("EDID", base+b"Perk\0") + full + sub("DESC", desc.encode()+b"\0")
        perk += sub("ICON", b"interface\\icons\\pipboyimages\\perks\\perk_"+icon.encode()+b".dds\0")
        perk += sub("DATA", bytes([0,0,1,0,0])) + sub("PRKE", bytes([1,0,0]))
        perk += sub("DATA", struct.pack("<I", spell_id)) + sub("PRKF", b"")
        perks += rec("PERK", 0x01000850 + index, perk)
    return spells, perks


def build():
    xml = race_buttons.MENU.lower()
    race_buttons.build(OUT, bsa_extract(TTW / "Fallout - Misc.bsa", {xml})[xml])
    build_meshes()
    with GAME.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as blob:
        build_records(blob)


if __name__ == "__main__":
    build()
