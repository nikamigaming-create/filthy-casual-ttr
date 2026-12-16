"""Build local creative palettes and the settlement dispatch for the installed Forts master."""
import re
import struct

from catalog_coverage import fields, records


def add_free_catalog(groups, prefix, categories, manifest, record, sub):
    def edid(name):
        return sub("EDID", name.encode("ascii") + b"\0")

    def form_list(fid, name, members):
        payload = edid(name) + b"".join(sub("LNAM", struct.pack("<I", member)) for member in members)
        groups["FLST"].append(record("FLST", fid, payload))

    groups["GLOB"].append(record("GLOB", prefix | 0x901, edid("FCCityFreeBuilding") +
                                 sub("FNAM", b"s") + sub("FLTV", bytes(4))))
    by_category = {category: [] for category in categories}
    for row in manifest:
        by_category[row["category"]].append(prefix | 0x400000 | int(row["plan"], 16))
    palettes = []
    for index, (category, pieces) in enumerate(by_category.items()):
        if pieces:
            fid = prefix | (0xa00 + index)
            palettes.append(fid)
            form_list(fid, "FCCityFree" + re.sub("[^A-Za-z]", "", category), pieces)
    form_list(prefix | 0xa10, "FCCityFreePalettes", palettes)


def write_fort_builder(forts, dest):
    # Native WD's 39 distinct quest flags dispatch multi-part buildings, guards
    # and services. Resolve them from the licensed local master, keeping the
    # same index mapping as its parallel plan and preview lists.
    for tag, _, _, data in records(forts, {"SCPT"}):
        props = dict(fields(data))
        if tag == "SCPT" and props.get(b"EDID", b"").rstrip(b"\0").lower() == b"aaawffortbridgescript":
            source = props[b"SCTX"].decode("cp1252")
            break
    else:
        raise ValueError("Cannot find the installed Forts placement script")
    pairs = re.findall(r"(?im)^\s*(?:else)?if\s+iIdx\s*==\s*(\d+)\s+Set\s+aaaSettlementMainLogic\.(\w+)\s+to\s+1\s*$", source)
    flags = {int(index): flag for index, flag in pairs}
    if set(flags) != set(range(40)) - {10} or flags[0].lower() != "waterwell":
        raise ValueError("Unsupported Forts quest flag table")
    lines = ["int slot", "ref marker", "ref plan", "float yaw", "begin function {slot, marker, plan}",
             "  SetFunctionValue 0", "  if marker == 0 || plan == 0", "    return", "  endif"]
    for i, (slot, flag) in enumerate(sorted(flags.items())):
        lines += [f"  {'if' if i == 0 else 'elseif'} slot == {slot}", f"    set aaaSettlementMainLogic.{flag} to 1"]
    lines += ["  else", "    return", "  endif", "  let yaw := marker.GetAngle Z",
              "  set aaaSettlementMainLogic.Activemarker to marker",
              "  set aaaSettlementMainLogic.activemarkerZAPFaceing to yaw",
              "  set aaaSettlementMainLogic.LastPlan to plan", "  set aaaSettlementMainLogic.Stage to 5",
              "  SetQuestDelay aaaSettlementMainLogic .01", "  SetFunctionValue 1", "end"]
    (dest / "FreeFortPiece.txt").write_text("\n".join(lines) + "\n", encoding="ascii")
