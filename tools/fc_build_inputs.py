'''Relate the current native sources and recipes to the checked x86 outputs.
One replaceable local receipt. A change to either side invalidates the build.
The archive verifier separately compares every generated script, panel and file.
'''
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RECEIPT=ROOT/'build/current-x86.json'
SOURCES=('archery','comfort-vr','easy-pete','enclave-vr','eyebot','pool-vr',
         'settlement-vr','support','tests','third_party','vehicle-vr','xrsim')
NATIVE={'.h','.hpp','.inl','.cpp','.cc','.c','.def','.rc','.hlsl','.hlsli','.cmd','.inc'}
EXTRA=('tools/current.py','tools/fc_build_inputs.py','tools/build_tutorial_assets.py',
       'assets/controls/robco-compact.png','tools/requirements-tutorial-assets.txt','archery/spec.py','xrsim/runtime.json')


def digest(path):
    if not path.is_file() or path.resolve()!=path:raise ValueError(f'Missing or linked input {path}')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    paths=set(ROOT/p for p in EXTRA)
    paths.update(p for p in ROOT.iterdir() if p.suffix.lower() in NATIVE and p.is_file())
    for name in SOURCES:
        for p in (ROOT/name).rglob('*'):
            local=p.relative_to(ROOT)
            if any(part in ('build','work','outputs','__pycache__') for part in local.parts):continue
            if p.suffix.lower() in NATIVE and p.is_file():paths.add(p)
    return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths)}


def binaries(dlls):
    paths=[ROOT/'build'/name for name in dlls]+[ROOT/'xrsim/build/bvr_xrsim32.dll']
    return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths)}


def same(expected,seen,what):
    diff=[name for name in sorted(set(expected)|set(seen)) if expected.get(name)!=seen.get(name)]
    if diff:raise RuntimeError(f'{what} changed {diff[:6]}. Run python -B tools/current.py candidate')


def record(before,dlls):
    if RECEIPT.resolve()!=RECEIPT:raise ValueError('Unexpected build receipt path')
    same(before,sources(),'Native inputs during build')
    data=dict(target='TTWVR 1.3.1 x86',inputs=before,outputs=binaries(dlls))
    tmp=RECEIPT.with_suffix('.pending')
    if tmp.resolve()!=tmp:raise ValueError('Unexpected temporary receipt path')
    with tmp.open('w',encoding='utf8') as out:json.dump(data,out,sort_keys=True,indent=2)
    tmp.replace(RECEIPT)


def verify(dlls):
    if RECEIPT.resolve()!=RECEIPT or not RECEIPT.is_file():
        raise RuntimeError('No checked build receipt. Run python -B tools/current.py candidate')
    data=json.loads(RECEIPT.read_text(encoding='utf8'))
    if data.get('target')!='TTWVR 1.3.1 x86':raise RuntimeError('Unexpected build target')
    same(data['inputs'],sources(),'Native inputs')
    same(data['outputs'],binaries(dlls),'Native outputs')
    print('Current x86 inputs',len(data['inputs']),'binaries',len(data['outputs']),flush=True)
    return hashlib.sha256(RECEIPT.read_bytes()).hexdigest()
