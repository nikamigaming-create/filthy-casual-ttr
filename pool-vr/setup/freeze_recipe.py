"""Developer-only: freeze the current private build as a source-only recipe.

Not shipped in the public addon. Run again after accepted script changes.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
SETUP = Path(__file__).resolve().parent
UPSTREAM = ROOT / 'work/pool-upstream'
SCRIPTS = UPSTREAM / 'NVSE/user_defined_functions/Minigames/Pool'
BUILT = ROOT / 'build/pool-vr/mod/NVSE/user_defined_functions/FilthyCasualPool'


def text(path):
    return path.read_text(encoding='utf-8').replace('\r\n', '\n')


def main():
    manifest = json.loads((ROOT / 'work/pool-equipment/equipment-manifest.json').read_text())
    inputs = {p.relative_to(UPSTREAM).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in SCRIPTS.glob('*.txt')}
    inputs['Pool Table Minigame.esp'] = hashlib.sha256((UPSTREAM / 'Pool Table Minigame.esp').read_bytes()).hexdigest()
    for entry in manifest['sources']:
        if 'upstream' in entry:
            inputs[entry['upstream']] = entry['sha256']
    segments = {
        'UPSTREAM_PHYSICS': {'file': 'Tick.txt', 'start': 82, 'count': 7,
                             'replacements': [['fDt', 'dt'], ['iStep', 'steps']]},
        'UPSTREAM_SHOT': {'file': 'MatchFrame.txt', 'start': 61, 'count': 7,
                          'replacements': [['aCue', 'cue']], 'indent': 8},
    }
    tick = text(BUILT / 'Tick.txt')
    for name, part in segments.items():
        lines = text(SCRIPTS / part['file']).splitlines()
        fragment = '\n'.join(lines[part['start']:part['start'] + part['count']]) + '\n'
        for before, after in part['replacements']:
            fragment = fragment.replace(before, after)
        if part.get('indent'):
            fragment = ''.join(' ' * part['indent'] + line if line.strip() else line
                               for line in fragment.splitlines(keepends=True))
        if tick.count(fragment) != 1:
            raise ValueError(f'Review the changed upstream extraction before packaging: {name}')
        tick = tick.replace(fragment, '@@' + name + '@@\n')
    source_names = ['Start', 'Tick', 'StateDefaults', 'BindScripts', 'PlanCandidate', 'DrawBalls', 'ClearTable']
    source_names += ['NineRack','NineResolve','MatchPhysics','PlanBall','FallbackOpponent','SnookerPaint']
    expected = {name + '.txt': hashlib.sha256(text(BUILT / (name + '.txt')).encode()).hexdigest()
                for name in source_names}
    recipe = {'version': 2, 'upstream': 'Pool Tables Of The Mojave v4',
              'inputs': dict(sorted(inputs.items())), 'expected': expected,
              'segments': segments,
              'candidateAnchor': '    let fPlanCut := fPlanNX * fPlanDX + fPlanNY * fPlanDY',
              'generated_only': 'Original-derived scripts and game equipment are generated locally, never shipped.'}
    (SETUP / 'Start.template').write_text(text(BUILT / 'Start.txt'), encoding='utf-8')
    (SETUP / 'BindScripts.template').write_text(text(BUILT / 'BindScripts.txt'), encoding='utf-8')
    (SETUP / 'Tick.template').write_text(tick, encoding='utf-8')
    (SETUP / 'recipe.json').write_text(json.dumps(recipe, indent=2) + '\n', encoding='utf-8')
    print(f'Frozen recipe: {len(inputs)} verified original inputs, {len(expected)} generated script hashes')


if __name__ == '__main__':
    main()
