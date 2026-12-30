"""Readback validation for the contact telemetry collected by roadside_trials.read."""
import math
import unittest
from roadside_trials import rider_sample


class Rider(unittest.TestCase):
    def setUp(self):
        self.sample=dict(held=[1,1],linked=1,live=1,ready=1,hip=0.,ankles=[.001,.003])

    def test_positions(self):
        at=rider_sample(self.sample)
        self.assertEqual(len(at),3)
        self.assertAlmostEqual(at[2],3/69.99125)

    def test_missing_pose(self):
        for delta in (dict(held=[1,0]),dict(live=0),dict(linked=0),dict(ready=0),dict(hip=-1),
                      dict(ankles=[math.inf,.01]),dict(ankles=None),dict(ankles=[0]),dict(hip=math.nan)):
            with self.subTest(change=delta):
                with self.assertRaises(RuntimeError):
                    rider_sample(self.sample|delta)


if __name__=='__main__':unittest.main()
