"""Stage a hash-checked local TTWVR host beside the existing runnable slots."""
import hashlib
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

MO=Path('D:/TTWVR/Filthy Flashlight')
PLUGIN=Path('NVSE/Plugins/TTWVR.dll')
PATCHES={
    '1.3h2':('TTWVR 1.3','f8d6f2f7be58e604b3332c232acc2d031201dec7a38b6f5466e4bc4f050dcc08',
             'a9df4a0adef2f530a36babfecb405a552a5d540ced1a90bc24d1386271718937',0x6b278aad,0x2207000,653067970),
    '1.3h4':('TTWVR 1.3h4','06987f465a103dece6ea6664d0e2888df1818ae4f8ec6a042122d217c132820b',
             '6fe0011c396cf01390b9d834cc7eb9749874fa858b982a79978346bbd3f18074',0x6b28607c,0x220d000,653092546),
    '1.3.1':('TTWVR 1.3.1','08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908',
             '70e414b01e25715265904179c58d7fdabeb3a730bddf857ab0086ec8d87b4c24',0x6b2af630,0x26a9000,656227218),
}
ENTRIES={'1.3h2':1083,'1.3h4':1083,'1.3.1':1086}
REVISION=os.environ.get('FC_TTR_REVISION','1.3.1')
if REVISION not in PATCHES:raise RuntimeError('Unsupported TTWVR 1.3 patch')
HOST13,HASH13,ARCHIVE,STAMP,IMAGE,SIZE=PATCHES[REVISION]
HASHES={
    '1.2':'31625212d1d9e9a70f427d18435bdc1cf38b7f7c6c5079795f9b21b3fdfc6950',
    '1.3':HASH13,
}
VERSION=os.environ.get('FC_TTR_VERSION','1.2')
if VERSION not in HASHES:raise RuntimeError('Unsupported host version')
HOST=HOST13 if VERSION=='1.3' else 'TTWVR '+VERSION
SUFFIX='' if VERSION=='1.2' else ' '+VERSION
DLL=MO/'mods'/HOST/PLUGIN
EXPECTED=HASHES[VERSION]

def sha(file):
    h=hashlib.sha256()
    with file.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()

def verify_pe(file):
    with file.open('rb') as f:header=f.read(1024)
    offset=struct.unpack_from('<I',header,60)[0]
    if (header[:2]!=b'MZ' or header[offset:offset+4]!=b'PE\0\0' or
        struct.unpack_from('<H',header,offset+4)[0]!=0x14c or
        struct.unpack_from('<I',header,offset+8)[0]!=STAMP or
        struct.unpack_from('<I',header,offset+80)[0]!=IMAGE or
        sha(file)!=HASHES['1.3']):
        raise RuntimeError('Unexpected TTWVR 1.3 plugin')

def stage(file,install=False):
    if sha(file)!=ARCHIVE:raise RuntimeError('Unexpected 1.3 distribution')
    target=MO/'mods'/HOST13
    if target.is_symlink() or target.resolve()!=target:
        raise RuntimeError('Unexpected location')
    with ZipFile(file) as z:
        if len(z.filelist)!=ENTRIES[REVISION] or sum(i.file_size for i in z.filelist)!=SIZE:
            raise RuntimeError('Unexpected distribution contents')
        if 'version='+REVISION not in z.read('meta.ini').decode('ascii').splitlines():
            raise RuntimeError('Expected 1.3 metadata')
        seen=set()
        for i in z.filelist:
            rel=PurePosixPath(i.filename)
            if (i.filename.lower() in seen or '..' in rel.parts or ':' in i.filename or
                '\\' in i.filename or rel.is_absolute() or
                stat.S_ISLNK(i.external_attr>>16) or
                (i.filename!='meta.ini' and not i.filename.startswith(('NVSE/','menus/','meshes/','textures/','music/')))):
                raise RuntimeError('Invalid distribution entry '+i.filename)
            seen.add(i.filename.lower())
        def compare(root):
            verify_pe(root/PLUGIN)
            count=0
            for i in z.filelist:
                if i.is_dir():continue
                p=root/i.filename
                if (root.resolve() not in p.resolve().parents or not p.is_file() or
                    p.stat().st_size!=i.file_size or sha(p)!=hashlib.sha256(z.read(i)).hexdigest()):
                    raise RuntimeError('Preserved different local file '+str(p))
                count+=1
            print('Verified',count,'files, including licenses and all three hosts')
        if target.exists():compare(target)
        elif install:
            with TemporaryDirectory(dir=target.parent,prefix='fc-ttwvr-stage-') as tmp:
                root=Path(tmp)/'TTWVR'
                z.extractall(root)
                compare(root)
                root.rename(target)
        else:
            if z.testzip() is not None:raise RuntimeError('CRC failure')
            print('Verified archive only')
            return
        print(target,sha(target/PLUGIN))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('file',type=Path)
    parser.add_argument('--stage',action='store_true')
    a=parser.parse_args()
    stage(a.file,a.stage)
