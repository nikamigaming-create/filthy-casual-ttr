"""Pack the parts for the flat game, each as a mod of its own that can be ticked alone in Mod Organizer.

    python -B tools/package_flat_parts.py

The playable races are not among them: their models are reshaped from the game's own files and stay on this PC.
Build first: bottles\\build.cmd, passengers\\build.cmd, build.cmd easy-pete, and the recipes (docs/DEVELOPMENT.md).
"""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/Flat parts'
NEEDS = 'Needs xNVSE 6.4 and JIP LN NVSE.'
OFF = 'With the TTWVR headset mod loaded this part stays off: the headset game has its own.'
PARTS = {
    'Empty Bottles and Glass': ('bottles', f'''Drinks leave their empty bottle in your pack. A bottle that you pick up and drop or throw breaks on what it hits.

{NEEDS} Works in New Vegas and in Tale of Two Wastelands.
{OFF}'''),
    'Saloon Recipes': ('recipes', '''Recipes for saloon supplies at every workbench, in a group of their own.

Needs nothing else. Works in New Vegas and in Tale of Two Wastelands.'''),
    'Easy Pete the Robot': ('easy-pete', f'''Easy Pete in the Prospector Saloon is a robot now, and has something to say about it.

{NEEDS} Works in New Vegas and in Tale of Two Wastelands, flat and in the headset.'''),
    'Car Passengers': ('passengers', f'''Friends and dogs get into the car with you, stay in their seats, and get out when you do.

{NEEDS} Needs JohnnyGuitar NVSE and Uhmatt's Drivable Cars too. Both are mods of their own and are not in here.
{OFF}'''),
}


def pack(name, folder, text):
    source = ROOT/'build'/folder
    files = sorted(p for p in source.rglob('*') if p.is_file())
    if not files:
        raise SystemExit(f'{source} is empty. Build it first.')
    target = OUT/f'Filthy Casuals - {name}.zip'
    with ZipFile(target, 'w', ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(source))
        archive.writestr(f'Filthy Casuals - {name}.txt', f'{name}, by Filthy Casuals\n\n{text}\n')
        archive.write(ROOT/'LICENSE', f'Filthy Casuals - {name} - License.txt')
    print(f'{len(files):4} files  {target.relative_to(ROOT)}')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (folder, text) in PARTS.items():
        pack(name, folder, text)


if __name__ == '__main__':
    main()
