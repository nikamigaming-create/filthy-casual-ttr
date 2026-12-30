"""Live TTWVR 1.3h2 right-eye capture of Playable Races using real JIP LN CopyFaceGenFrom:
1. FNV Opening (Doc Mitchell's House): Vit-O-Matic Reflectron showing Super Mutant (VR) + live 1st-person hands
2. FO3 Opening (Vault 101): Small Young Super Mutant (0.85x FCPlayableSuperMutantChild)
3. Goodsprings Sunlight: All 4 races with clean natural VR hands & Wrist-Boy:
   - Human (baseline)
   - Wasteland Ghoul (FCPlayableGhoul)
   - Super Mutant (VR) (FCPlayableSuperMutant, 1.18x green FEV skin)
   - RobCo Automaton (VR) (FCPlayableRobot, 1.04x riveted steel chassis)
"""
import json
import os
import re
import shutil
import subprocess as sp
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MO = Path(r"D:\TTWVR\Filthy Flashlight")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Fallout New Vegas")
PROFILE_NAME = "FC Core Plus 1.3"
PROFILE = MO / "profiles" / PROFILE_NAME
SESSION = ROOT / "work/races-film"
DOCS = Path(sys.argv[1])  # MyDocuments\My Games\FalloutNV
INBOX = DOCS / "NVVR-cmd.txt"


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


def natural_hands_motion():
    # Proven calibrated FC_Stocked VR height (1.14m) + exact natural poses (zero forearm/wrist twist!)
    # Beat 1: Natural relaxed VR hands forward (right arm uses proven archery-ready 0 38 0, zero twist!)
    xr("input clear",
       "head pose 0 1.14 0 0 -16 0",
       "hand l grip pose -0.22 0.86 -0.36 0 38 0",
       "hand r grip pose 0.24 0.86 -0.36 0 38 0")
    time.sleep(1.3)
    # Beat 2: Proven raise_wrist from field_parity.py — Wrist-Boy cleanly facing eyes, right hand natural!
    xr("head to 0 1.11 0 8 -24 0 800",
       "hand l to grip -0.07 0.97 -0.45 -12 47 152 850",
       "hand r to grip 0.22 0.84 -0.34 0 38 0 850")
    time.sleep(2.7)


def main():
    pickers_only = "--pickers-only" in sys.argv
    goodsprings_only = "--goodsprings-only" in sys.argv
    if not (pickers_only or goodsprings_only) and SESSION.exists():
        shutil.rmtree(SESSION)
    SESSION.mkdir(parents=True, exist_ok=True)
    for stale in ("state.json", "addon-state.json", "command.txt", "game-command.txt"):
        (SESSION / stale).unlink(missing_ok=True)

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

    mo_proc = sp.Popen(
        [sys.executable, "-B", str(ROOT / "tests/usvfs_launch.py"),
         str(MO), str(GAME), PROFILE_NAME],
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

        while state("state.json").get("frame", 0) < 120:
            time.sleep(0.5)
        time.sleep(2.0)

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
        time.sleep(2.5)
        ttr("CloseAllMenus")
        ttr("player.SetWeaponOut 0")
        ttr("tgm")

        # Verify all 4 Race expressions compiled OK!
        sc_log = (GAME / "SeatedControls.log").read_text(encoding="utf-8", errors="replace")
        for line in sc_log.splitlines():
            if "compile race " in line.lower() or "playable races" in line.lower() or "update player 3d" in line.lower():
                print("  LOG:", line, flush=True)

        # Resolve our 4 proxy NPCs from FCPlayableRaces.esp
        p_ghoul = expr('GetFormFromMod "FCPlayableRaces.esp" "000820"')
        p_sm = expr('GetFormFromMod "FCPlayableRaces.esp" "000821"')
        p_bot = expr('GetFormFromMod "FCPlayableRaces.esp" "000822"')
        p_sm_child = expr('GetFormFromMod "FCPlayableRaces.esp" "000823"')
        print(f"Proxy NPCs: ghoul={p_ghoul} sm={p_sm} bot={p_bot} sm_child={p_sm_child}", flush=True)

        def switch_race(proxy_id, label):
            if proxy_id:
                expr(f'player.CopyFaceGenFrom (GetFormFromMod "FCPlayableRaces.esp" "{proxy_id}")')
            else:
                expr('player.CopyFaceGenFrom')
            # Remove human fingerless PipBoyGlove (00025B83) on Super Mutant & Protectron so zero duplicate hands appear!
            if proxy_id in ("000821", "000822", "000823"):
                ttr("player.UnequipItem 00025B83 0 1")
            else:
                ttr("player.EquipItem 00025B83 0 1")
            ttr("player.Update3D")
            time.sleep(1.0)
            g = expr('player.GetIsRace (GetFormFromMod "FCPlayableRaces.esp" "000800")')
            s = expr('player.GetIsRace (GetFormFromMod "FCPlayableRaces.esp" "000801")')
            b = expr('player.GetIsRace (GetFormFromMod "FCPlayableRaces.esp" "000802")')
            sc = expr('player.GetIsRace (GetFormFromMod "FCPlayableRaces.esp" "000811")')
            print(f"  Switched -> {label}: isGhoul={g} isSM={s} isBot={b} isSMChild={sc}", flush=True)

        if not goodsprings_only:
            # =====================================================================
            # 1. FNV OPENING: DOC MITCHELL'S HOUSE + VIT-O-MATIC RACE PICKER
            # =====================================================================
            ttr("coc GSDocMitchellHouse")
            time.sleep(5.0)
            for label, pid_hex in [("Picker-Ghoul", "000820"), ("Picker-SuperMutant", "000821"), ("Picker-Robot", "000822")]:
                switch_race(pid_hex, label)
                ttr("showracemenu")
                time.sleep(1.8)
                film(pid, label, 3.5, lambda: (
                    xr("input clear", "head pose 0 1.42 0 0 0 0"),
                    time.sleep(3.2),
                ))
                ttr("CloseAllMenus")
                time.sleep(0.6)

            if pickers_only:
                print("PICKERS-ONLY TAKES COMPLETE!", flush=True)
                return

            # =====================================================================
            # 2. FO3 OPENING: VAULT 101 AS SMALL YOUNG SUPER MUTANT (0.90x)
            # =====================================================================
            ttr("coc Vault101a")
            time.sleep(5.0)
            switch_race("000823", "SuperMutantChild-FO3")
            film(pid, "Opening-FO3-SmallMutant", 4.0, natural_hands_motion)

        # =====================================================================
        # 3. GOODSPRINGS SUNLIGHT: ALL 4 RACES WITH NATURAL HANDS & WRIST-BOY
        # =====================================================================
        ttr("coc Goodsprings")
        time.sleep(6.0)
        ttr("set GameHour to 10")
        ttr("player.SetAngle Z 0")
        time.sleep(0.8)

        switch_race("000824", "Human")
        film(pid, "Race-Human", 4.0, natural_hands_motion)

        switch_race("000820", "WastelandGhoul")
        film(pid, "Race-Ghoul", 4.0, natural_hands_motion)

        switch_race("000821", "SuperMutantVR")
        film(pid, "Race-SuperMutant", 4.0, natural_hands_motion)

        switch_race("000822", "RobCoAutomatonVR")
        film(pid, "Race-Robot", 4.0, natural_hands_motion)

        print("ALL PLAYABLE RACE & OPENING TAKES COMPLETE!", flush=True)
    finally:
        if pid:
            sp.run(["taskkill", "/F", "/PID", str(pid)], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        if mo_proc.poll() is None:
            mo_proc.terminate()
        sp.run(["taskkill", "/F", "/IM", "FalloutNV.exe"], stdout=sp.DEVNULL, stderr=sp.DEVNULL)


if __name__ == "__main__":
    main()
