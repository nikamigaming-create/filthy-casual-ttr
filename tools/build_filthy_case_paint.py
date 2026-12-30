import argparse
from io import BytesIO
from pathlib import Path
import struct
import sys

from PIL import Image

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo/'pool-vr'))
from equipment_assets import BSA

asset = 'textures/pipboy3000/pc/english/PipBoyArm01.dds'
parser = argparse.ArgumentParser(description="Build a small paint patch from an owned PC texture archive.")
parser.add_argument("--archive", required=True, type=Path)
parser.add_argument("--output", type=Path, default=None)
parser.add_argument("--local-dds", type=Path, help="Write a local game texture override instead of a C++ patch.")
parser.add_argument("--layout", choices=["pc", "xbox"], default="pc")
args = parser.parse_args()
asset = f"textures/pipboy3000/{args.layout}/english/PipBoyArm01.dds"
with_asset = BSA(args.archive)
atlas = with_asset.read(asset)
with_asset.f.close()
width,height = Image.open(BytesIO(atlas)).size
assert (width,height,atlas[84:88]) == (1024,1024,b'DXT1')

# The installed DATA print occupies texel rows 134 through 145. Keep the
# whole FILTHY word within that row and the panel between DATA and its edge.
letters = [
    ("111111","110000","110000","111110","110000","110000","110000"),
    ("111","010","010","010","010","010","111"),
    ("110000","110000","110000","110000","110000","110000","111111"),
    ("111111","001100","001100","001100","001100","001100","001100"),
    ("110011","110011","110011","111111","110011","110011","110011"),
    ("110011","110011","010010","001100","001100","001100","001100"),
]
rows=['0'.join(glyphs) for glyphs in zip(*letters)]
glyph=Image.new('L',(len(rows[0]),7))
glyph.putdata([255 if v=='1' else 0 for row in rows for v in row])
glyph=glyph.resize((40,12),Image.Resampling.BILINEAR)
mask=Image.new('L',(width,height))
mask.paste(glyph,(919,134))

def bc1_image(raw,w,h):
    header=bytearray(atlas[:128])
    struct.pack_into('<IIII',header,12,h,w,len(raw),0)
    struct.pack_into('<I',header,28,1)
    return Image.open(BytesIO(header+raw)).convert('RGB')

def stock_paint(stock):
    # Sample the middle of the existing DATA strokes. Slightly varying
    # coverage carries the case's original grain through the new lettering.
    swatches=[]
    for y in range(134,146):
        row=[stock.getpixel((x,y)) for x in range(880,912)]
        gold=[pixel for pixel in row if pixel[0]>=155 and pixel[0]-pixel[2]>80]
        assert gold
        swatches.append(sorted(gold)[len(gold)*3//5])
    paint=Image.new('RGB',(width,height))
    for y,rgb in enumerate(swatches,134):
        paint.paste(rgb,(919,y,959,y+1))
    return paint

def encode(im):
    stream=BytesIO()
    im.save(stream,format='DDS',pixel_format='DXT1')
    return stream.getvalue()[128:]

def fnv(data):
    value=14695981039346656037
    for byte in data:
        value=((value^byte)*1099511628211)&0xffffffffffffffff
    return value

offset=128
before=bytearray()
after=bytearray()
changes=[]
paint=stock_paint(bc1_image(atlas[128:128+width*height//2],width,height))
for level in range(struct.unpack_from('<I',atlas,28)[0]):
    w,h=max(1,width>>level),max(1,height>>level)
    bw,bh=(w+3)//4,(h+3)//4
    raw=atlas[offset:offset+bw*bh*8]
    offset+=len(raw)
    if level>4:continue
    alpha=mask.resize((w,h),Image.Resampling.BOX)
    box=alpha.getbbox()
    if not box:continue
    # Premultiply usage: shrink the complete upper-level composition so
    # coarse levels do not pull black colour from outside the stencil.
    if level==0:
        original=bc1_image(raw,w,h)
        composed=Image.composite(paint,original,alpha)
    blended=composed.resize((w,h),Image.Resampling.BOX)
    encoded=encode(blended)
    assert len(encoded)==len(raw)
    x0,y0,x1,y1=box
    for y in range(y0//4,(y1+3)//4):
        for x in range(x0//4,(x1+3)//4):
            i=(y*bw+x)*8
            old,new=raw[i:i+8],encoded[i:i+8]
            if old==new:continue
            changes.append((level,x,y,int.from_bytes(old,'little')^int.from_bytes(new,'little')))
            before.extend(old)
            after.extend(new)

if args.local_dds:
    # Keep the stock DDS header and every block outside the authored label.
    result = bytearray(atlas)
    for level, x, y, delta in changes:
        start = 128 + sum(((max(1, width >> n)+3)//4)*((max(1, height >> n)+3)//4)*8 for n in range(level))
        pos = start + (y*((max(1, width >> level)+3)//4)+x)*8
        struct.pack_into("<Q", result, pos, struct.unpack_from("<Q", result, pos)[0] ^ delta)
    args.local_dds.parent.mkdir(parents=True, exist_ok=True)
    args.local_dds.write_bytes(result)
    print(f"{args.layout}: {len(changes)} painted blocks, fingerprint {fnv(after):016x}")
    sys.exit(0)

suffix = "_xbox" if args.layout == "xbox" else ""
out = args.output or repo/f"eyebot/filthy_case_paint{suffix}_data.hpp"
namespace = "eyebot::filthy_case_paint" + ("::xbox" if args.layout == "xbox" else "")
rows='\n'.join(f'    {{{level}, {x}, {y}, 0x{delta:016x}ull}},' for level,x,y,delta in changes)
out.write_text(f"""#pragma once
#include <cstdint>

namespace {namespace} {{
// Sparse BC1 texture patch for the local stock Pip-Boy diffuse atlas.
// The hashes cover only the affected blocks, in table order.
struct Block {{ unsigned level, x, y; uint64_t delta; }};
inline constexpr uint64_t stockHash=0x{fnv(before):016x}ull, paintedHash=0x{fnv(after):016x}ull;
inline constexpr Block blocks[]{{
{rows}
}};
}}
""",encoding='utf-8')
print(f'Wrote {len(changes)} verified BC1 block edits to {out}')
