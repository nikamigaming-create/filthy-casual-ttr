"""Switch only the checkout's test runtime between two local x86 builds.
Do not touch the OpenXR runtime selected in Windows. The reference is pinned
to the simulator recorded by this checkout's full 1.3.1 acceptance run.
"""
from pathlib import Path
import argparse,hashlib,json,struct,shutil

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'xrsim/build'
DLL=BASE/'bvr_xrsim32.dll'
MANIFEST=ROOT/'xrsim/runtime.json'
SLOT=BASE/'reference'/DLL.name
TEST=BASE/'candidate'/DLL.name
STAMP=BASE/'frame-test.json'
REFERENCE='cfc48399d8b27d3f75d9e2a7a798140748efccbe9e28a10f79b6a1e6367ce2d5'


def need(ok,reason):
    if not ok:raise RuntimeError(reason)


def local(p):
    need(p.resolve()==p and p.is_relative_to(BASE),'Expected a regular checkout build path')
    return p


def digest(p):
    raw=local(p).read_bytes()
    need(raw[:2]==b'MZ','Expected Windows library')
    pe=struct.unpack_from('<I',raw,60)[0]
    need(raw[pe:pe+6]==b'PE\x00\x00L\x01' and b'xrNegotiateLoaderRuntimeInterface' in raw,
         'Expected local x86 simulator')
    return hashlib.sha256(raw).hexdigest()


def replace(src,dst,expected):
    need(digest(src)==expected,'Input library changed')
    temp=local(dst.with_suffix('.next'))
    need(not temp.exists(),'Finish the previous switch')
    try:
        with src.open('rb') as f,temp.open('xb') as g:shutil.copyfileobj(f,g)
        need(digest(temp)==expected,'Copied library did not verify')
        temp.replace(local(dst))
    finally:temp.unlink(missing_ok=True)
    need(digest(dst)==expected,'Runtime switch did not verify')


def switch(action):
    runtime=json.loads(MANIFEST.read_bytes())['runtime']['library_path']
    need((MANIFEST.parent/runtime).resolve()==DLL,'Only the checkout runtime can be changed')
    active=digest(DLL)
    saved=json.loads(local(STAMP).read_bytes()) if STAMP.exists() else {}
    need(active==REFERENCE or active==saved.get('candidate'),'Unexpected active simulator')
    if action=='show':
        print('Selected',active,'Reference',active==REFERENCE)
        return
    if action=='candidate':
        need(active==REFERENCE,'Restore the reference before switching')
        trial=digest(TEST)
        need(trial!=REFERENCE,'Rebuild with xrsim/build.cmd candidate')
        local(SLOT).parent.mkdir(exist_ok=True)
        if not SLOT.exists():replace(DLL,SLOT,REFERENCE)
        need(digest(SLOT)==REFERENCE,'Unrecognized reference')
        local(STAMP).write_text(json.dumps(dict(reference=REFERENCE,candidate=trial)))
        replace(TEST,DLL,trial)
    elif action=='restore':
        if active!=REFERENCE:replace(SLOT,DLL,REFERENCE)
    print('Selected',digest(DLL))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=('show','candidate','restore'))
    switch(p.parse_args().action)
