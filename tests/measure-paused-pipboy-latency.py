"""Measure visible menu transitions in the fixed paused Pip-Boy QA pose."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess

import numpy as np


def read_menu_masks(take):
    width, height = 1032, 552
    image_size = width * height * 3
    # The fixed QA pose places the menu in these rectangles after downsampling.
    rectangles = [(178, 90, 410, 278), (589, 90, 825, 278)]
    masks = [[], []]
    with subprocess.Popen([
        'ffmpeg', '-loglevel', 'error', '-i', str(take.with_suffix('.mp4')),
        '-vf', f'scale={width}:{height}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'
    ], stdout=subprocess.PIPE) as decoder:
        while (pixels := decoder.stdout.read(image_size)):
            image = np.frombuffer(pixels, dtype=np.uint8).reshape(height, width, 3)
            for eye, (x1, y1, x2, y2) in enumerate(rectangles):
                r, g, b = image[y1:y2, x1:x2].transpose(2, 0, 1).astype(np.int16)
                masks[eye].append((r > 145) & (r > g + 24) & (g > b + 32) & (b < 130))
        if decoder.wait():
            raise RuntimeError('Could not decode the final-eye take')
    return [np.stack(eye) for eye in masks]


def measure(take, max_data_entry_ms, summary):
    marks = json.loads(take.with_suffix('.marks.json').read_text(encoding='utf-8-sig'))
    meta = json.loads(take.with_suffix('.json').read_text())
    if meta['eye'] != 'stereo' or meta['transportVersion'] != 2:
        raise ValueError('Expected the current stereo final-eye transport')
    frames = meta['frames']
    seconds = np.array([frame['sourceQpc'] / frame['qpcFrequency'] for frame in frames])
    source = np.array([frame['sourceFrame'] for frame in frames])
    masks = read_menu_masks(take)
    if any(len(mask) != len(frames) for mask in masks):
        raise ValueError('Final-eye recording and frame metadata disagree')
    if summary:
        # The recorder can encode one submitted image twice. Compare distinct eye frames.
        distinct = np.r_[True, np.diff(source) > 0]
        seconds, source = seconds[distinct], source[distinct]
        masks = [mask[distinct] for mask in masks]

    actions = [mark for mark in marks if not mark['name'].endswith(' release')]
    data_entries = {'Data to FILTHY first press', 'Data to FILTHY again press', 'Data pointer to FILTHY'}
    data_delays = []
    groups = defaultdict(list)
    frequency = frames[0]['qpcFrequency']
    for index, mark in enumerate(actions):
        start = mark['qpc'] / frequency
        end = actions[index + 1]['qpc'] / frequency if index + 1 < len(actions) else seconds[-1]
        begin = max(3, np.searchsorted(seconds, start))
        after = np.searchsorted(seconds, end - .055)
        if after - begin < 4:
            raise ValueError(f'Transition fell outside the take: {mark["name"]}')
        if not summary:
            print(mark['name'])
        for eye, mask in zip(('left', 'right'), masks):
            before_mask = mask[begin - 3:begin].sum(axis=0) >= 2
            after_mask = mask[after - 3:after].sum(axis=0) >= 2
            if summary:
                added = after_mask & ~before_mask
                removed = before_mask & ~after_mask
                new_pixels = np.count_nonzero(added)
                if new_pixels < 13:
                    print(f'  {mark["name"]} {eye}: too little new destination content to time')
                    continue
                new_content = mask[begin:after, added].mean(axis=1)
                old_content = mask[begin:after, removed].mean(axis=1) if removed.any() else 0
                # A blank frame removes the old tab, but cannot count as the new tab arriving.
                arrived = new_content >= .15
                stable = (new_content >= .75) & (old_content <= .25)
                onset = np.flatnonzero(arrived[:-1] & arrived[1:])
                settled = np.flatnonzero(stable[:-1] & stable[1:])
                if len(onset) and len(settled):
                    first, last = begin + onset[0], begin + settled[0]
                    groups[mark['name'], eye].append((1000 * (seconds[first] - start),
                                                     1000 * (seconds[last] - start),
                                                     source[first] - mark['appliedFrame'],
                                                     source[last] - mark['appliedFrame']))
                else:
                    print(f'  {mark["name"]} {eye}: destination did not visibly settle')
                continue
            changed = before_mask != after_mask
            if np.count_nonzero(changed) < 13:
                print(f'  {mark["name"]} {eye}: too little visible change to time')
                continue
            progress = np.mean(mask[begin:after, changed] == after_mask[changed], axis=1)
            hits = np.flatnonzero((progress[:-1] > .75) & (progress[1:] > .75))
            if len(hits) == 0:
                print(f'  {mark["name"]} {eye}: transition did not settle')
                continue
            seen = begin + hits[0]
            delay = 1000 * (seconds[seen] - start)
            since_ack = source[seen] - mark['appliedFrame']
            print(f'  {eye}: {delay:.1f} ms from command publication, {since_ack:+d} frames from XR ack')
            if mark['name'] in data_entries:
                data_delays.append(delay)

    if summary:
        print('Destination onset / settled, milliseconds from command publication and frames from XR ack')
        for (name, eye), samples in groups.items():
            first, settled, first_frames, settled_frames = np.median(samples, axis=0)
            print(f'{name} | {eye} | n={len(samples)} | {first:.1f} / {settled:.1f} ms | '
                  f'{first_frames:g} / {settled_frames:g} frames')
        for name in {mark['name'] for mark in actions}:
            expected = sum(mark['name'] == name for mark in actions)
            if any(len(groups[name, eye]) != expected for eye in ('left', 'right')):
                raise ValueError(f'Timing sample was incomplete for {name}')

    if max_data_entry_ms is not None:
        if len(data_delays) != 2 * len(data_entries):
            raise ValueError('Every Data entry must visibly settle in both eyes')
        if max(data_delays) > max_data_entry_ms:
            raise ValueError(f'Data entry took {max(data_delays):.1f} ms, limit {max_data_entry_ms:g} ms')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('take', type=Path, help='base path for the recording and sidecars')
    parser.add_argument('--max-data-entry-ms', type=float)
    parser.add_argument('--summary', action='store_true')
    args = parser.parse_args()
    measure(args.take, args.max_data_entry_ms, args.summary)
