"""Build outputs/Filthy-Casuals-Complete-Showcase.mp4 — Everything in Filthy Casuals in a Nutshell."""
import math
import subprocess as sp
import tempfile
import wave
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
MUSIC = ROOT / "work/showcase-music/Blues-Jam-in-F.wav"
DEST = OUT / "Filthy-Casuals-Complete-Showcase.mp4"

W, H, E = 1920, 1080, 960
FPS = 24
SR = 48000
SPF = SR // FPS

GOLD = "#ffbf59"
CREAM = "#ffedc9"
MINT = "#a5d9ad"
MUTED = "#8eafa2"
BG = "#101f1e"
LINE_COL = "#4a6358"

RNG = np.random.default_rng(1337)

CHAPTERS = [
    (
        "01   PIP-BOY  &  MANUAL",
        "BUILT FOR", "SEATED VR",
        "Native 4th FILTHY Pip-Boy tab.",
        "Kupo's Controls physical VR book,",
        "full settings & world controls.",
        [("FC-Settings-Live.mp4", 0.5, 4.5), ("FC-Book-Live.mp4", 0.5, 4.5)],
    ),
    (
        "02   HANDS  &  PROFILES",
        "FINGERS &", "BINDINGS",
        "Articulated finger tracking.",
        "Grip pressure, seated height,",
        "walking pace & controller slots.",
        [("FC-SteadyHands-Live.mp4", 0.5, 5.0), ("FC-Layouts-Live.mp4", 12.0, 4.5)],
    ),
    (
        "03   WRIST  LAMP",
        "WRIST", "FLASHLIGHT",
        "Point your wrist anywhere.",
        "Live color, brightness, beam width,",
        "reach & ray-traced head shadow.",
        [("FC-Light-Live.mp4", 1.0, 5.5), ("FC-BeamColor-Live.mp4", 3.5, 4.0)],
    ),
    (
        "04   INVENTORY  &  STOW",
        "WHEELS &", "HOLSTERS",
        "3-page Weapon & Aid wheels.",
        "8 saved body holsters, hover",
        "previews & auto mouth use.",
        [("FC-Wheels-Live.mp4", 0.5, 5.5), ("FC-Gear-Live.mp4", 0.5, 4.0)],
    ),
    (
        "05   RELOAD  HELPERS",
        "TUTORIALS &", "AUTO RELOAD",
        "Manual guides or automatic refill.",
        "Visual step-by-step reload helpers,",
        "or switch to Automatic anytime.",
        [("FC-ReloadModes-Live.mp4", 0.5, 5.5), ("FC-SteadyAuto-Live.mp4", 1.5, 4.5)],
    ),
    (
        "06   EXPLOSIVE  HANDS",
        "HEAVY", "THROWS",
        "Pick up live ordnance by hand.",
        "Grab loose mini nukes & missiles",
        "and hurl them downrange.",
        [("FC-Heavy-Throws.mp4", 3.0, 7.5)],
    ),
    (
        "07   ARCHERY  /  TTWVR 1.3h2",
        "TRACKED", "BOW DRAW",
        "Rock-solid two-hand archery.",
        "Toggleable aim arc (Y), fire & EMP",
        "arrows, FO3 & FNV world caches.",
        [("Filthy-Casuals-Archery.mp4", 3.5, 5.5), ("Filthy-Casuals-Archery.mp4", 26.5, 4.0)],
    ),
    (
        "08   ARCHERY  /  TTWVR 1.3h2",
        "PISTOL", "CROSSBOWS",
        "Smooth one-hand aim, two-hand load.",
        "Weathered Mojave firing range,",
        "moving targets & 52 traders.",
        [("Filthy-Casuals-Archery.mp4", 14.0, 4.5), ("Filthy-Casuals-Archery.mp4", 41.5, 5.0)],
    ),
    (
        "09   FO3  &  FNV  TABLES",
        "POOL &", "SNOOKER",
        "Eight-ball, Nine-ball & Six Reds.",
        "Pool VATS, weathered chalkboard,",
        "Sunny Smiles & all FO3/FNV tables.",
        [("FC-Sunny-Break-Live.mp4", 1.0, 4.5), ("FC-Match-Live.mp4", 12.0, 5.0), ("FC-SixRed-Live.mp4", 1.0, 3.5)],
    ),
    (
        "10   SALOON  NINE  ADD-ON",
        "EZ-PZ", "ROBOT",
        "Bender-style Easy Pete robot.",
        "Custom weathered shell, expressive",
        "eyes, voice & Saloon Nine matches.",
        [("Bender-EZ-PZ-Robot.mp4", 7.0, 10.0)],
    ),
    (
        "11   SETTLEMENTS  &  VAULTS",
        "OUTPOSTS", "& VAULTS",
        "Build camps, vaults & bungalows.",
        "Assign settler jobs or flip Sandbox",
        "Override for instant free building.",
        [("FC-Build-Live.mp4", 1.0, 4.5), ("FC-Watchpost-Live.mp4", 1.0, 4.5), ("FC-Private-House.mp4", 4.0, 4.5)],
    ),
    (
        "12   FIELD  CONTROLLER",
        "TROOP", "COMMAND",
        "Lead your own wasteland squad.",
        "Issue radio orders, place markers",
        "& unify guards with Base Override.",
        [("FC-SteadyOrders-Live.mp4", 2.0, 8.0)],
    ),
    (
        "13   ROBCO  OPTICS",
        "EYEBOT", "DRONE",
        "Launch straight from your wrist.",
        "Fly, park, record & replay your",
        "own takes on an aged RobCo CRT.",
        [("FC-Wrist-Live.mp4", 8.0, 6.5), ("FC-SteadyReplay-Live.mp4", 1.0, 4.0)],
    ),
    (
        "14   ORGANIC  ASSEMBLY  /  1.3h2",
        "GIDDYUP", "BUTTERCUP",
        "Weathered mechanical mount.",
        "Scavenge 4 parts across FO3 & FNV",
        "to assemble — or call in Sandbox.",
        [("../scratch/buttercup_13h2_clip.mp4", 0.0, 9.2)],
    ),
    (
        "15   WASTELAND  MOUNTS",
        "CREATURE", "RIDING",
        "Grip the withers with both hands.",
        "Ride Bighorners, Brahmin, Yao Guai,",
        "Radscorpions — even Deathclaws.",
        [("FC-RideBighorner-Live.mp4", 1.0, 3.5), ("FC-RideYao-Live.mp4", 1.0, 3.5), ("FC-RideScorpion-Live.mp4", 1.0, 3.5), ("FC-RideDeathclaw-Live.mp4", 1.0, 3.5)],
    ),
    (
        "16   MOTOR  POOL  &  CREW",
        "CARS, CREW", "& RADIO",
        "Wheel or stick, companions onboard.",
        "Saved driver seats, shattering glass,",
        "ED-E escort & live wasteland radio.",
        [("FC-Seat-Live.mp4", 1.0, 3.0), ("FC-Jeep-Live.mp4", 0.5, 3.5), ("FC-SteadyGlass-Live.mp4", 8.0, 3.5), ("FC-Road-Crew.mp4", 10.0, 4.0), ("FC-Radio-Live.mp4", 1.0, 3.5)],
    ),
    (
        "17   AIR  SUPPORT",
        "VERTIBIRD", "FLIGHT",
        "Own the skies over the wasteland.",
        "Collective & cyclic hand controls",
        "with a live green nose camera.",
        [("FC-Flight-Live.mp4", 0.5, 9.0)],
    ),
]


def font(name, sz):
    return ImageFont.truetype("C:/Windows/Fonts/" + name, sz)


def draw_topo(im, cx, cy):
    d = ImageDraw.Draw(im)
    w, h = im.size
    for x in range(24, w, 32):
        for y in range(24, h, 32):
            d.point((x, y), "#3b564a")
    for r in range(36, 980, 22):
        pts = []
        for th in np.arange(0, 6.32, 0.02):
            rad = r + (0.04 * math.cos(th * 7 + r / 170) + 0.09 * math.cos(th * 3)) * r
            pts.append((cx + rad * math.cos(th), cy + 0.72 * rad * math.sin(th)))
        d.line(pts, "#1a302c", 2)


def add_grain(im):
    arr = np.asarray(im, dtype=np.int16)
    arr += RNG.normal(0, 2.4, (arr.shape[0], arr.shape[1], 1)).astype(np.int16)
    return np.clip(arr, 0, 255).astype(np.uint8)[:, :, ::-1].copy()


def title_card(intro=True):
    im = Image.new("RGB", (W, H), BG)
    draw_topo(im, 1460 if intro else 460, 260 if intro else 760)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((46, 46, W - 46, H - 46), 18, outline=GOLD, width=3)
    for x in (74, W - 74):
        for y in (74, H - 74):
            d.line((x - 10, y, x + 10, y), MUTED, 2)
            d.line((x, y - 10, x, y + 10), MUTED, 2)
    if intro:
        d.rounded_rectangle((870, 140, 1050, 212), 10, fill=GOLD)
        d.text((960, 176), "FC  1.3", font=font("AGENCYB.TTF", 50), fill="#172621", anchor="mm")
        d.text((960, 340), "FILTHY CASUALS", font=font("AGENCYB.TTF", 178), fill=CREAM, anchor="mm")
        d.text((960, 488), "EVERYTHING IN A NUTSHELL", font=font("AGENCYB.TTF", 76), fill=GOLD, anchor="mm")
        d.line((260, 566, W - 260, 566), LINE_COL, 3)
        d.text((960, 648), "FALLOUT 3  &  FALLOUT: NEW VEGAS  ·  TALE OF TWO REALITIES 1.3h2", font=font("consolab.ttf", 32), fill=MINT, anchor="mm")
        d.text((960, 740), "SEATED VR  ·  FINGERS  ·  WRIST LIGHT  ·  WHEELS & HOLSTERS  ·  RELOAD HELPERS  ·  ARCHERY  ·  POOL  ·  EZ-PZ", font=font("bahnschrift.ttf", 25), fill=CREAM, anchor="mm")
        d.text((960, 792), "OUTPOSTS & VAULTS  ·  TROOPS  ·  EYEBOT  ·  BUTTERCUP  ·  CREATURE MOUNTS  ·  CARS, CREW & RADIO  ·  VERTIBIRDS", font=font("bahnschrift.ttf", 25), fill=CREAM, anchor="mm")
        d.text((960, 932), "ALL 17 SYSTEMS   ·   ORGANIC PROGRESSION  OR  SANDBOX OVERRIDE", font=font("consolab.ttf", 28), fill=GOLD, anchor="mm")
    else:
        d.text((960, 290), "PLAY IT YOUR WAY", font=font("AGENCYB.TTF", 150), fill=CREAM, anchor="mm")
        d.text((960, 430), "ORGANIC PLAY  OR  SANDBOX OVERRIDE", font=font("AGENCYB.TTF", 72), fill=GOLD, anchor="mm")
        d.line((280, 514, W - 280, 514), LINE_COL, 3)
        d.text((960, 606), "Earn parts, plans & gear across both wastelands —", font=font("bahnschrift.ttf", 38), fill=MINT, anchor="mm")
        d.text((960, 662), "or flip Sandbox Override in FILTHY / WORLD anytime.", font=font("bahnschrift.ttf", 38), fill=MINT, anchor="mm")
        d.text((960, 828), "FILTHY CASUALS   ·   TALE OF TWO REALITIES 1.3h2", font=font("consolab.ttf", 32), fill=CREAM, anchor="mm")
        d.text((960, 906), "A MOD BY  astr0n1c", font=font("ROCKB.TTF", 46), fill=GOLD, anchor="mm")
    return add_grain(im)


def left_panel(idx):
    im = Image.new("RGB", (E, H), BG)
    draw_topo(im, 840, 185)
    d = ImageDraw.Draw(im)
    for x in (36, E - 36):
        for y in (38, H - 38):
            d.line((x - 8, y, x + 8, y), MUTED, 2)
            d.line((x, y - 8, x, y + 8), MUTED, 2)
    d.rounded_rectangle((72, 68, 162, 124), 8, fill=GOLD)
    d.text((117, 96), "FC", font=font("AGENCYB.TTF", 42), fill="#172621", anchor="mm")
    d.text((186, 82), "FILTHY CASUALS  /  IN A NUTSHELL", font=font("consolab.ttf", 27), fill=CREAM)
    d.text((886, 82), f"{idx + 1:02d} / {len(CHAPTERS):02d}", font=font("consolab.ttf", 27), fill=MINT, anchor="rt")
    d.line((72, 156, 886, 156), LINE_COL, 2)

    tag, w1, w2, l1, l2, l3, _ = CHAPTERS[idx]
    d.text((72, 212), tag, font=font("consolab.ttf", 28), fill=GOLD)
    d.text((68, 286), w1, font=font("AGENCYB.TTF", 148), fill=CREAM)
    d.text((68, 434), w2, font=font("AGENCYB.TTF", 148), fill=GOLD)
    d.line((72, 626, 886, 626), LINE_COL, 2)

    d.text((72, 672), l1, font=font("FRAMDCN.TTF", 44), fill=CREAM)
    d.text((72, 744), l2, font=font("bahnschrift.ttf", 33), fill=MINT)
    d.text((72, 796), l3, font=font("bahnschrift.ttf", 33), fill=MINT)

    # Progress bar along the bottom
    bar_x0, bar_x1, bar_y = 72, 886, 982
    d.rounded_rectangle((bar_x0, bar_y, bar_x1, bar_y + 12), 6, fill="#1d3430")
    fill_x = bar_x0 + int((bar_x1 - bar_x0) * (idx + 1) / len(CHAPTERS))
    d.rounded_rectangle((bar_x0, bar_y, fill_x, bar_y + 12), 6, fill=GOLD)
    d.text((72, 938), "FALLOUT 3  &  NEW VEGAS  ·  TTWVR 1.3h2", font=font("consolab.ttf", 22), fill=MUTED)
    return add_grain(im)


# Pure right-eye crop boxes (x0, y0, x1, y1) for sources that have baked-in editorial sidebars/frames
SOURCE_CROPS = {
    "FC-Heavy-Throws.mp4": (960, 0, 1920, 1080),
    "Filthy-Casuals-Archery.mp4": (0, 0, 1032, 1104),
    "FC-Road-Crew.mp4": (24, 164, 1056, 1254),
}


def fit_right(frame, fname=""):
    """Aspect-preserving fit into the 960x1080 right viewport with a subtle gold frame."""
    if fname in SOURCE_CROPS:
        x0, y0, x1, y1 = SOURCE_CROPS[fname]
        frame = frame[y0:y1, x0:x1]
    canvas = np.full((H, E, 3), (20, 24, 16), dtype=np.uint8)
    fh, fw = frame.shape[:2]
    pad = 16
    max_w, max_h = E - 2 * pad, H - 2 * pad
    scale = min(max_w / fw, max_h / fh)
    nw, nh = int(round(fw * scale)), int(round(fh * scale))
    resized = cv.resize(frame, (nw, nh), interpolation=cv.INTER_AREA if scale < 1 else cv.INTER_LINEAR)
    x0 = (E - nw) // 2
    y0 = (H - nh) // 2
    canvas[y0:y0 + nh, x0:x0 + nw] = resized
    cv.rectangle(canvas, (x0 - 2, y0 - 2), (x0 + nw + 1, y0 + nh + 1), (89, 191, 255), 2)
    return canvas


def extract_audio_segment(src_path, start_s, dur_s):
    n_samples = round(dur_s * SR)
    probe = sp.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(src_path)]
    ).strip()
    if not probe:
        return np.zeros((n_samples, 2), dtype=np.float32)
    raw = sp.check_output(
        ["ffmpeg", "-v", "error", "-ss", f"{start_s:.3f}", "-t", f"{dur_s:.3f}", "-i", str(src_path),
         "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"]
    )
    arr = np.frombuffer(raw, "<i2").reshape(-1, 2).astype(np.float32)
    if len(arr) < n_samples:
        arr = np.vstack([arr, np.zeros((n_samples - len(arr), 2), dtype=np.float32)])
    else:
        arr = arr[:n_samples]
    peak = float(np.max(np.abs(arr)))
    if peak > 30:
        rms = float(np.sqrt(np.mean(arr * arr)))
        gain = min(12.0, 20000.0 / peak, 3200.0 / max(1.0, rms))
        arr *= gain
    fade = min(len(arr) // 4, int(0.08 * SR))
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
        arr[:fade] *= ramp
        arr[-fade:] *= ramp[::-1]
    return arr


def read_clip_frames(src_path, start_s, n_frames):
    cap = cv.VideoCapture(str(src_path))
    assert cap.isOpened(), f"Failed to open {src_path}"
    rate = cap.get(cv.CAP_PROP_FPS) or 24.0
    total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    start_idx = min(max(0, int(round(start_s * rate))), max(0, total - 1))
    cap.set(cv.CAP_PROP_POS_FRAMES, start_idx)
    last = None
    try:
        for j in range(n_frames):
            target = start_idx + int(round(j * rate / FPS))
            cur = int(cap.get(cv.CAP_PROP_POS_FRAMES))
            while cur < target:
                if not cap.grab():
                    break
                cur += 1
            ok, frm = cap.read()
            if ok:
                last = frm
            assert last is not None, f"No frame from {src_path}"
            yield last
    finally:
        cap.release()


def main():
    with tempfile.TemporaryDirectory(prefix="fc-showcase-") as td:
        td = Path(td)
        video_tmp = td / "video.mp4"
        audio_tmp = td / "game_audio.wav"

        audio_chunks = []
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-an", "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "18",
            "-b:v", "0", "-maxrate", "20M", "-bufsize", "40M", "-pix_fmt", "yuv420p", "-g", "48",
            str(video_tmp),
        ]

        xfade = 6  # 0.25s smooth crossfade between chapters
        prev_tail = None
        total_frames = 0

        with sp.Popen(cmd, stdin=sp.PIPE) as enc:
            def write_frame(bgr):
                nonlocal total_frames
                enc.stdin.write(np.ascontiguousarray(bgr).data)
                total_frames += 1

            # 1. Intro card (4.5s = 108 frames)
            intro = title_card(intro=True)
            intro_n = int(round(4.5 * FPS))
            audio_chunks.append(np.zeros((intro_n * SPF, 2), dtype=np.float32))
            for i in range(intro_n):
                alpha = min(1.0, i / 12.0) * min(1.0, (intro_n - 1 - i) / 10.0)
                write_frame((intro.astype(np.float32) * alpha).astype(np.uint8))

            # 2. All 14 chapters
            for idx, ch in enumerate(CHAPTERS):
                print(f"Chapter {idx + 1:02d}/{len(CHAPTERS):02d}: {ch[1]} {ch[2]}", flush=True)
                lp = left_panel(idx)
                ch_clips = ch[6]
                ch_total = sum(int(round(dur * FPS)) for _, _, dur in ch_clips)
                k = 0
                for fname, st, dur in ch_clips:
                    src = OUT / fname
                    n_f = int(round(dur * FPS))
                    audio_chunks.append(extract_audio_segment(src, st, n_f / FPS))
                    for raw_f in read_clip_frames(src, st, n_f):
                        rp = fit_right(raw_f, fname)
                        comp = np.hstack([lp, rp])
                        if k < xfade and prev_tail is not None:
                            t = (k + 1) / (xfade + 1)
                            comp = cv.addWeighted(prev_tail, 1.0 - t, comp, t, 0.0)
                        elif k == ch_total - 1:
                            prev_tail = comp.copy()
                        write_frame(comp)
                        k += 1

            # 3. Outro card (5.5s = 132 frames)
            outro = title_card(intro=False)
            outro_n = int(round(5.5 * FPS))
            audio_chunks.append(np.zeros((outro_n * SPF, 2), dtype=np.float32))
            for i in range(outro_n):
                if i < xfade and prev_tail is not None:
                    t = (i + 1) / (xfade + 1)
                    frm = cv.addWeighted(prev_tail, 1.0 - t, outro, t, 0.0)
                else:
                    fade_out = min(1.0, (outro_n - 1 - i) / 18.0)
                    frm = (outro.astype(np.float32) * fade_out).astype(np.uint8)
                write_frame(frm)

            enc.stdin.close()
            if enc.wait() != 0:
                raise RuntimeError("NVENC video encode failed")

        full_audio = np.vstack(audio_chunks)
        full_audio = np.clip(full_audio, -32767, 32767).astype("<i2")
        with wave.open(str(audio_tmp), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(full_audio.tobytes())

        dur_total = total_frames / FPS
        print(f"Muxing {total_frames} frames ({dur_total:.1f}s) with music bed...", flush=True)
        if MUSIC.exists():
            flt = (
                f"[2:a]aloop=loop=-1:size=2e+09,atrim=0:{dur_total:.3f},"
                f"loudnorm=I=-21:TP=-2:LRA=10,afade=t=in:st=0:d=1.5,afade=t=out:st={dur_total - 3.5:.3f}:d=3.5[m];"
                f"[1:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]"
            )
            mux = [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(video_tmp), "-i", str(audio_tmp), "-ss", "12", "-i", str(MUSIC),
                "-filter_complex", flt, "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(DEST),
            ]
        else:
            mux = [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(video_tmp), "-i", str(audio_tmp),
                "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(DEST),
            ]
        sp.run(mux, check=True)
        print(f"DONE: {DEST} ({DEST.stat().st_size:,} bytes, {dur_total:.1f}s)")


if __name__ == "__main__":
    main()
