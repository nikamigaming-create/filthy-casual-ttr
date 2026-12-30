"""Check the headset line independently of whether the cue hit the ball."""
import unittest
import numpy as np
from pool_person import Cue
from shot_sight import adjust,sight


class Sight(unittest.TestCase):
    def test_margins(self):
        eye=np.array([0.,.25,0.])
        white=np.array([.04,0.,-1.04])
        cue=Cue(np.array([.04,0.,-.91]),np.array([.04,0.,.10]),np.zeros(3),2)
        ok,m=sight(eye,cue,white,2.,-20.)
        self.assertTrue(ok)
        self.assertAlmostEqual(m['aboveLine'],.25)
        self.assertFalse(sight(eye,cue,white,67.,-20.)[0])
        self.assertFalse(sight(eye,cue,white,0.,35.)[0])
        self.assertFalse(sight(eye*.48,cue,white,0.,-10.)[0])
        cue.rear[1]=.23
        ok,m=sight(eye,cue,white,0.,-19.)
        self.assertFalse(ok)
        self.assertLess(m['aboveLine'],.06)

    def test_break(self):
        # The live opening line had only six centimetres of clearance.
        eye=np.array([0.,.25,0.])
        lift=np.array([0.,.28,0.])
        at=eye-lift
        white=np.array([.04,0.,-1.04])
        cue=Cue(np.array([.04,.024,-.91]),np.array([.04,.205,.10]),np.zeros(3),2)
        hands=[np.array([.04,.09,-.70])-lift,np.array([.06,.195,.10])-lift]
        self.assertFalse(sight(eye,cue,white,-10.,-23.)[0])
        target,yaw,pitch=adjust(at,lift,hands,cue,white,-10.,-23.)
        self.assertTrue(sight(target+lift,cue,white,yaw,pitch)[0])
        self.assertLess(np.linalg.norm(target-at),.19)
        self.assertTrue(all(np.linalg.norm(target-h)<=.8 for h in hands))
        self.assertIsNone(adjust(at,lift,[hands[0],np.ones(3)*9],cue,white,-10.,-23.))
        self.assertIsNone(adjust(at,lift,hands,cue,white,-90.,-23.))

    def test_different_approach(self):
        eye=np.array([-.94,.304,.05])
        cue=Cue(np.array([-.105,0.,0.]),np.array([-1.21,.06,0.]),np.zeros(3),2)
        valid,m=sight(eye,cue,np.zeros(3),-88.,-20.)
        self.assertTrue(valid)
        self.assertGreater(m['aboveLine'],.24)


if __name__=='__main__':unittest.main()
