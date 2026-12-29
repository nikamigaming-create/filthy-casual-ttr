"""Check the original gallery model. An optional private overlay needs an explicit master and new folder."""
import argparse
from pathlib import Path
import struct
import sys

import numpy as np

PINBALL = Path(__file__).resolve().parents[1] / "pinball"
sys.path.insert(0, str(PINBALL))
import build
import models
import solids
from bottle_row.models import MACHINE
from bottle_row import layout
from wastes.plugin_records import records, body, fields


def check(condition, message):
    if not condition:
        raise ValueError(message)


def walk(pieces):
    for part in pieces:
        yield part
        yield from walk(part.parts)


def verify_model():
    check((PINBALL / "bottle_row/dimensions.hpp").read_text() == layout.header(), "stale target profiles")
    check([build.MACHINES[name][0] & 0xFFFFFF for name in ("Funhouse", "NightHaul", "ScrapBoxers", "BottleRow")]
          == [0x800, 0x806, 0x807, 0x808], "activator numbers changed")
    check(build.FIRST_SOUND == build.OWN + 0x900 and build.FIRST_VOICE == build.OWN + 0xA00,
          "sound or voice base changed")
    parts = MACHINE.parts()
    named = list(walk(parts))
    names = {p.name for p in named}
    check(len(named) == len(names), "duplicate moving part name")
    needed = {"Field", "Rifle", "Flash", "Sight", "Hit", "Miss", "Bulbs1", "Bulbs2", "Display", "Screen1"}
    needed.update(f"Lamp{k:02d}" for k in range(layout.SHOTS))
    needed.update(f"Chain{k}" for k in range(layout.LANES))
    for index in range(len(layout.ORDER)):
        needed.update((f"Carrier{index}", f"Target{index}"))
    check(needed <= names, f"missing parts {needed - names}")
    pictures = MACHINE.pictures.everything()
    for p in named:
        for shape in p.shapes:
            check(shape.look.picture in solids.SHARED or shape.look.picture in pictures, f"texture {p.name}")
            check(np.isfinite(shape.v).all() and np.isfinite(shape.n).all(), f"positions or normals {p.name}")
    v, t = MACHINE.body()
    check(len(t) > 0 and np.isfinite(v).all(), "invalid gallery collision")
    check(np.allclose([v.min(0), v.max(0)], np.array(MACHINE.bounds) * solids.U), "collision and record bounds differ")
    raw = solids.write(MACHINE.name, parts, (v, t))
    check(all(name.encode("ascii") in raw for name in needed), "moving nodes lost during export")
    print(f"{len(raw)} bytes after NIF readback, {len(t)} collision triangles, {len(needed)} required nodes")
    return raw, pictures


def write_overlay(master, folder, mesh, pictures):
    check(master.is_file() and master.name.lower() == "falloutnv.esm", "missing private test master")
    check(folder.is_relative_to((PINBALL / "build/bottle-row").resolve()), "choose a fresh private gallery build folder")
    check(not folder.exists(), "output already exists")
    build.GAME = master
    raw = build.plugin()
    found = {}
    for tag, form, flags, at, size, _ in records(raw):
        if tag != b"ACTI":
            continue
        fields_by_type = dict(fields(body(raw, flags, at, size)))
        found[form] = fields_by_type[b"EDID"].rstrip(b"\0").decode()
        if form == build.OWN + 0x808:
            bounds = list(struct.unpack("<6h", fields_by_type[b"OBND"]))
            check(bounds == [round(x * solids.U) for end in MACHINE.bounds for x in end], "wrong record bounds")
            check(fields_by_type[b"MODL"] == (solids.FOLDER + "\\BottleRow.nif\0").encode(), "wrong model path")
    check(found == dict(build.MACHINES.values()), "activator list changed")
    output = folder / "meshes" / solids.FOLDER
    output.mkdir(parents=True)
    (output / "BottleRow.nif").write_bytes(mesh)
    models.write_pictures(folder / "textures" / solids.FOLDER / MACHINE.name, pictures)
    (folder / build.PLUGIN).write_bytes(raw)
    print("Isolated gallery overlay", folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master", type=Path)
    parser.add_argument("--stage", type=Path)
    args = parser.parse_args()
    if bool(args.master) != bool(args.stage):
        parser.error("supply both --master and --stage for a private overlay")
    mesh, pictures = verify_model()
    if args.stage:
        write_overlay(args.master.resolve(), args.stage.resolve(), mesh, pictures)
    print("Bottle Row model: good")


if __name__ == "__main__":
    main()
