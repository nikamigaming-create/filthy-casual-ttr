"""Balance daylight and interior lighting on the project's existing reader."""
import hashlib
import io
from pathlib import Path
import time

time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat as N

root = Path(__file__).resolve().parents[1]
mesh = Path('meshes/FilthyCasual/controls-book.nif')
original = root / 'build/controls-book' / mesh
trial = root / 'build/reader-paper' / mesh


def surfaces(data):
    return [s for s in data.get_global_iterator() if isinstance(s, N.NiTriShape)
            and s.name.startswith((b'FCBook_Page', b'FCBook_TurnFront', b'FCBook_TurnBack'))]


def encode(block, data):
    out = io.BytesIO()
    block.write(out, data)
    return out.getvalue()


def prepare(source, light, diffuse=1.0):
    if not (0 <= light <= .8 and .3 <= diffuse <= 1):
        raise ValueError('Reader lighting outside the trial range')
    data = N.Data()
    data.read(io.BytesIO(source))
    pages = surfaces(data)
    materials = {s.properties[0] for s in pages}
    shaders = {s.properties[1] for s in pages}
    geometry = {s.data for s in pages}
    if any(len(group)!=22 for group in (pages, materials, shaders, geometry)):
        raise ValueError('Review changed book pages')
    # Preserve the string table order and every unrelated block. PyFFI's
    # whole-file writer otherwise shuffles strings between interpreter runs.
    data._block_index_dct = {b:i for i,b in enumerate(data.blocks)}
    body = bytearray()
    pos = data.header.get_size(data)
    for index,(block,size) in enumerate(zip(data.blocks, list(data.header.block_size))):
        payload = source[pos:pos+size]
        if block in materials or block in shaders or block in geometry:
            if payload != encode(block,data):
                raise ValueError('Unexpected page block')
            if block in materials:
                color = block.emissive_color
                if (color.r,color.g,color.b)!=(0,0,0):
                    raise ValueError('Unexpected material')
                color.r = color.g = color.b = light
            # Bethesda omits diffuse from this NiMaterialProperty version.
            # Tint each page evenly and leave its original art untouched.
            elif diffuse != 1:
                if block in shaders:
                    block.shader_flags_2.sf_2_vertex_colors = 1
                else:
                    if block.has_vertex_colors:
                        raise ValueError('Unexpected vertex colors')
                    block.has_vertex_colors = True
                    block.vertex_colors.update_size()
                    for tint in block.vertex_colors:
                        tint.r = tint.g = tint.b = diffuse
                        tint.a = 1
            payload = encode(block,data)
            data.header.block_size[index] = len(payload)
        body.extend(payload)
        pos += size
    result = encode(data.header,data) + body + source[pos:]
    checked = N.Data()
    checked.read(io.BytesIO(result))
    def valid(shape):
        emission = shape.properties[0].emissive_color
        if any(abs(x-light)>1e-6 for x in (emission.r,emission.g,emission.b)):
            return False
        if diffuse == 1:
            return True
        colors = shape.data.vertex_colors
        return (shape.properties[1].shader_flags_2.sf_2_vertex_colors and
                len(colors)==shape.data.num_vertices and
                all(t.a==1 and all(abs(x-diffuse)<1e-6 for x in (t.r,t.g,t.b)) for t in colors))
    if len(surfaces(checked)) != 22 or any(not valid(s) for s in surfaces(checked)):
        raise ValueError('Reader verification failed')
    return bytes(result)


if __name__ == '__main__':
    source = original.read_bytes()
    if hashlib.sha256(source).hexdigest()!='d658be65ae263fbac021b1fa68ba57f97ac100b51d489dcaa6d195528bbdd175':
        raise ValueError('Review changed reader geometry before applying lighting')
    if prepare(source, 0) != source:
        raise ValueError('Non-lighting data changed')
    # Matched poses: median 78 indoors, 237/238 in daylight on the
    # 0-255 composed-eye samples. Retain ambient light and shadows.
    paper = prepare(source, .58, .50)
    trial.parent.mkdir(parents=True, exist_ok=True)
    trial.write_bytes(paper)
    print('22 reader surfaces', hashlib.sha256(paper).hexdigest())
