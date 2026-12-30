"""Inspect a projected grass shadow using the local TTW mesh and diffuse alpha."""
import argparse
import io
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

time.clock = time.perf_counter  # PyFFI on Python 3.11.
from pyffi.formats.nif import NifFormat

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vehicle-vr'))
from owned_assets import read_asset


def sample(alpha, uv, wrap):
    height, width = alpha.shape
    x, y = uv * np.array([[width], [height]]) - .5
    left, top = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - left, y - top
    mode = 'wrap' if wrap else 'clip'
    def tap(dx, dy):
        return alpha.flat[np.ravel_multi_index((top + dy, left + dx), alpha.shape, mode=mode)]
    return ((1-fy) * ((1-fx)*tap(0, 0) + fx*tap(1, 0)) +
            fy * ((1-fx)*tap(0, 1) + fx*tap(1, 1)))


def project(geometry, alpha, reference, wind):
    data = geometry.data
    xyz = np.array([(p.x, p.y, p.z) for p in data.vertices])
    uv = np.array([(p.u, p.v) for p in data.uv_sets[0]])
    weights = np.array([c.a for c in data.vertex_colors])
    xyz[:, 0] += wind * weights**2
    # A flat receiver behind the clump, observed perpendicular to the receiver.
    screen = np.stack((360 + 4*(xyz[:, 0] + .21*xyz[:, 1]),
                       465 - 4*(xyz[:, 2] + .12*xyz[:, 1])), axis=1)
    masks = np.zeros((2, 512, 760), dtype=bool)
    for tri in data.get_triangles():
        pos = screen[list(tri)]
        basis = (pos[1:] - pos[0]).T
        if abs(np.linalg.det(basis)) < 1e-6:
            continue
        x0, y0 = np.maximum(np.floor(pos.min(axis=0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(pos.max(axis=0)).astype(int), [760, 512])
        if x0 >= x1 or y0 >= y1:
            continue
        y, x = np.mgrid[y0:y1, x0:x1]
        bary = np.linalg.inv(basis) @ (np.stack((x.ravel()+.5, y.ravel()+.5))-pos[0,:,None])
        a, b = bary
        inside = (a >= 0) & (b >= 0) & (a+b <= 1)
        coords = uv[list(tri)].T @ np.stack((1-a-b, a, b))
        for i, wrap in enumerate((True, False)):
            cast = inside & (sample(alpha, coords, wrap) >= reference+.5)
            masks[i, y0:y1, x0:x1] |= cast.reshape(x.shape)
    return masks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game_data', type=Path)
    parser.add_argument('picture', type=Path)
    args = parser.parse_args()
    n = NifFormat.Data()
    n.read(io.BytesIO(read_asset(args.game_data, 'meshes/landscape/grass/grasswasteland02.nif')))
    g = next(b for b in n.blocks if isinstance(b, NifFormat.NiGeometry))
    texture = next(b.file_name.decode() for b in n.blocks if isinstance(b, NifFormat.TallGrassShaderProperty))
    cutoff = next(b.threshold for b in n.blocks if isinstance(b, NifFormat.NiAlphaProperty))
    alpha = np.asarray(Image.open(io.BytesIO(read_asset(args.game_data, texture))).convert('RGBA'))[:, :, 3]
    font = ImageFont.truetype('segoeui.ttf', 20)
    sheet = Image.new('RGB', (1280, 530), '#fafafa')
    draw = ImageDraw.Draw(sheet)
    draw.text((18, 8), 'Wasteland grass 02   /   flashlight shadow-mask detail', font=font, fill='#222222')
    for row, wind in enumerate((-22., 22.)):
        before, after = project(g, alpha, cutoff, wind)
        yy, xx = np.where(before & ~after)
        tip = yy < 135
        assert tip.any() and after.sum() > 1000
        assert not np.any(after & ~before) or np.count_nonzero(after & ~before) < .01 * after.sum()
        # Use the same crop in both columns, centered on the highest stray tip.
        top = np.argmin(yy)
        cx, cy = xx[top], yy[top]
        print(f'wind {wind:+g}: {tip.sum()} unwanted tip pixels, {after.sum()} retained grass shadow pixels')
        y = 52 + row*236
        draw.text((18,y),'Full shadow before fix',font=font,fill='#222222')
        overview = Image.fromarray(np.where(before,42,229).astype(np.uint8)).convert('RGB')
        ImageDraw.Draw(overview).rectangle((cx-88,cy-15,cx+88,cy+60),outline='#ac4219',width=4)
        sheet.paste(overview.resize((275,198),Image.Resampling.LANCZOS),(18,y+30))
        for col, mask in enumerate((before, after)):
            x = col*486 + 310
            draw.text((x,y), ('Before / wrap' if col == 0 else 'After / clamp') +
                      ('   ·   sway left' if row == 0 else '   ·   sway right'), font=font, fill='#222222')
            img = Image.fromarray(np.where(mask, 42, 229).astype(np.uint8))
            crop = img.crop((cx-88, cy-15, cx+88, cy+60)).resize((464,198), Image.Resampling.NEAREST)
            sheet.paste(crop, (x,y+30))
    args.picture.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.picture)


if __name__ == '__main__':
    main()
