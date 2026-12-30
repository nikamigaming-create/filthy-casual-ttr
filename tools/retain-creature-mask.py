"""Keep native mask UVs on the animated dog meshes used by Cheyenne."""
import argparse
import io
import struct
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("repo", type=Path)
parser.add_argument("archive", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.repo / "pool-vr"))
from equipment_assets import BSA
from pyffi.formats.nif import NifFormat as N

path = "meshes/creatures/dog/dogskin.nif"
original = BSA(str(args.archive)).read(path)
stream = io.BytesIO(original)
model = N.Data()
model.read(stream)
masked = {shape.data for shape in model.blocks if isinstance(shape, N.NiTriBasedGeom)
          and shape.skin_instance and len(shape.data.uv_sets)
          and any(isinstance(p, N.NiAlphaProperty) and int(p.flags) & 512 for p in shape.properties)}
if not masked:
    raise ValueError("No animated, masked shapes in source")
stream.seek(0)
header = N.Header()
header.read(stream, data=model)
pos = stream.tell()
result = bytearray(original)
for block, size in zip(model.blocks, header.block_size, strict=True):
    if block in masked:
        # FNV NiGeometryData block starts with group ID, vertex count, keep flags.
        if struct.unpack_from("<HB", original, pos + 4) != (block.num_vertices, block.keep_flags):
            raise ValueError("Unexpected geometry layout")
        result[pos + 6] |= 8  # NiGeometryData::eKeep_UVCoords
    pos += size
verified = N.Data()
verified.read(io.BytesIO(result))
for before, after in zip(model.blocks, verified.blocks, strict=True):
    if before in masked and after.keep_flags != before.keep_flags | 8:
        raise ValueError("Mask retention failed")
dest = args.output / path
dest.parent.mkdir(parents=True, exist_ok=True)
if dest.exists() and dest.read_bytes() not in (original, result):
    raise ValueError(f"Existing mesh at {dest} differs from source")
dest.write_bytes(result)
print(f"{dest}: {sum(a != b for a,b in zip(original,result))} native keep flags changed")
