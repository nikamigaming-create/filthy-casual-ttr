"""Lay out the installer panels using the original Filthy Casuals title art."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
out = root / "installer/fomod/images"
out.mkdir(exist_ok=True)
comic = str(root / "assets/controls-book/fonts/Bangers-Regular.ttf")
cover = Image.open(root / "docs/assets/filthy-casual-recliner.png").convert("RGB")
cover = cover.resize((720, 405), Image.Resampling.LANCZOS)
ink, cream, amber = "#143424", "#ffedbf", "#ffc477"
draw = ImageDraw.Draw(cover)
for word, y in (("FILTHY", 65), ("CASUALS", 139)):
    draw.text((29, y), word, font=ImageFont.truetype(comic, 84), fill=cream,
              stroke_width=2, stroke_fill=ink)
draw.text((32, 255), "TTR 1.2", font=ImageFont.truetype(comic, 37), fill=amber)
cover.save(out / "cover.png", optimize=True)

panels = {
    "flashlight": ("Filthy Flashlight", ()),
    "reference": ("Controller reference", ("LEFT STICK    Move", "RIGHT STICK   Turn", "A OR X        Activate")),
    "comfort": ("Hands and movement", ("Seated height", "Grip pressure", "Walking stick response")),
    "supplies": ("Field supplies", ("Return empty bottles", "Craft at the workbench")),
    "support": ("Support logger", ("1  Enable the logger", "2  Reproduce the issue", "3  Review the local log")),
}
for filename, (title, lines) in panels.items():
    card = Image.new("RGB", cover.size, ink) if lines else cover.copy()
    draw = ImageDraw.Draw(card)
    if lines:
        draw.rectangle((10, 10, 709, 394), outline=amber, width=3)
        draw.text((35, 24), "FILTHY CASUALS  /  TTR 1.2", font=ImageFont.truetype(comic, 40), fill=amber)
        draw.text((35, 85), title, font=ImageFont.truetype(comic, 70), fill=cream)
        for i, line in enumerate(lines):
            draw.text((38, 185 + 62*i), line, font=ImageFont.truetype("consola.ttf", 37), fill=cream)
    else:
        draw.rectangle((0, 321, 720, 405), fill=ink)
        draw.line((0, 321, 720, 321), fill=amber, width=3)
        draw.text((29, 328), title, font=ImageFont.truetype(comic, 63), fill=amber)
    card.save(out / f"{filename}.png", optimize=True)
