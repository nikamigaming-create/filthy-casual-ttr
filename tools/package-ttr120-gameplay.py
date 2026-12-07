"""Build and validate the TTR 1.2 gameplay candidate from the field release."""
from current_controls_manual import render_manual
from itertools import product
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
outputs = root / "outputs"
modules = {
    "GroundVehicles": ("Uhmatt Roadster (experimental)", "Requires Uhmatt Drivable Cars 8b installed separately. Left stick steers, right trigger accelerates, left trigger brakes and B exits."),
    "WeaponWheel": ("Weapon wheel", "Hold the left thumbrest and double-tap the right thumbrest. Touch a weapon to draw it."),
    "ConsumableWheel": ("Aid wheel", "Hold the right thumbrest and double-tap the left thumbrest. Touch an aid item to hold it in the right hand."),
    "FingerGestures": ("Articulated fingers", "Animate empty hands from grip and controller touches."),
    "FilthyMenu": ("FILTHY on both Pip-Boys", "Adds a FILTHY tab to the worn and full-size Pip-Boys."),
    "MouthConsumption": ("Auto mouth use", "Hold a selected food or drink to your mouth to consume it. Requires the aid wheel."),
    "ReloadMode": ("Automatic reload (switchable)", "Reloads for you using Kupo's own reload setting. Switch between Automatic and Manual from FILTHY on the Pip-Boy. Manual keeps his physical reload."),
    "ControllerRemapping": ("Saved controls", "Edit and store controller profiles. Select FILTHY for access on the Pip-Boy."),
}
ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")


def xml(element):
    ET.indent(element)
    return ET.tostring(element, encoding="utf-8", xml_declaration=True)


def flag(plugin, name):
    flags = plugin.find("conditionFlags")
    if flags is None:
        flags = ET.Element("conditionFlags")
        plugin.insert(list(plugin).index(plugin.find("typeDescriptor")), flags)
    ET.SubElement(flags, "flag", name=name).text = "on"


def shared(config, name, options):
    pattern = ET.SubElement(config.find("./conditionalFileInstalls/patterns"), "pattern")
    deps = ET.SubElement(pattern, "dependencies", operator="Or")
    for option in options:
        ET.SubElement(deps, "flagDependency", flag=option, value="on")
    ET.SubElement(ET.SubElement(pattern, "files"), "folder", source=name, destination="")


def build():
    with ZipFile(outputs / "Filthy-Casuals-TTR-1.2-Modular-Preview.zip") as archive:
        payload = {n: archive.read(n) for n in archive.namelist() if not n.endswith("/")}
    config = ET.fromstring(payload["fomod/ModuleConfig.xml"])
    config.find("moduleName").text = "Filthy Casuals for TTR 1.2 · Gameplay candidate"
    plugins = config.findall(".//plugins/plugin")
    lamp = next(p for p in plugins if p.find("./files/folder").get("source") == "Flashlight")
    flag(lamp, "Flashlight")
    steps = config.find("installSteps")
    step = ET.Element("installStep", name="Wheels, hands and Pip-Boy")
    steps.insert(1, step)
    groups = ET.SubElement(step, "optionalFileGroups", order="Explicit")
    for group, keys in (("Inventory", ("WeaponWheel","ConsumableWheel","MouthConsumption")), ("Hands and controls", ("FingerGestures","FilthyMenu","ControllerRemapping")), ("Reload", ("ReloadMode",)), ("Ground driving", ("GroundVehicles",))):
        options = ET.SubElement(ET.SubElement(groups,"group", name=group, type="SelectAny"), "plugins", order="Explicit")
        for key in keys:
            title, description = modules[key]
            plugin = ET.SubElement(options, "plugin", name=title)
            ET.SubElement(plugin, "description").text = description
            ET.SubElement(ET.SubElement(plugin, "files"), "folder", source=key, destination="")
            ET.SubElement(ET.SubElement(plugin, "typeDescriptor"), "type", name="Optional")
            flag(plugin, key)
            payload[f"{key}/NVSE/Plugins/FilthyField/{key}.ini"] = b"[Gameplay]\r\n"
    shared(config, "GameCore", ["Flashlight", *modules])
    shared(config, "GameInput", modules)
    del payload["Flashlight/NVSE/Plugins/SeatedControls.dll"]
    def add(folder, dest, src):
        key = f"{folder}/{dest}"
        if key in payload:
            raise ValueError(f"Duplicate payload {key}")
        payload[key] = (root / src).read_bytes()
    add("GameCore", "NVSE/Plugins/SeatedControls.dll", "build/SeatedControls.dll")
    add("GameInput", "NVSE/Plugins/SeatedControls/SeatedInput.dll", "build/SeatedInput.dll")
    add("GameInput", "NVSE/Plugins/SeatedControls/SeatedInput.json", "SeatedInput.json")
    add("GameInput", "NVSE/user_defined_functions/FilthyCasual/Player/WheelProfileSave.txt", "native-scripts/FilthyCasual/Player/WheelProfileSave.txt")
    add("GameInput", "licenses/miniz-LICENSE.txt", "third_party/miniz/LICENSE")
    art=root/"assets/controls"
    for asset in sorted(art.rglob("*")):
        if asset.is_file() and asset.suffix in {".mesh",".png",".json",".md",".txt"}:
            dest="NVSE/Plugins/SeatedControls/Controls/"+asset.relative_to(art).as_posix()
            add("ControllerRemapping",dest,asset)
    add("ControllerRemapping","docs/CONTROLS-EDITOR.md","installer/controls-editor-1.2.md")
    for name in ("Configure Controls.cmd","tools/controls-editor.html"):
        add("ControllerRemapping",name,name)
    add("FilthyMenu","NVSE/Plugins/FilthyCasualNativeSettings.dll","build/eyebot/FilthyCasualNativeSettings.dll")
    for name, src in (("wrist","general_settings"),("filthy_tab","filthy_tab"),("full_filthy","full_filthy")):
        add("FilthyMenu",f"menus/prefabs/RobCoEyebot/{name}.xml",f"eyebot/{src}.xml")
    for name in ("BindClick", "Click", "ReadSticks", "ReadTile"):
        add("FilthyMenu", f"NVSE/user_defined_functions/FilthyCasual/Wrist/{name}.txt", f"eyebot/scripts/Wrist/{name}.txt")
    for asset in (root/"assets/device-art").iterdir():
        if asset.suffix==".lcd" or asset.name in {"general.dds","select.dds","back.dds"}:
            add("FilthyMenu","textures/FilthyCasual/Device/"+asset.name,asset)
    add("GroundVehicles","NVSE/Plugins/FilthyCasualVehicles.dll","build/vehicle-vr/FilthyCasualVehicles.dll")
    payload["GroundVehicles/NVSE/Plugins/FilthyCasualVehicles.ini"] = b"[Driving]\r\nExperimentalArcadeHandling=1\r\n"
    for name in ("FilthyCasualVehiclesInput.dll","FilthyCasualVehiclesInput.json"):
        src=("build/vehicle-vr/" if name.endswith(".dll") else "vehicle-vr/")+name
        add("GroundVehicles","NVSE/Plugins/FilthyCasualVehicles/"+name,src)
    for name in ("ReadVariable","WriteVariable","AllowCombat","ReadFrequency","SetFrequency","RefreshSeat","ShowPilot","StartSeatIdle","StopSeatIdle"):
        dest=f"NVSE/user_defined_functions/FilthyCasual/Vehicles/{name}.txt"
        add("GroundVehicles",dest,f"native-scripts/FilthyCasual/Vehicles/{name}.txt")
    key = "meshes/FilthyCasual/filthy-wrist-key.nif"
    add("FilthyMenu", key, "build/wrist-light-assets/"+key)
    payload["fomod/ModuleConfig.xml"] = xml(config)
    info=ET.fromstring(payload["fomod/info.xml"])
    info.find("Name").text=config.findtext("moduleName")
    info.find("Version").text="0.5.0-qa"
    info.find("Description").text="Field kit plus five gameplay modules and experimental Roadster support for local testing."
    payload["fomod/info.xml"]=xml(info)
    supplement = (root/"installer/gameplay-controls.txt").read_text(encoding="utf-8-sig")
    guide_key="Reference/docs/TTR-1.2-controls.txt"
    guide=payload[guide_key].decode("utf-8-sig").replace("\r\n","\n")
    start=guide.index("## Earlier Filthy scheme")
    end=guide.index("\n#",start+2)
    guide=guide[:start]+"## Gameplay options\nThe gameplay page of the installer adds independent wheel, finger, Pip-Boy, control profile and ground driving options. Their bindings appear in the Gameplay options chapter.\n"+guide[end:]
    guide=guide.rstrip()+"\n\n"+supplement
    payload[guide_key]=guide.encode("utf-8")
    payload["Reference/docs/Kupos-Controls-TTR-1.2.pdf"]=render_manual(guide)
    payload["Readme/docs/Filthy-gameplay-controls.txt"]=supplement.encode()
    target = outputs/"Filthy-Casuals-TTR-1.2-Gameplay-QA.zip"
    with NamedTemporaryFile(dir=outputs, suffix=".zip", delete=False) as temp:
        staged=Path(temp.name)
    try:
        with ZipFile(staged,"w",ZIP_DEFLATED) as out:
            for name,data in payload.items():out.writestr(name,data)
        with ZipFile(staged) as out:
            if out.testzip():raise ValueError("Archive CRC failure")
            validate(ET.fromstring(out.read("fomod/ModuleConfig.xml")),out.namelist())
        staged.replace(target)
    finally:
        staged.unlink(missing_ok=True)
    print(target)


def validate(config, names):
    folders={}
    for name in names:
        folder, dest=name.split("/",1)
        folders.setdefault(folder,set()).add(dest.casefold())
    choices=config.findall(".//plugins/plugin")
    count=0
    for states in product((False,True),repeat=len(choices)):
        selected=[opt for opt,on in zip(choices,states) if on]
        flags={f.get("name") for opt in selected for f in opt.findall("./conditionFlags/flag") if f.text=="on"}
        route=[f.get("source") for f in config.findall("./requiredInstallFiles/folder")]
        route.extend(f.get("source") for p in selected for f in p.findall("./files/folder"))
        for pattern in config.findall("./conditionalFileInstalls/patterns/pattern"):
            if any(d.get("flag") in flags for d in pattern.findall("./dependencies/flagDependency")):
                route.extend(f.get("source") for f in pattern.findall("./files/folder"))
        files=set()
        for key in route:
            if files & folders[key]: raise ValueError(f"Overlapping files at {key} in {route}")
            files.update(folders[key])
        game=bool(flags.intersection(modules))
        for path,expected in (("NVSE/Plugins/SeatedControls.dll",game or "Flashlight" in flags),("NVSE/Plugins/SeatedControls/SeatedInput.dll",game),("NVSE/Plugins/FilthyCasualNativeSettings.dll","FilthyMenu" in flags)):
            if (path.casefold() in files)!=expected:raise ValueError(f"Wrong file {path} in {route}")
        for key in modules:
            if (f"nvse/plugins/filthyfield/{key}.ini".casefold() in files)!=(key in flags):raise ValueError(key)
        count+=1
    print(f"{count} installer selections verified")


if __name__=="__main__":
    build()
