"""Recreate the optional city and recruitment payload from a disposable profile copy."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
mo=Path("D:/TTWVR/Filthy Flashlight")
mods=mo/"mods"
game=Path("D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data")
work=root/"work/settlement-vr"
work.mkdir(parents=True,exist_ok=True)
donor=Path("D:/TTW/Retired VR data/Previous profiles and mods/mods/WF Addon - TTW")

def invoke(script,*args):
    subprocess.run([sys.executable,root/script,*args],cwd=root,check=True)

if not (donor/"WF Addon - TTW.esp").is_file():
    raise FileNotFoundError(donor)
with TemporaryDirectory(dir=work) as folder:
    profile=Path(folder)
    for p in (mo/"profiles/TTWVR 1.2 - Filthy Flashlight").iterdir():
        if p.is_file() and p.suffix in (".ini",".txt"):
            shutil.copyfile(p,profile/p.name)
    inputs=("--profile",profile,"--mods",mods)
    invoke("settlement-vr/city_plans.py",*inputs,"--game",game,"--dest",work/"qa-city",
           "--ledger",work/"qa-city-ids.json","--report",work/"qa-city.json")
    for name,line in (("modlist.txt","+"+donor.as_posix()),("plugins.txt","WF Addon - TTW.esp")):
        with (profile/name).open("a",encoding="utf-8") as f:
            f.write("\n"+line+"\n")
    invoke("settlement-vr/faction_company.py",*inputs,"--data",game,"--out",work/"qa-company")
invoke("pool-vr/equipment_assets.py","--game-data",game,"--upstream",mods/"Pool Tables Of The Mojave",
       "--output",root/"work/pool-equip-qa")
