"""Independent archive checks. Require the authored build, never open a game data folder."""
import io,struct,sys,subprocess,runpy
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'easy-pete'))
import saloon as s
import dialogue as d
import table_talk as t
import installer
from nif import N
common=runpy.run_path(str(ROOT/'tests/pete-package.py'))
rows=common['rows']
decode=common['read_lip']

def scan(blob):
    seq=list(rows(blob))
    records=dict(seq)
    assert len(records)==len(seq)
    assert records[0][2][b'MAST']==[b'FalloutNV.esm\0']
    assert all(not i or i>>24==1 for i in records)
    _,count,nxt=struct.unpack('<fII',records[0][2][b'HEDR'][0])
    assert nxt==max(records)%0x1000000+1
    # HEDR counts record groups too, but not the TES4 record.
    tags={tag for tag,_,_ in records.values()}
    assert count==len(seq)-1+(len(tags)-1)+sum(tag==b'INFO' for tag,_,_ in records.values())-1
    return records

def dialogue(files,records,entry,actor,stem,text,pete):
    kind,_,fields=records[entry]
    assert kind==b'DIAL' and fields[b'QSTI']==[d.u(d.QUEST)]
    assert fields[b'DATA']==[bytes([0,2 if pete==0 else 0])]
    kind,_,info=records[entry+1]
    assert kind==b'INFO' and info[b'ANAM']==[d.u(actor)]
    assert info[b'NAM1']==[text.encode('cp1252')+b'\0']
    assert struct.unpack('<IfIIIII',info[b'CTDA'][0])==(0,1.,72,actor,0,0,0)
    assert info.get(b'TCLT',[])==([d.u(entry+2),d.u(d.CANCEL)] if 0<=pete<3 else [])
    if pete<0:
        assert b'SCDA' not in info and b'SCRO' not in info
    else:
        assert info[b'SCRO']==[d.u(d.LINE)]*2
        assert [x[-1] for x in info[b'SCDA']]==[ord(str(pete+1)),ord('0')]
    assert fields[b'EDID'][0][:-1].decode().lower() in stem.lower()
    assert f'_{entry+1-0x01000000:08x}_1' in stem
    audio=files[stem+'.ogg']
    assert audio.startswith(b'OggS')
    buf=subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-ar','24000',
        '-ac','1','-f','f32le','pipe:1'],input=audio)
    samples=np.frombuffer(buf,'<f4')
    lip=decode(files[stem+'.lip'])
    duration=len(samples)/24000
    assert .025<np.std(samples)<.34 and abs((len(lip)-4)/25.1-.205-duration)<.04
    assert duration<8 and np.isfinite(samples).all()
    return round(duration,3)

def main():
    digest=s.check(s.OUTPUT)
    with ZipFile(s.OUTPUT) as z:
        for p in z.namelist():
            assert not PurePosixPath(p).is_absolute() and '..' not in PurePosixPath(p).parts
            assert not any(k in p.lower() for k in ['.bsa','.esm','.exe','.fos','.nvse','.log','.pak','.ba2','ttwvr.dll'])
        human=s.selection(z,False)
        full=s.selection(z,True)
        assert not any('easypeasy' in k.lower() for k in human)
        for source in [s.POOL,installer.DLL]:
            dll=full[source]
            entry=int.from_bytes(dll[60:64],'little')
            assert dll[:2]==b'MZ' and dll[entry:entry+6]==b'PE\0\0L\x01'
            assert b'NVSEPlugin_Query' in dll and b'NVSEPlugin_Load' in dll
        assert sum(p.endswith('.dll') for p in full)==2
        for k,v in full.items():
            if k.endswith('.dds'):
                with Image.open(io.BytesIO(v)) as image:image.load()
    labels=N.Data()
    labels.read(io.BytesIO(human[s.labels.mesh]))
    panels=[item for item in labels.get_global_iterator() if isinstance(item,N.NiTriShape)]
    assert len(panels)==5 and all(item.flags&1 for item in panels)
    assert all(item.data.num_vertices==4 and item.data.num_triangles==2 for item in panels)
    data=N.Data()
    data.read(io.BytesIO(full[installer.MESH]))
    nodes=[o.name.decode() for o in data.get_global_iterator() if isinstance(o,N.NiNode)]
    assert all(f'FCEP_{side}Hose{i:02}' in nodes for side in 'LR' for i in range(13))
    assert all('FCEP_'+n in nodes for n in ('Jaw','Head','BrowL','BrowR','Lids','Grin','Gaze'))
    guest=scan(human[t.PLUGIN])
    assert set(guest)=={0,*range(0x01000800,0x01000805),*range(0x01000820,0x01000842)}
    for j in range(3):
        row=guest[0x01000800+j]
        assert row[0]==b'PACK' and row[2][b'PLDT']==[struct.pack('<III',0,0x107D7B,0)]
    assert guest[0x01000803][0]==guest[0x01000804][0]==b'LIGH'
    robot=scan(full[d.PLUGIN])
    assert robot[d.LINE][0]==b'GLOB' and len(robot)==20
    durations=[dialogue(full,robot,d.topic_id_for(i),d.PETE,(d.VOICE/d.stem(i)).as_posix(),text,i)
               for i,(_,_,text) in enumerate(d.MATCH)]
    durations.extend(dialogue(human,guest,t.topic_id(i),t.actor(i),t.path(i).as_posix(),line,-1)
                     for i,(_,_,line,_) in enumerate(t.SUN+t.SHOP))
    print('Seconds of voice',durations)
    assert len(set(full[k] for k in full if k.endswith('.ogg')))==len(durations)==26
    print('PASS off/on',len(human),len(full),'x86, voice, lip, NIF, DDS, form scope, native menus',digest)

if __name__=='__main__':main()
