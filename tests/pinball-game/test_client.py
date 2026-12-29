"""Synthetic client checks. No game, launcher, saved state or Windows desktop required."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import play
import wire
from wire import Wire
from private import arcade_trip as diagnostic


class Clock:
    now = 0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Cabinet:
    def __init__(self, root, name):
        self.WIRE = root / "wire"
        self.log = root / "game" / "FCPinball.log"
        self.name = name
        self.orders = []
        self.repaired = True
        self.finishes = True
        self.prize = 5
        self.plunger = False

    def state(self):
        return {"process": "42", "any_menu": "0"}

    def alive(self):
        return True

    def append(self, text):
        with self.log.open("ab") as out:
            out.write((text + "\r\n").encode("ascii"))

    def script(self, text, seconds):
        self.activation = text
        if not self.repaired:
            return "0"
        self.append(f"At {self.name}.")
        return "1"

    def order(self, kind, text, seconds):
        self.orders.append(text)
        launched = self.plunger and text == "FC_PINBALL_KEYS=4" and self.orders.count(text) == 3
        if (text == "FC_PINBALL_SELF=1" or launched) and self.finishes:
            if self.name == "Bottle Row":
                self.append("Bottle Row: 20 shots, 18 hits, best streak 8.")
                self.append(f"Bottle Row: game over with 6150 points, {self.prize} caps won.")
            else:
                self.append(f"{self.name}: game over with 123 points, 2 caps won.")
        if text == "FC_PINBALL_KEYS=16":
            points = 6150 if self.name == "Bottle Row" else 123
            self.append(f"Left {self.name} with {points} points.")
        return "set"


class PlayTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        for folder in ("game", "wire/in", "wire/out"):
            (self.root / folder).mkdir(parents=True)
        self.log = self.root / "game" / "FCPinball.log"
        self.log.touch()
        self.box = Cabinet(self.root, "Scrap Boxers")
        clock = patch.object(play, "time", Clock())
        clock.start()
        self.addCleanup(clock.stop)

    def test_all_three(self):
        for index, name in enumerate(play.CABINETS):
            with self.subTest(name=name):
                cabinet = Cabinet(self.root, name)
                self.assertEqual(play.round_on(cabinet, self.log, index), play.Score(name, 123, 2))
                self.assertIn(f'"{0x810 + index:06X}"', cabinet.activation)
                self.assertIn('_FCPinballRepaired', cabinet.activation)
                self.assertEqual("FC_PINBALL_KEYS=4" in cabinet.orders, index != 2)
                self.assertEqual(cabinet.orders[-4:], ["FC_PINBALL_SELF=", "FC_PINBALL_KEYS=16",
                                                      "FC_PINBALL_KEYS=0", "FC_PINBALL_KEYS="])

    def test_gallery(self):
        cabinet = Cabinet(self.root, "Bottle Row")
        self.assertEqual(play.bottle_row(cabinet, self.log), play.Score("Bottle Row", 6150, 5))
        self.assertIn('"*_BottleRowTrial"', cabinet.activation)
        self.assertIn('"FCPinball.esp" "000808"', cabinet.activation)
        self.assertNotIn("FC_PINBALL_KEYS=4", cabinet.orders)

    def test_wrong_gallery_prize_is_rejected(self):
        cabinet = Cabinet(self.root, "Bottle Row")
        cabinet.prize = 8
        with self.assertRaises(RuntimeError):
            play.bottle_row(cabinet, self.log)
        self.assertIn("FC_PINBALL_KEYS=16", cabinet.orders)
        self.assertEqual(cabinet.orders[-1], "FC_PINBALL_KEYS=")

    def test_saloon(self):
        cabinet = Cabinet(self.root, play.CABINETS[0])
        self.assertEqual(play.saloon(cabinet, self.log).points, 123)
        self.assertIn('"FCPinball.esp" "000801"', cabinet.activation)
        self.assertNotIn('_FCPinballRepaired', cabinet.activation)

    def test_three_balls_without_self_player(self):
        for index in (0, 1):
            cabinet = Cabinet(self.root, play.CABINETS[index])
            cabinet.plunger = True
            score = play.round_on(cabinet, self.log, index, plunger_only=True)
            self.assertEqual(score.points, 123)
            self.assertEqual(cabinet.orders.count("FC_PINBALL_KEYS=4"), 3)
            self.assertNotIn("FC_PINBALL_SELF=1", cabinet.orders)

    def test_plunger_timeout(self):
        cabinet = Cabinet(self.root, play.CABINETS[0])
        with self.assertRaises(TimeoutError):
            play.saloon(cabinet, self.log, 6, plunger_only=True)
        self.assertGreater(cabinet.orders.count("FC_PINBALL_KEYS=4"), 1)
        self.assertIn("FC_PINBALL_KEYS=16", cabinet.orders)
        self.assertEqual(cabinet.orders[-1], "FC_PINBALL_KEYS=")

    def test_plunger_rejected_on_boxers(self):
        with self.assertRaises(ValueError):
            play.round_on(self.box, self.log, 2, plunger_only=True)
        self.assertEqual(self.box.orders, [])

    def test_still_broken(self):
        self.box.repaired = False
        with self.assertRaises(RuntimeError):
            play.round_on(self.box, self.log, 2)
        self.assertNotIn("FC_PINBALL_KEYS=8", self.box.orders)

    def test_stale_score_and_timeout(self):
        self.box.append("Scrap Boxers: game over with 900 points, 4 caps won.")
        self.box.finishes = False
        with self.assertRaises(TimeoutError):
            play.round_on(self.box, self.log, 2, 5)
        self.assertIn("FC_PINBALL_KEYS=16", self.box.orders)
        self.assertEqual(self.box.orders[-1], "FC_PINBALL_KEYS=")

    def test_reject_another_log(self):
        other = self.root / "other.log"
        other.touch()
        with self.assertRaises(ValueError):
            play.round_on(self.box, other, 2)
        self.assertEqual(self.box.orders, [])

    def test_events_ignore_voices_and_distinguish_balls(self):
        events = self.root / "events.txt"
        events.write_text("0.0 sound 1\n0.1 sound 2\n0.5 voice 29\n3.0 sound 29\n")
        self.assertEqual(diagnostic.events(events), {"Start": 1, "Plunge": 1, "Drain": 1})

    def test_missing_shot_event_is_rejected(self):
        with patch.object(diagnostic, "caps", side_effect=[10, 14]), patch.object(
            diagnostic, "events", side_effect=[diagnostic.Counter(), diagnostic.Counter(Start=1, Record=1, Shot=19)]
        ):
            with self.assertRaisesRegex(RuntimeError, "twenty trigger"):
                diagnostic.round_test(self.box, self.log, None, lambda *_: play.Score("Bottle Row", 6150, 5),
                                      "_FCPinballBottleScore", True)

    def test_missing_cap_charge_is_rejected(self):
        with patch.object(diagnostic, "caps", side_effect=[10, 15]), patch.object(
            diagnostic, "events", side_effect=[diagnostic.Counter(), diagnostic.Counter(Start=1, Record=1, Shot=20)]
        ):
            with self.assertRaisesRegex(RuntimeError, "purse"):
                diagnostic.round_test(self.box, self.log, None, lambda *_: play.Score("Bottle Row", 6150, 5),
                                      "_FCPinballBottleScore", True)

    def test_order_protocol(self):
        (self.box.WIRE / "state.txt").write_text("process 42\n")
        client = Wire(self.box.WIRE, 42)

        def answer(_):
            requests = list((self.box.WIRE / "in").glob("*.txt"))
            self.assertEqual(len(requests), 1)
            request = requests[0]
            self.assertEqual(request.read_bytes(), b"surrounding\nFC_PINBALL_KEYS=8\n")
            request.unlink()
            (self.box.WIRE / "out" / request.name).write_text("set")

        with patch.object(wire.time, "sleep", side_effect=answer):
            self.assertEqual(client.order("surrounding", "FC_PINBALL_KEYS=8"), "set")

    def test_unread_command_is_cancelled(self):
        (self.box.WIRE / "state.txt").write_text("process 42\n")
        client = Wire(self.box.WIRE, 42)
        with self.assertRaises(TimeoutError):
            client.order("surrounding", "FC_PINBALL_SELF=1", .01)
        self.assertFalse(list((self.box.WIRE / "in").iterdir()))

    def test_require_live_pid(self):
        state = self.box.WIRE / "state.txt"
        state.write_text("process 42\n")
        client = Wire(self.box.WIRE, 42)
        with self.assertRaises(RuntimeError):
            Wire(self.box.WIRE, 43)
        os.utime(state, (1, 1))
        with self.assertRaises(RuntimeError):
            client.order("surrounding", "FC_PINBALL_SELF=1")
        self.assertFalse(list((self.box.WIRE / "in").iterdir()))


if __name__ == "__main__":
    unittest.main()
