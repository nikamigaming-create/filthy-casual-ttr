"""Regression checks for cross-process drive observations. No game launch."""
import unittest
from pair_transport import check_drive


class Observations(unittest.TestCase):
    def setUp(self):
        self.samples=[dict(t=i,driver=[x,100.],observer=[y,105.])
                      for i,(x,y) in enumerate([(0,3),(35,16),(69,49),(104,79),(119,112),(120,115)])]
    def test_follow(self):
        good=check_drive(self.samples)
        self.assertEqual(good['travel'],[120.,112.])
        self.assertLess(good['stopError'],8.)
    def test_stationary(self):
        with self.assertRaises(RuntimeError):
            check_drive([dict(v,observer=[3,105]) for v in self.samples])
    def test_other_vehicle(self):
        self.samples[3]['observer']=[180,212]
        with self.assertRaises(RuntimeError):check_drive(self.samples)
    def test_brake(self):
        self.samples[-2]['observer']=[65,105]
        with self.assertRaises(RuntimeError):check_drive(self.samples)
    def test_time_and_values(self):
        for patch in (dict(t=0),dict(driver=[float('nan'),0]),dict(observer=[0,True]),dict(observer=[])):
            with self.assertRaises(RuntimeError):check_drive([*self.samples[:-1],self.samples[-1]|patch])


if __name__=='__main__':unittest.main()
