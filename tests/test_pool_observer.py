"""Geometry and vibration regressions for the simulated pool player."""
import unittest

import numpy as np

from pool_hands import STOCK,pulse_history
from pool_person import AIMING,BESIDE_LINE,CannotReach,Cue,PoolPerson


class MissedContact(unittest.TestCase):
    def pair(self):
        a=dict(qpc=1000000,hz=10000000,dt=.015,armed='1',latched='1',speed='0',phase='2',
               tipX=-7,tipY=1,tipZ=0,ballX=0,ballY=0,ballZ=0,axisX=1,axisY=0,axisZ=0)
        b=dict(a,armed='0',qpc=2400000,tipX=3.5)
        return a,b

    def test_gap_does_not_establish_a_hit(self):
        from pool_controller_replay import missed_crossing
        a,b=self.pair()
        window=missed_crossing(a,b)
        self.assertEqual((window['logGapMs'],window['nextStepMs']),(140.,15.))
        self.assertEqual((window['beforeMm'],window['afterMm']),(100.,-50.))
        for edit in [dict(armed='1'),dict(phase='1'),dict(speed='1'),dict(ballZ=.5),dict(axisX=0),
                     dict(qpc=2000000),dict(hz=1),dict(tipX=-1),dict(dt=.06),dict(latched='0')]:
            self.assertIsNone(missed_crossing(a,dict(b,**edit)))

    def test_only_unique_bracketed_interruption(self):
        from pool_controller_replay import missed_crossing,gap_at_stroke
        w=missed_crossing(*self.pair())
        markers=[dict(label='cue observation',worst=[dict(before=dict(qpc=w['start']),after=dict(qpc=w['end']))])]
        self.assertEqual(gap_at_stroke(markers,[w]),w)
        self.assertIsNone(gap_at_stroke(markers,[w,w]))
        self.assertIsNone(gap_at_stroke(markers,[dict(w,end=w['end']+1)]))
        self.assertIsNone(gap_at_stroke([], [w]))


class Sight(unittest.TestCase):
    def test_both_eyes_have_their_own_clearance(self):
        from shot_sight import eye_distances
        cue=Cue(np.array([0.,0.,-1.]),np.array([0.,0.,1.]),np.zeros(3),1)
        eyes=eye_distances([-.04,0.,0.],[0,0,0],63.,cue)
        self.assertEqual((eyes['leftMm'],eyes['rightMm']),(71.5,8.5))
        eyes=eye_distances([-.04,.2,0.],[0,0,0],63.,cue)
        self.assertGreaterEqual(min(eyes['leftMm'],eyes['rightMm']),200)
        with self.assertRaises(ValueError):eye_distances([0,0,0],[0,0,0],0,cue)

    def player(self,glove_x,shaft_x=0):
        person=PoolPerson(None)
        person.tip_gap=.135
        white=np.array([0.,0.,-1.])
        rear=np.array([0.,0.,.39])
        direction=np.array([0.,0.,-1.])
        tip=white-direction*person.tip_gap
        tip[0]+=shaft_x
        bridge=np.array([glove_x,0.,-.42])
        person.white=lambda:(None,white)
        person.cue=lambda:Cue(tip,rear,bridge,AIMING)
        return person,direction

    def test_use_the_shaft_for_sighting(self):
        # A two-centimetre rail correction of the solved wrist should
        # not steer a visible, perfectly straight shot off the ball.
        p,aim=self.player(.020)
        records=[]
        p.aim_log=records.append
        p.bring_on_line(aim,BESIDE_LINE)
        self.assertEqual(records[-1]['handGapMm'],20.)
        self.assertEqual(records[-1]['missMm'],0.)

    def test_absent_support_requires_replant(self):
        p,aim=self.player(.073)
        with self.assertRaisesRegex(CannotReach,'replant'):
            p.bring_on_line(aim,BESIDE_LINE)

    def test_moving_the_glove_cannot_hide_a_side_miss(self):
        p,aim=self.player(0.,.145)
        p.hand=lambda h:(np.zeros(3),None)
        corrections=[]
        p.move_hands=lambda ms,**kw:corrections.append(kw['l'][0])
        with self.assertRaises(CannotReach):
            p.bring_on_line(aim,BESIDE_LINE)
        self.assertTrue(corrections and all(x<0 for x in corrections))


class Timing(unittest.TestCase):
    def test_observer_distinguishes_missing_reads_from_held_stance(self):
        from pool_watch import stats
        def sample(t,frame,phase=2):
            return dict(ms=t,frame=frame,phase=phase,latched=phase>0,sequence=frame,pose='paired',
                        wrists=[[1,0,0,0,1,0,0,0,1]]*2)
        self.assertEqual(stats([]),{'samples':0})
        brief=stats([sample(0,10),sample(30,12),sample(60,15,0)])
        self.assertEqual((brief['phaseDrops'],brief['delays'],brief['wristStepDeg']),(1,0,0.))
        held=[sample(25*i,20) for i in range(8)]+[sample(200,21,0)]
        slow=stats(held)
        self.assertEqual(slow['maxStaleFrameMs'],175.)
        self.assertEqual({r['kind'] for r in slow['worst']},{'XR frame','Pair update'})
        slow=stats([sample(20,20),sample(300,32)])
        self.assertIn('Observer',[r['kind'] for r in slow['worst']])


class Feedback(unittest.TestCase):
    def classify(self,rows,start=3):
        state=dict(handPulses=[rows[-1][0],0],vibrations=[rows,[]])
        return [(v,d) for _,v,_,d in pulse_history(state,0,start) if (v,d) not in STOCK]

    def test_stock_does_not_mask_lock(self):
        click=17<<8|43
        stock=39<<8|89
        self.assertEqual(self.classify([[4,click,900,17000000],[5,stock,901,39999999]]),[(click,17000000)])
        self.assertEqual(self.classify([[4,stock,901,39999999]]),[])

    def test_repeated_wrong_and_missing_signals_are_visible(self):
        click=17<<8|43
        self.assertEqual(len(self.classify([[4,click,1,17000000],[5,click,2,17000000]])),2)
        self.assertEqual(len(self.classify([[4,39<<8|89,1,39000000]])),1)
        with self.assertRaisesRegex(RuntimeError,'Incomplete'):
            self.classify([[5,click,2,17000000]])


if __name__=='__main__':
    unittest.main()
