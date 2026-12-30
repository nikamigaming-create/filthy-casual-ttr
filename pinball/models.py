"""Writes the models and pictures of all machines into a mod.

python models.py <mod folder>
"""
import importlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import kit
import machine
import paint
import solids

HERE = Path(__file__).resolve().parent
FOLDERS = (*kit.TABLES, 'scrap_boxers', 'bottle_row')          # plugin.cpp and build.py go by the same order


def machine_in(folder):
    return importlib.import_module(f'{folder}.models').MACHINE


def shared_header():
    """What the program must know of every machine's model."""
    return '\n'.join(['// Made by models.py. Change the models in machine.py.', '#pragma once', '#include "layout.hpp"', '', 'namespace pinball::model {', '',
                      f'constexpr char Letters[] = "{paint.LETTERS}";', f'constexpr int LineCells = {machine.CELLS}, ScoreCells = {machine.DIGITS}, ShownBalls = {machine.BALLS};',
                      f'constexpr float UnitsPerMetre = {float(kit.UNITS)}f, FieldHeight = {machine.FIELD_HIGH}f;',
                      f'constexpr int FireCount = {machine.SPRITES["Fire"]}, SmokeCount = {machine.SPRITES["Smoke"]}, FlashCount = {machine.SPRITES["Flash"]};', '',
                      "// One of New Vegas's own models, by name. The game reads it from the player's files.",
                      'struct Miniature { const char* path; float x, y, z, turn, scale; const char* mover; };', '', '}', ''])


def miniatures_header(made):
    lines = [f'// Made by models.py from {made.folder}/layout.py. Change them there.', '#pragma once', '#include "../model_data.hpp"', '', f'namespace pinball::{made.folder} {{', '', 'constexpr model::Miniature Miniatures[] = {']
    for m in made.layout.MINIATURES:
        path = m.model.replace('\\', '\\\\')
        lines.append(f'    {{"{path}", ' + ', '.join(kit.number(v) for v in m.place) + f', {float(m.turn):.1f}f, {m.scale:.7f}f, "{m.mover}"}},')
    return '\n'.join([*lines, '};', '', '}', ''])


def write_pictures(folder, pictures):
    folder.mkdir(parents=True, exist_ok=True)
    for name, (picture, clear) in pictures.items():
        (folder / f'{name}.dds').write_bytes(paint.dds(picture, clear))


def write_machine(folder, mod):
    """One machine with all its pictures. Each runs in a process of its own: drawing takes most of the time."""
    made = machine_in(folder)
    if made.layout.MINIATURES:
        (HERE / folder / 'miniatures.hpp').write_text(miniatures_header(made), encoding='utf-8')
    write_pictures(mod / 'textures' / solids.FOLDER / made.name, made.pictures.everything())
    raw = solids.write(made.name, made.parts(), made.body())
    (mod / 'meshes' / solids.FOLDER / f'{made.name}.nif').write_bytes(raw)
    return f'{made.name}.nif {len(raw) / 1e6:.1f} MB'


def main():
    mod = Path(sys.argv[1])
    (mod / 'meshes' / solids.FOLDER).mkdir(parents=True, exist_ok=True)
    (HERE / 'model_data.hpp').write_text(shared_header(), encoding='utf-8')
    with ProcessPoolExecutor(4) as workers:
        written = [workers.submit(write_machine, folder, mod) for folder in FOLDERS]
        write_pictures(mod / 'textures' / solids.FOLDER, paint.shared())
        for one in written:
            print(one.result())


if __name__ == '__main__':
    main()
