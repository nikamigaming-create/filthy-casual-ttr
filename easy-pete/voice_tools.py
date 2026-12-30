"""Download only the pinned, data-only local synthesis model into the ignored build slot."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hashlib import sha256,sha1
import requests
import time

REPO='Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
REV='5ecdb67327fd37bb2e042aab12ff7391903235d3'
ROOT=Path(__file__).resolve().parents[1]/'build/pete-voice-tools/design'
FILES={'README.md','config.json','generation_config.json','merges.txt','model.safetensors','preprocessor_config.json',
       'speech_tokenizer/config.json','speech_tokenizer/configuration.json','speech_tokenizer/model.safetensors',
       'speech_tokenizer/preprocessor_config.json','tokenizer_config.json','vocab.json'}

def fetch(meta):
    name=meta['rfilename']
    if name not in FILES:return
    path=ROOT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    n=meta['size']
    if 'lfs' in meta:
        h=sha256()
        expected=meta['lfs']['sha256']
    else:
        h=sha1(b'blob '+str(n).encode()+b'\0')
        expected=meta['blobId']
    for trial in range(4):
        old=path.stat().st_size if path.exists() else 0
        if old==n:break
        try:
            url=f'https://huggingface.co/{REPO}/resolve/{REV}/{name}'
            with requests.get(url,stream=True,timeout=(18,120),headers={'Range':f'bytes={old}-'} if old else {}) as r:
                r.raise_for_status()
                with path.open('ab' if old and r.status_code==206 else 'wb') as f:
                    for chunk in r.iter_content(1<<20):
                        if f.tell()+len(chunk)>n:raise ValueError('Size mismatch')
                        f.write(chunk)
        except requests.RequestException as error:
            if trial==3:raise RuntimeError(name+' unavailable') from None
            print(name,'retry',trial+1,type(error).__name__,flush=True)
            time.sleep(trial+1)
    assert path.stat().st_size==n
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    if h.hexdigest()!=expected:raise RuntimeError('Digest mismatch for '+name)
    print(name,n,'verified',flush=True)

if __name__=='__main__':
    data=requests.get(f'https://huggingface.co/api/models/{REPO}/revision/{REV}?blobs=true',timeout=35)
    data.raise_for_status()
    info=data.json()
    wanted=[m for m in info['siblings'] if m['rfilename'] in FILES]
    assert info['sha']==REV and len(wanted)==len(FILES) and sum(m['size'] for m in wanted)<4_530_000_000
    with ThreadPoolExecutor(4) as workers:list(workers.map(fetch,wanted))
