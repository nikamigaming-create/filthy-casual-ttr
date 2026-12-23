"""Render outputs/Filthy-Casuals-Playable-Races.mp4 from verified live TTWVR 1.3h2 right-eye takes."""
import subprocess as sp
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "work/races-film"
OUT = ROOT / "outputs/Filthy-Casuals-Playable-Races.mp4"
OUT.parent.mkdir(parents=True, exist_ok=True)

CHAPTERS = [
    ("Picker-Ghoul", "DOC MITCHELL'S REFLECTRON", "Wasteland Ghoul",
     "Real Bethesda Ghoul head, body,\narms, and hands — selectable right\nin FO3 and FNV character creation."),
    ("Picker-SuperMutant", "DOC MITCHELL'S REFLECTRON", "Super Mutant",
     "Real Fallout NV Super Mutant mesh\nre-bound onto the player Bip01\nskeleton. Hair-free and VR-safe."),
    ("Picker-Robot", "DOC MITCHELL'S REFLECTRON", "Protectron",
     "Real Fallout NV Protectron glass\ndome head, torso, bellows arms,\nand 3-claw hands on VR Bip01."),
    ("Opening-FO3-SmallMutant", "FALLOUT 3 — VAULT 101", "Young Super Mutant",
     "Dedicated YNAM child-age variants\nfor Vault 101 childhood, growing to\nfull adult form across the wastes."),
    ("Race-Human", "MOJAVE — IN-GAME VR", "Human Baseline",
     "Stock courier hands and Wrist-Boy\nin Goodsprings sunlight before\nmid-save race switching."),
    ("Race-Ghoul", "MOJAVE — IN-GAME VR", "Wasteland Ghoul",
     "Real scarred Wasteland Ghoul VR\narms and hands — switchable at\nNew Game or in FILTHY / GEAR."),
    ("Race-SuperMutant", "MOJAVE — IN-GAME VR", "Super Mutant",
     "Real hulking green Super Mutant\narms and fists tracking 1:1 on\nTTWVR Bip01 with zero distortion."),
    ("Race-Robot", "MOJAVE — IN-GAME VR", "Protectron",
     "Real weathered steel Protectron\narms and claws — switchable at\nNew Game or in FILTHY / GEAR."),
]


def load_font(size):
    for p in (r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\lucon.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_panel(tag, title, body, idx, total):
    W, H = 840, 1080
    im = Image.new("RGB", (W, H), (18, 22, 16))
    d = ImageDraw.Draw(im)
    # Subtle amber/olive grid lines
    for y in range(40, H, 60):
        d.line((0, y, W, y), fill=(26, 32, 22), width=1)
    for x in range(40, W, 60):
        d.line((x, 0, x, H), fill=(24, 30, 20), width=1)
    d.rectangle((28, 28, W - 28, H - 28), outline=(185, 140, 52), width=2)

    f_kicker = load_font(22)
    f_title = load_font(44)
    f_body = load_font(26)
    f_foot = load_font(20)

    d.text((58, 68), "FILTHY CASUALS  //  TTWVR 1.3h2", fill=(212, 166, 68), font=f_kicker)
    d.line((58, 108, W - 58, 108), fill=(120, 94, 38), width=2)
    d.text((58, 150), tag, fill=(140, 188, 102), font=f_kicker)
    d.text((58, 195), title, fill=(244, 212, 128), font=f_title)
    d.multiline_text((58, 290), body, fill=(214, 218, 198), font=f_body, spacing=14)

    # Progress pips
    pip_y = H - 110
    for i in range(total):
        x0 = 58 + i * 38
        fill = (232, 182, 68) if i == idx else (58, 66, 50)
        d.rectangle((x0, pip_y, x0 + 26, pip_y + 12), fill=fill)
    d.text((58, H - 78), f"LIVE RIGHT-EYE CAPTURE  |  CLIP {idx + 1} / {total}", fill=(148, 156, 134), font=f_foot)
    return im


def main():
    segs = []
    for idx, (clip_name, tag, title, body) in enumerate(CHAPTERS):
        src_mp4 = SRC / f"{clip_name}.mp4"
        panel_png = SRC / f"panel_{idx:02d}.png"
        make_panel(tag, title, body, idx, len(CHAPTERS)).save(panel_png)
        seg_mp4 = SRC / f"seg_{idx:02d}.mp4"
        # Trim the first 1.5s settle beat on Goodsprings clips so every clip opens directly on clean raised Wrist-Boy + hands
        trim = ["-ss", "1.5"] if clip_name.startswith("Race-") else []
        sp.run([
            "ffmpeg", "-y",
            "-i", str(panel_png),
            *trim, "-i", str(src_mp4),
            "-filter_complex",
            "[1:v]scale=1080:1080:force_original_aspect_ratio=decrease,"
            "pad=1080:1080:(ow-iw)/2:(oh-ih)/2:color=#121610[eye];"
            "[0:v][eye]hstack=inputs=2:shortest=0,format=yuv420p[v]",
            "-map", "[v]",
            "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "20", "-r", "24",
            str(seg_mp4),
        ], check=True, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        segs.append(seg_mp4)

    concat_txt = SRC / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in segs) + "\n", encoding="utf-8")
    sp.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "20", "-movflags", "+faststart",
        str(OUT),
    ], check=True, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    print(f"Rendered {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
