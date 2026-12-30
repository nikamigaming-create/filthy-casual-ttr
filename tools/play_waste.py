"""Launch the optional travel profile. Never select it in the regular profile."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import fc_session
import headset_candidate as base

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from wastes.crosscountry.installer import selection,PACKAGE,ESP
NAME='FC The Waste Test'+base.ttr_host.SUFFIX
MOD=base.mo/'mods'/NAME
PROFILE=base.mo/'profiles'/NAME
MARK='.fc-the-waste'
require=base.require

def digest(data):return hashlib.sha256(data).hexdigest()

def preflight(require_package=True):
    base.preflight()
    base.check()
    if require_package:require(PACKAGE.is_file(),'Build the local The Long Haul installer first')
    require(not (base.mod/ESP).exists(),'The base test slot already has a road plugin')
    for file in ('plugins.txt','loadorder.txt'):
        require(ESP.casefold() not in (base.profile/file).read_text().casefold(),'Check base plugin selection')

def check(current=True):
    require((PROFILE/MARK).read_text()==NAME,'Preserving existing profile')
    settings=(PROFILE/'settings.ini').read_text().splitlines()
    require('LocalSaves=true' in settings and 'LocalSettings=true' in settings,'Dedicated saves and settings required')
    for rel in (*base.local_settings,'FilthyCasualPool.ini'):
        require((PROFILE/rel).is_file() and (PROFILE/rel).stat().st_size>0,'Missing local setting '+rel)
    manifest=json.loads((MOD/MARK).read_text())
    require(ESP in manifest,'Missing registered road plugin')
    for key,value in manifest.items():
        file=(MOD/key).resolve()
        require(MOD.resolve() in file.parents and base.digest(file)==value,'Check changed road asset '+key)
    active=[l[1:] for l in (PROFILE/'modlist.txt').read_text(encoding='utf-8-sig').splitlines() if l.startswith('+')]
    official=[l[1:] for l in (base.profile/'modlist.txt').read_text(encoding='utf-8-sig').splitlines() if l.startswith('+')]
    require(active==[NAME,*official] and base.qa['profile'].name not in active,'Check road profile priority')
    for file in ('plugins.txt','loadorder.txt'):
        data=[l.lstrip('*') for l in (PROFILE/file).read_text(encoding='utf-8-sig').splitlines() if l.strip()]
        require(data[-1]==ESP and data.count(ESP)==1 and 'YUPTTW.esm' in data,'Check road plugin order')
    for ext in ('fos','nvse'):
        require((PROFILE/'saves'/('FC_Stocked.'+ext)).stat().st_size>0,'Missing local starter save')
    if current:require({k.as_posix():digest(v) for k,v in selection(True).items()}==manifest,'Stage the current road package')
    print(NAME,len(manifest),'verified files. Local settings and saves.',flush=True)

def stage():
    data=selection(True)
    manifest={p.as_posix():digest(v) for p,v in data.items()}
    if MOD.exists() or PROFILE.exists():
        check(False)
        old=json.loads((MOD/MARK).read_text())
        require(set(old)<=set(manifest),'Review removed expansion files before updating')
        changed={p:v for p,v in data.items() if old.get(p.as_posix())!=manifest[p.as_posix()]}
        if not changed:return
        saved={}
        try:
            for rel,v in changed.items():
                file=MOD/rel
                require(MOD.resolve() in file.resolve().parents,'Invalid output path')
                if rel.as_posix() not in old:require(not file.exists(),'Preserving existing asset '+str(file))
                saved[file]=file.read_bytes() if file.exists() else None
                file.parent.mkdir(exist_ok=True,parents=True)
                file.write_bytes(v)
            saved[MOD/MARK]=(MOD/MARK).read_bytes()
            (MOD/MARK).write_text(json.dumps(manifest,indent=2))
            check()
        except BaseException:
            for f,v in saved.items():
                if v is None:f.unlink(missing_ok=True)
                else:f.write_bytes(v)
            raise
        return
    with tempfile.TemporaryDirectory(dir=ROOT/'work',prefix='fc-waste-') as temp:
        staging=Path(temp)/'mod'
        src=base.profile
        profile=Path(temp)/'profile'
        profile.mkdir()
        for p in src.iterdir():
            if p.is_file() and p.suffix.lower() in ('.ini','.txt'):shutil.copyfile(p,profile/p.name)
        for rel in base.local_settings:
            (profile/rel).parent.mkdir(exist_ok=True)
            shutil.copyfile(src/rel,profile/rel)
        listing=profile/'modlist.txt'
        text=listing.read_text(encoding='utf-8-sig')
        listing.write_text('+'+NAME+'\n'+text,encoding='utf-8')
        for key in ('plugins.txt','loadorder.txt'):
            file=profile/key
            file.write_bytes(file.read_bytes().rstrip()+b'\r\n'+ESP.encode()+b'\r\n')
        (profile/MARK).write_text(NAME)
        (profile/'saves').mkdir()
        for ext in ('fos','nvse'):
            path=Path('saves')/('FC_Stocked.'+ext)
            shutil.copyfile(src/path,profile/path)
        for key,payload in data.items():
            dest=staging/key
            require(staging.resolve() in dest.resolve().parents,'Unexpected mod path')
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(payload)
        (staging/MARK).write_text(json.dumps(manifest,indent=2))
        require(not MOD.exists() and not PROFILE.exists() and os.name=='nt','Preserving existing profile')
        staging.rename(MOD)
        try:profile.rename(PROFILE)
        except BaseException:
            MOD.rename(staging)
            raise

def main():
    p=argparse.ArgumentParser()
    action=p.add_mutually_exclusive_group(required=True)
    for k in ('check','stage','play'):action.add_argument('--'+k,action='store_true')
    args=p.parse_args()
    # The installed profile stays playable after QA scratch and generator
    # inputs have been retired. Only --stage installs a new build over it.
    installed=MOD.exists() or PROFILE.exists()
    preflight(not args.play or not installed)
    if args.check:
        check()
        return 0
    with fc_session.headset() if args.play else fc_session.simulator():
        base.idle()
        if args.play and installed:
            check(False)
        else:
            stage()
            check()
        if not args.play:return 0
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(
             ('SC_TEST_','FC_QA_','FC_TEST_','FC_XRSIM_','BVR_XRSIM_','XR_','SEATED_TEST_','FC_WASTE_'))}
        env.update(XR_RUNTIME_JSON=str(base.runtime),SteamPath='C:/Program Files (x86)/Steam',FC_PROFILE_DIR=str(PROFILE))
        env['PATH']=env['SteamPath']+';'+env['PATH']
        start='FC_The_Waste' if all((PROFILE/'saves'/('FC_The_Waste.'+e)).is_file() for e in ('fos','nvse')) else 'FC_Stocked'
        print('Use Load > '+start+' in '+NAME+'. Save in a fresh slot.',flush=True)
        if start=='FC_Stocked':
            print('Leave the Prospector Saloon. Head north to The Long Haul - Goodsprings - West Pass.\n'
                  'At the fire, use the mailbox to hire a roadster for 75 caps or the radio to walk.',flush=True)
        return subprocess.call([str(base.mo/'ModOrganizer.exe'),'-p',NAME,'Tale of Two Wastelands'],cwd=base.mo,env=env)

if __name__=='__main__':sys.exit(main())
