"""Set up or play the regular public flashlight in its own local MO2 profile."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from zipfile import ZipFile
import fc_session

mo = Path('D:/TTWVR/Filthy Flashlight')
name = 'Filthy Flashlight 1.1.0 - TTWVR 1.3.1'
mod = mo/'mods'/name
profile = mo/'profiles'/name
source = mo/'profiles/FC Headset Test 1.3'
archive = Path(__file__).resolve().parents[1]/'outputs/Filthy-Flashlight-TTWVR-1.3.1.zip'
runtime = Path('C:/Program Files/Virtual Desktop Streamer/OpenXR/virtualdesktop-openxr-32.json')
save = mo/'profiles/TTWVR 1.2 - Filthy Flashlight/saves/Save 2   Courier  Goodsprings  00 19 44.fos'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def install():
    require(not profile.exists() and not mod.exists(), 'Existing installation left untouched')
    require(hashlib.sha256(archive.read_bytes()).hexdigest() ==
            'd6b880320e7558e607862dcf84fbbd0e551e2054ee517bec2e3ed9b642c99a76', 'Wrong release')
    mods = (source/'modlist.txt').read_text('utf-8-sig').splitlines()
    active = [s[1:] for s in mods[mods.index('+TTWVR LOD Medium'):] if s.startswith('+')]
    require(all((mo/'mods'/k).is_dir() for k in active) and len(active)==15, active)
    plugins = (source/'plugins.txt').read_text('utf-8-sig').splitlines()
    base = plugins[1:plugins.index('YUPTTW.esm')+1]
    masters = re.findall(rb'\|([^|\\\x00]{1,70}\.es[mp])',save.read_bytes(),re.I)
    require([s.decode() for s in masters]==base and save.with_suffix('.nvse').is_file(), masters)
    mod.mkdir()
    with ZipFile(archive) as z:
        z.extractall(mod)
        require(all((mod/n).read_bytes()==z.read(n) for n in z.namelist()),'Install mismatch')
    (profile/'saves').mkdir(parents=True)
    for n in ['Fallout.ini','FalloutPrefs.ini','FalloutCustom.ini','settings.ini','archives.txt','savepath.ini']:
        shutil.copyfile(source/n,profile/n)
    for ext in ['.fos','.nvse']:
        shutil.copyfile(save.with_suffix(ext),profile/'saves'/('Flashlight_Goodsprings'+ext))
    def write(n, rows):
        (profile/n).write_bytes(('\r\n'.join(rows)+'\r\n').encode('utf-8'))
    write('modlist.txt',[mods[0],'+'+name]+['+'+k for k in active]+
          ['-'+p.name for p in (mo/'mods').iterdir() if p.is_dir() and p!=mod and p.name not in active])
    for n in ['plugins.txt','loadorder.txt']:
        write(n,[plugins[0],*base,'TTWVR LOD.esp'])


def check(name=name, start='Flashlight_Goodsprings'):
    require(runtime.is_file() and (mo/'ModOrganizer.exe').is_file(),'Missing Virtual Desktop or MO2')
    settings=(mo/'profiles'/name/'settings.ini').read_text().splitlines()
    require({'LocalSaves=true','LocalSettings=true'}<=set(settings),'Use local settings and saves')
    require(hashlib.sha256((mo/'mods/TTWVR 1.3.1/NVSE/Plugins/TTWVR.dll').read_bytes()).hexdigest()==
            '08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908','Unexpected TTWVR version')
    print(name, 'ready. Load '+start+'.',flush=True)


def play(name=name):
    """Start one profile in the headset. Waits for any other New Vegas to close. Returns the exit code of MO2."""
    with fc_session.headset():
        while 'falloutnv.exe' in subprocess.check_output(['tasklist','/fi','imagename eq FalloutNV.exe'],text=True).lower():
            print('Waiting for Fallout New Vegas to exit...',flush=True)
            time.sleep(5)
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(
            ('SC_TEST_', 'FC_QA_', 'FC_TEST_', 'FC_XRSIM_', 'BVR_XRSIM_', 'XR_', 'SEATED_TEST_'))}
        env.update(XR_RUNTIME_JSON=str(runtime),SteamPath='C:/Program Files (x86)/Steam',FC_PROFILE_DIR=str(mo/'profiles'/name))
        env['PATH']=env['SteamPath']+';'+env['PATH']
        return subprocess.call([str(mo/'ModOrganizer.exe'),'-p',name,'Tale of Two Wastelands'],cwd=mo,env=env)


if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        install()
    check()
    if sys.argv[1:]==['--play']:
        sys.exit(play())
