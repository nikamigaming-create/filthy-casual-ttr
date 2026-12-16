"""Check each eye after restoring the shadows; keep the evidence from the latest run."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

directory, subject, distance = sys.argv[1:]
result = {}
for eye in ("left", "right"):
    def read(stage):
        path = Path(directory) / f"{subject}-{stage}_{eye}.png"
        with Image.open(path) as image:
            return np.asarray(image.convert("RGB"), dtype=np.int16)

    first, off, restored = (read(stage) for stage in ("on", "off", "again"))
    decrease = np.minimum((off - first).mean(2), (off - restored).mean(2))
    count = int(np.count_nonzero(decrease > 7))
    if count < 32:
        raise SystemExit(f"{subject} {eye} showed only {count} repeatably darker pixels")
    result[eye] = count
    print(f"{subject} {eye}: shadow depth {distance} game units, {count} repeatably darker pixels")

report = {"subject": subject, "depth_game_units": float(distance), "repeatably_darker_pixels": result}
(Path(directory) / f"{subject}-result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")