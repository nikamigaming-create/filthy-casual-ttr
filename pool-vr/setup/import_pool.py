"""Portable, local-only import for a separately installed original pool mod."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import shutil
import tempfile
import sys

SETUP = Path(__file__).resolve().parent


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def normalized(path):
    return Path(path).read_text(encoding='utf-8').replace('\r\n', '\n')


def module(name):
    path = SETUP / (name + '.py')
    if not path.is_file():
        # Source-checkout execution only; packaged copies live beside this file.
        path = SETUP.parent / (name + '.py')
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(obj)
    return obj


def validate(upstream, recipe):
    for relative, expected in recipe['inputs'].items():
        path = upstream / relative
        if not path.is_file() or digest(path.read_bytes()) != expected:
            raise ValueError(f'Unsupported or missing original file: {relative}. Use the verified Pool Tables Of The Mojave v4 download.')


def generate_scripts(upstream, output, private_root, recipe):
    source = upstream / 'NVSE/user_defined_functions/Minigames/Pool'
    udf = output / 'NVSE/user_defined_functions/FilthyCasualPool'
    udf.mkdir(parents=True, exist_ok=True)
    equipment = module('equipment_scripts')
    equipment.generate(udf, source, private_root)
    module('nine_ball').generate(udf, source)
    original = normalized(source / 'Open.txt')
    if original.count('; BEGIN STATE DEFAULTS') != 1 or original.count('; END STATE DEFAULTS') != 1:
        raise ValueError('Original state-default markers changed')
    defaults = original.split('; BEGIN STATE DEFAULTS')[1].split('; END STATE DEFAULTS')[0]
    results = {
        'Start.txt': normalized(SETUP / 'Start.template'),
        'BindScripts.txt': normalized(SETUP / 'BindScripts.template'),
        'StateDefaults.txt': 'array_var aLP\nbegin function {aLP}\n' + defaults + '\n    SetFunctionValue 1\nend\n',
    }
    tick = normalized(SETUP / 'Tick.template')
    for name, part in recipe['segments'].items():
        lines = normalized(source / part['file']).splitlines()
        text = '\n'.join(lines[part['start']:part['start'] + part['count']]) + '\n'
        for before, after in part['replacements']:
            text = text.replace(before, after)
        if part.get('indent'):
            text = ''.join(' ' * part['indent'] + line if line.strip() else line
                           for line in text.splitlines(keepends=True))
        marker = '@@' + name + '@@\n'
        if tick.count(marker) != 1:
            raise ValueError('Integration template marker changed: ' + name)
        tick = tick.replace(marker, text)
    results['Tick.txt'] = tick
    candidate = normalized(source / 'PlanCandidate.txt')
    anchor = recipe['candidateAnchor']
    if candidate.count(anchor) != 1:
        raise ValueError('Original candidate anchor changed')
    results['PlanCandidate.txt'] = candidate.replace(anchor, normalized(SETUP / 'CandidateInsertion.txt') + anchor)
    for name, text in results.items():
        (udf / name).write_text(text, encoding='utf-8', newline='\n')
    for name, expected in recipe['expected'].items():
        if digest(normalized(udf / name).encode()) != expected:
            raise ValueError(f'Generated {name} differs from the reviewed recipe. No generated files installed.')


def run(upstream, game_data, destination):
    upstream, game_data, destination = [Path(p).resolve() for p in (upstream, game_data, destination)]
    for original in (upstream, game_data):
        if destination == original or original in destination.parents or destination in original.parents:
            raise ValueError('Destination must be a separate addon folder, outside the original game and original mod.')
    if not (destination / 'Prepare-Pool.cmd').is_file():
        raise ValueError('Destination must be the extracted Filthy Casual Pool addon folder.')
    for name in ('FalloutNV.esm', 'Fallout - Meshes.bsa'):
        if not (game_data / name).is_file():
            raise ValueError('Game Data is missing ' + name)
    recipe = json.loads((SETUP / 'recipe.json').read_text())
    validate(upstream, recipe)
    # Build and verify everything outside the destination before installing it.
    with tempfile.TemporaryDirectory(prefix='FilthyCasualPool-') as scratch:
        root = Path(scratch)
        private = root / 'work/pool-equipment'
        manifest = module('equipment_assets').build(game_data, upstream, private)
        generated = private / 'mod'
        generate_scripts(upstream, generated, root, recipe)
        report = {'schema': 1, 'recipe': recipe['version'],
                  'distribution': 'Local generated assets and source-derived scripts. Do not redistribute.',
                  'runtime_validation': 'Import completed. This is not a gameplay or headset validation.',
                  'placement_version': manifest['placement_version'], 'files': []}
        for path in sorted(p for p in generated.rglob('*') if p.is_file()):
            rel = path.relative_to(generated)
            report['files'].append({'path': rel.as_posix(), 'sha256': digest(path.read_bytes())})
        # Copy only files explicitly produced by this import. Never delete or
        # enumerate unrelated content in either original or destination folder.
        for item in report['files']:
            rel = Path(item['path'])
            target = destination / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(generated / rel, target)
        (destination / 'LOCAL-IMPORT.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('Local equipment and integration prepared in ' + str(destination))
    print('Original game and original pool mod unchanged. Keep generated content private.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', required=True, type=Path)
    parser.add_argument('--game-data', required=True, type=Path)
    parser.add_argument('--destination', required=True, type=Path)
    args = parser.parse_args()
    run(args.upstream, args.game_data, args.destination)
