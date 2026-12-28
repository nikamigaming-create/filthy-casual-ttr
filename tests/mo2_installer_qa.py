'''Native MO2 2.5.2 FOMOD check. Creates a disposable portable instance.
The fixture uses an empty game directory and synthetic masters. Never launch a game.
May only run on its own with all other organizers closed. See docs/DEVELOPMENT.md.
'''
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import time
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from usvfs_launch import STARTUPINFOW,PROCESS_INFORMATION

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from terminal_installer import OUT
from fc_catalog import MODS,MASTER_SET,choose,folders,choice_name
from fc_fomod import CONFIG,file_map,resolve_files,require
import installer
WORK=ROOT/'work/mo2-qa'
APP=WORK/'app'
MO=installer.slot.mo
PROFILE=APP/'profiles/FC Installer QA'

def install_set(route,choices,active):
    import fc_player
    pick=fc_player.choose if OUT==fc_player.OUT else choose
    with ZipFile(OUT) as z:
        expected=resolve_files(file_map(z.namelist()),folders(pick(route,choices,active)))
        labels=[i.get('name') for i in ET.fromstring(z.read(CONFIG)).iter('plugin')]
    return expected,labels

def mock_plugin(name):
    # An authored, empty header for dependency resolution. No game records.
    fields=struct.pack('<4sHfII',b'HEDR',12,1.34,0,0x800)
    return struct.pack('<4s5I',b'TES4',len(fields),int(name.endswith('.esm')),0,0,15)+fields

def prepare(route,choices,active,*,owner="",test_back=False,preview=False):
    require(WORK.resolve()==WORK and not WORK.exists(),'Scratch occupied')
    require(not (ROOT/'work/package-qa').exists(),'Close private game first')
    require(not 'modorganizer.exe' in subprocess.check_output(['tasklist','/fi','IMAGENAME eq ModOrganizer.exe'],text=True).lower(),'MO2 running')
    expected,labels=install_set(route,choices,active)
    WORK.mkdir()
    (WORK/'.fc-local-qa').write_text(owner,encoding='ascii')
    for p in [APP/'dlls',APP/'plugins',APP/'mods',APP/'overwrite',APP/'downloads',APP/'webcache',PROFILE/'saves',
              WORK/'game/Data',WORK/'temp',WORK/'local',WORK/'roaming']:p.mkdir(parents=True,exist_ok=True)
    for p in MO.iterdir():
        if p.name in ('ModOrganizer.exe','helper.exe','QtWebEngineProcess.exe','portable.txt') or p.suffix.lower()=='.dll':
            shutil.copyfile(p,APP/p.name)
    for name in ('dlls','resources','platforms','plugins/plugin_python','styles','stylesheets'):
        shutil.copytree(MO/name,APP/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ('game_falloutNV','installer_fomod','installer_quick','installer_manual'):
        rel='plugins/'+name+'.dll'
        shutil.copyfile(MO/rel,APP/rel)
    shutil.copyfile(ROOT/'tests/fixtures/fc_installer_review.py',APP/'plugins/fc_installer_review.py')
    # FalloutNV.exe is only a path sentinel for game discovery in this test.
    (WORK/'game/FalloutNV.exe').touch()
    (WORK/'game/FalloutNVLauncher.exe').touch()
    gamepath=str(WORK/'game').replace('\\','\\\\')
    text=('[General]\ngameName=New Vegas\ngame_edition=Steam\ngamePath=@ByteArray('+gamepath+')\n'
          'selected_profile=@ByteArray(FC Installer QA)\nversion=2.5.2\nfirst_start=false\nbackup_install=false\n'
          'show_splash=false\n[Settings]\nprofile_local_saves=true\nprofile_local_inis=true\ncheck_for_updates=false\n'
          'automatic_archive_invalidation=false\nlanguage=en\n[Plugins]\n')
    (APP/'ModOrganizer.ini').write_text(text,encoding='utf-8')
    (PROFILE/'settings.ini').write_text('[General]\nLocalSaves=true\nLocalSettings=true\nArchiveInvalidation=false\n')
    for ini in ('Fallout.ini','FalloutPrefs.ini','FalloutCustom.ini','GECKCustom.ini','GECKPrefs.ini'):(PROFILE/ini).write_text('[General]\n')
    records=['FalloutNV.esm',*sorted(active,key=lambda s:(s.endswith('.esp'),s))]
    for name in records:(WORK/'game/Data'/name).write_bytes(mock_plugin(name))
    (PROFILE/'modlist.txt').write_text('# FC Installer QA\n')
    for name in ('plugins.txt','loadorder.txt'):(PROFILE/name).write_text('\n'.join(records)+'\n')
    spec=dict(file=str(OUT),route=route,testBack=test_back,choices=[choice_name(n) for n in choices],labels=labels)
    spec['expanded']='Expanded' if 'Expanded' in labels else 'Expanded with active mods'
    if preview:
        require(route=='custom' and 'View upcoming projects' in labels,'Missing roadmap switch')
        spec['choices'].append('View upcoming projects')
        spec['locked']=[s for s in labels if s.startswith('[X] ')]
        require(len(spec['locked'])==len(installer.LOCKED)>0,'Review roadmap list')
    (WORK/'spec.json').write_text(json.dumps(spec))
    with ZipFile(OUT) as z:
        projected=sum(z.getinfo(p).file_size for p in expected.values())
    projected+=sum(p.lstat().st_size for d in (WORK,ROOT/'work/release-audit') for p in d.rglob('*'))
    require(projected<850_000_000,'MO2 scratch estimate too large')
    print('Isolated MO2',route,'expected',len(expected),'projected MB',projected//1000000,flush=True)
    return expected

def run():
    for k,path in [('LOCALAPPDATA','local'),('APPDATA','roaming'),('TEMP','temp'),('TMP','temp'),('FC_MO_QA','')]:
        os.environ[k]=str(WORK/path)
    os.environ.update(PYTHONDONTWRITEBYTECODE='1',QT_AUTO_SCREEN_SCALE_FACTOR='0',QT_SCALE_FACTOR='1')
    os.environ.pop('PYTHONPATH',None)
    os.environ.pop('PYTHONHOME',None)
    user=c.WinDLL('user32',use_last_error=True)
    kernel=c.WinDLL('kernel32',use_last_error=True)
    user.CreateDesktopW.restype=w.HANDLE
    deskname='FC_Installer_'+str(os.getpid())
    desktop=user.CreateDesktopW(deskname,None,None,0,0x01ff,None)
    if not desktop:raise c.WinError(c.get_last_error())
    si=STARTUPINFOW()
    si.cb=c.sizeof(si)
    si.lpDesktop=deskname
    pi=PROCESS_INFORMATION()
    exe=str(APP/'ModOrganizer.exe')
    line=c.create_unicode_buffer('"'+exe+'"')
    try:
        if not kernel.CreateProcessW(exe,line,None,None,False,0,None,str(APP),c.byref(si),c.byref(pi)):
            raise c.WinError(c.get_last_error())
        print('MO2 fixture PID',pi.dwProcessId,flush=True)
        kernel.CloseHandle(w.HANDLE(pi.hThread))
        handle=w.HANDLE(pi.hProcess)
        try:
            timeout=100
            started=time.perf_counter()
            while kernel.WaitForSingleObject(handle,1000)==258:
                if time.perf_counter()-started>timeout:
                    # Only the test process created here, on the private desktop.
                    if not kernel.TerminateProcess(handle,125):raise c.WinError(c.get_last_error())
                    kernel.WaitForSingleObject(handle,10000)
                    raise RuntimeError('Isolated MO2 timed out')
            code=w.DWORD()
            if not kernel.GetExitCodeProcess(handle,c.byref(code)):raise c.WinError(c.get_last_error())
            require(code.value==0,f'MO2 exited {code.value:#x}')
        finally:
            kernel.CloseHandle(handle)
    finally:
        user.CloseDesktop(w.HANDLE(desktop))

def inspect(expected):
    reports=[json.loads(s) for s in (WORK/'events.jsonl').read_text(encoding='utf8').splitlines()]
    require(not any(r['event']=='error' for r in reports),'MO2 QA plugin reported a failure')
    report=next(r for r in reports if r['event']=='installed')
    folder=(APP/'mods'/report['name']).resolve()
    require(folder.parent==APP/'mods' and folder.is_dir(),'Install went outside the QA folder')
    files={p.relative_to(folder).as_posix().casefold():p for p in folder.rglob('*') if p.is_file() and p.name!='meta.ini'}
    diff={'missing':sorted(set(expected)-set(files)),'extra':sorted(set(files)-set(expected)),'changed':[]}
    with ZipFile(OUT) as z:
        for k in set(files)&set(expected):
            if files[k].read_bytes()!=z.read(expected[k]):diff['changed'].append(k)
    result=dict(archive=hashlib.sha256(OUT.read_bytes()).hexdigest(),files=len(files),pages=report['pages'],**diff)
    (WORK/'comparison.json').write_text(json.dumps(result,indent=2))
    print(str(result)[:640])
    require(not any(diff.values()),'Real MO2 payload differs from catalog')
    print('MO2 install verified')

if __name__=='__main__':
    route=sys.argv[1]
    choices=sys.argv[2:]
    active=set(MASTER_SET) if '--masters' in choices else set()
    if active:choices.remove('--masters')
    require(route in ('quick','extended','custom') and set(choices)<=MODS.keys(),'Invalid route or choice')
    expected=prepare(route,choices,active)
    run()
    inspect(expected)
