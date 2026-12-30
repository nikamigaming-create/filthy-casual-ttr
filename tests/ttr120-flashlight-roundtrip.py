"""Compare matched lamp-on and lamp-off hand poses in both final eyes."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

phase, review, *paths = sys.argv[1:]
row = ('initial', 'raster', 'restored').index(phase)
labels = ('Wall on arrival', 'Turn to floor', 'Floor off', 'Wall off', 'Wall relit')
if review != '-':
    if row == 0:
        sheet = Image.new('RGB', (1500, 3 * 190))
    else:
        with Image.open(review) as image:
            sheet = image.convert('RGB')
for index, eye in enumerate(('left', 'right')):
    frames = []
    for column, path in enumerate(paths[index::2]):
        with Image.open(path) as image:
            rgb = image.convert('RGB')
        if review != '-':
            thumb = rgb.copy()
            thumb.thumbnail((150, 165))
            x, y = column * 300, row * 190
            sheet.paste(thumb, (x + index * 150, y + 20))
            ImageDraw.Draw(sheet).text((x + 2, y + 2), f'{phase} / {labels[column]}')
        # Exclude the arm and look at the same cave wall and floor in each state.
        frames.append(np.asarray(rgb.crop((round(rgb.width*.55), 0, rgb.width,
                                           round(rgb.height*.70))), dtype=np.int16))
    wall, floor, floor_off, wall_off, relit = frames
    masks = [(on - off).mean(axis=2) > 18 for on, off in
             ((wall, wall_off), (floor, floor_off), (relit, wall_off))]
    def overlap(a, b):
        return (a & b).sum() / max(1, (a | b).sum())
    areas = [m.mean() for m in masks]
    displaced, repeated = overlap(*masks[:2]), overlap(masks[0], masks[2])
    print(f'{eye}: wall/floor/relit ' + '/'.join(f'{a:.2%}' for a in areas) +
          f', wall-floor overlap {displaced:.2%}, relit overlap {repeated:.2%}', flush=True)
    if min(areas) < .01 or max(areas) > .55 or displaced > .35 or repeated < .55:
        raise SystemExit(f'{phase} {eye}: expected a localized, movable and repeatable beam')
if review != '-':
    sheet.save(Path(review), quality=93)
