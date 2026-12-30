"""Single-DLL update for the exact private 1.3.1 playtest ZIP.

Run pool-vr/build.cmd challenge first. Do not change the component installers
while comparing the failed and corrected guest turns. No distributor inputs.
"""
import argparse
import json
from zipfile import ZipFile
from qa_terminal_report import ROOT, OUT, need, read, sha, HOST
from local_playtest_kit import (KIT, RECEIPT, pack, verify, write, inputs, digest,
                                STAGED, compare_live)

DLL = 'NVSE/Plugins/FilthyCasualPool.dll'
NAME = DLL.split('/')[-1].lower()
BIN = ROOT/'build/guest-turn/FilthyCasualPool.dll'
PATCH = OUT/'Filthy Casuals - Guest turns - LOCAL ONLY.zip'
INFO = OUT/'Guest-turns.json'
LIVE = OUT/'Guest-match.json'


def provenance(base):
    need(base==read(RECEIPT) and base['sha256']==sha(KIT) and base['game']==HOST,
         'Different private game')
    need(BIN.is_file() and BIN.resolve()==BIN,'Rebuild the x86 challenge target')
    data=BIN.read_bytes()
    pe=int.from_bytes(data[60:64],'little')
    need(data[:2]==b'MZ' and data[pe:pe+6]==b'PE\0\0L\x01' and
         b'Opponent stroke %s: %s' in data and b'Tour settlement gen=' in data and
         digest(data)!=base['native'][NAME],'Unexpected or unchanged build')
    sources={}
    for f in [*sorted((ROOT/'pool-vr').rglob('*')), ROOT/'tests/saloon-nine.cpp']:
        if not f.is_file() or f.suffix.lower() not in {'.hpp','.inl','.cpp','.h','.cmd'}:continue
        need(f.resolve()==f and f.stat().st_mtime_ns<=BIN.stat().st_mtime_ns,'Rebuild after source change',f.name)
        sources[f.relative_to(ROOT).as_posix()]=sha(f)
    return {DLL:data}, dict(scope='Private playtest only. Install after the listed local ZIP.',
        base=base['sha256'], game=HOST, before=base['native'][NAME], after=digest(data),
        file=DLL, sources=sources)


def validate(base):
    tree,info=provenance(base)
    need(PATCH.resolve()==PATCH and INFO.resolve()==INFO,'Unsafe update path')
    verify(PATCH,tree)
    info['sha256']=sha(PATCH)
    need(info==read(INFO),'Rebuild the guest patch')
    return info


def stage(mod,env):
    need(env.get('FC_QA_PRIVATE_VFS')=='1' and env.get('FC_QA_ROUTE')=='all' and
         not env.get('FC_QA_PAIR_131') and mod==STAGED/'mods/FC Private Playtest'
         and mod.resolve()==mod,'Only the isolated local kit')
    info=validate(read(RECEIPT))
    target=mod/DLL
    need(target.resolve()==target and target.stat().st_nlink==1 and sha(target)==info['before']
         and env.get('FC_QA_LOCAL_KIT')==info['base'] and env.get('FC_QA_CHALLENGE')==info['sha256'],
         'Unexpected pool plugin or local kit')
    with ZipFile(PATCH) as z:
        data=z.read(DLL)
        need(digest(data)==info['after'],'Patch changed')
        target.write_bytes(data)
    need(sha(target)==info['after'],'Incomplete write')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    options=cli.add_mutually_exclusive_group()
    options.add_argument('--build',action='store_true')
    options.add_argument('--live',action='store_true')
    args=cli.parse_args()
    files,base=inputs()
    verify(KIT,files)
    base.update(sha256=sha(KIT),length=KIT.stat().st_size)
    if args.build:
        tree,info=provenance(base)
        temp=PATCH.with_suffix('.pending')
        need(PATCH.resolve()==PATCH and temp.resolve()==temp and not temp.exists()
             and (not PATCH.exists() or sha(PATCH)==read(INFO)['sha256']),'Unrecognized patch')
        try:
            pack(temp,tree)
            verify(temp,tree)
            info['sha256']=sha(temp)
            temp.replace(PATCH)
            write(INFO,info)
        finally:
            temp.unlink(missing_ok=True)
    info=validate(base)
    if args.live:
        with ZipFile(PATCH) as z:files[DLL]=z.read(DLL)
        result=compare_live(files,base,info)
        result.update(update=info['sha256'],source='Local ZIP plus Guest turns',native={**base['native'],NAME:info['after']})
        write(LIVE,result)
        print('Staged files matched',len(files),'PID',result['pid'])
    print('Verified private update',info['sha256'])


if __name__=='__main__':main()
