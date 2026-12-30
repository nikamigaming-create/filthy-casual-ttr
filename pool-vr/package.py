"""Build an explicit source-only candidate after coordinator acceptance."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import zipfile

R = Path(__file__).resolve().parents[1]
P = R / 'pool-vr'
B = R / 'build/pool-vr'
M = B / 'mod'
VERSION = '0.3.0-beta'  # Existing public version remains unchanged.
VATS_TEXTURES = ['cue', 'object', 'scratch', 'card', *('ball-'+str(i) for i in range(1,16)), 'search', 'ready', 'no-route', 'planning']
TTR_HASH = re.search(r'NativeHostSha256\[\]="([A-F0-9]{64})"', (P/'pool_grip_data.hpp').read_text()).group(1)


def portable_importer():
    source = (P / 'equipment_assets.py').read_text(encoding='utf-8')
    if source.count('\ndef main():') != 1:
        raise ValueError('Review changed equipment importer entry point')
    source = source.split('\ndef main():')[0]
    source = source.replace('"D:/.../Fallout New Vegas/Data"', '"<game>/Data"')
    source += '''
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-data", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.game_data, args.upstream, args.output)

if __name__ == "__main__":
    main()
'''
    if re.search(r'[A-Za-z]:[/\\]', source):
        raise ValueError('Machine-specific path remains in importer')
    return source.encode('utf-8')


def collect():
    files = {}
    def add(relative, path):
        files[relative] = path.read_bytes()
    poses = sorted((M / 'meshes/Characters/_Male/IdleAnims/FilthyCasualPool').glob('SpecialIdle_FCPool_*.kf'))
    if len(poses) != 351:
        raise ValueError('Expected the complete newly authored animation bank')
    for path in poses:
        add(path.relative_to(M).as_posix(), path)
    add('Filthy Casual Pool.esp', M / 'Filthy Casual Pool.esp')
    for name in ['Activate', 'ChooseMode', 'Close', 'Init', 'OpponentAvailable', 'ReleaseSunny',
                 'ResetProps', 'Running', 'StoreCue', 'SunnyTick', 'SunnyTopic']:
        relative = 'NVSE/user_defined_functions/' + ('Minigames/Pool/' if name == 'Activate' else 'FilthyCasualPool/') + name + '.txt'
        add(relative, M / relative)
    add('NVSE/Plugins/FilthyCasualPool.dll', B / 'FilthyCasualPool.dll')
    add('NVSE/Plugins/FilthyCasualPool/FilthyCasualPoolInput.dll', B / 'FilthyCasualPoolInput.dll')
    add('NVSE/Plugins/FilthyCasualPool/FilthyCasualPoolInput.json', P / 'FilthyCasualPoolInput.json')
    for name in ['README.md', 'Prepare-Pool.ps1', 'Prepare-Pool.cmd', 'meta.ini']:
        add(name, P / name)
    for name in ['Start.template', 'Tick.template', 'BindScripts.template',
                 'CandidateInsertion.txt', 'recipe.json', 'import_pool.py']:
        add('setup/' + name, P / 'setup' / name)
    add('setup/equipment_scripts.py', P / 'equipment_scripts.py')
    add('setup/nine_ball.py', P / 'nine_ball.py')
    add('setup/snooker_assets.py', P / 'snooker_assets.py')
    for script in sorted((P/'snooker').glob('Snooker*.txt')):
        add('NVSE/user_defined_functions/FilthyCasualPool/'+script.name,script)
    add('setup/cue_storage.py', P / 'cue_storage.py')
    add('setup/scoreboard_assets.py', P / 'scoreboard_assets.py')
    files['setup/equipment_assets.py'] = portable_importer()
    add('meshes/FilthyCasual/pool-vats.nif', B / 'planner-assets/meshes/FilthyCasual/pool-vats.nif')
    for name in VATS_TEXTURES:
        add('textures/FilthyCasual/PoolVATS/'+name+'.dds',B/'planner-assets/textures/FilthyCasual/PoolVATS'/(name+'.dds'))
    add('LICENSE', R / 'LICENSE')
    for name in ['Apache-2.0.txt', 'MIT.txt']:
        add('licenses/OpenXR-' + name, R / 'third_party/openxr/LICENSES' / name)
    recipe = json.loads(files['setup/recipe.json'])
    for name, expected in recipe['expected'].items():
        actual = (M / 'NVSE/user_defined_functions/FilthyCasualPool' / name).read_text().replace('\r\n', '\n').encode()
        if hashlib.sha256(actual).hexdigest() != expected:
            raise ValueError('Recipe is stale for ' + name + '. Review and run setup/freeze_recipe.py after acceptance.')
    for name in files:
        if Path(name).suffix.lower() in ('.nif', '.dds', '.bsa') and name not in {'meshes/FilthyCasual/pool-vats.nif', *('textures/FilthyCasual/PoolVATS/'+n+'.dds' for n in VATS_TEXTURES)}:
            raise ValueError('Original asset cannot be distributed: ' + name)
        if Path(name).suffix.lower() == '.esp' and name != 'Filthy Casual Pool.esp':
            raise ValueError('Locally derived plugin cannot be distributed: ' + name)
    for name, raw in files.items():
        if Path(name).suffix.lower() in ('.py', '.ps1', '.cmd', '.json', '.template', '.md', '.txt'):
            if re.search(rb'[A-Za-z]:[\\/]code[\\/]|[A-Za-z]:[\\/]SteamLibrary[\\/]|C:[\\/]Users[\\/]', raw, re.I):
                raise ValueError('Machine-specific path in ' + name)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate allowlist and recipe without creating an archive')
    parser.add_argument('--candidate', action='store_true', help='Create a separate development candidate, never overwrite public ZIP')
    parser.add_argument('--runtime-accepted', action='store_true', help='Coordinator has accepted the current runtime candidate')
    args = parser.parse_args()
    if not args.check and not (args.candidate and args.runtime_accepted):
        parser.error('Use --check, or --candidate --runtime-accepted only after coordinator acceptance.')
    files = collect()
    print(f'Validated {len(files)} allowlisted files. No game meshes, textures, equipment ESP or completed upstream-derived scripts included.')
    if args.check:
        return
    manifest = {
        'addon': 'Filthy Casual Pool', 'version': VERSION, 'channel': 'solo-vats-development-candidate',
        'published': False, 'standalone': True, 'supportedTTWVR': TTR_HASH,
        'requires': ['Working supported TTR 1.1.7 setup', 'Pool Tables Of The Mojave v4',
                     'Owned Fallout New Vegas Data', 'Python 3 with numpy and PyFFI'],
        'optional': ['Compatible Filthy Casual TTR addon'],
        'generatedLocally': ['Equipment NIFs/textures and Equipment.esp', 'Start.txt', 'Tick.txt',
                            'StateDefaults.txt', 'BindScripts.txt', 'PlanCandidate.txt',
                            'DrawBalls.txt', 'ClearTable.txt', 'RoomDecor.txt', 'Equipment*.txt',
                            'NineRack.txt','NineResolve.txt','MatchPhysics.txt','PlanBall.txt',
                            'FallbackOpponent.txt','SnookerPaint.txt','Snooker ball swatches'],
        'files': [{'path': name, 'sha256': hashlib.sha256(raw).hexdigest()} for name, raw in sorted(files.items())],
    }
    files['manifest.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    output = R / 'outputs' / ('Filthy-Casual-Pool-' + VERSION + '-vats-candidate.zip')
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, raw)
    print(output)


if __name__ == '__main__':
    main()
