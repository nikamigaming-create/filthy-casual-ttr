"""One disposable flat test. Loaded only by the private launcher's explicit --trials option."""
from collections import Counter
import os
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parents[1]
PINBALL = HERE.parents[1] / "pinball"
OVERLAY = PINBALL / "build/bottle-row/overlay"
WIRE_MOD = HERE / "build/mod"
PLUGINS = ["FCPinball.esp"]
EXTRA_MODS = ("JohnnyGuitar Settings", "JohnnyGuitar NVSE")


def require(value, label):
    if not value:
        raise RuntimeError(label)


def prepare(root):
    """Use links in the disposable organizer. The first mod wins any shared paths."""
    import flat_desktop
    import wire

    flat_desktop.guard()
    require(root.name.startswith("private-wire-") and root == root.resolve(strict=True)
            and wire.WIRE == root / "wire", "Expected the private launcher's new game")
    require(sys.argv[sys.argv.index("--target") + 1] == "new-vegas", "Use plain New Vegas")
    base = Path(os.environ["FC_TEST_PINBALL_BASE"]).resolve(strict=True)
    require(base.name == "mod" and base.parent.name == "build" and base.parent.parent.name == "pinball",
            "Supply the existing pinball build directory")
    for path in (base / "FCPinball.esp", base / "NVSE/Plugins/FCPinball.dll",
                 OVERLAY / "FCPinball.esp", OVERLAY / "NVSE/Plugins/FCPinball.dll",
                 OVERLAY / "meshes/FilthyCasual/Pinball/BottleRow.nif", WIRE_MOD / "NVSE/Plugins/OpenNVWire.dll"):
        require(path.is_file(), f"Missing {path.name}")
    for key in ("FC_PINBALL_SELF", "FC_PINBALL_KEYS", "FC_PINBALL_HEARD"):
        require(not os.environ.get(key), f"Unexpected inherited {key}")
    # In this single launcher process only. The file contains sound event numbers, no audio.
    os.environ["FC_PINBALL_HEARD"] = str(root / "machine-events.txt")
    return {"Gallery": OVERLAY, "Cabinets": base}


def enter(wire):
    from room import quiet

    steady = 0
    for _ in range(75):
        steady = steady + 1 if wire.alive() and wire.state().get("main_menu") == "1" else 0
        if steady >= 4:
            break
        time.sleep(1)
    require(steady >= 4, "The main menu did not settle")
    require(wire.order("console", "coc FCStop", 8) == "done: coc FCStop", "Could not enter FCStop")
    require(wire.wait("cell", "000D00 kind 57", 20), "The stop did not load")
    time.sleep(5)
    quiet()
    require(wire.state().get("any_menu") == "0", "A startup menu remained open")


def place(wire):
    # The stop's open yard has flat ground at -4. This test never saves the placement.
    trial = """ref rBase
ref rStation
ref rCap
begin function {}
 let rBase := GetFormFromMod "FCPinball.esp" "000808"
 if eval rBase
  let rStation := player.PlaceAtMe rBase 1 0 0
  if eval rStation
   rStation.SetAngle Z 0
   rStation.SetPos X 1190
   rStation.SetPos Y -1160
   rStation.SetPos Z -4
   player.AuxVarSetRef "*_BottleRowTrial" rStation
   let rCap := GetFormFromMod "FalloutNV.esm" "00000F"
   player.AddItem rCap 10 1
   SetFunctionValue 1
  endif
 endif
end"""
    require(wire.script(trial, 5) == "1", "Missing gallery base or temporary reference")


def ready(wire, log, machine):
    marker = machine + " ready. 0 models missing"
    for _ in range(75):
        if log.is_file() and marker in log.read_text(encoding="cp1252", errors="replace"):
            if wire.state().get("any_menu") == "0":
                print(machine, "ready at", wire.state().get("fps"), "fps", flush=True)
                return
        time.sleep(.2)
    raise RuntimeError(f"{machine} did not finish assembling")


def caps(wire):
    return int(float(wire.script('player.GetItemCount (BuildRef 0 15)', 5)))


def record(wire, name, points):
    # Ask for equality in-game. The wire rounds numbers over four significant digits.
    check = f"""begin function {{}}
 if eval (player.AuxVarGetFlt "{name}" 0) == {points}
  SetFunctionValue 1
 endif
end"""
    require(points > 0 and wire.script(check, 5) == "1", f"Incorrect high score for {name}")


def events(path):
    text = (PINBALL / "arcade.hpp").read_text(encoding="utf-8")
    names = re.search(r"enum class Sound \{([^}]+)\}", text).group(1)
    labels = [item.strip() for item in names.split(",")]
    require(labels.pop() == "Count", "Unknown sound enumeration")
    labels += ["Roll1", "Roll2", "Wire", "Shot", "Laser", "Knock", "Boom"]
    counts = Counter()
    if path.exists():
        for line in path.read_text(encoding="ascii").splitlines():
            _, kind, number = line.split()
            if kind == "sound":
                counts[labels[int(number)]] += 1
    return counts


def round_test(wire, log, heard, play, variable, gallery):
    before = caps(wire)
    initial = events(heard)
    start = time.monotonic()
    try:
        score = play(wire, log)
    finally:
        counts = events(heard) - initial
        summary = {key: counts[key] for key in ("Start", "Shot", "Plunge", "Drain", "ExtraBall", "Record")}
        print(f"{time.monotonic() - start:.1f}s events", summary, "fps", wire.state().get("fps"), flush=True)
    after = caps(wire)
    print(score, "caps", before, "to", after, flush=True)
    require(after == before - 1 + score.caps, "Unexpected purse after paying and receiving prize")
    require(counts["Start"] == 1 and counts["Record"] == 1, "Missing start or high-score event")
    if gallery:
        require(counts["Shot"] == 20, "Expected exactly twenty trigger events")
    else:
        require(counts["Plunge"] >= 3 and counts["Drain"] >= 3, "Did not play through three balls")
        require(score.caps == min(score.points // 100000, 200), "Unexpected table payout")
    record(wire, variable, score.points)
    return score


def run(profile):
    import flat_desktop
    import wire

    flat_desktop.guard()
    root = wire.WIRE.parent
    require(profile == root / "organizer/profiles/new-vegas" and root.name.startswith("private-wire-"),
            "Unexpected profile")
    sys.path.insert(0, str(HERE))
    from play import bottle_row, saloon

    log = root / "game/FCPinball.log"
    heard = root / "machine-events.txt"
    try:
        enter(wire)
        place(wire)
        ready(wire, log, "Bottle Row")
        gallery = round_test(wire, log, heard, bottle_row, "_FCPinballBottleScore", True)
        print("Gallery passed", flush=True)
        command = "coc GSProspectorSaloonInterior"
        require(wire.order("console", command, 8) == "done: " + command, "Could not enter the saloon")
        require(wire.wait("cell", "00106185 kind 57", 25), "Wrong saloon cell")
        ready(wire, log, "Astr0's Funhouse")
        record(wire, "_FCPinballBottleScore", gallery.points)

        def plunger(client, path):
            return saloon(client, path, 150, plunger_only=True)

        round_test(wire, log, heard, plunger, "_FCPinballScore", False)
        print("Saloon passed. Gallery high score survived travel.", flush=True)
    finally:
        if log.is_file():
            print(log.read_text(encoding="cp1252", errors="replace")[-870:], flush=True)


if __name__ == "__main__":
    raise SystemExit("Use the disposable New Vegas harness. This module cannot launch a game.")
