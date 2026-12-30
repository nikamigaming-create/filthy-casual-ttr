"""Offline regression tests for film screening, final-eye recording and XR turns."""
from contextlib import ExitStack
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

import eye_edge_audit as edges
import fine_video as fine
import frame_bands as bands
from eye_pipe import EyePipe
import pool_posture as posture
import video_links as links
import video_review as review


class PictureTests(unittest.TestCase):
    @staticmethod
    def frames():
        data=np.full((52,120,180),104,np.uint8)
        data[:,:11]=16
        data[:,-17:]=16
        return data

    def scan(self,data):
        return bands.transitions(np.stack([bands.ratios(f,16) for f in data]),24,data.shape[1])

    def test_stable_bars_and_single_cut(self):
        data=self.frames()
        data[30:,11:25]=16
        self.assertEqual(self.scan(data),[])

    def test_dark_inside_letterbox_and_near_edge(self):
        data=self.frames()
        data[13:28,99:103]=16
        data[36:39,:,0:3]=16
        hits=self.scan(data)
        self.assertEqual({i for _,i,kind,_ in hits if kind=='row'},set(range(13,28)))
        self.assertEqual({i for _,i,kind,_ in hits if kind=='column'},{36,37,38})
        self.assertTrue(all(99<=n<=102 if kind=='row' else n==1 for _,i,kind,n in hits))

    def test_pulsing_inner_column_and_top_row(self):
        data=self.frames()
        # Inside the side mat of a vertical edit, only the left border
        # of the eye keeps moving. No change to the permanent mat.
        data[:,:,:9]=16
        data[11:22:2,:,9]=16
        data[29:34,11]=16
        rows=self.scan(data)
        self.assertEqual({i for _,i,k,j in rows if k=="column" and j==9},set(range(11,22,2)))
        self.assertEqual({i for _,i,k,j in rows if k=="row" and j==11},set(range(29,34)))
        data[11:22:2,11:85,9]=104
        self.assertFalse(any(k=="column" for _,_,k,_ in self.scan(data)))

    def test_window_boundary(self):
        data=self.frames()
        data[14:26,92:103]=16
        with patch.object(bands,'digest',return_value='f'*64), \
             patch.object(bands,'MAX_ROWS',1), \
             patch.object(bands,'read_plane',return_value=(
                 dict(width=180,height=120,avg_frame_rate='24/1',nb_frames=258),
                 iter(np.concatenate((np.repeat(data[:1],232,axis=0),data[:26]))),16)):
            # The signal extends to the final frame so there is no observed recovery.
            with tempfile.TemporaryDirectory() as directory,patch.object(bands,'CACHE',Path(directory).resolve()):
                self.assertEqual(0,bands.analyse(None)['eyes']['image']['triggers'])
        with patch.object(bands,'digest',return_value='e'*64), \
             patch.object(bands,'MAX_ROWS',1), \
             patch.object(bands,'read_plane',return_value=(
                 dict(width=180,height=120,avg_frame_rate='24/1',nb_frames=284),
                 iter(np.concatenate((np.repeat(data[:1],232,axis=0),data))),16)):
            with tempfile.TemporaryDirectory() as directory,patch.object(bands,'CACHE',Path(directory).resolve()):
                self.assertEqual(12,bands.analyse(None)['eyes']['image']['triggers'])

    def test_local_flash_and_camera_motion(self):
        a=np.full((184,184),121,np.uint8)
        b=a.copy()
        b[95:98,10:150]=234
        self.assertGreater(fine.strip_signal(a,b,a).max(),50)
        self.assertEqual(fine.strip_signal(a,b,b).max(),0)
        self.assertEqual(edges.reversals(a,b,b)[1],0)
        checker=fine.Fine(24,184)
        for _ in range(13):
            checker.add(a)
            checker.add(b)
        result=checker.finish()
        self.assertFalse(result['edgeFrames'])
        self.assertGreater(max(result['heat'])[0],12*result['window'])

    def test_one_eye(self):
        a=np.full((25,120,360),80,np.uint8)
        a[9:12,0:3,180:]=16
        self.assertFalse(self.scan(a[:,:,:180]))
        self.assertEqual(3,len(self.scan(a[:,:,180:])))


class CaptureTests(unittest.TestCase):
    def test_order_and_drain(self):
        out=BytesIO()
        writer=EyePipe(SimpleNamespace(stdin=out),4)
        for frame in (b'1111',b'2222',b'3333'):writer.push(frame)
        with self.assertRaisesRegex(RuntimeError,'Incomplete frame'):writer.push(b'?')
        writer.finish()
        self.assertEqual((out.getvalue(),writer.written,writer.queued),(b'111122223333',3,3))

    def test_partial_write(self):
        writer=EyePipe(SimpleNamespace(stdin=SimpleNamespace(write=lambda frame:len(frame)-1)),4)
        writer.push(b'1111')
        with self.assertRaisesRegex(RuntimeError,'write failed'):writer.finish()

    def test_encoder_backlog(self):
        started,done=Event(),Event()
        def write(data):
            started.set()
            if not done.wait(3):raise RuntimeError('Test writer stalled')
            return len(data)
        writer=EyePipe(SimpleNamespace(stdin=SimpleNamespace(write=write)),4,budget=8)
        try:
            writer.push(b'0000')
            self.assertTrue(started.wait(1))
            writer.push(b'1111')
            with self.assertRaisesRegex(RuntimeError,'cannot keep up'):writer.push(b'2222')
        finally:
            done.set()
            writer.finish()
        self.assertEqual(writer.written,2)


class MotionTests(unittest.TestCase):
    def test_pocket_glance(self):
        self.assertEqual(posture.glance_ms(0,0),780)
        for angle in range(0,39):
            ms=posture.glance_ms(angle*.75,13)
            self.assertEqual(ms,posture.glance_ms(-angle*.75,-13))
            self.assertLessEqual(math.hypot(angle*.75,13)*1000/ms,19.5)
        self.assertGreaterEqual(posture.glance_ms(28.5,13),1600)
        with self.assertRaises(ValueError):posture.glance_ms(math.inf,0)

    def test_turn_with_hands(self):
        head={'ypr':[0,0,0],'pos':[0,1.14,0]}
        poses=list(posture.transition(head,(.1,1.14,0,190,0,0)))
        self.assertGreaterEqual(sum(row[0] for row in poses),170000/45)
        self.assertAlmostEqual(poses[-1][1][3],-170)
        prev=0
        for ms,eyes,left,right in poses:
            yaw=eyes[3]
            self.assertLess(yaw,prev)
            self.assertLessEqual(prev-yaw,74)
            self.assertLessEqual(prev-yaw,.045*ms)
            prev=yaw
            for hand,sign in ((left,-1),(right,1)):
                x,y,z=(p-q for p,q in zip(hand[:3],eyes[:3]))
                a=math.radians(yaw)
                self.assertGreater(sign*(x*math.cos(a)-z*math.sin(a)),.21)
                self.assertLess(hand[1],eyes[1])
                self.assertLessEqual(abs(hand[3]-yaw),8)
                self.assertLessEqual(abs(hand[5]),6)

    def test_wrap_and_invalid_input(self):
        head={'ypr':[179,0,0],'pos':[0,1.14,0]}
        step,=posture.transition(head,(0,1.14,0,-178,0,0))
        self.assertEqual(step[1][3],182)
        with self.assertRaises(ValueError):list(posture.transition(head,(5,1.14,0,0,0,0)))


class ReviewTests(unittest.TestCase):
    def setUp(self):
        cm=ExitStack()
        self.addCleanup(cm.close)
        self.root=Path(cm.enter_context(tempfile.TemporaryDirectory())).resolve()
        here=self.root/'FC-QA-Terminal'
        here.mkdir()
        self.page=here/'Start.html'
        self.clip=here/'Drive test.mp4'
        self.clip.write_bytes(b'test recording')
        self.fp=hashlib.sha256(self.clip.read_bytes()).hexdigest()
        self.key=self.clip.relative_to(self.root).as_posix()
        self.choices=here/'decisions.json'
        self.report=here/'review.json'
        self.html=('<html><head></head><body><h1>Test</h1><a href="Drive%20test.mp4">View</a>'
                   '<video id="play" controls src="Drive%20test.mp4"></video></body></html>')
        cm.enter_context(patch.multiple(links,OUT=self.root,HERE=here,REPORT=self.report,
                                       DECISIONS=self.choices,PAGES={self.page}))
        cm.enter_context(patch.multiple(review,OUT=self.root,HERE=here,CHOICES=self.choices))
        cm.enter_context(patch.object(review.vf,'videos',return_value=[self.clip]))
        self.results={}
        data=dict(sha256=self.fp,frames=600,width=800,height=600,fps=24)
        eye=dict(borderFrames=0,pulseFrames=0,trains=[],stable=[],returns=[],edges=[],flashes=[])
        for tool,info in [(review.vf,dict(version=review.vf.SCHEMA,peaks=[],bursts=0)),
                          (edges,dict(version=edges.SCHEMA,eyes={'image':eye})),
                          (fine,dict(version=fine.VERSION,eyes={'image':dict(edges=[],heat=[],window=18)})),
                          (bands,dict(version=bands.VERSION,eyes={'image':dict(triggers=0,peaks=[])}))]:
            path=self.root/tool.__name__
            path.mkdir()
            cm.enter_context(patch.object(tool,'CACHE',path))
            self.results[tool]=path/(self.fp+'.json')
            self.results[tool].write_text(json.dumps(dict(**data,**info)))

    def assess(self):
        rows=review.inventory(links.read(self.choices))
        self.report.write_text(json.dumps({'videos':rows}))
        return rows[0]['state']

    def mark(self,state='Reviewed'):
        review.decide([(self.clip,state,'A specific observation about a car.',self.fp)])
        return self.assess()

    def test_link_gate_is_reversible(self):
        self.assertEqual('Unreviewed',self.assess())
        blocked=links.update(self.page,self.html)
        self.assertEqual(links.validate(self.page,blocked,links.Review()),(0,2))
        self.assertEqual('Hold',self.mark('Hold'))
        blocked=links.update(self.page,blocked)
        self.assertEqual(blocked,links.update(self.page,blocked))
        self.assertNotIn('src="Drive',blocked)
        self.assertIn('Recording on hold',blocked)
        self.assertEqual('Reviewed',self.mark())
        opened=links.update(self.page,blocked)
        self.assertIn('controls src="Drive%20test.mp4"',opened)
        self.assertEqual(links.validate(self.page,opened,links.Review()),(2,0))
        self.assertEqual(opened,links.update(self.page,opened))
        self.clip.write_bytes(b'different film')
        self.assertEqual('Changed',links.Review().status(self.clip)[0])
        self.assertEqual(links.validate(self.page,links.update(self.page,opened),links.Review()),(0,2))
        with self.assertRaisesRegex(ValueError,'Changed film'):self.mark()
        self.clip.unlink()
        self.assertEqual('Missing',links.Review().status(self.clip)[0])

    def test_incomplete_or_outdated_screen(self):
        self.assertEqual('Reviewed',self.mark())
        for tool in (fine,bands):
            f=self.results[tool]
            original=links.read(f)
            for bad in (dict(frames=599),dict(sha256='?'),dict(eyes={}),dict(version=-1)):
                f.write_text(json.dumps(dict(original,**bad)))
                self.assertEqual('Unreviewed',self.assess())
                self.assertNotEqual('Reviewed',links.Review().status(self.clip)[0])
            f.write_text(json.dumps(original))
        self.assertEqual('Reviewed',self.assess())

    def test_new_band_requires_another_review(self):
        self.mark()
        f=self.results[bands]
        d=links.read(f)
        with patch.object(bands,'VERSION',bands.VERSION+1):
            d['version']=bands.VERSION
            d['eyes']['image']=dict(triggers=1,peaks=[[86.1,24,'row',100]])
            f.write_text(json.dumps(d))
            self.assertEqual('Inspect',self.assess())
            self.assertIn('1.00s',review.detail(links.read(self.report)['videos'][0]))
            self.assertEqual('Reviewed',self.mark())
            saved=links.read(self.choices)
            del saved[self.key]['bandReview']
            self.choices.write_text(json.dumps(saved))
            self.assertEqual('Pending',links.Review().status(self.clip)[0])
            self.assertEqual('Hold',self.mark('Hold'))
            f.unlink()
            self.assertEqual('Hold',self.assess())

    def test_reject_unknown_and_autoplay(self):
        self.mark()
        with self.assertRaises(ValueError):links.update(self.page,self.html.replace('controls','autoplay'))
        with self.assertRaises(ValueError):review.choice(self.root/'other.mp4','Reviewed','Unknown report recording.')


if __name__=='__main__':unittest.main()
