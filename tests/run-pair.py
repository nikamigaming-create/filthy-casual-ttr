"""Local multiplayer QA. Keep both game and loader originals intact."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import os
import json
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
game=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas')
original=game/'FalloutNV.exe'
other=game/'FalloutNV_FC2.exe'
stock='518c87f58a6c4d9826e9ef8fbb7f4213882fa70822675610d45aea2464502a57'

def second_image(data):
    old=b'FalloutNVGameMutex\0'
    new=b'FalloutNVFC02Mutex\0'
    if sha256(data).hexdigest()!=stock or data.count(old)!=1 or new in data or len(old)!=len(new):
        raise ValueError('Unknown game build or ambiguous instance name')
    return data.replace(old,new,1)

def main():
    from native_network import check
    mode=next((arg.split('=',1)[1] for arg in sys.argv if arg.startswith('--vault=')),'')
    if mode not in ('probe','coop','pool','tdm','ffa','truck','crew','horse','plane') or set(sys.argv[2:])-{'--film','--match-headset','--start-outside','--vault='+mode}:
        raise ValueError('Choose a Vault-Tec mode')
    if '--start-outside' in sys.argv and (mode not in ('crew','truck','horse','plane') or '--match-headset' not in sys.argv):
        raise ValueError('Exterior starts need a matched vehicle or mount check')
    os.environ['FC_QA_START_OUTSIDE']='1' if '--start-outside' in sys.argv else '0'
    extra=[]
    if '--match-headset' in sys.argv:
        if '--film' in sys.argv:
            raise ValueError('Headset comparison is for private gameplay checks only')
        sys.path.insert(0,str(root/'tools'))
        import headset_candidate as slot
        from headset_report import identity
        slot.preflight()
        slot.idle()
        slot.check()
        target=identity()
        files={Path(rel).name.lower():slot.mod/rel for rel in json.loads(slot.manifest.read_text())
               if rel.lower().endswith('.dll')}
        if len(files)!=10:raise ValueError('Inspect changed plugin list')
        check(files)
        for key,value in target.items():
            if key=='build':os.environ['FC_QA_EXPECTED_DLLS']=json.dumps(value)
            elif key=='plans':os.environ['FC_QA_EXPECTED_PLANS']=json.dumps(value)
            else:os.environ['FC_QA_EXPECTED_'+('XRSIM' if key=='simulator' else key.upper())]=value
        os.environ['FC_QA_PEER_HASHES']=json.dumps({k:slot.digest(p) for k,p in files.items()})
        extra=['--qa-only','--loose-book','--paper-test','--wheel-markers']
    else:
        check()
    os.environ['FC_VAULT_MODE']=mode
    os.environ['FC_VAULT_DIR']=str(Path(sys.argv[1]).resolve())
    if (root/'work/private-playtest').exists():
        raise RuntimeError('QA profile is busy')
    if sha256((game/'nvse_loader.exe').read_bytes()).hexdigest()!='da4204a0e940693a553ce0636a0ac7eb91eb1db149289684676093e01cc9a5eb':
        raise RuntimeError('Unverified alternate executable support')
    data=second_image(original.read_bytes())
    created=False
    try:
        with other.open('xb') as dst:
            created=True
            dst.write(data)
        if other.read_bytes()!=data:raise RuntimeError('Incomplete QA image')
        if extra and mode!='probe':
            # A failed launch must not leave a prior successful exchange as
            # the apparent result of this attempt.
            out=root/'outputs'/('Candidate-Pair-'+mode+'.json')
            pending=out.with_suffix('.tmp')
            pending.write_text(json.dumps(dict(mode=mode,candidate=target,
                testedUtc=datetime.now(timezone.utc).isoformat(timespec='seconds')),indent=2))
            pending.replace(out)
            os.environ['FC_QA_PEER_IDENTITY']=json.dumps(target)
        args='--compact --reduced --raster --sync-test --wrist-candidate --core-candidate --pool-candidate --candidate --two-games'.split()
        return subprocess.call([sys.executable,'-u',str(root/'tests/private-playtest.py'),sys.argv[1],*args,*extra],
            env=dict(os.environ,FC_QA_DISTINCT='1',FC_PAIR_FILM='1' if '--film' in sys.argv else '0',
                     FC_AUDIO_FLOAT='1'),cwd=root)
    finally:
        if created and other.exists() and other.read_bytes()==data:other.unlink()
        if sha256(original.read_bytes()).hexdigest()!=stock:raise RuntimeError('Game changed')
if __name__=='__main__':
    sys.path.insert(0,str(root/'tools'))
    import fc_session
    with fc_session.simulator():
        sys.exit(main())
