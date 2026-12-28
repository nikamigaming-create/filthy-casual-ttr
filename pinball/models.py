"""Writes the models and pictures of all tables into a mod.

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
TABLES = [importlib.import_module(f'{folder}.models').TABLE for folder in kit.TABLES]


def shared_header():
    """What the program must know of every table's model."""
    return '\n'.join(['// Made by models.py. Change the models in machine.py.', '#pragma once', '#include "layout.hpp"', '', 'namespace pinball::model {', '',
                      f'constexpr char Letters[] = "{paint.LETTERS}";', f'constexpr int LineCells = {machine.CELLS}, ScoreCells = {machine.DIGITS}, ShownBalls = {machine.BALLS};',
                      f'constexpr float UnitsPerMetre = {float(kit.UNITS)}f, FieldHeight = {machine.FIELD_HIGH}f;',
                      f'constexpr int FireCount = {machine.SPRITES["Fire"]}, SmokeCount = {machine.SPRITES["Smoke"]}, FlashCount = {machine.SPRITES["Flash"]};', '',
                      "// One of New Vegas's own models, by name. The game reads it from the player's files.",
                      'struct Miniature { const char* path; float x, y, z, turn, scale; const char* mover; };', '', '}', ''])


def miniatures_header(table):
    lines = [f'// Made by models.py from {table.folder}/layout.py. Change them there.', '#pragma once', '#include "../model_data.hpp"', '', f'namespace pinball::{table.folder} {{', '', 'constexpr model::Miniature Miniatures[] = {']
    for m in table.layout.MINIATURES:
        path = m.model.replace('\\', '\\\\')
        lines.append(f'    {{"{path}", ' + ', '.join(kit.number(v) for v in m.place) + f', {float(m.turn):.1f}f, {m.scale:.7f}f, "{m.mover}"}},')
    return '\n'.join([*lines, '};', '', '}', ''])


def write_pictures(folder, pictures):
    folder.mkdir(parents=True, exist_ok=True)
    for name, (picture, clear) in pictures.items():
        (folder / f'{name}.dds').write_bytes(paint.dds(picture, clear))


def write_table(folder, mod):
    """One table with all its pictures. Each runs in a process of its own: drawing takes most of the time."""
    table = importlib.import_module(f'{folder}.models').TABLE
    (HERE / folder / 'miniatures.hpp').write_text(miniatures_header(table), encoding='utf-8')
    write_pictures(mod / 'textures' / solids.FOLDER / table.name, table.pictures.everything())
    raw = solids.write(table.name, machine.parts(table), machine.body())
    (mod / 'meshes' / solids.FOLDER / f'{table.name}.nif').write_bytes(raw)
    return f'{table.name}.nif {len(raw) / 1e6:.1f} MB'


def main():
    mod = Path(sys.argv[1])
    (mod / 'meshes' / solids.FOLDER).mkdir(parents=True, exist_ok=True)
    (HERE / 'model_data.hpp').write_text(shared_header(), encoding='utf-8')
    with ProcessPoolExecutor(4) as workers:
        tables = [workers.submit(write_table, folder, mod) for folder in kit.TABLES]
        write_pictures(mod / 'textures' / solids.FOLDER, paint.shared())
        for table in tables:
            print(table.result())


if __name__ == '__main__':
    main()
