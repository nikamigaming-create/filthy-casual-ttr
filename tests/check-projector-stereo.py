"""Check composed eye pixels for the RC22 cave flashlight comparison."""

import json
from pathlib import Path
import subprocess
import sys

import numpy as np


def eye_frames(video, sample):
    midpoint = (sample["start"] + sample["end"]) / 2
    width, height = 800, 428
    pixels = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", str(midpoint), "-i", str(video),
        "-frames:v", "1", "-vf", f"scale={width}:{height}", "-pix_fmt", "rgb24",
        "-f", "rawvideo", "-",
    ])
    frame = np.frombuffer(pixels, dtype=np.uint8).reshape(height, width, 3)
    return np.split(frame.astype(np.int16), 2, axis=1)


def fraction_changed(before, after, brighten=False):
    difference = (after - before).mean(axis=2)
    return float(((difference if brighten else np.abs(difference)) > 5).mean())


def main():
    base = Path(sys.argv[1])
    result = json.loads(Path(f"{base}-checks.json").read_text(encoding="utf-8-sig"))
    samples = {stage["name"]: stage for stage in result["samples"]}
    video = Path(f"{base}.mp4")
    dark = eye_frames(video, samples["off"])
    turned = eye_frames(video, samples["off-after-turn"])
    lit = eye_frames(video, samples["straight"])
    control = result["case"].endswith("-control")
    measurements = {}
    for eye, before, after, light in zip(("left", "right"), dark, turned, lit):
        motion = fraction_changed(before, after)
        brightened = fraction_changed(before, light, brighten=True)
        measurements[eye] = {"worldChanged": motion, "brightened": brightened}
        print(f"{eye} eye: {motion:.2%} changed during the lamp-off head turn, {brightened:.2%} brightened")
    result["visual"] = measurements
    Path(f"{base}-checks.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if any(values["worldChanged"] < .01 for values in measurements.values()):
        raise SystemExit("Composed eye images did not move with the headset.")
    if not control and any(values["brightened"] < .004 for values in measurements.values()):
        raise SystemExit("Composed eye images did not show the wrist-directed light.")


if __name__ == "__main__":
    main()
