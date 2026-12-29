"""A disposable diagnostic card for the baseline hall. No edits to the installed hall."""
from pathlib import Path
from struct import pack, unpack_from
import sys
import time

import flat_desktop
from room import do
import wire


def check(value, message):
    if not value:
        raise RuntimeError(message)


def overlay(stock, hall, artwork):
    """Rebuild only the diagnostic plugin, adding an initially hidden card near the starting marker."""
    flat_desktop.guard()
    check(stock.parent == wire.WIRE.parent and stock.parent.name.startswith("private-wire-"),
          "Unexpected art directory")
    check(hall == Path(sys.argv[0]).resolve().parents[1] / "map-world/hall", "Expected the baseline hall")
    (stock / "meshes/OpenNV").mkdir(parents=True)
    master, _ = artwork.physical(stock, 0)
    # The diagnostic card has no item scripts. Keep its pickup logic out of this texture test.
    check(master[-10:] == b"SCRI\x04\x00" + bytes(4), "Unexpected card script layout")
    from wastes.crosscountry.records import rec, ref
    card = rec("ACTI", 0x01000A51, master[24:-10])
    placed = ref(0x01000A52, 0x01000A51, (1500, -235, 106), pitch=-90, scale=3.1,
                 name="FCPrintedLicenseRef", persist=True, flags=0x800)
    edits = {("ACTI", 0): card, (0x01000D00, 8): placed}
    data = (hall / "OpenNV.esp").read_bytes()

    def rebuild(start, end, depth=0):
        check(depth < 12, "Unexpected nesting")
        result = bytearray()
        while start < end:
            tag, size, label, kind = unpack_from("<4sIII", data, start)
            if tag == b"GRUP":
                check(24 <= size <= end - start, "Truncated group")
                key = (label if kind else data[start + 8:start + 12].decode("ascii"), kind)
                extra = edits.pop(key, b"")
                children = rebuild(start + 24, start + size, depth + 1) + extra
                result += data[start:start+4] + pack("<I", len(children) + 24) + data[start+8:start+24] + children
                start += size
            else:
                check(kind not in (0x01000A51, 0x01000A52), "Physical card already in this build")
                check(size + 24 <= end - start, "Truncated record")
                result += data[start:start + size + 24]
                start += size + 24
        return result

    generated = rebuild(0, len(data))
    check(not edits and generated[24:30] == b"HEDR\x0c\x00", "Unexpected baseline")
    generated[34:38] = pack("<I", unpack_from("<I", generated, 34)[0] + 2)
    with (stock / "OpenNV.esp").open("xb") as plugin:
        plugin.write(generated)


def position(tilt, height=106):
    # A first-person camera in this cell is about 110 units above the actor's feet.
    angle = "(0 - 90)" if tilt == -90 else "90"
    return do('let probe := GetFormFromMod "OpenNV.esp" "000A52"', "probe.Enable",
              'if IsPC1stPerson == 0\n ToggleFirstPerson 1\nendif',
              "player.SetAngle X 0", "player.SetAngle Z 0", f"probe.SetPos Z {height}",
              f"probe.SetAngle X {angle}", refs="ref probe\n")


def issue():
    for field in ['player.AuxVarSetStr "_FCLName" "Casey West"',
                  *[f'player.AuxVarSetFlt "_FCLScores" {value} {i}' for i, value in enumerate((1, 10, 3, 5, 6, 8, 7))],
                  'player.AuxVarSetFlt "_FCLIssued" 1']:
        check(do(field) == "1", "Cannot set test print data")
    wire.order("console", "set gamehour to 10.5", 5)
    check(position(-90) == "1", "Cannot enable card")
    time.sleep(1.5)


def layers(expected):
    until = time.monotonic() + 6
    have = "?"
    while time.monotonic() < until:
        have = wire.script('player.AuxVarGetFlt "*FCLPrintState"', 4)
        if have == str(expected):
            print("world card layers", have, flush=True)
            return
        time.sleep(.3)
    raise RuntimeError(f"Expected physical card layers {expected}, got {have}")
