"""Build local construction patterns from the winning TTW profile records."""
import argparse
import csv
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import shutil
import struct
import sys
from collections import Counter, defaultdict

from catalog_coverage import fields, records
from free_build import add_free_catalog, write_fort_builder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pool-vr"))
from equipment_assets import BSA, group, record, sub, z

ESP = "Filthy City Plans.esp"
TYPES = {"STAT","CONT","ACTI","MSTT","DOOR","FURN","SCOL"}
CATEGORIES = {
    "Shelters": r"shack|bungalow|trailer|greenhouse|quonset|tent|lean.?to|awning",
    "Street works": r"bridge|boardwalk|sidewalk|catwalk|pavement|roadbarrier|guardrail|streetlight",
    "Boundaries": r"fence|gate|barricade|sandbag|palisade|watchtower",
    "Structure": r"pillar|column|roof|floor|wall|stair|ladder|ramp|platform|supportbeam",
    "Furnishings": r"table|bench|shelf|shelv|cabinet|desk|counter|cupboard|chair|bookcase|wardrobe",
    "Utilities": r"generator|waterpump|watertank|workbench|conduit|antenna|radiotower|utilitypole",
    "Trade and signs": r"market|stall|vending|sign|kiosk|billboard",
    "Storage": "",
    "Vaults": r"^v(?:rm|hl|dn|gear|vault)|vault",
    "Casino": r"casino|blackjack|roulette|slotmachine|poker|cardtable|craps",
    "Buildings": r"skyscraper|highrise|apartment|tenement|building|factory|warehouse|school|townhouse|motel|hotel|storefront|officeblock|hangar|church|townhall|farmhouse",
    "Landmarks": "",
    "Architecture": "",
    "Interior kits": "",
    "Structures": "",
    "Scenery": "",
}
SKIP = re.compile(r"marker|collision|trigger|invisible|lod[0-9._\\]|occlud|skybox|effect|rubblepilecoll|destroyedstage")
U32 = struct.Struct("<I").pack


def decode(raw):
    return raw.rstrip(b"\0").decode("cp1252", "replace")


def profile_inputs(profile, mods, data):
    lines = (profile / "modlist.txt").read_text(encoding="utf-8-sig").splitlines()
    roots = [profile.parent.parent / "overwrite", *(mods / l[1:] for l in lines if l.startswith("+")), data]
    names = (profile / "plugins.txt").read_text(encoding="utf-8-sig").splitlines()
    starred = any(l.startswith("*") for l in names)
    plugins = []
    for line in names:
        name = line.lstrip("*").strip()
        if not name or name.startswith("#") or (starred and not line.startswith("*")) or name.casefold() == ESP.casefold():
            continue
        path = next((p / name for p in roots if (p / name).is_file()), None)
        if path is None:
            raise FileNotFoundError(name)
        plugins.append(path)
    return roots, plugins


def construction_cost(category, bounds):
    # OBND is in game units. Charge panels by surface, shells by footprint
    # and height, and equipment by complexity. One unit of scrap is the minimum.
    import math
    box=struct.unpack("<6h",bounds)
    h,w,l=[max(1,box[i+3]-box[i])/128 for i in (2,0,1)]
    surface=w*l+h*(w+l)
    if category in ("Buildings","Shelters","Landmarks","Architecture","Structures"):
        return min(999,math.ceil(6+surface+max(0,h/2-1)*w*l*.5))
    base={"Casino":6,"Storage":3,"Vaults":5,"Utilities":5,"Furnishings":2}.get(category,1)
    return min(999,base+int(surface*(.8 if category=="Vaults" else .45)))


def collect(plugins,audit=None):
    effective = {}
    for path in plugins:
        for tag, form, flags, payload in records(path, TYPES):
            values = dict(fields(payload))
            if tag == "TES4":
                masters = [decode(v) for k, v in fields(payload) if k == b"MAST"] + [path.name]
                continue
            key = (masters[form >> 24].casefold(), form & 0xffffff)
            effective.pop(key, None)
            if flags & 0x20 or b"MODL" not in values:
                continue
            model = decode(values[b"MODL"]).replace("/", "\\")
            if model.lower().startswith("meshes\\"):
                model = model[7:]
            model_path=PureWindowsPath(model)
            if not model.lower().endswith(".nif") or model_path.anchor or ".." in model_path.parts:
                continue
            effective[key]=(tag,model,values.get(b"OBND",b""),decode(values.get(b"EDID",b"")))
    unique={}
    for key,(source,model,bounds,editor) in sorted(effective.items()):
        # Only copy the appearance. Never import a quest script, animated
        # door destination, furniture interaction or a populated inventory.
        tag="CONT" if source=="CONT" else "STAT"
        name=model.casefold()
        ident=(tag,name)
        if ident in unique and source!=tag:continue
        if audit is not None:audit[ident]=[model,source,editor,"%s:%06X"%key,"technical"]
        if SKIP.search(name) or name.startswith(("weapons\\","effects\\","markers\\","creatures\\")):continue
        if len(bounds)!=12:
            if audit is not None:audit[ident][-1]="missing bounds"
            continue
        dims = struct.unpack("<6h", bounds)
        extent = max(dims[i + 3] - dims[i] for i in range(3))
        stem=PureWindowsPath(model).stem
        category = "Storage" if tag == "CONT" else next(
            (k for k in ("Vaults","Casino","Buildings") if re.search(CATEGORIES[k],stem,re.I)), None)
        if not category:
            category=next((k for k,pattern in CATEGORIES.items() if pattern and re.search(pattern,stem,re.I)),None)
        # Names sort the menu, never decide eligibility. Keep the original
        # palette order and IDs while admitting unnamed kits and huge shells.
        folders=set(PureWindowsPath(name).parts[:-1])
        if not category:
            if "architecture" in folders:category="Landmarks" if extent>=1000 else "Architecture"
            elif "dungeons" in folders or "interiors" in folders:category="Interior kits"
            elif extent>=500 or source in ("DOOR","SCOL"):category="Structures"
            else:category="Scenery"
        unique[ident]=(tag,model,category,bounds,extent)
        if audit is not None:audit[ident][-1]="no collision or missing mesh"
    return unique


class Meshes:
    """Keep archive handles open only during import. Loose winning meshes take priority."""
    def __init__(self, roots, profile, plugins):
        self.roots = roots
        self.files = {}
        self.loose = {}
        self.archives = []
        archives = {}
        for root in roots:
            directory = root / "meshes"
            if directory.is_dir():
                for path in directory.rglob("*.nif"):
                    self.loose.setdefault(str(path.relative_to(root)).lower(), path)
            for path in root.glob("*.bsa"):
                archives.setdefault(path.name.casefold(), path)
        archive_file = profile / "archives.txt"
        if archive_file.is_file():
            order = archive_file.read_text(encoding="utf-8-sig").splitlines()
        else:
            import configparser
            ini = configparser.ConfigParser(strict=False, interpolation=None)
            ini.read([profile / "Fallout.ini", profile / "FalloutCustom.ini"], encoding="utf-8-sig")
            order = ini.get("Archive", "sArchiveList", fallback="").split(",")
            for plugin in plugins:
                stem = plugin.stem.casefold()
                order.extend(n for n in archives if n == stem + ".bsa" or n.startswith(stem + " - "))
        for name in dict.fromkeys(n.strip().casefold() for n in reversed(order)):
            path = archives.get(name)
            if not path or any(x in name for x in ("texture", "sound", "voice", "misc.bsa")):
                continue
            reader = BSA(path)
            self.archives.append(reader)
            for entry in reader.entries:
                if entry.startswith("meshes\\") and entry.endswith(".nif"):
                    self.files.setdefault(entry, reader)

    def solid(self, model):
        name = "meshes\\" + model.lower()
        loose = self.loose.get(name)
        if loose:
            raw = loose.read_bytes()
        elif name in self.files:
            raw = self.files[name].read(name)
        else:
            return False
        return b"bhkCollisionObject" in raw and b"bhkRigidBody" in raw

    def close(self):
        for archive in self.archives:
            archive.f.close()


def form_ids(keys, ledger):
    # Keep occupied slots even when a source mod is disabled. Never redirect a saved ref.
    # Fresh profiles share the published ID assignments. Upgrades retain their
    # own allocation history, including slots reserved for removed mods.
    source = ledger if ledger.is_file() else Path(__file__).with_name("city-form-ids.json")
    slots = json.loads(source.read_text(encoding="utf-8"))
    occupied = set(slots.values())
    if len(occupied) != len(slots) or any(not 0x1000 <= n < 0x400000 for n in occupied):
        raise ValueError("Invalid city FormID ledger")
    for key in sorted(keys):
        if key in slots:
            continue
        seed = hashlib.sha256(key.encode()).digest()
        slot = 0x1000 + int.from_bytes(seed[:4], "little") % 0x3ff000
        while slot in occupied:
            slot = 0x1000 + (slot - 0x1000 + 1) % 0x3ff000
        occupied.add(slot)
        slots[key] = slot
    return slots


def plan_label(model):
    path = PureWindowsPath(model)
    label = re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", path.stem).replace("_", " ").strip()
    return f"{path.parent.name} / {label}"


VOLUME_SIZE = 128


def volumes(pieces, slots, prefix, groups):
    """Keep the original free palettes and plan IDs in their old order.

    The paid shelves have a separate alphabetical index of plan forms.
    Zero leaves the ordinary workbench alone.
    """
    by_category = defaultdict(list)
    for tag, model, category, *_ in pieces:
        slot = slots[tag + ":" + model.casefold()]
        by_category[category].append((plan_label(model).casefold(), slot))
    lookup = {}
    for n, category in enumerate(CATEGORIES):
        index = bytearray(sub("EDID", z(f"FCCityIndex{n:02}")))
        for j, (_, slot) in enumerate(sorted(by_category[category])):
            number = 1 + j // VOLUME_SIZE
            if number >= 256 or slot in lookup:
                raise ValueError(("Invalid blueprint volume", category, number, slot))
            lookup[slot] = 256 * n + number
            index += sub("LNAM", U32(prefix | slot))
        groups["FLST"].append(record("FLST", prefix | (0x910 + n), bytes(index)))
    if len(lookup) != len(pieces):
        raise ValueError("Unindexed city plan")
    return lookup


def build(profile, mods, game, dest, ledger):
    roots, plugins = profile_inputs(profile, mods, game)
    forts = next(p for p in plugins if p.name.lower() == "wasteland forts.esm")
    audit={}
    base = collect(plugins,audit)
    meshes = Meshes(roots, profile, plugins)
    try:
        pieces = [row for row in base.values() if meshes.solid(row[1])]
    finally:
        meshes.close()
    if not pieces:
        raise ValueError("No collision-backed construction pieces found")
    def key(row):
        return row[0] + ":" + row[1].casefold()
    slots = form_ids(map(key, pieces), ledger)
    # Forts declares FalloutNV and its DLCs as masters; include its master chain explicitly.
    header_data = next(d for t, _, _, d in records(forts, set()) if t == "TES4")
    masters = [decode(v) for k, v in fields(header_data) if k == b"MAST"] + [forts.name]
    prefix = len(masters) << 24
    nv = masters.index("FalloutNV.esm") << 24
    material = nv | 0x31944
    repair = 39
    groups = defaultdict(list)
    gate = prefix | 0x900
    groups["GLOB"].append(record("GLOB", gate, sub("EDID", z("FCCityPlansEnabled")) +
                                 sub("FNAM", b"s") + sub("FLTV", struct.pack("<f", 0))))
    shelf = prefix | 0x902
    groups["GLOB"].append(record("GLOB", shelf, sub("EDID", z("FCCityVolume")) +
                                 sub("FNAM", b"s") + sub("FLTV", bytes(4))))
    books = volumes(pieces, slots, prefix, groups)
    cats = {cat: prefix | (0x800+i) for i, cat in enumerate(CATEGORIES)}
    for cat, fid in cats.items():
        edid = "FCCityCat" + re.sub("[^A-Za-z]", "", cat)
        groups["RCCT"].append(record("RCCT", fid, sub("EDID", z(edid)) + sub("FULL", z("Construction - " + cat)) + sub("DATA", b"\x01")))
    manifest = []
    for tag, model, cat, bounds, extent in sorted(pieces):
        slot = slots[tag + ":" + model.casefold()]
        ident = f"{slot:06X}"
        plan, prop, recipe = prefix | slot, prefix | (0x400000 + slot), prefix | (0x800000 + slot)
        # Local model paths still point at the player's installed archives. No source scripts,
        # ownership, item lists or respawn state from world containers are copied.
        label = plan_label(model)
        shape = sub("EDID", z("FCCityPiece" + ident)) + sub("OBND", bounds)
        if tag == "CONT":
            shape += sub("FULL", z(label))
        shape += sub("MODL", z(model))
        if tag == "CONT":
            shape += sub("DATA", bytes(5))
        groups[tag].append(record(tag, prop, shape))
        item = sub("EDID", z("FCCityPlan" + ident)) + sub("OBND", struct.pack("<6h", -7,-12,0,7,13,1))
        item += sub("FULL", z("Plan - "+label)) + sub("MODL", z("Clutter\\Office\\Clipboard02.NIF"))
        item += sub("DATA", struct.pack("<If", 1, .1))
        groups["MISC"].append(record("MISC", plan, item))
        cost = construction_cost(cat, bounds)
        body = sub("EDID", z("FCCityMake" + ident)) + sub("FULL", z(label))
        # AND, with the inexpensive volume rejection first. The material,
        # station, output, recipe ID and Forts registration are unchanged.
        body += sub("CTDA", struct.pack("<If5I", 0, books[slot], 74, shelf, 0, 0, 0))
        body += sub("CTDA", struct.pack("<If5I", 0, 1.0, 74, gate, 0, 0, 0))
        body += sub("DATA", struct.pack("<4I", repair, 0, nv | 0x13b2c1, cats[cat]))
        body += sub("RCIL", U32(material)) + sub("RCQY", U32(cost))
        body += sub("RCOD", U32(plan)) + sub("RCQY", U32(1))
        groups["RCPE"].append(record("RCPE", recipe, body))
        manifest.append(dict(plan=ident, model=model, category=cat, scrap=cost, type=tag,extent=extent,
                             volume=books[slot]))
    add_free_catalog(groups, prefix, list(CATEGORIES), manifest, record, sub)
    count = sum(map(len, groups.values())) + len(groups)
    next_id = max(r["plan"] for r in manifest)
    header = sub("HEDR", struct.pack("<fII", 1.34, count, 0x800001 + int(next_id, 16))) + sub("CNAM", z("astr0h"))
    for m in masters:
        header += sub("MAST", z(m)) + sub("DATA", bytes(8))
    payload = record("TES4", 0, header)
    for g in ("GLOB", "MISC", "STAT", "CONT", "RCCT", "RCPE", "FLST"):
        if groups[g]:
            payload += group(g.encode(), 0, b"".join(groups[g]))
    dest.mkdir(parents=True, exist_ok=True)
    candidate = dest / (ESP + ".tmp")
    candidate.write_bytes(payload)
    actual = {i: (tag, dict(fields(d))) for tag, i, _, d in records(candidate, set(groups)) if tag != "TES4"}
    quantities={i:[v for k,v in fields(d) if k==b"RCQY"] for tag,i,_,d in records(candidate,{"RCPE"}) if tag=="RCPE"}
    conditions = {i:[v for k,v in fields(d) if k==b"CTDA"]
                  for tag,i,_,d in records(candidate,{"RCPE"}) if tag=="RCPE"}
    index = {}
    for tag, fid, _, data in records(candidate, {"FLST"}):
        if tag != "FLST" or not 0x910 <= (fid & 0xffffff) < 0x920:
            continue
        category = (fid & 0xffffff) - 0x910
        for j, item in enumerate(v for k,v in fields(data) if k==b"LNAM"):
            plan_id = struct.unpack("<I", item)[0]
            if plan_id in index:
                raise ValueError("Duplicate plan in workbench index")
            index[plan_id] = 256 * category + 1 + j // VOLUME_SIZE
    if len(index)!=len(pieces) or max(Counter(index.values()).values())>VOLUME_SIZE:
        raise ValueError("Incomplete or overloaded blueprint index")
    for row in manifest:
        i = prefix | int(row["plan"], 16)
        recipe = actual[i+0x800000][1]
        if conditions[i+0x800000] != [struct.pack("<If5I",0,index[i],74,shelf,0,0,0),
                                      struct.pack("<If5I",0,1,74,gate,0,0,0)]:
            raise ValueError(f"Wrong blueprint shelf {i:08X}")
        if recipe[b"RCIL"]!=U32(material) or quantities[i+0x800000]!=[U32(row["scrap"]),U32(1)]:
            raise ValueError(f"Incorrect recipe cost {i:08X}")
        if actual[i][0] != "MISC" or recipe[b"RCOD"] != U32(i) or recipe[b"CTDA"][12:16] != U32(gate):
            raise ValueError(f"Invalid gated recipe {i:08X}")
        if decode(actual[i+0x400000][1][b"MODL"]) != row["model"]:
            raise ValueError(f"World model differs from plan {i:08X}")
        if row["type"] == "CONT" and actual[i+0x400000][1][b"DATA"] != bytes(5):
            raise ValueError("Container may respawn")
    palettes = [struct.unpack("<I", v)[0] for kind, fid, _, data in records(candidate, {"FLST"})
                if kind == "FLST" and 0xa00 <= (fid & 0xffffff) < 0xa10 for tag, v in fields(data) if tag == b"LNAM"]
    expected = {prefix | (0x400000 + int(row["plan"], 16)) for row in manifest}
    if len(palettes) != len(expected) or set(palettes) != expected:
        raise ValueError("Free catalog must list each constructed model exactly once")
    shutil.copytree(Path(__file__).with_name("city-scripts"), dest / "NVSE", dirs_exist_ok=True)
    write_fort_builder(forts, dest / "NVSE/user_defined_functions/FilthyCasual/City")
    ledger.parent.mkdir(parents=True, exist_ok=True)
    tmp = ledger.with_suffix(".tmp")
    tmp.write_text(json.dumps(slots, indent=2), encoding="utf-8")
    tmp.replace(ledger)
    candidate.replace(dest / ESP)
    with (dest/"catalog.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["Model","Source type","Editor ID","Source form","Status","Palette","Item","Plan","Scrap","Extent"])
        indices=Counter()
        for row in manifest:
            cat=row["category"]
            indices[cat]+=1
            info=audit.pop((row["type"],row["model"].casefold()))
            writer.writerow(info[:-1]+["Included",cat,indices[cat],row["plan"],row["scrap"],row["extent"]])
        for info in sorted(audit.values()):writer.writerow(info+[""]*5)
    write_cells(plugins,dest/"interiors.csv")
    return manifest


def write_cells(plugins, output):
    """Index winning interior cells independently of placeable mesh names."""
    cells={}
    for path in plugins:
        for tag,form,flags,payload in records(path,{"CELL"}):
            if tag=="TES4":
                masters=[decode(v) for k,v in fields(payload) if k==b"MAST"]+[path.name]
                continue
            key=f"{masters[form>>24].casefold()}:{form&0xffffff:06X}"
            cells.pop(key,None)
            d=dict(fields(payload))
            if flags&0x20 or not (d.get(b"DATA") or bytes(1))[0]&1:
                continue
            cells[key]=(decode(d.get(b"FULL",b"")),decode(d.get(b"EDID",b"")),key,path.name)
    with output.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["Interior","Editor ID","Source form","Winning plugin"])
        writer.writerows(sorted(cells.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("profile","mods","game","dest","ledger","report"):
        p.add_argument("--"+name, type=Path, required=True)
    a = p.parse_args()
    report = build(a.profile, a.mods, a.game, a.dest, a.ledger)
    a.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(dict(Counter(r["category"] for r in report)))
