"""Live TTWVR 1.3h2 right-eye capture of:
1. All 3 VR-safe Playable Races (Wasteland Ghoul, Super Mutant 1.28x, RobCo Automaton)
2. Companion Super Mutant Master Blaster: walk-up, mount, ride, + Third-Person view (tfc)
3. Wild Hostile Super Mutant: rear sneak ambush, ride, dismount -> turns hostile & attacks!
"""
import ctypes as c
import ctypes.wintypes as w
import json
import math
import os
import shutil
import subprocess as sp
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MO = Path(r"D:\TTWVR\Filthy Flashlight")
PROFILE_NAME = "FC Core Plus 1.3"
PROFILE = MO / "profiles" / PROFILE_NAME
SESSION = ROOT / "work/races-mb-film"
DOCS = Path(sys.argv[1])  # MyDocuments\My Games\FalloutNV
INBOX = DOCS / "NVVR-cmd.txt"

k = c.windll.kernel32


GAME = Path(r"D:\SteamLibrary\steamapps\common\Fallout New Vegas")


def state(name="state.json"):
    p = SESSION / name
    for _ in range(40):
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8-sig"))
            except Exception:
                pass
        time.sleep(0.05)
    return {}


def xr(*cmds):
    seq = state().get("cmdSeq", 0) + len(cmds)
    tmp = SESSION / "xr-batch.tmp"
    dst = SESSION / "command.txt"
    tmp.write_text("\n".join(cmds) + "\n", encoding="ascii")
    for _ in range(60):
        try:
            tmp.replace(dst)
            break
        except PermissionError:
            time.sleep(0.02)
    deadline = time.time() + 5.0
    while state().get("cmdSeq", 0) < seq and time.time() < deadline:
        time.sleep(0.02)


def ttr(cmd):
    INBOX.write_text("console " + cmd + "\n", encoding="ascii")
    deadline = time.time() + 12.0
    while INBOX.exists() and time.time() < deadline:
        time.sleep(0.03)
    time.sleep(0.08)


def expr(q):
    log = GAME / "SeatedControls.log"
    offset = log.stat().st_size if log.exists() else 0
    gin = SESSION / "game-command.txt"
    tmp = SESSION / "expr.pending"
    tmp.write_text("expr " + q, encoding="utf-8")
    for _ in range(100):
        try:
            tmp.rename(gin)
            break
        except FileExistsError:
            time.sleep(0.04)
    deadline = time.time() + 12.0
    import re
    while time.time() < deadline:
        if log.exists() and log.stat().st_size > offset:
            text = log.read_bytes()[offset:].decode("utf-8", errors="replace")
            for line in text.splitlines():
                if "TEST EXPR" in line and q in line:
                    m = re.search(r"ok=(\d+) type=(\d+) number=([^\s]+) form=([0-9A-Fa-f]+)", line)
                    if m:
                        if m.group(2) == "2":
                            return m.group(4)
                        return float(m.group(3))
        time.sleep(0.04)
    raise RuntimeError("expr timeout: " + q)


def film(pid, label, seconds, motion_fn):
    clip = SESSION / f"{label}.mp4"
    clip.with_suffix(".ready.json").unlink(missing_ok=True)
    xr("video on")
    proc = sp.Popen(
        [sys.executable, str(ROOT / "tests/record-eyes.py"),
         "--encoder", "h264_nvenc", "--eye", "right", "--fps", "24",
         "--pid", str(pid), "--out", str(clip), "--seconds", str(seconds)],
        creationflags=sp.CREATE_NO_WINDOW,
    )
    try:
        for _ in range(200):
            if clip.with_suffix(".ready.json").exists():
                break
            if proc.poll() is not None:
                raise RuntimeError("record-eyes exited early for " + label)
            time.sleep(0.05)
        else:
            raise RuntimeError("record-eyes timeout for " + label)
        motion_fn()
    finally:
        if proc.wait(timeout=seconds + 20) != 0:
            raise RuntimeError("record-eyes failed for " + label)
    xr("video off")
    print(f"FILMED {label}: {clip.stat().st_size:,} bytes", flush=True)
    return clip


def main():
    if SESSION.exists():
        shutil.rmtree(SESSION)
    SESSION.mkdir(parents=True)

    env = {k_: v_ for k_, v_ in os.environ.items() if not k_.upper().startswith(
        ("SC_TEST_", "FC_QA_", "FC_TEST_", "FC_XRSIM_", "BVR_XRSIM_", "XR_", "SEATED_TEST_"))}
    env.update(
        XR_RUNTIME_JSON=str(ROOT / "xrsim/runtime.json"),
        BVR_XRSIM_DIR=str(SESSION),
        SEATED_TEST_DIR=str(SESSION),
        FC_PROFILE_DIR=str(PROFILE),
        SteamPath="C:/Program Files (x86)/Steam",
    )
    env["PATH"] = env["SteamPath"] + ";" + env["PATH"]

    # Launch via headless USVFS direct launcher (zero MO2 GUI dialogs!)
    mo_proc = sp.Popen(
        [sys.executable, "-B", str(ROOT / "tests/usvfs_launch.py"),
         str(MO), r"D:\SteamLibrary\steamapps\common\Fallout New Vegas", PROFILE_NAME],
        cwd=ROOT, env=env,
    )
    pid = 0
    try:
        deadline = time.time() + 90
        while time.time() < deadline:
            st = state("state.json")
            if st.get("pid"):
                pid = int(st["pid"])
                break
            time.sleep(0.5)
        if not pid:
            raise RuntimeError("Game did not start in XR simulator")
        print(f"XR running PID={pid}", flush=True)
        # Wait until TTWVR is actually rendering main menu frames before sending load FC_Stocked
        while state("state.json").get("frame", 0) < 120:
            time.sleep(0.5)
        time.sleep(2.0)

        # Load FC_Stocked (with atomic rename so TTWVR never reads a partial file)
        INBOX.unlink(missing_ok=True)
        ttr("load FC_Stocked")
        print("Sent load FC_Stocked, waiting for gameplay...", flush=True)
        time.sleep(10.0)
        deadline = time.time() + 60
        while time.time() < deadline:
            gin = SESSION / "game-command.txt"
            if not gin.exists():
                gin.write_text("sc_state", encoding="ascii")
            st = state("addon-state.json")
            if st.get("pid") == pid and st.get("menu") == 0:
                break
            time.sleep(0.5)
        print("In gameplay! Menu=", state("addon-state.json").get("menu"), flush=True)
        time.sleep(3.0)
        ttr("CloseAllMenus")
        ttr("player.SetWeaponOut 0")
        ttr("tgm")
        ttr("set GameHour to 10")

        # =====================================================================
        # TAKE 1: ALL 3 PLAYABLE RACES IN GOODSPRINGS (outdoors in bright sun)
        # =====================================================================
        ttr("cow WastelandNV -14 -20")
        time.sleep(6.0)
        ttr("set GameHour to 10")
        ttr("player.SetPosEx -55446 -76054 5330")
        ttr("player.SetAngle Z 0")
        ttr("player.UnequipAll")  # Show bare arms/hands clearly!
        time.sleep(1.5)
        # Move real Sunny Smiles right in front of us for height-scale comparison!
        ttr("00104E84.MoveTo player 0 125 0")
        ttr("00104E84.SetRestrained 1")
        ttr("00104E84.SetAngle Z 180")
        time.sleep(0.8)

        def show_hands_and_npc():
            xr("input clear",
               "head pose 0 1.15 0 0 -18 0",
               "hand l grip pose -0.18 0.96 -0.34 15 -25 20",
               "hand r grip pose 0.18 0.96 -0.34 -15 -25 -20")
            time.sleep(1.8)
            xr("hand l to grip -0.14 1.02 -0.30 25 -10 35 900",
               "hand r to grip 0.14 1.02 -0.30 -25 -10 -35 900")
            time.sleep(1.6)
            xr("head to 0 1.15 0 0 -6 0 900")
            time.sleep(1.4)

        ghoul_id = expr('GetFormFromMod "FCPlayableRaces.esp" "000800"')
        sm_id = expr('GetFormFromMod "FCPlayableRaces.esp" "000801"')
        bot_id = expr('GetFormFromMod "FCPlayableRaces.esp" "000802"')
        print(f"Races resolved: ghoul={ghoul_id} sm={sm_id} bot={bot_id}", flush=True)

        ttr(f"player.SetRace {ghoul_id}")
        ttr("player.SetScale 1.0")
        ttr("player.Update3D")
        time.sleep(1.2)
        film(pid, "Race-Ghoul", 5, show_hands_and_npc)

        ttr(f"player.SetRace {sm_id}")
        ttr("player.SetScale 1.28")
        ttr("player.Update3D")
        time.sleep(1.2)
        film(pid, "Race-SuperMutant", 5, show_hands_and_npc)

        ttr(f"player.SetRace {bot_id}")
        ttr("player.SetScale 1.06")
        ttr("player.Update3D")
        time.sleep(1.2)
        film(pid, "Race-Robot", 5, show_hands_and_npc)

        # Restore human race and release Sunny
        ttr("player.SetRace 00000019")
        ttr("player.SetScale 1.0")
        ttr("player.Update3D")
        ttr("00104E84.SetRestrained 0")
        time.sleep(1.0)

        # =====================================================================
        # TAKE 2: COMPANION SUPER MUTANT MASTER BLASTER (Walk-Up -> Mount -> Ride -> 3rd-Person!)
        # =====================================================================
        ttr("tdetect")
        ttr("player.SetPosEx -55446 -76054 5330")
        ttr("player.SetAngle Z 0")
        xr("input clear", "head pose 0 1.12 0 0 -10 0",
           "hand l grip pose -0.22 0.85 -0.32 0 25 -10",
           "hand r grip pose 0.22 0.85 -0.32 0 25 10")
        (SESSION / "bighorner-state.json").unlink(missing_ok=True)
        ttr("player.PlaceAtMe 00167eef 1 160 0")
        time.sleep(1.5)
        comp_ref = state("bighorner-state.json").get("ref", 0)
        comp = f"{comp_ref:08X}" if comp_ref else ""
        print(f"Companion Super Mutant ref={comp}", flush=True)
        if comp:
            ttr(f"{comp}.SetPlayerTeammate 1")
            ttr(f"{comp}.SetRestrained 1")
            ttr(f"{comp}.SetAngle Z 0")
            ttr(f"player.MoveTo {comp} 0 -185 0")
            ttr("player.SetAngle Z 0")
            time.sleep(1.2)

        def walkup_and_mount():
            # Walk forward up to the companion's back
            xr("stick l 0 0.75")
            time.sleep(1.3)
            xr("stick l 0 0")
            time.sleep(0.4)
            # Snap cleanly within reach behind shoulders & reach up with both hands
            ttr(f"player.MoveTo {comp} 0 -82 0")
            ttr("player.SetAngle Z 0")
            time.sleep(0.7)
            for attempt in range(3):
                r = state("bighorner-state.json")
                if r.get("active"):
                    break
                bx, by, bz = r.get("back", [0, 1.7, -0.8])
                dist = max(0.05, math.hypot(bx, bz))
                hands = state("addon-state.json").get("nativeGripTracking", [[0,0,0],[0,0,0]])
                sim = state("state.json")
                for idx, side in enumerate("lr"):
                    hp = sim["hand" + side.upper()]["pos"]
                    off = (0.32, 0.22, 0.42)[attempt]
                    aim = [bx * (1 - off / dist) + (0.10 if idx else -0.10), by + 0.12, bz * (1 - off / dist)]
                    q = [a + b - d for a, b, d in zip(hp, aim, hands[idx])]
                    xr("hand " + side + " to grip " + " ".join(map(str, q)) + " 0 35 0 700")
                time.sleep(0.9)
                xr("grip l 1", "grip r 1")
                time.sleep(0.8)
            # Ride forward across the desert!
            xr("head to 0 1.13 0 0 -18 0 600")
            xr("stick l 0 0.85")
            time.sleep(3.5)
            xr("stick l 0 0.85", "stick r 0.45 0")
            time.sleep(1.8)
            xr("stick l 0 0", "stick r 0 0")

        film(pid, "MB-Companion-1P", 11, walkup_and_mount)

        # Third-person external camera shot while perched on his shoulders!
        if state("bighorner-state.json").get("active"):
            def third_person_mb():
                ttr("tfc")
                time.sleep(0.5)
                # Orbit smoothly back & to the side so we see ourselves perched on his shoulders
                xr("stick l 0 -0.8")
                time.sleep(1.4)
                xr("stick l 0.6 -0.2", "stick r -0.45 0")
                time.sleep(2.4)
                xr("stick l 0 0", "stick r 0 0")
                time.sleep(1.0)
                ttr("tfc")
            film(pid, "MB-Companion-3P", 6, third_person_mb)
            xr("btn b press 650")
            time.sleep(1.5)
        ttr(f"{comp}.Disable")

        # =====================================================================
        # TAKE 3: WILD HOSTILE SUPER MUTANT -> MOUNT -> RIDE -> DISMOUNT -> BATTLE!
        # =====================================================================
        ttr("player.SetPosEx -55446 -76054 5330")
        ttr("player.SetAngle Z 0")
        xr("input clear", "head pose 0 1.12 0 0 -12 0")
        # Enter sneak
        xr("stick r 0 -1")
        time.sleep(0.25)
        xr("stick r 0 0")
        time.sleep(0.5)
        (SESSION / "bighorner-state.json").unlink(missing_ok=True)
        wild = expr('player.PlaceAtMe 00167eef 1 110 0')
        print(f"Wild Super Mutant ref={wild}", flush=True)
        if wild:
            ttr(f"{wild}.SetRestrained 1")
            ttr(f"{wild}.SetAngle Z 0")
            ttr(f"player.MoveTo {wild} 0 -86 0")
            ttr("player.SetAngle Z 0")
            time.sleep(1.5)

        def wild_ride_and_battle():
            # Mount wild hostile Super Mutant from behind
            for attempt in range(3):
                r = state("bighorner-state.json")
                if r.get("active"):
                    break
                bx, by, bz = r.get("back", [0, 1.7, -0.8])
                dist = max(0.05, math.hypot(bx, bz))
                hands = state("addon-state.json").get("nativeGripTracking", [[0,0,0],[0,0,0]])
                sim = state("state.json")
                for idx, side in enumerate("lr"):
                    hp = sim["hand" + side.upper()]["pos"]
                    off = (0.32, 0.22, 0.42)[attempt]
                    aim = [bx * (1 - off / dist) + (0.10 if idx else -0.10), by + 0.12, bz * (1 - off / dist)]
                    q = [a + b - d for a, b, d in zip(hp, aim, hands[idx])]
                    xr("hand " + side + " to grip " + " ".join(map(str, q)) + " 0 35 0 700")
                time.sleep(0.8)
                xr("grip l 1", "grip r 1")
                time.sleep(0.8)
            # Ride him briefly, then dismount & turn off tdetect so he immediately turns and battles us!
            time.sleep(2.2)
            ttr("tdetect")  # Turn detection BACK ON so he attacks!
            xr("grip l 0", "grip r 0", "btn b press 650")
            time.sleep(1.0)
            # Turn to face him as he charges and attacks!
            ttr(f"{wild}.StartCombat player")
            xr("head to 0 1.15 0 180 -8 0 700")
            time.sleep(4.0)

        film(pid, "MB-Wild-Battle", 10, wild_ride_and_battle)
        print("ALL 5 TAKES COMPLETED!", flush=True)
    finally:
        try:
            ttr("qqq")
        except Exception:
            pass
        time.sleep(4.0)
        if mo_proc.poll() is None:
            mo_proc.terminate()


if __name__ == "__main__":
    main()
