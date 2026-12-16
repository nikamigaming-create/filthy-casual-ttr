"""Measure repeatable caster-only darkening and illustrate its location in both eyes."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

mode, subject, review, *paths = sys.argv[1:]
row = ('Hand', 'Finger motion', 'Wall', 'Foliage','Beam in air').index(subject)
if review != '-':
    if subject == 'Beam in air' and not Path(review).exists():
        row = 0
        sheet = Image.new('RGB', (1200,235))
    else:
        sheet = Image.new('RGB', (1200, 5*235)) if row == 0 else Image.open(review).convert('RGB')
failed = []
for i, eye in enumerate(('left', 'right')):
    on, off, again, *dark = [np.asarray(Image.open(p).convert('RGB'), dtype=np.int16) for p in paths[i::2]]
    delta = np.minimum((off-on).mean(2), (off-again).mean(2))
    visible = (delta > 7) & (delta > 2 * abs((on-again).mean(2)))
    if dark:
        # Moving grass elsewhere in the image is unrelated to the flashlight.
        visible &= (off-dark[0]).mean(2) > 16
    # In the fixed near-floor view the rock is above the depicted palm.
    # Exclude foreground hand motion from the acceptance count.
    region = visible[:round(visible.shape[0]*.57)] if subject in ('Hand','Finger motion') else visible
    if subject == 'Beam in air':
        region = visible[:round(visible.shape[0]*.48)]
    print(f'{mode} {subject} {eye}: {region.sum()} repeatably changed pixels in the review region')
    if region.sum() < 32:
        failed.append(eye)
    if review != '-':
        overlay = on.astype(np.uint8)
        overlay[visible] = (255, 90, 20)
        for j, data in enumerate((on, off, overlay)):
            thumb = Image.fromarray(data.astype(np.uint8))
            thumb.thumbnail((200, 208))
            x, y = i*600 + j*200, row*235
            sheet.paste(thumb, (x, y+22))
            labels = ('off','on','difference') if subject == 'Beam in air' else ('on','omitted','difference')
            ImageDraw.Draw(sheet).text((x+2, y+3), f'{subject} {eye} {labels[j]}')
if review != '-':
    sheet.save(Path(review), quality=94)
if failed:
    raise SystemExit(f'{subject} has insufficient matched caster response in {", ".join(failed)}')
