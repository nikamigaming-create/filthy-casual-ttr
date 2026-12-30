"""Build the optional local Forts recruitment catalog from the winning MO2 records."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import struct
import sys

from catalog_coverage import records, fields
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from book_discovery_esp import grp, rec, sub

ESP = "Filthy Casual Faction Company.esp"
DONOR = "WF Addon - TTW.esp"
U32 = struct.Struct("<I")
ACTORS = {"NPC_", "CREA"}
TYPES = ACTORS | {"FACT", "LVLN", "LVLC"}
TEMPLATES = {"aaaWFTTWGuardTalonMerc": "NPC_", "aaaWFTTWGuardSwampfolk": "CREA"}
# Shortcuts on the device. The full directory always comes from the load order.
REGIONAL = {
    "Mojave": {"KingsFaction","NCRFactionNV","VCaesarsLegionFaction","PowderGangerFactionNV",
               "GreatKhansFactionNV","FiendsFactionNV","VWastelandNVBanditViperFaction","VJackalsGangFaction",
               "ScorpionsGangFactionNV","OmertaFaction","VWhiteGloveSocietyFaction","VTopsChairmenFaction",
               "FollowersOfTheApocalypseFaction","VanGraffFaction"},
    "Capital": {"Vault101TunnelSnakesFaction","TalonCompany","RaiderFaction","ParadiseFallsSlaverFaction",
                "RegulatorFaction","ReillysRangersFaction","MS09TheFamilyFriendly","BrotherhoodSteelFactionDC",
                "BrotherhoodOutcastFaction","EnclaveFaction","DLC01CombatRaiders","DLC04TribalGenericFaction"},
}


def string(value):
    return value.rstrip(b"\0").decode("cp1252", errors="replace")


def z(value):
    return value.encode("cp1252", errors="replace") + b"\0"


def load(profile, mods, data):
    def lines(filename):
        return (profile / filename).read_text(encoding="utf-8-sig").splitlines()
    folders = [profile.parent.parent / "overwrite"]
    folders += [mods / line[1:] for line in lines("modlist.txt") if line.startswith("+")]
    factions, actors, leveled, templates = {}, {}, {}, {}
    donor_order = []
    for name in lines("plugins.txt"):
        name = name.strip().lstrip("*")
        if not name or name.startswith("#") or name.casefold() == ESP.casefold():
            continue
        path = next((p / name for p in [*folders, data] if (p / name).is_file()), None)
        if not path:
            raise FileNotFoundError(name)
        def key(fid):
            return (masters[fid >> 24], fid & 0xffffff)
        for kind, fid, flags, raw in records(path, TYPES):
            chunks = list(fields(raw))
            if kind == "TES4":
                masters = [string(v) for k,v in chunks if k == b"MAST"] + [name]
                if name.casefold() == DONOR.casefold():
                    donor_order = masters[:]
                continue
            ident = key(fid)
            dest = factions if kind == "FACT" else actors if kind in ACTORS else leveled
            if flags & 0x20:
                dest.pop(ident, None)
                continue
            d = dict(chunks)
            edid = string(d.get(b"EDID", b""))
            label = string(d.get(b"FULL", b""))
            if kind == "FACT":
                if edid or label:
                    factions[ident] = (edid, label)
            elif kind in ACTORS:
                acbs = d.get(b"ACBS", b"")
                if len(acbs) != 24:
                    raise ValueError(f"Invalid {kind} configuration in {name}: {edid}")
                members = [key(U32.unpack_from(v)[0]) for k,v in chunks if k == b"SNAM" and v[4] < 128]
                parent = U32.unpack(d.get(b"TPLT", bytes(4)))[0]
                actors[ident] = (kind, edid, label, members, key(parent) if parent else None,
                                 struct.unpack_from("<H", acbs, 22)[0], U32.unpack_from(acbs)[0])
                if name == DONOR and edid in TEMPLATES:
                    templates[kind] = chunks
            else:
                leveled[ident] = [key(U32.unpack_from(v, 4)[0]) for k,v in chunks if k == b"LVLO" and len(v)>=8]
    if set(templates) != ACTORS:
        raise ValueError("Enable Wasteland Forts v16 and its TTW guard addon in this profile.")
    return factions, actors, leveled, templates, donor_order


def candidates(factions, actors, leveled):
    # A leveled template can choose several different origins. Such a proxy is
    # a reliable representative only of factions common to every candidate.
    cache = {}
    def origins(key, visiting):
        if key in cache:
            return cache[key]
        if key is None or key in visiting:
            return set()
        if key in actors:
            _, _, _, direct, template, flags, _ = actors[key]
            result = origins(template, visiting | {key}) if flags & 4 else set(direct)
        else:
            options = [origins(k, visiting | {key}) for k in leveled.get(key, [])]
            result = set.intersection(*options) if options else set()
        cache[key] = result
        return result
    members = defaultdict(list)
    for key, (kind, edid, label, _, _, _, flags) in actors.items():
        if key == ("FalloutNV.esm", 7) or not edid or edid.startswith("aaaWFTTWGuard"):
            continue
        for faction in origins(key, set()) & factions.keys():
            members[faction].append(key)
    def representative(keys):
        # A shared display name or a respawning actor usually identifies the
        # rank and file. Prefer them to making a guard look like a quest leader.
        names = Counter(actors[k][2].casefold() for k in keys if actors[k][2])
        def rank(k):
            kind, edid, label, _, _, _, flags = actors[k]
            return (kind != "NPC_", "test" in edid.casefold(), bool(flags & 2),
                    not bool(label), -names[label.casefold()], not bool(flags & 8), k)
        return min(keys, key=rank)
    return {f: representative(keys) for f, keys in members.items()}


def build(profile, mods, data, out):
    factions, actors, leveled, templates, masters = load(profile, mods, data)
    members = candidates(factions, actors, leveled)
    volunteer = next(key for key,v in actors.items() if key[0]=="FalloutNV.esm" and v[1]=="WastelanderAAM")
    masters += sorted({k[0] for k in [*factions, *members.values()]} - set(masters), key=str.casefold)
    if len(masters) >= 254:
        raise ValueError("Catalog exceeds the game's master limit")
    slots = {name:i for i,name in enumerate(masters)}
    mine = len(masters) << 24
    def ref(key):
        return (slots[key[0]] << 24) | key[1]
    # IDs remain stable after changes in catalog order, names and membership.
    # Reuse retired IDs only for the same faction on subsequent imports.
    out.mkdir(parents=True, exist_ok=True)
    ledger = out / "faction-ids.json"
    ids = json.loads(ledger.read_text()) if ledger.exists() else {}
    next_id = max([0xfff, *ids.values()]) + 1
    ordered = sorted(factions, key=lambda k: ((factions[k][1] or factions[k][0]).casefold(), k))
    groups = defaultdict(list)
    rosters = [[], [], [], []]
    # Each posted guard follows its own linked marker. The inventory token enables
    # this package ahead of the original Forts packages only while on post.
    post_package = mine | 0x810
    post_token = mine | 0x811
    groups["MISC"].append(rec("MISC",sub("EDID",z("FCCompanyPostToken"))+sub("DATA",bytes(8)),post_token))
    # Preserve the game's linked-marker sandbox behavior and event blocks.
    # Its location radius and opt-in condition are the only gameplay overrides.
    source = next(raw for kind,fid,_,raw in records(data/"FalloutNV.esm", {"PACK"})
                  if kind=="PACK" and fid==0x17BA22)
    package = []
    for tag, value in fields(source):
        if tag == b"EDID":
            if string(value)!="DefaultSandboxLinkedMarker512NoSleepNoWanderNoChat":
                raise ValueError("Unexpected linked-marker sandbox template")
            value = z("FCCompanyGuardPostPackage")
        elif tag == b"PLDT":
            value = value[:8]+U32.pack(32)
        package.append(sub(tag.decode(),value))
        if tag == b"PSDT":
            # GetItemCount FCCompanyPostToken > 0, run on this actor.
            package.append(sub("CTDA",struct.pack("<B3xfIIIII",0x40,0.0,47,post_token,0,0,0)))
    header = b"".join(package)
    groups["PACK"].append(rec("PACK",header,post_package))
    coverage = []
    for key in ordered:
        edid, title = factions[key]
        title = title or re.sub(r"(?<=[a-z])(?=[A-Z])", " ", edid)
        source = members.get(key,volunteer)
        rosters[0].append(ref(key))
        coverage.append({"faction":edid,"name":title,"origin":key,"member":members.get(key),"template":source})
        stable = f"{key[0].lower()}:{key[1]:06X}"
        if stable not in ids:
            ids[stable] = next_id
            next_id += 1
        fid = mine | ids[stable]
        kind = actors[source][0]
        body = []
        for tag, v in templates[kind]:
            if tag == b"EDID":
                v = z(f"FCCompanyRecruit{ids[stable]:06X}")
            elif tag == b"FULL":
                v = z(title + " recruit")
            elif tag == b"TPLT":
                v = U32.pack(ref(source))
            elif tag == b"ACBS":
                # Native Forts patrol AI and script, donor traits/model/gear.
                v = bytearray(v)
                struct.pack_into("<H", v, 22, 0x14B)
            elif tag == b"SNAM":
                if any(k == b"SNAM" for k,_ in body):
                    continue
                v = U32.pack(ref(key)) + bytes(4)
            if tag == b"PKID" and not any(k == b"PKID" for k,_ in body):
                body.append((b"PKID",U32.pack(post_package)))
            body.append((tag, v))
        if not any(k == b"SNAM" for k,_ in body):
            raise ValueError("Guard template missing its faction slot")
        groups[kind].append(rec(kind,b"".join(sub(k.decode(),v) for k,v in body),fid))
        rosters[1].append(ref(key))
        rosters[2].append(fid)
        # A faction form in this slot explicitly identifies a volunteer.
        rosters[3].append(ref(source) if key in members else ref(key))
    names = ["Directory","Origins","Guards","Sources"]
    for name, shortcuts in REGIONAL.items():
        names.append(name)
        rosters.append([ref(key) for key in ordered if factions[key][0] in shortcuts])
    for i, (name, values) in enumerate(zip(names, rosters)):
        payload = sub("EDID", z("FCCompany"+name)) + b"".join(sub("LNAM", U32.pack(v)) for v in values)
        groups["FLST"].append(rec("FLST",payload,mine+0x800+i))
    payload = sub("HEDR",struct.pack("<fII",1.34,sum(len(v)+1 for v in groups.values()), next_id))
    payload += sub("CNAM",z("astr0h"))
    for name in masters:
        payload += sub("MAST",z(name)) + sub("DATA",bytes(8))
    binary = rec("TES4",payload) + b"".join(grp(k.encode(),0,b"".join(v)) for k,v in groups.items())
    candidate = out / (ESP+".tmp")
    candidate.write_bytes(binary)
    check = {i:(t,list(fields(b))) for t,i,_,b in records(candidate, ACTORS | {"FLST"})}
    for i, expected in enumerate(rosters):
        actual = [U32.unpack(v)[0] for k,v in check[mine+0x800+i][1] if k==b"LNAM"]
        if actual != expected:
            raise ValueError("Directory index mismatch")
    for origin, guard in zip(rosters[1], rosters[2]):
        tags = dict(check[guard][1])
        if U32.unpack_from(tags[b"SNAM"])[0] != origin or not tags[b"TPLT"] or next(v for k,v in check[guard][1] if k==b"PKID") != U32.pack(post_package):
            raise ValueError("Guard does not represent its displayed faction")
    candidate.replace(out/ESP)
    ledger.write_text(json.dumps(ids,indent=2))
    (out/"coverage.json").write_text(json.dumps(coverage,indent=2))
    print(f"{len(factions)} recruitable origins; {len(members)} represented by existing members; {len(factions)-len(members)} use a local volunteer.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("profile","mods","data","out"):
        parser.add_argument("--"+key,type=Path,required=True)
    build(**vars(parser.parse_args()))
