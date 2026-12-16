"""Install the verified local preset into the existing Filthy MO2 entry."""
import argparse
import os
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = set("Readme Reference Flashlight FieldRuntime Grip Height Walking Recipes Bottles GameCore GameInput WeaponWheel ConsumableWheel FingerGestures FilthyMenu ControllerRemapping GroundVehicles".split())
CAR = "Uhmatt Drivable Cars 8b"


def atomic_write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        staging = Path(temp.name)
        temp.write(data)
    try:
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def ordered_profile(path, name, before=None):
    data=path.read_bytes()
    lines=data.splitlines(keepends=True)
    line=name.encode()
    present=[l.strip() for l in lines]
    if line in present:
        if present.count(line)!=1:raise ValueError(f"Repeated {name} in {path}")
        return data
    if line.startswith(b"+") and b"-"+line[1:] in present:
        index=present.index(b"-"+line[1:]);lines[index]=line+b"\r\n"
    elif before:
        lines.insert(present.index(before.encode()),line+b"\r\n")
    else:
        if lines and not lines[-1].endswith(b"\n"):lines[-1]+=b"\r\n"
        lines.append(line+b"\r\n")
    return b"".join(lines)


def install(mo, source, apply):
    mods=mo/"mods"; addon=mods/"Filthy Flashlight";profile=mo/"profiles/TTWVR 1.2 - Filthy Flashlight"
    car=mods/CAR
    if not (addon/"NVSE/Plugins/SeatedControls.dll").is_file() or not (profile/"modlist.txt").is_file():
        raise ValueError("Expected existing Filthy install and play profile")
    if not (source/"UmDrivingVIIIb.esp").is_file():raise ValueError("Missing Uhmatt source")
    changes={}
    with ZipFile(ROOT/"outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip") as z:
        if z.testzip():raise ValueError("Bad archive CRC")
        for name in z.namelist():
            f,rel=name.split("/",1)
            if f not in FOLDERS:continue
            path=addon/rel
            if not path.resolve().is_relative_to(addon.resolve()):raise ValueError(name)
            if path.exists() and path.suffix.lower()==".ini":continue
            data=z.read(name)
            if not path.exists() or data!=path.read_bytes():changes[path]=data
    for filename,name,before in (("modlist.txt","+"+CAR,"+TTWVR 1.2"),("plugins.txt","UmDrivingVIIIb.esp",None),("loadorder.txt","UmDrivingVIIIb.esp",None)):
        path=profile/filename;data=ordered_profile(path,name,before)
        if data!=path.read_bytes():changes[path]=data
    dependencies=[]
    for src in source.rglob("*"):
        if not src.is_file():continue
        dest=car/src.relative_to(source)
        if not dest.resolve().is_relative_to(car.resolve()):raise ValueError(dest)
        if not dest.exists():dependencies.append((src,dest))
        elif not os.path.samefile(src,dest) and src.read_bytes()!=dest.read_bytes():raise ValueError(f"Existing Uhmatt file differs: {dest}")
    print(f"{len(changes)} Filthy/profile updates, {len(dependencies)} local dependency files")
    if not apply:return
    old={path:path.read_bytes() if path.exists() else None for path in changes}
    added=[];updated=[]
    created_dirs=set()
    def prepare_parent(path):
        parent=path.parent
        while not parent.exists():
            created_dirs.add(parent)
            parent=parent.parent
        path.parent.mkdir(parents=True,exist_ok=True)
    try:
        for src,dest in dependencies:
            prepare_parent(dest)
            if src.suffix.lower()==".ini":shutil.copy2(src,dest)
            else:os.link(src,dest)
            added.append(dest)
        for path,data in changes.items():
            prepare_parent(path)
            atomic_write(path,data);updated.append(path)
            if path.read_bytes()!=data:raise IOError(path)
    except BaseException:
        for path in reversed(updated):
            if old[path] is None:path.unlink(missing_ok=True)
            else:atomic_write(path,old[path])
        for path in reversed(added):path.unlink(missing_ok=True)
        for directory in sorted(created_dirs,key=lambda d:len(d.parts),reverse=True):
            if directory.exists() and not any(directory.iterdir()):directory.rmdir()
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    install(Path("D:/TTWVR/Filthy Flashlight"),Path("D:/TTW/Retired VR data/Previous profiles and mods/mods")/CAR,args.apply)
