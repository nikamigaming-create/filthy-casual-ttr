"""Build the editable MO2 preview using the released flashlight payload."""
from current_controls_manual import render_manual
import argparse
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

repo = Path(__file__).resolve().parents[1]
outputs = repo / "outputs"
sources = repo / "installer"
target = outputs / "Filthy-Casuals-TTR-1.2-Modular-Preview.zip"
archives = {
    "Flashlight": ("Filthy-Flashlight-TTR-1.2.zip", "317652cc09129108f8a9b39df5a714c409db427dec9180a5bbc1c6a67d25b5ff"),
    "Support": ("Filthy-Casuals-Support-Logger.zip", "c313eddfe41e859a0d9f78d4b66f686b9a93c26c1e064470f64368406dae1702"),
}


def installer_routes(config):
    options = config.findall("./installSteps/installStep/optionalFileGroups/group/plugins/plugin")
    groups = config.findall("./installSteps/installStep/optionalFileGroups/group")
    if any(g.get("type") != "SelectAny" for g in groups):
        raise ValueError("Unexpected installer group type")
    for n in range(len(options) + 1):
        for selected in combinations(options, n):
            flags = {f.get("name"): f.text for opt in selected for f in opt.findall("./conditionFlags/flag")}
            folders = list(config.findall("./requiredInstallFiles/folder"))
            folders += [f for opt in selected for f in opt.findall("./files/folder")]
            for pattern in config.findall("./conditionalFileInstalls/patterns/pattern"):
                deps = pattern.find("dependencies")
                if deps.get("operator") != "Or": raise ValueError("Unexpected condition")
                if any(flags.get(d.get("flag")) == d.get("value") for d in deps):
                    folders.extend(pattern.findall("./files/folder"))
            yield folders


def field_payloads(master):
    folder = "NVSE/Plugins/FilthyField/"
    manifest = {"file_format_version": "1.0.0", "api_layer": {
        "name": "XR_APILAYER_FILTHY_field_comfort", "library_path": "../FilthyFieldComfort.dll",
        "api_version": "1.0", "implementation_version": "1", "description": "Filthy Casuals field comfort"}}
    payloads = {"FieldRuntime": {"NVSE/Plugins/FilthyFieldComfort.dll": (repo/"build/FilthyFieldComfort.dll").read_bytes(),
                                 folder+"FieldComfort.json": json.dumps(manifest, indent=2).encode()}}
    for key, ini in {"Height": "HeightOffsetCm=20", "Walking": "Deadzone=.15\nWalkSpeed=.55\nRunStart=.60",
                     "Grip": "Press=.55\nRelease=.25", "Bottles": "; Enable matching empty bottle returns"}.items():
        payloads[key] = {folder+key+".ini": ("[Comfort]\n"+ini+"\n").encode()}
    for base in (0x22103, 0x5b6cd, 0x5b6ce, 0x103b1b):
        handler = f'ref used\nref actor\nref empty\nbegin function {{used}}\nlet actor := this\nif actor == player\nlet empty := GetFormFromMod "FalloutNV.esm" "{base:X}"\nplayer.AddItem empty 1 1\nendif\nend\n'
        payloads["Bottles"][f"NVSE/user_defined_functions/FilthyCasual/Field/Return-{base:08X}.txt"] = handler.encode()
    with TemporaryDirectory(dir=repo/"build") as temp:
        esp = Path(temp)/"Filthy Saloon Supplies.esp"
        subprocess.run([sys.executable, str(repo/"settlement-vr/saloon_recipes.py"), "--master", str(master),
                        "--output", str(esp)], check=True)
        payloads["Recipes"] = {esp.name: esp.read_bytes()}
    payloads["Readme"] = {"docs/Filthy-field-install.txt": (sources/"field-install.txt").read_bytes()}
    return payloads


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--master", type=Path, required=True, help="Owned FalloutNV.esm for the recipe builder")
    master = args.parse_args().master
    guide = (sources / "TTR-1.2-controls.txt").read_bytes()
    manual_name = "Kupos-Controls-TTR-1.2.pdf"
    manual = render_manual(guide.decode("utf-8-sig"))
    payloads = {"Reference": {"docs/TTR-1.2-controls.txt": guide, "docs/" + manual_name: manual}}
    payloads.update(field_payloads(master))
    for name, (filename, digest) in archives.items():
        path = outputs / filename
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected release archive: {filename}")
        with ZipFile(path) as archive:
            payloads[name] = {p: archive.read(p) for p in archive.namelist()
                              if not p.startswith("fomod/") and not p.endswith("/")}
    config = ElementTree.parse(sources / "fomod/ModuleConfig.xml")
    art = [node.attrib["path"] for node in config.findall(".//image") + config.findall("./moduleImage")]
    if any(plugin.find("image") is None for plugin in config.findall(".//plugin")) or any(
        not path.startswith("fomod/images/") or ".." in path for path in art
    ):
        raise ValueError("Missing or invalid installer artwork")
    stage = target.with_suffix(".tmp")
    try:
        with ZipFile(stage, "w", ZIP_DEFLATED) as archive:
            for xml in ("info.xml", "ModuleConfig.xml"):
                archive.write(sources / "fomod" / xml, f"fomod/{xml}")
            for path in sorted(set(art)):
                archive.write(sources / path, path)
            for name, payload in payloads.items():
                for path, data in payload.items():
                    archive.writestr(f"{name}/{path}", data)
        with ZipFile(stage) as archive:
            if archive.testzip() is not None:
                raise ValueError("Damaged installer archive")
            config = ElementTree.fromstring(archive.read("fomod/ModuleConfig.xml"))
            seen = set()
            for folders in installer_routes(config):
                installed = {}
                selected = tuple(sorted(folder.attrib["source"] for folder in folders))
                if selected in seen:
                    raise ValueError(f"Duplicate path through installer: {selected}")
                seen.add(selected)
                for folder in folders:
                    prefix = folder.attrib["source"] + "/"
                    for path in archive.namelist():
                        if path.startswith(prefix):
                            dest = Path(folder.get("destination", ""), path[len(prefix):]).as_posix().casefold()
                            if dest in installed:
                                raise ValueError(f"Overlapping modules at {dest}")
                            installed[dest] = archive.read(path)
                expected = {p.casefold(): data for name in selected for p, data in payloads[name].items()}
                if installed != expected:
                    raise ValueError(f"Unexpected installed files for {selected}")
            choices = sorted(set(payloads) - {"Readme", "FieldRuntime"})
            wanted = set()
            for n in range(len(choices)+1):
                for combo in combinations(choices,n):
                    shared = ["FieldRuntime"] if {"Height", "Grip", "Walking", "Bottles"}.intersection(combo) else []
                    wanted.add(tuple(sorted(["Readme", *combo, *shared])))
            if seen != wanted:
                raise ValueError(f"Unexpected selectable combinations: {seen ^ wanted}")
        stage.replace(target)
    finally:
        stage.unlink(missing_ok=True)
    (outputs / manual_name).write_bytes(manual)
    print(f"{target}: {len(seen)} wizard routes verified")


if __name__ == "__main__":
    main()
