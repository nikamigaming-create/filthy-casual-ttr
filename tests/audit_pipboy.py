"""Read-only, offline checks for the full and worn 1.3.1 Pip-Boy package.

Run with python -B tests/audit_pipboy.py [--archive installer.zip] [--mod MOD]
[--host TTWVR_MOD] [--profile PROFILE] [--build BUILD] [--inspect] [--json].
--mod expects a merged installation with the menu, lamp and Eyebot selected.
No game or GUI run, extraction, profile edits, or screenshots. Passing checks
does not establish runtime visibility, aim, input handling or headset comfort.
"""
import argparse
import hashlib
import json
import re
import struct
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HOST_SHA = "08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908"
PREFABS = "FilthyMenu/menus/prefabs/RobCoEyebot/"
NATIVE = "FilthyMenu/NVSE/Plugins/FilthyCasualNativeSettings.dll"
CORE = "GameCore/NVSE/Plugins/SeatedControls.dll"
STANDARD = "Standard/NVSE/Plugins/SeatedControls.dll"
ARCHERY = "Archery/NVSE/Plugins/SeatedControls.dll"
INPUT_PATH = "/NVSE/Plugins/SeatedControls/SeatedInput"
XML_FILES = {"wrist": "general_settings", "filthy_tab": "filthy_tab", "full_filthy": "full_filthy"}
ENTITIES = {"true", "false", "center", "pipboymenu", "glow_branch", "noglow_branch", "Pipboy"}


def parse_menu(data):
    """Preserve Gamebryo entity names as text without accepting arbitrary XML entities."""
    def replace(m):
        return "ENTITY_" + m[1] if m[1] in ENTITIES else m[0]
    text = data.decode("utf-8-sig")
    if "<!DOCTYPE" in text:
        raise ValueError("Unexpected menu DTD")
    return ET.fromstring(re.sub(r"&(\w+);", replace, text))


def button_ids(header):
    result = {}
    value = -1
    match = re.search(r"enum\s+Button\s*:\s*int\s*\{([^}]+)\}", header)
    if not match:
        raise ValueError("Review WristPage::Button numbering")
    body = re.sub(r"//[^\n]*", "", match[1])
    for item in body.split(","):
        if item.strip():
            name, _, number = item.strip().partition("=")
            value = int(number.strip()) if number else value + 1
            result[name.strip()] = value
    return result


def code_section(data):
    """Compare x86 executable code while leaving PE build timestamps out of this check."""
    pe = struct.unpack_from("<I", data, 60)[0]
    if data[:2] != b"MZ" or data[pe:pe+6] != b"PE\0\0\x4c\x01":
        raise ValueError("Expected x86 PE image")
    count = struct.unpack_from("<H", data, pe + 6)[0]
    offset = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0]
    for i in range(count):
        pos = offset + 40 * i
        if data[pos:pos+8].rstrip(b"\x00") == b".text":
            size, start = struct.unpack_from("<II", data, pos + 16)
            if size and start + size <= len(data):
                return data[start:start+size]
    raise ValueError("Missing executable code section")


def audit(z, args):
    errors, risks, stats = [], [], {}
    names = [k for k in z.namelist() if not k.endswith("/")]
    if len(names) != len({k.casefold() for k in names}):
        errors.append("Archive contains duplicate Windows paths")
    checked = set()

    def check(test, message):
        if not test:
            errors.append(message)

    def payload(key, source=None):
        data = z.read(key)
        check(bool(data), f"Empty file {key}")
        if source is not None:
            check(data == (ROOT / source).read_bytes(), f"Source differs from installer {source}")
        if args.mod and key not in checked:
            local = args.mod / key.split("/", 1)[1]
            check(local.is_file() and local.read_bytes() == data, f"Missing or different installed file {local}")
        checked.add(key)
        return data

    def source(key):
        return (ROOT / key).read_text(encoding="utf-8-sig")

    def node(root, path):
        for part in path.split("/"):
            matches = root.findall(f"./*[@name='{part}']")
            if len(matches) != 1:
                raise ValueError(f"Expected one named tile {path}, got {len(matches)} at {part}")
            root = matches[0]
        return root

    def fields(element, **expected):
        for key, wanted in expected.items():
            found = element.findall(key)
            check(len(found) == 1 and (found[0].text or "").strip() == str(wanted),
                  f"{element.get('name')} expected {key}={wanted}")

    menus = {k: parse_menu(payload(PREFABS + k + ".xml", "eyebot/" + v + ".xml"))
             for k, v in XML_FILES.items()}
    panel, tab, full = (menus[k] for k in ("wrist", "filthy_tab", "full_filthy"))
    check(full.get("name") == "FilthyMenu" and full.findtext("class") == "1005", "Full menu class")
    check([x.get("src") for x in node(full, "GLOW_BRANCH").findall("include")] ==
          ["RobCoEyebot/wrist.xml", "nvvr/pipboy_tabs.xml"], "Missing or reordered glow-branch includes")
    check(panel.get("name") == "RobCoEyebotWrist" and tab.get("name") == "FC_TabFilthy", "Menu tile names")
    fields(panel, width=960, height=768)
    fields(node(panel, "Settings"), visible=0)
    fields(node(panel, "Page"), visible=0)
    header = source("eyebot/wrist_page.hpp")
    plugin = source("eyebot/plugin.cpp")
    ids = button_ids(header)
    fields(tab, id=ids["Tab"], target=1, string="FILTHY")
    section = node(panel, "FilthyPages")
    fields(section, visible=0, width=960, height=768)
    tabs = ["General", "Eyebot", "Voice", "Pool", "Workshop", "Equipment"]
    check(len(list(section.iter("hotrect"))) == len(tabs), "Unexpected section tab count")
    for i, name in enumerate(tabs):
        fields(node(section, name), id=ids[name+"Subtab"], _x=80+160*i, _y=642, visible=0, target=0)
        check(ids[name+"Subtab"] == 7125+i and '"FilthyPages/'+name+'"' in header,
              "Full page selector mismatch for "+name)
    stats["full_page_tabs"] = tabs
    for name, x, y in (("Back", 155, 608), ("Less", 375, 608), ("More", 490, 608)):
        fields(node(panel, "Settings/" + name), id=ids["Settings" + name], _x=x, _y=y)
    ui = source("settings_ui.hpp")
    for key, value in (("DeviceRows", 7), ("MaxTabs", 6)):
        check(bool(re.search(rf"\b{key}\s*=\s*{value}\s*;", ui)), f"Check XML capacity against {key}")
    for i in range(7):
        key = f"Settings/Row{i}"
        number = ids["SettingsRow0"] + i if i < 5 else ids[f"SettingsRow{i}"]
        fields(node(panel, key), id=number, x=60, y=156 + 52*i, width=840, height=46)
        node(panel, key + "/Caption")
        node(panel, key + "/Value")
    for i in range(6):
        fields(node(panel, f"Settings/SubTab{i}"), id=ids["SettingsSubTab0"] + i, visible=0, target=0, _y=104)
    for key in ("FocusBand", "FocusBar", "TabMarker"):
        fields(node(panel, "Settings/" + key), target=0, visible=0)
    for key in ("Title", "PageInfo", "Detail", "FlatHint", "BackPrompt", "SelectPrompt",
                "SelectLabel", "EquipmentLayout"):
        node(panel, "Settings/" + key)
    # Back and LibBack deliberately share 7110 on mutually exclusive screens.
    screens = {"Flight": "Deploy Stay Snap Record Save Clips Navigate Stow Back",
               "Library": "Next Previous Trash ConfirmTrash LibBack"}
    for group, buttons in screens.items():
        for action in buttons.split():
            button = node(panel, "Page/" + group + "/" + action)
            fields(button, id=ids["Back" if action == "LibBack" else action])
            if group == "Library":
                fields(button, visible=0, target=0)
    for branch in ("Settings", "Page/Flight", "Page/Library"):
        keys = [t.findtext("id") for t in node(panel, branch).iter("hotrect")] + [tab.findtext("id")] + [t.findtext("id") for t in section.iter("hotrect")]
        check(None not in keys and len(keys) == len(set(keys)), f"Duplicate or missing action ID in {branch}")
    recorded = {int(n) for n in re.findall(r"menu\.add\((\d+)", source("eyebot/camera_menu.hpp"))}
    check(recorded == {int(n.findtext("id")) for n in node(panel, "Page").iter("hotrect")},
          "Worn Eyebot choices and full menu have different action IDs")
    stats["xml_hotrects"] = len(list(panel.iter("hotrect"))) + 1
    stats["eyebot_action_ids"] = sorted(recorded)
    # The worn screen uses smaller, independently scrolling windows. An entire
    # page may fit the paused menu and still require paging in the other path.
    paint = source("eyebot/wrist_paint.hpp")
    check("camera_menu::choices" in paint and "camera_menu::choices" in plugin,
          "Worn and paused Eyebot no longer share the same choices, review navigation")
    check("wrist_paint::page(" in source("eyebot/native_wrist.hpp") and
          "page(dc,view,photo)" in source("eyebot/native_wrist_frame.hpp").replace(" ", ""),
          "Review worn and composed native frame painter paths")
    visible_rows = re.search(r"constexpr int visibleRows\s*=\s*(\d+)", paint)
    if not visible_rows:
        raise ValueError("Review visible worn rows against the full Pip-Boy")
    stats["worn_flat_rows"] = int(visible_rows[1])
    if args.host:
        dll = args.host / "NVSE/Plugins/TTWVR.dll"
        stats["host_sha256"] = hashlib.sha256(dll.read_bytes()).hexdigest()
        check(stats["host_sha256"] == HOST_SHA, "Host differs from TTWVR 1.3.1")
        stock = parse_menu((args.host / "menus/prefabs/nvvr/pipboy_tabs.xml").read_bytes())
        check(stock.get("name") == "NVVR_PipboyTabs", "Unexpected TTWVR tab row")
        centers = [int(stock.findtext("x")) + int(t.findtext("_x")) for t in
                   [node(stock, "NVVR_Tab" + s) for s in ("Stats", "Items", "Data")] + [tab]]
        check(all(lo <= center / 960 <= hi for center, (lo, hi) in zip(centers,
                  ((.25, .375), (.435, .56), (.62, .745), (.805, .94)))), "Category outside full pointer hit area")
        stats["category_centers"] = centers
    if args.profile:
        entries = [line.strip() for line in (args.profile / "plugins.txt").read_text(encoding="utf-8-sig").splitlines()]
        enabled = "*" if any(line.startswith("*") for line in entries) else ""
        active = {entry.casefold() for entry in entries if entry.startswith(enabled)}
        check((enabled + "RobCo Eyebot.esp").casefold() in active, "Eyebot ESP absent or disabled in profile")
        stats["profile_archery_esp"] = (enabled + "FCArchery.esp").casefold() in active

    # The terminal installer separates the default DLL into Standard, so the
    # Archery variant and the default binary never compete in the same job.
    core = STANDARD if STANDARD in names else CORE
    if args.mod and ARCHERY in names:
        installed = args.mod / core.split("/", 1)[1]
        if installed.is_file() and installed.read_bytes() == z.read(ARCHERY):
            core = ARCHERY
    if args.mod and args.profile:
        check(stats["profile_archery_esp"] == (core == ARCHERY), "Profile and installed Archery DLL disagree")
    if core == ARCHERY:
        payload("Archery/FCArchery.esp")
    input_folder = ("Archery" if core == ARCHERY else
                    "Standard" if "Standard" + INPUT_PATH + ".dll" in names else "GameInput")
    input_dll = input_folder + INPUT_PATH + ".dll"
    payload("GameInput" + INPUT_PATH + ".json")
    native = payload(NATIVE)
    for name, data, local in ((NATIVE, native, "eyebot/FilthyCasualNativeSettings.dll"),
                              (core, payload(core), "SeatedControls.dll" if core != ARCHERY else None),
                              (input_dll, payload(input_dll), "SeatedInput.dll" if core != ARCHERY else None)):
        code = code_section(data)
        stats[name] = hashlib.sha256(data).hexdigest()
        if args.build and local:
            check(code == code_section((args.build / local).read_bytes()), f"Rebuilt .text differs from {name}")

    for group, module, files in (
            ("Wrist", "FilthyMenu", "BindClick Click ReadSticks ReadTile"),
            ("Eyebot", "EyebotRecorder", "AttachCamera AttachOptics BindRemote CheckPath Deploy DetachCamera Move "
                                        "OnInventory ProjectMovie ProjectStill Stow")):
        for script in files.split():
            path = f"{group}/{script}.txt"
            payload(module + "/NVSE/user_defined_functions/FilthyCasual/" + path, "eyebot/scripts/" + path)
    for module in ("FilthyMenu", "EyebotRecorder", "Flashlight"):
        payload(f"{module}/NVSE/Plugins/FilthyField/{module}.ini")
    payload("EyebotRecorder/RobCo Eyebot.esp")
    payload("Flashlight/NVSE/Plugins/SeatedControls.ini")
    for module, path in (("EyebotRecorder", "RobCoEyebot/Recorder"), ("Flashlight", "FilthyCasual/wrist-beam"),
                         ("FilthyMenu", "FilthyCasual/filthy-wrist-key")):
        model = payload(f"{module}/meshes/{path}.nif")
        textures = {m.decode().replace("\\", "/") for m in re.findall(rb"textures[\\\/][\w.\\/-]+\.dds", model, re.I)}
        check(textures, f"No texture references in {path}")
        for texture in sorted(textures):
            if not texture.lower().startswith("textures/pipboy3000/"):
                # The recorder mesh and the menu XML share the camera screen.
                # Verify the menu is installed on the recorder route, too.
                if module == "EyebotRecorder" and texture.casefold() == "textures/robcoeyebot/screen.dds":
                    sys.path.insert(0, str(ROOT / "tools"))
                    from fc_catalog import choose, folders
                    for key in ("FilthyMenu", "EyebotRecorder"):
                        check("FilthyMenu" in folders(choose("custom", {key})), key+" missing screen provider")
                    payload("FilthyMenu/" + texture)
                else:
                    payload(module + "/" + texture)
    for filename in sorted({n.text.replace("\\", "/") for n in panel.iter("filename")}):
        if filename.startswith("Interface/"):
            continue  # Base-game files are outside this installer.
        if "FilthyMenu/textures/" + filename in names:
            payload("FilthyMenu/textures/" + filename)
        elif filename.startswith("RobCoEyebot/"):
            payload("EyebotRecorder/textures/" + filename)
            risks.append(f"Menu XML references optional {filename} even in a menu-only installation")
        else:
            errors.append(f"Missing menu texture {filename}")

    # Validate every skin the controller editor can select, including the
    # generic fallback. Match the LCD binary layout consumed by device_art.hpp.
    device = "FilthyMenu/textures/FilthyCasual/Device/"
    profiles = [re.findall(r'"([^"]*)"', line) for line in source("controller_profiles.hpp").splitlines()
                if line.lstrip().startswith('{"') and "/interaction_profiles/" in line]
    check(bool(profiles), "No controller profiles found")
    stats["profiles_without_thumbrests"] = []
    stats["profiles_without_trigger_touch"] = []
    for profile in profiles:
        if len(profile) != 75:
            raise ValueError(f"Review input indexing for profile {profile[0]}")
        if not all(profile[5 + index] for index in (19, 20)):
            stats["profiles_without_thumbrests"].append(profile[0])
        if not all(profile[5 + index] for index in (27, 28)):
            stats["profiles_without_trigger_touch"].append(profile[0])
        for hand in ("left", "right"):
            filename = f"{profile[3]}-{hand}.lcd"
            raw = payload(device + filename, "assets/device-art/" + filename)
            magic, count = struct.unpack_from("<II", raw)
            check(magic == 0x31444346 and 0 < count < 128 and len(raw) == 8 + 8*count + 122*180*4,
                  f"Invalid controller atlas {filename}")
    stats["controller_atlases"] = len(profiles)*2

    # These are explicit review flags. They cannot prove what the engine renders.
    if not panel.findall("./*[@name='FilthyPages']") and b"FilthyPages/General" in native and \
            re.search(r"state&pages::bit\(page\)", plugin) and "GeneralTab" in source("eyebot/wrist_frame.hpp"):
        risks.append("Full pointer still targets FilthyPages while the panel has no visible FilthyPages")
    for name in ("general", "eyebot", "voice", "pool", "build", "equipment"):
        key = device + name + ".dds"
        if key in names:
            raw = payload(key, "assets/device-art/" + name + ".dds")
            dds = struct.unpack_from("<32I", raw)
            check(dds[0] == 0x20534444 and dds[3:5] == (64, 64) and dds[22] == 32 and
                  dds[26] == 0xFF000000 and len(raw) >= 128 + 64*64*4, f"Invalid worn icon {name}")
        elif f'"{name}"' in source("eyebot/device_art.hpp") or "icons[active]" in header:
            risks.append(f"Optional section icon missing from installer {name}.dds")
    if b"Page/Flight/Back" in native and b"LibBack" not in native:
        risks.append("Back selection highlights Flight/Back only, even on Library/LibBack")
    if not re.search(r"(?:layoutLibrary|libraryChoices|Library/Next/(?:visible|target))", header + plugin):
        risks.append("Check library action visibility for empty, single-clip and delete-confirmation states")
    stats["payloads_checked"] = len(checked)
    return {"offline_only": True, "errors": errors, "review": risks, "checks": stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / "outputs/Filthy Casuals TTWVR 1.3.1 - Terminal.zip")
    for key in ("mod", "profile", "host", "build"):
        parser.add_argument("--" + key, type=Path)
    parser.add_argument("--inspect", action="store_true", help="Report review flags without failing on them")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        with zipfile.ZipFile(args.archive) as z:
            result = audit(z, args)
    except (OSError, ET.ParseError, zipfile.BadZipFile, ValueError, KeyError, IndexError, struct.error) as e:
        result = {"offline_only": True, "errors": [str(e)], "review": [], "checks": {}}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("Offline Pip-Boy checks only")
        for key, value in result["checks"].items():
            print(key, value)
        for group in ("errors", "review"):
            for issue in result[group]:
                print(group.upper(), issue)
    return int(bool(result["errors"] or (result["review"] and not args.inspect)))


if __name__ == "__main__":
    sys.exit(main())
