"""Check that no archived or mixed bridge can satisfy current gameplay evidence."""
import unittest
import installer_release as release
from installer_loadout import ORDER,base_files,correct_order,selected_files,simulator_digest
from addon_evidence import runtime_files,verify_runtime,TOUR,RIDE,read


class LoadoutChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=runtime_files(read(TOUR.with_suffix('.json')),read(RIDE))
    def test_modules(self):
        modules,plugins=self.inputs
        sample=dict(pid=1,modules=modules,route='all',plugins={n:i for i,n in enumerate(ORDER,26)})
        verify_runtime(sample,self.inputs,'reference only')
        for k in modules:
            bad=modules.copy()
            bad[k]='x'*64
            with self.assertRaises(ValueError):verify_runtime(dict(sample,modules=bad),self.inputs,k)
            del bad[k]
            with self.assertRaises(ValueError):verify_runtime(dict(sample,modules=bad),self.inputs,k)
        for k in plugins:
            bad=sample['plugins'].copy()
            del bad[k]
            with self.assertRaises(ValueError):verify_runtime(dict(sample,plugins=bad),self.inputs,k)
        for change in (dict(pid=0),dict(pid=True),dict(plugins={n:i for i,n in enumerate(reversed(ORDER),26)}),dict(route='quick'),dict(choices='Archery'),dict(plugins=dict.fromkeys(plugins,1))):
            with self.assertRaises(ValueError):verify_runtime(dict(sample,**change),self.inputs,'altered fixture')


class BaseChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive=release.digest(release.PACKAGE)
        cls.files=base_files(release.PACKAGE,cls.archive)
        cls.dlls={(n,h) for _,n,h in cls.files if n.endswith('.dll')}
    def test_order(self):
        for i,key in enumerate(ORDER):
            v={n:i for i,n in enumerate(ORDER,26)}
            self.assertTrue(correct_order(v))
            for bad in (True,0,-1,255,26.5,'42'):
                self.assertFalse(correct_order(dict(v,**{key:bad})))
            v[key],v[ORDER[i-1]]=v[ORDER[i-1]],v[key]
            self.assertFalse(correct_order(v))
    def test_paired_receipt(self):
        from installer_loadout import paired_result
        robot=release.ROOT/'build/qa-pair/FCEasyPeasy.dll'
        if not robot.is_file():self.skipTest('No optional test robot built')
        mods,plugins=selected_files(self.files,'all','')
        mods.pop('000_filthycasualssupport.dll')
        mods['fceasypeasy.dll']=release.digest(robot)
        mods.update({'ttwvr.dll':release.HOST,'bvr_xrsim32.dll':simulator_digest(release.ROOT)})
        order={n:i for i,n in enumerate((n for n in ORDER if n in plugins),26)}
        seat=dict(modules=mods,plugins=order)
        pre=[dict(body='FF000011',cell='00106185',peer=2-i,bones=75,poses=33) for i in range(2)]
        pair=dict(mode='coop',host=release.HOST,archive=self.archive,omitted=['Support'],
                  qaOnly=dict(robot=mods['fceasypeasy.dll'],secondImage='3217997145d4d9f57625fcb2005bd2540b6f1b045bae0ed9e1beb9c80aea40d7'),
                  before=pre,after=[dict(v,poses=64) for v in pre],observations=[],
                  hostRequested=True,hostAcknowledged=True,passwordConfirmed=True,bindReport=True,
                  bindConflict=False,joinRequested=True,voiceRequests=[True,True],connected=True,
                  departure=['offline','offline'],
                  disconnected=True,passed=True,clients=[dict(seat,pid=10),dict(seat,pid=11)])
        def verify(delta):
            paired_result(release.ROOT,pair|delta,dict(archive=self.archive,hostSha=release.HOST),'coop')
        verify({})
        for bad in (dict(host='old'),dict(archive='old'),dict(passwordConfirmed=False),dict(connected=False),
                    dict(departure=['offline','exited']),
                    dict(after=pre),dict(sharedRack=True),dict(reconnected=True),dict(qaOnly={}),dict(omitted=[]),
                    dict(clients=[dict(seat,pid=10)]*2),dict(bindConflict=True),dict(disconnected=False),
                    dict(clients=[dict(seat,pid=i,modules=mods|{'robcofilthyqa.dll':'extra'}) for i in (7,8)]),
                    dict(clients=[dict(seat,pid=i,plugins=order|{'fc table tour.esp':85}) for i in (7,8)])):
            with self.assertRaises(ValueError):verify(bad)
    def test_routes(self):
        xr=simulator_digest(release.ROOT)
        for route,choices in (('all',''),('quick',''),('extended',''),('custom','Pool,Reference')):
            mods,plugins=selected_files(self.files,route,choices)
            order={n:i for i,n in enumerate((n for n in ORDER if n in plugins),26)}
            base={'ttwvr.dll':release.HOST,'bvr_xrsim32.dll':xr}
            sample=dict(pid=3,host='1.3.1',hostSha=release.HOST,archive=self.archive,
                        exe=release.GAME,modules=mods|base,plugins=order,route=route,choices=choices)
            def verify(data):release.verify_session(data,self.archive,self.dlls)
            verify(sample)
            for change in (dict(modules=base),dict(reader='x'),dict(bikes='x'),dict(tour='x'),dict(pid=0),
                           dict(plugins={'bad.esp':42}),dict(route='unknown'),dict(modules=base|{'extra.dll':xr})):
                with self.assertRaises(ValueError):verify(sample|change)
            for k in sample['modules']:
                with self.assertRaises(ValueError):verify(sample|dict(modules=sample['modules']|{k:'0'*64}))


if __name__=='__main__':unittest.main()
