"""Stage, verify, and launch FC Everything 1.3 (All + Archery + EZ-PZ + The Long Haul)
and FC Core Plus 1.3 (All + Archery + EZ-PZ without The Long Haul) on a checked 1.3 host."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import fc_session
import headset_candidate as base
import play_waste as waste
import race_payload as races

ROOT = Path(__file__).resolve().parents[1]
ARCHERY_MOD_NAME = "Filthy Casual Archery"
EZPZ_MOD_NAME = "Filthy Casual EZ-PZ"
RACES_MOD_NAME = "Filthy Casual Playable Races"
ARCHERY_MOD = base.mo / "mods" / ARCHERY_MOD_NAME
EZPZ_MOD = base.mo / "mods" / EZPZ_MOD_NAME
RACES_MOD = base.mo / "mods" / RACES_MOD_NAME
CORE = Path("NVSE/Plugins/SeatedControls.dll")
INPUT = Path("NVSE/Plugins/SeatedControls/SeatedInput.dll")
PETE = Path("NVSE/Plugins/FCEasyPeasy.dll")
RELEASE = RACES_MOD / ".fc-combined-release"
COMBINED = {ARCHERY_MOD: (CORE, INPUT, Path("FCArchery.esp")),
            EZPZ_MOD: (PETE, Path("FCEasyPeasy.esp"), Path("FCSaloonNine.esp")),
            RACES_MOD: races.FILES}
# Before combined providers had a manifest the only upgradable install was
# the three-body preview. Never infer ownership from the filename alone.
PREVIEW_RACES = "40ffcf014711534303990aa605877bab75b2e80c44f9d30527b2e47c51c237b4"
PREVIEW_DLLS = {
    ARCHERY_MOD / CORE: "f3d7333fec098722a84f03faf1f06e2bc22107117f5d380af259ee156b15b01a",
    ARCHERY_MOD / INPUT: "5f202a379908a568d924c13b4a5da09d39562d0943a199b383e63d1b9b5c87b4",
    EZPZ_MOD / PETE: "88440472583001d265fc0fed0774d368727b4b88fc6106f54ba40cb9006f984a",
}


def existing(path):
    return path.read_bytes() if path.exists() else None


def install_files(changes, verify, expected=None):
    """Replace only generated payload paths. Roll back any partial update."""
    old = {}
    for dst in changes:
        base.require(dst.resolve() == dst and dst.is_relative_to(base.mo), f"Unexpected install path {dst}")
        base.require(not dst.with_name(dst.name + ".fc-stage").exists(), f"Busy install path {dst}")
        old[dst] = existing(dst)
        if expected is not None:
            base.require(dst in expected and expected[dst] == old[dst], f"Changed during preparation {dst}")

    def write(dst, payload):
        dst.parent.mkdir(parents=True, exist_ok=True)
        temp = dst.with_name(dst.name + ".fc-stage")
        with temp.open("xb") as handle:
            try:
                handle.write(payload)
            except BaseException:
                handle.close()
                temp.unlink()
                raise
        try:
            temp.replace(dst)
        finally:
            temp.unlink(missing_ok=True)

    updated = []
    try:
        for dst, payload in changes.items():
            if old[dst] != payload:
                base.require(existing(dst) == old[dst], f"Concurrent edit {dst}")
                write(dst, payload)
                updated.append(dst)
        verify()
    except BaseException as error:
        external = []
        for dst in reversed(updated):
            if existing(dst) != changes[dst]:
                external.append(str(dst))
            elif old[dst] is None:
                dst.unlink()
            else:
                write(dst, old[dst])
        if external:
            raise RuntimeError(f"Preserved edits during rollback: {external}") from error
        raise


def race_files():
    return {RACES_MOD / rel: data for rel, data in races.payload(ROOT / "build/races").items()}


def stage_races_mod():
    files = race_files()
    expected = {dst: existing(dst) for dst in files}
    for dst, raw in files.items():
        base.require(expected[dst] in (None, raw), f"Use --update-races for an existing installation: {dst}")
    install_files(files, lambda: check_files(files), expected)
    return len(files)


def check_files(files):
    for dst, data in files.items():
        base.require(dst.read_bytes() == data, f"Installed payload mismatch at {dst}")


def stage_archery_mod():
    src_data = ROOT / "build/archery/Data"
    src_dll = src_data / "NVSE/Plugins/SeatedControls.dll"
    src_in = src_data / "NVSE/Plugins/SeatedControls/SeatedInput.dll"
    base.require((src_data / "FCArchery.esp").is_file(), "Build archery first (build.cmd archery)")
    base.require(src_dll.is_file() and src_in.is_file(), "Missing archery DLLs (build.cmd archery)")
    if not ARCHERY_MOD.exists():
        shutil.copytree(src_data, ARCHERY_MOD)
    else:
        for src in src_data.rglob("*"):
            if src.is_file() and src.suffix.lower() != ".ini":
                dst = ARCHERY_MOD / src.relative_to(src_data)
                base.require(existing(dst) == src.read_bytes(), f"Preserving existing Archery file {dst}")
    return sum(1 for p in ARCHERY_MOD.rglob("*") if p.is_file())


def profile_name(with_waste: bool) -> str:
    return "FC Everything 1.3" if with_waste else "FC Core Plus 1.3"


def current_modlist(raw, with_waste):
    # Early combined profiles inherited the unsuffixed 1.2 candidates.
    # Keep every unrelated line, including the original comments and EOLs.
    aliases = {base.ttr_host.HOST: {"TTWVR 1.2", *(v[0] for v in base.ttr_host.PATCHES.values())},
               base.name: {"FC Headset Test", base.name}}
    if with_waste:
        aliases[waste.NAME] = {"FC The Waste Test", waste.NAME}
    lines = raw.splitlines(keepends=True)
    for new, old in aliases.items():
        legacy = {("+" + entry).encode() for entry in old}
        current = ("+" + new).encode()
        matches = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") in legacy]
        base.require(len(matches) == 1, "Review profile entry for " + new)
        index = matches[0]
        line = lines[index]
        lines[index] = current + line[len(line.rstrip(b"\r\n")):]
    return b"".join(lines)


def record_release(current):
    hashes = {}
    for folder, entries in COMBINED.items():
        for rel in entries:
            raw = current[folder / rel]
            base.require(raw, f"Missing or empty combined file {folder / rel}")
            hashes[folder.name + "/" + rel.as_posix()] = waste.digest(raw)
    return json.dumps({"ttwvr": base.ttr_host.EXPECTED, "files": hashes}, sort_keys=True, indent=2).encode()


def installed_files():
    return {folder / key: existing(folder / key) for folder, entries in COMBINED.items() for key in entries}


def prepare_release(changes, expected):
    """Do not adopt unknown edits when migrating a pre-manifest install."""
    current = installed_files()
    receipt = existing(RELEASE)
    if receipt is not None:
        # The host may move to another checked build. The files must not differ.
        recorded, present = json.loads(receipt), json.loads(record_release(current))
        base.require(recorded.pop("ttwvr", None) in {v[1] for v in base.ttr_host.PATCHES.values()},
                     "Unknown TTWVR build in the combined release record")
        present.pop("ttwvr")
        base.require(recorded == present, "Combined release changed. Preserving local files.")
    else:
        preview = {rel: waste.digest(current[RACES_MOD / rel]) for rel in races.FILES
                   if current[RACES_MOD / rel] is not None}
        body = "".join(f"{rel.as_posix()}={preview[rel]}\n" for rel in sorted(preview)).encode()
        if hashlib.sha256(body).hexdigest() != PREVIEW_RACES:
            for rel in races.FILES:
                dst = RACES_MOD / rel
                base.require(current[dst] in (None, changes[dst]), f"Preserving unregistered race file {dst}")
        for dst, digest in PREVIEW_DLLS.items():
            old = current[dst]
            base.require(old in (None, changes[dst]) or waste.digest(old)==digest,
                         f"Preserving unregistered DLL {dst}")
    expected.update(current)
    expected[RELEASE] = receipt
    changes[RELEASE] = record_release({**current, **changes})


def managed_updates(manifest, sources, expected):
    """Require unmodified managed inputs and an unchanged manifest footprint."""
    original = manifest.read_bytes()
    hashes = json.loads(original)
    base.require(sources.keys() <= hashes.keys(), f"Unexpected generated path in {manifest}")
    changes = {}
    for key, source in sources.items():
        dst = manifest.parent / key
        base.require(dst.resolve() == dst and manifest.parent in dst.parents, f"Invalid path {dst}")
        prior = dst.read_bytes()
        base.require(waste.digest(prior) == hashes[key], f"Preserving local edits to {dst}")
        raw = source.read_bytes()
        digest = waste.digest(raw)
        if digest != hashes[key]:
            expected[dst] = prior
            changes[dst] = raw
            hashes[key] = digest
    if changes:
        expected[manifest] = original
        changes[manifest] = json.dumps(hashes, sort_keys=True, indent=2).encode()
    return changes


def pool_scripts():
    """The table's own rules, Sunny's movement and her plugin, regenerated from source on every install.

    The equipment scripts stay with the installed equipment plugin they were made for.
    """
    subprocess.run([sys.executable, "-B", str(ROOT / "pool-vr/prepare.py")], check=True, capture_output=True)
    sys.path.insert(0, str(ROOT / "pool-vr"))
    from sunny_stakes import allow_prize_cues
    made = ROOT / "build/pool-vr/mod/NVSE/user_defined_functions/FilthyCasualPool"
    ship = ROOT / "build/pool-vr/ship"
    ship.mkdir(exist_ok=True)
    result = {"Filthy Casual Pool.esp": ROOT / "build/pool-vr/mod/Filthy Casual Pool.esp"}
    rules = ("SunnyTick", "MatchPhysics", "Start", "Close", "StoreCue", "Init", "ReleaseSunny",
             "BindScripts", "StateDefaults", "PlanCandidate", "PlanBall", "FallbackOpponent",
             "Running", "ResetProps", "Tick", "ChooseMode", "SunnyTopic", "OpponentAvailable",
             "NineRack", "NineResolve", "SnookerLegal", "SnookerPaint", "SnookerRack",
             "SnookerResolve", "SnookerRespot")
    for name in rules:
        script = made / (name + ".txt")
        if name in ("SunnyTick", "MatchPhysics", "Start", "Close", "StoreCue", "Init", "ReleaseSunny"):
            text = script.read_text(encoding="utf-8")
            if name == "Start":
                text = allow_prize_cues(text)
            script = ship / script.name
            script.write_text(text, encoding="ascii")
        result["NVSE/user_defined_functions/FilthyCasualPool/" + script.name] = script
    return result


def generated_updates(expected=None, *, with_waste=False, keep_road=False):
    if expected is None:
        expected = {}
    build = ROOT / "build"
    dlls = {
        "SeatedControls.dll": "", "SeatedControls/SeatedInput.dll": "",
        "FilthyFieldComfort.dll": "", "FilthyCasualNativeSettings.dll": "eyebot",
        "FilthyCasualPool.dll": "pool-vr", "FilthyCasualPool/FilthyCasualPoolInput.dll": "pool-vr",
        "FilthyCasualVehicles.dll": "vehicle-vr",
        "FilthyCasualVehicles/FilthyCasualVehiclesInput.dll": "vehicle-vr",
        "FilthyCasualEnclave.dll": "enclave-vr", "FilthyCasualSettlements.dll": "settlement-vr",
    }
    sources = {"NVSE/Plugins/" + key: build / folder / Path(key).name for key, folder in dlls.items()}
    sources.update(pool_scripts())
    guard_post = "FilthyCasual/Forts/GuardPost.txt"
    sources["NVSE/user_defined_functions/" + guard_post] = ROOT / "native-scripts" / guard_post
    files = managed_updates(base.manifest, sources, expected)
    if with_waste and not keep_road:
        from wastes.crosscountry.installer import files as road_files
        roads = road_files()
        marker = waste.MOD / waste.MARK
        base.require(roads.keys() == json.loads(marker.read_text()).keys(), "Review new road assets")
        files.update(managed_updates(marker, roads, expected))
    for rel in (CORE, INPUT):
        files[ARCHERY_MOD / rel] = (build / "archery/Data" / rel).read_bytes()
    files[EZPZ_MOD / PETE] = (build / "easy-pete" / PETE).read_bytes()
    for src in sorted((ROOT / "pool-vr/guests").glob("Guest*.txt")):
        dst = EZPZ_MOD / "NVSE/user_defined_functions/FilthyCasualPool" / src.name
        expected[dst] = existing(dst)
        files[dst] = src.read_bytes()
    # Easy Pete stays human without his own model and textures.
    for part in ("meshes", "textures"):
        for src in sorted((build / "easy-pete" / part).rglob("*")):
            if src.is_file():
                dst = EZPZ_MOD / src.relative_to(build / "easy-pete")
                expected[dst] = existing(dst)
                files[dst] = src.read_bytes()
                base.require(expected[dst] in (None, files[dst]), f"Preserving existing EZ-PZ file {dst}")
    folders=[(base.profile,False)]
    if with_waste:folders.append((waste.PROFILE,True))
    for folder, road in folders:
        listing = folder / "modlist.txt"
        expected[listing] = listing.read_bytes()
        files[listing] = current_modlist(expected[listing], road)
    return files


def update_races(with_waste=False, keep_road=False):
    """Refresh the 1.3 providers and Core Plus. The optional road is opt-in.

    keep_road moves the road profiles to the same host and plugins but leaves
    the installed road itself alone. Its files are still checked at the end.
    """
    with fc_session.simulator():
        base.idle()
        base.require(base.ttr_host.VERSION == "1.3", "Set FC_TTR_VERSION=1.3")
        base.preflight()
        if with_waste and not keep_road:waste.check(False)
        subprocess.run([sys.executable, "-B", str(ROOT / "tests/check-playable-races.py")], check=True)
        expected = {}
        files = race_files()
        files.update(generated_updates(expected,with_waste=with_waste,keep_road=keep_road))
        prepare_release(files, expected)
        for road in ((False,True) if with_waste else (False,)):
            profile = base.mo / "profiles" / profile_name(road)
            listing = profile / "modlist.txt"
            expected[listing] = listing.read_bytes()
            files[listing] = current_modlist(expected[listing], road)
            check_profile(road, proposed=files[listing])
        def verify():
            check_files(files)
            base.check()
            check_profile(False)
            if with_waste:
                waste.check(False)
                check_profile(True)
        base.idle()
        install_files(files, verify, expected)
        print(f"Verified {len(races.FILES)} race files and 1.3 binaries for {profile_name(with_waste)}.")


def stage_profile(with_waste: bool):
    base.require(base.ttr_host.VERSION == "1.3", "Set FC_TTR_VERSION=1.3")
    name = profile_name(with_waste)
    dst_profile = base.mo / "profiles" / name
    base.require(not dst_profile.exists(), f"Preserving existing profile {name}. Use --update-races.")
    base.idle()
    base.preflight()
    base.check()
    if with_waste:
        waste.check(False)
    n_arch = stage_archery_mod()
    stage_races_mod()
    base.require(EZPZ_MOD.is_dir() and (EZPZ_MOD / "FCEasyPeasy.esp").is_file(), "Missing Filthy Casual EZ-PZ mod")

    current = installed_files()
    for dst, source in ((ARCHERY_MOD/CORE, ROOT/"build/archery/Data"/CORE),
                        (ARCHERY_MOD/INPUT, ROOT/"build/archery/Data"/INPUT),
                        (EZPZ_MOD/PETE, ROOT/"build/easy-pete"/PETE)):
        base.require(current[dst]==source.read_bytes(), f"Unexpected combined DLL {dst}")
    receipt = record_release(current)
    if RELEASE.exists():
        base.require(RELEASE.read_bytes()==receipt,"Preserving existing combined release receipt")
    else:
        install_files({RELEASE:receipt},lambda:check_files({RELEASE:receipt}),{RELEASE:None})
    src_profile = waste.PROFILE if with_waste else base.profile
    dst_profile.mkdir(parents=True, exist_ok=False)

    # Copy base profile ini/txt files without clobbering existing user saves
    for p in src_profile.iterdir():
        if p.is_file() and p.suffix.lower() in (".ini", ".txt"):
            shutil.copyfile(p, dst_profile / p.name)
    for rel in (*base.local_settings, "FilthyCasualPool.ini"):
        sp = src_profile / rel
        dp = dst_profile / rel
        if sp.is_file() and not dp.is_file():
            dp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(sp, dp)

    # Preserve existing saves; seed starter saves if missing
    (dst_profile / "saves").mkdir(exist_ok=True)
    for slot in ("FC_Stocked","FC_The_Waste") if with_waste else ("FC_Stocked",):
        if has_pair(src_profile,slot):
            for ext in ("fos","nvse"):
                sp = src_profile / "saves" / f"{slot}.{ext}"
                shutil.copyfile(sp,dst_profile / "saves" / sp.name)

    # Update modlist.txt: Archery & EZ-PZ on top (Archery DLL wins over base SeatedControls.dll)
    modlist = dst_profile / "modlist.txt"
    lines = [l for l in modlist.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    skip = {ARCHERY_MOD_NAME, EZPZ_MOD_NAME, RACES_MOD_NAME}
    lines = [l for l in lines if l[1:] not in skip]
    lines = ["+" + ARCHERY_MOD_NAME, "+" + EZPZ_MOD_NAME, "+" + RACES_MOD_NAME] + lines
    modlist.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Enable Archery + EZ-PZ + Saloon Nine + Playable Races ESPs cleanly in plugins.txt & loadorder.txt
    add_esps = ["FCArchery.esp", "FCEasyPeasy.esp", "FCSaloonNine.esp", "FCPlayableRaces.esp"]
    for fname in ("plugins.txt", "loadorder.txt"):
        fp = dst_profile / fname
        entries = [l.strip() for l in fp.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
        existing_lower = {e.lstrip("*").lower() for e in entries}
        for esp in add_esps:
            if esp.lower() not in existing_lower:
                entries.append(esp)
        fp.write_text("\n".join(entries) + "\n", encoding="utf-8")

    print(f"{name}: READY (Archery={n_arch} files, EZ-PZ=66 files, Waste={'ON' if with_waste else 'OFF'})", flush=True)


def has_pair(profile, slot):
    files = (profile / "saves" / f"{slot}.{ext}" for ext in ("fos","nvse"))
    return all(p.is_file() and p.stat().st_size > 0 for p in files)


def check_profile(with_waste: bool, proposed=None):
    name = profile_name(with_waste)
    dst_profile = base.mo / "profiles" / name
    base.require(base.ttr_host.VERSION == "1.3", "Set FC_TTR_VERSION=1.3")
    base.preflight()
    base.require(dst_profile.is_dir(), f"Profile not staged: {name}")
    settings = (dst_profile / "settings.ini").read_text().splitlines()
    base.require("LocalSaves=true" in settings and "LocalSettings=true" in settings, "Local profile required")
    base.require(has_pair(dst_profile,"FC_Stocked"), f"Missing local starter pair in {name}")
    base.require((ARCHERY_MOD / "FCArchery.esp").is_file(), "Missing FCArchery.esp")
    base.require((ARCHERY_MOD / "NVSE/Plugins/SeatedControls.dll").is_file(), "Missing Archery SeatedControls.dll")
    base.require((EZPZ_MOD / "FCEasyPeasy.esp").is_file(), "Missing FCEasyPeasy.esp")
    base.require((EZPZ_MOD / "FCSaloonNine.esp").is_file(), "Missing FCSaloonNine.esp")
    raw = proposed if proposed is not None else (dst_profile / "modlist.txt").read_bytes()
    active = [l[1:] for l in raw.decode("utf-8-sig").splitlines() if l.startswith("+")]
    base.require(active[:3] == [ARCHERY_MOD_NAME, EZPZ_MOD_NAME, RACES_MOD_NAME], f"Bad mod priority in {name}")
    base.require(len(active)==len(set(active)) and all((base.mo / "mods" / m).is_dir() for m in active),
                 f"Missing or duplicated mods in {name}")
    base.require(base.name in active and "FC Headset Test" not in active and "FC The Waste Test" not in active
                 and (waste.NAME in active)==with_waste, f"Unexpected 1.3 candidates in {name}")
    providers = [mod for mod in active if (base.mo / "mods" / mod / base.ttr_host.PLUGIN).is_file()]
    base.require(providers == [base.ttr_host.HOST], f"Wrong TTWVR host in {name} ({providers})")
    roads = [mod for mod in active if (base.mo / "mods" / mod / waste.ESP).is_file()]
    base.require(roads==([waste.NAME] if with_waste else []),f"Wrong road provider in {name}: {roads}")
    dlls = {Path(key):digest for key,digest in json.loads(base.manifest.read_bytes()).items()
            if key.lower().endswith(".dll") and Path(key) not in (CORE,INPUT)}
    required = {rel: base.mod for rel in dlls}
    for folder, entries in COMBINED.items():
        required.update({key:folder for key in entries})
    for rel in (base.ttr_host.PLUGIN, waste.ESP, *required):
        base.require(not (base.mo / "overwrite" / rel).exists(), f"MO2 overwrite masks {rel}")
    for rel, folder in required.items():
        for mod in active[:active.index(folder.name)]:
            base.require(not (base.mo / "mods" / mod / rel).exists(), f"{mod} masks {rel}")
    for rel, digest in dlls.items():
        base.require(base.digest(base.mod / rel)==digest,f"Changed adapter {rel}")
    if proposed is None:
        base.require(existing(RELEASE)==record_release(installed_files()),
                     "Combined release mismatch. Recheck the installed bodies and plugins.")
    if with_waste:
        digest=json.loads((waste.MOD/waste.MARK).read_bytes())[waste.ESP]
        base.require(base.digest(waste.MOD/waste.ESP)==digest,"Changed road ESP")
    combined_order = [esp.lower() for esp in
                      ("FCArchery.esp", "FCEasyPeasy.esp", "FCSaloonNine.esp", races.ESP)]
    for fname in ("plugins.txt", "loadorder.txt"):
        entries = [l.lstrip("*").strip().lower() for l in (dst_profile / fname).read_text(encoding="utf-8-sig").splitlines() if l.strip()]
        for esp in combined_order:
            base.require(entries.count(esp)==1, f"Missing or duplicated {esp} in {name}/{fname}")
        base.require([esp for esp in entries if esp in combined_order] == combined_order,
                     f"Unexpected Core Plus plugin order in {name}/{fname}")
        base.require(entries.count(waste.ESP.lower())==int(with_waste), f"Check {waste.ESP} in {name}/{fname}")
    print(f"Verified {name}: {len(active)} active mods, TTWVR {base.ttr_host.REVISION}, local saves & settings.", flush=True)


def warn_crowded_card(limit=5500):
    """Other games and jobs filling the graphics card push pictures into this 32-bit game's own memory until it dies."""
    try:
        from room import Card
        card = Card()
        used, others = card.now(0)["card"], card.others(0)
    except (ImportError, OSError, KeyError, ValueError):
        return
    if used < limit:
        return
    print(f"\nWARNING: {used / 1024:.1f} GB of graphics memory is already in use. The game can run out of memory and crash.")
    names = {}
    for line in subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout.splitlines():
        part = line.strip('"').split('","')
        if len(part) > 1 and part[1].isdigit():
            names[int(part[1])] = part[0]
    for mb, pid in others[:6]:
        print(f"  {mb / 1024:.1f} GB  {names.get(pid, 'unknown')}")
    print("Close other games and jobs first if you can. Starting anyway in 15 seconds.\n", flush=True)
    time.sleep(15)


def play_profile(with_waste: bool):
    name = profile_name(with_waste)
    dst_profile = base.mo / "profiles" / name
    check_profile(with_waste)
    warn_crowded_card()
    with fc_session.headset():
        base.idle()
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
            ("SC_TEST_", "FC_QA_", "FC_TEST_", "FC_XRSIM_", "BVR_XRSIM_", "XR_", "SEATED_TEST_", "FC_WASTE_"))}
        env.update(XR_RUNTIME_JSON=str(base.runtime), SteamPath="C:/Program Files (x86)/Steam", FC_PROFILE_DIR=str(dst_profile))
        env["PATH"] = env["SteamPath"] + ";" + env["PATH"]
        start = "FC_The_Waste" if with_waste and has_pair(dst_profile,"FC_The_Waste") else "FC_Stocked"
        print(f"Launching {name} on TTWVR {base.ttr_host.REVISION}. Use Load > {start} and save in a fresh slot.", flush=True)
        return subprocess.call([str(base.mo / "ModOrganizer.exe"), "-p", name, "Tale of Two Wastelands"], cwd=base.mo, env=env)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--with-waste", action="store_true")
    p.add_argument("--keep-road", action="store_true", help="with --with-waste --update-races: leave the installed road files alone")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--stage", action="store_true")
    g.add_argument("--update-races", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--play", action="store_true")
    args = p.parse_args()
    if args.update_races:
        update_races(args.with_waste, args.keep_road)
    elif args.stage:
        stage_profile(args.with_waste)
        check_profile(args.with_waste)
    elif args.check:
        check_profile(args.with_waste)
    else:
        return play_profile(args.with_waste)
    return 0


if __name__ == "__main__":
    sys.exit(main())
