"""Play a cabinet in a disposable game that a separate private launcher already owns."""
import argparse
from pathlib import Path

from play import round_on, saloon
from wire import Wire


def main(cabinet=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wire", type=Path, required=True, help="private launcher's wire directory")
    parser.add_argument("--pid", type=int, required=True, help="game process number supplied by the launcher")
    parser.add_argument("--seconds", type=int, default=120, help="maximum play time before leaving")
    parser.add_argument("--plunger-only", action="store_true", help="launch each ball with the flippers at rest")
    machines = ("funhouse", "haul", "boxers", "saloon", "gallery")
    if not cabinet:
        parser.add_argument("--cabinet", choices=machines, required=True)
    args = parser.parse_args()
    cabinet = cabinet or args.cabinet
    if args.plunger_only and cabinet in ("boxers", "gallery"):
        parser.error("--plunger-only requires a pinball table")
    wire = Wire(args.wire, args.pid)
    log = wire.WIRE.parent / "game" / "FCPinball.log"
    if cabinet == "gallery":
        from play import bottle_row
        score = bottle_row(wire, log, args.seconds)
    elif cabinet == "saloon":
        score = saloon(wire, log, args.seconds, plunger_only=args.plunger_only)
    else:
        score = round_on(wire, log, machines.index(cabinet), args.seconds, plunger_only=args.plunger_only)
    print(f"{score.machine}: game over with {score.points} points, {score.caps} caps won. Left the cabinet.")


if __name__ == "__main__":
    main()
