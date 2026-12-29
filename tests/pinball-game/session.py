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
    machines = ("funhouse", "haul", "boxers", "saloon", "gallery")
    if not cabinet:
        parser.add_argument("--cabinet", choices=machines, required=True)
    args = parser.parse_args()
    cabinet = cabinet or args.cabinet
    wire = Wire(args.wire, args.pid)
    log = wire.WIRE.parent / "game" / "FCPinball.log"
    if cabinet == "gallery":
        from play import bottle_row
        score = bottle_row(wire, log, args.seconds)
    elif cabinet == "saloon":
        score = saloon(wire, log, args.seconds)
    else:
        score = round_on(wire, log, machines.index(cabinet), args.seconds)
    print(f"{score.machine}: game over with {score.points} points, {score.caps} caps won. Left the cabinet.")


if __name__ == "__main__":
    main()
