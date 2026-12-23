"""Validate the installed checkbox, new dialogue, lip compression and game media."""
import io
from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'easy-pete'))
import installer
import dialogue as d
from nif import N


def rows(blob):
    off=0
    while off<len(blob):
        tag,size,flags,fid,_,version,_=struct.unpack_from('<4sIIIIHH',blob,off)
        if tag==b'GRUP':
            assert 24<=size<=len(blob)-off
            yield from rows(blob[off+24:off+size])
            off+=size
        else:
            assert version==15 and 0<=size<=len(blob)-off-24
            body=blob[off+24:off+24+size]
            off+=24+size
            items={}
            while body:
                key,n=struct.unpack_from('<4sH',body)
                assert n<=len(body)-6
                items.setdefault(key,[]).append(body[6:6+n])
                body=body[6+n:]
            yield fid,(tag,flags,items)


def read_lip(blob):
    version,size,compressed=struct.unpack_from('<3I',blob)
    assert (version,compressed)==(1,1) and 24<size<100000
    raw=bytearray()
    off=12
    while off<len(blob):
        if blob[off]:
            raw.append(blob[off])
            off+=1
        else:
            count=struct.unpack_from('<H',blob,off+1)[0]
            assert 0<count<=size-len(raw)
            raw.extend(bytes(count))
            off+=3
    frames,flags=struct.unpack_from('<II',raw)
    assert flags==0 and size==len(raw)+16 and 4<frames<200
    weights=np.frombuffer(raw,dtype='<f4',offset=8).reshape(frames,33)
    assert np.isfinite(weights).all() and np.min(weights)>=0 and np.max(weights)<=1.01
    assert np.max(weights[:,:16])>.45 and np.max(weights[-1])==0
    return weights


def check(use_package=False):
    from pete_archive import packaged
    with (packaged(installer) if use_package else ZipFile(installer.OUTPUT)) as archive,ZipFile(installer.BASE) as base:
        assert archive.testzip() is None
        files=installer.selection(archive,True)
        expected=installer.assets()
        assert set(files)==set(expected) and installer.selection(archive,False)=={}
        # The archived DLL has its own recorded digest. Compare every other
        # authored file to the current content, including the full voice set.
        compare=set(files)-{installer.DLL} if use_package else set(files)
        assert all(files[key]==expected[key] for key in compare)
        if not use_package:
            assert archive.read('GameCore/'+installer.CORE)==(root/'build/easy-pete-core/SeatedControls.dll').read_bytes()
        ignored={installer.CONFIG,installer.INFO,'GameCore/'+installer.CORE}
        for name in set(base.namelist())-ignored:
            assert archive.read(name)==base.read(name),name
        extras=set(archive.namelist())-set(base.namelist())
        assert extras=={installer.KEY+'/'+file for file in files}|{installer.IMAGE,'Readme/docs/Easy-Peasy-Robot.txt'}
        for raw in (archive.read('GameCore/'+installer.CORE),files[installer.DLL]):
            pe=int.from_bytes(raw[60:64],'little')
            assert raw[:2]==b'MZ' and raw[pe:pe+6]==b'PE\0\0L\x01'
            assert b'NVSEPlugin_Query' in raw and b'NVSEPlugin_Load' in raw
    contents=list(rows(files[d.PLUGIN]))
    records=dict(contents)
    assert len(records)==len(contents)==10
    assert records[0][2][b'MAST']==[b'FalloutNV.esm\0']
    assert set(records)=={0,*range(0x01000800,0x01000809)}
    assert records[d.LINE][0]==b'GLOB' and records[d.LINE][2][b'FLTV']==[bytes(4)]
    for i,(topic,prompt,answer) in enumerate(d.OPTIONS):
        fid=0x01000800+2*i
        kind,flags,fields=records[fid]
        assert kind==b'DIAL' and fields[b'DATA']==[bytes([0,2 if i==0 else 0])]
        assert fields[b'QSTI']==[d.u(d.QUEST)] and fields[b'FULL'][0].rstrip(b'\0').decode()==prompt
        kind,flags,items=records[fid+1]
        assert kind==b'INFO' and flags==0x2000 and items[b'ANAM']==[d.u(d.PETE)]
        assert items[b'NAM1'][0].rstrip(b'\0').decode()==answer
        assert struct.unpack('<IfIIIII',items[b'CTDA'][0])==(0,1.,72,d.PETE,0,0,0)
        assert items.get(b'TCLT',[])==([d.u(fid+2),d.u(d.CANCEL)] if i<3 else [])
        assert items[b'SCRO']==[d.u(d.LINE)]*2
        assert [x[-1] for x in items[b'SCDA']]==[ord(str(i+1)),ord('0')]
        path=(d.VOICE/d.stem(i)).as_posix()
        ogg=files[path+'.ogg']
        assert ogg.startswith(b'OggS')
        pcm=subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-ar','24000',
            '-ac','1','-f','f32le','pipe:1'],input=ogg)
        voice=np.frombuffer(pcm,dtype='<f4')
        lip=read_lip(files[path+'.lip'])
        duration=len(voice)/24000
        assert np.std(voice)>.025 and abs((len(lip)-4)/25.1-.205-duration)<.04
        print(topic,round(duration,3),'s',len(lip),'native speech frames')
    model=N.Data()
    model.read(io.BytesIO(files[installer.MESH]))
    nodes=[n.name.decode() for n in model.get_global_iterator() if isinstance(n,N.NiNode)]
    assert len(nodes)==len(set(nodes))==55
    assert all(f'FCEP_{side}Hose{i:02}' in nodes for side in 'LR' for i in range(13))
    assert all('FCEP_'+n in nodes for n in ('Head','Jaw','Lids','Grin','BrowL','BrowR','Gaze'))
    assert 'FC_DialogueCrown' in nodes
    for file,data in files.items():
        if file.endswith('.dds'):
            with Image.open(io.BytesIO(data)) as im:
                assert im.size in ((64,64),(256,256),(384,384))
                im.load()
    print('PASS: off / on, base payload, x86, actor scope, branches, NIF, DDS, Ogg, LIP')
    print('Tested SHA-256',installer.digest(installer.OUTPUT))


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--packaged',action='store_true',help='Test the recorded standalone ZIP independently of rebuilt DLLs')
    check(cli.parse_args().packaged)
