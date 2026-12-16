"""Trim native right-eye footage while preserving the source eye framing."""
import argparse
from pathlib import Path
import subprocess
import tempfile


def edit(output, titles):
    with tempfile.TemporaryDirectory() as temp_path:
        temp = Path(temp_path)
        clips = []
        for i, (source, start, duration, heading, caption) in enumerate(titles):
            clip = temp / f'clip-{i}.mp4'
            top, bottom = temp / 'title.txt', temp / 'caption.txt'
            top.write_text(heading, encoding='utf-8')
            bottom.write_text(caption, encoding='utf-8')
            effects = (
                'scale=1032:1104,setsar=1,pad=1032:1296:0:109:color=0x14130f,'
                'drawtext=fontfile=C\\\\\:/Windows/Fonts/consolab.ttf:textfile=title.txt:'
                'fontsize=39:fontcolor=0xf2cc81:x=44:y=37,'
                'drawtext=fontfile=C\\\\\:/Windows/Fonts/consola.ttf:textfile=caption.txt:'
                'fontsize=28:fontcolor=0xe0d5bc:x=44:y=1240'
            )
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-i', str(source),
                            '-t', str(duration), '-vf', effects, '-an', '-r', '30',
                            '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
                            '-pix_fmt', 'yuv420p', str(clip)], cwd=temp, check=True)
            clips.append(f"file '{clip.name}'\n")
        concat = temp / 'clips.txt'
        concat.write_text(''.join(clips), encoding='utf-8')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0',
                        '-i', concat.name, '-c', 'copy', '-movflags', '+faststart', str(output)],
                       cwd=temp, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--workshop', action='store_true')
    args = parser.parse_args()
    root = args.source.resolve()
    out = args.output.resolve()
    if args.workshop:
        titles = [(root/'ede.mp4', 0, 8, 'ED-E REPAIR SERVICE', 'Present it, let ED-E repair it, grip it back.'),
                  (root/'bench.mp4', 0, 7, 'PHYSICAL WORKBENCH', 'Set the same weapon down on the bench.')]
        if (root/'craft.mp4').exists() and (root/'repair.mp4').exists():
            titles.extend([(root/'craft.mp4', 0, 36, 'CRAFT A REPAIR KIT', 'Place two scrap metals and four other components.'),
                           (root/'repair.mp4', 0, 6, 'REPAIR AT THE BENCH', 'Use a kit on the weapon you placed.')])
    else:
        titles = [(root/'holsters-hidden.mp4', 0, 4, 'FILTHY CASUALS   /   HOLSTERS', 'Reach toward a slot to preview its weapon.'),
                  (out.parent/'TTR-Holsters-Figure-Eight.mp4', 0, 19, 'PLACE THE NATIVE HOLSTERS', 'Hold grip, move the purple orb, then release.'),
                  (root/'holsters-hidden.mp4', 0, 25, 'DRAW WITH MARKERS HIDDEN', 'Eight native slots, with glass previews enabled.'),
                  (root/'holster-layouts.mp4', 8.2, 3.6, 'WRIST-BOY   /   INFINITY', 'Saved with a 10mm pistol in slot 1.'),
                  (root/'holster-layouts.mp4', 14.2, 3.6, 'WRIST-BOY   /   DIAMOND', 'Saved with a 9mm pistol in slot 1.'),
                  (root/'holster-layouts.mp4', 20.2, 3.6, 'WRIST-BOY   /   ARC', 'Saved with a laser pistol in slot 1.')]
    edit(out, titles)
