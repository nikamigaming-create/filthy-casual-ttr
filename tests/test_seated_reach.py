"""The synthetic seated mannequin below is only for testing the receipt checks."""
import math
import unittest

from qa_terminal_motion import validate_reach


def samples():
    arms=[]
    for x in (-.20,.20):
        arms.append(dict(shoulder=[x,1.3,0],elbow=[x,1.052,0],wrist=[x,1.052,-.259],
            grip=[x,1.052,-.315],palm=[x,1.052,-.295],gapCm=2,
            demand=round(math.hypot(.248,.315)/.507,4)))
    return [dict(label='neutral '+label,arms=arms,widthCm=40,poseTime=i+1,
                 fit=dict(postCount=i+1,stage=31,measured=1,rejected=0,residual=0))
            for i,label in enumerate(('reach','read','level'))]


class Reach(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(validate_reach(samples()),dict(samples=3,peakCm=2,widthCm=[40,40]))

    def test_reject_old_partial_and_dead_track(self):
        for change in ('poseTime','postCount','stage','measured','residual','rejected','missing'):
            with self.subTest(change=change),self.assertRaises(RuntimeError):
                rows=samples()
                if change=='missing':rows.pop()
                elif change=='poseTime':rows[1][change]=1
                else:rows[1]['fit'][change]=int(change in ('postCount','residual','rejected'))
                validate_reach(rows)

    def test_bad_coordinates_cannot_hide_behind_reported_gap(self):
        for name in ('grip','palm','wrist','shoulder','elbow'):
            for distance in (.12,float('nan')):
                with self.subTest(name=name,distance=distance),self.assertRaises(RuntimeError):
                    rows=samples()
                    rows[1]['arms'][1][name][0]+=distance
                    validate_reach(rows)

    def test_drift_even_with_good_local_extents(self):
        rows=samples()
        for r in rows:
            r['widthCm']=54
        for key in ('shoulder','elbow','wrist','palm','grip'):
            rows[0]['arms'][1][key][0]+=.14
        with self.assertRaisesRegex(RuntimeError,'Shoulder spread'):validate_reach(rows)


if __name__=='__main__':unittest.main()
