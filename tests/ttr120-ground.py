"""Compare the lit ground with opaque casters on, omitted and restored."""
import sys
import numpy as np
from PIL import Image, ImageDraw

output, *paths = sys.argv[1:]
sheet = Image.new("RGB", (1080, 556))
for eye in range(2):
    on, omitted, again, dark = [
        np.asarray(Image.open(p).convert("RGB"), dtype=np.int16) for p in paths[eye::2]
    ]
    lit = (omitted-dark).mean(2) > 20
    ys, xs = np.where(lit)
    if len(xs) < 200:
        raise SystemExit(f"Too few lit ground pixels in eye {eye}")
    delta = np.minimum((omitted-on).mean(2), (omitted-again).mean(2))
    change = (delta > 7) & (delta > 2*abs((on-again).mean(2))) & lit
    print(f"Ground eye {eye}: {change.sum()} repeatably shadowed of {lit.sum()} lit pixels")
    bounds = (max(0, xs.min()-8), max(0, ys.min()-8), xs.max()+9, ys.max()+9)
    overlay = on.copy()
    overlay[change] = (255,90,20)
    for col, (label, pixels) in enumerate(zip(("normal", "opaque omitted", "difference"), (on,omitted,overlay))):
        crop = Image.fromarray(pixels.astype(np.uint8)).crop(bounds)
        crop.thumbnail((360,254))
        sheet.paste(crop,(360*col,278*eye+22))
        ImageDraw.Draw(sheet).text((360*col,278*eye+2), f"{('Left','Right')[eye]} ground: {label}")
if output != "-":
    sheet.save(output, quality=96)
