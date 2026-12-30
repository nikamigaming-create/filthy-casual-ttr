"""Play one round in an already running disposable flat game. No launcher or input hooks."""
from dataclasses import dataclass
from pathlib import Path
import re
import time

CABINETS = ("Astr0's Funhouse", "Night Haul", "Scrap Boxers")


@dataclass(frozen=True)
class Score:
    machine: str
    points: int
    caps: int


def _set(wire, key, value):
    if wire.order("surrounding", f"FC_PINBALL_{key}={value}", 3) != "set":
        raise RuntimeError(f"The private wire did not set {key}")


def _press(wire, mask, duration):
    _set(wire, "KEYS", mask)
    try:
        time.sleep(duration)
    finally:
        _set(wire, "KEYS", 0)


def _wait_line(wire, pid, log, pattern, deadline, *, plunger_only=False):
    pull_at = time.monotonic() + 1.2
    while time.monotonic() < deadline:
        if wire.state().get("process") != pid:
            raise RuntimeError("The private game changed during play")
        line = log.readline()
        if not line:
            if plunger_only and time.monotonic() >= pull_at:
                # The cabinet ignores Plunge until a new ball is at the spring.
                _press(wire, 4, .86)
                pull_at = time.monotonic() + 1.2
            else:
                time.sleep(.15)
            continue
        match = re.fullmatch(pattern, line.decode("cp1252", "replace").rstrip())
        if match:
            return match
    raise TimeoutError(f"No new log line matching {pattern}")


def round_on(wire, log_path, cabinet_index, seconds=120, *, plunger_only=False):
    """Already in the room, at a repaired cabinet. Indices 0, 1 and 2 follow the room's order."""
    if cabinet_index not in range(3) or not 5 <= seconds <= 600:
        raise ValueError("Expected a cabinet index 0 to 2 and a timeout of 5 to 600 seconds")
    name = CABINETS[cabinet_index]
    target = 0x810 + cabinet_index
    activate = f"""ref cabinet
begin function {{}}
 let cabinet := GetFormFromMod "FCArcade.esp" "{target:06X}"
 if eval cabinet
  if eval (cabinet.AuxVarGetFlt "_FCPinballRepaired") == 1
   cabinet.Activate player
   SetFunctionValue 1
  endif
 endif
end"""
    return _round(wire, log_path, name, activate, seconds, plunger_only=plunger_only)


def bottle_row(wire, log_path, seconds=60):
    """The launcher has placed this temporary gallery in a clear bay."""
    if not 5 <= seconds <= 600:
        raise ValueError("Expected a timeout of 5 to 600 seconds")
    activate = """ref gallery
ref kind
begin function {}
 let gallery := player.AuxVarGetRef "*_BottleRowTrial"
 if eval gallery
  let kind := GetFormFromMod "FCPinball.esp" "000808"
  if eval (gallery.GetBaseObject) == kind
   gallery.Activate player
   SetFunctionValue 1
  endif
 endif
end"""
    return _round(wire, log_path, "Bottle Row", activate, seconds)


def saloon(wire, log_path, seconds=120, *, plunger_only=False):
    """Use the original saloon placement directly, without checking for any arcade parts."""
    if not 5 <= seconds <= 600:
        raise ValueError("Expected a timeout of 5 to 600 seconds")
    activate = """ref cabinet
begin function {}
 let cabinet := GetFormFromMod "FCPinball.esp" "000801"
 if eval cabinet
  cabinet.Activate player
  SetFunctionValue 1
 endif
end"""
    return _round(wire, log_path, CABINETS[0], activate, seconds, plunger_only=plunger_only)


def _round(wire, log_path, name, activate, seconds, *, plunger_only=False):
    if plunger_only and name not in CABINETS[:2]:
        raise ValueError("Only pinball tables have a plunger")
    path = Path(log_path).resolve(strict=True)
    root = Path(wire.WIRE).resolve(strict=True).parent
    if path != root / "game" / "FCPinball.log":
        raise ValueError("Expected the disposable game's own pinball log beside the wire")
    status = wire.state()
    pid = status.get("process")
    if not pid or status.get("any_menu") != "0" or not wire.alive():
        raise RuntimeError("A live, unpaused private game is required")
    machine = re.escape(name)
    seated = False
    with path.open("rb") as log:
        log.seek(0, 2)                        # never accept a score from a previous round
        _set(wire, "SELF", "")
        _set(wire, "KEYS", 0)
        try:
            if wire.script(activate, 5) != "1":
                raise RuntimeError(f"{name} is unavailable or still needs repair")
            _wait_line(wire, pid, log, rf"At {machine}\.", time.monotonic() + 6)
            seated = True
            time.sleep(.5)                   # release the activation key before Start
            _press(wire, 8, .2)
            if name in CABINETS[:2]:
                time.sleep(1.5)
                _press(wire, 4, .86)         # pull and release the plunger
            time.sleep(.3)
            if not plunger_only:
                _set(wire, "SELF", 1)
            deadline = time.monotonic() + seconds
            if name == "Bottle Row":
                result = _wait_line(wire, pid, log, r"Bottle Row: 20 shots, (\d+) hits, best streak (\d+)\.", deadline)
                hits, streak = int(result[1]), int(result[2])
                if not 0 < streak <= hits <= 20:
                    raise RuntimeError("No valid hit streak in the gallery diagnostic")
                print(result[0], flush=True)
            result = _wait_line(wire, pid, log, rf"{machine}: game over with (\d+) points, (\d+) caps won\.",
                                deadline, plunger_only=plunger_only)
            score = Score(name, int(result[1]), int(result[2]))
            if name == "Bottle Row":
                expected = 8 if hits == 20 else 5 if hits >= 18 else 3 if hits >= 14 else 1 if hits >= 8 else 0
                if score.caps != expected or score.points % 50 or not 100 * hits <= score.points <= 750 * hits:
                    raise RuntimeError(f"Invalid gallery score or payout for {hits} hits")
        finally:
            if wire.state().get("process") == pid:
                _set(wire, "SELF", "")
                if seated:
                    _press(wire, 16, .3)
                _set(wire, "KEYS", "")
        _wait_line(wire, pid, log, rf"Left {machine} with {score.points} points\.", time.monotonic() + 5)
        return score
