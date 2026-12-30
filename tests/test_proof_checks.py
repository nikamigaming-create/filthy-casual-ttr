"""Small negative controls for evidence generated in the private simulator."""
import hashlib
import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import pair_faults
import road_material as road
import stereo_stroke as stroke


class PeerFaultTest(unittest.TestCase):
    @staticmethod
    def fixture():
        # Header, stream list, PID, exception record and one module.
        data = bytearray(384)
        struct.pack_into("<4sIII", data, 0, b"MDMP", 0, 3, 32)
        for i, entry in enumerate(((15, 12, 80), (6, 32, 96), (4, 112, 144))):
            struct.pack_into("<III", data, 32+12*i, *entry)
        struct.pack_into("<III", data, 80, 12, 1, 147)
        struct.pack_into("<IIQQ", data, 104, 0xC0000005, 0, 0, 0x8103)
        struct.pack_into("<IQIIII", data, 144, 1, 0x8000, 0x200, 0, 0, 272)
        name = r"D:\test\sim\example.dll".encode("utf-16le")
        struct.pack_into("<I", data, 272, len(name))
        data[276:276+len(name)] = name
        return data

    def test_report_narrowed_to_matching_process(self):
        data = self.fixture()
        self.assertEqual(pair_faults.describe(data, {147, 148}),
                         dict(pid=147, code="0xC0000005", module="example.dll", offset="0x103"))
        self.assertIsNone(pair_faults.describe(data, {148}))
        struct.pack_into("<Q", data, 120, 0x8200)
        self.assertIsNone(pair_faults.describe(data, {147}))

    def test_reject_incomplete_or_ambiguous_streams(self):
        for pos, val in ((8, 300), (12, 1024), (32, 4), (84, 0), (144, 20),
                         (168, 8192), (272, 37)):
            with self.subTest(pos=pos):
                data = self.fixture()
                struct.pack_into("<I", data, pos, val)
                self.assertIsNone(pair_faults.describe(data, {147}))
        for cut in range(315):
            self.assertIsNone(pair_faults.describe(self.fixture()[:cut], {147}))


class MaterialTest(unittest.TestCase):
    def test_unknown_model_or_unsafe_profile(self):
        with self.assertRaises(ValueError):
            road.prepare(b"another version", "trim")
        env = {"FC_QA_ROUTE":"all", "FC_QA_FRAME_TEST":"example", "FC_QA_ROAD_MATERIAL":"trim",
               "FC_PACKAGE_ISOLATED_NATIVE":"1"}
        with patch.dict(os.environ, env, clear=True):
            self.assertEqual(road.verify_tree(road.QA), "trim")
            with self.assertRaises(ValueError):
                road.verify_tree(Path.cwd())
            for key in ("FC_QA_LOCAL_KIT", "FC_QA_PLAYER", "FC_QA_PAIR_131", "FC_QA_CHALLENGE"):
                with patch.dict(os.environ, {key:"1"}), self.assertRaises(ValueError):
                    road.verify_tree(road.QA)

    def test_diagnostic_changes_only_the_expected_fields(self):
        data = bytearray(1120000)
        for i in road.FIELDS.values():
            data[i] = 3
        source = bytes(data)
        for variant in ("console", "cabin", "trim"):
            fixed = bytearray(source)
            if variant == "trim":
                for pos, corners in road.TRIM_UVS.items():
                    fixed[pos:pos+32] = b"".join(struct.pack("<ff", *c) for c in corners)
                count = 0
            else:
                count = 1 if variant == "console" else 2
                for i in list(road.FIELDS.values())[:count]:
                    fixed[i] = 2
            with patch.object(road, "REQUIRED", hashlib.sha256(source).hexdigest()), \
                    patch.dict(road.VARIANTS, {variant:(count, hashlib.sha256(fixed).hexdigest())}):
                self.assertEqual(road.prepare(source, variant), fixed)
                with self.assertRaises(ValueError):
                    road.prepare(fixed, variant)
        self.assertEqual(data, source)


class ScratchTest(unittest.TestCase):
    def setUp(self):
        self.frames = [dict(sourceFrame=i+1, repeated=False, readRetryExhausted=False)
                       for i in range(220)]
        self.probe = dict(frames=220, fps=20, pose=dict(exact=220, past=0, missesDuring=0),
                          optics=dict(uncovered=[0, 0]))
        self.take = dict(session=stroke.HOST.copy(), capture=dict(eye="stereo", transportVersion=2),
                         accepted=True, sameSession=True, reply=[], case="tour", args=["scratch", "near"],
                         stereoPairs=220, frameCount=220, gaps=0, events=[
                             dict(label="scratch aim", generation=2, t=1, hp=200, cues=1, before=[1]),
                             dict(label="scratch stroke", generation=2, t=7, shots=1, contacts=1,
                                  inhand=1, white=[0]),
                             dict(label="white placed", generation=2, t=8, shots=1, placed=0,
                                  before=[0], after=[1]),
                             dict(label="scratch exit", t=9, hp=200, cues=1, active=0)])

    def test_timeline(self):
        self.frames[8]["repeated"] = True
        rows = stroke.validate(self.take, self.probe, self.frames, 60)
        self.assertEqual([r["atSeconds"] for r in rows], [4, 5, 6])
        with self.assertRaises(ValueError):
            stroke.validate(self.take, self.probe, self.frames, 120)

    def test_no_stale_frame_reward_or_unsafe_exit(self):
        events = self.take["events"]
        for obj, key, wrong in (
                (self.frames[65], "sourceFrame", 64), (self.frames[68], "repeated", True),
                (self.probe["pose"], "past", 1), (self.probe["optics"], "uncovered", [0, 1]),
                (self.take["capture"], "eye", "left"), (self.take["session"], "host", "1.0"),
                (events[1], "contacts", 2), (events[2], "generation", 3),
                (events[3], "hp", 180), (events[3], "cues", 2)):
            with self.subTest(key=key), patch.dict(obj, {key:wrong}), self.assertRaises(ValueError):
                stroke.validate(self.take, self.probe, self.frames, 60)


if __name__ == "__main__":
    unittest.main()
