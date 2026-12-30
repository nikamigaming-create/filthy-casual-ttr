"""Render outputs/Filthy-Casuals-SuperMutant-Riding.mp4 — standalone 1.3h2 snippet."""
import math
import subprocess as sp
import tempfile
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "work/waste-qa/shots"
MUSIC = ROOT / "work/showcase-music/Blues-Jam-in-F.wav"
DEST = ROOT / "outputs/Filthy-Casuals-SuperMutant-Riding.mp4"
W, H, E, FPS = 1920, 1080, 960, 24
GOLD, CREAM, MINT, MUTED, BG, LINE_COL = "#ffbf59", "#ffedc9", "#a5d9ad", "#8eafa2", "#101f1e", "#4a6358"
RNG = np.random.default_rng(909)


def font(n, sz):
    return ImageFont.truetype("C:/Windows/Fonts/" + n, sz)


def draw_topo(im, cx, cy):
    d = ImageDraw.Draw(im)
    w, h = im.size
    for x in range(24, w, 32):
        for y in range(24, h, 32):
            d.point((x, y), "#3b564a")
    for r in range(36, 980, 22):
        pts = [
            (
                cx + (r + (0.04 * math.cos(th * 7 + r / 170) + 0.09 * math.cos(th * 3)) * r) * math.cos(th),
                cy + 0.72 * (r + (0.04 * math.cos(th * 7 + r / 170) + 0.09 * math.cos(th * 3)) * r) * math.sin(th),
            )
            for th in np.arange(0, 6.32, 0.02)
        ]
        d.line(pts, "#1a302c", 2)


def grain(im):
    a = np.asarray(im, dtype=np.int16) + RNG.normal(0, 2.4, (im.size[1], im.size[0], 1)).astype(np.int16)
    return np.clip(a, 0, 255).astype(np.uint8)[:, :, ::-1].copy()


def panel(idx, total, tag, w1, w2, l1, l2, l3):
    im = Image.new("RGB", (E, H), BG)
    draw_topo(im, 840, 185)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((72, 68, 162, 124), 8, fill=GOLD)
    d.text((117, 96), "FC", font=font("AGENCYB.TTF", 42), fill="#172621", anchor="mm")
    d.text((186, 82), "MASTER BLASTER  /  1.3h2", font=font("consolab.ttf", 27), fill=CREAM)
    d.text((886, 82), f"{idx:02d} / {total:02d}", font=font("consolab.ttf", 27), fill=MINT, anchor="rt")
    d.line((72, 156, 886, 156), LINE_COL, 2)
    d.text((72, 212), tag, font=font("consolab.ttf", 28), fill=GOLD)
    d.text((68, 286), w1, font=font("AGENCYB.TTF", 140), fill=CREAM)
    d.text((68, 426), w2, font=font("AGENCYB.TTF", 140), fill=GOLD)
    d.line((72, 620, 886, 620), LINE_COL, 2)
    d.text((72, 668), l1, font=font("FRAMDCN.TTF", 44), fill=CREAM)
    d.text((72, 740), l2, font=font("bahnschrift.ttf", 33), fill=MINT)
    d.text((72, 792), l3, font=font("bahnschrift.ttf", 33), fill=MINT)
    d.text((72, 938), "LIVE TTWVR 1.3h2  ·  RIGHT EYE CAPTURE", font=font("consolab.ttf", 22), fill=MUTED)
    return grain(im)


def races_card():
    im = Image.new("RGB", (W, H), BG)
    draw_topo(im, 1460, 260)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((46, 46, W - 46, H - 46), 18, outline=GOLD, width=3)
    d.text((960, 170), "NEW VR-SAFE PLAYABLE RACES", font=font("AGENCYB.TTF", 118), fill=CREAM, anchor="mm")
    d.text((960, 278), "FCPlayableRaces.esp   ·   STAGED IN FC CORE PLUS 1.3 & FC EVERYTHING 1.3", font=font("consolab.ttf", 28), fill=GOLD, anchor="mm")
    d.line((180, 340, W - 180, 340), LINE_COL, 3)
    cards = [
        ("WASTELAND GHOUL", "1.00x SCALE", "Native Bethesda ghoul skin & hands.", "Full Pip-Boy, archery & VR IK."),
        ("SUPER MUTANT (VR)", "1.28x TOWERING", "Weathered green FEV arms & hands.", "Tower over NPCs — full VR IK."),
        ("ROBCO AUTOMATON", "1.06x CHASSIS", "Weathered riveted steel robot arms.", "Full Pip-Boy, weapons & VR IK."),
    ]
    for i, (title, sc, b1, b2) in enumerate(cards):
        x0 = 110 + i * 580
        d.rounded_rectangle((x0, 410, x0 + 540, 840), 14, fill="#162826", outline=GOLD, width=2)
        d.text((x0 + 270, 480), title, font=font("AGENCYB.TTF", 56), fill=GOLD, anchor="mm")
        d.text((x0 + 270, 550), sc, font=font("consolab.ttf", 30), fill=CREAM, anchor="mm")
        d.line((x0 + 40, 595, x0 + 500, 595), LINE_COL, 2)
        d.text((x0 + 270, 670), b1, font=font("bahnschrift.ttf", 28), fill=MINT, anchor="mm")
        d.text((x0 + 270, 725), b2, font=font("bahnschrift.ttf", 28), fill=MINT, anchor="mm")
    d.text((960, 945), "SELECT AT NEW GAME OR VIA  showracemenu  ANYTIME", font=font("consolab.ttf", 28), fill=CREAM, anchor="mm")
    return grain(im)


def fit_right(frame):
    canvas = np.full((H, E, 3), (20, 24, 16), dtype=np.uint8)
    fh, fw = frame.shape[:2]
    scale = min((E - 32) / fw, (H - 32) / fh)
    nw, nh = int(round(fw * scale)), int(round(fh * scale))
    res = cv.resize(frame, (nw, nh), interpolation=cv.INTER_AREA if scale < 1 else cv.INTER_LINEAR)
    x0, y0 = (E - nw) // 2, (H - nh) // 2
    canvas[y0 : y0 + nh, x0 : x0 + nw] = res
    cv.rectangle(canvas, (x0 - 2, y0 - 2), (x0 + nw + 1, y0 + nh + 1), (89, 191, 255), 2)
    return canvas


def read_frames(p, dur):
    cap = cv.VideoCapture(str(p))
    assert cap.isOpened(), f"Missing {p}"
    rate = cap.get(cv.CAP_PROP_FPS) or 24.0
    n = int(round(dur * FPS))
    last = None
    for j in range(n):
        target = int(round(j * rate / FPS))
        while int(cap.get(cv.CAP_PROP_POS_FRAMES)) < target:
            if not cap.grab():
                break
        ok, f = cap.read()
        if ok:
            last = f
        yield last
    cap.release()


def main():
    with tempfile.TemporaryDirectory() as td:
        vtmp = Path(td) / "v.mp4"
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-an", "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "17", "-pix_fmt", "yuv420p", str(vtmp),
        ]
        total_f = 0
        with sp.Popen(cmd, stdin=sp.PIPE) as enc:
            def emit(bgr):
                nonlocal total_f
                enc.stdin.write(np.ascontiguousarray(bgr).data)
                total_f += 1

            p1 = panel(1, 3, "01   WILD  HOSTILE  MOUNT", "BEHEMOTH", "AMBUSH",
                       "Sneak behind wild Super Mutants.", "Survive the 7-9s bucking challenge —", "when you dismount, they battle you.")
            for f in read_frames(SHOTS / "FC-RideLookBehemoth.mp4", 3.0):
                emit(np.hstack([p1, fit_right(f)]))

            p2 = panel(2, 3, "02   COMPANION  CARRY", "MASTER", "BLASTER",
                       "Recruited Fawkes, Lily or Marcus.", "Zero sneak, zero bucking — hop right", "onto their shoulders and ride high.")
            for f in read_frames(SHOTS / "FC-RideLookCompanionMutant.mp4", 2.5):
                emit(np.hstack([p2, fit_right(f)]))
            for f in read_frames(SHOTS / "FC-RideCompanionMutant.mp4", 9.5):
                emit(np.hstack([p2, fit_right(f)]))

            rc = races_card()
            for i in range(int(5.0 * FPS)):
                fade = min(1.0, (int(5.0 * FPS) - 1 - i) / 14.0)
                emit((rc.astype(np.float32) * fade).astype(np.uint8))

            enc.stdin.close()
            if enc.wait() != 0:
                raise RuntimeError("NVENC encode failed")

        dur = total_f / FPS
        sp.run([
            "ffmpeg", "-v", "error", "-y", "-i", str(vtmp), "-ss", "14", "-i", str(MUSIC),
            "-filter_complex", f"[1:a]atrim=0:{dur:.3f},loudnorm=I=-18:TP=-2,afade=t=in:d=0.6,afade=t=out:st={dur - 1.5:.3f}:d=1.5[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(DEST),
        ], check=True)
        print(f"DONE: {DEST} ({DEST.stat().st_size:,} bytes, {dur:.1f}s)")


if __name__ == "__main__":
    main()
