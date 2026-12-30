"""Inspect effective TTW inventory, recipes and factions using an MO2 profile."""
from pathlib import Path
from collections import Counter
import argparse, json, mmap, struct, zlib

INVENTORY = set("ALCH AMMO ARMO BOOK IMOD KEYM MISC NOTE WEAP".split())
PLACEABLE = {"ACTI","CONT","DOOR","FURN","STAT","MSTT","LIGH"}
WANTED = INVENTORY | PLACEABLE | {"FACT","RCPE"}

def records(plugin, wanted=None):
    wanted = WANTED if wanted is None else wanted
    with plugin.open("rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        pos = 0
        while pos < len(data):
            tag, size, flags, fid = struct.unpack_from("<4sIII",data,pos)
            if tag == b"GRUP":
                if size<24 or pos+size>len(data):
                    raise ValueError(f"Bad group in {plugin}")
                group = data[pos+8:pos+12].decode("ascii","replace")
                pos += size if fid==0 and group not in wanted else 24
                continue
            name = tag.decode("ascii"); end=pos+24+size
            if end>len(data): raise ValueError(f"Bad record in {plugin}")
            if name in wanted or name=="TES4":
                raw=data[pos+24:end]
                if flags & 0x40000:
                    expected=struct.unpack_from("<I",raw)[0]
                    raw=zlib.decompress(raw[4:])
                    if len(raw)!=expected: raise ValueError("Bad compressed record")
                yield name, fid, flags, raw
            pos=end

def fields(data):
    p=0
    while p<len(data):
        tag,n=struct.unpack_from("<4sH",data,p);p+=6
        if tag==b"XXXX":
            if n!=4: raise ValueError("Bad extended length")
            n=struct.unpack_from("<I",data,p)[0];p+=4;tag=data[p:p+4];p+=6
        if p+n>len(data): raise ValueError("Bad field")
        yield tag,data[p:p+n]
        p+=n

def read(profile,mods,game):
    def lines(name):
        return (profile/name).read_text(encoding="utf-8-sig").splitlines()
    sources=[profile.parent.parent/"overwrite"]+[mods/line[1:] for line in lines("modlist.txt") if line.startswith("+")]+[game]
    entries={}
    for name in [s.strip().lstrip("*") for s in lines("plugins.txt") if s.strip() and not s.startswith("#")]:
        file=next((folder/name for folder in sources if (folder/name).is_file()),None)
        if file is None: raise FileNotFoundError(name)
        masters=[]
        def key(fid):
            return f"{masters[fid>>24]}:{fid&0xffffff:06X}"
        for kind,fid,flags,raw in records(file):
            if kind=="TES4":
                masters=[v.rstrip(b"\0").decode("cp1252") for k,v in fields(raw) if k==b"MAST"]+[name]
                continue
            ident=key(fid)
            if flags&0x20:
                entries.pop(ident,None)
                continue
            props=dict(fields(raw))
            label=props.get(b"FULL",b"").rstrip(b"\0").decode("cp1252","replace")
            editor=props.get(b"EDID",b"").rstrip(b"\0").decode("cp1252","replace")
            row={"type":kind,"name":label,"editor":editor}
            if kind=="RCPE":
                row["products"]=[key(struct.unpack("<I",v)[0]) for k,v in fields(raw) if k==b"RCOD"]
            entries[ident]=row
    products={item for r in entries.values() for item in r.get("products",[])}
    inventory={k:r for k,r in entries.items() if r["type"] in INVENTORY}
    return {"profile":profile.name,"record_counts":dict(sorted(Counter(r["type"] for r in entries.values()).items())),
            "inventory_form_count":len(inventory),"inventory_forms_with_native_recipe":len(products&inventory.keys()),
            "inventory_without_existing_recipe":sorted(k for k in inventory if k not in products),
            "factions":{k:v for k,v in entries.items() if v["type"]=="FACT"},
            "note":"Base record counts include quest, hidden and technical forms. Faction records include internal groups."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("profile","mods","game","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    args=p.parse_args()
    result=read(args.profile,args.mods,args.game)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print({k:result[k] for k in ("profile","record_counts","inventory_form_count","inventory_forms_with_native_recipe")})
