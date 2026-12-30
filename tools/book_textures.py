from io import BytesIO
import struct

from PIL import Image


def write_book_texture(image, path, size=1024):
    """Write opaque BC1 with the complete mip chain already compressed."""
    # Use a power-of-two texture and provide the full mip chain so D3DX
    # can load the compressed paper directly. UVs still define page geometry.
    if size < 4 or size & (size - 1):
        raise ValueError("BC1 texture size must be a power of two")
    base = image.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    levels = []
    header = None
    while size:
        bitmap = base if size == base.width else base.resize((size, size), Image.Resampling.LANCZOS)
        data = BytesIO()
        bitmap.save(data, format="DDS", pixel_format="DXT1")
        encoded = data.getvalue()
        assert encoded[84:88] == b"DXT1"
        if header is None:
            header = bytearray(encoded[:128])
        blocks = (size + 3) // 4
        assert len(encoded) - 128 == blocks * blocks * 8
        levels.append(encoded[128:])
        size //= 2

    # DDSD_MIPMAPCOUNT, DDSCAPS_MIPMAP and DDSCAPS_COMPLEX.
    flags = struct.unpack_from("<I", header, 8)[0]
    caps = struct.unpack_from("<I", header, 108)[0]
    struct.pack_into("<I", header, 8, flags | 0x20000)
    struct.pack_into("<I", header, 20, len(levels[0]))
    struct.pack_into("<I", header, 28, len(levels))
    struct.pack_into("<I", header, 108, caps | 0x400008)
    path.write_bytes(header + b"".join(levels))
