"""Prepare a local Wrist-Boy theme from the installed game and TTR assets."""

import argparse
import ctypes
import io
from pathlib import Path
import runpy
import struct

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SIZE = 32
# The installed TTR 1.1.7 atlas keeps the X tile under its LB alias. Its
# logical X path points at the alternate A icon used for normal activation.
PROMPTS = ('a', 'b', 'lb', 'rs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-data', type=Path, required=True)
    parser.add_argument('--ttr', type=Path, required=True)
    parser.add_argument('--profile', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()

    def preference(section, key, default):
        value = ctypes.create_unicode_buffer(1024)
        for name in ('FalloutCustom.ini', 'FalloutPrefs.ini', 'Fallout.ini'):
            profile_path = args.profile.resolve() / name
            if ctypes.windll.kernel32.GetPrivateProfileStringW(section, key, '', value, len(value), str(profile_path)):
                return value.value
        return default

    font_path = preference('Fonts', 'sFontFile_2', r'Textures\Fonts\Monofonto_Large.fnt').replace('\\', '/')
    colour = int(preference('Interface', 'uPipboyColor', '4290134783'), 0)
    archive_type = runpy.run_path(str(ROOT / 'pool-vr/equipment_assets.py'))['BSA']
    archive = archive_type(args.game_data / 'Fallout - Textures2.bsa')

    def asset(name):
        for root in (args.ttr, args.game_data):
            path = root / name
            if path.is_file():
                return path.read_bytes()
        return archive.read(name)

    font = asset(font_path)
    if len(font) != 296 + 256 * 56 or struct.unpack_from('<I', font, 8)[0] != 1:
        raise ValueError('Expected a single-page Fallout New Vegas font')
    line_height = round(struct.unpack_from('<f', font)[0])
    atlas_name = font[12:272].split(b'\0', 1)[0].decode('ascii')
    atlas = Image.open(io.BytesIO(asset(str(Path(font_path).parent / (atlas_name + '.dds')).replace('\\', '/')))).convert('RGBA')
    width, height = atlas.size
    if not 8 <= line_height <= 128 or not 16 <= min(width, height) <= max(width, height) <= 1024:
        raise ValueError('Unexpected native font dimensions')
    data = bytearray(struct.pack('<4s4I', b'FCW1', width, height, line_height, colour))
    for char in range(256):
        page, u, v, _, _, _, _, _, _, w, h, before, after, top = struct.unpack_from('<14f', font, 296 + char * 56)
        x, y, w, h = round(u * width), round(v * height), round(w), round(h)
        advance = max(0, round(w + before + after))
        if w and h and (page != 0 or x < 0 or y < 0 or x + w > width or y + h > height):
            raise ValueError(f'Glyph {char} is outside its native atlas')
        data.extend(struct.pack('<4H3h', x, y, w, h, round(before), round(top), advance))
    data.extend(atlas.getchannel('A').tobytes())

    interface = args.ttr / 'textures/interface'
    atlas = Image.open(interface / 'nvvr_pipboy_buttons0.dds').convert('RGBA').getchannel('A')
    rows = {}
    for line in (interface / 'nvvr_pipboy_buttons.tai').read_text().splitlines():
        key, separator, rest = line.partition('.dds')
        if separator and key.startswith('nvvr_general_button_'):
            rows[key.removeprefix('nvvr_general_button_')] = rest.split(',')
    for name in PROMPTS:
        u, v, _, w, h = map(float, rows[name][3:8])
        region = atlas.crop((int(u * atlas.width), int(v * atlas.height),
                             round((u + w) * atlas.width), round((v + h) * atlas.height)))
        bounds = region.getbbox()
        if not bounds:
            raise ValueError(f'Native button {name} is blank')
        framed = region.crop(bounds)
        framed.thumbnail((SIZE, SIZE), Image.Resampling.LANCZOS)
        icon = Image.new('L', (SIZE, SIZE))
        icon.paste(framed, ((SIZE - framed.width) // 2, (SIZE - framed.height) // 2))
        data.extend(icon.tobytes())

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(f'Imported native font slot 2 ({Path(font_path).stem}), {width}x{height}, and {len(PROMPTS)} TTR button prompts')


if __name__ == '__main__':
    main()
