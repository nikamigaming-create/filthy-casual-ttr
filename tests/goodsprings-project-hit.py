"""Locate the measured world contact independently in each final simulator eye."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

root, camera = map(Path, sys.argv[1:])
samples = np.array([list(map(float, line.split()[1:])) for line in camera.read_text().splitlines()
                    if line.startswith("cam68 ")])
basis = samples[-1, :9].reshape(3, 3)
ordered = sorted(samples[:, 9:12], key=lambda pos: pos @ basis[:, 2])
assert 3 < np.linalg.norm(ordered[-1] - ordered[0]) < 6, "Distinct stationary stereo cameras required"
failed = []
for pose in ("forward", "ground", "near-ground", "raised"):
    sample = json.loads((root / f"{pose}.json").read_text(encoding="utf-8-sig"))
    shot = json.loads((root / f"{pose}-on.json").read_text(encoding="utf-8-sig"))
    assert sample["lamp"]["hit"], "No physical contact at this pose"
    for view, position in zip(shot["views"], (ordered[0], ordered[-1])):
        eye = view["eye"]
        def read(switch):
            return np.asarray(Image.open(root / f"{pose}-{switch}_{eye}.png").convert("RGB"),dtype=np.float32)
        diff = (read("on") - read("off")).mean(axis=2)
        h, w = diff.shape
        fov = {k:math.tan(math.radians(v)) for k,v in view["fovDeg"].items()}
        def pixel(point):
            depth, up, right = (np.asarray(point)-position) @ basis
            assert depth > 0
            return (round(w*(right/depth-fov["l"])/(fov["r"]-fov["l"])),
                    round(h*(fov["u"]-up/depth)/(fov["u"]-fov["d"])))
        lamp = sample["lamp"]
        collision = np.asarray(lamp["target"])
        origin = np.asarray(lamp["origin"])
        # A visible mesh can stop light before the simplified Havok shape does.
        light_depth = sample["shadowDistance"]
        nearer = 0 < light_depth < np.linalg.norm(collision-origin)-2
        contact = origin + light_depth*np.asarray(lamp["direction"]) if nearer else collision
        if nearer:
            print(f"{pose}: nearer shadow caster at {light_depth/69.99125:.2f} m, XYZ {contact.round(2)}")
        x,y = pixel(contact)
        wx,wy = pixel(sample["lens"])
        # A small patch tolerates collision/render mesh differences on the vehicles.
        region = diff[max(0,y-12):min(h,y+13),max(0,x-12):min(w,x+13)]
        lit = (region>3).mean() if region.size else 0
        print(f"{pose} {eye}: lens ({wx},{wy}), hit ({x},{y}), illuminated contact pixels {lit:.1%}")
        if pose=="ground":
            u=(read("unshadowed")-read("off")).mean(axis=2)
            for tag,point in (("caster",contact),("collision",collision)):
                px,py=pixel(point)
                print(f"{tag} {eye} target without shadows: {np.median(u[py-12:py+13,px-12:px+13]):.2f}")
        if lit < .15: failed.append(f"{pose}/{eye}")
if failed:
    sys.exit("No verified relighting at " + ", ".join(failed))
