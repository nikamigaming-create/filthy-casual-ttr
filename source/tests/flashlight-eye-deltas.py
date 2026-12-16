"""Reject frozen eye images and check relighting in a stationary cave view."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

directory = Path(sys.argv[1])
for eye in ("left", "right"):
    def read(stage):
        path = directory / f"flashlight-reach-{stage}_{eye}.png"
        return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)

    far = read("far")
    dark = read("dark")
    turned = read("head-turn")
    near = read("near-eye")
    brighter = (far - dark).mean(axis=2) > 5
    motion = np.abs(turned - near).mean(axis=2) > 5
    print(f"{eye} eye: {brighter.mean():.2%} brightened, {motion.mean():.2%} changed on head turn", flush=True)
    if brighter.mean() < .004 or motion.mean() < .01:
        raise SystemExit(f"{eye} eye did not demonstrate lighting and head movement")
