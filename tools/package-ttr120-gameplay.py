"""Build and validate the TTR 1.2 gameplay candidate from the field release."""
from current_controls_manual import render_manual
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
outputs = root / "outputs"
modules = {
    "GroundVehicles": ("Ground driving for Uhmatt cars", "Requires Uhmatt Drivable Cars 8b installed separately. Arcade handling for all 28 Uhmatt models, physical steering wheel on supported cars, companion & doggo (Dogmeat/Rex) passenger seating, left stick steers, right trigger accelerates, left trigger brakes and B exits."),
    "VertibirdFlight": ("Vertibird flight & physical cockpit", "Requires Vertibird Player Home 4.18 installed separately. Authentic Fallout NV cockpit hull & console with embedded forward nose-eye display, companion & doggo seating, physical right-hand cyclic and left-hand collective, thumbstick trim, and B to land."),
    "CreatureRiding": ("FO3 & FNV Creature Riding", "Mount and ride Two-Headed Brahmin (including Caravan Pack Brahmin), Bighorners, Yao Guai, Nightstalkers, Giant Radscorpions, and Deathclaws (hidden rear sneak-mount) across both Capital and Mojave Wastelands."),
    "Settlements": ("Settlement builder", "Requires Wasteland Forts. Point, then tap A or trigger. Grip is optional."),
    "CityPlans": ("Free building and city plans", "Includes Settlements. Requires Wasteland Forts. Enable Filthy City Plans.esp. Turn on Free building before entering placement."),
    "FactionCompany": ("Recruitment and guard posts", "Includes Settlements. Requires TTW, YUPTTW.esm, EnclaveCommanderNV.esm, Wasteland Forts and WF Addon - TTW.esp. Load Filthy Casual Faction Company.esp after the TTW addon."),
    "TroopCommand": ("Troop command & Field Kit", "Requires EnclaveCommanderNV.esm. Radio, marker placement and VR Field Kit orders. Access from the WORLD tab on FILTHY."),
    "EyebotRecorder": ("RobCo Eyebot camera & MP4 recorder", "Deployable hovering Eyebot camera with live curved Wrist-Boy preview, green snapshots, color H.264 MP4 recording, and clip browser. Access from QUICK or WORLD on FILTHY (enable RobCo Eyebot.esp)."),
    "Pool": ("Prospector Saloon pool", "Requires Pool Tables Of The Mojave. Enable Pool Table Minigame.esp, Filthy Casual Pool.esp, Filthy Casual Pool Equipment.esp and Filthy Sunny Stakes.esp. Choose Sunny's skill before a rack."),
    "WeaponWheel": ("Weapon wheel", "Hold the left thumbrest and double-tap the right thumbrest. Touch a weapon to draw it. Supports custom layouts and saved profiles."),
    "ConsumableWheel": ("Aid wheel", "Hold the right thumbrest and double-tap the left thumbrest. Touch an aid item to hold it in the right hand. Supports custom layouts and saved profiles."),
    "MouthConsumption": ("Auto mouth use", "Hold a selected food or drink to your mouth to consume it hands-free. Requires the aid wheel."),
    "HolsterLayer": ("Holster previews and saved slots", "Preview an item as you reach for its holster. Save a layout with your favorites."),
    "ReloadMode": ("Automatic reload (switchable)", "Reloads for you using Kupo's own reload setting. Switch between Automatic and Manual from FILTHY on the Pip-Boy. Manual keeps his physical reload."),
    "WeaponTutorial": ("Weapon reload tutorials", "Turning on the guide selects manual reload. Automatic reload turns the guide off."),
    "ControlsBook": ("Physical Controls Book", "Illustrated in-game reference book updated for TTR 1.2 controls. Left hand holds; triggers or right stick turn pages."),
    "WorldPanels": ("Stable HUD & beside-speaker dialogue", "Anchors world target/loot HUDs and places dialogue panels beside the speaker. Off restores native layout."),
    "FingerGestures": ("Articulated fingers", "Animate empty hands from grip and controller touches."),
    "FilthyMenu": ("FILTHY on both Pip-Boys", "Adds a FILTHY tab to the worn and full-size Pip-Boys."),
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
    config.find("moduleName").text = "Filthy Casuals for TTR 1.2 / Private modular QA"
    plugins = config.findall(".//plugins/plugin")
    lamp = next(p for p in plugins if p.find("./files/folder").get("source") == "Flashlight")
    flag(lamp, "Flashlight")
    steps = config.find("installSteps")
    step = ET.Element("installStep", name="Wheels, hands and Pip-Boy")
    steps.insert(1, step)
    groups = ET.SubElement(step, "optionalFileGroups", order="Explicit")
    for group, keys in (("Inventory & holsters", ("WeaponWheel","ConsumableWheel","MouthConsumption","HolsterLayer")), ("Hands, HUD & controls", ("FingerGestures","FilthyMenu","ControllerRemapping","WorldPanels")), ("Reload & reference", ("ReloadMode","WeaponTutorial","ControlsBook")), ("Camera, vehicles & world", ("EyebotRecorder","Pool","GroundVehicles","VertibirdFlight","CreatureRiding","Settlements","CityPlans","FactionCompany","TroopCommand"))):
        options = ET.SubElement(ET.SubElement(groups,"group", name=group, type="SelectAny"), "plugins", order="Explicit")
        for key in keys:
            title, description = modules[key]
            plugin = ET.SubElement(options, "plugin", name=title)
            ET.SubElement(plugin, "description").text = description
            files=ET.SubElement(plugin,"files")
            if key not in ("FilthyMenu","Settlements"):
                ET.SubElement(files,"folder",source=key,destination="")
            ET.SubElement(ET.SubElement(plugin, "typeDescriptor"), "type", name="Optional")
            flag(plugin, key)
            payload[f"{key}/NVSE/Plugins/FilthyField/{key}.ini"] = b"[Gameplay]\r\n"
    shared(config, "GameCore", ["Flashlight", *modules])
    shared(config, "GameInput", modules)
    shared(config, "VehicleRuntime", ["GroundVehicles", "VertibirdFlight", "CreatureRiding"])
    shared(config, "Settlements", ["Settlements","CityPlans","FactionCompany"])
    shared(config, "FieldControllerArt", ["Settlements","CityPlans","FactionCompany","TroopCommand"])
    shared(config, "FilthyMenu", ["FilthyMenu","GroundVehicles","VertibirdFlight","WeaponWheel","ConsumableWheel","HolsterLayer","EyebotRecorder","Settlements","CityPlans","FactionCompany","TroopCommand","Pool"])
    del payload["Flashlight/NVSE/Plugins/SeatedControls.dll"]
    payload["Flashlight/NVSE/Plugins/FilthyField/Flashlight.ini"] = b"[Gameplay]\r\n"
    def add(folder, dest, src):
        key = f"{folder}/{dest}"
        if key in payload:
            raise ValueError(f"Duplicate payload {key}")
        # Fallout 1 and 2 are built on the player's own machine from the player's own copies. Nothing made from them is ever packed.
        if any(k in f"{key} {src}".lower() for k in ("fcworlds","fcfallout","work/worlds","work\\worlds","build/worlds","build\\worlds")):
            raise ValueError(f"Made from an old game, never shipped: {key}")
        payload[key] = (root / src).read_bytes()
    add("GameCore", "NVSE/Plugins/SeatedControls.dll", "build/SeatedControls.dll")
    payload["FieldRuntime/NVSE/Plugins/FilthyFieldComfort.dll"] = (root / "build/FilthyFieldComfort.dll").read_bytes()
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
    add("FilthyMenu","NVSE/user_defined_functions/FilthyCasual/Classic/Rest.txt","eyebot/scripts/Classic/Rest.txt")
    for asset in (root/"assets/device-art").iterdir():
        if asset.suffix==".lcd" or asset.name in {"general.dds","select.dds","back.dds"}:
            add("FilthyMenu","textures/FilthyCasual/Device/"+asset.name,asset)
    add("VehicleRuntime","NVSE/Plugins/FilthyCasualVehicles.dll","build/vehicle-vr/FilthyCasualVehicles.dll")
    payload["VehicleRuntime/NVSE/Plugins/FilthyCasualVehicles.ini"] = b"[Driving]\r\nExperimentalArcadeHandling=1\r\n"
    for name in ("FilthyCasualVehiclesInput.dll","FilthyCasualVehiclesInput.json"):
        src=("build/vehicle-vr/" if name.endswith(".dll") else "vehicle-vr/")+name
        add("VehicleRuntime","NVSE/Plugins/FilthyCasualVehicles/"+name,src)
    for name in ("ReadVariable","WriteVariable","AllowCombat","ReadFrequency","SetFrequency","RefreshSeat","ShowPilot","StartSeatIdle","StopSeatIdle"):
        dest=f"NVSE/user_defined_functions/FilthyCasual/Vehicles/{name}.txt"
        add("VehicleRuntime",dest,f"native-scripts/FilthyCasual/Vehicles/{name}.txt")
    for name in ("StartEngineIdle","StartEngineDrive","StopEngine"):
        add("GroundVehicles",f"NVSE/user_defined_functions/FilthyCasual/Vehicles/{name}.txt",f"native-scripts/FilthyCasual/Vehicles/{name}.txt")
    for name in ("Tune","Notify","NotifyOff"):
        add("VehicleRuntime",f"NVSE/user_defined_functions/FilthyCasual/Radio/{name}.txt",f"native-scripts/FilthyCasual/Radio/{name}.txt")
    add("VertibirdFlight","NVSE/user_defined_functions/FilthyCasual/Vehicles/FlightSeatLocks.txt","native-scripts/FilthyCasual/Vehicles/FlightSeatLocks.txt")
    add("VertibirdFlight","meshes/FilthyCasual/flight-controls.nif","build/flight-assets/meshes/FilthyCasual/flight-controls.nif")
    for tex in ("steel","rubber","flat_n"):
        add("VertibirdFlight",f"textures/FilthyCasual/flight-{tex}.dds",f"build/wrist-light-assets/textures/FilthyCasual/lamp-{tex}.dds")
    add("VertibirdFlight","textures/FilthyCasual/flight-screen.dds","build/eyebot-content/textures/RobCoEyebot/screen.dds")
    add("Settlements","NVSE/Plugins/FilthyCasualSettlements.dll","build/settlement-vr/FilthyCasualSettlements.dll")
    for name in ("BrowsePieces","Company","GuardPost","OpenCatalog","ResidentRival"):
        dest=f"NVSE/user_defined_functions/FilthyCasual/Forts/{name}.txt"
        add("Settlements",dest,f"native-scripts/FilthyCasual/Forts/{name}.txt")
    city=root/"work/settlement-vr/qa-city"
    add("CityPlans","Filthy City Plans.esp",city/"Filthy City Plans.esp")
    for script in (city/"NVSE").rglob("*.txt"):
        rel=script.relative_to(city/"NVSE")
        source=root/"settlement-vr/city-scripts"/rel
        add("CityPlans",script.relative_to(city).as_posix(),source if source.is_file() else script)
    add("FactionCompany","Filthy Casual Faction Company.esp","work/settlement-vr/qa-company/Filthy Casual Faction Company.esp")
    add("FieldControllerArt","NVSE/Plugins/FilthyCasualEnclave.dll","build/enclave-vr/FilthyCasualEnclave.dll")
    fc = root / "assets/field-controller"
    for sub in ("meshes", "textures"):
        if (fc / sub).is_dir():
            for asset in sorted((fc / sub).rglob("*")):
                if asset.is_file():
                    add("FieldControllerArt", asset.relative_to(fc).as_posix(), asset)
    eb = root / "build/eyebot-content"
    add("EyebotRecorder", "RobCo Eyebot.esp", eb / "RobCo Eyebot.esp")
    add("EyebotRecorder", "meshes/RobCoEyebot/Recorder.nif", eb / "meshes/RobCoEyebot/Recorder.nif")
    for tex in ("screen.dds", "wrist-backing.dds"):
        add("EyebotRecorder", f"textures/RobCoEyebot/{tex}", eb / "textures/RobCoEyebot" / tex)
    for fn in sorted((eb / "NVSE/user_defined_functions/FilthyCasual/Eyebot").glob("*.txt")):
        add("EyebotRecorder", f"NVSE/user_defined_functions/FilthyCasual/Eyebot/{fn.name}", fn)
    pm = root / "build/pool-vr/mod"
    add("Pool", "NVSE/Plugins/FilthyCasualPool.dll", "build/pool-vr/FilthyCasualPool.dll")
    add("Pool", "NVSE/Plugins/FilthyCasualPool/FilthyCasualPoolInput.dll", "build/pool-vr/FilthyCasualPoolInput.dll")
    add("Pool", "NVSE/Plugins/FilthyCasualPool/FilthyCasualPoolInput.json", "pool-vr/FilthyCasualPoolInput.json")
    add("Pool", "Filthy Casual Pool.esp", pm / "Filthy Casual Pool.esp")
    for kf in sorted((pm / "meshes/Characters/_Male/IdleAnims/FilthyCasualPool").glob("SpecialIdle_FCPool_*.kf")):
        add("Pool", kf.relative_to(pm).as_posix(), kf)
    for udf in sorted((pm / "NVSE/user_defined_functions").rglob("*.txt")):
        add("Pool", udf.relative_to(pm).as_posix(), udf)
    for script in sorted((root / "pool-vr/snooker").glob("Snooker*.txt")):
        dest = f"NVSE/user_defined_functions/FilthyCasualPool/{script.name}"
        if f"Pool/{dest}" not in payload:
            add("Pool", dest, script)
    # Private QA only. Build from the owned master and matched equipment.
    sys.path.insert(0,str(root/"pool-vr"))
    from equipment_scripts import init_script, room_decor_script
    from sunny_stakes import generate, allow_prize_cues
    eq=root/"work/pool-equip-qa"
    for asset in (eq/"mod").rglob("*"):
        if asset.suffix.lower() in (".esp",".dds",".nif"):
            add("Pool",asset.relative_to(eq/"mod").as_posix(),asset)
    def emit(name,source):
        data=source.encode()
        if len(data)>=0x4000:raise ValueError(name)
        payload["Pool/NVSE/user_defined_functions/FilthyCasualPool/"+name]=data
    # Keep the animated opponent's contact window in step with the pool DLL.
    source=(root/'pool-vr/prepare.py').read_text(encoding='utf8')
    emit('SunnyTick.txt',source.split("write('SunnyTick.txt',"+chr(39)*3,1)[1].split(chr(39)*3,1)[0])
    start_key="Pool/NVSE/user_defined_functions/FilthyCasualPool/Start.txt"
    emit("Start.txt",allow_prize_cues(payload[start_key].decode("utf-8-sig").replace("\r\n","\n")))
    emit("RoomDecor.txt",room_decor_script())
    emit("EquipmentInit.txt",init_script(json.loads((eq/"equipment-manifest.json").read_text()),emit))
    payload["Pool/Filthy Sunny Stakes.esp"]=generate(Path("D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data/FalloutNV.esm"))
    for colour in ("red","yellow","green","brown","blue","pink","black"):
        rel=f"textures/FilthyCasualPool/Snooker/{colour}.dds"
        add("Pool",rel,pm/rel)
    pv = root / "build/pool-vr/planner-assets"
    for asset in sorted(pv.rglob("*")):
        if asset.is_file():
            add("Pool", asset.relative_to(pv).as_posix(), asset)
    key = "meshes/FilthyCasual/filthy-wrist-key.nif"
    add("FilthyMenu", key, "build/wrist-light-assets/"+key)
    for rel in ("Meshes/FilthyCasual/HolsterPreviewOrb.nif", "Textures/FilthyCasual/HolsterPreviewOrb.dds"):
        add("HolsterLayer", rel, "build/physical-workshop/"+rel)
    tut = root / "build/tutorial-assets"
    for asset in sorted(tut.rglob("*")):
        if asset.is_file():
            add("WeaponTutorial", asset.relative_to(tut).as_posix(), asset)
    book = root / "build/controls-book"
    for asset in sorted(book.rglob("*")):
        if asset.is_file():
            add("ControlsBook", asset.relative_to(book).as_posix(), asset)
    payload["fomod/ModuleConfig.xml"] = xml(config)
    info=ET.fromstring(payload["fomod/info.xml"])
    info.find("Name").text=config.findtext("moduleName")
    info.find("Version").text="0.9.0-full"
    info.find("Description").text="Full modular TTR 1.2 suite: flat Pip-Boy & Wrist-Boy dashboard, live comfort tuning, flashlight, wheels, holsters, reload switching, tutorials, HUD/dialogue, controls book, RobCo Eyebot camera & MP4 recorder, ground driving (Uhmatt cars), Vertibird flight & physical cockpit, settlement building, and troop command."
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
    keys = list(folders)
    for i, a in enumerate(keys):
        for b in keys[i+1:]:
            overlap = folders[a] & folders[b]
            if overlap: raise ValueError(f"Overlapping files between {a} and {b}: {sorted(overlap)[:5]}")
    cases = [[False]*len(choices), [True]*len(choices)]
    for i in range(len(choices)):
        c = [False]*len(choices); c[i] = True; cases.append(c)
    count=0
    for states in cases:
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
        if flags & {"CityPlans","FactionCompany"}:flags.add("Settlements")
        if flags & {"GroundVehicles","VertibirdFlight","WeaponWheel","ConsumableWheel","HolsterLayer","EyebotRecorder","Settlements","TroopCommand","Pool"}:flags.add("FilthyMenu")
        if "Settlements" in flags and not {"nvse/plugins/filthycasualsettlements.dll","nvse/plugins/filthycasualenclave.dll"} <= files:raise ValueError(route)
        if "CityPlans" in flags and not {"filthy city plans.esp","nvse/user_defined_functions/filthycasual/city/freeplace.txt","nvse/user_defined_functions/filthycasual/city/freefortpiece.txt"} <= files:raise ValueError(route)
        if "Pool" in flags and not {"filthy sunny stakes.esp","filthy casual pool equipment.esp","nvse/user_defined_functions/filthycasualpool/recoverfloor.txt"} <= files:raise ValueError(route)
        game=bool(flags.intersection(modules))
        for path,expected in (("NVSE/Plugins/SeatedControls.dll",game or "Flashlight" in flags),("NVSE/Plugins/SeatedControls/SeatedInput.dll",game),("NVSE/Plugins/FilthyCasualNativeSettings.dll","FilthyMenu" in flags)):
            if (path.casefold() in files)!=expected:raise ValueError(f"Wrong file {path} in {route}")
        for key in modules:
            if (f"nvse/plugins/filthyfield/{key}.ini".casefold() in files)!=(key in flags):raise ValueError(key)
        count+=1
    print(f"{count} installer selections verified")


if __name__=="__main__":
    build()
