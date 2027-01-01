"""Adversarial checks for the player installer and its release report."""
from pathlib import Path
from unittest import TestCase, main
from zipfile import ZipFile

import installer_core_audit as independent
import core_release as audit
from installer_take import session_archive


class ArchiveChecks(TestCase):
    def test_routes(self):
        self.assertEqual(audit.core.OUT,session_archive({'edition':'Core'}))
        self.assertEqual(independent.ARCHIVE,session_archive({'edition':'Core'}))
        self.assertNotEqual(session_archive({}),session_archive({'edition':'Core'}))
        with self.assertRaises(ValueError):session_archive({'edition':'../Core'})

    def test_missing_or_private(self):
        with ZipFile(independent.ARCHIVE) as z:
            class Bad:
                def read(self,key):return z.read(key)
                def namelist(self):return [k for k in z.namelist() if k != remove]+extra
            for remove,extra in (
                ('Bottles/meshes/FilthyCasual/Glass/Shards-NukaCola.nif',[]),
                ('GameCore/textures/FilthyCasual/Book/flat_n.dds',[]),
                ('Readme/licenses/Filthy-Casuals-LICENSE.txt',[]),
                ('Standard/NVSE/Plugins/SeatedControls.dll',[]),
                ('',['Pool/Tour.esp']), ('',['Flashlight/meshes/PrizeCues/001.nif']),
                ('',['GameInput/../private.ini']), ('',['Reference/extra.esm']),
            ):
                with self.subTest(remove=remove,extra=extra), self.assertRaises((ValueError,KeyError)):
                    independent.payload(Bad())

    def test_catalog(self):
        self.assertEqual(audit.core.choose('quick'),independent.QUICK)
        self.assertEqual(audit.core.choose('extended'),independent.EXPANDED)
        self.assertEqual(set(audit.core.OPTIONS),independent.OPTIONS)
        with self.assertRaises(ValueError):audit.core.choose('custom',['Support'])
        with self.assertRaises(ValueError):audit.core.choose('all')


class GameplayChecks(TestCase):
    def verify(self, command, events, **data):
        kind,*args=command.split()
        start=dict(label='begin',pid=5,case=kind,args=args,frame=100)
        end=dict(label='complete',case=kind,frame=103)
        record=dict(session={'pid':5,'route':'quick'},passed=True,reply=[])
        record.update(data)
        return audit.observed(Path('memory'),record,[start,*events,end],command,'')

    def test_no_pass_after_failure(self):
        good,bad = dict(ok=True),dict(ok=False)
        for attempts,result in (([],'Open'),([good],'Checked'),([bad],'Hold'),
                                ([bad,good],'Retested'),([bad,good,bad],'Hold')):
            self.assertEqual(audit.verdict(attempts),result)

    def test_wrong_pid_or_missed_action(self):
        with self.assertRaises(RuntimeError):self.verify('core pressure',[],session={'pid':6})
        with self.assertRaises(RuntimeError):self.verify('core pressure',[],reply=['error'])
        with self.assertRaises(RuntimeError):self.verify('core pressure',[{'label':'begin'}])

    def test_wheel_transfer(self):
        page=dict(label='wheel page',items=[0x151a1],page=1,expected=1,hand=0)
        equipped=dict(label='aid equipped',remaining=3,original=4,base=0x151a1,hand=1)
        cmd='core wheel aid center'
        self.verify(cmd,[page,equipped])
        for change in ({'items':[]},{'page':0},{'hand':-1}):
            with self.assertRaises(RuntimeError):self.verify(cmd,[dict(page,**change),equipped])
        for change in ({'remaining':4},{'remaining':2},{'hand':0}):
            with self.assertRaises(RuntimeError):self.verify(cmd,[page,dict(equipped,**change)])

    def test_stow(self):
        with self.assertRaises(RuntimeError):
            self.verify('core wheel clear',[dict(label='hands clear',wheel=-1,held=1)])

    def test_core_turn(self):
        turn=dict(label='turn',yaw=[170,-159,172,172],reader=False,capture=None,hand=-1,open=-1,armed=False)
        self.verify('core turn',[turn])
        for change in ({'hand':1},{'reader':True},{'armed':True},{'open':0},{'capture':[1,0]},
                       {'yaw':[0,20,45,45]},{'yaw':[0,20,1,8]}):
            with self.assertRaises(RuntimeError):
                self.verify('core turn',[dict(turn,**change)])

    def test_continuous_gait(self):
        keys = ('deadzone','walking','running','full stick','clicked','stopped')
        samples = [dict(label=k,speed=v,ap=[74,67]) for k,v in zip(keys,(0,85,282,343,448,0))]
        self.verify('core gait',samples)
        for index,change in [(4,{'speed':304}),(5,{'speed':20}),(4,{'ap':[60,60]}),(0,{'speed':5})]:
            bad=samples.copy()
            bad[index]=dict(bad[index],**change)
            with self.assertRaises(RuntimeError):self.verify('core gait',bad)
        with self.assertRaises(RuntimeError):self.verify('core gait',samples[1:])
        with self.assertRaises(RuntimeError):self.verify('core gait',samples+samples[:1])

    def test_custom_empty(self):
        soda = dict(label='soda return',initial=2,remaining=1,food=False)
        empty = dict(label='soda stowed',was=2,now=3,later=3)
        def verify(e):
            self.verify('core wheel soda stow',[soda,e],session={'pid':5,'route':'custom'})
        verify(empty)
        for change in ({'now':4},{'later':4},{'was':3}):
            with self.assertRaises(RuntimeError):verify(dict(empty,**change))


    def test_broken_bottle(self):
        soda = dict(label='soda return',initial=2,remaining=1,food=False)
        for end, broke in (('drop',1),('throw',1),('low',0)):
            fate = dict(label='bottle let go',broke=broke,expected=broke,hand=-1)
            self.verify('core wheel soda '+end,[soda,fate],session={'pid':5,'route':'custom'})
            with self.assertRaises(RuntimeError):
                self.verify('core wheel soda '+end,[soda,dict(fate,broke=1-broke)],session={'pid':5,'route':'custom'})


if __name__=='__main__':
    main()
